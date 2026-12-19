"""Local verification with ephemeral HTTP credentials. Print aggregate evidence only."""

import argparse
import hashlib
import logging
import platform
import secrets
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
from statistics import median
from unittest.mock import patch

import httpx
import uvicorn
from scripts.analytics_reference import check, reference
from scripts.api_data import inspect, report
from sqlalchemy import event, text

from app.config import Settings
from app.database import open_engine, scoped_session
from app.etl import storage
from app.etl.source import release
from app.main import create_app


@contextmanager
def server(engine, settings, codes):
    token = secrets.token_urlsafe(32)
    settings = settings.model_copy(
        update={
            "operator_sha256": hashlib.sha256(token.encode()).hexdigest(),
            "operator_releases": codes,
        }
    )
    app = create_app(settings, lambda _: engine)
    access_logger = logging.getLogger("uvicorn.access")
    with socket.socket() as sock, patch.object(access_logger, "disabled", True):
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(app, log_config=None)
        api = uvicorn.Server(config)
        thread = threading.Thread(
            target=api.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            deadline = time.monotonic() + 20
            while thread.is_alive() and not api.started and time.monotonic() < deadline:
                time.sleep(0.05)
            assert api.started
            with httpx.Client(
                base_url=f"http://127.0.0.1:{sock.getsockname()[1]}/api/v1/",
                headers={"Authorization": "Bearer " + token},
                timeout=120,
                trust_env=False,
            ) as client:
                yield client
        finally:
            api.should_exit = True
            thread.join(15)
            assert not thread.is_alive()


def window(src):
    first, last = src.meta["date_coverage"]
    return dict(
        start=first, end=str(date.fromisoformat(last) + timedelta(days=1)), revision=1
    )


def get(client, src, path, params):
    url = "datasets/" + src.scope + path if src else "datasets"
    response = client.get(url, params=params)
    assert response.status_code == 200, (
        src.code if src else "catalogue",
        path,
        response.status_code,
        response.headers.get("x-request-id"),
    )
    data = response.json()
    if src:
        assert (
            data["context"]["dataset_id"] == src.scope
            and data["context"]["revision"] == 1
        )
    return data, response


def overview_checks(client, sources):
    """Finish both probes even if one release fails, then enforce every assertion."""
    def probe(src):
        try:
            _, response = get(client, src, "/overview", window(src))
        except AssertionError as failure:
            print(mode, src.code, "overview failed", failure, flush=True)
            return failure
        print(
            mode, src.code, "overview", response.status_code,
            response.headers.get("x-request-id"),
            round(response.elapsed.total_seconds() * 1000, 1), "ms", flush=True,
        )
        return None

    mode = "sequential"
    results = [probe(src) for src in sources]
    mode = "concurrent"
    with ThreadPoolExecutor(2) as pool:
        results.extend(pool.map(probe, sources * 2))
    failures = [result for result in results if result is not None]
    if failures:
        raise ExceptionGroup("Overview verification failed", failures)


def explain(session, statements):
    def nodes(plan):
        yield plan
        for child in plan.get("Plans", []):
            yield from nodes(child)

    assert statements
    for index, (sql, params) in enumerate(statements, 1):
        info = (
            session.connection()
            .exec_driver_sql("EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) " + sql, params)
            .scalar_one()[0]
        )
        root = info["Plan"]
        operations = sorted(
            {
                n["Node Type"]
                + " "
                + n.get("Strategy", "")
                + " "
                + n.get("Index Name", "")
                for n in nodes(root)
            }
        )
        blocks = ("Shared Hit", "Shared Read", "Temp Read", "Temp Written")
        print(
            "SQL",
            index,
            "plan/execute ms",
            info["Planning Time"],
            info["Execution Time"],
            "shared hit/read, temp read/write",
            *(root.get(k + " Blocks", 0) for k in blocks),
            "nodes",
            operations,
        )


def benchmark(client, engine, src):
    span = window(src)
    end = date.fromisoformat(span["end"])
    recent = span | dict(start=str(end - timedelta(days=14)))
    cases = [
        ("catalogue", None, "", {}),
        ("orders", src, "/records/sales-order", recent | dict(limit=50)),
        ("history", src, "/imports", dict(limit=50)),
        ("movements", src, "/records/movement", dict(limit=50)),
        ("summary", src, "/overview", span),
        ("monthly", src, "/sales/trends", span | dict(grain="month")),
        ("outlets", src, "/profitability", span | dict(group="outlet")),
        ("menu", src, "/sales/menu", span | dict(rank="revenue", limit=10)),
        (
            "category",
            src,
            "/sales/menu",
            span | dict(group="category", rank="gross_profit"),
        ),
        ("profit", src, "/profitability", span),
        ("comparison", src, "/overview", recent),
        ("peaks", src, "/sales/peaks", span | dict(group="hour")),
    ]
    for label, target, path, params in cases:
        queries = []

        def record(
            conn, cursor, statement, parameters, context, executemany, captured=queries
        ):
            if "GROUP BY" in statement.upper() and not executemany:
                captured.append((statement, parameters))

        event.listen(engine, "before_cursor_execute", record)
        try:
            get(client, target, path, params)
        finally:
            event.remove(engine, "before_cursor_execute", record)
        durations = []
        for _ in range(5):
            data, response = get(client, target, path, params)
            durations.append(round(response.elapsed.total_seconds() * 1000, 3))
        rows = next(
            len(data[key]) for key in ("items", "datasets", "periods") if key in data
        )
        print(
            src.code,
            "revision 1",
            label,
            path,
            params,
            "HTTP 200 x5 after 1 warmup",
            "rows/bytes",
            rows,
            len(response.content),
            "ms",
            durations,
            "median",
            median(durations),
        )
        if path and not path.startswith(("/imports", "/records")):
            with storage.runtime(engine, src) as session:
                explain(session, queries)


def reconcile(client, src):
    controls = reference(src)
    span = window(src)

    def periods(path, **kwargs):
        return get(client, src, path, span | kwargs)[0]["periods"]

    values = check(periods("/overview")[0], controls["total"])
    print("SIMULATED INR", src.code, span, values)
    for grain in ("day", "month"):
        rows = periods("/sales/trends", grain=grain)
        for row in rows:
            key = row["key"] if grain == "day" else row["key"][:7]
            check(row, controls[grain + "/" + key])
        assert sum(
            Decimal(m["value"]) for p in rows for m in p["measures"] if m["id"] == "K03"
        ) == Decimal(values["K03"])
    for group in ("segment", "outlet", "dish", "category"):
        menu = group in ("dish", "category")
        rows = (
            periods("/sales/menu", group=group, limit=200)
            if menu
            else periods("/profitability", group=group)
        )
        assert rows
        for p in rows:
            check(
                p,
                controls[group + "/" + p["key"]],
                tickets=not menu,
                operating=group == "outlet",
            )
        for k in ("K01", "K02", "K03", "K29", "K30.discount", "K30.refund"):
            assert sum(
                Decimal(m["value"]) for p in rows for m in p["measures"] if m["id"] == k
            ) == Decimal(values[k])
        assert all(
            next(m["value"] for m in p["measures"] if m["id"] == "K10") is None
            for p in rows
            if group != "outlet"
        )
    expenses = periods("/profitability", group="expense")
    assert sum(
        Decimal(m["value"]) for p in expenses for m in p["measures"] if m["id"] == "K33"
    ) == Decimal(values["K33"])
    start = date.fromisoformat(span["start"])
    recent = span | dict(
        start=str(start + timedelta(days=1)), end=str(start + timedelta(days=2))
    )
    insight = get(client, src, "/insights", recent)[0]
    check(insight["periods"][0], controls["day/" + recent["start"]])
    check(insight["comparison"]["prior"], controls["day/" + span["start"]])
    orders = get(
        client, src, "/records/sales-order", dict(status="completed", limit=5)
    )[0]["items"]
    assert orders
    for ticket in orders:
        detail = get(client, src, "/orders/" + str(ticket["id"]), dict(revision=1))[0]
        for name in ("gross", "discount", "tax"):
            assert sum(
                Decimal(line[name + "_amount"]) for line in detail["lines"]
            ) == Decimal(ticket[name])
    print(src.code, "independent source, grouped and individual ticket checks passed")


def public_checks(client, engine, src):
    span = window(src)
    data, _ = get(client, src, "/sales/trends", span | dict(grain="day"))
    assert (
        client.get("datasets/" + src.scope + "/profitability", params=span).status_code
        == 422
    )
    with storage.runtime(engine, src) as s:
        if src.code == "A1":
            sql = "SELECT count(*) FROM source_row WHERE outcome='quarantined'"
            assert storage.scalar(s, sql) == 501163
            assert all(
                {m["id"] for m in p["measures"]}
                == {"receipts", "accepted_items", "without_items"}
                for p in data["periods"]
            )
            for metric, table in (
                ("receipts", "receipt_observation"),
                ("accepted_items", "item_observation"),
            ):
                counted = sum(
                    Decimal(m["value"])
                    for p in data["periods"]
                    for m in p["measures"]
                    if m["id"] == metric and m["value"] is not None
                )
                assert counted == storage.scalar(s, f"SELECT count(*) FROM {table}")
            get(client, src, "/records/receipt-observation", dict(limit=50))
        else:
            row = s.execute(
                text("""SELECT count(*),count(DISTINCT business_date),
                count(*) FILTER(WHERE servings=0) FROM daily_demand""")
            ).one()
            assert tuple(row) == (5320, 760, 56)
            assert sum(p["coverage"] == "missing" for p in data["periods"]) == 5
            assert all(p["measures"][0]["id"] == "K29" for p in data["periods"])
    print(src.code, "public evidence restrictions passed", span)


def main():
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--initialize-missing", action="store_true")
    args = parser.parse_args()
    codes = ["B-small"] + (["A1", "A2", "B-full"] if args.full else [])
    settings = Settings()
    assert (
        settings.app_env,
        settings.db_host,
        settings.db_port,
        settings.postgres_db,
        settings.db_driver,
        settings.db_user,
    ) == ("development", "127.0.0.1", 5433, "chinar_dev", "psycopg", "chinar_app")
    sources = [release(code) for code in codes]
    for src in sources:
        src.verify()
    print(platform.system(), platform.machine(), platform.python_version(), codes)
    engine = open_engine(settings)
    try:
        ready = inspect(settings)
        missing = []
        if ready:
            report(engine)
        for src in sources:
            revision = None
            if ready:
                with scoped_session(engine, src.scope) as session:
                    revision = session.scalar(text("SELECT revision FROM dataset"))
            if not revision:
                missing.append(src.code)
        if missing:
            print(
                "Missing releases. Run python -m scripts.api_data --initialize",
                *missing,
                flush=True,
            )
            if not args.initialize_missing:
                raise RuntimeError("Use -InitializeMissing after checking local roles")
            subprocess.run(
                [sys.executable, "-m", "scripts.api_data", "--initialize", *missing],
                check=True,
            )
        assert inspect(settings)
        report(engine)
        for src in sources:
            with storage.runtime(engine, src) as s:
                assert storage.receipt(s, src)
                tables = (
                    "sales_order",
                    "order_line",
                    "serving",
                    "expense",
                    "refund",
                    "movement",
                    "daily_demand",
                    "receipt_observation",
                    "item_observation",
                )
                print(
                    src.code,
                    storage.scalar(s, "SHOW server_version"),
                    "committed rows",
                    {t: storage.scalar(s, f"SELECT count(*) FROM {t}") for t in tables},
                )
        with server(engine, settings, codes) as client:
            assert client.get("ready").status_code == 200
            overview_checks(client, sources)
            for src in sources:
                if src.code.startswith("B"):
                    reconcile(client, src)
                else:
                    public_checks(client, engine, src)
            benchmark(client, engine, sources[-1])
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
