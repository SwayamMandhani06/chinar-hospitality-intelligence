"""Bounded operator forms. Dates are simulation dates. Costs are INR."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..analytics.schemas import Key

Qty = Annotated[Decimal, Field(gt=0, max_digits=24, decimal_places=9)]
Money = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=6)]
Count = Annotated[int, Field(strict=True, gt=0, le=1000000)]
Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,47}$")]


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    @field_validator("*", mode="before")
    @classmethod
    def no_lossy_numbers(cls, value):
        if isinstance(value, (float, bool)):
            raise ValueError("Use exact integers or decimal strings")
        return value


class Operation(Form):
    expected_revision: Key
    business_date: date


class Ingredient(Operation):
    name: Code
    unit_id: Key


class Supplier(Operation):
    code: Code


class Part(Form):
    ingredient_id: Key
    unit_id: Key
    input_qty: Qty


class Recipe(Operation):
    dish_id: Key
    yield_portions: Count
    parts: list[Part] = Field(min_length=1, max_length=64)


class Policy(Operation):
    outlet_id: Key
    ingredient_id: Key
    supplier_id: Key
    pack_qty: Qty
    safety_qty: Annotated[Decimal, Field(ge=0, max_digits=24, decimal_places=9)]
    lead_days: int = Field(ge=0, le=1100)
    review_days: int = Field(ge=0, le=1100)


class Purchase(Operation):
    policy_id: Key
    ordered_qty: Qty
    agreed_cost: Money
    due_on: date


class Receipt(Operation):
    purchase_line_id: Key
    qty: Qty
    unit_cost: Money
    expiry_date: date


class Adjustment(Operation):
    lot_id: Key
    qty: Qty
    reason: Literal["shrinkage"]


class Preparation(Operation):
    recipe_id: Key
    outlet_id: Key
    event_id: Key | None = None
    prepared_portions: Count


class Raw(Operation):
    stage: Literal["raw"]
    lot_id: Key
    qty: Qty
    reason: Literal["damage", "spoilage", "preparation"]


class Prepared(Operation):
    stage: Literal["prepared"]
    batch_id: Key
    qty: Count
    reason: Literal["surplus", "damage", "spoilage"]


class Expense(Operation):
    outlet_id: Key
    event_id: Key | None = None
    kind: Literal["transport", "other_direct", "labour", "utilities", "rent", "other_overhead"]
    amount: Money


class Selection(Form):
    dish_id: Key
    planned_portions: Count


class Booking(Operation):
    outlet_id: Key
    event_type: Code
    expected_guests: Count
    service_date: date
    quote: Money | None = None
    menu: list[Selection] = Field(min_length=1, max_length=32)


class Change(Operation):
    action: Literal["amend", "confirm", "cancel"]
    portions: Selection | None = None
    expected_guests: Count | None = None


class BillLine(Form):
    dish_id: Key
    qty: Count
    unit_price: Money
    tax_amount: Money


class Order(Operation):
    outlet_id: Key
    event_id: Key | None = None
    ticket_key: Code
    lines: list[BillLine] = Field(min_length=1, max_length=32)
    discount: Money


class Allocation(Form):
    line_id: Key
    batch_id: Key
    served_portions: Count


class Serve(Operation):
    order_id: Key
    actual_guests: Count | None = None
    allocations: list[Allocation] = Field(min_length=1, max_length=64)


class Credit(Operation):
    line_id: Key
    amount: Money
    credit_key: Code


class CustomerCreate(Operation):
    pseudonym: Code


class DishCreate(Operation):
    name: Code
    category_id: Key
    unit_price: Money
    yield_portions: Count = 1
    parts: list[Part] = Field(min_length=1, max_length=64)


class DishUpdate(Operation):
    name: Code | None = None
    category_id: Key | None = None
    unit_price: Money | None = None


class SaleItem(Form):
    dish_id: Key
    qty: Count


class RecordSale(Operation):
    outlet_id: Key
    customer_id: Key | None = None
    channel: Literal["dine_in", "delivery", "takeaway"] = "dine_in"
    payment_method: Literal["upi", "card", "cash", "corporate"] = "upi"
    ticket_key: Code | None = None
    discount: Money = Decimal("0")
    lines: list[SaleItem] = Field(min_length=1, max_length=32)


class Confirmation(BaseModel):
    dataset_id: str
    release: Literal["B-work", "B-chinar"] = "B-work"
    origin: str = "simulation from B-small"
    currency: Literal["INR"] = "INR"
    request_id: str
    command_id: int
    revision: int
    replayed: bool
    affected: dict[str, list[int]]
