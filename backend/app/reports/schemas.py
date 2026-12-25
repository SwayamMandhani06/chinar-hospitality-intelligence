"""Pydantic contracts for client-facing business reports, exports, and BI snapshots."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from ..access import Envelope
from ..analytics.schemas import Key

ReportType = Literal[
    "executive",
    "sales_profitability",
    "inventory_procurement",
    "catering",
    "waste",
    "customers",
    "forecasting",
]

ExportTable = Literal[
    "sales_orders",
    "sales_lines",
    "inventory_lots",
    "inventory_movements",
    "catering_events",
    "waste",
    "expenses",
    "shrinkage",
    "forecasts",
    "customer_segments",
    "reconciliation_summary",
]


class ReportMetric(BaseModel):
    key: str
    label: str
    value: Decimal | int | str | None = None
    formatted: str
    unit: str


class ReportChartPoint(BaseModel):
    label: str
    value: float
    secondary: float | None = None
    formatted: str


class ReportChart(BaseModel):
    title: str
    kind: Literal["bar", "line", "hbar"]
    unit: str
    primary_label: str = "Primary"
    secondary_label: str | None = None
    points: list[ReportChartPoint]


class ReportTable(BaseModel):
    title: str
    columns: list[str]
    rows: list[list[str]]
    total_rows: int
    truncated: bool = False


class ReportPreview(Envelope):
    report_type: ReportType
    title: str
    start: date
    end: date
    outlet_id: Key | None = None
    outlet_label: str
    generated_at: datetime
    currency: str | None = None
    disclosure: str
    warnings: list[str] = Field(default_factory=list)
    kpis: list[ReportMetric]
    chart: ReportChart | None = None
    secondary_chart: ReportChart | None = None
    tables: list[ReportTable]
