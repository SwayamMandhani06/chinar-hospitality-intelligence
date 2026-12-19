"""Authenticated, revision-bound dataset reads."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select

from ..access import access, authorize, permitted
from ..etl.storage import TABLES, receipt
from ..resources import metadata
from .queries import ticket_lines
from .schemas import Key, Menu, Overview, Peak, Profit, Report, Snapshot, Ticket, Trend
from .service import report

router = APIRouter(
    prefix="/datasets/{dataset_id}",
    dependencies=[Depends(authorize)],
    tags=["Historical analytics"],
)


def context(session, src, rev, q):
    if not rev or (q.revision is not None and rev != q.revision) or not receipt(session, src):
        raise HTTPException(409)
    return metadata(session, src, rev)


def run(request, dataset_id, q, insights=False):
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        ctx = context(session, src, rev, q)
        return report(session, ctx, q, request.state.request_id, insights)


@router.get("/overview")
def overview(request: Request, dataset_id: str, q: Annotated[Overview, Query()]) -> Report:
    """Sales and financial summary, or accepted public observations only."""
    return run(request, dataset_id, q)


@router.get("/insights")
def insights(request: Request, dataset_id: str, q: Annotated[Overview, Query()]) -> Report:
    """Revenue direction with the comparable intervals and revision-pinned evidence."""
    if q.status == "cancelled":
        raise HTTPException(422)
    return run(request, dataset_id, q, True)


@router.get("/sales/trends")
def trends(request: Request, dataset_id: str, q: Annotated[Trend, Query()]) -> Report:
    """Calendar series clipped to the requested local date range."""
    return run(request, dataset_id, q)


@router.get("/sales/menu")
def menu(request: Request, dataset_id: str, q: Annotated[Menu, Query()]) -> Report:
    """Simulated dish or category contributions, with competition ranks."""
    return run(request, dataset_id, q)


@router.get("/sales/peaks")
def peaks(request: Request, dataset_id: str, q: Annotated[Peak, Query()]) -> Report:
    """Local historical patterns. No A2 hours or unverified A1 peaks."""
    return run(request, dataset_id, q)


@router.get("/profitability")
def profitability(request: Request, dataset_id: str, q: Annotated[Profit, Query()]) -> Report:
    """Simulated financial breakdown. Common charges require date and outlet scope."""
    return run(request, dataset_id, q)


@router.get("/orders/{id}")
def order(request: Request, dataset_id: str, id: Key, q: Annotated[Snapshot, Query()]) -> Ticket:
    """Redacted simulated ticket, allocated concessions and serving totals."""
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        ctx = context(session, src, rev, q)
        if "sales_order" not in ctx.capabilities:
            raise HTTPException(422)
        table = TABLES["sales_order"]
        row = session.execute(select(table).where(table.c.id == id)).mappings().one_or_none()
        if not row:
            raise HTTPException(404)
        lines = ticket_lines(session, id)
        if len(lines) > 200:
            raise HTTPException(413)
        return Ticket(
            context=ctx,
            request_id=request.state.request_id,
            lines=lines,
            **{
                k: row[k]
                for k in (
                    "id",
                    "outlet_id",
                    "business_date",
                    "ordered_on",
                    "status",
                    "segment",
                    "event_id",
                )
            },
        )
