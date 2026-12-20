"""Private, release-local, append-only segment snapshots."""

from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Money, Scoped, check, one_of, ref, unique


class SegmentRun(Scoped):
    __tablename__ = "segment_run"
    revision: Mapped[int]
    start_date: Mapped[date]
    cutoff: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    fingerprint: Mapped[str]
    outcome: Mapped[str]
    evidence: Mapped[dict] = mapped_column(JSONB)
    __table_args__ = (
        unique("id", "revision"),
        one_of("outcome", "selected", "abstained", "failed"),
        check("window", "id>0 AND revision>0 AND cutoff-start_date=180"),
        check("metadata", "jsonb_typeof(evidence)='object' AND fingerprint ~ '^[0-9a-f]{64}$'"),
    )


class SegmentAssignment(Scoped):
    __tablename__ = "segment_assignment"
    revision: Mapped[int]
    segment_run_id: Mapped[int]
    customer_id: Mapped[int]
    cluster: Mapped[int]
    days: Mapped[int]
    orders: Mapped[int]
    monetary: Mapped[Money]
    __table_args__ = (
        ref("segment_run", revision="revision"),
        ref("customer"),
        unique("segment_run_id", "customer_id"),
        check("features", "days BETWEEN 1 AND 180 AND orders>0 AND cluster BETWEEN 0 AND 5"),
    )
