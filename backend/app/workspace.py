"""Client-facing business workspace resolution, activity feed, workbook export, and batch import."""

import csv
import hashlib
import io
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import Annotated
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill
from pydantic import BaseModel
from scripts.hospitality.validate import Invalid, require
from sqlalchemy import text

from .access import Context, Envelope, access, authorize, permitted
from .auth import has_permission
from .etl import storage
from .etl.source import CHINAR_WORK, WORK, WRITABLE_CODES, WRITABLE_SCOPES
from .etl.storage import scalar
from .operations.transaction import Writer, ensure
from .resources import metadata

router = APIRouter(dependencies=[Depends(authorize)], tags=["Workspace"])


def safe_excel_text(value):
    """Neutralize spreadsheet formula prefixes per OWASP CSV/Excel injection guidance."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


class BenchmarkInfo(BaseModel):
    code: str
    dataset_id: str
    name: str
    source_type: str
    attribution: str | None
    source_ref: str
    license: str
    coverage: list[str]
    limitations: str | None
    revision: int
    forecast_runs: int


class WorkspaceInfo(BaseModel):
    request_id: str
    workspace: Context
    benchmarks: list[BenchmarkInfo]
    user: dict | None = None


@router.get("/workspace")
def get_workspace(request: Request) -> WorkspaceInfo:
    """Resolve the single primary writable business workspace and separated public benchmarks."""
    by_code = {src.code: src for src in request.state.sources}
    primary_ctx = None
    for code in (CHINAR_WORK, WORK, "B-full"):
        candidate = by_code.get(code)
        if not candidate:
            continue
        try:
            with access(request, candidate) as (session, revision):
                primary_ctx = metadata(session, candidate, revision)
                break
        except HTTPException as exc:
            if exc.status_code not in (403, 404):
                raise
    if not primary_ctx:
        raise HTTPException(404)

    benchmarks: list[BenchmarkInfo] = []
    for code in ("A1", "A2", "B-full"):
        src = by_code.get(code)
        if not src:
            continue
        try:
            with access(request, src) as (session, rev):
                ctx = metadata(session, src, rev)
                runs = scalar(session, "SELECT count(*) FROM forecast_run") or 0
                benchmarks.append(
                    BenchmarkInfo(
                        code=code,
                        dataset_id=ctx.dataset_id,
                        name=ctx.name,
                        source_type=ctx.source_type,
                        attribution=ctx.attribution,
                        source_ref=ctx.source_ref,
                        license=ctx.license,
                        coverage=ctx.coverage,
                        limitations=ctx.limitations,
                        revision=ctx.revision,
                        forecast_runs=runs,
                    )
                )
        except HTTPException:
            continue

    user_info = None
    if getattr(request.state, "auth_user", None):
        user_info = request.state.auth_user.model_dump()

    return WorkspaceInfo(
        request_id=request.state.request_id,
        workspace=primary_ctx,
        benchmarks=benchmarks,
        user=user_info,
    )


class ActivityItem(BaseModel):
    id: int
    revision: int
    actor: str
    outcome: str
    operation: str
    summary: str
    recorded_at: datetime


class ActivityEnvelope(Envelope):
    items: list[ActivityItem]


@router.get("/datasets/{dataset_id}/activity")
def activity(
    request: Request,
    dataset_id: str,
    limit: Annotated[int, Query(ge=1, le=50)] = 15,
) -> ActivityEnvelope:
    """Return recent sanitized operational and import audit entries for this workspace."""
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = metadata(s, src, rev)
        rows = (
            s.execute(
                text(
                    """SELECT id, revision, actor, outcome, action, recorded_at,
                              command_id, import_batch_id
                       FROM audit_entry
                       ORDER BY id DESC LIMIT :lim"""
                ),
                {"lim": limit},
            )
            .mappings()
            .all()
        )
        items = []
        for r in rows:
            op = "import" if r["import_batch_id"] else "operation"
            summary = r["action"]
            if r["command_id"]:
                try:
                    parsed = json.loads(r["action"])
                    op = parsed.get("operation", "operation")
                    recs = parsed.get("records", {})
                    summary = ", ".join(f"{k} ({len(v)})" for k, v in recs.items()) or op
                except (ValueError, TypeError):
                    pass
            items.append(
                ActivityItem(
                    id=r["id"],
                    revision=r["revision"],
                    actor=r["actor"],
                    outcome=r["outcome"],
                    operation=op,
                    summary=summary,
                    recorded_at=r["recorded_at"],
                )
            )
        return ActivityEnvelope(
            request_id=request.state.request_id,
            context=ctx,
            items=items,
        )


@router.get("/datasets/{dataset_id}/export/workbook")
def export_workbook(request: Request, dataset_id: str):
    """Export a reconciled live Excel snapshot of the authorized business workspace."""
    if not has_permission(getattr(request.state, "actor_role", "administrator"), "export"):
        raise HTTPException(403)
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        ctx = metadata(s, src, rev)
        if not rev:
            raise HTTPException(409)
        if "sales_order" not in ctx.capabilities:
            raise HTTPException(422)

        header_fill = PatternFill("solid", fgColor="702B3B")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

        wb = Workbook(write_only=True)

        def write_sheet(
            title: str, headers: list[str], rows: list[list], formats: list[str | None]
        ):
            ws = wb.create_sheet(title=title)
            ws.freeze_panes = "A2"
            ws.append(
                [
                    _styled_cell(ws, h, fill=header_fill, font=header_font)
                    for h in headers
                ]
            )
            for row in rows:
                out_cells = []
                for val, fmt in zip(row, formats, strict=True):
                    safe_val = safe_excel_text(val)
                    if isinstance(safe_val, Decimal):
                        safe_val = float(safe_val)
                    if fmt and safe_val is not None:
                        out_cells.append(_styled_cell(ws, safe_val, num_format=fmt))
                    else:
                        out_cells.append(safe_val)
                ws.append(out_cells)
            if headers:
                end_col = chr(64 + min(len(headers), 26))
                ws.auto_filter.ref = f"A1:{end_col}{len(rows) + 1}"

        # 1. Provenance
        write_sheet(
            "README_Provenance",
            ["Field", "Value"],
            [
                ["Workspace", ctx.name],
                ["Dataset ID", ctx.dataset_id],
                ["Revision", rev],
                ["Coverage", " to ".join(ctx.coverage)],
                ["Currency", ctx.currency or "INR"],
                ["Exported At", datetime.now().isoformat(timespec="seconds")],
                ["Disclosure", ctx.limitations or "Simulated workspace snapshot"],
            ],
            [None, None],
        )

        # 2. Reconciliation Summary directly from PostgreSQL
        sales_tot = s.execute(
            text(
                """SELECT count(*) FILTER (WHERE status='completed') AS orders,
                          coalesce(sum(gross) FILTER (WHERE status='completed'),0) AS gross,
                          coalesce(sum(discount) FILTER (WHERE status='completed'),0) AS discount,
                          coalesce(sum(tax) FILTER (WHERE status='completed'),0) AS tax
                   FROM sales_order"""
            )
        ).one()
        refunds_tot = scalar(
            s, "SELECT coalesce(sum(amount),0) FROM refund WHERE status='posted'"
        ) or Decimal(0)
        cogs_tot = scalar(
            s,
            """SELECT coalesce(sum(v.served_portions * b.food_cost / b.prepared_portions), 0)
               FROM serving v JOIN prep_batch b ON b.id=v.batch_id""",
        ) or Decimal(0)
        exp_tot = scalar(
            s,
            "SELECT coalesce(sum(CASE WHEN reversal_of IS NULL THEN amount "
            "ELSE -amount END), 0) FROM expense",
        ) or Decimal(0)
        waste_tot = scalar(
            s,
            "SELECT coalesce(sum(cost_numerator::numeric / cost_denominator / 100000), 0) "
            "FROM waste WHERE cost_numerator IS NOT NULL",
        ) or Decimal(0)
        net_rev = (sales_tot.gross or Decimal(0)) - (sales_tot.discount or Decimal(0)) - refunds_tot
        gross_profit = net_rev - cogs_tot
        write_sheet(
            "Reconciliation_Summary",
            ["Metric", "Value", "Unit"],
            [
                ["Completed Orders", int(sales_tot.orders or 0), "orders"],
                ["Gross Sales (excl. tax)", round(sales_tot.gross or Decimal(0), 2), "INR"],
                ["Discounts", round(sales_tot.discount or Decimal(0), 2), "INR"],
                ["Posted Refunds", round(refunds_tot, 2), "INR"],
                ["Net Revenue (K03)", round(net_rev, 2), "INR"],
                ["Served Food COGS (K07)", round(cogs_tot, 2), "INR"],
                ["Gross Profit (K08)", round(gross_profit, 2), "INR"],
                ["Operating & Event Expenses (K33)", round(exp_tot, 2), "INR"],
                ["Food Waste Cost (K13)", round(waste_tot, 2), "INR"],
            ],
            [None, "₹#,##0.00", None],
        )

        # 3. Core operational snapshots
        dishes = s.execute(
            text(
                """SELECT d.id, d.name, c.name AS category, d.unit_price, d.revision
                   FROM dish d LEFT JOIN category c ON c.id=d.category_id ORDER BY d.id"""
            )
        ).all()
        write_sheet(
            "Menu_Items",
            ["dish_id", "name", "category", "unit_price_inr", "revision"],
            [[r.id, r.name, r.category, r.unit_price, r.revision] for r in dishes],
            ["#,##0", None, None, "₹#,##0.00", "#,##0"],
        )

        orders = s.execute(
            text(
                """SELECT o.id, o.ticket_key, ot.name AS outlet, o.business_date, o.segment,
                          o.channel, o.status, o.gross, o.discount, o.tax, o.amount_due, o.revision
                   FROM sales_order o JOIN outlet ot ON ot.id=o.outlet_id
                   ORDER BY o.id DESC LIMIT 50000"""
            )
        ).all()
        write_sheet(
            "Sales_Orders",
            [
                "order_id",
                "ticket_key",
                "outlet",
                "business_date",
                "segment",
                "channel",
                "status",
                "gross_inr",
                "discount_inr",
                "tax_inr",
                "amount_due_inr",
                "revision",
            ],
            [list(r) for r in orders],
            [
                "#,##0",
                None,
                None,
                "yyyy-mm-dd",
                None,
                None,
                None,
                "₹#,##0.00",
                "₹#,##0.00",
                "₹#,##0.00",
                "₹#,##0.00",
                "#,##0",
            ],
        )

        events = s.execute(
            text(
                """SELECT e.id, ot.name AS outlet, e.booking_date, e.service_date, e.event_type,
                          e.expected_guests, e.actual_guests, e.status, e.quote, e.revision
                   FROM event e JOIN outlet ot ON ot.id=e.outlet_id ORDER BY e.id DESC"""
            )
        ).all()
        write_sheet(
            "Catering_Events",
            [
                "event_id",
                "outlet",
                "booking_date",
                "service_date",
                "event_type",
                "expected_guests",
                "actual_guests",
                "status",
                "quote_inr",
                "revision",
            ],
            [list(r) for r in events],
            [
                "#,##0",
                None,
                "yyyy-mm-dd",
                "yyyy-mm-dd",
                None,
                "#,##0",
                "#,##0",
                None,
                "₹#,##0.00",
                "#,##0",
            ],
        )

        expenses = s.execute(
            text(
                """SELECT x.id, ot.name AS outlet, x.incurred_on, x.event_id,
                          x.kind, x.amount, x.revision
                   FROM expense x JOIN outlet ot ON ot.id=x.outlet_id
                   ORDER BY x.id DESC LIMIT 50000"""
            )
        ).all()
        write_sheet(
            "Operating_Expenses",
            ["expense_id", "outlet", "incurred_on", "event_id", "kind", "amount_inr", "revision"],
            [list(r) for r in expenses],
            ["#,##0", None, "yyyy-mm-dd", "#,##0", None, "₹#,##0.00", "#,##0"],
        )

        waste_rows = s.execute(
            text(
                """SELECT w.id, w.occurred_at::date,
                          coalesce(m.outlet_id, b.outlet_id) AS outlet_id,
                          CASE WHEN w.movement_id IS NOT NULL THEN 'raw'
                               ELSE 'prepared' END AS stage,
                          w.qty, w.unit, w.reason,
                          round(w.cost_numerator::numeric / w.cost_denominator / 100000, 2)
                            AS cost_inr
                   FROM waste w LEFT JOIN movement m ON m.id=w.movement_id
                   LEFT JOIN prep_batch b ON b.id=w.batch_id
                   ORDER BY w.id DESC LIMIT 50000"""
            )
        ).all()
        write_sheet(
            "Waste_Records",
            ["waste_id", "date", "outlet_id", "stage", "qty", "unit", "reason", "cost_inr"],
            [list(r) for r in waste_rows],
            ["#,##0", "yyyy-mm-dd", "#,##0", None, "#,##0.##", None, None, "₹#,##0.00"],
        )

        stock_rows = s.execute(
            text(
                """SELECT l.outlet_id, i.name AS ingredient, u.symbol AS unit,
                          sum(m.signed_qty) AS balance,
                          round(sum(m.signed_qty * coalesce(l.unit_cost, 0)), 2) AS value_inr
                   FROM stock_lot l
                   JOIN movement m ON m.lot_id=l.id
                   JOIN ingredient i ON i.id=l.ingredient_id
                   JOIN unit u ON u.id=i.unit_id
                   GROUP BY l.outlet_id, i.name, u.symbol
                   ORDER BY l.outlet_id, i.name"""
            )
        ).all()
        write_sheet(
            "Inventory_Balances",
            ["outlet_id", "ingredient", "unit", "balance", "value_inr"],
            [list(r) for r in stock_rows],
            ["#,##0", None, None, "#,##0.###", "₹#,##0.00"],
        )

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        filename = f"Chinar_Hospitality_Live_Snapshot_rev{rev}.xlsx"
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


def _styled_cell(ws, value, *, fill=None, font=None, num_format=None):
    c = WriteOnlyCell(ws, value=value)
    if fill:
        c.fill = fill
    if font:
        c.font = font
    if num_format:
        c.number_format = num_format
    return c


def _parse_expense_xlsx(raw_bytes: bytes) -> list[dict[str, str]]:
    """Value-only hardened XML parser for expense XLSX uploads (no macros/formulas)."""
    with TemporaryDirectory(prefix="chinar-exp-") as tmp:
        path = Path(tmp) / "upload.xlsx"
        path.write_bytes(raw_bytes)
        with ZipFile(path) as book:
            infos = book.infolist()
            require(0 < len(infos) <= 100, "unexpected workbook entry count")
            require(sum(x.file_size for x in infos) <= 4_000_000, "expanded workbook limit")
            parts = {}
            for member in infos:
                require(not member.flag_bits & 1, "encrypted archive")
                posix_parts = PurePosixPath(member.filename).parts
                require(
                    ".." not in posix_parts
                    and not member.filename.startswith(("/", "\\"))
                    and ":" not in member.filename,
                    "unsafe archive path",
                )
                if not member.filename.endswith(".xml") and not member.filename.endswith(".rels"):
                    raise Invalid("unsupported archive entry")
                xml = fromstring(book.read(member), forbid_dtd=True)
                for node in xml.iter():
                    tag = node.tag.split("}")[-1]
                    require(
                        tag not in {
                            "f",
                            "definedName",
                            "hyperlink",
                            "externalReferences",
                            "oleObject",
                        },
                        "active workbook content",
                    )
                parts[member.filename] = xml
        ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        sheet = parts.get("xl/worksheets/sheet1.xml")
        require(sheet is not None, "missing sheet1")
        shared = ["".join(x.itertext()) for x in parts.get("xl/sharedStrings.xml", [])]
        rows_out = []
        header = None
        for row_el in sheet.findall(f"{ns}sheetData/{ns}row"):
            vals = []
            for cell_el in row_el:
                kind = cell_el.get("t", "n")
                require(kind in {"n", "s", "inlineStr"}, "unsupported cell")
                v = cell_el.findtext(ns + "v", "")
                if kind == "inlineStr":
                    v = "".join(cell_el.itertext())
                elif kind == "s":
                    v = shared[int(v)]
                vals.append(v.strip())
            if header is None:
                header = vals
                req_cols = {"outlet_id", "incurred_on", "kind", "amount"}
                require(set(header) == req_cols, "invalid headers")
            else:
                rows_out.append(dict(zip(header, vals, strict=True)))
        return rows_out


class ExpenseImportResult(Envelope):
    rows_read: int
    accepted: int
    rejected: int
    issues: list[dict]
    committed: bool
    command_id: int | None = None
    revision: int


@router.post("/datasets/{dataset_id}/imports/expenses")
async def import_expenses(
    request: Request,
    dataset_id: str,
    commit: Annotated[bool, Query()] = False,
    key: Annotated[
        str | None, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9_-]{16,96}$")
    ] = None,
) -> ExpenseImportResult:
    """Validate and optionally commit expense rows from CSV or XLSX into workspace."""
    if not has_permission(getattr(request.state, "actor_role", "administrator"), "write"):
        raise HTTPException(403)
    src = permitted(request, dataset_id)
    ensure(src.code in WRITABLE_CODES and dataset_id in WRITABLE_SCOPES, 403)

    body = await request.body()
    if not body or len(body) > 1_000_000:
        raise HTTPException(413 if len(body) > 1_000_000 else 400)
    ctype = request.headers.get("content-type", "").lower()
    try:
        if "spreadsheetml" in ctype or body[:2] == b"PK":
            raw_rows = _parse_expense_xlsx(body)
        else:
            text_data = body.decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text_data))
            require(
                reader.fieldnames is not None
                and set(reader.fieldnames) == {"outlet_id", "incurred_on", "kind", "amount"},
                "invalid headers",
            )
            raw_rows = [{k: (v or "").strip() for k, v in r.items()} for r in reader]
    except (Invalid, UnicodeDecodeError, csv.Error, ValueError) as exc:
        raise HTTPException(422) from exc

    if not raw_rows or len(raw_rows) > 500:
        raise HTTPException(422)

    first_day = date.fromisoformat(src.meta["date_coverage"][0])
    last_day = date.fromisoformat(src.meta["date_coverage"][1])
    allowed_kinds = {"labour", "utilities", "rent", "other_overhead"}

    with storage.runtime(request.app.state.engine, src) as s:
        s.execute(text("SET LOCAL statement_timeout='10s'"))
        storage.scalar(
            s, "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))", scope=dataset_id
        )
        rev = scalar(s, "SELECT revision FROM dataset FOR UPDATE")
        ensure(rev and storage.receipt(s, src), 409)
        valid_outlets = set(s.scalars(text("SELECT id FROM outlet")).all())

        parsed = []
        issues = []
        for idx, row in enumerate(raw_rows, 2):
            if any(str(v).startswith(("=", "+", "-", "@")) for v in row.values()):
                issues.append({"row": idx, "field": "text", "error": "FORMULA_PREFIX_REJECTED"})
                continue
            try:
                oid = int(row["outlet_id"])
                if oid not in valid_outlets:
                    raise ValueError("unknown outlet")
                day = date.fromisoformat(row["incurred_on"])
                if not first_day <= day <= last_day:
                    raise ValueError("date outside workspace coverage")
                kind = row["kind"]
                if kind not in allowed_kinds:
                    raise ValueError("invalid kind")
                amt = Decimal(row["amount"])
                if amt <= 0 or amt > Decimal("10000000"):
                    raise ValueError("invalid amount")
                parsed.append((oid, day, kind, amt))
            except (ValueError, ArithmeticError) as exc:
                issues.append({"row": idx, "field": "row", "error": str(exc)})

        if not commit or issues:
            ctx = metadata(s, src, rev)
            return ExpenseImportResult(
                request_id=request.state.request_id,
                context=ctx,
                rows_read=len(raw_rows),
                accepted=len(parsed),
                rejected=len(issues),
                issues=issues[:50],
                committed=False,
                revision=rev,
            )

        if not key:
            raise HTTPException(422)
        digest = hashlib.sha256(body).hexdigest()
        req_key = hashlib.sha256(key.encode()).hexdigest()
        actor = getattr(request.state, "actor_username", None) or scalar(s, "SELECT current_user")
        old = s.execute(
            text("SELECT id, actor, payload_hash, revision FROM command WHERE request_key=:k"),
            {"k": req_key},
        ).one_or_none()
        if old:
            ensure(old.actor == actor and old.payload_hash == digest, 409)
            ctx = metadata(s, src, old.revision)
            return ExpenseImportResult(
                request_id=request.state.request_id,
                context=ctx,
                rows_read=len(raw_rows),
                accepted=len(parsed),
                rejected=0,
                issues=[],
                committed=True,
                command_id=old.id,
                revision=old.revision,
            )

        writer = Writer(s, rev + 1, last_day, actor, req_key, digest, scope=dataset_id)
        for oid, day, kind, amt in parsed:
            writer.create(
                "expense", outlet_id=oid, incurred_on=day, event_id=None, kind=kind, amount=amt
            )
        audit = json.dumps(
            {
                "operation": "import_expenses",
                "records": writer.affected,
                "business_date": str(last_day),
                "request_id": request.state.request_id,
            }
        )
        writer.create(
            "audit_entry",
            command_id=writer.command_id,
            actor=actor,
            action=audit,
            outcome="success",
            revision=rev + 1,
        )
        ensure(
            s.execute(
                text("UPDATE dataset SET revision=revision+1 WHERE revision=:rev"),
                {"rev": rev},
            ).rowcount
            == 1,
            409,
        )
        ctx = metadata(s, src, rev + 1)
        return ExpenseImportResult(
            request_id=request.state.request_id,
            context=ctx,
            rows_read=len(raw_rows),
            accepted=len(parsed),
            rejected=0,
            issues=[],
            committed=True,
            command_id=writer.command_id,
            revision=rev + 1,
        )
