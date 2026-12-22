"""Only explicitly enabled B-work accepts operational commands."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request

from ..access import authorize
from ..analytics.schemas import Key
from . import commands as forms
from . import fulfilment, postings
from .transaction import execute

router = APIRouter(
    prefix="/datasets/{dataset_id}", dependencies=[Depends(authorize)], tags=["Writable simulation"]
)
Token = Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9_-]{16,96}$")]


@router.post("/ingredients")
def ingredient(
    request: Request, dataset_id: str, body: forms.Ingredient, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.ingredient)


@router.post("/suppliers")
def supplier(
    request: Request, dataset_id: str, body: forms.Supplier, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.supplier)


@router.post("/recipes")
def recipe(request: Request, dataset_id: str, body: forms.Recipe, key: Token) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.recipe)


@router.post("/stock-policies")
def policy(request: Request, dataset_id: str, body: forms.Policy, key: Token) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.policy)


@router.post("/purchases")
def purchase(
    request: Request, dataset_id: str, body: forms.Purchase, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.purchase)


@router.post("/receipts")
def receipt(
    request: Request, dataset_id: str, body: forms.Receipt, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.receipt)


@router.post("/adjustments")
def adjustment(
    request: Request, dataset_id: str, body: forms.Adjustment, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.adjustment)


@router.post("/preparations")
def preparation(
    request: Request, dataset_id: str, body: forms.Preparation, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.preparation)


@router.post("/waste")
def waste(
    request: Request, dataset_id: str, body: forms.Raw | forms.Prepared, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.waste)


@router.post("/expenses")
def expense(
    request: Request, dataset_id: str, body: forms.Expense, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.expense)


@router.post("/events")
def booking(
    request: Request, dataset_id: str, body: forms.Booking, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.booking)


@router.patch("/events/{id}")
def change(
    request: Request, dataset_id: str, body: forms.Change, key: Token, id: Key
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.change, id)


@router.post("/orders")
def order(request: Request, dataset_id: str, body: forms.Order, key: Token) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.order)


@router.post("/servings")
def serve(request: Request, dataset_id: str, body: forms.Serve, key: Token) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.serve)


@router.post("/orders/{id}/refunds")
def credit(
    request: Request, dataset_id: str, body: forms.Credit, key: Token, id: Key
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.credit, id)


@router.post("/orders/record")
def record_sale(
    request: Request, dataset_id: str, body: forms.RecordSale, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, fulfilment.record_sale)


@router.post("/customers")
def customer(
    request: Request, dataset_id: str, body: forms.CustomerCreate, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.customer)


@router.post("/dishes")
def dish_create(
    request: Request, dataset_id: str, body: forms.DishCreate, key: Token
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.dish_create)


@router.patch("/dishes/{id}")
def dish_update(
    request: Request, dataset_id: str, body: forms.DishUpdate, key: Token, id: Key
) -> forms.Confirmation:
    return execute(request, dataset_id, body, key, postings.dish_update, id)
