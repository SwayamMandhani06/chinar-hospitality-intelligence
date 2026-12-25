"""Authentication, password hashing, CSRF, rate limiting, and RBAC tests."""

import secrets

import pytest
from disposable import disposable, disposable_work
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_api import config

from alembic import command
from app.auth import _LOGIN_RATE_LOCKOUT, has_permission, hash_password, verify_password
from app.etl import pipeline, source, storage
from app.main import create_app


def test_password_hashing_and_rbac_matrix():
    with pytest.raises(ValueError, match="12"):
        hash_password("short")
    pw = "Chinar-Admin-Pass-2026!"
    h1 = hash_password(pw)
    h2 = hash_password(pw)
    assert h1.startswith("scrypt$") and h1 != h2
    assert verify_password(pw, h1)
    assert verify_password(pw, h2)
    assert not verify_password("wrong-password-2026!", h1)
    assert not verify_password(pw, "malformed-hash")

    assert has_permission("administrator", "write")
    assert has_permission("administrator", "import")
    assert has_permission("administrator", "export")
    assert has_permission("manager", "write")
    assert not has_permission("manager", "import")
    assert has_permission("analyst", "read")
    assert not has_permission("analyst", "write")
    assert has_permission("reviewer", "export")
    assert not has_permission("reviewer", "write")


@pytest.mark.integration
def test_cookie_session_csrf_lockout_and_rbac_lifecycle(tmp_path):
    _LOGIN_RATE_LOCKOUT.clear()
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        runtime = engines["runtime"]
        work = disposable_work(tmp_path)
        storage.register(engines["owner"], work, runtime.url.username)
        assert pipeline.run(runtime, work)["status"] == "committed"

        admin_pw = secrets.token_urlsafe(18)
        viewer_pw = secrets.token_urlsafe(18)
        with Session(runtime, autobegin=False) as s, s.begin():
            s.execute(
                text(
                    """INSERT INTO admin_user (username, email, display_name, role, password_hash)
                       VALUES ('admin', 'admin@chinar.local', 'Admin', 'administrator', :apw),
                              ('reviewer', 'rev@chinar.local', 'Reviewer', 'reviewer', :vpw)"""
                ),
                {"apw": hash_password(admin_pw), "vpw": hash_password(viewer_pw)},
            )

        app = create_app(
            config(app_env="development", login_rate_limit_attempts=12),
            lambda _: runtime,
        )
        with TestClient(app) as client:
            assert client.get("/api/v1/auth/session").status_code == 401
            assert client.get("/api/v1/workspace").status_code == 401

            # Bad password -> 401
            bad = client.post(
                "/api/v1/auth/login",
                json={"identifier": "admin", "password": "incorrect-password-1"},
            )
            assert bad.status_code == 401

            # Valid login -> HttpOnly cookie + CSRF token
            res = client.post(
                "/api/v1/auth/login",
                json={"identifier": "admin@chinar.local", "password": admin_pw},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["authenticated"] is True
            assert body["user"]["role"] == "administrator"
            csrf = body["csrf_token"]
            assert "chinar_session" in client.cookies

            # Session lookup succeeds
            sess = client.get("/api/v1/auth/session")
            assert sess.status_code == 200
            assert sess.json()["user"]["username"] == "admin"

            # Workspace resolution succeeds
            ws = client.get("/api/v1/workspace")
            assert ws.status_code == 200
            assert ws.json()["workspace"]["release"] == source.WORK

            # State-changing request without CSRF fails 403
            no_csrf = client.post(
                f"/api/v1/datasets/{work.scope}/suppliers",
                headers={"Idempotency-Key": "csrf-check-key-0001"},
                json={"code": "NO-CSRF", "expected_revision": 1, "business_date": "2024-01-28"},
            )
            assert no_csrf.status_code == 403

            # State-changing request with valid CSRF succeeds
            with_csrf = client.post(
                f"/api/v1/datasets/{work.scope}/suppliers",
                headers={"Idempotency-Key": "csrf-check-key-0001", "X-CSRF-Token": csrf},
                json={"code": "AUTH-SUP", "expected_revision": 1, "business_date": "2024-01-28"},
            )
            assert with_csrf.status_code == 200
            assert with_csrf.json()["revision"] == 2

            # Logout without CSRF fails 403; with CSRF revokes session
            assert client.post("/api/v1/auth/logout").status_code == 403
            out = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
            assert out.status_code == 200
            assert client.get("/api/v1/auth/session").status_code == 401

            # Reviewer role can read but cannot write
            rev_login = client.post(
                "/api/v1/auth/login",
                json={"identifier": "reviewer", "password": viewer_pw},
            )
            assert rev_login.status_code == 200
            rev_csrf = rev_login.json()["csrf_token"]
            denied_write = client.post(
                f"/api/v1/datasets/{work.scope}/suppliers",
                headers={"Idempotency-Key": "reviewer-write-0001", "X-CSRF-Token": rev_csrf},
                json={"code": "REV-SUP", "expected_revision": 2, "business_date": "2024-01-28"},
            )
            assert denied_write.status_code == 403

            # Lockout after 5 failed attempts on reviewer account
            for _ in range(5):
                client.post(
                    "/api/v1/auth/login",
                    json={"identifier": "reviewer", "password": "wrong-password-123"},
                )
            locked = client.post(
                "/api/v1/auth/login",
                json={"identifier": "reviewer", "password": viewer_pw},
            )
            assert locked.status_code == 429
