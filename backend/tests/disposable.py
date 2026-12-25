"""Provision a fresh test-only PostgreSQL 17 database. Never migrate the configured DB."""

import secrets
from contextlib import ExitStack, contextmanager
from pathlib import Path

import psycopg
import sqlalchemy as sa
from alembic.config import Config
from psycopg import sql
from pydantic import SecretStr
from pydantic_settings import BaseSettings
from scripts.hospitality.schema import Config as SimConfig
from scripts.hospitality.simulate import generate

from app.config import Settings
from app.database import open_engine
from app.etl import source as etl_source


class Bootstrap(BaseSettings, extra="ignore", hide_input_in_errors=True):
    postgres_password: SecretStr


def local_role(admin, role, password):
    # Send a SCRAM verifier, never the generated plaintext password, in role DDL.
    verifier = admin.pgconn.encrypt_password(password.encode(), role.encode(), b"scram-sha-256")
    admin.execute(
        sql.SQL(
            "CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD {}"
        ).format(sql.Identifier(role), sql.Literal(verifier.decode()))
    )


@contextmanager
def disposable():
    settings = Settings()
    if (settings.db_host, settings.db_port, settings.postgres_db, settings.db_user) != (
        "127.0.0.1",
        5433,
        "chinar_dev",
        "chinar_app",
    ):
        raise RuntimeError("Expected the local Chinar Compose configuration")
    bootstrap = Bootstrap(_env_file=Settings.model_config["env_file"], _env_file_encoding="utf8")
    tag = secrets.token_hex(8)
    name = f"chinar_test_{tag}"
    db = sql.Identifier(name)
    with (
        psycopg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user="postgres",
            password=bootstrap.postgres_password.get_secret_value(),
            dbname=settings.postgres_db,
            connect_timeout=4,
            autocommit=True,
        ) as admin,
        ExitStack() as cleanup,
    ):
        if admin.info.server_version // 10000 != 17:
            raise RuntimeError("Expected PostgreSQL 17")
        print("PostgreSQL", admin.execute("SHOW server_version").fetchone()[0])
        roles = {}
        for suffix in ("owner", "runtime", "reader"):
            role = f"{name}_{suffix}"
            password = secrets.token_hex(24)
            local_role(admin, role, password)
            cleanup.callback(admin.execute, sql.SQL("DROP ROLE {}").format(sql.Identifier(role)))
            roles[suffix] = settings.model_copy(
                update={"postgres_db": name, "db_user": role, "db_password": SecretStr(password)}
            )

        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(db))
        cleanup.callback(admin.execute, sql.SQL("DROP DATABASE {}").format(db))
        admin.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(db))
        for cfg in roles.values():
            admin.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                    db, sql.Identifier(cfg.db_user)
                )
            )
        admin.execute(
            sql.SQL("GRANT TEMP ON DATABASE {} TO {}").format(
                db, sql.Identifier(roles["runtime"].db_user)
            )
        )
        with psycopg.connect(
            host=settings.db_host,
            port=settings.db_port,
            user="postgres",
            dbname=name,
            password=bootstrap.postgres_password.get_secret_value(),
            connect_timeout=4,
        ) as control:
            control.execute(
                sql.SQL("GRANT CREATE ON SCHEMA public TO {}").format(
                    sql.Identifier(roles["owner"].db_user)
                )
            )
        config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        config.attributes.update(
            disposable=name,
            owner_url=roles["owner"].database_url(),
            runtime=roles["runtime"].db_user,
            reader=roles["reader"].db_user,
        )
        engines = {key: open_engine(value) for key, value in roles.items()}
        for engine in engines.values():
            cleanup.callback(engine.dispose)
        with engines["owner"].connect() as connection:
            assert connection.scalar(sa.text("SELECT current_database()")) == name
            assert not sa.inspect(connection).get_table_names()
        yield config, engines


def disposable_work(tmp_path: Path):
    """Return B-work backed by local data or a temporary generated fixture (for clean CI)."""
    small_dir = etl_source.DATA / "generated" / "small"
    if (small_dir / "manifest.json").exists():
        return etl_source.release(etl_source.WORK)
    target = tmp_path / "small"
    generate(SimConfig(), target)
    return etl_source.workspace(etl_source.release("B-small", target))
