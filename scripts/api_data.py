"""Inspect development state or initialize explicitly selected pinned releases."""

import argparse
import os
from getpass import getpass
from pathlib import Path

import psycopg
from alembic.config import Config
from dotenv import dotenv_values
from pydantic import SecretStr
from scripts.hospitality.validate import require
from sqlalchemy import text

from alembic import command
from app.config import Settings
from app.database import open_engine, scoped_session
from app.etl import load, pipeline, storage
from app.etl.source import CHINAR_WORK, RELEASES, catalogue, release

ROOT = Path(__file__).resolve().parents[1]


def inspect(settings, *, allow_previous=False):
    # The bootstrap connection is read-only and inspects schema state only.
    password = os.getenv("POSTGRES_PASSWORD") or dotenv_values(ROOT / ".env")["POSTGRES_PASSWORD"]
    with psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname="chinar_dev",
        user="postgres",
        password=password,
        connect_timeout=4,
        options="-c default_transaction_read_only=on",
    ) as conn:
        require(conn.info.server_version // 10000 == 17, "expected PostgreSQL 17")
        tables = {
            r[0] for r in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
        }
        if not tables:
            print("chinar_dev: empty public schema")
            return False
        require("alembic_version" in tables, "unmanaged schema")
        heads = conn.execute("SELECT version_num FROM public.alembic_version").fetchall()
        print("chinar_dev migrations", heads)
        require(len(heads) == 1, "expected one migration revision")
        return heads[0][0] == "0007_bi_reporting_views" or (
            allow_previous
            and heads[0][0]
            in (
                "0002_observations",
                "0003_operations",
                "0004_forecasts",
                "0005_customers",
                "0006_workspace_auth",
            )
        )


def report(engine):
    for code in RELEASES:
        src = catalogue(code)
        with scoped_session(engine, src.scope) as session:
            if not session.scalar(text("SELECT count(*) FROM dataset")):
                print(code, src.scope, "unregistered")
                continue
        with storage.runtime(engine, src) as session:
            counts = load.counts(session)
            total = sum(counts[t] for t, table in storage.TABLES.items() if "source_key" in table.c)
            revision = storage.scalar(session, "SELECT revision FROM dataset")
            receipt = storage.receipt(session, src)
            print(
                code,
                src.scope,
                "revision",
                revision,
                "batches",
                counts["import_batch"],
                "receipt",
                receipt,
                "canonical rows",
                total,
                "source rows",
                counts["source_row"],
            )
            require(
                (revision == 0 and not receipt and not total)
                or (
                    revision == 1
                    and receipt
                    and total
                    and counts["source_row"] == sum(f["rows"] for f in src.files.values())
                ),
                "inconsistent persisted release",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initialize", nargs="+", choices=(*RELEASES, "B-work", CHINAR_WORK))
    parser.add_argument(
        "--upgrade",
        action="store_true",
        help="Upgrade chinar_dev Alembic migrations to head using chinar_owner",
    )
    args = parser.parse_args()
    codes = args.initialize or []
    settings = Settings()
    require(
        (
            settings.app_env,
            settings.db_host,
            settings.db_port,
            settings.db_user,
            settings.postgres_db,
            settings.db_driver,
        )
        == ("development", "127.0.0.1", 5433, "chinar_app", "chinar_dev", "psycopg"),
        "expected local Chinar development target",
    )
    ready = inspect(settings, allow_previous=args.upgrade)
    engine = open_engine(settings)
    try:
        if ready and not args.upgrade:
            report(engine)
        if not codes and not args.upgrade:
            if not ready:
                print("Development schema is not at head. No changes requested.")
            return
        sources = [release(code) for code in dict.fromkeys(codes)]
        for src in sources:
            src.verify()
        cfg = Config(str(ROOT / "backend/alembic.ini"))
        url = settings.database_url().set(
            username="chinar_owner", password=getpass("Existing chinar_owner password: ")
        )
        cfg.attributes["owner_url"] = url
        command.upgrade(cfg, "head")
        command.check(cfg)
        require(inspect(settings), "migration incomplete")
        if args.upgrade and not codes:
            report(engine)
            return
        owner = open_engine(
            settings.model_copy(
                update={
                    "db_user": "chinar_owner",
                    "db_password": SecretStr(url.password),
                }
            )
        )
        try:
            for src in sources:
                storage.register(owner, src, settings.db_user)
                if src.code in ("B-work", CHINAR_WORK):
                    with storage.runtime(engine, src) as s:
                        if storage.receipt(s, src):
                            print(
                                "Workspace retained at revision",
                                storage.scalar(s, "SELECT revision FROM dataset"),
                            )
                            continue
                result = pipeline.run(engine, src, progress=print)
                print(src.scope, result["status"], result["revision"])
                if result["status"] == "replayed":
                    pipeline.run(engine, src, check_only=True, progress=print)
        finally:
            owner.dispose()
        report(engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
