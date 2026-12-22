"""K16 and K24 use only information available at the selected local close."""

from fractions import Fraction
from math import ceil

from sqlalchemy import text

from ..analytics.metrics import display, ratio
from ..analytics.periods import DAY
from .common import dimensions, envelope, quantity, rows
from .inventory import balances, interval, usable
from .schemas import Advice


def reservations(s, day, outlet_id=None, exclude=None):
    # B decides two days before service. Only a confirmed plan still awaiting service
    # is open. Do not use terminal consumption as the quantity or decision date.
    sql = """SELECT e.outlet_id,r.ingredient_id,sum(r.reserved_qty) AS qty
        FROM reservation r JOIN event e ON e.id=r.event_id
        WHERE e.decision_date<=:day AND (
        (e.service_date>:day AND e.status IN ('confirmed','delivered') AND r.command_id IS NULL)
        OR (r.command_id IS NOT NULL AND r.status='active' AND e.status='confirmed'))"""
    if outlet_id:
        sql += " AND e.outlet_id=:outlet"
    if exclude:
        sql += " AND e.id<>:exclude"
    return {
        (r["outlet_id"], r["ingredient_id"]): r["qty"]
        for r in rows(s, sql + " GROUP BY 1,2", dict(day=day, outlet=outlet_id, exclude=exclude))
    }


def policies(s, q, day):
    sql = f"""
    WITH current_policy AS MATERIALIZED (
      SELECT DISTINCT ON (p.outlet_id,p.ingredient_id) p.*
      FROM stock_policy p WHERE valid_from<=:day {dimensions(q, "p", "outlet_id", "ingredient_id")}
      ORDER BY p.outlet_id,p.ingredient_id,valid_from DESC
    ), received AS MATERIALIZED (
      SELECT purchase_line_id,sum(qty) AS arrived FROM stock_lot
      WHERE received_on<=:day AND purchase_line_id IS NOT NULL GROUP BY 1
    ), pending AS MATERIALIZED (
      SELECT l.outlet_id,l.ingredient_id,o.due_on,l.ordered_qty-coalesce(r.arrived,0) AS qty
      FROM purchase_line l JOIN purchase o ON o.id=l.purchase_id
      LEFT JOIN received r ON r.purchase_line_id=l.id
      WHERE o.ordered_on<=:day AND o.status<>'cancelled'
      AND l.ordered_qty>coalesce(r.arrived,0)
    )
    SELECT p.outlet_id,p.ingredient_id,p.lead_days,p.pack_qty,p.safety_qty,p.review_days,
      CASE WHEN count(a.qty)=count(a.due_on)
        THEN coalesce(sum(a.qty) FILTER(WHERE a.due_on>:day
          AND a.due_on<=CAST(:day AS date)+CAST(p.lead_days AS integer)),0) END AS due
    FROM current_policy p LEFT JOIN pending a USING(outlet_id,ingredient_id)
    GROUP BY 1,2,3,4,5,6"""
    return {
        (r["outlet_id"], r["ingredient_id"]): r
        for r in rows(s, sql, q.model_dump() | dict(day=day))
    }


def advise(item, policy, day, history, reserved, assumption):
    reasons = list(item.reasons)
    lead = policy.get("lead_days")
    safety = policy.get("safety_qty")
    pack = policy.get("pack_qty")
    due = policy.get("due")
    review = policy.get("review_days") if assumption is None else assumption
    source = ("user" if assumption is not None else "policy") if review is not None else None
    daily = Fraction(item.restaurant) / 28 if history else None
    if not history:
        reasons.append("INSUFFICIENT_28_DAY_HISTORY")
    elif daily == 0:
        reasons.append("ZERO_ORDINARY_USAGE")
    for value, code in (
        (lead, "LEAD"),
        (safety, "SAFETY"),
        (review, "REVIEW_DAYS"),
        (due, "SUPPLY"),
    ):
        if value is None:
            reasons.append("MISSING_" + code)
    if not pack or pack <= 0:
        reasons.append("INVALID_PACK")
    eligible = usable(item.lots, day + lead * DAY) if lead is not None else None
    threshold = position = target = suggested = packs = low = None
    if None not in (lead, safety, daily) and daily >= 0:
        threshold = daily * lead + Fraction(safety)
        if review is not None:
            target = threshold + daily * review
    if eligible is not None and due is not None:
        position = eligible + due - reserved
        if threshold is not None:
            low = position <= threshold
        if target is not None and pack and pack > 0:
            packs = ceil(max(0, target - Fraction(position)) / Fraction(pack))
            suggested = packs * pack
    status = "unknown"
    if item.usable == 0:
        status = "out_of_stock"
    elif low is not None:
        status = "low" if low else "sufficient"
    return Advice(
        **item.model_dump(
            include={"outlet_id", "ingredient_id", "unit", "name", "closing", "usable"}
        ),
        through_lead=eligible,
        ordinary_usage=item.restaurant,
        daily=quantity(daily),
        days_remaining=display(ratio(item.usable, daily, 1)),
        lead_days=lead,
        safety=safety,
        pack=pack,
        review_days=review,
        review_source=source,
        due=due,
        reserved=reserved,
        position=position,
        threshold=quantity(threshold),
        target=quantity(target),
        low=low,
        status=status,
        packs=packs,
        suggested=suggested,
        reasons=reasons,
    )


def reorder(s, ctx, q, rid):
    first, day = interval(s, ctx, q)
    start = max(first, day - 27 * DAY)
    policy = policies(s, q, day)
    active = reservations(s, day, q.outlet_id)
    new_materials = set(s.scalars(text("SELECT id FROM ingredient WHERE command_id IS NOT NULL")))
    items = []
    for item in balances(s, q, start, day):
        key = item.outlet_id, item.ingredient_id
        items.append(
            advise(
                item,
                policy.get(key, {}),
                day,
                (day - start).days == 27 and item.ingredient_id not in new_materials,
                active.get(key, 0),
                q.review_days,
            )
        )
    return envelope(
        ctx,
        q,
        rid,
        start,
        day + DAY,
        items,
        "HISTORICAL_MEAN_NO_SEASONAL_ADJUSTMENT",
        "NOT_A_FORECAST_OR_PURCHASE_ORDER",
    )
