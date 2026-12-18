"""Explicit local scale run. The disposable fixture owns cleanup, never the development DB."""

import argparse
import json
import platform
import sys
from pathlib import Path

from disposable import disposable
from scripts.hospitality.files import DATA
from scripts.hospitality.validate import require

from alembic import command
from app.etl import load, pipeline, storage
from app.etl.performance import plans
from app.etl.source import release


def check(full, generated, raw, output):
    output.mkdir(parents=True, exist_ok=False)
    with disposable() as (cfg, db):
        command.upgrade(cfg, "head")
        command.check(cfg)
        engine = db["runtime"]
        codes = ["B-small"]
        if full:
            codes.extend(["B-full", "A1", "A2"])
        for code in codes:
            src = release(code, generated / code[2:] if code.startswith("B-") else raw / code)
            print(code, "register and import", flush=True)
            storage.register(db["owner"], src, engine.url.username)
            result = pipeline.run(engine, src, progress=lambda msg: print(msg, flush=True))
            require(result["status"] == "committed", "unexpected receipt")
            if sys.platform == "linux":
                import resource

                result["process_peak_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            result["environment"] = [
                platform.system(),
                platform.machine(),
                platform.python_version(),
            ]
            if code == "B-full":
                result["plans"] = plans(db["owner"], engine, src)
            engine.dispose()
            replay = pipeline.run(engine, src)
            require(
                replay["status"] == "replayed"
                and replay["receipt"] == result["batch"]
                and replay["revision"] == 1,
                "replay",
            )
            with storage.runtime(engine, src) as s:
                current = load.counts(s)
                require(
                    all(
                        current[k] == v
                        for k, v in result["persisted"].items()
                        if k not in ("import_batch", "source_file", "audit_entry")
                    ),
                    "changed facts",
                )
                require(storage.scalar(s, "SELECT count(*) FROM dataset") == 1, "scope")
                result["after_replay"] = current
                result["issue_summary"] = storage.issues(s)
                result["history"] = storage.history(s)
                result["replay"] = replay
                if "inr" in result:
                    require(
                        load.operations(s, result["controls"])["inr"] == result["inr"],
                        "inflated totals",
                    )
            with (output / f"{code}.json").open("x", encoding="utf8") as stream:
                json.dump(result, stream, default=str, indent=2)
            print(
                code, result["read"], result["outcomes"], result["seconds"], "replay OK", flush=True
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--full", action="store_true")
    p.add_argument("--generated", type=Path, default=DATA / "generated")
    p.add_argument("--raw", type=Path, default=DATA / "raw")
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    try:
        check(args.full, args.generated, args.raw, args.output)
    except Exception as error:
        print("Scale verification failed:", type(error).__name__, file=sys.stderr)
        sys.exit(1)
