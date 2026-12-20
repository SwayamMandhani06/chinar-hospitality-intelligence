"""Run the full operator lifecycle only against disposable PostgreSQL and generated fixtures."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import pytest
from disposable import disposable
from scripts.hospitality.files import DATA
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.verify_analytics import server
from scripts.verify_operations import reconcile
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_api import config
from test_etl_db import public_releases as public_releases

from alembic import command
from app.etl import pipeline, source, storage
from app.operations.inventory import postings
from app.operations.schemas import LossQuery, StockQuery
from app.operations.waste import raw_rate_sql

pytestmark = pytest.mark.integration
DAY = "2024-01-28"
SPAN = dict(start=DAY, end="2024-01-29")


def assert_immutable(engine, src):
    # Probe the database directly, without the HTTP permission checks. Each failed
    # statement rolls back to a savepoint so we can verify the same release again.
    probes = (
        ("revision", "23514", "UPDATE dataset SET revision=revision+1"),
        (
            "command",
            "42501",
            """INSERT INTO command(dataset_id,id,request_key,payload_hash,revision,actor)
               VALUES(:scope,1,'bad',repeat('a',64),2,current_user)""",
        ),
        (
            "post-promotion import",
            "42501",
            """INSERT INTO supplier(dataset_id,id,source_key,source_row_id,revision,code)
               SELECT dataset_id,9999,'other',id,1,'other' FROM source_row
               WHERE outcome='accepted' LIMIT 1""",
        ),
    )
    with storage.runtime(engine, src) as s:
        assert s.scalar(text("SELECT revision FROM dataset")) == 1
        for action, state, statement in probes:
            try:
                with s.begin_nested():
                    s.execute(text(statement), {"scope": src.scope})
            except DBAPIError as denied:
                assert denied.orig.sqlstate == state, (src.scope, action)
            else:
                pytest.fail(f"{src.scope} unexpectedly allowed {action}")
        assert s.scalar(text("SELECT revision FROM dataset")) == 1
        assert s.scalar(text("SELECT count(*) FROM command")) == 0


def check_reversal_basis(s):
    # Test both projections against the same signed rows without persistent writes.
    fixture = """
        WITH movement AS (
          SELECT v.*, 1 AS lot_id, 1 AS outlet_id, 1 AS ingredient_id,
                 TIMESTAMPTZ '2024-01-28 10:00:00+05:30' AS effective_at
          FROM (VALUES ('A',1,'issue',-5,7,NULL), ('A',2,'reversal',5,NULL,1),
                       ('A',3,'raw',-2,NULL,NULL), ('A',4,'reversal',2,NULL,3),
                       ('B',1,'raw',-9,NULL,NULL))
          AS v(dataset_id,id,kind,signed_qty,batch_id,reversal_of)
        ), prep_batch(dataset_id,id,event_id) AS (VALUES ('A',7,1), ('B',7,NULL))
    """
    for segments in (True, False):
        sql = fixture + postings(StockQuery(), segments=segments)
        records = s.execute(text(sql), {"end": SPAN["end"]}).mappings()
        rows = [r for r in records if r["dataset_id"] == "A"]
        assert len(rows) == 4
        for basis in ("raw", "issue"):
            group = [r for r in rows if r["basis"] == basis]
            assert len(group) == 2 and sum(r["qty"] for r in group) == 0
            if segments:
                assert {r["segment"] for r in group} == (
                    {"catering"} if basis == "issue" else {None}
                )


def check_raw_window(s):
    # The original loss predates the window. Its reversal offsets current
    # waste. A reversed receipt and a posting at the exclusive end contribute zero.
    fixture = """
        WITH movement AS (
          SELECT v.*, 'A' AS dataset_id, 1 AS lot_id, 1 AS outlet_id, 1 AS ingredient_id,
                 TIMESTAMPTZ '2024-01-28 00:00:00+05:30' + delta * INTERVAL '1 day' AS effective_at
          FROM (VALUES (1,'raw',-2,NULL,-1), (2,'reversal',2,1,0),
                       (3,'raw',-5,NULL,0), (4,'issue',-7,NULL,0),
                       (5,'receipt',20,NULL,-1), (6,'reversal',-20,5,0),
                       (7,'raw',-10,NULL,1))
          AS v(id,kind,signed_qty,reversal_of,delta)
        ), ingredient(dataset_id,id,unit_id) AS (VALUES ('A',1,1)),
        unit(dataset_id,id,symbol) AS (VALUES ('A',1,'g'))
    """
    for grain in ("total", "week"):
        q = LossQuery(**SPAN, grain=grain)
        sql = raw_rate_sql(q).replace("WITH journal AS", fixture + ", journal AS", 1)
        result = s.execute(text(sql), q.model_dump()).mappings().one()
        assert (result["discarded"], result["denominator"]) == (3, 10)


def test_live_operations(tmp_path, request):
    a1, a2 = request.getfixturevalue("public_releases")
    shutil.copyfile(DATA / "manifests/B-small.json", source.DATA / "manifests/B-small.json")
    generate(Config(), tmp_path / "small")
    small = source.release("B-small", tmp_path / "small")
    work = source.workspace(small)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        releases = [a1, a2, small, work]
        for src in releases:
            storage.register(engines["owner"], src, engine.url.username)
            assert pipeline.run(engine, src)["status"] == "committed"
        for src in (small, a1, a2):
            assert_immutable(engine, src)
        with server(
            engine, config(app_env="development"), [src.code for src in releases]
        ) as client:
            reconcile(client, small)
            for src in (a1, a2):
                for path in ("inventory", "inventory/reorder", "events", "waste/analysis"):
                    params = {} if path.startswith("inventory") else SPAN
                    r = client.get("datasets/" + src.scope + "/" + path, params=params)
                    assert r.status_code == 422
            changes(client, small, work)
        with storage.runtime(engine, work) as s:
            check_reversal_basis(s)
            check_raw_window(s)
            assert s.scalar(text("SELECT count(*) FROM command")) == s.scalar(
                text("SELECT revision-1 FROM dataset")
            )
            assert not s.scalar(
                text("""SELECT count(*) FROM command c LEFT JOIN audit_entry a
                  ON a.command_id=c.id WHERE a.id IS NULL OR a.actor<>current_user
                  OR c.revision<>a.revision OR a.recorded_at IS NULL""")
            )
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM movement")) == 0


def changes(client, small, work):
    base = "datasets/" + work.scope
    ref = "datasets/" + small.scope
    revision = 1

    def read(path, root=base, **params):
        r = client.get(root + path, params=params)
        assert r.status_code == 200, (path, r.status_code, r.headers.get("x-request-id"))
        return r.json()

    def send(path, data, token=None, root=base, rev=None):
        return client.request(
            "PATCH" if path.startswith("/events/") else "POST",
            root + path,
            headers={"Idempotency-Key": token or uuid4().hex},
            json=dict(expected_revision=rev or revision, business_date=DAY) | data,
        )

    def post(path, **data):
        nonlocal revision
        r = send(path, data)
        assert r.status_code == 200, (path, r.status_code, r.headers.get("x-request-id"))
        revision += 1
        assert r.json()["revision"] == revision
        return r.json()["affected"]

    def stock(root=base, **params):
        r = read("/inventory", root, ingredient_id=1, **params)
        assert r["context"]["revision"] == (revision if root == base else 1)
        return Decimal(r["items"][0]["closing"])

    def advice():
        return read("/inventory/reorder", ingredient_id=1, review_days=1)["items"][0]

    ingredient = post("/ingredients", name="Test material", unit_id=1)["ingredient"][0]
    supplier = post("/suppliers", code="Test supplier")["supplier"][0]
    post(
        "/stock-policies",
        outlet_id=1,
        ingredient_id=ingredient,
        supplier_id=supplier,
        lead_days=2,
        review_days=1,
        safety_qty=0,
        pack_qty=20,
    )
    assert send("/ingredients", dict(name="Test material", unit_id=1)).status_code == 409
    original = stock(ref)
    historical = stock(as_of="2024-01-27")
    assert stock() == original and advice()["packs"] == 1
    assert send("/suppliers", dict(code="Denied"), root=ref).status_code == 403
    assert client.get(base + "/inventory", params={"ingredient_id": 999999}).status_code == 404
    assert client.get(base + "/inventory", params={"as_of": "2023-12-31"}).status_code == 422
    assert read("/inventory/reorder", as_of="2024-01-27")["items"][0]["daily"] is None
    assert read("/inventory/stockouts", start="2024-01-01", end=SPAN["end"])["items"]
    assert read("/inventory/movements", grain="week", **SPAN)["items"]
    assert read("/waste/analysis", grain="month", **SPAN)["items"]
    order = post("/purchases", policy_id=1, ordered_qty="500", agreed_cost="1", due_on=SPAN["end"])
    assert stock() == original and Decimal(advice()["due"]) == 500
    line = order["purchase_line"][0]
    receive = dict(purchase_line_id=line, qty="400", unit_cost="1", expiry_date="2024-02-01")
    key = uuid4().hex
    res = send("/receipts", receive, key)
    assert res.status_code == 200
    revision += 1
    lot = res.json()["affected"]["stock_lot"][0]
    assert send("/receipts", receive, key, rev=revision - 1).json()["replayed"]
    assert send("/receipts", receive | dict(qty="1"), key).status_code == 409
    assert send("/receipts", receive).status_code == 409
    assert stock() == original + 400 and advice()["packs"] == 0
    buys = read("/purchases", ingredient_id=1, **SPAN)["items"][0]
    assert buys["partial"] == 1 and Decimal(buys["outstanding"]) == 100
    assert send("/adjustments", dict(lot_id=lot, qty=401, reason="shrinkage")).status_code == 409
    with ThreadPoolExecutor(2) as pool:
        results = list(
            pool.map(
                lambda _: send("/adjustments", dict(lot_id=lot, qty=1, reason="shrinkage")),
                range(2),
            )
        )
    assert sorted(r.status_code for r in results) == [200, 409]
    revision += 1
    assert stock() == original + 399
    lost = Decimal(read("/waste/analysis", **SPAN)["cost"])
    post("/waste", stage="raw", lot_id=lot, qty=2, reason="damage")
    assert stock() == original + 397
    assert Decimal(read("/waste/analysis", **SPAN)["cost"]) == lost + 2
    book = dict(
        event_type="office",
        outlet_id=1,
        service_date=DAY,
        expected_guests=2,
        menu=[dict(dish_id=1, planned_portions=1)],
    )
    key = post("/events", **book)["event"][0]
    path = f"/events/{key}"
    post(path, action="confirm")
    assert Decimal(advice()["reserved"]) == 90
    post(path, action="amend", portions=dict(dish_id=1, planned_portions=2))
    assert Decimal(advice()["reserved"]) == 180
    assert Decimal(read(path + "/plan", as_of=DAY)["items"][0]["required"]) == 180
    assert stock() == original + 397
    post(path, action="cancel")
    assert Decimal(advice()["reserved"]) == 0
    assert send(path, dict(action="confirm")).status_code == 409
    key = post("/events", **book)["event"][0]
    path = f"/events/{key}"
    post(path, action="confirm")
    batch = post("/preparations", recipe_id=1, outlet_id=1, event_id=key, prepared_portions=2)[
        "prep_batch"
    ][0]
    assert stock() == original + 217 and Decimal(advice()["reserved"]) == 0
    assert (
        send("/waste", dict(stage="prepared", batch_id=batch, qty=3, reason="surplus")).status_code
        == 409
    )
    post("/waste", stage="prepared", batch_id=batch, qty=1, reason="surplus")
    post("/expenses", kind="transport", amount=12, outlet_id=1, event_id=key)
    ticket = post(
        "/orders",
        outlet_id=1,
        event_id=key,
        ticket_key="test-bill",
        discount=5,
        lines=[dict(dish_id=1, qty=1, unit_price=100, tax_amount=0)],
    )
    order_id = ticket["sales_order"][0]
    line = ticket["order_line"][0]
    post(
        "/servings",
        order_id=order_id,
        actual_guests=1,
        allocations=[dict(line_id=line, batch_id=batch, served_portions=1)],
    )
    post(f"/orders/{order_id}/refunds", line_id=line, amount=10, credit_key="test-credit")
    assert (
        send(
            f"/orders/{order_id}/refunds", dict(line_id=line, amount=90, credit_key="too-much")
        ).status_code
        == 409
    )
    result = read(path + "/result")["items"][0]["result"]
    assert Decimal(result["revenue"]) == 85 and Decimal(result["expenses"]) == 12
    assert Decimal(result["served_cost"]) == Decimal(result["prepared_loss"])
    assert Decimal(result["contribution"]) == 73 - 2 * Decimal(result["served_cost"])
    assert stock() == original + 217 and stock(ref) == original
    with ThreadPoolExecutor(2) as pool:
        attempts = list(
            pool.map(
                lambda _: send(
                    "/preparations", dict(recipe_id=1, outlet_id=1, prepared_portions=1)
                ),
                range(2),
            )
        )
    assert sorted(r.status_code for r in attempts) == [200, 409]
    revision += 1
    assert stock() == original + 127 and stock(ref) == original
    assert stock(as_of="2024-01-27") == historical
    assert client.get(base + "/inventory", params=dict(revision=1)).status_code == 409
