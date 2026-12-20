from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from disposable import disposable
from scripts.verify_analytics import server
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from starlette.requests import Request
from test_api import config
from test_forecast_db import fixture_sources

from alembic import command
from app.customers.analytics import statement, window
from app.customers.registry import train
from app.etl import pipeline, storage
from app.operations.commands import Credit
from app.operations.transaction import execute

pytestmark = pytest.mark.integration


def test_customer_lifecycle(tmp_path, monkeypatch):
    ref, work = fixture_sources(tmp_path, monkeypatch, days=185)
    end = date.fromisoformat(work.meta["date_coverage"][1]) + timedelta(days=1)
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        engine = engines["runtime"]
        for src in (ref, work):
            storage.register(engines["owner"], src, engine.url.username)
            assert pipeline.run(engine, src)["status"] == "committed"
            assert train(engine, src, end)[0] == 1
            with storage.runtime(engine, src) as s:
                assert s.scalar(text("SELECT count(*) FROM segment_assignment")) >= 50
        with patch("app.customers.registry.evaluate", side_effect=RuntimeError("private")):
            with pytest.raises(RuntimeError, match="recorded"):
                train(engine, work, end)
        with pytest.raises(DBAPIError), storage.runtime(engine, ref) as s:
            s.execute(text("DELETE FROM segment_assignment"))
        with engine.connect() as conn:
            assert not conn.scalar(text("SELECT count(*) FROM segment_assignment"))
            q = window(end)
            fixture = """WITH sales_order(id,customer_id,business_date,outlet_id,channel,
              segment,status) AS (VALUES
              (1,1,:start,1,'catering','catering','completed'),
              (2,1,:start,1,'delivery','restaurant','cancelled'),
              (3,2,:end,1,'delivery','restaurant','completed')),
            dish(id,category_id) AS (VALUES (1,1)),
            order_line(id,order_id,dish_id,qty,gross_amount,unit_price,discount_amount) AS
              (VALUES (1,1,1,1,100,100,10),(2,1,1,1,20,20,0),(3,2,1,1,10,10,0),(4,3,1,1,10,10,0)),
            refund(line_id,status,amount,posted_at) AS
              (VALUES (1,'posted',20,timestamptz '2024-02-01 00:00+05:30'),
              (1,'posted',50,timestamptz '2025-02-01 00:00+05:30'),
              (1,'pending',60,timestamptz '2024-02-01 00:00+05:30'),
              (2,'posted',25,timestamptz '2024-02-01 00:00+05:30')) """
            assert sorted(
                r.net for r in conn.execute(text(fixture + statement(q)), q.model_dump())
            ) == [0, 70]
        with storage.runtime(engine, work) as session:
            order, line, customer = session.execute(
                text("""
                SELECT o.id,l.id,o.customer_id FROM sales_order o
                JOIN order_line l ON o.id=l.order_id
                WHERE o.status='completed' AND o.customer_id IS NOT NULL
                AND o.business_date>=:start AND l.gross_amount-l.discount_amount>1
                AND NOT EXISTS (SELECT 1 FROM refund r WHERE r.line_id=l.id)
                ORDER BY l.id LIMIT 1"""),
                {"start": q.start},
            ).one()
        engine.dispose()
        base = "datasets/" + work.scope
        path = "/customers/segments"
        with server(engine, config(app_env="development"), [ref.code, work.code]) as client:

            def current(scope):
                return client.get(
                    "datasets/" + scope + path, params={"end": end.isoformat()}
                ).json()

            assert current(work.scope)["runs"][0]["status"] == "current"
            assert client.get(base + path + "/history/2").json()["runs"][0]["outcome"] == "failed"
            assert client.get("datasets/" + ref.scope + path + "/history/2").status_code == 404
            r = client.post(
                base + f"/orders/{order}/refunds",
                headers={"Idempotency-Key": uuid4().hex},
                json=dict(
                    expected_revision=1,
                    business_date=work.meta["date_coverage"][1],
                    line_id=line,
                    amount=1,
                    credit_key="customer-credit",
                ),
            )
            # Production refuses credits against seed orders. No live command accepts
            # customer_id, so append a fixture only within this disposable database.
            assert r.status_code == 403

            def fixture_credit(writer, body):
                writer.create(
                    "refund",
                    line_id=body.line_id,
                    credit_key=body.credit_key,
                    amount=body.amount,
                    status="posted",
                    posted_at=writer.at,
                )

            token = uuid4().hex
            request = Request(
                dict(
                    type="http",
                    query_string=b"",
                    app=SimpleNamespace(state=SimpleNamespace(engine=engine)),
                    headers=[(b"idempotency-key", token.encode())],
                )
            )
            request.state.sources = [work]
            request.state.request_id = uuid4().hex
            credit = Credit(
                expected_revision=1,
                business_date=work.meta["date_coverage"][1],
                line_id=line,
                amount=1,
                credit_key="fixture-credit",
            )
            assert execute(request, work.scope, credit, token, fixture_credit).revision == 2
            assert current(work.scope)["reason"] == "STALE"
            assert current(ref.scope)["runs"][0]["status"] == "current"
            assert train(engine, work, end)[0] == 3
            assert current(work.scope)["runs"][0]["revision"] == 2
            assert client.get(base + path + "/history/1").json()["runs"][0]["status"] == "stale"
        with storage.runtime(engine, work) as session:
            before, after = session.execute(
                text("""SELECT monetary,orders,days FROM segment_assignment
                WHERE customer_id=:customer ORDER BY segment_run_id"""),
                {"customer": customer},
            ).all()
            assert before.monetary - after.monetary == 1 and before[1:] == after[1:]
