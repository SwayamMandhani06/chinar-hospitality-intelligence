"""Authenticated simulated customer reporting. No HTTP fitting or assignment exports."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, JsonValue
from sqlalchemy import func, select

from ..access import Envelope, access, authorize, permitted
from ..analytics.router import context
from ..analytics.schemas import Key, Snapshot
from ..models.customers import SegmentRun
from .analytics import Period, extract
from .registry import latest

router = APIRouter(
    prefix="/datasets/{dataset_id}/customers", dependencies=[Depends(authorize)], tags=["Customers"]
)


class Buyer(BaseModel):
    customer_id: int
    days: int
    orders: int
    monetary: Decimal
    score: list[int]
    first_observed: date
    first_in_window: date
    last: date
    average_gap_days: Decimal | None
    aov: Decimal
    preferences: dict[str, list[int | str]]


class Cell(BaseModel):
    cohort: date
    month: date
    initial: int
    buyers: int
    revenue: Decimal
    complete: bool
    retention_pct: Decimal | None


class Totals(BaseModel):
    registered: int
    active: int
    without_window_purchase: int
    inactive: int
    never_observed: int
    new: int
    returning: int
    repeat: int
    repeat_pct: Decimal | None
    identified_orders: int
    anonymous_orders: int
    coverage_pct: Decimal | None
    identified_revenue: Decimal
    anonymous_revenue: Decimal
    total_revenue: Decimal
    revenue_coverage_pct: Decimal | None
    average_spend: Decimal | None
    median_spend: Decimal | None
    orders_per_buyer: Decimal | None
    aov: Decimal | None
    top_count: int
    top_revenue: Decimal
    top_pct: Decimal | None
    frequency: dict[int, int]
    spend_deciles: list[Decimal]


class Report(Envelope):
    period: Period
    reason: str | None = None
    definitions: str = "K17-K19, K28. Completed tickets, exclusive end, first observed in scope."
    totals: Totals | None = None
    cohorts: list[Cell] = []
    buyers: list[Buyer] = []
    next_after: int | None = None


class Page(Period):
    after: Key | None = None
    limit: int = Field(50, ge=1, le=200)


def report(request, dataset_id, q):
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = context(s, src, rev, q)
        result = dict(context=ctx, request_id=request.state.request_id, period=q)
        if "customer" not in ctx.capabilities:
            return Report(**result, reason="NO_STABLE_IDENTITY")
        try:
            totals, buyers, cells, _ = extract(s, q)
        except ValueError as exc:
            if str(exc) not in {"MISSING_CONSIDERATION", "INCOMPLETE_SERVICE_COVERAGE"}:
                raise
            return Report(**result, reason=str(exc))
        if not totals["active"]:
            result["reason"] = "NO_IDENTIFIED_PURCHASES"
        if isinstance(q, Page):
            rows = [b for b in buyers if b["customer_id"] > (q.after or 0)]
            return Report(
                **result,
                totals=totals,
                buyers=rows[: q.limit],
                next_after=rows[q.limit - 1]["customer_id"] if len(rows) > q.limit else None,
            )
        return Report(**result, totals=totals, cohorts=cells)


@router.get("/summary")
def summary(request: Request, dataset_id: str, q: Annotated[Period, Query()]) -> Report:
    """K28, concentration and monthly cohorts. Percentages use identified buyers unless coverage."""
    return report(request, dataset_id, q)


@router.get("/rfm")
def rfm(request: Request, dataset_id: str, q: Annotated[Page, Query()]) -> Report:
    """Private paginated buyer features and tied preferences. No contacts."""
    return report(request, dataset_id, q)


class Selection(Snapshot):
    end: date


class History(Snapshot):
    before: Key | None = None
    limit: int = Field(30, ge=1, le=100)


class Run(BaseModel):
    id: int
    revision: int
    start: date
    end: date
    created_at: datetime
    outcome: Literal["selected", "abstained", "failed"]
    status: Literal["current", "stale", "superseded", "failed"]
    evidence: dict[str, JsonValue] | None = None


class Results(Envelope):
    runs: list[Run] = []
    reason: str | None = None


def lookup(request, dataset_id, q, rid=None):
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = context(s, src, rev, q)
        result = Results(context=ctx, request_id=request.state.request_id)
        if "customer" not in ctx.capabilities:
            result.reason = "NO_STABLE_IDENTITY"
            return result
        if isinstance(q, Selection):
            row = latest(s, q.end)
            if not row or row.revision != rev:
                result.reason = "STALE" if row else "NO_RUN"
                return result
            rows = [row]
            result.reason = row.evidence["reason"]
        elif rid:
            row = s.scalar(select(SegmentRun).where(SegmentRun.id == rid))
            if not row:
                raise HTTPException(404)
            rows = [row]
        else:
            stmt = select(SegmentRun).order_by(SegmentRun.id.desc()).limit(q.limit)
            if q.before:
                stmt = stmt.where(SegmentRun.id < q.before)
            rows = s.scalars(stmt).all()
        newest = dict(
            s.execute(
                select(SegmentRun.cutoff, func.max(SegmentRun.id))
                .where(
                    SegmentRun.cutoff.in_({r.cutoff for r in rows}), SegmentRun.outcome != "failed"
                )
                .group_by(SegmentRun.cutoff)
            ).all()
        )
        for row in rows:
            status = "current"
            if row.outcome == "failed":
                status = "failed"
            elif row.revision != rev:
                status = "stale"
            elif newest[row.cutoff] != row.id:
                status = "superseded"
            result.runs.append(
                Run(
                    id=row.id,
                    revision=row.revision,
                    start=row.start_date,
                    end=row.cutoff,
                    created_at=row.created_at,
                    outcome=row.outcome,
                    status=status,
                    evidence=None if isinstance(q, History) else row.evidence,
                )
            )
        return result


@router.get("/segments")
def current(request: Request, dataset_id: str, q: Annotated[Selection, Query()]) -> Results:
    return lookup(request, dataset_id, q)


@router.get("/segments/history")
def history(request: Request, dataset_id: str, q: Annotated[History, Query()]) -> Results:
    return lookup(request, dataset_id, q)


@router.get("/segments/history/{run_id}")
def detail(
    request: Request, dataset_id: str, run_id: Key, q: Annotated[Snapshot, Query()]
) -> Results:
    return lookup(request, dataset_id, q, run_id)
