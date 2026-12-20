"""Extract under one snapshot, train offline, publish under a revision lock."""

import platform
from decimal import ROUND_HALF_EVEN, Decimal
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from scripts.hospitality.files import digest, fingerprint
from sqlalchemy import select, text

from ..etl import storage
from ..models.forecast import ForecastRun, ModelRun
from .evaluation import evaluate, split
from .extract import extract, supported
from .models import CANDIDATES, FEATURES, SEED, fit
from .series import DAY, Unavailable


@lru_cache
def environment():
    folder = Path(__file__).parent
    backend = folder.parents[1]
    locks = {p.name: digest(p) for p in backend.glob("requirements*.txt")}
    code = {p.name: digest(p) for p in folder.glob("*.py")}
    deps = {
        n: version(n)
        for n in (
            "statsmodels",
            "scikit-learn",
            "numpy",
            "scipy",
            "pandas",
            "SQLAlchemy",
            "psycopg",
        )
    }
    return dict(
        code=fingerprint(code),
        lock=fingerprint(locks),
        versions=deps,
        python=platform.python_version(),
        system=platform.system(),
        machine=platform.machine(),
        seed=SEED,
        features=FEATURES,
        candidates=CANDIDATES,
        tree_leaf=5,
        strategy="recursive-v1",
        uncertainty="INSUFFICIENT_CALIBRATION",
    )


def current(s, key, rev):
    return s.scalar(
        select(ModelRun)
        .where(ModelRun.series == key, ModelRun.revision == rev, ModelRun.failure.is_(None))
        .order_by(ModelRun.id.desc())
        .limit(1)
    )


def verify_snapshot(s, q):
    revision = s.scalar(text("SELECT revision FROM dataset"))
    if not revision or q.revision is not None and revision != q.revision:
        raise Unavailable("STALE_REVISION")
    return revision


def forecast_value(value, target):
    precision = Decimal("0.01" if target == "revenue" else "0.000001")
    return str(Decimal(str(value)).quantize(precision, rounding=ROUND_HALF_EVEN))


def train(engine, src, q, *, timings=None):
    t = perf_counter()
    with storage.runtime(engine.execution_options(isolation_level="REPEATABLE READ"), src) as s:
        revision = verify_snapshot(s, q)
        if not storage.receipt(s, src):
            raise Unavailable("NO_RECEIPT")
        points = extract(s, src, q)
        split(points, q)
        input_hash = fingerprint([p.model_dump(mode="json") for p in points])
        env = environment()
        key = fingerprint([src.identity, revision, q.key, input_hash, env])
        prior = current(s, q.key, revision)
        if prior and prior.fingerprint == key:
            return prior.id, True
    extraction = perf_counter() - t
    failure = None
    evidence = dict(environment=env, release_hash=src.identity, extract_seconds=extraction)
    try:
        report, values = evaluate(points, q)
        evidence.update(report)
        # No binary loader. Reconstruct the chosen fit and verify the full horizon.
        again, _ = fit(report["selected"], points, q.grain)
        from math import isclose

        if not all(
            isclose(a, b, rel_tol=1e-10, abs_tol=1e-10)
            for a, b in zip(values, again(q.horizon), strict=True)
        ):
            raise Unavailable("REPLAY_MISMATCH")
    except Exception as exc:
        failure = str(exc) if isinstance(exc, Unavailable) else type(exc).__name__
    origin = points[-1].day
    publish_start = perf_counter()
    with storage.runtime(engine, src) as s:
        storage.scalar(
            s, "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))", scope=src.scope
        )
        if s.scalar(text("SELECT revision FROM dataset FOR UPDATE")) != revision:
            raise Unavailable("REVISION_CHANGED_DURING_FIT")
        prior = current(s, q.key, revision)
        if prior and prior.fingerprint == key:
            return prior.id, True
        run_id = s.scalar(text("SELECT coalesce(max(id),0)+1 FROM model_run"))
        if not failure and s.scalar(
            select(ModelRun.id).where(ModelRun.fingerprint == key, ModelRun.failure.is_(None))
        ):
            raise Unavailable("SUPERSEDED_CONFIGURATION")
        s.execute(
            ModelRun.__table__.insert().values(
                dataset_id=src.scope,
                id=run_id,
                series=q.key,
                target=q.target,
                grain=q.grain,
                unit=supported(src, q),
                dish_id=q.dish_id,
                outlet_id=q.outlet_id,
                segment=q.segment,
                revision=revision,
                origin=origin,
                input_hash=input_hash,
                fingerprint=key,
                evidence=evidence,
                model=None if failure else report["selected"],
                failure=failure,
            )
        )
        if not failure:
            step = DAY if q.grain == "day" else 7 * DAY
            predictions = [
                dict(day=str(origin + step * i), value=forecast_value(value, q.target))
                for i, value in enumerate(values, 1)
            ]
            s.execute(
                ForecastRun.__table__.insert().values(
                    dataset_id=src.scope,
                    id=run_id,
                    model_run_id=run_id,
                    revision=revision,
                    refit_id=uuid4().hex,
                    horizon=q.horizon,
                    predictions=predictions,
                )
            )
    if timings is not None:
        timings["persist_seconds"] = perf_counter() - publish_start
    if failure:
        raise Unavailable("FIT_FAILED_" + failure)
    return run_id, False
