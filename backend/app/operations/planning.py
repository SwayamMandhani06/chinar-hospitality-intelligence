"""K31 is a read-only material comparison against the event's own outlet."""

from collections import defaultdict
from datetime import date
from fractions import Fraction

from fastapi import HTTPException
from sqlalchemy import text

from ..analytics.periods import DAY
from .catering import event_rows, state
from .common import complete, envelope, quantity, rows
from .inventory import balances, usable
from .replenishment import reservations
from .schemas import Input, Need, StockQuery


def ingredients(s, event):
    sql = """SELECT m.dish_id,m.planned_portions,r.id AS recipe_id,r.yield_portions,
        p.ingredient_id,p.input_qty,i.name,u.symbol AS unit
        FROM event_menu m LEFT JOIN recipe r ON r.dish_id=m.dish_id AND r.valid_from<=:service
          AND (r.valid_to IS NULL OR r.valid_to>:service)
        LEFT JOIN recipe_part p ON p.recipe_id=r.id
        LEFT JOIN ingredient i ON i.id=p.ingredient_id AND p.unit_id=i.unit_id
        LEFT JOIN unit u ON u.id=i.unit_id
        WHERE m.event_id=:id ORDER BY 1,3,5"""
    return parts(rows(s, sql, dict(id=event["event_id"], service=event["service_date"])))


def parts(records):
    dishes = defaultdict(list)
    for row in records:
        dishes[row["dish_id"]].append(row)
    missing = []
    needs = defaultdict(list)
    for dish, group in dishes.items():
        if len({r["recipe_id"] for r in group}) != 1 or any(
            not r["unit"] or not r["yield_portions"] or not r["input_qty"] for r in group
        ):
            missing.append(dish)
            continue
        for r in group:
            needs[r["ingredient_id"], r["name"], r["unit"]].append(Input(**r))
    return missing, needs


def requirement(inputs):
    return sum(Fraction(i.input_qty) * i.planned_portions / i.yield_portions for i in inputs)


def compare(outlet, key, inputs, item, reserved, service, missing):
    required = requirement(inputs)
    eligible = usable(item.lots, service) if item else None
    reasons = []
    if missing:
        reasons.append("INCOMPLETE_RECIPE")
    if eligible is None:
        reasons.append("UNKNOWN_USABLE_STOCK")
    shortage = None if reasons else max(0, required + Fraction(reserved) - Fraction(eligible))
    return Need(
        outlet_id=outlet,
        ingredient_id=key[0],
        name=key[1],
        unit=key[2],
        inputs=inputs,
        required=None if missing else quantity(required),
        physical=item.closing if item else None,
        usable_on_service=eligible,
        other_reservations=reserved,
        shortage=quantity(shortage),
        reasons=reasons,
    )


def plan(s, ctx, q, rid, event_id):
    event = event_rows(s, None, event_id)[0]
    outlet = event["outlet_id"]
    day, service = q.as_of, event["service_date"]
    first = date.fromisoformat(ctx.coverage[0])
    status = state(event, day)
    if (
        not status
        or day > service
        or (day == service and status not in ("booked", "confirmed"))
        or not complete(s, ctx, first, day + DAY, outlet)
    ):
        raise HTTPException(422)
    if day == service and s.scalar(
        text("SELECT 1 FROM prep_batch WHERE event_id=:id LIMIT 1"), dict(id=event_id)
    ):
        raise HTTPException(409)
    missing, needs = ingredients(s, event)
    stock = balances(s, StockQuery(outlet_id=outlet), first, day)
    by_id = {i.ingredient_id: i for i in stock}
    others = reservations(s, day, outlet, event_id)
    items = [
        compare(
            outlet,
            key,
            inputs,
            by_id.get(key[0]),
            others.get((outlet, key[0]), 0),
            service,
            missing,
        )
        for key, inputs in sorted(needs.items())
    ]
    warnings = [
        "PHYSICAL_STOCK_ONLY",
        "NO_FUTURE_RECEIPTS",
        "NOT_AVAILABLE_TO_PROMISE",
        "OTHER_CONFIRMED_PLANS_DEDUCTED",
    ]
    if missing or not items:
        warnings.append("INCOMPLETE_MENU_OR_RECIPE")
    if status == "cancelled":
        warnings.append("CANCELLED_SCENARIO_ONLY")
    return envelope(ctx, q, rid, first, day + DAY, items, *warnings) | dict(
        service_date=service, status=status, event_id=event_id, missing_dishes=missing
    )
