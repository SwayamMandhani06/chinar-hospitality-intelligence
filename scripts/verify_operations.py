"""Read-only host verification. Mutations run exclusively in the disposable pytest suite."""

import argparse
import platform
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from statistics import median

from scripts.analytics_reference import check, reference
from scripts.api_data import inspect, report
from scripts.operations_reference import controls, preview
from scripts.verify_analytics import explain, get, server, window
from sqlalchemy import event, text

from app.config import Settings
from app.database import open_engine
from app.etl import storage
from app.etl.source import release

DAY = timedelta(days=1)


def compare_money(row, expected):
    cost = expected["served_cost"] + expected["prepared_loss"] + expected["expenses"]
    profit = expected["revenue"] - cost
    guests = expected["actual_guests"]
    fields = expected | dict(
        direct_cost=cost,
        contribution=profit,
        cost_per_guest=cost / guests,
        revenue_per_guest=expected["revenue"] / guests,
        contribution_per_guest=profit / guests,
    )
    for k, v in fields.items():
        assert Fraction(str(row[k])) == round(v, 6), (k, v, row[k])


def reconcile(client, src):
    c = controls(src)
    span = window(src)

    def read(path, **args):
        return get(client, src, path, dict(revision=1) | args)[0]

    def index(data):
        result = {(r["outlet_id"], r["ingredient_id"]): r for r in data["items"]}
        assert len(result) == len(data["items"]) == len(c["stock"])
        return result

    latest = index(read("/inventory"))
    earlier = index(read("/inventory", as_of=c["cut"]))
    start = str(date.fromisoformat(c["cut"]) + DAY)
    later = index(read("/inventory", start=start))
    advice = index(read("/inventory/reorder"))
    scenario = index(read("/inventory/reorder", review_days=1))
    totals = Counter()
    for r in read("/inventory/movements", **span)["items"]:
        key = r["outlet_id"], r["ingredient_id"]
        assert r["unit"] == c["units"][key[1]]
        totals[key] += Decimal(r["signed_qty"])
    for k, v in c["stock"].items():
        r = latest[k]
        assert r["unit"] == c["units"][k[1]]
        for field in (
            "intake",
            "receipts",
            "restaurant",
            "catering",
            "adjustments",
            "raw",
            "closing",
        ):
            assert Decimal(r[field]) == v[field], (k, field, r[field], v[field])
        assert totals[k] == v["closing"] == Decimal(later[k]["closing"])
        assert Decimal(earlier[k]["closing"]) == v["historical"] == Decimal(later[k]["opening"])
        assert all(Decimal(lot["remaining"]) > 0 for lot in r["lots"])
        assert not r["reasons"] or r["reasons"] == ["NONPOSITIVE_AVERAGE"]
        for field in ("value", "issue_value"):
            assert Fraction(r[field]) == Fraction(v[field], 100000)
        assert Fraction(r["average_value"]) == round(Fraction(v["integral"], 100000 * c["days"]), 6)
        if v["integral"]:
            assert Fraction(r["turnover"]) == round(
                Fraction(v["issue_value"] * c["days"], v["integral"]), 6
            )
        a = advice[k]
        assert Decimal(a["closing"]) == v["closing"] and a["suggested"] is None
        assert Fraction(a["threshold"]) == round(v["threshold"], 9)
        assert Decimal(a["position"]) == v["through_lead"]
        assert scenario[k]["packs"] == v["scenario_packs"]
        if v["ordinary"]:
            assert Fraction(a["days_remaining"]) == round(
                Fraction(28 * v["closing"], v["ordinary"]), 6
            )
        else:
            assert a["days_remaining"] is None
    buys = read("/purchases", **span)["items"]
    assert sum(Fraction(r["spend"]) for r in buys) == c["spend"]
    assert all(Decimal(r["outstanding"]) == 0 and r["completed"] == r["orders"] for r in buys)
    assert len(buys) == len(c["buying"])
    for r in buys:
        control = c["buying"][r["outlet_id"], r["ingredient_id"], r["supplier_id"]]
        n = control["orders"]
        assert n == r["orders"] == r["dated_deliveries"]
        assert Fraction(r["mean_lead_days"]) == round(Fraction(control["lead"], n), 6)
        assert Fraction(r["on_time_pct"]) == round(Fraction(100 * control["timely"], n), 6)
        assert Fraction(r["spend"]) == Fraction(control["cost"], 100000)
        assert Decimal(r["ordered"]) == control["qty"] == Decimal(r["received"])
    rejected = read("/inventory/stockouts", **span)["items"]
    assert {(r["outlet_id"], r["dish_id"], r["reason"]): r["requests"] for r in rejected} == c[
        "rejected"
    ]
    print(
        src.code,
        "reconciled inventory positions",
        len(latest),
        "historical",
        c["cut"],
        "and turnover, movement, expiry, reorder and supplier controls",
    )
    e = read("/events", **span)
    assert e["total_events"] == c["event_count"] and e["delivered"] == c["delivered"]
    compare_money(e["totals"], c["totals"])
    event_path = f"/events/{c['sample']}"
    compare_money(read(event_path + "/result")["items"][0]["result"], c["detail"])
    plan = read(event_path + "/plan", as_of=c["cut"])
    assert not plan["missing_dishes"] and len(plan["items"]) == len(c["plan"])
    for row in plan["items"]:
        i = row["ingredient_id"]
        available = c["stock"][c["outlet"], i]["eligible"]
        assert Fraction(row["required"]) == c["plan"][i]
        assert Fraction(row["usable_on_service"]) == available
        assert Fraction(row["shortage"]) == max(0, c["plan"][i] + c["other"][i] - available)
    print(src.code, "SIMULATED catering", e["totals"], "planned sample", plan["items"][0])
    waste = read("/waste/analysis", **span)
    assert len(waste["items"]) == len(c["waste"])
    for row in waste["items"]:
        key = (
            row["outlet_id"],
            row["stage"],
            row["ingredient_id"] or row["dish_id"],
            row["segment"],
            row["reason"],
            row["unit"],
        )
        expected = c["waste"][key]
        assert row["incidents"] == expected["incidents"] and Decimal(row["qty"]) == expected["qty"]
        assert Fraction(row["cost"]) == round(Fraction(expected["cost"], 100000), 6)
    assert waste["incidents"] == sum(r["incidents"] for r in c["waste"].values())
    assert all(r["reason"] is None for r in waste["rates"])
    for r in waste["rates"]:
        if r["stage"] == "prepared":
            assert r["remaining_portions"] == 0 and r["batch_food_cost"] is not None
            assert r["served_portions"] + Decimal(r["discarded"]) == Decimal(r["denominator"])
        if r["stage"] == "raw":
            v = c["stock"][r["outlet_id"], r["ingredient_id"]]
            assert Decimal(r["denominator"]) == v["raw"] + v["restaurant"] + v["catering"]
            assert Decimal(r["discarded"]) == v["raw"]
    financial = reference(src)
    total = check(read("/overview", **span)["periods"][0], financial["total"])
    assert total["K13"] == waste["cost"]
    segment = read("/overview", segment="catering", **span)["periods"][0]
    billed = check(segment, financial["segment/catering"], operating=False)
    assert billed["K03"] == e["totals"]["revenue"] and billed["K07"] == e["totals"]["served_cost"]
    print(src.code, "reconciled waste", waste["incidents"], waste["cost"], "K10", total["K10"])
    sample = next(k for k, v in sorted(c["stock"].items()) if v["scenario_packs"])
    print(
        "SIMULATED", src.code, "closing", latest[sample], "1 day review scenario", scenario[sample]
    )
    return event_path, c["cut"]


def benchmark(client, engine, src, sample):
    span = window(src)
    recent = span | dict(start=str(date.fromisoformat(span["end"]) - 28 * DAY))
    pick = dict(outlet_id=1, ingredient_id=1, grain="month")
    cases = [
        ("/inventory", {}),
        ("/inventory", dict(as_of=sample[1])),
        ("/inventory/movements", span | pick),
        ("/inventory/reorder", dict(review_days=1)),
        ("/inventory/stockouts", span),
        ("/purchases", span),
        ("/events", span),
        (sample[0] + "/result", {}),
        (sample[0] + "/plan", dict(as_of=sample[1])),
        ("/waste/analysis", span),
        ("/waste/analysis", recent | dict(grain="week", outlet_id=1)),
    ]
    for path, filters in cases:
        params = dict(revision=1) | filters
        statements = []

        def record(conn, cursor, sql, values, ctx, many, captured=statements):
            if not many and ("GROUP BY" in sql.upper() or "FROM EVENT_MENU" in sql.upper()):
                captured.append((sql, values))

        event.listen(engine, "before_cursor_execute", record)
        try:
            get(client, src, path, params)
        finally:
            event.remove(engine, "before_cursor_execute", record)
        times = []
        for _ in range(5):
            data, response = get(client, src, path, params)
            times.append(round(response.elapsed.total_seconds() * 1000, 3))
        print(
            src.code,
            path,
            params,
            "HTTP 200 after warmup, rows/bytes",
            len(data["items"]),
            len(response.content),
            "ms",
            times,
            "median",
            median(times),
        )
        with storage.runtime(engine, src) as s:
            explain(s, statements)


def probe(client, src, path):
    params = {"revision": 1} if path == "/inventory" else window(src)
    try:
        _, r = get(client, src, path, params)
    except AssertionError as exc:
        print("HTTP failure", src.code, path, exc, flush=True)
        return False
    print(
        "mixed",
        src.code,
        path,
        r.status_code,
        r.headers.get("x-request-id"),
        round(r.elapsed.total_seconds() * 1000, 2),
        "ms",
    )
    return True


def preflight(settings, engine):
    assert inspect(settings, allow_previous=True)
    for code in ("A1", "A2", "B-small", "B-full"):
        src = release(code)
        with storage.runtime(engine, src) as s:
            assert (
                storage.receipt(s, src) and storage.scalar(s, "SELECT revision FROM dataset") == 1
            )
    print("Four separate committed revision-1 references verified")


def check_lot_plan(result):
    def nodes(node):
        yield node
        for child in node.get("Plans", []):
            yield from nodes(child)

    [lot] = [n for n in nodes(result["Plan"]) if n.get("Subplan Name") == "CTE per_lot"]
    print(
        "B-work inventory plan ms",
        result["Execution Time"],
        "lots estimated/actual",
        lot["Plan Rows"],
        lot["Actual Rows"],
        "aggregate executions",
        lot["Actual Loops"],
    )
    assert lot["Actual Loops"] == 1, "Repeated lot aggregation"


def estimated_plan(engine, src, sql, values):
    def describe(node):
        print(node["Node Type"], node.get("Relation Name", ""), "estimated rows", node["Plan Rows"])
        for child in node.get("Plans", []):
            describe(child)

    with storage.runtime(engine, src) as s:
        plan = s.connection().exec_driver_sql("EXPLAIN (FORMAT JSON) " + sql, values)
        describe(plan.scalar_one()[0]["Plan"])


def verify_profile(engine, client, src):
    # Capture only the failed raw-rate SELECT during sequential reconciliation.
    failed = []

    def record(ctx):
        sql = ctx.statement or ""
        if sql.lstrip().startswith("WITH journal AS") and "raw_totals AS MATERIALIZED" in sql:
            failed.append((sql, ctx.parameters))

    event.listen(engine, "handle_error", record)
    try:
        return reconcile(client, src)
    finally:
        event.remove(engine, "handle_error", record)
        if failed:
            print(src.code, "raw waste estimated plan")
            estimated_plan(engine, src, *failed[-1])


def workspace_inventory(engine, client, work, revision):
    # Capture only this read. On failure inspect the estimated plan without
    # executing the timed-out statement again or printing SQL or parameters.
    statements = []

    def record(conn, cursor, sql, values, ctx, many):
        if not many and "FROM movement" in sql:
            statements.append((sql, values))

    event.listen(engine, "before_cursor_execute", record)
    try:
        r = client.get("datasets/" + work.scope + "/inventory", params=dict(revision=revision))
    finally:
        event.remove(engine, "before_cursor_execute", record)
    print("B-work inventory", r.status_code, r.headers.get("x-request-id"), r.elapsed)

    if r.status_code != 200 and statements:
        estimated_plan(engine, work, *statements[-1])
    assert r.status_code == 200, (r.status_code, r.headers.get("x-request-id"))
    # Only replay a successful, read-only balance SQL statement. Verify that
    # the grouped ledger executes once even when the planner expects one lot.
    [(sql, values)] = [pair for pair in statements if "per_lot AS" in pair[0]]
    with storage.runtime(engine, work) as s:
        s.execute(text("SET LOCAL statement_timeout='10s'"))
        result = (
            s.connection()
            .exec_driver_sql("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + sql, values)
            .scalar_one()[0]
        )
        check_lot_plan(result)
    data = r.json()
    assert data["context"]["dataset_id"] == work.scope
    assert data["context"]["revision"] == revision
    if revision == 1:
        original, _ = get(client, release("B-small"), "/inventory", dict(revision=1))
        assert data["items"] == original["items"]
        print("B-work and B-small opening inventory matched", len(data["items"]))


def verify(settings, engine, codes):
    assert inspect(settings)
    report(engine)
    sources = [release(code) for code in codes]
    for src in sources:
        src.verify()
        with storage.runtime(engine, src) as s:
            assert storage.receipt(s, src)
            row = s.execute(text("SELECT dataset_id,revision,status FROM dataset")).one()
            assert tuple(row) == (src.scope, 1, "active")
            print(
                src.code,
                row,
                storage.scalar(s, "SHOW server_version"),
                s.execute(text("SELECT status,count(*) FROM import_batch GROUP BY 1")).all(),
                {
                    t: storage.scalar(s, f"SELECT count(*) FROM {t}")
                    for t in (
                        "movement",
                        "event",
                        "prep_batch",
                        "stock_lot",
                        "waste",
                        "purchase",
                        "rejected",
                    )
                },
            )
    work = release("B-work")
    with storage.runtime(engine, work) as s:
        assert storage.receipt(s, work)
        revision = storage.scalar(s, "SELECT revision FROM dataset")
        assert revision == 1 + storage.scalar(s, "SELECT count(*) FROM command")
        assert revision == 1 + storage.scalar(
            s, "SELECT count(*) FROM audit_entry WHERE command_id IS NOT NULL"
        )
        print("Writable simulation", work.scope, "revision", revision)
    with server(engine, settings, [*codes, "B-work"]) as client:
        assert client.get("ready").status_code == 200
        workspace_inventory(engine, client, work, revision)
        for src in sources:
            if src.code.startswith("B-"):
                sample = verify_profile(engine, client, src)
            else:
                for path in (
                    "/inventory",
                    "/inventory/reorder",
                    "/events",
                    "/waste/analysis",
                    "/inventory/movements",
                    "/inventory/stockouts",
                    "/purchases",
                ):
                    params = {} if path in ("/inventory", "/inventory/reorder") else window(src)
                    response = client.get("datasets/" + src.scope + path, params=params)
                    assert response.status_code == 422, (src.code, path, response.status_code)
                print(src.code, "operational restrictions confirmed")
        paths = ["/inventory", "/events", "/waste/analysis", "/overview"]
        with ThreadPoolExecutor(4) as pool:
            work = [
                pool.submit(probe, client, src, path)
                for src in reversed(sources)
                if src.code.startswith("B-")
                for path in paths
            ]
            results = [future.result() for future in work]
            assert all(results)
        benchmark(client, engine, sources[-1], sample)


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    opts = parser.parse_args()
    codes = ["B-small"] + (["A1", "A2", "B-full"] if opts.full else [])
    if opts.source_only:
        for code in codes:
            if code.startswith("B-"):
                src = release(code)
                preview(src, controls(src))
        return
    settings = Settings()
    assert (
        settings.app_env,
        settings.db_host,
        settings.db_port,
        settings.postgres_db,
        settings.db_driver,
        settings.db_user,
    ) == ("development", "127.0.0.1", 5433, "chinar_dev", "psycopg", "chinar_app")
    print(platform.system(), platform.machine(), platform.python_version(), codes)
    engine = open_engine(settings)
    try:
        if opts.preflight:
            preflight(settings, engine)
        else:
            verify(settings, engine, codes)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
