from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from .config import Settings


def open_engine(settings: Settings) -> Engine:
    # Connection creation stays lazy so liveness survives a database outage.
    return create_engine(
        settings.database_url(),
        pool_pre_ping=True,
        pool_timeout=2,
        pool_size=6,
        max_overflow=4,
        connect_args={"connect_timeout": 3, "options": "-c statement_timeout=3000"},
        hide_parameters=True,
    )


def probe(engine: Engine) -> bool:
    with engine.connect() as connection:
        return connection.scalar(text("SELECT 1")) == 1


@contextmanager
def scoped_session(engine: Engine, dataset_id: str) -> Iterator[Session]:
    """The caller must authorize the dataset before entering this transaction."""
    if not dataset_id.strip():
        raise ValueError("A dataset is required")
    with Session(engine, autobegin=False) as session, session.begin():
        session.execute(
            text("SELECT set_config('chinar.dataset_id', :scope, true)"),
            {"scope": dataset_id},
        )
        yield session
