"""Authenticated reporting, multi-page PDF, full-dataset CSV, and Power BI snapshot routes."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from ..access import access, authorize, permitted
from ..analytics.router import context
from ..analytics.schemas import Key, Snapshot
from ..auth import has_permission
from .pdf import render_report_pdf
from .schemas import ExportTable, ReportPreview, ReportType
from .service import (
    EXPORT_SPECS,
    build_powerbi_snapshot_zip,
    build_report,
    query_bi_view_csv,
)

router = APIRouter(
    prefix="/datasets/{dataset_id}",
    dependencies=[Depends(authorize)],
    tags=["Business reporting & exports"],
)


def _require_export(request: Request):
    role = getattr(request.state, "actor_role", "administrator")
    if not has_permission(role, "export"):
        raise HTTPException(403)


@router.get("/reports/preview", response_model=ReportPreview)
def preview_report(
    request: Request,
    dataset_id: str,
    type: Annotated[ReportType, Query()] = "executive",
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
    outlet_id: Annotated[Key | None, Query()] = None,
    revision: Annotated[int | None, Query(ge=0)] = None,
):
    """Return authoritative report KPIs, chart points, and table rows for UI preview."""
    _require_export(request)
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        ctx = context(session, src, rev, Snapshot(revision=revision))
        return build_report(
            session,
            ctx,
            type,
            request.state.request_id,
            start=start,
            end=end,
            outlet_id=outlet_id,
        )


@router.get("/reports/business")
def download_business_pdf(
    request: Request,
    dataset_id: str,
    type: Annotated[ReportType, Query()] = "executive",
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
    outlet_id: Annotated[Key | None, Query()] = None,
    revision: Annotated[int | None, Query(ge=0)] = None,
):
    """Generate and stream a multi-page Chinar-branded PDF report from PostgreSQL."""
    _require_export(request)
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        ctx = context(session, src, rev, Snapshot(revision=revision))
        preview = build_report(
            session,
            ctx,
            type,
            request.state.request_id,
            start=start,
            end=end,
            outlet_id=outlet_id,
        )
        pdf_bytes = render_report_pdf(preview)
        filename = f"Chinar_{type}_rev{rev}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


@router.get("/exports/{export_table}")
def export_analytical_csv(
    request: Request,
    dataset_id: str,
    export_table: ExportTable,
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
    outlet_id: Annotated[Key | None, Query()] = None,
    revision: Annotated[int | None, Query(ge=0)] = None,
):
    """Stream full filtered rows (no pagination cap) from an allowlisted BI view as CSV."""
    _require_export(request)
    src = permitted(request, dataset_id)
    spec = EXPORT_SPECS[export_table]
    with access(request, src) as (session, rev):
        context(session, src, rev, Snapshot(revision=revision))
        csv_bytes, _, _ = query_bi_view_csv(
            session,
            view_name=str(spec["view"]),
            date_col=spec["date_col"],
            outlet_col=spec["outlet_col"],
            order_by=str(spec["order"]),
            start=start,
            end=end,
            outlet_id=outlet_id,
        )
        filename = f"chinar_{export_table}_rev{rev}.csv"
        return Response(
            content=csv_bytes,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


@router.get("/reports/snapshot")
def export_powerbi_snapshot(
    request: Request,
    dataset_id: str,
    start: Annotated[date | None, Query()] = None,
    end: Annotated[date | None, Query()] = None,
    outlet_id: Annotated[Key | None, Query()] = None,
    revision: Annotated[int | None, Query(ge=0)] = None,
):
    """Download a scoped Power BI ZIP snapshot (star-schema CSVs, DAX, TMDL, manifest)."""
    _require_export(request)
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        ctx = context(session, src, rev, Snapshot(revision=revision))
        zip_bytes, _ = build_powerbi_snapshot_zip(
            session, ctx, start=start, end=end, outlet_id=outlet_id
        )
        filename = f"Chinar_PowerBI_Snapshot_rev{rev}.zip"
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
