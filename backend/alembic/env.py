"""Connectivity only. Schema ownership and version scripts follow data profiling."""

from alembic import context
from app.config import Settings
from app.database import open_engine

settings = Settings()

if context.is_offline_mode():
    context.configure(url=settings.database_url(), literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = open_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
