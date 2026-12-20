"""Operator-only, committed, release-scoped intelligence."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from ..access import access, authorize, permitted
from ..analytics.router import context
from ..analytics.schemas import Key, Snapshot
from . import catering, inventory, planning, procurement, replenishment, waste
from . import schemas as sc
from .common import check_scope, complete

router = APIRouter(
    prefix="/datasets/{dataset_id}",
    dependencies=[Depends(authorize)],
    tags=["Operational intelligence"],
)


def run(request, dataset_id, q, service, *args):
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = context(s, src, rev, q)
        check_scope(s, ctx, q, event=args[0] if args else None)
        if isinstance(q, sc.Span):
            if not complete(s, ctx, q.start, q.end, q.outlet_id):
                raise HTTPException(422)
            if isinstance(q, sc.Events) and q.as_of:
                first, last = map(date.fromisoformat, ctx.coverage)
                if not first <= q.as_of <= last:
                    raise HTTPException(422)
        return service(s, ctx, q, request.state.request_id, *args)


@router.get("/inventory")
def stock(
    request: Request, dataset_id: str, q: Annotated[sc.StockQuery, Query()]
) -> sc.Result[sc.Stock, sc.StockQuery]:
    """Historical closing stock, expiry lots, issue cost and calendar turnover."""
    return run(request, dataset_id, q, inventory.stock)


@router.get("/inventory/movements")
def flows(
    request: Request, dataset_id: str, q: Annotated[sc.FlowQuery, Query()]
) -> sc.Result[sc.Flow, sc.FlowQuery]:
    """Ledger posting counts, signed quantities and production usage by unit."""
    return run(request, dataset_id, q, inventory.flows)


@router.get("/inventory/reorder")
def reorder(
    request: Request, dataset_id: str, q: Annotated[sc.PolicyQuery, Query()]
) -> sc.Result[sc.Advice, sc.PolicyQuery]:
    """Trailing 28 calendar days, expiry-adjusted position and pack calculation."""
    return run(request, dataset_id, q, replenishment.reorder)


@router.get("/inventory/stockouts")
def stockouts(
    request: Request, dataset_id: str, q: Annotated[sc.Rejections, Query()]
) -> sc.Result[sc.Rejected, sc.Rejections]:
    """Rejected dish requests grouped by cause, including capacity restrictions."""
    return run(request, dataset_id, q, inventory.rejected)


@router.get("/purchases")
def buying(
    request: Request, dataset_id: str, q: Annotated[sc.Buying, Query()]
) -> sc.Result[sc.Procurement, sc.Buying]:
    """Order cohorts at window end and receipt-date spend by supplier and ingredient."""
    return run(request, dataset_id, q, procurement.purchases)


@router.get("/events")
def events(request: Request, dataset_id: str, q: Annotated[sc.Events, Query()]) -> sc.EventReport:
    """Service-date cohorts and delivered event economics by outlet, type and state."""
    return run(request, dataset_id, q, catering.events)


@router.get("/events/{id}/result")
def detail(
    request: Request, dataset_id: str, id: Key, q: Annotated[Snapshot, Query()]
) -> sc.Result[sc.EventDetail, Snapshot]:
    """One event at the committed revision. Contribution excludes shared overhead."""
    return run(request, dataset_id, q, catering.detail, id)


@router.get("/events/{id}/plan")
def plan(
    request: Request, dataset_id: str, id: Key, q: Annotated[sc.PlanQuery, Query()]
) -> sc.Plan:
    """Use a pre-service close or an open same-day plan. No reservation is posted."""
    return run(request, dataset_id, q, planning.plan, id)


@router.get("/waste/analysis")
def analysis(request: Request, dataset_id: str, q: Annotated[sc.LossQuery, Query()]) -> sc.Waste:
    """Incident quantities, historical costs, throughput and cohort rates and review evidence."""
    return run(request, dataset_id, q, waste.waste)
