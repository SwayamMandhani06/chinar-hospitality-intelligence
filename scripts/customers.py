"""Operator verification, never an HTTP fit. Print aggregate evidence only."""

import argparse
import tracemalloc
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from time import perf_counter

import numpy as np
from scripts.api_data import inspect
from scripts.customer_reference import controls
from scripts.forecasting import inspect_releases, upgrade
from scripts.verify_analytics import server
from sklearn.metrics import adjusted_rand_score
from sqlalchemy import text

from app.analytics.queries import sales
from app.analytics.schemas import Overview
from app.config import Settings
from app.customers.analytics import Period, extract, statement, window
from app.customers.clustering import drift, evaluate
from app.customers.registry import latest, train
from app.database import open_engine
from app.etl import storage
from app.etl.source import CHINAR_WORK, RELEASES, WORK, catalogue


def period(src):
    a, b = map(date.fromisoformat, src.meta["date_coverage"])
    end = b + timedelta(days=1)
    return window(end) if (end - a).days >= 180 else Period(start=a, end=end)


def reconcile(features, summary, cells, expected):
    source, totals, base, buyers = expected
    assert features == source and all(summary[k] == v for k, v in totals.items())
    assert summary["returning"] == len(source) - totals["new"]
    assert Decimal(summary["aov"]) == round(
        totals["identified_revenue"] / totals["identified_orders"], 6
    )
    assert Decimal(summary["top_pct"]) == round(
        100 * totals["top_revenue"] / totals["identified_revenue"], 6
    )
    for cell in cells:
        cohort = cell["cohort"].isoformat()
        count = buyers[cohort, cell["month"].isoformat()]
        assert cell["initial"] == base[cohort] and cell["buyers"] == count
        if cell["complete"] and cell["month"] > cell["cohort"]:
            assert Decimal(cell["retention_pct"]) == round(Decimal(100 * count) / base[cohort], 6)
    assert sum(c["revenue"] for c in cells) == totals["identified_revenue"]
    print("Independent source controls matched", len(features), "customers", len(cells), "cells")


def replay(engine, src, end, rid, features):
    evidence, labels = evaluate(features)
    engine.dispose()
    with storage.runtime(engine, src) as s:
        row = latest(s, end)
        assert row.id == rid and row.evidence["selected"] == evidence["selected"]
        records = s.execute(
            text("""SELECT customer_id,days,orders,monetary,cluster
            FROM segment_assignment WHERE segment_run_id=:rid"""),
            dict(rid=rid),
        ).all()
        assert len(records) == len(labels)
        if labels:
            assert {i: (r, f, m) for i, r, f, m, _ in records} == features
            assert (
                adjusted_rand_score(
                    [labels[r.customer_id] for r in records], [r.cluster for r in records]
                )
                == 1
            )
            for p in row.evidence["profiles"]:
                members = [r.monetary for r in records if r.cluster == p["cluster"]]
                assert len(members) == p["count"] and sum(members) == Decimal(p["revenue"])
        for a, b in zip(evidence["candidates"], row.evidence["candidates"], strict=True):
            assert a["k"] == b["k"] and a["reason"] == b["reason"]
            for key in ("ari", "silhouette", "inertia", "davies_bouldin", "calinski_harabasz"):
                if key in a:
                    assert np.isclose(a[key], b[key], rtol=1e-7, atol=1e-9)
        print("Replayed", rid, row.outcome, row.evidence)


def analyze(engine, src, q, fit=False, oracle=False):
    with storage.runtime(engine.execution_options(isolation_level="REPEATABLE READ"), src) as s:
        assert storage.receipt(s, src)
        t = perf_counter()
        totals, _, cells, features = extract(s, q)
        print(
            src.code,
            q,
            "summary, RFM, behaviour and cohorts seconds",
            perf_counter() - t,
            totals,
            "cohort cells",
            len(cells),
        )
        p = s.scalar(text("EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) " + statement(q)), q.model_dump())[
            0
        ]
        print(
            "Plan ms",
            p["Execution Time"],
            "node",
            p["Plan"]["Node Type"],
            "temp blocks",
            p["Plan"]["Temp Written Blocks"],
        )
        if oracle and q.end == period(src).end:
            old = window(q.end - timedelta(days=90))
            print("90-day comparison", drift(extract(s, old)[3], features))
        if q.end == period(src).end:
            row = sales(s, Overview(**q.model_dump()))["total"]
            assert totals["total_revenue"] == row["gross"] - row["discount"] - row["refund"]
            assert totals["identified_orders"] + totals["anonymous_orders"] == row["orders"]
    if oracle:
        reconcile(features, totals, cells, controls(q.end))
    if fit:
        tracemalloc.start()
        try:
            rid, seconds = train(engine, src, q.end)
            print(
                "Persistence seconds",
                seconds,
                "Python peak bytes",
                tracemalloc.get_traced_memory()[1],
            )
        finally:
            tracemalloc.stop()
        replay(engine, src, q.end, rid, features)
    return totals


def live(engine, cfg, totals, full):
    codes = ["A1", "A2", "B-small", WORK] + (["B-full"] if full else [])

    def read(code, path):
        src = catalogue(code)
        q = period(src) if code.startswith("B-") else period(catalogue("B-small"))
        params = dict(start=q.start.isoformat(), end=q.end.isoformat())
        if path == "segments":
            del params["start"]
        elif path.startswith("segments/"):
            params = {}
        r = client.get("datasets/" + src.scope + "/customers/" + path, params=params)
        print(
            code,
            path,
            r.status_code,
            round(r.elapsed.total_seconds() * 1000, 2),
            "ms",
            r.headers.get("x-request-id"),
        )
        assert r.status_code == 200
        data = r.json()
        assert data["context"]["dataset_id"] == src.scope
        assert not any(
            k in r.text.lower() for k in ('"phone"', '"email"', '"address"', '"pseudonym"')
        )
        if code.startswith("A"):
            assert data["reason"] == "NO_STABLE_IDENTITY"
        elif path in {"summary", "rfm"}:
            assert data["totals"]["active"] == totals[code]["active"]
            assert (
                Decimal(data["totals"]["identified_revenue"]) == totals[code]["identified_revenue"]
            )
            if path == "summary":
                assert data["cohorts"] or not totals[code]["active"]
            else:
                assert data["buyers"] or not totals[code]["active"]
        return data

    with server(engine, cfg, codes) as client:
        base = "datasets/" + catalogue("B-small").scope + "/customers/"
        assert (
            client.get(
                base + "segments/history", headers={"Authorization": "Bearer invalid"}
            ).status_code
            == 401
        )
        for code in codes:
            for path in ("summary", "rfm", "segments", "segments/history"):
                data = read(code, path)
                if full and code == "B-full" and path == "segments":
                    run = data["runs"][0]
                    assert run["status"] == "current"
                    assert read(code, "segments/history/" + str(run["id"]))["runs"][0] == run
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda c: read(c, "summary"), (codes + codes)[:8]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upgrade", action="store_true")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--chinar", action="store_true")
    parser.add_argument("--end", type=date.fromisoformat)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Assertions required")
    if args.source_only:
        assert args.full and not args.upgrade
        features, summary, _, _ = controls(args.end or period(catalogue("B-full")).end)
        end = args.end or period(catalogue("B-full")).end
        print("Simulated CSV only", summary, evaluate(features)[0])
        if not args.end:
            print("90-day comparison", drift(controls(end - timedelta(days=90))[0], features))
        return
    cfg = Settings()
    assert (cfg.db_host, cfg.db_port, cfg.postgres_db, cfg.db_user, cfg.app_env) == (
        "127.0.0.1",
        5433,
        "chinar_dev",
        "chinar_app",
        "development",
    )
    if args.upgrade:
        upgrade(cfg)
    assert inspect(cfg)
    engine = open_engine(cfg)
    try:
        inspect_releases(engine)
        forecasts = {}
        for code in (*RELEASES, WORK):
            with storage.runtime(engine, catalogue(code)) as s:
                forecasts[code] = s.scalar(text("SELECT count(*) FROM forecast_run"))
                print(
                    code,
                    "forecast runs",
                    forecasts[code],
                    "customers",
                    s.scalar(text("SELECT count(*) FROM customer")),
                )
        assert forecasts["A2"] >= 16 and forecasts["B-full"] >= 140
        totals = {}
        for code in ("B-small", WORK):
            src = catalogue(code)
            totals[code] = analyze(engine, src, period(src))
        if args.chinar:
            src = catalogue(CHINAR_WORK)
            q = window(args.end) if args.end else period(src)
            totals[src.code] = analyze(engine, src, q, fit=True, oracle=False)
            return
        if args.full:
            src = catalogue("B-full")
            q = window(args.end) if args.end else period(src)
            totals[src.code] = analyze(engine, src, q, fit=True, oracle=True)
            if q.end != period(src).end:
                return
        live(engine, cfg, totals, args.full)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
