"""One immutable release per scope. Preview is read-only and import revalidates."""

from time import perf_counter

from scripts.hospitality.chinar_validate import validate_chinar
from scripts.hospitality.validate import Invalid, require, validate
from sqlalchemy import text

from . import load, public, simulated, storage
from .stage import Stage
from .storage import runtime, scalar


def prepare(stage, progress):
    src = stage.release
    t = perf_counter()
    progress("Checking release and file hashes")
    src.verify()
    stage.seconds["extract"] = perf_counter() - t
    t = perf_counter()
    if src.code.startswith("B-"):
        progress("Replaying operational controls")
        report = validate_chinar(src.root) if src.code == "B-chinar" else validate(src.root)
        if not report["ok"]:
            raise Invalid(str(report["critical"][0]))
        stage.controls.update(totals=report["totals"], warnings=report["warnings"])
    else:
        public.validate_files(src)
    stage.seconds["validate"] = perf_counter() - t
    t = perf_counter()
    progress("Mapping records and validating relationships")
    (simulated if src.code.startswith("B-") else public).transform(stage)
    stage.finish()
    stage.seconds["transform"] = perf_counter() - t


def preview(src, progress=lambda _: None):
    with Stage(src) as stage:
        prepare(stage, progress)
        return stage.report()


def run(engine, src, *, check_only=False, chunk=1024 * 1024, progress=lambda _: None):
    start = perf_counter()
    batch = None
    phase = "validation"
    try:
        with runtime(engine, src) as s:
            scalar(s, "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))", scope=src.scope)
            if not check_only:
                batch, base = storage.attempt(engine, src)
            rev = scalar(s, "SELECT revision FROM dataset FOR UPDATE")
            previous = storage.receipt(s, src)
            if check_only:
                require(previous and rev == 1, "no current import")
            else:
                require(rev == base, "stale revision")
            if previous and not check_only:
                src.verify()
                storage.finish(s, src, batch, "replayed", "manifest replay")
                return dict(
                    status="replayed",
                    dataset=src.scope,
                    receipt=previous,
                    batch=batch,
                    revision=rev,
                    inserted=0,
                )
            require(check_only or rev == 0, "replacement prohibited")
            with Stage(src, previous or batch) as stage:
                prepare(stage, progress)
                phase = "loading"
                if not check_only:
                    for state in ("ready", "committing"):
                        s.execute(
                            text("UPDATE import_batch SET status=:state WHERE id=:id"),
                            dict(state=state, id=batch),
                        )
                load.transfer(s, stage, not check_only, chunk, progress)
                phase = "reconciliation"
                progress("Reconciling persisted rows")
                t = perf_counter()
                result = load.reconcile(s, stage)
                if not check_only:
                    require(
                        s.execute(text("UPDATE dataset SET revision=1 WHERE revision=0")).rowcount
                        == 1,
                        "revision changed",
                    )
                    storage.finish(s, src, batch, "committed", "verified import")
                    result["persisted"]["audit_entry"] = scalar(
                        s, "SELECT count(*) FROM audit_entry"
                    )
                stage.seconds["reconcile"] = perf_counter() - t + stage.seconds.pop("compare")
                result.update(
                    stage.report(),
                    batch=stage.batch,
                    status="verified" if check_only else "committed",
                    revision=1,
                )
        elapsed = perf_counter() - start
        result.update(total_seconds=elapsed, rows_per_second=result["read"] / elapsed)
        return result
    except BaseException as error:
        if batch is not None:
            with runtime(engine, src) as failure:
                scalar(
                    failure,
                    "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))",
                    scope=src.scope,
                )
                storage.finish(
                    failure,
                    src,
                    batch,
                    "invalid" if isinstance(error, Invalid) and phase == "validation" else "failed",
                    phase,
                )
        raise
