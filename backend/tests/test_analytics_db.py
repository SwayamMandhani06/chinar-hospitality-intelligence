"""Real promotion, RLS and authenticated HTTP in a disposable database."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from disposable import disposable
from scripts.analytics_reference import check, reference
from scripts.hospitality.files import DATA
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from sqlalchemy import text
from test_etl_db import public_releases as public_releases
from test_resources import AUTH, BASE, build, live

from alembic import command
from app.analytics import queries
from app.analytics.schemas import Overview
from app.etl import pipeline, source, storage

pytestmark = pytest.mark.integration


def test_live_analytics(tmp_path, request):
    a1, a2 = request.getfixturevalue("public_releases")
    shutil.copyfile(DATA / "manifests/B-small.json", source.DATA / "manifests/B-small.json")
    generate(Config(), tmp_path / "small")
    small = source.release("B-small", tmp_path / "small")
    control = reference(small)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        for src in (a1, a2, small):
            storage.register(engines["owner"], src, engine.url.username)
        for src in (a1, a2):
            pipeline.run(engine, src)
        app = build(engine)
        app.state.settings.operator_releases = ["A1", "A2", "B-small"]
        root = BASE + "/" + small.scope
        span = dict(start="2024-01-01", end="2024-01-29")
        with live(app) as client:
            client.headers.update(AUTH)

            def get(path, **extra):
                response = client.get(root + path, params=span | extra)
                assert response.status_code == 200, response.text[:250]
                return response.json()

            def read_public(src):
                response = client.get(
                    BASE + "/" + src.scope + "/sales/trends",
                    params=dict(start="2024-01-01", end="2024-01-04"),
                )
                assert response.status_code == 200
                return response.json()["periods"]

            before = read_public(a2)
            assert [p["coverage"] for p in before] == ["observed", "missing", "observed"]
            assert [p["measures"][0]["value"] for p in before] == ["0.000000", None, "0.000000"]
            first = read_public(a1)[0]
            assert {m["id"]: Decimal(m["value"]) for m in first["measures"]} == {
                "receipts": 2,
                "accepted_items": 1,
                "without_items": 1,
            }
            for src in (a1, a2):
                assert (
                    client.get(BASE + "/" + src.scope + "/profitability", params=span).status_code
                    == 422
                )
            assert client.get(root + "/overview", params=span).status_code == 409
            assert pipeline.run(engine, small)["status"] == "committed"
            total = check(get("/overview")["periods"][0], control["total"])
            assert total["K10"] is not None and total["K30.discount"] is not None
            assert read_public(a2) == before
            assert client.get(root + "/overview", params=span | dict(revision=0)).status_code == 409
            assert (
                client.get(root + "/overview", params=span | dict(outlet_id=9999)).status_code
                == 404
            )
            with ThreadPoolExecutor(3) as pool:
                paths = [
                    root + "/overview",
                    BASE + "/" + a1.scope + "/overview",
                    BASE + "/" + a2.scope + "/overview",
                ]
                results = list(pool.map(lambda url: client.get(url, params=span).json(), paths * 3))
                for index, item in enumerate(results):
                    assert item["context"]["dataset_id"] == (small, a1, a2)[index % 3].scope
                    ids = {m["id"] for m in item["periods"][0]["measures"]}
                    assert ("K03" in ids) == (index % 3 == 0)
            for group in ("outlet", "segment"):
                for p in get("/profitability", group=group)["periods"]:
                    check(p, control[group + "/" + p["key"]], operating=group == "outlet")
                    filters = {group if group == "segment" else "outlet_id": p["key"]}
                    check(
                        get("/overview", **filters)["periods"][0],
                        control[group + "/" + p["key"]],
                        operating=group == "outlet",
                    )
            for group in ("dish", "category"):
                periods = get("/sales/menu", group=group, limit=200)["periods"]
                assert periods
                for p in periods:
                    check(p, control[group + "/" + p["key"]], tickets=False, operating=False)
                sample = periods[0]["key"]
                p = get("/overview", **{group + "_id": sample})["periods"][0]
                check(p, control[group + "/" + sample], tickets=False, operating=False)
            for p in get("/sales/trends")["periods"]:
                check(p, control["day/" + p["key"]])
            for grain in ("week", "month", "quarter", "year"):
                periods = get("/sales/trends", grain=grain)["periods"]
                assert sum(
                    Decimal(m["value"]) for p in periods for m in p["measures"] if m["id"] == "K03"
                ) == Decimal(total["K03"])
            assert any(p["peak"] for p in get("/sales/peaks")["periods"])
            assert get("/insights", start="2024-01-15")["insight"]
            assert get("/profitability", group="expense")["periods"]
            ticket = client.get(root + "/orders/1").json()
            assert "customer_id" not in ticket and "lines" in ticket
            assert (
                get("/overview", status="cancelled")["periods"][0]["measures"][0]["id"]
                == "K30.cancelled"
            )
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT count(*) FROM sales_order")) == 0


def test_postgres_split_credits(monkeypatch):
    # SQL constants cover states the immutable B importer cannot generate.
    # No physical relation, grant or reference release is altered.
    fixture = """
        sales_order(id,business_date,ordered_on,status,segment,event_id) AS (VALUES
            (1,date '2024-01-01',date '2024-01-01','completed','catering',8),
            (2,date '2024-01-01',date '2024-01-01','completed','catering',8),
            (3,date '2024-01-02',date '2024-01-01','cancelled','restaurant',NULL),
            (4,date '2024-01-02',date '2024-01-02','completed','restaurant',NULL)),
        dish(id,unit_price) AS (VALUES (1,999)),
        order_line(id,order_id,dish_id,qty,gross_amount,unit_price,discount_amount,tax_amount,
                   cost_basis,actual_food_cost) AS (VALUES
            (1,1,1,2,50,25,5,2,'batch',NULL),
            (2,1,1,1,50,50,5,2,'actual',16),
            (3,2,1,1,50,50,0,3,'actual',16),
            (4,4,1,1,50,50,0,3,'batch',NULL)),
        refund(line_id,status,amount,posted_at) AS (VALUES
            (1,'posted',5,date '2024-01-01'),(1,'posted',15,date '2024-02-01'),
            (2,'pending',20,date '2024-01-01'),(2,'void',10,date '2024-01-01'),
            (3,'posted',50,date '2024-02-02')),
        serving(line_id,batch_id,served_portions) AS (VALUES (1,1,1),(1,2,1)),
        prep_batch(id,food_cost,prepared_portions) AS (VALUES (1,24,3),(2,16,2))
    """
    original = queries.execute

    def execute(session, q, sql):
        sql = sql.strip()
        return original(
            session, q, "WITH " + fixture + (", " + sql[5:] if sql.startswith("WITH ") else sql)
        )

    monkeypatch.setattr(queries, "execute", execute)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        with engines["runtime"].connect() as conn:
            q = Overview(start="2024-01-01", end="2024-01-02")
            r = queries.sales(conn, q)["total"]
            assert (r["orders"], r["lines"], r["quantity"], r["cancelled"]) == (2, 3, 4, 1)
            assert (r["gross"], r["discount"], r["refund"], r["tax"]) == (150, 10, 70, 7)
            assert r["cogs"] == 48 and r["full_refunds"] == 1 and r["refunded"] == 2
            q = Overview(start="2024-01-02", end="2024-01-03")
            r = queries.sales(conn, q)["total"]
            assert r["refund"] == 0 and r["cogs"] is None
