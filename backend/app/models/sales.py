"""Service dates, ticket lines, allocations, credits and independent product-day facts."""

from datetime import date, datetime, time

import sqlalchemy as sa
from sqlalchemy.orm import Mapped

from .base import Fact, Money, check, fact, one_of, ref, unique


class Coverage(Fact):
    __tablename__ = "coverage"
    outlet_id: Mapped[int]
    business_date: Mapped[date]
    family: Mapped[str]
    segment: Mapped[str]
    state: Mapped[str]
    evidence: Mapped[str]
    promotion: Mapped[int | None]
    __table_args__ = fact(
        ref("outlet"),
        unique("outlet_id", "business_date", "family", "segment"),
        one_of("segment", "all", "restaurant", "catering", "unknown"),
        one_of("state", "complete", "partial", "closed", "unknown", "inapplicable"),
        check("rate", "promotion BETWEEN 0 AND 100"),
    )


class SalesOrder(Fact):
    __tablename__ = "sales_order"
    outlet_id: Mapped[int]
    customer_id: Mapped[int | None]
    event_id: Mapped[int | None]
    billed_state: Mapped[str | None]
    ticket_key: Mapped[str]
    business_date: Mapped[date]
    ordered_on: Mapped[date | None]
    local_time: Mapped[time | None]
    served_at: Mapped[datetime | None]
    segment: Mapped[str | None]
    channel: Mapped[str | None]
    status: Mapped[str]
    gross: Mapped[Money | None]
    discount: Mapped[Money | None]
    tax: Mapped[Money | None]
    amount_due: Mapped[Money | None]
    __table_args__ = fact(
        ref("outlet"),
        ref("customer"),
        ref("event", outlet_id="outlet_id"),
        ref(
            "event",
            name="fk_order_delivered",
            outlet_id="outlet_id",
            business_date="service_date",
            billed_state="status",
        ),
        unique("outlet_id", "business_date", "ticket_key"),
        unique("id", "outlet_id"),
        one_of("status", "open", "completed", "cancelled"),
        one_of("segment", "restaurant", "catering"),
        check(
            "booking",
            "(event_id IS NOT NULL) = (segment IS NOT DISTINCT FROM 'catering') "
            "AND (channel IS NULL OR (channel = 'catering') = (event_id IS NOT NULL))",
        ),
        check(
            "billing",
            "(billed_state IS NOT NULL) = (event_id IS NOT NULL AND "
            "status = 'completed') AND billed_state = 'delivered'",
        ),
        check(
            "dates",
            "(status <> 'cancelled' OR ordered_on IS NOT NULL) AND ordered_on <= business_date",
        ),
        check(
            "charges",
            "gross >= 0 AND discount >= 0 AND discount <= gross AND tax >= 0 "
            "AND amount_due >= 0 AND amount_due = gross - discount + tax",
        ),
        sa.Index("ix_order_day", "dataset_id", "business_date"),
        sa.Index(
            "ix_order_customer",
            "dataset_id",
            "customer_id",
            "business_date",
            postgresql_where=sa.text("customer_id IS NOT NULL"),
        ),
        sa.Index(
            "ix_order_event",
            "dataset_id",
            "event_id",
            postgresql_where=sa.text("event_id IS NOT NULL"),
        ),
    )


class OrderLine(Fact):
    __tablename__ = "order_line"
    order_id: Mapped[int]
    outlet_id: Mapped[int]
    line_key: Mapped[str]
    dish_id: Mapped[int]
    qty: Mapped[int]
    unit_price: Mapped[Money | None]
    gross_amount: Mapped[Money | None]
    discount_amount: Mapped[Money | None]
    tax_amount: Mapped[Money | None]
    cost_basis: Mapped[str | None]
    actual_food_cost: Mapped[Money | None]
    __table_args__ = fact(
        ref("sales_order", "order_id", outlet_id="outlet_id"),
        ref("dish"),
        unique("order_id", "line_key"),
        unique("id", "outlet_id", "dish_id"),
        check("quantity", "qty > 0"),
        check(
            "charges",
            "unit_price >= 0 AND gross_amount >= 0 AND "
            "gross_amount = unit_price * qty AND tax_amount >= 0 AND discount_amount >= 0 "
            "AND discount_amount <= coalesce(gross_amount,unit_price * qty)",
        ),
        one_of("cost_basis", "batch", "actual"),
        check(
            "cost",
            "actual_food_cost >= 0 AND (actual_food_cost IS NOT NULL) = "
            "(cost_basis IS NOT DISTINCT FROM 'actual')",
        ),
        sa.Index("ix_line_dish", "dataset_id", "dish_id", "order_id"),
    )


class Refund(Fact):
    __tablename__ = "refund"
    line_id: Mapped[int]
    credit_key: Mapped[str]
    posted_at: Mapped[datetime]
    amount: Mapped[Money]
    returned_qty: Mapped[int | None]
    status: Mapped[str]
    __table_args__ = fact(
        ref("order_line", "line_id"),
        unique("line_id", "credit_key"),
        one_of("status", "pending", "posted", "void"),
        check("credit", "amount > 0 AND returned_qty >= 0"),
        sa.Index("ix_refund_posted", "dataset_id", "line_id", "posted_at"),
    )


class Serving(Fact):
    __tablename__ = "serving"
    batch_id: Mapped[int]
    line_id: Mapped[int]
    outlet_id: Mapped[int]
    dish_id: Mapped[int]
    served_at: Mapped[datetime]
    served_portions: Mapped[int]
    __table_args__ = fact(
        ref("prep_batch", "batch_id", outlet_id="outlet_id", dish_id="dish_id"),
        ref("order_line", "line_id", outlet_id="outlet_id", dish_id="dish_id"),
        unique("batch_id", "line_id"),
        check("portions", "served_portions > 0"),
        sa.Index("ix_serving_line", "dataset_id", "line_id"),
    )


class DailyDemand(Fact):
    __tablename__ = "daily_demand"
    outlet_id: Mapped[int]
    dish_id: Mapped[int]
    business_date: Mapped[date]
    servings: Mapped[int]
    __table_args__ = fact(
        ref("outlet"),
        ref("dish"),
        unique("outlet_id", "business_date", "dish_id"),
        check("observed", "servings >= 0"),
    )


class Rejected(Fact):
    __tablename__ = "rejected"
    outlet_id: Mapped[int]
    dish_id: Mapped[int]
    requested_at: Mapped[datetime]
    qty: Mapped[int]
    reason: Mapped[str]
    __table_args__ = fact(
        ref("outlet"),
        ref("dish"),
        check("quantity", "qty > 0"),
        one_of("reason", "capacity", "stockout"),
    )
