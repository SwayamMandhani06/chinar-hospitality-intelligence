"""Shared PostgreSQL types, keys and provenance for the release-scoped schema."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

Money = Annotated[Decimal, mapped_column(sa.Numeric(20, 6))]
Quantity = Annotated[Decimal, mapped_column(sa.Numeric(24, 9))]


class Base(DeclarativeBase):
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        if "__tablename__" in cls.__dict__:
            # A bounded NUMERIC rejects infinities but PostgreSQL still accepts NaN.
            for column in list(cls.__table__.columns):
                if isinstance(column.type, sa.Numeric):
                    cls.__table__.append_constraint(
                        check(f"finite_{column.name}", f"{column.name} <> 'NaN'::numeric")
                    )

    type_annotation_map = {
        str: sa.Text(),
        int: sa.BigInteger(),
        datetime: sa.DateTime(timezone=True),
    }
    metadata = sa.MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )


def ref(parent: str, column: str | None = None, *, name: str | None = None, **context: str):
    """Include dataset and, where necessary, matching outlet, material or other keys."""
    return sa.ForeignKeyConstraint(
        ["dataset_id", column or parent + "_id", *context],
        [f"{parent}.{key}" for key in ("dataset_id", "id", *context.values())],
        name=name,
        ondelete="RESTRICT",
    )


def unique(*columns: str):
    return sa.UniqueConstraint("dataset_id", *columns)


def check(name: str, condition: str):
    return sa.CheckConstraint(condition, name=name)


def one_of(column: str, *choices: str):
    values = ", ".join(repr(value) for value in choices)
    return check(column, f"{column} IN ({values})")


class Scoped(Base):
    __abstract__ = True
    dataset_id: Mapped[str] = mapped_column(
        sa.ForeignKey("dataset.dataset_id", ondelete="RESTRICT"), primary_key=True, sort_order=-2
    )
    id: Mapped[int] = mapped_column(primary_key=True, sort_order=-1)


class Fact(Scoped):
    __abstract__ = True
    source_key: Mapped[str]
    source_row_id: Mapped[int | None]
    command_id: Mapped[int | None]
    revision: Mapped[int]
    recorded_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    available_at: Mapped[datetime | None]


def fact(*constraints):
    return (
        unique("source_key"),
        ref("source_row"),
        ref("command"),
        check("origin", "num_nonnulls(source_row_id, command_id) = 1"),
        check("identity", "revision > 0 AND btrim(source_key) <> ''"),
        *constraints,
    )
