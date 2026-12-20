"""Read-only conversion and lead-time planning using the operational contract."""

from collections import defaultdict
from datetime import date
from decimal import Decimal
from fractions import Fraction
from math import ceil

from pydantic import BaseModel
from sqlalchemy import text

from ..operations.common import quantity, rows
from ..operations.planning import parts, requirement
from ..operations.replenishment import reorder
from ..operations.schemas import PolicyQuery
from .series import DAY, Unavailable


class Component(BaseModel):
    ingredient_id: int
    name: str
    unit: str
    required: Decimal


class MaterialDay(BaseModel):
    day: date
    missing_dishes: list[int]
    ingredients: list[Component]


class Suggestion(BaseModel):
    ingredient_id: int
    unit: str
    lead_days: int | None
    lead_demand: Decimal | None
    eligible: Decimal | None
    confirmed_due: Decimal | None
    reserved: Decimal
    safety: Decimal | None
    pack: Decimal | None
    threshold: Decimal | None
    position: Decimal | None
    packs: int | None
    historical_threshold: Decimal | None
    reason: str | None


def convert(records, portions):
    missing, needs = parts(records)
    mapped = {part.dish_id for values in needs.values() for part in values}
    missing = sorted(set(missing) | (set(portions) - mapped))
    if missing:
        return missing, []
    return [], [
        Component(
            ingredient_id=k[0],
            name=k[1],
            unit=k[2],
            required=quantity(
                sum(requirement([i]) * Fraction(portions[i.dish_id]) for i in inputs)
            ),
        )
        for k, inputs in sorted(needs.items())
    ]


def material_days(s, ctx, outlet):
    if not ctx.release.startswith("B-"):
        raise Unavailable("NO_RECIPES")
    ids = set(s.scalars(text("SELECT id FROM dish")))
    origin = date.fromisoformat(ctx.coverage[1])
    records = rows(
        s,
        """SELECT DISTINCT ON (m.dish_id) m.dish_id,m.id,m.origin,f.predictions
        FROM model_run m JOIN forecast_run f ON f.model_run_id=m.id
        WHERE m.revision=:revision AND m.target='demand' AND m.grain='day'
          AND m.segment='restaurant' AND m.outlet_id=:outlet AND m.dish_id IS NOT NULL
          AND m.failure IS NULL ORDER BY m.dish_id,m.id DESC""",
        dict(revision=ctx.revision, outlet=outlet),
    )
    menu = defaultdict(dict)
    models = []
    for r in records:
        if r["origin"] != origin:
            raise Unavailable("MIXED_ORIGINS")
        models.append(r["id"])
        for p in r["predictions"]:
            menu[date.fromisoformat(p["day"])][r["dish_id"]] = Decimal(p["value"])
    days = []
    for offset in range(1, 8):
        day = origin + offset * DAY
        if not ids or set(menu[day]) != ids:
            raise Unavailable("INCOMPLETE_MENU_FORECAST")
        recipes = rows(
            s,
            """SELECT d.id AS dish_id,1 AS planned_portions,r.id AS recipe_id,
          r.yield_portions,p.ingredient_id,p.input_qty,i.name,u.symbol AS unit
          FROM dish d LEFT JOIN recipe r ON d.id=r.dish_id AND r.valid_from<=:day
            AND (r.valid_to IS NULL OR r.valid_to>:day)
          LEFT JOIN recipe_part p ON p.recipe_id=r.id
          LEFT JOIN ingredient i ON i.id=p.ingredient_id AND p.unit_id=i.unit_id
          LEFT JOIN unit u ON u.id=i.unit_id ORDER BY 1,3,5""",
            dict(day=day),
        )
        missing, items = convert(recipes, menu[day])
        days.append(MaterialDay(day=day, missing_dishes=missing, ingredients=items))
    return models, days


def suggest(item, needs):
    demand = threshold = packs = None
    reason = None
    lead = item.lead_days
    if lead is None or lead > len(needs):
        reason = "LEAD_OUTSIDE_FORECAST"
    elif item.position is None or item.safety is None or not item.pack:
        reason = "INCOMPLETE_POLICY_OR_POSITION"
    else:
        demand = sum(needs[:lead], Decimal(0))
        threshold = demand + item.safety
        packs = ceil(max(0, Fraction(threshold) - Fraction(item.position)) / Fraction(item.pack))
    return Suggestion(
        ingredient_id=item.ingredient_id,
        unit=item.unit,
        lead_days=lead,
        lead_demand=demand,
        eligible=item.through_lead,
        confirmed_due=item.due,
        reserved=item.reserved,
        safety=item.safety,
        pack=item.pack,
        threshold=threshold,
        position=item.position,
        packs=packs,
        historical_threshold=item.threshold,
        reason=reason,
    )


def recommendations(s, ctx, outlet, days, rid):
    if any(d.missing_dishes for d in days):
        raise Unavailable("INCOMPLETE_RECIPE")
    usage = defaultdict(lambda: [Decimal(0)] * len(days))
    for index, d in enumerate(days):
        for part in d.ingredients:
            usage[part.ingredient_id, part.unit][index] = part.required
    stock = reorder(
        s, ctx, PolicyQuery(outlet_id=outlet, as_of=date.fromisoformat(ctx.coverage[1])), rid
    )
    index = {(r.ingredient_id, r.unit): r for r in stock["items"]}
    if usage.keys() - index.keys():
        raise Unavailable("MISSING_STOCK")
    return [suggest(index[k], values) for k, values in usage.items()]
