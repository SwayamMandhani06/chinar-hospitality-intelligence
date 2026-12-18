"""Local operator interface. No API routes and no implicit migration or overwrite."""

import argparse
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path

from scripts.hospitality.validate import Invalid, require

from app.config import Settings
from app.database import open_engine

from . import pipeline, storage
from .source import RELEASES, catalogue, release
from .template import inspect_template


def progress(message):
    print(message, file=sys.stderr, flush=True)


def execute(args):
    if args.action == "template":
        return inspect_template(args.path)
    lookup = catalogue if args.action in ("history", "issues") else release
    src = lookup(args.release, args.root)
    if args.action == "inspect":
        src.verify()
        return dict(manifest=src.meta, source_time=src.stamp.isoformat(), identity=src.identity)
    if args.action in ("preview", "validate"):
        return pipeline.preview(src, progress)
    settings = Settings()
    require(
        (
            settings.db_host,
            settings.db_port,
            settings.postgres_db,
            settings.db_user,
            settings.db_driver,
        )
        == ("127.0.0.1", 5433, "chinar_dev", "chinar_app", "psycopg"),
        "expected local Chinar development configuration",
    )
    with ExitStack() as stack:
        if args.action == "register":
            from pydantic import SecretStr

            owner = settings.model_copy(
                update={
                    "db_user": "chinar_owner",
                    "db_password": SecretStr(os.environ["CHINAR_OWNER_PASSWORD"]),
                }
            )
            ddl = open_engine(owner)
            stack.callback(ddl.dispose)
            storage.register(ddl, src, settings.db_user)
            return dict(registered=src.scope)
        engine = open_engine(settings)
        stack.callback(engine.dispose)
        if args.action in ("history", "issues"):
            with storage.runtime(engine, src) as s:
                return {args.action: getattr(storage, args.action)(s)}
        return pipeline.run(
            engine,
            src,
            check_only=args.action == "reconcile",
            chunk=args.chunk_bytes,
            progress=progress,
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("template").add_argument("path", type=Path)
    for name in (
        "inspect",
        "preview",
        "validate",
        "register",
        "import",
        "reconcile",
        "history",
        "issues",
    ):
        cmd = actions.add_parser(name)
        cmd.add_argument("release", choices=RELEASES)
        cmd.add_argument("--root", type=Path, help="Directory of this release")
        if name in ("import", "reconcile"):
            cmd.add_argument("--chunk-bytes", type=int, default=1048576)
    args = parser.parse_args(argv)
    try:
        result = execute(args)
        print(json.dumps(result, default=str, indent=2))
        return 1 if result.get("rejected") else 0
    except Invalid as error:
        progress(f"Validation failed: {error}")
    except Exception as error:
        progress(f"{type(error).__name__}: check source structure, local roles and migration state")
    return 1
