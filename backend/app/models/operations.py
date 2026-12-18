"""Reference data, effective recipes, bookings, production and expenses."""

from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped

from .base import Fact, Money, Quantity, check, fact, one_of, ref, unique


class Outlet(Fact):
    __tablename__ = "outlet"
    name: Mapped[str]
    timezone: Mapped[str | None]
    __table_args__ = fact()


class Unit(Fact):
    __tablename__ = "unit"
    symbol: Mapped[str]
    __table_args__ = fact(unique("symbol"), check("symbol", "btrim(symbol) <> ''"))


class Category(Fact):
    __tablename__ = "category"
    name: Mapped[str]
    __table_args__ = fact()


class Dish(Fact):
    __tablename__ = "dish"
    name: Mapped[str]
    category_id: Mapped[int | None]
    serving_unit: Mapped[str]
    unit_price: Mapped[Money | None]
    __table_args__ = fact(ref("category"), check("price", "unit_price >= 0"))


class Ingredient(Fact):
    __tablename__ = "ingredient"
    name: Mapped[str]
    unit_id: Mapped[int]
    material_kind: Mapped[str]
    __table_args__ = fact(
        ref("unit"), unique("id", "unit_id"), one_of("material_kind", "food", "nonfood")
    )


class Supplier(Fact):
    __tablename__ = "supplier"
    code: Mapped[str]
    __table_args__ = fact(unique("code"))


class Customer(Fact):
    __tablename__ = "customer"
    pseudonym: Mapped[str]
    __table_args__ = fact(unique("pseudonym"))


class Recipe(Fact):
    __tablename__ = "recipe"
    dish_id: Mapped[int]
    valid_from: Mapped[date]
    valid_to: Mapped[date | None]
    yield_portions: Mapped[int]
    __table_args__ = fact(
        ref("dish"),
        unique("dish_id", "valid_from"),
        unique("id", "dish_id"),
        check("period", "valid_to > valid_from"),
        check("yield", "yield_portions > 0"),
    )


class RecipePart(Fact):
    __tablename__ = "recipe_part"
    recipe_id: Mapped[int]
    ingredient_id: Mapped[int]
    unit_id: Mapped[int]
    input_qty: Mapped[Quantity]
    __table_args__ = fact(
        ref("recipe"),
        ref("ingredient", unit_id="unit_id"),
        unique("recipe_id", "ingredient_id"),
        check("quantity", "input_qty > 0"),
    )


class Event(Fact):
    __tablename__ = "event"
    outlet_id: Mapped[int]
    customer_id: Mapped[int | None]
    booking_date: Mapped[date]
    decision_date: Mapped[date | None]
    service_date: Mapped[date]
    event_type: Mapped[str]
    expected_guests: Mapped[int]
    actual_guests: Mapped[int | None]
    status: Mapped[str]
    quote: Mapped[Money | None]
    __table_args__ = fact(
        ref("outlet"),
        ref("customer"),
        unique("id", "outlet_id"),
        unique("id", "outlet_id", "service_date", "status"),
        check(
            "dates",
            "booking_date <= service_date AND "
            "(decision_date IS NULL OR decision_date BETWEEN booking_date AND service_date)",
        ),
        check("guests", "expected_guests >= 0 AND actual_guests >= 0"),
        check("quote", "quote >= 0"),
        one_of("status", "booked", "confirmed", "delivered", "cancelled"),
        sa.Index("ix_event_service", "dataset_id", "outlet_id", "service_date", "status"),
    )


class EventMenu(Fact):
    __tablename__ = "event_menu"
    event_id: Mapped[int]
    dish_id: Mapped[int]
    planned_portions: Mapped[int]
    __table_args__ = fact(
        ref("event"),
        ref("dish"),
        unique("event_id", "dish_id"),
        check("plan", "planned_portions > 0"),
    )


class Reservation(Fact):
    __tablename__ = "reservation"
    event_id: Mapped[int]
    ingredient_id: Mapped[int]
    reserved_qty: Mapped[Quantity]
    status: Mapped[str]
    __table_args__ = fact(
        ref("event"),
        ref("ingredient"),
        check("quantity", "reserved_qty > 0"),
        one_of("status", "active", "released", "consumed"),
        sa.Index(
            "uq_reservation_active",
            "dataset_id",
            "event_id",
            "ingredient_id",
            unique=True,
            postgresql_where=sa.text("status = 'active'"),
        ),
    )


class PrepBatch(Fact):
    __tablename__ = "prep_batch"
    recipe_id: Mapped[int]
    dish_id: Mapped[int]
    outlet_id: Mapped[int]
    event_id: Mapped[int | None]
    completed_at: Mapped[datetime]
    closed_at: Mapped[datetime | None]
    prepared_portions: Mapped[int]
    food_cost: Mapped[Money | None]
    __table_args__ = fact(
        ref("recipe", dish_id="dish_id"),
        ref("outlet"),
        ref("event", outlet_id="outlet_id"),
        unique("id", "outlet_id"),
        unique("id", "outlet_id", "dish_id"),
        check("time", "closed_at >= completed_at"),
        check("output", "prepared_portions > 0 AND food_cost >= 0"),
    )


class Expense(Fact):
    __tablename__ = "expense"
    outlet_id: Mapped[int]
    incurred_on: Mapped[date]
    event_id: Mapped[int | None]
    kind: Mapped[str]
    amount: Mapped[Money]
    reversal_of: Mapped[int | None]
    __table_args__ = fact(
        ref("outlet"),
        ref("event", outlet_id="outlet_id"),
        ref("expense", "reversal_of"),
        unique("reversal_of"),
        one_of(
            "kind", "labour", "rent", "utilities", "transport", "other_direct", "other_overhead"
        ),
        check("amount", "amount > 0 AND reversal_of <> id"),
        check("attribution", "(event_id IS NOT NULL) = (kind IN ('transport','other_direct'))"),
    )
