"""Authoritative report aggregation, full-dataset CSV queries, and Power BI ZIP snapshots."""

import hashlib
import io
import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select, text

from ..analytics.periods import DAY
from ..analytics.schemas import Menu, Overview, Profit, Trend
from ..analytics.service import report as analytics_report
from ..customers.analytics import Period as CustomerPeriod
from ..customers.analytics import extract as customer_extract
from ..customers.registry import latest as latest_segment_run
from ..etl.storage import TABLES
from ..forecast.series import Unavailable
from ..forecast.supply import material_days, recommendations
from ..models.forecast import ForecastRun, ModelRun
from ..operations.catering import events as catering_events
from ..operations.inventory import stock as inventory_stock
from ..operations.procurement import purchases as procurement_purchases
from ..operations.replenishment import reorder as inventory_reorder
from ..operations.schemas import Buying, Events, LossQuery, PolicyQuery, StockQuery
from ..operations.waste import waste as waste_report
from .csv_export import write_csv_bytes
from .pdf import format_inr, indian_group
from .schemas import (
    ExportTable,
    ReportChart,
    ReportChartPoint,
    ReportMetric,
    ReportPreview,
    ReportTable,
    ReportType,
)

IST = ZoneInfo("Asia/Kolkata")
ROOT = Path(__file__).resolve().parents[3]
POWERBI_DIR = ROOT / "powerbi"

DISCLOSURE = (
    "Data disclosure: Business records, inventory ledger movements, and financial figures are "
    "deterministically simulated for academic evaluation (INR, Asia/Kolkata) and do not constitute "
    "private financial statements of Chinar Hospitality."
)

REPORT_TITLES: dict[ReportType, str] = {
    "executive": "Executive Business Performance Report",
    "sales_profitability": "Sales & Profitability Analysis",
    "inventory_procurement": "Inventory Valuation & Procurement Report",
    "catering": "Catering Events & Margin Report",
    "waste": "Food Waste & Loss Analysis",
    "customers": "Customer Intelligence & Retention Report",
    "forecasting": "Demand Forecasting & Ingredient Planning",
}

# Exact mapping of export tables to non-private BI views and filter columns.
EXPORT_SPECS: dict[ExportTable, dict[str, str | None]] = {
    "sales_orders": {
        "view": "v_bi_fact_sales_orders",
        "date_col": "business_date",
        "outlet_col": "outlet_id",
        "order": "business_date, order_id",
    },
    "sales_lines": {
        "view": "v_bi_fact_sales_lines",
        "date_col": "business_date",
        "outlet_col": "outlet_id",
        "order": "business_date, line_id",
    },
    "inventory_lots": {
        "view": "v_bi_fact_inventory_lots",
        "date_col": None,
        "outlet_col": "outlet_id",
        "order": "outlet_id, lot_id",
    },
    "inventory_movements": {
        "view": "v_bi_fact_inventory_movements",
        "date_col": "effective_date",
        "outlet_col": "outlet_id",
        "order": "effective_date, movement_id",
    },
    "catering_events": {
        "view": "v_bi_fact_catering_events",
        "date_col": "service_date",
        "outlet_col": "outlet_id",
        "order": "service_date, event_id",
    },
    "waste": {
        "view": "v_bi_fact_waste",
        "date_col": "occurred_date",
        "outlet_col": "outlet_id",
        "order": "occurred_date, waste_id",
    },
    "expenses": {
        "view": "v_bi_fact_expenses",
        "date_col": "incurred_on",
        "outlet_col": "outlet_id",
        "order": "incurred_on, expense_id",
    },
    "shrinkage": {
        "view": "v_bi_fact_shrinkage",
        "date_col": "effective_date",
        "outlet_col": "outlet_id",
        "order": "effective_date, movement_id",
    },
    "forecasts": {
        "view": "v_bi_fact_forecasts",
        "date_col": None,
        "outlet_col": "outlet_id",
        "order": "model_run_id, forecast_date",
    },
    "customer_segments": {
        "view": "v_bi_fact_customer_segments",
        "date_col": None,
        "outlet_col": None,
        "order": "segment_run_id, cluster_id",
    },
    "reconciliation_summary": {
        "view": "v_bi_reconciliation_summary",
        "date_col": None,
        "outlet_col": None,
        "order": "dataset_id",
    },
}

SNAPSHOT_TABLES: list[tuple[str, str, str | None, str | None, str]] = [
    ("v_bi_dim_dataset", "v_bi_dim_dataset", None, None, "dataset_id"),
    ("v_bi_dim_date", "v_bi_dim_date", "date_key", None, "date_key"),
    ("v_bi_dim_outlet", "v_bi_dim_outlet", None, "outlet_id", "outlet_id"),
    ("v_bi_dim_category", "v_bi_dim_category", None, None, "category_id"),
    ("v_bi_dim_dish", "v_bi_dim_dish", None, None, "dish_id"),
    ("v_bi_dim_ingredient", "v_bi_dim_ingredient", None, None, "ingredient_id"),
    (
        "v_bi_fact_sales_orders",
        "v_bi_fact_sales_orders",
        "business_date",
        "outlet_id",
        "business_date, order_id",
    ),
    (
        "v_bi_fact_sales_lines",
        "v_bi_fact_sales_lines",
        "business_date",
        "outlet_id",
        "business_date, line_id",
    ),
    (
        "v_bi_fact_inventory_lots",
        "v_bi_fact_inventory_lots",
        None,
        "outlet_id",
        "outlet_id, lot_id",
    ),
    (
        "v_bi_fact_inventory_movements",
        "v_bi_fact_inventory_movements",
        "effective_date",
        "outlet_id",
        "effective_date, movement_id",
    ),
    (
        "v_bi_fact_catering_events",
        "v_bi_fact_catering_events",
        "service_date",
        "outlet_id",
        "service_date, event_id",
    ),
    ("v_bi_fact_waste", "v_bi_fact_waste", "occurred_date", "outlet_id", "occurred_date, waste_id"),
    (
        "v_bi_fact_expenses",
        "v_bi_fact_expenses",
        "incurred_on",
        "outlet_id",
        "incurred_on, expense_id",
    ),
    (
        "v_bi_fact_shrinkage",
        "v_bi_fact_shrinkage",
        "effective_date",
        "outlet_id",
        "effective_date, movement_id",
    ),
    (
        "v_bi_fact_forecasts",
        "v_bi_fact_forecasts",
        None,
        "outlet_id",
        "model_run_id, forecast_date",
    ),
    (
        "v_bi_fact_customer_segments",
        "v_bi_fact_customer_segments",
        None,
        None,
        "segment_run_id, cluster_id",
    ),
    ("v_bi_reconciliation_summary", "v_bi_reconciliation_summary", None, None, "dataset_id"),
]


def _fmt_num(val: Decimal | int | float | None, suffix: str = "") -> str:
    if val is None:
        return "Unavailable"
    if isinstance(val, int):
        return (
            f"{indian_group(str(abs(val)))}{suffix}"
            if val >= 0
            else f"-{indian_group(str(abs(val)))}{suffix}"
        )
    d = Decimal(str(val))
    rounded = d.quantize(Decimal("0.01"))
    s = (
        format(rounded, "f").rstrip("0").rstrip(".")
        if "." in format(rounded, "f")
        else format(rounded, "f")
    )
    return f"{s}{suffix}"


def _fmt_pct(val: Decimal | int | float | None) -> str:
    if val is None:
        return "Unavailable"
    d = Decimal(str(val)).quantize(Decimal("0.01"))
    return f"{d}%"


def _fmt_qty(val: Decimal | int | float | None, unit: str = "") -> str:
    if val is None:
        return "Unavailable"
    d = Decimal(str(val)).quantize(Decimal("0.01"))
    s = format(d, "f").rstrip("0").rstrip(".")
    return f"{s} {unit}".strip()


def _metric_map(period_obj) -> dict[str, Decimal | None]:
    return {m.id: m.value for m in period_obj.measures}


def _resolve_scope(session, ctx, start: date | None, end: date | None, outlet_id: int | None):
    if not ctx.coverage or len(ctx.coverage) < 2:
        raise HTTPException(422)
    cov_start = date.fromisoformat(ctx.coverage[0])
    cov_end = date.fromisoformat(ctx.coverage[1])
    s_date = start or cov_start
    e_date = end or (cov_end + DAY)
    if s_date >= e_date or (e_date - s_date) > timedelta(days=1100):
        raise HTTPException(422)
    outlet_label = "All Outlets"
    if outlet_id is not None:
        row = session.execute(
            select(TABLES["outlet"].c.name).where(TABLES["outlet"].c.id == outlet_id)
        ).one_or_none()
        if row is None:
            raise HTTPException(404)
        outlet_label = str(row.name)
    return s_date, e_date, cov_start, cov_end, outlet_label


def _clipped_ops_window(s_date: date, e_date: date, cov_start: date, cov_end: date):
    c_start = max(s_date, cov_start)
    c_end = min(e_date, cov_end + DAY)
    if c_start >= c_end:
        return None
    return c_start, c_end


def _outlet_names(session) -> dict[int, str]:
    return {
        int(r.id): str(r.name)
        for r in session.execute(select(TABLES["outlet"].c.id, TABLES["outlet"].c.name))
    }


def _dish_names(session) -> dict[int, str]:
    return {
        int(r.id): str(r.name)
        for r in session.execute(select(TABLES["dish"].c.id, TABLES["dish"].c.name))
    }


def _ing_names(session) -> dict[int, str]:
    return {
        int(r.id): str(r.name)
        for r in session.execute(select(TABLES["ingredient"].c.id, TABLES["ingredient"].c.name))
    }


def build_report(
    session,
    ctx,
    report_type: ReportType,
    rid: str,
    *,
    start: date | None = None,
    end: date | None = None,
    outlet_id: int | None = None,
) -> ReportPreview:
    """Assemble authoritative report data directly from PostgreSQL services."""
    s_date, e_date, cov_start, cov_end, outlet_label = _resolve_scope(
        session, ctx, start, end, outlet_id
    )
    if "sales_order" not in ctx.capabilities or ctx.currency != "INR":
        raise HTTPException(422)

    now_ist = datetime.now(UTC).astimezone(IST)
    warnings: list[str] = []
    kpis: list[ReportMetric] = []
    chart: ReportChart | None = None
    secondary_chart: ReportChart | None = None
    tables: list[ReportTable] = []

    if report_type in ("executive", "sales_profitability"):
        ov = analytics_report(
            session, ctx, Overview(start=s_date, end=e_date, outlet_id=outlet_id), rid
        )
        warnings.extend(ov.warnings)
        m = _metric_map(ov.periods[0]) if ov.periods else {}
        orders_val = int(m["K04"]) if m.get("K04") is not None else None
        kpis = [
            ReportMetric(
                key="K03",
                label="Net Revenue",
                value=m.get("K03"),
                formatted=format_inr(m.get("K03")),
                unit="INR",
            ),
            ReportMetric(
                key="K01",
                label="Gross Sales",
                value=m.get("K01"),
                formatted=format_inr(m.get("K01")),
                unit="INR",
            ),
            ReportMetric(
                key="K04",
                label="Completed Orders",
                value=orders_val,
                formatted=_fmt_num(orders_val),
                unit="orders",
            ),
            ReportMetric(
                key="K05",
                label="Average Order Value",
                value=m.get("K05"),
                formatted=format_inr(m.get("K05")),
                unit="INR",
            ),
            ReportMetric(
                key="K08",
                label="Gross Profit",
                value=m.get("K08"),
                formatted=format_inr(m.get("K08")),
                unit="INR",
            ),
            ReportMetric(
                key="K10",
                label="Operating Profit",
                value=m.get("K10"),
                formatted=format_inr(m.get("K10")),
                unit="INR",
            ),
            ReportMetric(
                key="K09",
                label="Gross Margin",
                value=m.get("K09"),
                formatted=_fmt_pct(m.get("K09")),
                unit="%",
            ),
            ReportMetric(
                key="operating_margin_pct",
                label="Operating Margin",
                value=m.get("operating_margin_pct"),
                formatted=_fmt_pct(m.get("operating_margin_pct")),
                unit="%",
            ),
            ReportMetric(
                key="K13",
                label="Food Waste Cost",
                value=m.get("K13"),
                formatted=format_inr(m.get("K13")),
                unit="INR",
            ),
        ]

        grain = "day" if (e_date - s_date).days <= 45 else "month"
        tr = analytics_report(
            session, ctx, Trend(start=s_date, end=e_date, outlet_id=outlet_id, grain=grain), rid
        )
        trend_points: list[ReportChartPoint] = []
        trend_rows: list[list[str]] = []
        for p in tr.periods:
            pm = _metric_map(p)
            rev = pm.get("K03")
            gp = pm.get("K08")
            op = pm.get("K10")
            ord_n = int(pm["K04"]) if pm.get("K04") is not None else None
            trend_points.append(
                ReportChartPoint(
                    label=p.label,
                    value=float(rev or 0),
                    secondary=float(gp or 0) if gp is not None else None,
                    formatted=format_inr(rev),
                )
            )
            trend_rows.append(
                [
                    p.label,
                    _fmt_num(ord_n),
                    format_inr(pm.get("K01")),
                    format_inr(rev),
                    format_inr(gp),
                    format_inr(op),
                    _fmt_pct(pm.get("operating_margin_pct")),
                ]
            )
        chart = ReportChart(
            title=f"{'Daily' if grain == 'day' else 'Monthly'} Net Revenue vs Gross Profit (INR)",
            kind="bar",
            unit="INR",
            primary_label="Net Revenue",
            secondary_label="Gross Profit",
            points=trend_points,
        )
        tables.append(
            ReportTable(
                title="Period Performance Summary",
                columns=[
                    "Period",
                    "Orders",
                    "Gross Sales",
                    "Net Revenue",
                    "Gross Profit",
                    "Operating Profit",
                    "Op Margin",
                ],
                rows=trend_rows,
                total_rows=len(trend_rows),
            )
        )

        # Segment or Outlet comparison
        seg_group = "segment" if report_type == "executive" else "outlet"
        pf = analytics_report(
            session,
            ctx,
            Profit(start=s_date, end=e_date, outlet_id=outlet_id, group=seg_group),
            rid,
        )
        pf_rows = []
        for p in pf.periods:
            pm = _metric_map(p)
            p_orders = pm.get("K04") if pm.get("K04") is not None else pm.get("qualifying_orders")
            pf_rows.append(
                [
                    p.label,
                    _fmt_num(int(p_orders) if p_orders is not None else None),
                    format_inr(pm.get("K03")),
                    format_inr(pm.get("K07")),
                    format_inr(pm.get("K08")),
                    _fmt_pct(pm.get("K09")),
                ]
            )
        tables.append(
            ReportTable(
                title="Segment Contribution" if seg_group == "segment" else "Outlet Profitability",
                columns=[
                    "Group",
                    "Orders",
                    "Net Revenue",
                    "Served COGS",
                    "Gross Profit",
                    "Gross Margin",
                ],
                rows=pf_rows,
                total_rows=len(pf_rows),
            )
        )

        if report_type == "sales_profitability":
            exp_rep = analytics_report(
                session,
                ctx,
                Profit(start=s_date, end=e_date, outlet_id=outlet_id, group="expense"),
                rid,
            )
            exp_vals = [(_metric_map(p).get("K33") or Decimal(0)) for p in exp_rep.periods]
            exp_total = sum(exp_vals, Decimal(0))
            exp_rows = []
            for p in exp_rep.periods:
                amt = _metric_map(p).get("K33")
                share = (
                    (Decimal(amt) * Decimal(100) / exp_total)
                    if (amt is not None and exp_total > 0)
                    else None
                )
                exp_rows.append([p.label, format_inr(amt), _fmt_pct(share)])
            if exp_rows:
                tables.append(
                    ReportTable(
                        title="Operating Expense Categories",
                        columns=["Expense Category", "Amount", "Share"],
                        rows=exp_rows,
                        total_rows=len(exp_rows),
                    )
                )

        # Menu ranked items
        dish_limit = 10 if report_type == "executive" else 30
        mn = analytics_report(
            session,
            ctx,
            Menu(
                start=s_date,
                end=e_date,
                outlet_id=outlet_id,
                group="dish",
                rank="revenue",
                limit=dish_limit,
            ),
            rid,
        )
        dish_rows = []
        dish_chart_pts = []
        for idx, p in enumerate(mn.periods, start=1):
            pm = _metric_map(p)
            rev = pm.get("K03")
            portions = int(pm["K29"]) if pm.get("K29") is not None else None
            if idx <= 10:
                dish_chart_pts.append(
                    ReportChartPoint(
                        label=p.label, value=float(rev or 0), formatted=format_inr(rev)
                    )
                )
            dish_rows.append(
                [
                    str(p.rank or idx),
                    p.label,
                    _fmt_num(portions),
                    format_inr(rev),
                    format_inr(pm.get("K08")),
                    _fmt_pct(pm.get("revenue_share_pct")),
                ]
            )
        secondary_chart = ReportChart(
            title="Top Dishes by Net Revenue (INR)",
            kind="hbar",
            unit="INR",
            primary_label="Net Revenue",
            points=dish_chart_pts,
        )
        tables.append(
            ReportTable(
                title=f"Top {dish_limit} Menu Items by Net Revenue",
                columns=[
                    "Rank",
                    "Dish",
                    "Portions",
                    "Net Revenue",
                    "Gross Profit",
                    "Revenue Share",
                ],
                rows=dish_rows,
                total_rows=len(dish_rows),
            )
        )

    elif report_type == "inventory_procurement":
        as_of_day = min(e_date - DAY, cov_end)
        if as_of_day < cov_start:
            as_of_day = cov_end
        st = inventory_stock(
            session,
            ctx,
            StockQuery(as_of=as_of_day, start=max(s_date, cov_start), outlet_id=outlet_id),
            rid,
        )
        reord = inventory_reorder(
            session, ctx, PolicyQuery(as_of=as_of_day, outlet_id=outlet_id), rid
        )
        clip = _clipped_ops_window(s_date, e_date, cov_start, cov_end)
        buy_items = []
        if clip:
            buy = procurement_purchases(
                session,
                ctx,
                Buying(start=clip[0], end=clip[1], outlet_id=outlet_id, grain="total"),
                rid,
            )
            buy_items = buy["items"]
            warnings.extend(buy["warnings"])

        warnings.extend(st["warnings"])
        st_items = st["items"]
        reord_items = reord["items"]
        outlets = _outlet_names(session)
        val_known = all(i.value is not None for i in st_items)
        total_val = (
            sum((i.value for i in st_items if i.value is not None), Decimal(0))
            if val_known
            else None
        )
        low_count = sum(1 for i in reord_items if i.status in ("low", "out_of_stock"))
        spend_known = all(b.spend is not None for b in buy_items)
        total_spend = (
            sum((b.spend for b in buy_items if b.spend is not None), Decimal(0))
            if spend_known
            else None
        )
        total_orders = sum(b.orders for b in buy_items)

        kpis = [
            ReportMetric(
                key="K22",
                label="Closing Stock Valuation",
                value=total_val,
                formatted=format_inr(total_val),
                unit="INR",
            ),
            ReportMetric(
                key="INV_ITEMS",
                label="Tracked Ingredients",
                value=len(st_items),
                formatted=_fmt_num(len(st_items)),
                unit="items",
            ),
            ReportMetric(
                key="REORDER_LOW",
                label="Low / Stockout Alerts",
                value=low_count,
                formatted=_fmt_num(low_count),
                unit="items",
            ),
            ReportMetric(
                key="PO_SPEND",
                label="Procurement Spend",
                value=total_spend,
                formatted=format_inr(total_spend),
                unit="INR",
            ),
            ReportMetric(
                key="PO_COUNT",
                label="Purchase Orders",
                value=total_orders,
                formatted=_fmt_num(total_orders),
                unit="orders",
            ),
        ]
        top_stock = sorted(st_items, key=lambda x: float(x.value or 0), reverse=True)[:12]
        chart = ReportChart(
            title="Top Ingredients by Closing Stock Value (INR)",
            kind="hbar",
            unit="INR",
            primary_label="Closing Value",
            points=[
                ReportChartPoint(
                    label=f"{i.name} ({outlets.get(i.outlet_id, i.outlet_id)})",
                    value=float(i.value or 0),
                    formatted=format_inr(i.value),
                )
                for i in top_stock
            ],
        )
        stock_rows = [
            [
                outlets.get(i.outlet_id, str(i.outlet_id)),
                i.name,
                _fmt_qty(i.closing, i.unit),
                _fmt_qty(i.usable, i.unit),
                format_inr(i.value),
                _fmt_qty(i.turnover, "x") if i.turnover is not None else "Unavailable",
            ]
            for i in sorted(st_items, key=lambda x: float(x.value or 0), reverse=True)
        ]
        reord_rows = [
            [
                outlets.get(r.outlet_id, str(r.outlet_id)),
                r.name,
                r.status.replace("_", " ").title(),
                _fmt_qty(r.position, r.unit),
                _fmt_qty(r.threshold, r.unit),
                _fmt_qty(r.suggested, r.unit) if r.suggested else "—",
            ]
            for r in sorted(
                reord_items,
                key=lambda x: (
                    0 if x.status == "out_of_stock" else 1 if x.status == "low" else 2,
                    x.name,
                ),
            )
        ]
        tables = [
            ReportTable(
                title=f"Closing Inventory Valuation (as of {as_of_day.isoformat()})",
                columns=[
                    "Outlet",
                    "Ingredient",
                    "Closing Qty",
                    "Usable Qty",
                    "Valuation",
                    "Turnover",
                ],
                rows=stock_rows,
                total_rows=len(stock_rows),
            ),
            ReportTable(
                title="Reorder Position & Suggested Packs",
                columns=[
                    "Outlet",
                    "Ingredient",
                    "Status",
                    "Position",
                    "Threshold",
                    "Suggested Order",
                ],
                rows=reord_rows,
                total_rows=len(reord_rows),
            ),
        ]

    elif report_type == "catering":
        clip = _clipped_ops_window(s_date, e_date, cov_start, cov_end)
        if not clip:
            raise HTTPException(422)
        q_cat = Events(start=clip[0], end=clip[1], outlet_id=outlet_id, grain="month")
        ev = catering_events(session, ctx, q_cat, rid)
        warnings.extend(ev["warnings"])
        tot = ev["totals"]
        outlets = _outlet_names(session)
        kpis = [
            ReportMetric(
                key="CAT_EVENTS",
                label="Total Events",
                value=ev["total_events"],
                formatted=_fmt_num(ev["total_events"]),
                unit="events",
            ),
            ReportMetric(
                key="CAT_DELIVERED",
                label="Delivered Events",
                value=ev["delivered"],
                formatted=_fmt_num(ev["delivered"]),
                unit="events",
            ),
            ReportMetric(
                key="K21",
                label="Catering Billed Revenue",
                value=tot.revenue if tot else None,
                formatted=format_inr(tot.revenue if tot else None),
                unit="INR",
            ),
            ReportMetric(
                key="K22",
                label="Event Direct Cost",
                value=tot.direct_cost if tot else None,
                formatted=format_inr(tot.direct_cost if tot else None),
                unit="INR",
            ),
            ReportMetric(
                key="K20",
                label="Catering Contribution",
                value=tot.contribution if tot else None,
                formatted=format_inr(tot.contribution if tot else None),
                unit="INR",
            ),
            ReportMetric(
                key="K20_PCT",
                label="Contribution Margin",
                value=tot.margin_pct if tot else None,
                formatted=_fmt_pct(tot.margin_pct if tot else None),
                unit="%",
            ),
            ReportMetric(
                key="K19",
                label="Revenue per Guest",
                value=tot.revenue_per_guest if tot else None,
                formatted=format_inr(tot.revenue_per_guest if tot else None),
                unit="INR",
            ),
        ]
        by_month: dict[str, list[Decimal]] = {}
        for item in ev["items"]:
            if item.result and item.result.revenue is not None:
                mk = item.period.strftime("%b %Y")
                bucket = by_month.setdefault(mk, [Decimal(0), Decimal(0)])
                bucket[0] += item.result.revenue
                bucket[1] += item.result.contribution or Decimal(0)
        chart = ReportChart(
            title="Monthly Catering Billed Revenue vs Contribution (INR)",
            kind="bar",
            unit="INR",
            primary_label="Billed Revenue",
            secondary_label="Contribution",
            points=[
                ReportChartPoint(
                    label=k, value=float(v[0]), secondary=float(v[1]), formatted=format_inr(v[0])
                )
                for k, v in by_month.items()
            ],
        )
        # Detailed event view rows from v_bi_fact_catering_events
        sql = """
            SELECT event_id, outlet_id, service_date, event_type, status,
                   expected_guests, actual_guests, quote, billed_revenue,
                   direct_total_cost, event_contribution
            FROM v_bi_fact_catering_events
            WHERE service_date >= :start AND service_date < :end
        """
        params: dict[str, object] = {"start": clip[0], "end": clip[1]}
        if outlet_id is not None:
            sql += " AND outlet_id = :outlet_id"
            params["outlet_id"] = outlet_id
        sql += " ORDER BY service_date DESC, event_id DESC"
        raw_ev = list(session.execute(text(sql), params).mappings())
        detail_rows = [
            [
                r["service_date"].isoformat(),
                outlets.get(r["outlet_id"], str(r["outlet_id"])),
                str(r["event_type"]).title(),
                str(r["status"]).title(),
                f"{r['actual_guests'] or r['expected_guests']}",
                format_inr(r["quote"]),
                format_inr(r["billed_revenue"]),
                format_inr(r["event_contribution"]),
            ]
            for r in raw_ev
        ]
        tables = [
            ReportTable(
                title="Catering Events & Economics",
                columns=[
                    "Service Date",
                    "Outlet",
                    "Type",
                    "Status",
                    "Guests",
                    "Quote",
                    "Billed Revenue",
                    "Contribution",
                ],
                rows=detail_rows,
                total_rows=len(detail_rows),
            )
        ]

    elif report_type == "waste":
        clip = _clipped_ops_window(s_date, e_date, cov_start, cov_end)
        if not clip:
            raise HTTPException(422)
        w = waste_report(
            session,
            ctx,
            LossQuery(start=clip[0], end=clip[1], outlet_id=outlet_id, grain="month"),
            rid,
        )
        warnings.extend(w["warnings"])
        outlets = _outlet_names(session)
        dishes = _dish_names(session)
        ings = _ing_names(session)
        by_reason: dict[str, Decimal] = {}
        raw_count = sum(i.incidents for i in w["items"] if i.stage == "raw")
        prep_count = sum(i.incidents for i in w["items"] if i.stage == "prepared")
        for i in w["items"]:
            by_reason[i.reason] = by_reason.get(i.reason, Decimal(0)) + (i.cost or Decimal(0))
        top_reason = max(by_reason.items(), key=lambda kv: kv[1])[0] if by_reason else "None"
        kpis = [
            ReportMetric(
                key="WASTE_INC",
                label="Waste Incidents",
                value=w["incidents"],
                formatted=_fmt_num(w["incidents"]),
                unit="incidents",
            ),
            ReportMetric(
                key="K10",
                label="Total Waste Cost",
                value=w["cost"],
                formatted=format_inr(w["cost"]),
                unit="INR",
            ),
            ReportMetric(
                key="WASTE_RAW",
                label="Raw Stage Incidents",
                value=raw_count,
                formatted=_fmt_num(raw_count),
                unit="incidents",
            ),
            ReportMetric(
                key="WASTE_PREP",
                label="Prepared Stage Incidents",
                value=prep_count,
                formatted=_fmt_num(prep_count),
                unit="incidents",
            ),
            ReportMetric(
                key="WASTE_TOP",
                label="Primary Loss Driver",
                value=top_reason,
                formatted=top_reason.replace("_", " ").title(),
                unit="reason",
            ),
        ]
        chart = ReportChart(
            title="Food Waste Financial Impact by Reason (INR)",
            kind="hbar",
            unit="INR",
            primary_label="Waste Cost",
            points=[
                ReportChartPoint(
                    label=k.replace("_", " ").title(), value=float(v), formatted=format_inr(v)
                )
                for k, v in sorted(by_reason.items(), key=lambda kv: kv[1], reverse=True)
            ],
        )
        waste_rows = [
            [
                i.period.strftime("%b %Y"),
                outlets.get(i.outlet_id, str(i.outlet_id)),
                i.stage.title(),
                i.reason.replace("_", " ").title(),
                ings.get(i.ingredient_id, dishes.get(i.dish_id, "—")),
                str(i.incidents),
                _fmt_qty(i.qty, i.unit),
                format_inr(i.cost),
            ]
            for i in w["items"]
        ]
        tables = [
            ReportTable(
                title="Waste Loss Breakdown by Period, Stage & Material",
                columns=[
                    "Period",
                    "Outlet",
                    "Stage",
                    "Reason",
                    "Material / Dish",
                    "Incidents",
                    "Quantity",
                    "Cost",
                ],
                rows=waste_rows,
                total_rows=len(waste_rows),
            )
        ]

    elif report_type == "customers":
        if "customer" not in ctx.capabilities:
            raise HTTPException(422)
        try:
            totals, _, cells, _ = customer_extract(
                session, CustomerPeriod(start=s_date, end=e_date, outlet_id=outlet_id)
            )
        except ValueError as exc:
            totals, cells = None, []
            warnings.append(str(exc))
        seg = latest_segment_run(session, e_date - DAY)
        if totals:
            kpis = [
                ReportMetric(
                    key="CUST_REG",
                    label="Registered Profiles",
                    value=totals["registered"],
                    formatted=_fmt_num(totals["registered"]),
                    unit="customers",
                ),
                ReportMetric(
                    key="CUST_ACT",
                    label="Active in Period",
                    value=totals["active"],
                    formatted=_fmt_num(totals["active"]),
                    unit="customers",
                ),
                ReportMetric(
                    key="K18",
                    label="Repeat Buyers",
                    value=totals["repeat"],
                    formatted=_fmt_num(totals["repeat"]),
                    unit="customers",
                ),
                ReportMetric(
                    key="K28",
                    label="Repeat Rate",
                    value=totals["repeat_pct"],
                    formatted=_fmt_pct(totals["repeat_pct"]),
                    unit="%",
                ),
                ReportMetric(
                    key="CUST_COV",
                    label="Revenue Identification",
                    value=totals["revenue_coverage_pct"],
                    formatted=_fmt_pct(totals["revenue_coverage_pct"]),
                    unit="%",
                ),
                ReportMetric(
                    key="K28_TOP",
                    label="Top 20% Revenue Share",
                    value=totals["top_pct"],
                    formatted=_fmt_pct(totals["top_pct"]),
                    unit="%",
                ),
            ]
        else:
            kpis = [
                ReportMetric(
                    key="CUST_ACT",
                    label="Active in Period",
                    value=None,
                    formatted="Unavailable",
                    unit="customers",
                ),
            ]
        profiles = (
            (seg.evidence or {}).get("profiles", []) if seg and seg.outcome == "selected" else []
        )
        if profiles:
            chart = ReportChart(
                title="Customer Segment Revenue Distribution (INR)",
                kind="hbar",
                unit="INR",
                primary_label="Cluster Revenue",
                points=[
                    ReportChartPoint(
                        label=str(p["label"]),
                        value=float(p["revenue"]),
                        formatted=format_inr(p["revenue"]),
                    )
                    for p in profiles
                ],
            )
            seg_rows = [
                [
                    str(p["label"]),
                    _fmt_num(p["count"]),
                    _fmt_qty(p["avg_recency_days"], "d"),
                    _fmt_qty(p["avg_frequency"], "orders"),
                    format_inr(p["avg_monetary"]),
                    format_inr(p["revenue"]),
                ]
                for p in profiles
            ]
            seg_title = (
                f"RFM Segment Profiles (k={seg.evidence.get('selected_k')}, "
                f"Cutoff {seg.cutoff.isoformat()})"
            )
            tables.append(
                ReportTable(
                    title=seg_title,
                    columns=[
                        "Segment",
                        "Customers",
                        "Avg Recency",
                        "Avg Frequency",
                        "Avg Spend",
                        "Total Revenue",
                    ],
                    rows=seg_rows,
                    total_rows=len(seg_rows),
                )
            )
        coh_rows = [
            [
                c["cohort"].strftime("%b %Y"),
                c["month"].strftime("%b %Y"),
                _fmt_num(c["initial"]),
                _fmt_num(c["buyers"]),
                _fmt_pct(c["retention_pct"]),
                format_inr(c["revenue"]),
            ]
            for c in cells[:60]
        ]
        if coh_rows:
            tables.append(
                ReportTable(
                    title="Monthly Customer Retention Cohorts",
                    columns=[
                        "Cohort",
                        "Active Month",
                        "Initial Size",
                        "Retained Buyers",
                        "Retention",
                        "Cohort Revenue",
                    ],
                    rows=coh_rows,
                    total_rows=len(cells),
                    truncated=len(cells) > 60,
                )
            )

    elif report_type == "forecasting":
        outlets = _outlet_names(session)
        dishes = _dish_names(session)
        runs = list(
            session.scalars(
                select(ModelRun)
                .where(ModelRun.revision == ctx.revision, ModelRun.failure.is_(None))
                .order_by(ModelRun.id.desc())
                .limit(200)
            )
        )
        # Keep newest run per series
        latest_runs: list[ModelRun] = []
        seen_series: set[str] = set()
        for mr in runs:
            if mr.series not in seen_series:
                seen_series.add(mr.series)
                latest_runs.append(mr)

        rev_predictions: list[ReportChartPoint] = []
        run_rows: list[list[str]] = []
        wapes: list[float] = []
        for mr in latest_runs:
            if outlet_id is not None and mr.outlet_id != outlet_id:
                continue
            fr = session.scalar(select(ForecastRun).where(ForecastRun.model_run_id == mr.id))
            ev_dict = mr.evidence or {}
            wape = ev_dict.get("wape")
            if wape is None and isinstance(ev_dict.get("scores"), dict):
                wape = ev_dict["scores"].get("wape")
            if isinstance(wape, (int, float)):
                wapes.append(float(wape))
            if mr.target == "revenue" and mr.grain == "day" and fr and not rev_predictions:
                for p in fr.predictions:
                    day_lbl = str(p.get("day") or p.get("date") or "")
                    rev_predictions.append(
                        ReportChartPoint(
                            label=day_lbl,
                            value=float(p["value"]),
                            formatted=format_inr(p["value"]),
                        )
                    )
            run_rows.append(
                [
                    outlets.get(mr.outlet_id, str(mr.outlet_id)),
                    mr.target.title(),
                    mr.grain.title(),
                    dishes.get(mr.dish_id, mr.segment or "Total")
                    if mr.dish_id
                    else (mr.segment or "Total").title(),
                    str(mr.model or "baseline"),
                    mr.origin.isoformat(),
                    _fmt_pct(wape) if wape is not None else "Sparse Baseline",
                ]
            )
        mean_wape = round(sum(wapes) / len(wapes), 2) if wapes else None
        target_outlet = outlet_id or (min(outlets) if outlets else 1)
        plan_recs = []
        try:
            m_ids, mat_days = material_days(session, ctx, target_outlet)
            if m_ids:
                plan_recs = recommendations(session, ctx, target_outlet, mat_days, rid)
        except Unavailable as exc:
            warnings.append(str(exc))
        ing_map = _ing_names(session)

        low_plan = sum(
            1
            for r in plan_recs
            if r.position is not None and r.threshold is not None and r.position <= r.threshold
        )
        kpis = [
            ReportMetric(
                key="FC_RUNS",
                label="Active Forecast Series",
                value=len(run_rows),
                formatted=_fmt_num(len(run_rows)),
                unit="series",
            ),
            ReportMetric(
                key="H06",
                label="Mean Holdout WAPE",
                value=mean_wape,
                formatted=_fmt_pct(mean_wape),
                unit="%",
            ),
            ReportMetric(
                key="FC_MAT",
                label="Ingredients Planned",
                value=len(plan_recs),
                formatted=_fmt_num(len(plan_recs)),
                unit="ingredients",
            ),
            ReportMetric(
                key="FC_LOW",
                label="Projected Reorder Alerts",
                value=low_plan,
                formatted=_fmt_num(low_plan),
                unit="items",
            ),
        ]
        if rev_predictions:
            chart = ReportChart(
                title="7-Day Restaurant Net Revenue Forecast (INR)",
                kind="line",
                unit="INR",
                primary_label="Predicted Revenue",
                points=rev_predictions,
            )
        tables.append(
            ReportTable(
                title="Current Revision Forecast Models & Holdout Accuracy",
                columns=[
                    "Outlet",
                    "Target",
                    "Grain",
                    "Dish / Segment",
                    "Model",
                    "Origin Date",
                    "Holdout WAPE",
                ],
                rows=run_rows,
                total_rows=len(run_rows),
            )
        )
        if plan_recs:
            plan_rows = []
            for r in plan_recs:
                is_low = (
                    r.position is not None and r.threshold is not None and r.position <= r.threshold
                )
                sug_qty = (r.packs * r.pack) if (r.packs and r.pack) else None
                plan_rows.append(
                    [
                        ing_map.get(r.ingredient_id, str(r.ingredient_id)),
                        _fmt_qty(r.lead_demand, r.unit),
                        _fmt_qty(r.eligible, r.unit),
                        _fmt_qty(r.position, r.unit),
                        "Action Required" if is_low else "Sufficient",
                        _fmt_qty(sug_qty, r.unit) if sug_qty else "—",
                    ]
                )
            outlet_plan_name = outlets.get(target_outlet, target_outlet)
            tables.append(
                ReportTable(
                    title=f"7-Day Ingredient Requirement Plan ({outlet_plan_name})",
                    columns=[
                        "Ingredient",
                        "Lead Demand",
                        "Eligible Stock",
                        "Net Position",
                        "Status",
                        "Suggested Order",
                    ],
                    rows=plan_rows,
                    total_rows=len(plan_rows),
                )
            )

    return ReportPreview(
        request_id=rid,
        context=ctx,
        report_type=report_type,
        title=REPORT_TITLES[report_type],
        start=s_date,
        end=e_date,
        outlet_id=outlet_id,
        outlet_label=outlet_label,
        generated_at=now_ist,
        currency=ctx.currency,
        disclosure=DISCLOSURE,
        warnings=list(dict.fromkeys(warnings)),
        kpis=kpis,
        chart=chart,
        secondary_chart=secondary_chart,
        tables=tables,
    )


def query_bi_view_csv(
    session,
    *,
    view_name: str,
    date_col: str | None,
    outlet_col: str | None,
    order_by: str,
    start: date | None = None,
    end: date | None = None,
    outlet_id: int | None = None,
) -> tuple[bytes, int, list[str]]:
    """Fetch complete filtered rows from a BI view and serialize safely to CSV."""
    clauses = ["1=1"]
    params: dict[str, object] = {}
    if date_col and start is not None:
        clauses.append(f"{date_col} >= :start")
        params["start"] = start
    if date_col and end is not None:
        clauses.append(f"{date_col} < :end")
        params["end"] = end
    if outlet_col and outlet_id is not None:
        clauses.append(f"{outlet_col} = :outlet_id")
        params["outlet_id"] = outlet_id

    sql = f"SELECT * FROM {view_name} WHERE {' AND '.join(clauses)} ORDER BY {order_by}"
    res = session.execute(text(sql), params)
    headers = list(res.keys())
    rows = res.fetchall()
    return write_csv_bytes(headers, rows), len(rows), headers


def build_powerbi_snapshot_zip(
    session,
    ctx,
    *,
    start: date | None = None,
    end: date | None = None,
    outlet_id: int | None = None,
) -> tuple[bytes, dict]:
    """Package filtered star-schema CSVs, DAX, TMDL, Power Query M, and reconciliation manifest."""
    s_date, e_date, _, _, outlet_label = _resolve_scope(session, ctx, start, end, outlet_id)
    now_ist = datetime.now(UTC).astimezone(IST)

    buf = io.BytesIO()
    file_counts: dict[str, int] = {}
    file_hashes: dict[str, str] = {}

    with ZipFile(buf, "w", compression=ZIP_DEFLATED, compresslevel=1) as zf:
        for file_stem, view_name, date_col, outlet_col, order_by in SNAPSHOT_TABLES:
            csv_bytes, row_count, _ = query_bi_view_csv(
                session,
                view_name=view_name,
                date_col=date_col,
                outlet_col=outlet_col,
                order_by=order_by,
                start=s_date,
                end=e_date,
                outlet_id=outlet_id,
            )
            rel_name = f"data/{file_stem}.csv"
            zf.writestr(rel_name, csv_bytes)
            file_counts[file_stem] = row_count
            file_hashes[rel_name] = hashlib.sha256(csv_bytes).hexdigest()

        for rel_src, arc_name in (
            (POWERBI_DIR / "Chinar_Theme.json", "powerbi/Chinar_Theme.json"),
            (POWERBI_DIR / "Chinar_Measures.dax", "powerbi/Chinar_Measures.dax"),
            (POWERBI_DIR / "Chinar_DataModel.tmdl", "powerbi/Chinar_DataModel.tmdl"),
            (
                POWERBI_DIR / "queries" / "chinar_snapshot_package.pq",
                "powerbi/chinar_snapshot_package.pq",
            ),
            (
                POWERBI_DIR / "Chinar_Hospitality_Analytics.pbip",
                "powerbi/Chinar_Hospitality_Analytics.pbip",
            ),
        ):
            if rel_src.exists():
                raw = rel_src.read_bytes()
                zf.writestr(arc_name, raw)
                file_hashes[arc_name] = hashlib.sha256(raw).hexdigest()

        for folder_name in (
            "Chinar_Hospitality_Analytics.Report",
            "Chinar_Hospitality_Analytics.SemanticModel",
        ):
            base_dir = POWERBI_DIR / folder_name
            if base_dir.exists():
                for fp in sorted(base_dir.rglob("*")):
                    if not fp.is_file() or ".pbi" in fp.parts:
                        continue
                    rel_arc = f"powerbi/{fp.relative_to(POWERBI_DIR).as_posix()}"
                    raw = fp.read_bytes()
                    if fp.name == "expressions.tmdl":
                        txt = raw.decode("utf-8").replace(
                            'expression ConnectionMode = "PostgreSQL"',
                            'expression ConnectionMode = "SnapshotFolder"',
                        )
                        raw = txt.encode("utf-8")
                    zf.writestr(rel_arc, raw)
                    file_hashes[rel_arc] = hashlib.sha256(raw).hexdigest()

        recon_row = (
            session.execute(text("SELECT * FROM v_bi_reconciliation_summary"))
            .mappings()
            .one_or_none()
        )
        recon_dict = (
            {k: str(v) if v is not None else None for k, v in dict(recon_row).items()}
            if recon_row
            else {}
        )
        manifest = {
            "dataset_id": ctx.dataset_id,
            "dataset_name": ctx.name,
            "revision": ctx.revision,
            "generated_at": now_ist.isoformat(),
            "scope": {
                "start": s_date.isoformat(),
                "end": e_date.isoformat(),
                "outlet_id": outlet_id,
                "outlet_label": outlet_label,
            },
            "currency": ctx.currency,
            "table_row_counts": file_counts,
            "sha256": file_hashes,
            "reconciliation_summary": recon_dict,
            "disclosure": DISCLOSURE,
        }
        zf.writestr("manifest.json", json.dumps(manifest, indent=2).encode("utf-8"))

    return buf.getvalue(), manifest
