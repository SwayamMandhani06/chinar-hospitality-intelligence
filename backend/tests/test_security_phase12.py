"""Phase 12 security, RBAC, isolation, upload safety, and transaction rollback tests."""

import hashlib
import io
import secrets
from uuid import uuid4
from zipfile import ZipFile

import pytest
from disposable import disposable, disposable_work
from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session
from test_api import config

from alembic import command
from app.auth import _LOGIN_RATE_LOCKOUT, hash_password
from app.database import scoped_session
from app.etl import pipeline, source, storage
from app.main import create_app

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _make_expense_xlsx(rows: list[list[object]]) -> bytes:
    from zipfile import ZIP_STORED

    wb = Workbook()
    ws = wb.active
    ws.append(["outlet_id", "incurred_on", "kind", "amount"])
    for r in rows:
        ws.append(r)
    raw_buf = io.BytesIO()
    wb.save(raw_buf)
    raw_buf.seek(0)
    out_buf = io.BytesIO()
    with ZipFile(raw_buf, "r") as zin, ZipFile(out_buf, "w", compression=ZIP_STORED) as zout:
        for info in zin.infolist():
            zout.writestr(info.filename, zin.read(info.filename))
    return out_buf.getvalue()


@pytest.mark.integration
def test_phase12_security_headers_isolation_and_rollback(tmp_path):
    _LOGIN_RATE_LOCKOUT.clear()
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        runtime = engines["runtime"]
        reader = engines["reader"]
        work = disposable_work(tmp_path)
        storage.register(engines["owner"], work, runtime.url.username)
        assert pipeline.run(runtime, work)["status"] == "committed"

        admin_pw = secrets.token_urlsafe(18)
        mgr_pw = secrets.token_urlsafe(18)
        analyst_pw = secrets.token_urlsafe(18)
        with Session(runtime, autobegin=False) as s, s.begin():
            s.execute(
                text(
                    """INSERT INTO admin_user (username, email, display_name, role, password_hash)
                       VALUES ('admin', 'admin@chinar.local', 'Admin', 'administrator', :apw),
                              ('mgr', 'mgr@chinar.local', 'Manager', 'manager', :mpw),
                              ('analyst', 'ana@chinar.local', 'Analyst', 'analyst', :anpw)"""
                ),
                {
                    "apw": hash_password(admin_pw),
                    "mpw": hash_password(mgr_pw),
                    "anpw": hash_password(analyst_pw),
                },
            )

        # 1. Production mode hardening: Bearer refused, HSTS + Secure cookies enforced.
        bearer_secret = secrets.token_hex(24)
        prod_app = create_app(
            config(
                app_env="production",
                operator_sha256=hashlib.sha256(bearer_secret.encode()).hexdigest(),
                operator_releases=[source.WORK],
                login_rate_limit_attempts=20,
            ),
            lambda _: runtime,
        )
        with TestClient(prod_app) as prod_client:
            assert prod_client.get("/docs").status_code == 404
            assert prod_client.get("/openapi.json").status_code == 404
            assert (
                prod_client.get(
                    "/api/v1/workspace", headers={"Authorization": f"Bearer {bearer_secret}"}
                ).status_code
                == 401
            )
            unk = prod_client.post(
                "/api/v1/auth/login",
                json={"identifier": "nonexistent@chinar.local", "password": "wrong-password-123"},
            )
            assert unk.status_code == 401
            assert unk.headers["x-content-type-options"] == "nosniff"
            assert unk.headers["x-frame-options"] == "DENY"
            assert "strict-transport-security" in unk.headers

            plog = prod_client.post(
                "/api/v1/auth/login",
                headers={"X-Forwarded-Proto": "https"},
                json={"identifier": "admin", "password": admin_pw},
            )
            assert plog.status_code == 200
            sc = plog.headers["set-cookie"].lower()
            assert "httponly" in sc and "secure" in sc and "samesite=lax" in sc

        # 2. Development cookie sessions: rotation, expired session, RBAC, IDOR, rollback.
        dev_app = create_app(
            config(app_env="development", login_rate_limit_attempts=30),
            lambda _: runtime,
        )
        base = f"/api/v1/datasets/{work.scope}"
        with TestClient(dev_app) as client:
            l1 = client.post(
                "/api/v1/auth/login", json={"identifier": "admin", "password": admin_pw}
            )
            assert l1.status_code == 200
            tok1 = client.cookies.get("chinar_session")
            l2 = client.post(
                "/api/v1/auth/login", json={"identifier": "admin", "password": admin_pw}
            )
            assert l2.status_code == 200
            tok2 = client.cookies.get("chinar_session")
            csrf = l2.json()["csrf_token"]
            assert tok1 != tok2
            old_digest = hashlib.sha256(tok1.encode()).hexdigest()
            with Session(runtime, autobegin=False) as s, s.begin():
                revoked_at = s.scalar(
                    text("SELECT revoked_at FROM auth_session WHERE id=:sid"),
                    {"sid": old_digest},
                )
                assert revoked_at is not None

            # Cross-dataset / nonexistent release IDOR rejected 404
            bad_scope = "/api/v1/datasets/nonexistent-scope/overview"
            assert (
                client.get(f"{bad_scope}?start=2024-01-01&end=2024-01-02").status_code
                == 404
            )

            # SQL injection payload safely autoescaped (zero match, HTTP 200)
            sqli = client.get(f"{base}/records/dish", params={"q": "' OR 1=1;--"})
            assert sqli.status_code == 200 and sqli.json()["items"] == []

            # Unbounded limit & malformed JSON rejected cleanly
            assert client.get(f"{base}/records/dish", params={"limit": 50000}).status_code == 422
            assert (
                client.post(
                    f"{base}/suppliers",
                    headers={"X-CSRF-Token": csrf, "Content-Type": "application/json"},
                    content="{bad-json",
                ).status_code
                == 400
            )

            # Path traversal entry in uploaded .xlsx ZIP rejected (422)
            bad_zip = io.BytesIO()
            with ZipFile(bad_zip, "w") as zf:
                zf.writestr("../evil.xml", b"<root/>")
            trav = client.post(
                f"{base}/imports/expenses?commit=false",
                headers={"X-CSRF-Token": csrf, "Content-Type": XLSX_MIME},
                content=bad_zip.getvalue(),
            )
            assert trav.status_code == 422

            # Valid XLSX over 32KB (up to 1MB) allowed past request size middleware
            big_rows = [
                [1, "2024-01-28", "utilities", f"{50 + i}.{i % 100:02d}"] for i in range(480)
            ]
            big_xlsx = _make_expense_xlsx(big_rows)
            assert len(big_xlsx) > 32_768
            prev_res = client.post(
                f"{base}/imports/expenses?commit=false",
                headers={"X-CSRF-Token": csrf, "Content-Type": XLSX_MIME},
                content=big_xlsx,
            )
            assert prev_res.status_code == 200
            assert prev_res.json()["accepted"] == 480 and prev_res.json()["committed"] is False

            # Oversized (>1MB) expense upload rejected 413
            too_big = b"a" * 1_050_000
            assert (
                client.post(
                    f"{base}/imports/expenses?commit=false",
                    headers={"X-CSRF-Token": csrf, "Content-Type": "text/csv"},
                    content=too_big,
                ).status_code
                == 413
            )

            # Atomic multi-line order rollback leaves revision & order count unchanged
            with scoped_session(runtime, work.scope) as rs:
                orders_before = rs.scalar(text("SELECT count(*) FROM sales_order"))
                rev_before = rs.scalar(text("SELECT revision FROM dataset"))
            fail_order = client.post(
                f"{base}/orders/record",
                headers={"X-CSRF-Token": csrf, "Idempotency-Key": uuid4().hex},
                json={
                    "expected_revision": rev_before,
                    "business_date": "2024-01-28",
                    "outlet_id": 1,
                    "channel": "dine_in",
                    "payment_method": "upi",
                    "discount": "0",
                    "lines": [{"dish_id": 1, "qty": 1}, {"dish_id": 2, "qty": 999999}],
                },
            )
            assert fail_order.status_code in (409, 422)
            with scoped_session(runtime, work.scope) as rs:
                assert rs.scalar(text("SELECT count(*) FROM sales_order")) == orders_before
                assert rs.scalar(text("SELECT revision FROM dataset")) == rev_before

            # Expired session token is rejected 401
            cur_digest = hashlib.sha256(tok2.encode()).hexdigest()
            with Session(runtime, autobegin=False) as s, s.begin():
                s.execute(
                    text(
                        "UPDATE auth_session "
                        "SET created_at = now() - interval '2 hours', "
                        "expires_at = now() - interval '1 minute' "
                        "WHERE id = :sid"
                    ),
                    {"sid": cur_digest},
                )
            assert client.get("/api/v1/auth/session").status_code == 401

            # Analyst (no writes) & Manager (writes ok, imports denied 403)
            al = client.post(
                "/api/v1/auth/login", json={"identifier": "analyst", "password": analyst_pw}
            )
            assert al.status_code == 200
            a_csrf = al.json()["csrf_token"]
            assert (
                client.post(
                    f"{base}/suppliers",
                    headers={"X-CSRF-Token": a_csrf, "Idempotency-Key": uuid4().hex},
                    json={
                        "expected_revision": rev_before,
                        "business_date": "2024-01-28",
                        "code": "X1",
                    },
                ).status_code
                == 403
            )
            assert (
                client.post(
                    f"{base}/imports/expenses?commit=false",
                    headers={"X-CSRF-Token": a_csrf, "Content-Type": "text/csv"},
                    content="outlet_id,incurred_on,kind,amount\n1,2024-01-28,utilities,10\n",
                ).status_code
                == 403
            )
            out_a = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": a_csrf})
            assert out_a.status_code == 200

            ml = client.post("/api/v1/auth/login", json={"identifier": "mgr", "password": mgr_pw})
            assert ml.status_code == 200
            m_csrf = ml.json()["csrf_token"]
            assert (
                client.post(
                    f"{base}/imports/preview?mapping=demand",
                    headers={"X-CSRF-Token": m_csrf},
                    files={"files": ("demand.csv", b"day,dish,servings\n", "text/csv")},
                ).status_code
                == 403
            )

        # 3. Database role chinar_reader cannot access auth tables or private customer tables
        for private_tbl in ("admin_user", "auth_session", "customer", "segment_assignment"):
            with pytest.raises(ProgrammingError):
                with scoped_session(reader, work.scope) as rs:
                    rs.execute(text(f"SELECT count(*) FROM {private_tbl}")).scalar_one()
