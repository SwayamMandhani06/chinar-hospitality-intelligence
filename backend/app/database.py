from sqlalchemy import Engine, create_engine, text

from .config import Settings


def open_engine(settings: Settings) -> Engine:
    # Connection creation stays lazy so liveness survives a database outage.
    return create_engine(
        settings.database_url(),
        pool_pre_ping=True,
        pool_timeout=2,
        pool_size=3,
        max_overflow=2,
        connect_args={"connect_timeout": 3, "options": "-c statement_timeout=3000"},
        hide_parameters=True,
    )


def probe(engine: Engine) -> bool:
    with engine.connect() as connection:
        return connection.scalar(text("SELECT 1")) == 1
