from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..access import Envelope
from ..analytics.schemas import Key, Snapshot

Grain = Literal["total", "day", "week", "month"]
Kind = Literal["opening", "receipt", "issue", "raw", "adjustment", "reversal"]
Status = Literal["booked", "confirmed", "delivered", "cancelled"]
Day = Annotated[date, Field(ge=date(1901, 1, 1), le=date(2100, 1, 1))]


class Cutoff(Snapshot):
    as_of: Day | None = Field(None, description="Inclusive local close, default latest movement")
    outlet_id: Key | None = None
    ingredient_id: Key | None = None


class StockQuery(Cutoff):
    start: Day | None = Field(None, description="Flow start only. Includes all prior stock.")


class PolicyQuery(Cutoff):
    review_days: int | None = Field(None, ge=0, le=1100, description="Explicit scenario assumption")


class Span(Snapshot):
    start: Day
    end: Day
    outlet_id: Key | None = None
    grain: Grain = "total"

    @model_validator(mode="after")
    def valid(self):
        if not timedelta() < self.end - self.start <= timedelta(days=1100):
            raise ValueError("Use a non-empty period of up to 1100 dates")
        return self


class FlowQuery(Span):
    ingredient_id: Key | None = None
    kind: Kind | None = None


class Rejections(Span):
    dish_id: Key | None = None


class Buying(Span):
    supplier_id: Key | None = None
    ingredient_id: Key | None = None


class Events(Span):
    as_of: Day | None = Field(None, description="Booking information known at local close")
    status: Status | None = None
    event_type: str | None = Field(None, min_length=1, max_length=80)


class LossQuery(Span):
    stage: Literal["raw", "prepared"] | None = None
    reason: str | None = Field(None, min_length=1, max_length=80)
    ingredient_id: Key | None = None
    dish_id: Key | None = None
    as_of: Day | None = Field(None, description="Inclusive disposition cutoff for K12")

    @model_validator(mode="after")
    def compatible(self):
        if (self.ingredient_id and (self.dish_id or self.stage == "prepared")) or (
            self.dish_id and self.stage == "raw"
        ):
            raise ValueError("Incompatible waste dimension")
        return self


class PlanQuery(Snapshot):
    as_of: Day


class Result[T, Q](Envelope):
    metric_version: Literal["v1"] = "v1"
    filters: Q
    start: date
    end: date
    as_of: date
    coverage: Literal["complete", "empty"]
    warnings: list[str]
    items: list[T]


class Material(BaseModel):
    outlet_id: int
    ingredient_id: int
    name: str
    unit: str


class Lot(BaseModel):
    lot_id: int
    expiry_date: date | None
    remaining: Decimal
    expired: bool | None


class Stock(Material):
    opening: Decimal
    intake: Decimal
    receipts: Decimal
    restaurant: Decimal
    catering: Decimal
    raw: Decimal
    adjustments: Decimal
    closing: Decimal
    usable: Decimal | None
    lots: list[Lot]
    value: Decimal | None
    issue_value: Decimal | None
    average_value: Decimal | None
    turnover: Decimal | None
    reasons: list[str]


class Advice(Material):
    closing: Decimal
    usable: Decimal | None
    through_lead: Decimal | None
    ordinary_usage: Decimal
    daily: Decimal | None
    days_remaining: Decimal | None
    lead_days: int | None
    safety: Decimal | None
    pack: Decimal | None
    review_days: int | None
    review_source: str | None
    due: Decimal | None
    reserved: Decimal
    position: Decimal | None
    threshold: Decimal | None
    target: Decimal | None
    low: bool | None
    status: str
    packs: int | None
    suggested: Decimal | None
    reasons: list[str]


class Flow(Material):
    period: date
    kind: Kind
    segment: str | None
    postings: int
    signed_qty: Decimal
    usage: Decimal | None
    daily_usage: Decimal | None


class Rejected(BaseModel):
    period: date
    outlet_id: int
    dish_id: int
    reason: str
    requests: int
    requested_portions: int


class Procurement(Material):
    period: date
    supplier_id: int
    orders: int
    ordered: Decimal
    partial: int
    cancelled: int
    outstanding: Decimal
    received: Decimal
    spend: Decimal | None
    receipts: int
    completed: int
    mean_lead_days: Decimal | None
    dated_deliveries: int
    on_time_pct: Decimal | None
    reasons: list[str]


class Economics(BaseModel):
    actual_guests: int | None
    expected_guests: int
    variance: int | None
    variance_pct: Decimal | None
    bills: int
    discount: Decimal | None
    refunds: Decimal | None
    revenue: Decimal | None
    served_cost: Decimal | None
    prepared_loss: Decimal | None
    expenses: Decimal
    direct_cost: Decimal | None
    contribution: Decimal | None
    margin_pct: Decimal | None
    revenue_per_guest: Decimal | None
    cost_per_guest: Decimal | None
    contribution_per_guest: Decimal | None
    reasons: list[str]


class EventGroup(BaseModel):
    period: date
    outlet_id: int
    event_type: str
    status: Status
    events: int
    upcoming: int
    mean_actual_guests: Decimal | None
    result: Economics | None


class EventDetail(BaseModel):
    event_id: int
    outlet_id: int
    booking_date: date
    service_date: date
    event_type: str
    status: Status
    expected_guests: int
    quote: Decimal | None
    incurred_expenses: Decimal
    result: Economics | None


class EventReport(Result[EventGroup, Events]):
    total_events: int
    delivered: int
    totals: Economics | None


class Input(BaseModel):
    dish_id: int
    recipe_id: int
    planned_portions: int
    yield_portions: int
    input_qty: Decimal


class Need(Material):
    inputs: list[Input]
    required: Decimal | None
    physical: Decimal | None
    usable_on_service: Decimal | None
    other_reservations: Decimal
    shortage: Decimal | None
    reasons: list[str]


class Plan(Result[Need, PlanQuery]):
    event_id: int
    service_date: date
    status: Status
    missing_dishes: list[int]


class Loss(BaseModel):
    period: date
    outlet_id: int
    stage: Literal["raw", "prepared"]
    ingredient_id: int | None
    dish_id: int | None
    segment: str | None
    unit: str
    reason: str
    incidents: int
    qty: Decimal
    cost: Decimal | None


class Rate(BaseModel):
    period: date
    outlet_id: int
    stage: Literal["raw", "prepared"]
    ingredient_id: int | None
    dish_id: int | None
    unit: str
    discarded: Decimal
    denominator: Decimal
    served_portions: int | None
    remaining_portions: int | None
    batch_food_cost: Decimal | None
    cost_reason: str | None
    basis: Literal["raw_plus_issues", "prepared_portions"]
    pct: Decimal | None
    reason: str | None


class Review(BaseModel):
    outlet_id: int
    stage: str
    material_id: int
    reason: str
    incidents: int
    previous_incidents: int
    previous_cost: Decimal
    cost: Decimal
    action: str


class Waste(Result[Loss, LossQuery]):
    incidents: int
    cost: Decimal | None
    rates: list[Rate]
    comparison_start: date | None
    reviews: list[Review]
