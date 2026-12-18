"""Alembic runs under a dedicated DDL login, never the API login."""

import os

from sqlalchemy import create_engine, pool, text

from alembic import context
from app.config import Settings
from app.models import Base

config = context.config
settings = Settings()
config.attributes.setdefault("runtime", settings.db_user)
config.attributes.setdefault("reader", "chinar_reader")


def migrate():
    with context.begin_transaction():
        context.run_migrations()


def online():
    url = config.attributes.get("owner_url")
    if url is None:
        password = os.environ.get("CHINAR_OWNER_PASSWORD")
        if not password:
            raise RuntimeError("Set CHINAR_OWNER_PASSWORD for the offline migration login")
        url = settings.database_url().set(username="chinar_owner", password=password)
    engine = create_engine(
        url, poolclass=pool.NullPool, hide_parameters=True, connect_args={"connect_timeout": 4}
    )
    try:
        with engine.connect() as connection:
            with connection.begin():
                limited = connection.scalar(
                    text("""
                    SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls)
                    FROM pg_roles WHERE rolname = current_user
                """)
                )
                if not limited or url.username in {
                    config.attributes["runtime"],
                    config.attributes["reader"],
                }:
                    raise RuntimeError("Expected a separate limited migration role")
            context.configure(
                connection=connection,
                target_metadata=Base.metadata,
                compare_type=True,
                compare_server_default=True,
            )
            migrate()
    finally:
        engine.dispose()


if context.is_offline_mode():
    context.configure(
        url="postgresql+psycopg://", target_metadata=Base.metadata, literal_binds=True
    )
    migrate()
else:
    online()
