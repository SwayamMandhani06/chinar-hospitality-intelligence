from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..access import Envelope

Key = Annotated[int, Field(gt=0, le=2**63 - 1)]
Grain = Literal["day", "week", "month", "quarter", "year"]


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int | None = Field(None, ge=0)


class Window(Snapshot):
    start: date = Field(ge=date(1901, 1, 1), description="Inclusive local business date")
    end: date = Field(le=date(2100, 1, 1), description="Exclusive local business date")
    outlet_id: Key | None = None
    segment: Literal["restaurant", "catering"] | None = None
    dish_id: Key | None = None
    category_id: Key | None = None
    status: Literal["completed", "cancelled"] | None = None

    @model_validator(mode="after")
    def range_check(self):
        if not timedelta() < self.end - self.start <= timedelta(days=1100):
            raise ValueError("Supply 1 to 1100 dates")
        if self.status == "cancelled" and self.product:
            raise ValueError("No product attribution on cancelled orders")
        return self

    @property
    def product(self):
        return bool(self.category_id or self.dish_id)


class Overview(Window):
    compare: Literal["previous", "month", "year"] | None = None


class Trend(Window):
    grain: Grain = "day"


class Menu(Window):
    group: Literal["dish", "category"] = "dish"
    rank: Literal["quantity", "revenue", "gross_profit"] = "quantity"
    limit: int = Field(default=50, ge=1, le=200)


class Profit(Window):
    group: Literal["total", "outlet", "segment", "expense"] = "total"


class Peak(Window):
    group: Literal["hour", "weekday", "weekend", "month_of_year"] = "hour"


class Measure(BaseModel):
    id: str
    value: Decimal | None
    unit: str
    status: Literal["simulated", "observed", "unavailable"]
    reason: str | None
    evidence: int


class Period(BaseModel):
    key: str
    label: str
    start: date
    end: date
    coverage: Literal["complete", "partial", "outside", "missing", "observed", "empty"]
    observed_days: int | None = None
    measures: list[Measure]
    peak: bool = False
    rank: int | None = None


class Comparison(BaseModel):
    method: Literal["previous", "month", "year"]
    prior: Period | None
    change: Measure
    growth: Measure


class Insight(BaseModel):
    rule: Literal["REVENUE_CHANGE"]
    direction: Literal["higher", "lower", "unchanged"]
    evidence_path: str


class Report(Envelope):
    metric_version: Literal["v1"] = "v1"
    cutoff: str = "committed revision including all posted credits"
    filters: Overview | Trend | Menu | Profit | Peak | Window
    ordering: str
    warnings: list[str]
    periods: list[Period]
    comparison: Comparison | None = None
    insight: Insight | None = None
    truncated: bool = False


class TicketLine(BaseModel):
    id: int
    dish_id: int
    qty: int
    unit_price: Decimal | None
    gross_amount: Decimal | None
    discount_amount: Decimal | None
    tax_amount: Decimal | None
    posted_refund: Decimal | None
    served_portions: int | None


class Ticket(Envelope):
    id: int
    outlet_id: int
    business_date: date
    ordered_on: date | None
    status: str
    segment: str | None
    event_id: int | None
    lines: list[TicketLine]
