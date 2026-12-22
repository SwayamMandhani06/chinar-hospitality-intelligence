"""Trusted local CLI for a single authorized release, no HTTP training."""

import argparse
import platform
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
from statistics import mean
from time import perf_counter

from alembic.config import Config
from scripts.api_data import ROOT, inspect, report
from scripts.forecast_reference import PRODUCTS, aligned, reference, simulated_totals, source_rows
from scripts.verify_analytics import server
from sqlalchemy import text

from alembic import command
from app.config import Settings
from app.database import open_engine
from app.etl import storage
from app.etl.source import CHINAR_WORK, RELEASES, WORK, catalogue
from app.forecast.evaluation import pooled, split
from app.forecast.extract import extract
from app.forecast.models import CANDIDATES
from app.forecast.registry import environment, train
from app.forecast.series import Scope, Unavailable, profile
from app.models.forecast import ForecastRun, ModelRun
from app.resources import describe


def upgrade(cfg):
    assert inspect(cfg, allow_previous=True)
    if not inspect(cfg):
        alembic = Config(str(ROOT / "backend/alembic.ini"))
        alembic.attributes["owner_url"] = cfg.database_url().set(
            username="chinar_owner", password=getpass("Existing chinar_owner password: ")
        )
        command.upgrade(alembic, "head")
        command.check(alembic)
    assert inspect(cfg)


def inspect_releases(engine):
    report(engine)
    for code in (*RELEASES, WORK):
        src = catalogue(code)
        with storage.runtime(engine, src) as s:
            revision, status = s.execute(text("SELECT revision,status FROM dataset")).one()
            assert status == "active" and storage.receipt(s, src)
            assert revision == 1 + (
                s.scalar(text("SELECT count(*) FROM command")) if code == WORK else 0
            )
            print(
                code,
                src.scope,
                status,
                revision,
                src.meta["date_coverage"],
                "committed",
                "demand records",
                s.scalar(text("SELECT count(*) FROM daily_demand")),
                "lines",
                s.scalar(text("SELECT count(*) FROM order_line")),
                "model runs",
                s.scalar(text("SELECT count(*) FROM model_run")),
                "imports",
                s.execute(text("SELECT status,count(*) FROM import_batch GROUP BY status")).all(),
                "capabilities",
                describe(src, revision).capabilities,
            )
            if code in ("B-small", WORK):
                points = extract(s, src, Scope(outlet_id=1))
                print(code, "observed", len(points))
                try:
                    split(points, Scope(outlet_id=1))
                except Unavailable as e:
                    print(code, e)


def suites(engine, src):
    with storage.runtime(engine, src) as s:
        outlets = s.scalars(text("SELECT id FROM outlet ORDER BY id")).all()
        dishes = s.scalars(text("SELECT id FROM dish ORDER BY id")).all()
    for grain in ("day", "week"):
        for outlet in outlets:
            yield Scope(outlet_id=outlet, grain=grain)
            if src.code != "A2":
                yield Scope(target="revenue", outlet_id=outlet, grain=grain)
        for dish in dishes:
            yield Scope(
                outlet_id=outlets[0],
                grain=grain,
                dish_id=dish,
                segment=None if src.code == "A2" else "restaurant",
            )


def summary(engine, src, scopes, *, verify=False):
    groups = defaultdict(list)
    raw = source_rows() if verify and src.code == "A2" else None
    simulation = simulated_totals(src.code) if verify and src.code == "B-full" else None
    count = 0
    for q in scopes:
        if simulation and q.grain == "day" and not q.dish_id:
            expected = simulation[int(q.target == "revenue")]
            with storage.runtime(engine, src) as s:
                points = extract(s, src, q)
                assert all(p.value == expected.get((q.outlet_id, str(p.day)), 0) for p in points)
        timing = {}
        t = perf_counter()
        run, reused = train(engine, src, q, timings=timing)
        elapsed = perf_counter() - t
        with storage.runtime(engine, src) as s:
            m = s.get(ModelRun, (src.scope, run))
            f = s.get(ForecastRun, (src.scope, run))
            assert f and len(f.predictions) == q.horizon and m.model and m.revision == f.revision
            data = m.evidence
            if raw:
                product = PRODUCTS[q.dish_id - 1] if q.dish_id else "site"
                values, dates = aligned(raw, product, 1 if q.grain == "day" else 7)
                actual = extract(s, src, q)
                assert [p.day for p in actual] == dates and [p.value for p in actual] == values
                for name, mae in zip(CANDIDATES[:6], reference(values, q.horizon), strict=True):
                    assert abs(data["validation"][name]["scores"]["mae"] - mae) < 1e-8
            folds = data["validation"][m.model]["folds"]
            final = data["test"][m.model]
            test = final["folds"][0]
            v = {
                k: round(row["scores"]["mae"], 5) if "scores" in row else row["failure"]
                for k, row in data["validation"].items()
            }
            print(
                src.code,
                q.key,
                "run",
                run,
                "reused",
                reused,
                "s",
                round(elapsed, 4),
                timing,
                "observed",
                data["profile"]["observed"],
                "baselines only",
                data["sparse"],
                "validation MAE",
                v,
                "lead MAE",
                [round(row["mae"], 4) for row in data["validation"][m.model]["by_lead"]],
                "selected",
                m.model,
                "test",
                test["origin"],
                test["scores"],
                "origin",
                m.origin,
                "next",
                f.predictions[0],
                m.unit,
            )
            if verify and not data["sparse"]:
                assert all("scores" in data["validation"][n] for n in CANDIDATES)
            if not q.dish_id:
                print(
                    "validation origins",
                    [x["origin"] for x in folds],
                    "profile",
                    data["profile"],
                    "timing",
                    data["extract_seconds"],
                    data["backtest_seconds"],
                    data["refit"],
                    "validation fit/feature/predict seconds",
                    {
                        name: [
                            round(sum(r[k] for r in row["folds"]), 6)
                            for k in ("fit_seconds", "feature_seconds", "predict_seconds")
                        ]
                        for name, row in data["validation"].items()
                    },
                    "test MAE",
                    {k: a.get("scores", {}).get("mae") for k, a in data["test"].items()},
                )
            groups[(q.target, q.grain, q.segment, bool(q.dish_id), m.unit)].append((m.model, test))
            count += 1
    for k, group in groups.items():
        folds = [fold for _, fold in group]
        print(
            src.code,
            k,
            "series",
            len(folds),
            "selected",
            dict(Counter(name for name, _ in group)),
            "held-out",
            pooled(folds),
            "macro MAE",
            mean(f["scores"]["mae"] for f in folds),
        )
    print(src.code, "evaluated", count)


def state(engine, src):
    with storage.runtime(engine, src) as s:
        return s.execute(
            text("""SELECT revision,(SELECT count(*) FROM movement),
          (SELECT max(id) FROM movement),(SELECT count(*) FROM purchase),
          (SELECT count(*) FROM command) FROM dataset""")
        ).one()


def verify_http(engine, cfg, codes):
    sources = [catalogue(c) for c in codes]

    def read(src, path, params, expected=200):
        r = client.get("datasets/" + src.scope + "/" + path, params=params)
        print(
            "HTTP",
            src.code,
            path,
            r.status_code,
            round(1000 * r.elapsed.total_seconds(), 2),
            "ms",
            r.headers.get("x-request-id"),
        )
        assert r.status_code == expected
        data = r.json()
        if expected == 200:
            assert data["context"]["dataset_id"] == src.scope
        return data

    before = {src.code: state(engine, src) for src in sources}
    with server(engine, cfg, list((*RELEASES, WORK))) as client:
        for src in sources:
            q = dict(outlet_id=1)
            assert "demand" in read(src, "forecasts/capabilities", {})["targets"]
            history = read(src, "forecasts/history", q)
            assert history["eligibility"] == "ELIGIBLE"
            page = read(src, "model-runs", {})
            assert page["items"]
            run = read(src, "forecasts", q)
            rid = run["run"]["id"]
            assert len(run["predictions"]) == 7 and run["run"]["status"] == "current"
            assert read(src, f"model-runs/{rid}", {})["predictions"] == run["predictions"]
            assert len(read(src, "forecasts", q | dict(grain="week"))["predictions"]) == 4
            read(src, "forecasts", q | dict(steps=8), 422)
            read(src, "forecasts", q | dict(revision=0), 409)
            if src.code == "A2":
                assert len(history["profile"]["missing"]) == 5
                read(src, "forecasts", q | dict(target="revenue"), 422)
                read(src, "forecasts/ingredients", q, 422)
            else:
                assert read(src, "forecasts", q | dict(target="revenue"))["run"]["unit"] == "INR"
                result = read(src, "forecasts/ingredients", q)
                assert len(result["days"]) == 7 and all(
                    d["ingredients"] and not d["missing_dishes"] for d in result["days"]
                )
                plan = read(src, "forecasts/ingredients", q | dict(planning=True))
                assert plan["suggestions"] and plan["days"] == result["days"]
                print("SIMULATED", len(plan["suggestions"]), "materials", plan["suggestions"][0])
        read(catalogue("A1"), "forecasts", dict(outlet_id=1), 422)
        for code in ("B-small", WORK):
            assert (
                read(catalogue(code), "forecasts", dict(outlet_id=1))["reason"]
                == "INSUFFICIENT_HISTORY"
            )
        with ThreadPoolExecutor(4) as pool:
            futures = [
                pool.submit(read, src, "forecasts", dict(outlet_id=1))
                for _ in range(4)
                for src in sources
            ]
            for task in futures:
                assert task.result()["predictions"]
    assert all(before[src.code] == state(engine, src) for src in sources)


def main():
    if not __debug__:
        raise RuntimeError("Enable verification assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["inspect", "profile", "train", "verify"])
    parser.add_argument("--release", choices=[*RELEASES, WORK, CHINAR_WORK])
    parser.add_argument("--outlet", type=int, default=1)
    parser.add_argument("--dish", type=int)
    parser.add_argument("--segment", choices=["restaurant", "catering"])
    parser.add_argument("--grain", choices=["day", "week"], default="day")
    parser.add_argument("--target", choices=["demand", "revenue"], default="demand")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--upgrade", action="store_true")
    args = parser.parse_args()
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
    assert inspect(cfg), "Apply the forward migration first"
    engine = open_engine(cfg)
    try:
        if args.mode == "inspect":
            inspect_releases(engine)
        elif args.mode == "verify":
            inspect_releases(engine)
            print(platform.machine(), environment())
            codes = ["A2"] + (["B-full"] if args.full else [])
            for code in codes:
                src = catalogue(code)
                summary(engine, src, suites(engine, src), verify=True)
            engine.dispose()
            verify_http(engine, cfg, codes)
        else:
            if not args.release:
                parser.error("--release required")
            src = catalogue(args.release)
            q = Scope(
                outlet_id=args.outlet,
                dish_id=args.dish,
                grain=args.grain,
                segment=args.segment,
                target=args.target,
            )
            if args.mode == "profile":
                with storage.runtime(engine, src) as s:
                    assert storage.receipt(s, src)
                    points = extract(s, src, q)
                    print(src.code, q.key, profile(points, q.grain))
                    print("split", split(points, q))
            else:
                summary(engine, src, [q])
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
