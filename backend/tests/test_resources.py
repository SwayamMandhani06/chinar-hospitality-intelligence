import hashlib
import json
import logging
import secrets
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from unittest.mock import MagicMock, patch

import httpx
import pytest
import uvicorn
from disposable import disposable
from fastapi.testclient import TestClient
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from sqlalchemy import event
from test_api import config
from test_etl import GOOD, write_book, write_csv

from alembic import command
from app import imports, resources
from app.etl import storage, template
from app.etl.source import catalogue, release
from app.main import create_app

BASE = "/api/v1/datasets"
SMALL = catalogue("B-small")
URL = BASE + "/" + SMALL.scope
TOKEN = secrets.token_hex(32)
AUTH = {"Authorization": "Bearer " + TOKEN}


def build(engine):
    return create_app(
        config(
            app_env="development",
            operator_sha256=hashlib.sha256(TOKEN.encode()).hexdigest(),
            operator_releases=["B-small", "A2"],
        ),
        lambda _: engine,
    )


@pytest.fixture(scope="module")
def client():
    with TestClient(build(MagicMock()), headers=AUTH) as c:
        yield c


@pytest.mark.parametrize("path", ["", "/imports", "/records/sales-order"])
def test_authentication(client, path):
    r = client.get(URL + path, headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401 and "wrong" not in r.text
    assert r.json()["request_id"] == r.headers["x-request-id"]
    assert client.get(URL + path, headers={"Origin": "https://bad.invalid"}).status_code == 403
    assert client.get(BASE + "/" + catalogue("B-full").scope + path).status_code == 404


@pytest.mark.parametrize(
    "query",
    [
        "limit=201",
        "limit=0",
        "id=-1",
        "q=a",
        "sort=price",
        "limit=2&limit=3",
        "dataset_id=other",
        "cursor=bogus",
        "start=bad",
        "id=99999999999999999999",
    ],
)
def test_filter_schema(client, query):
    assert client.get(URL + "/records/sales-order?" + query).status_code == 422


def test_capabilities_and_openapi(client):
    spec = client.app.openapi()
    for name in resources.FIELDS:
        path = "/records/" + name.replace("_", "-") if name != "import_batch" else "/imports"
        op = spec["paths"][BASE + "/{dataset_id}" + path]["get"]
        assert op["security"] and "403" in op["responses"]
    for code in ["A1", "A2", "B-small", "B-full"]:
        context = resources.describe(catalogue(code), 1)
        if code.startswith("A"):
            assert "sales_order" not in context.capabilities and context.currency is None
        else:
            assert context.currency == "INR"
    assert TOKEN not in str(spec)


@contextmanager
def granted(request, src):
    yield None, 0


@pytest.fixture
def allowed(monkeypatch):
    monkeypatch.setattr(imports, "access", granted)
    monkeypatch.setattr(resources, "access", granted)


@pytest.mark.parametrize("name", ["../evil.csv", "a.exe", "bad.xlsm", "test.csv.xlsx", "a/b.csv"])
def test_filename(client, name):
    assert (
        client.post(
            URL + "/imports/preview?mapping=hospitality/1", files={"files": (name, b"private")}
        ).status_code
        == 415
    )


def test_limits(client):
    path = URL + "/imports/preview?mapping=hospitality/1"
    assert client.post(path, content=b"x" * (imports.LIMIT + 1)).status_code == 413
    assert client.post(path, content=b"plain").status_code == 415
    assert client.post(path, files=[("files", ("a.csv", b"x"))] * 2).status_code == 422


@pytest.mark.parametrize("kind", ["csv", "xlsx", "formula", "broken"])
def test_template(client, tmp_path, allowed, kind):
    path = BASE + "/" + catalogue("A2").scope + "/imports/preview?mapping=demand"
    if kind == "csv":
        file = write_csv(tmp_path, [template.FIELDS, GOOD])
    else:
        file = write_book(tmp_path, "<f>1+1</f>" if kind == "formula" else "")
    data = b"private" if kind == "broken" else file.read_bytes()
    r = client.post(path, files={"files": (file.name, data)})
    assert r.status_code == 200 and "private" not in r.text
    assert r.json()["token"] is None
    assert r.json()["status"] == ("invalid" if kind in ("formula", "broken") else "preview_only")


def upload(c, src):
    return c.post(
        URL + "/imports/preview?mapping=hospitality/1",
        files=[("files", (name, (src.root / name).read_bytes())) for name in src.files],
    )


def confirm(c, preview, **changes):
    body = dict(
        token=preview["token"],
        digest=preview["digest"],
        expires=int(datetime.fromisoformat(preview["expires_at"]).timestamp()),
        expected_revision=preview["context"]["revision"],
    )
    return c.post(
        URL + "/imports/" + preview["attempt"] + "/commit",
        json=body | changes,
        headers={"Idempotency-Key": preview["idempotency_key"]},
    )


def fixture_release(tmp_path, monkeypatch):
    root = tmp_path / "small"
    generate(Config(), root)
    src = release("B-small", root)
    monkeypatch.setattr(imports, "release", lambda code: release(code, root))
    return src


def test_preview_binding(client, tmp_path, monkeypatch, allowed):
    src = fixture_release(tmp_path, monkeypatch)
    preview = upload(client, src).json()
    assert preview["status"] == "ready" and preview["report"]["read"] > 0
    assert confirm(client, preview, expected_revision=1).status_code == 409
    assert confirm(client, preview, expires=1).status_code == 409
    assert confirm(client, preview, digest="0" * 64).status_code == 409
    (src.root / next(iter(src.files))).write_bytes(b"private")
    assert confirm(client, preview).status_code == 409
    invalid = upload(client, src)
    assert invalid.json()["status"] == "invalid" and "private" not in invalid.text


@pytest.mark.parametrize(
    "suffix", ["?start=2024-01-01", "?start=2024-01-02&end=2024-01-01", "?revision=1"]
)
def test_empty_registry(client, allowed, suffix):
    assert client.get(URL + "/records/sales-order" + suffix).status_code == 409


@contextmanager
def live(app):
    # Keep pytest's handlers and propagation intact. Suppress access logs only
    # while this server is running, without changing global logger configuration.
    access_logger = logging.getLogger("uvicorn.access")
    with socket.socket() as sock, patch.object(access_logger, "disabled", True):
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_config=None))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.05)
            assert server.started
            with httpx.Client(
                base_url=f"http://127.0.0.1:{sock.getsockname()[1]}", timeout=90, trust_env=False
            ) as c:
                yield c
        finally:
            server.should_exit = True
            thread.join(10)
            assert not thread.is_alive()


def test_live_server_preserves_log_capture(client, caplog):
    with live(build(MagicMock())) as server:
        assert server.get("/api/v1/health").status_code == 200

    # A later TestClient request must still reach pytest's logging handler.
    caplog.set_level(logging.INFO, logger="uvicorn.error.chinar")
    response = client.get("/api/v1/health")
    assert any(
        record.name == "uvicorn.error.chinar"
        and json.loads(record.getMessage())["request_id"] == response.headers["x-request-id"]
        for record in caplog.records
    )


def test_order_filters_and_cursor(client, monkeypatch):
    from decimal import Decimal

    from sqlalchemy.dialects import postgresql

    session = MagicMock()

    @contextmanager
    def snapshot(request, src):
        yield session, 1

    monkeypatch.setattr(resources, "access", snapshot)
    rows = []
    for number in (1, 2):
        row = {field: None for field in resources.FIELDS["sales_order"].split()}
        row.update(
            id=number,
            outlet_id=1,
            segment="restaurant",
            status="completed",
            business_date="2024-01-01",
            channel="counter",
            gross=Decimal("1.010000"),
            discount=0,
            tax=0,
            amount_due=Decimal("1.010000"),
        )
        rows.append(row)
    session.execute.return_value.mappings.return_value.all.return_value = rows
    path = URL + "/records/sales-order"
    args = {"start": "2024-01-01", "end": "2024-01-02", "limit": 1, "outlet_id": 1}
    response = client.get(path, params=args)
    assert response.status_code == 200, response.text
    assert response.json()["items"][0]["gross"] == "1.010000"
    cursor = response.json()["next_cursor"]
    assert cursor and client.get(path, params={**args, "cursor": cursor}).status_code == 200
    sql = str(session.execute.call_args.args[0].compile(dialect=postgresql.dialect()))
    assert "sales_order.id >" in sql and "sales_order.business_date <" in sql
    assert "ticket_key" not in sql
    assert client.get(path, params={**args, "cursor": cursor, "outlet_id": 2}).status_code == 409
    assert client.get(path + "?status=unknown").status_code == 422
    assert client.get(path + "?start=2024-01-01").status_code == 422
    assert client.get(path + "?revision=0").status_code == 409


@pytest.mark.integration
def test_live_import_and_records(tmp_path, monkeypatch):
    src = fixture_release(tmp_path, monkeypatch)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        storage.register(engines["owner"], src, engine.url.username)
        # A second, empty registry fixture needs no third-party records.
        other = catalogue("A2")
        other_url = BASE + "/" + other.scope
        with storage.scoped_session(engines["owner"], other.scope) as s:
            s.execute(storage.TABLES["dataset"].insert(), other.registry())
            s.execute(
                storage.TABLES["dataset_access"].insert(),
                dict(
                    dataset_id=other.scope,
                    id=1,
                    principal=engine.url.username,
                    permission="operator",
                ),
            )
        app = build(engine)
        stats = []

        @event.listens_for(engine, "before_cursor_execute")
        def before(*args):
            stats.append(time.perf_counter())

        @event.listens_for(engine, "after_cursor_execute")
        def after(*args):
            stats[-1] = time.perf_counter() - stats[-1]

        with live(app) as c:
            assert c.get("/openapi.json").status_code == 200
            for route in ("health", "ready"):
                assert c.get("/api/v1/" + route).status_code == 200
            assert c.get(BASE).status_code == 401
            c.headers.update(AUTH)
            assert c.get(BASE + "/" + catalogue("B-full").scope).status_code == 404
            assert [d["dataset_id"] for d in c.get(BASE).json()["datasets"]] == [
                other.scope,
                src.scope,
            ]
            preview = upload(c, src).json()
            assert preview["status"] == "ready" and c.get(URL).json()["context"]["revision"] == 0
            receipt = confirm(c, preview).json()
            assert receipt["inserted"] > 0 and receipt["status"] == "committed"
            assert confirm(c, preview).json()["inserted"] == 0
            assert len(c.get(URL + "/imports").json()["items"]) == 2
            with ThreadPoolExecutor(2) as workers:
                results = list(workers.map(c.get, [URL + "/imports", other_url + "/imports"] * 3))
            assert [len(r.json()["items"]) for r in results] == [2, 0] * 3
            assert c.get(other_url + "/imports/" + str(receipt["batch"])).status_code == 404
            assert c.get(other_url + "/records/dish?id=1").status_code == 409
            assert c.get(URL + "/records/dish?id=1").status_code == 200
            batch = URL + "/imports/" + str(receipt["batch"])
            assert c.get(batch).json()["outcomes"]["accepted"] == preview["report"]["read"]
            assert c.get(batch + "/issues").status_code == 200
            for name in sorted(resources.SIM):
                path = URL + "/records/" + name.replace("_", "-")
                response = c.get(path + "?limit=2")
                print(
                    name,
                    response.status_code,
                    response.elapsed.total_seconds(),
                    len(response.content),
                )
                assert response.status_code == 200 and len(response.json()["items"]) <= 2
            path = URL + "/records/sales-order"
            first = c.get(path + "?limit=1").json()
            cursor = first["next_cursor"]
            assert cursor and isinstance(first["items"][0]["gross"], str)
            second = c.get(path + "?limit=1&cursor=" + cursor).json()
            assert second["items"][0]["id"] > first["items"][0]["id"]
            assert c.get(path + "?limit=2&cursor=" + cursor).status_code == 409
            assert c.get(path + "?start=2024-01-01").status_code == 422
            assert c.get(path + "?revision=0").status_code == 409
            assert c.get(URL + "/records/daily-demand").status_code == 422
            order = first["items"][0]
            customer = c.get(URL + "/records/customer?limit=1").json()["items"][0]
            cases = [
                (BASE, {}),
                (URL + "/imports", {}),
                (URL + "/records/dish", {}),
                (URL + "/records/event", {}),
                (URL + "/records/movement", {}),
                (path, {"id": order["id"]}),
                (path, {"customer_id": customer["id"]}),
                (
                    path,
                    {
                        "outlet_id": order["outlet_id"],
                        "start": src.meta["date_coverage"][0],
                        "end": src.meta["date_coverage"][1],
                    },
                ),
            ]
            for endpoint, params in cases:
                stats.clear()
                r = c.get(endpoint, params=params)
                assert r.status_code == 200
                data = r.json()
                rows = data.get("items", data.get("datasets"))
                print(
                    "B-small",
                    endpoint,
                    sorted(params),
                    "limit=50" if params or endpoint != BASE else "catalogue",
                    len(rows),
                    r.status_code,
                    "HTTP ms",
                    r.elapsed.total_seconds() * 1000,
                    "SQL calls",
                    len(stats),
                    "SQL ms",
                    sum(stats) * 1000,
                )
                if params:
                    assert all(
                        all(row[k] == v for k, v in params.items() if k not in ("start", "end"))
                        for row in rows
                    )
                if "id" in params:
                    assert rows == [order]
