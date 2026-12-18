"""Purchasing, received lots and signed postings. The ledger alone determines stock."""

from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped

from .base import Fact, Money, Quantity, check, fact, one_of, ref, unique


class StockPolicy(Fact):
    __tablename__ = "stock_policy"
    outlet_id: Mapped[int]
    ingredient_id: Mapped[int]
    supplier_id: Mapped[int]
    valid_from: Mapped[date]
    pack_qty: Mapped[Quantity]
    safety_qty: Mapped[Quantity]
    lead_days: Mapped[int]
    review_days: Mapped[int | None]
    __table_args__ = fact(
        ref("outlet"),
        ref("ingredient"),
        ref("supplier"),
        unique("outlet_id", "ingredient_id", "valid_from"),
        sa.UniqueConstraint(
            "dataset_id",
            "id",
            "outlet_id",
            "ingredient_id",
            "supplier_id",
            name="uq_policy_context",
        ),
        check("quantities", "pack_qty > 0 AND safety_qty >= 0"),
        check("days", "lead_days >= 0 AND review_days >= 0"),
    )


class Purchase(Fact):
    __tablename__ = "purchase"
    outlet_id: Mapped[int]
    supplier_id: Mapped[int]
    ordered_on: Mapped[date]
    due_on: Mapped[date | None]
    status: Mapped[str]
    __table_args__ = fact(
        ref("outlet"),
        ref("supplier"),
        unique("id", "outlet_id", "supplier_id"),
        check("dates", "due_on >= ordered_on"),
        one_of("status", "ordered", "partial", "received", "cancelled"),
    )


class PurchaseLine(Fact):
    __tablename__ = "purchase_line"
    purchase_id: Mapped[int]
    line_no: Mapped[int]
    policy_id: Mapped[int]
    outlet_id: Mapped[int]
    supplier_id: Mapped[int]
    ingredient_id: Mapped[int]
    ordered_qty: Mapped[Quantity]
    agreed_cost: Mapped[Money | None]
    __table_args__ = fact(
        ref("purchase", outlet_id="outlet_id", supplier_id="supplier_id"),
        ref(
            "stock_policy",
            "policy_id",
            outlet_id="outlet_id",
            ingredient_id="ingredient_id",
            supplier_id="supplier_id",
        ),
        unique("purchase_id", "line_no"),
        unique("id", "policy_id"),
        check("terms", "line_no > 0 AND ordered_qty > 0 AND agreed_cost >= 0"),
    )


class StockLot(Fact):
    __tablename__ = "stock_lot"
    policy_id: Mapped[int]
    outlet_id: Mapped[int]
    ingredient_id: Mapped[int]
    supplier_id: Mapped[int]
    purchase_line_id: Mapped[int | None]
    received_on: Mapped[date]
    received_at: Mapped[datetime]
    expiry_date: Mapped[date | None]
    qty: Mapped[Quantity]
    unit_cost: Mapped[Money | None]
    __table_args__ = fact(
        ref(
            "stock_policy",
            "policy_id",
            outlet_id="outlet_id",
            ingredient_id="ingredient_id",
            supplier_id="supplier_id",
        ),
        ref("purchase_line", policy_id="policy_id"),
        unique("id", "outlet_id", "ingredient_id"),
        check("receipt", "qty > 0 AND unit_cost >= 0 AND expiry_date > received_on"),
        sa.Index("ix_lot_receipt", "dataset_id", "purchase_line_id"),
    )


class Movement(Fact):
    __tablename__ = "movement"
    outlet_id: Mapped[int]
    ingredient_id: Mapped[int]
    lot_id: Mapped[int]
    effective_at: Mapped[datetime]
    kind: Mapped[str]
    signed_qty: Mapped[Quantity]
    batch_id: Mapped[int | None]
    reversal_of: Mapped[int | None]
    __table_args__ = fact(
        ref("stock_lot", "lot_id", outlet_id="outlet_id", ingredient_id="ingredient_id"),
        ref("prep_batch", "batch_id", outlet_id="outlet_id"),
        ref("movement", "reversal_of", lot_id="lot_id"),
        unique("id", "lot_id"),
        unique("id", "kind"),
        check(
            "direction",
            "(kind IN ('opening','receipt') AND signed_qty > 0) OR "
            "(kind IN ('issue','raw') AND signed_qty < 0) OR "
            "(kind IN ('adjustment','reversal') AND signed_qty <> 0)",
        ),
        check(
            "source",
            "(kind = 'issue') = (batch_id IS NOT NULL) AND "
            "(kind = 'reversal') = (reversal_of IS NOT NULL) AND reversal_of <> id",
        ),
        sa.Index(
            "uq_movement_reversal",
            "dataset_id",
            "reversal_of",
            unique=True,
            postgresql_where=sa.text("reversal_of IS NOT NULL"),
        ),
        sa.Index(
            "uq_movement_intake",
            "dataset_id",
            "lot_id",
            unique=True,
            postgresql_where=sa.text("kind IN ('opening','receipt')"),
        ),
        sa.Index(
            "uq_movement_issue",
            "dataset_id",
            "batch_id",
            "lot_id",
            unique=True,
            postgresql_where=sa.text("batch_id IS NOT NULL"),
        ),
        sa.Index(
            "ix_movement_history", "dataset_id", "outlet_id", "ingredient_id", "effective_at", "id"
        ),
        sa.Index("ix_movement_lot", "dataset_id", "lot_id", "effective_at", "id"),
    )


class Adjustment(Fact):
    __tablename__ = "adjustment"
    movement_id: Mapped[int]
    movement_kind: Mapped[str]
    reason: Mapped[str]
    __table_args__ = fact(
        ref("movement", movement_kind="kind"),
        unique("movement_id"),
        check("kind", "movement_kind = 'adjustment' AND btrim(reason) <> ''"),
    )


class Waste(Fact):
    __tablename__ = "waste"
    occurred_at: Mapped[datetime]
    movement_id: Mapped[int | None]
    movement_kind: Mapped[str | None]
    batch_id: Mapped[int | None]
    qty: Mapped[Quantity]
    unit: Mapped[str]
    reason: Mapped[str]
    cost_numerator: Mapped[int | None]
    cost_denominator: Mapped[int | None]
    __table_args__ = fact(
        ref("movement", movement_kind="kind"),
        ref("prep_batch", "batch_id"),
        unique("movement_id"),
        check(
            "origin_kind",
            "num_nonnulls(movement_id,batch_id) = 1 AND "
            "((movement_id IS NOT NULL AND movement_kind IS NOT DISTINCT FROM 'raw' "
            "AND unit <> 'portion') OR (batch_id IS NOT NULL AND movement_kind IS NULL "
            "AND unit = 'portion' AND qty = trunc(qty)))",
        ),
        check("loss", "qty > 0 AND btrim(reason) <> '' AND btrim(unit) <> ''"),
        check(
            "cost",
            "num_nonnulls(cost_numerator,cost_denominator) IN (0,2) "
            "AND cost_numerator >= 0 AND cost_denominator > 0",
        ),
        sa.Index("ix_waste_time", "dataset_id", "occurred_at"),
    )


class ClosingControl(Fact):
    """Independent source assertion for reconciliation, never a balance to post."""

    __tablename__ = "closing_control"
    policy_id: Mapped[int]
    as_of: Mapped[date]
    qty: Mapped[Quantity]
    __table_args__ = fact(
        ref("stock_policy", "policy_id"),
        unique("policy_id", "as_of"),
        check("quantity", "qty >= 0"),
    )
