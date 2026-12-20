"""Authenticated forecast history, evidence and current projections. No training over HTTP."""

from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field, JsonValue
from sqlalchemy import select

from ..access import Envelope, access, authorize, permitted
from ..analytics.router import context
from ..analytics.schemas import Key, Snapshot
from ..models.forecast import ForecastRun, ModelRun
from .evaluation import split
from .extract import extract, supported
from .registry import current
from .series import History, Point, Scope, Unavailable, profile
from .supply import MaterialDay, Suggestion, material_days, recommendations

router = APIRouter(
    prefix="/datasets/{dataset_id}", dependencies=[Depends(authorize)], tags=["Forecasting"]
)


class Capabilities(Envelope):
    targets: list[str]
    horizons: dict[str, int]
    restrictions: list[str]


class Historical(Envelope):
    scope: History
    unit: str
    points: list[Point]
    profile: dict[str, JsonValue]
    eligibility: str


class Run(BaseModel):
    id: int
    series: str
    target: str
    grain: str
    outlet_id: int
    dish_id: int | None
    segment: str | None
    revision: int
    model: str | None
    version: str
    unit: str
    origin: date
    created_at: datetime
    status: Literal["current", "superseded", "stale", "failed"]
    failure: str | None


class RunPage(Envelope):
    items: list[Run]


class Estimate(BaseModel):
    day: date
    value: Decimal = Field(ge=0)


class Result(Envelope):
    run: Run | None = None
    refit_id: str | None = None
    generated_at: datetime | None = None
    horizon: int | None = None
    assumptions: list[str] = []
    predictions: list[Estimate] = []
    evidence: dict[str, JsonValue] | None = None
    reason: str | None = None
    uncertainty: str = "INSUFFICIENT_CALIBRATION"
    label: str = "FORECAST_INDEPENDENT_SERIES"


class Projection(Envelope):
    outlet_id: int
    model_ids: list[int]
    days: list[MaterialDay]
    suggestions: list[Suggestion]
    label: str = "ESTIMATED_RESTAURANT_ONLY_SEPARATE_RESERVATIONS"


class Future(Scope):
    steps: int | None = Field(None, ge=1, le=7)


class Page(Snapshot):
    before: Key | None = None
    limit: int = Field(30, ge=1, le=100)


class Supply(Snapshot):
    outlet_id: Key
    planning: bool = False


@contextmanager
def read(request, dataset_id, q):
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = context(s, src, rev, q)
        try:
            yield s, src, dict(context=ctx, request_id=request.state.request_id)
        except Unavailable as exc:
            raise HTTPException(404 if str(exc) == "UNKNOWN_SERIES" else 422) from None


def describe(m, rev, last):
    status = (
        "failed"
        if m.failure
        else "stale"
        if m.revision != rev
        else "current"
        if m.id == last
        else "superseded"
    )
    return Run.model_validate(dict(vars(m), version=m.fingerprint, status=status))


def detail(s, meta, m, steps=None):
    rev = meta["context"].revision
    latest = current(s, m.series, rev)
    run = describe(m, rev, latest.id if latest else None)
    f = s.scalar(select(ForecastRun).where(ForecastRun.model_run_id == m.id))
    if not f and not m.failure:
        raise HTTPException(409)
    return Result(
        **meta,
        run=run,
        evidence=m.evidence | dict(input_hash=m.input_hash),
        refit_id=f.refit_id if f else None,
        generated_at=f.created_at if f else None,
        horizon=f.horizon if f else None,
        assumptions=[
            "SAME_DAY_NET_INR"
            if m.target == "revenue"
            else "OBSERVED_SERVINGS"
            if m.unit == "servings"
            else "FULFILLED_PORTIONS_ONLY",
            "INDEPENDENT_GRAINS",
            "BASELINES_ONLY" if m.evidence.get("sparse") else "LOCAL_SERIES",
        ],
        predictions=f.predictions[:steps] if f else [],
        reason=m.failure or ("STALE_REVISION" if run.status == "stale" else None),
    )


@router.get("/forecasts/capabilities")
def capabilities(
    request: Request, dataset_id: str, q: Annotated[Snapshot, Query()]
) -> Capabilities:
    with read(request, dataset_id, q) as (_, src, meta):
        targets = {"A1": [], "A2": ["demand"]}.get(src.code, ["demand", "revenue", "ingredients"])
        reasons = {
            "A1": ["INCOMPLETE_A1_COVERAGE"],
            "A2": ["UNKNOWN_DATES", "NO_FINANCIALS"],
        }
        first, last = map(date.fromisoformat, src.meta["date_coverage"])
        if src.code.startswith("B-") and (last - first).days + 1 < 112:
            reasons[src.code] = ["INSUFFICIENT_HISTORY"]
        return Capabilities(
            **meta,
            targets=targets,
            horizons={"day": 7, "week": 4},
            restrictions=reasons.get(src.code, ["FULFILLED_ONLY"]),
        )


@router.get("/forecasts/history")
def history(request: Request, dataset_id: str, q: Annotated[History, Query()]) -> Historical:
    with read(request, dataset_id, q) as (s, src, meta):
        points = extract(s, src, q)
        try:
            _, sparse = split(points, q)
            reason = "BASELINES_ONLY" if sparse else "ELIGIBLE"
        except Unavailable as error:
            reason = str(error)
        return Historical(
            **meta,
            scope=q,
            unit=supported(src, q),
            points=points,
            profile=profile(points, q.grain),
            eligibility=reason,
        )


@router.get("/model-runs")
def registry(request: Request, dataset_id: str, q: Annotated[Page, Query()]) -> RunPage:
    with read(request, dataset_id, q) as (s, src, meta):
        if src.code == "A1":
            raise HTTPException(422)
        stmt = select(ModelRun).order_by(ModelRun.id.desc()).limit(q.limit)
        if q.before:
            stmt = stmt.where(ModelRun.id < q.before)
        rev = meta["context"].revision
        from sqlalchemy import func

        last = dict(
            s.execute(
                select(ModelRun.series, func.max(ModelRun.id))
                .where(ModelRun.revision == rev, ModelRun.failure.is_(None))
                .group_by(ModelRun.series)
            ).all()
        )
        return RunPage(
            **meta, items=[describe(m, rev, last.get(m.series)) for m in s.scalars(stmt)]
        )


@router.get("/model-runs/{id}")
def run(request: Request, dataset_id: str, id: Key, q: Annotated[Snapshot, Query()]) -> Result:
    with read(request, dataset_id, q) as (s, src, meta):
        m = s.get(ModelRun, (src.scope, id))
        if not m:
            raise HTTPException(404)
        return detail(s, meta, m)


@router.get("/forecasts")
def forecast(request: Request, dataset_id: str, q: Annotated[Future, Query()]) -> Result:
    with read(request, dataset_id, q) as (s, src, meta):
        supported(src, q)
        if q.steps and q.steps > q.horizon:
            raise HTTPException(422)
        rev = meta["context"].revision
        m = current(s, q.key, rev)
        if not m:
            if s.scalar(
                select(ModelRun.id)
                .where(
                    ModelRun.series == q.key, ModelRun.revision != rev, ModelRun.failure.is_(None)
                )
                .limit(1)
            ):
                raise HTTPException(409)
            points = extract(s, src, q)
            try:
                split(points, q)
            except Unavailable as exc:
                return Result(**meta, reason=str(exc))
            return Result(**meta, reason="NO_COMPLETED_RUN")
        return detail(s, meta, m, q.steps)


@router.get("/forecasts/ingredients")
def ingredients(request: Request, dataset_id: str, q: Annotated[Supply, Query()]) -> Projection:
    with read(request, dataset_id, q) as (s, _, meta):
        ctx = meta["context"]
        ids, days = material_days(s, ctx, q.outlet_id)
        advice = (
            recommendations(s, ctx, q.outlet_id, days, meta["request_id"]) if q.planning else []
        )
        return Projection(
            **meta, outlet_id=q.outlet_id, model_ids=ids, days=days, suggestions=advice
        )
