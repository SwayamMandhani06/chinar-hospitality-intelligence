"""Fit offline, publish atomically only if the release still matches."""

from pathlib import Path
from time import perf_counter

from scripts.hospitality.files import digest, fingerprint
from sqlalchemy import select, text

from ..etl import storage
from ..forecast.registry import environment
from ..models.customers import SegmentAssignment, SegmentRun
from .analytics import extract, window


def evaluate(features):
    # The web application can read stored evidence without loading the ML stack.
    from .clustering import evaluate as fit

    return fit(features)


def train(engine, src, end):
    if src.code not in {"B-small", "B-full", "B-work", "B-chinar"}:
        raise ValueError("NO_STABLE_IDENTITY")
    q = window(end)
    start = perf_counter()
    with storage.runtime(engine.execution_options(isolation_level="REPEATABLE READ"), src) as s:
        rev = s.scalar(text("SELECT revision FROM dataset"))
        if not rev or not storage.receipt(s, src):
            raise ValueError("NO_RECEIPT")
        summary, _, _, features = extract(s, q)
    env = {k: environment()[k] for k in ("versions", "python", "machine", "system", "lock")}
    root = Path(__file__).parent
    env["code"] = fingerprint(
        {p.name: digest(p) for p in [*root.glob("*.py"), root.parent / "analytics/queries.py"]}
    )
    inputs = fingerprint([[i, r, f, str(m)] for i, (r, f, m) in sorted(features.items())])
    key = fingerprint([src.identity, rev, end.isoformat(), env, inputs])
    elapsed = perf_counter() - start
    try:
        evidence, labels = evaluate(features)
        outcome = "selected" if labels else "abstained"
    except (ArithmeticError, ValueError, RuntimeError) as exc:
        evidence, labels, outcome = {"reason": type(exc).__name__}, {}, "failed"
    evidence.update(
        environment=env,
        input_hash=inputs,
        extract_seconds=elapsed,
        coverage={
            k: str(summary[k])
            for k in (
                "registered",
                "identified_orders",
                "anonymous_orders",
                "identified_revenue",
                "anonymous_revenue",
            )
        },
    )
    start = perf_counter()
    with storage.runtime(engine, src) as s:
        storage.scalar(
            s, "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))", scope=src.scope
        )
        if s.scalar(text("SELECT revision FROM dataset FOR UPDATE")) != rev:
            raise ValueError("REVISION_CHANGED")
        rid = s.scalar(text("SELECT coalesce(max(id),0)+1 FROM segment_run"))
        s.add(
            SegmentRun(
                dataset_id=src.scope,
                id=rid,
                revision=rev,
                start_date=q.start,
                cutoff=end,
                fingerprint=key,
                outcome=outcome,
                evidence=evidence,
            )
        )
        s.flush()
        if labels:
            base = s.scalar(text("SELECT coalesce(max(id),0) FROM segment_assignment"))
            s.execute(
                SegmentAssignment.__table__.insert(),
                [
                    dict(
                        dataset_id=src.scope,
                        id=base + j,
                        revision=rev,
                        segment_run_id=rid,
                        customer_id=i,
                        cluster=label,
                        days=features[i][0],
                        orders=features[i][1],
                        monetary=features[i][2],
                    )
                    for j, (i, label) in enumerate(labels.items(), 1)
                ],
            )
    if outcome == "failed":
        raise RuntimeError("Fit failed; diagnostic run recorded")
    return rid, perf_counter() - start


def latest(s, end):
    return s.scalar(
        select(SegmentRun)
        .where(SegmentRun.cutoff == end, SegmentRun.outcome != "failed")
        .order_by(SegmentRun.id.desc())
        .limit(1)
    )
