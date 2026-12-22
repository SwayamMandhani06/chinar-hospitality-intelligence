"""Explicit public projections with keyset pagination and transaction-local scope."""

import hmac
import json
from datetime import UTC, date, datetime, time
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, create_model
from sqlalchemy import select

from .access import Context, Envelope, access, authorize, permitted
from .etl.simulated import IST
from .etl.storage import TABLES

router = APIRouter(prefix="/datasets", dependencies=[Depends(authorize)])
FIELDS = {
    "outlet": "name timezone",
    "category": "name",
    "dish": "name category_id serving_unit unit_price",
    "unit": "symbol",
    "ingredient": "name unit_id material_kind",
    "supplier": "code",
    "recipe": "dish_id valid_from valid_to yield_portions",
    "recipe_part": "recipe_id ingredient_id unit_id input_qty",
    "sales_order": "outlet_id customer_id event_id business_date ordered_on "
    "local_time served_at segment channel status gross discount tax amount_due",
    "order_line": "order_id outlet_id dish_id qty unit_price gross_amount "
    "discount_amount tax_amount cost_basis actual_food_cost",
    "refund": "line_id posted_at amount returned_qty status",
    "stock_policy": "outlet_id ingredient_id supplier_id "
    "valid_from pack_qty safety_qty lead_days review_days",
    "purchase": "outlet_id supplier_id ordered_on due_on status",
    "purchase_line": "purchase_id policy_id outlet_id "
    "supplier_id ingredient_id ordered_qty agreed_cost",
    "stock_lot": "outlet_id ingredient_id supplier_id purchase_line_id "
    "received_on expiry_date qty unit_cost",
    "movement": "outlet_id ingredient_id lot_id effective_at kind signed_qty batch_id reversal_of",
    "adjustment": "movement_id movement_kind reason",
    "waste": "occurred_at movement_id movement_kind batch_id "
    "qty unit reason cost_numerator cost_denominator",
    "closing_control": "policy_id as_of qty",
    "event": "outlet_id customer_id booking_date decision_date service_date "
    "event_type expected_guests actual_guests status quote",
    "event_menu": "event_id dish_id planned_portions",
    "reservation": "event_id ingredient_id reserved_qty status",
    "prep_batch": "recipe_id dish_id outlet_id event_id "
    "completed_at closed_at prepared_portions food_cost",
    "serving": "batch_id line_id outlet_id dish_id served_at served_portions",
    "customer": "pseudonym",
    "expense": "outlet_id incurred_on event_id kind amount reversal_of",
    "coverage": "outlet_id business_date family segment state",
    "rejected": "outlet_id dish_id requested_at qty reason",
    "receipt_observation": "outlet_id observed_on return_flag "
    "drive_thru subtotal discount tax total item_rows",
    "item_observation": "receipt_id menu_code source_count source_price source_total",
    "daily_demand": "outlet_id dish_id business_date servings",
    "import_batch": "manifest_hash mapping_version base_revision "
    "committed_revision started_at finished_at status",
}
PUBLIC = {
    "A1": {"outlet", "receipt_observation", "item_observation"},
    "A2": {"outlet", "dish", "daily_demand"},
}
SIM = set(FIELDS) - {"import_batch", "daily_demand", "receipt_observation", "item_observation"}


ENUMS = {
    ("sales_order", "status"): "open completed cancelled",
    ("sales_order", "segment"): "restaurant catering",
    ("coverage", "segment"): "all restaurant catering unknown",
    ("coverage", "state"): "complete partial closed unknown inapplicable",
    ("event", "status"): "booked confirmed delivered cancelled",
    ("purchase", "status"): "ordered partial received cancelled",
    ("refund", "status"): "pending posted void",
    ("reservation", "status"): "active released consumed",
    (
        "import_batch",
        "status",
    ): "previewing invalid ready committing committed failed replayed expired",
    ("movement", "kind"): "opening receipt issue raw adjustment reversal",
    ("expense", "kind"): "labour rent utilities transport other_direct other_overhead",
}


def describe(src, revision):
    data = src.registry()
    data.setdefault("timezone", None)
    data.setdefault("attribution", None)
    data["source_units"] = data["units"]
    if src.code.startswith("B-"):
        data["units"] = "INR, g, mL, portion. Waste ratio in milli-paise."
    if src.code == "A1":
        data["limitations"] += (
            " Unresolved items, possible repeats, missing lines, subtotal "
            "differences and ambiguous amounts. Accepted observations only. No financial KPIs."
        )
    if src.code == "A2":
        data["limitations"] += " Missing dates are absent. Recorded zero servings are observed."
    missing = {
        key: "UNKNOWN_" + key.upper() for key in ("currency", "timezone") if not data.get(key)
    }
    return Context(
        **{**data, "revision": revision},
        import_status="committed" if revision else "registered",
        release=src.code,
        coverage=src.meta["date_coverage"],
        capabilities=sorted(PUBLIC.get(src.code, SIM)),
        import_mode=(
            "workspace_seed"
            if src.code in ("B-work", "B-chinar")
            else "http_or_cli"
            if src.code in ("B-small", "A2")
            else "cli"
        ),
        unavailable=missing,
    )


class Catalogue(BaseModel):
    request_id: str
    datasets: list[Context]


def metadata(session, src, rev):
    ctx = describe(src, rev)
    if rev:
        batch = TABLES["import_batch"]
        ctx.last_import = session.scalar(
            select(batch.c.finished_at).where(batch.c.status == "committed")
        )
    return ctx


@router.get("", tags=["Catalogue"])
def datasets(request: Request) -> Catalogue:
    if request.query_params:
        raise HTTPException(422)
    items = []
    for src in request.state.sources:
        try:
            with access(request, src) as (session, revision):
                items.append(metadata(session, src, revision))
        except HTTPException as exc:
            if exc.status_code not in (403, 404):
                raise
    return Catalogue(request_id=request.state.request_id, datasets=items)


@router.get("/{dataset_id}", tags=["Catalogue"])
def dataset(request: Request, dataset_id: str) -> Envelope:
    if request.query_params:
        raise HTTPException(422)
    src = permitted(request, dataset_id)
    with access(request, src) as (session, rev):
        return Envelope(request_id=request.state.request_id, context=metadata(session, src, rev))


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(50, ge=1, le=200)
    sort: Literal["id", "-id"] = "id"
    cursor: str | None = Field(None, pattern=r"^[1-9][0-9]{0,18}\.[a-f0-9]{64}$")
    revision: int | None = Field(None, ge=0)


def seek(request, params, rev, statement, column):
    if params.revision is not None and params.revision != rev:
        raise HTTPException(409)
    filters = params.model_dump(mode="json", exclude={"cursor"}, exclude_none=True)

    def sign(last):
        payload = json.dumps([request.url.path, filters, rev, last], sort_keys=True).encode()
        return str(last) + "." + hmac.digest(request.app.state.signing_key, payload, "sha256").hex()

    descending = params.sort == "-id"
    if params.cursor:
        last = int(params.cursor.split(".")[0])
        if not hmac.compare_digest(params.cursor, sign(last)):
            raise HTTPException(409)
        statement = statement.where(column < last if descending else column > last)
    return (
        statement.order_by(column.desc() if descending else column).limit(params.limit + 1),
        sign,
        filters,
    )


class Result(Envelope):
    filters: dict
    next_cursor: str | None
    null_reason: str = "NOT_RECORDED_OR_NOT_APPLICABLE"


def route(name, fields):
    table = TABLES[name]
    columns = [table.c[k] for k in ["id", *fields.split()]]
    types = {
        c.name: (c.type.python_type | None if c.nullable else c.type.python_type, ...)
        for c in columns
    }
    title = name.title().replace("_", "")
    row = create_model(title + "Record", **types)
    response = create_model(title + "Page", __base__=Result, items=(list[row], ...))
    filters = {}
    day = None
    search = None
    for c in columns:
        if c.name.endswith("_id") or c.name == "id":
            filters[c.name] = (int | None, Field(None, gt=0, le=2**63 - 1))
        elif c.name in ("segment", "status", "kind", "state"):
            filters[c.name] = (Literal[tuple(ENUMS[name, c.name].split())] | None, None)
        elif c.name in ("name", "code", "symbol"):
            search = c
            filters["q"] = (str | None, Field(None, min_length=1, max_length=60))
        elif c.type.python_type in (date, datetime) and (day is None or c.name == "service_date"):
            day = c
            filters.update(
                start=(date | None, Field(None, description=f"Inclusive {c.name} day")),
                end=(date | None, Field(None, description=f"Exclusive {c.name} day")),
            )
    query = create_model(title + "Query", __base__=Page, **filters)
    path = "/imports" if name == "import_batch" else "/records/" + name.replace("_", "-")

    @router.get(
        "/{dataset_id}" + path,
        name="list_" + name,
        description=f"Operator read of {name} records. Filter by id for one record. "
        "Requires a compatible release. Continue with next_cursor and identical filters.",
        response_model=response,
        tags=["Imports" if name == "import_batch" else "Records"],
    )
    def listing(request: Request, dataset_id: str, params: Annotated[query, Query()]):
        src = permitted(request, dataset_id)
        with access(request, src) as (s, rev):
            ctx = describe(src, rev)
            if name != "import_batch":
                if name not in ctx.capabilities:
                    raise HTTPException(422)
                if not rev:
                    raise HTTPException(409)
            stmt = select(*columns).where(table.c.dataset_id == src.scope)
            if day is not None and (params.start or params.end):
                if not params.start or not params.end or params.start >= params.end:
                    raise HTTPException(422)
                start, end = params.start, params.end
                if day.type.python_type is datetime:
                    zone = UTC if name == "import_batch" else IST
                    start = datetime.combine(start, time.min, zone)
                    end = datetime.combine(end, time.min, zone)
                stmt = stmt.where(day >= start, day < end)
            for key in filters:
                value = getattr(params, key)
                if value is None or key in ("start", "end"):
                    continue
                if key == "q":
                    stmt = stmt.where(search.icontains(value, autoescape=True))
                else:
                    stmt = stmt.where(table.c[key] == value)
            stmt, sign, effective = seek(request, params, rev, stmt, table.c.id)
            rows = s.execute(stmt).mappings().all()
            return response(
                request_id=request.state.request_id,
                context=ctx,
                items=rows[: params.limit],
                filters=effective,
                next_cursor=sign(rows[-2]["id"]) if len(rows) > params.limit else None,
            )


for resource, projection in FIELDS.items():
    route(resource, projection)
