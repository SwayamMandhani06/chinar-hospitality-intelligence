"""Append-only derived evidence. No model binaries or raw event records."""

from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Scoped, check, one_of, ref, unique


class ModelRun(Scoped):
    __tablename__ = "model_run"
    revision: Mapped[int]
    series: Mapped[str]
    outlet_id: Mapped[int]
    dish_id: Mapped[int | None]
    target: Mapped[str]
    grain: Mapped[str]
    segment: Mapped[str | None]
    unit: Mapped[str]
    origin: Mapped[date]
    fingerprint: Mapped[str]
    input_hash: Mapped[str]
    actor: Mapped[str] = mapped_column(server_default=sa.text("CURRENT_USER"))
    created_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    model: Mapped[str | None]
    failure: Mapped[str | None]
    evidence: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (
        ref("outlet"),
        ref("dish"),
        unique("id", "revision"),
        one_of("target", "demand", "revenue"),
        one_of("grain", "day", "week"),
        one_of("unit", "INR", "servings", "portions"),
        one_of("segment", "restaurant", "catering"),
        check("identity", "revision>0 AND id>0 AND num_nonnulls(model,failure)=1"),
        check("digest", "fingerprint ~ '^[0-9a-f]{64}$' AND input_hash ~ '^[0-9a-f]{64}$'"),
        check("metadata", "jsonb_typeof(evidence)='object'"),
        sa.Index(
            "uq_completed_model",
            "dataset_id",
            "fingerprint",
            unique=True,
            postgresql_where=sa.text("failure IS NULL"),
        ),
        sa.Index("ix_model_series", "dataset_id", "series", "revision", "id"),
    )


class ForecastRun(Scoped):
    __tablename__ = "forecast_run"
    model_run_id: Mapped[int]
    revision: Mapped[int]
    refit_id: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    horizon: Mapped[int]
    predictions: Mapped[list] = mapped_column(JSONB)
    __table_args__ = (
        ref("model_run", revision="revision"),
        unique("model_run_id"),
        unique("refit_id"),
        check(
            "complete",
            "horizon IN (4,7) AND jsonb_typeof(predictions)='array' "
            "AND jsonb_array_length(predictions)=horizon",
        ),
    )
