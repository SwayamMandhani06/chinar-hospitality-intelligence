"""Separate incident dates, raw throughput and preparation cohorts."""

from collections import defaultdict
from datetime import date

from fastapi import HTTPException

from ..analytics.metrics import display, ratio
from ..analytics.periods import DAY
from ..analytics.queries import add_fraction
from .common import (
    MAX_ROWS,
    bounded,
    complete,
    dimensions,
    envelope,
    known_sum,
    local,
    period,
    rows,
)
from .inventory import postings
from .schemas import Loss, Rate, Review


def incidents(s, q):
    sql = f"""
    WITH facts AS (
      SELECT {local("w.occurred_at")} AS day,coalesce(m.outlet_id,b.outlet_id) AS outlet_id,
        CASE WHEN w.movement_id IS NOT NULL THEN 'raw' ELSE 'prepared' END AS stage,
        m.ingredient_id,b.dish_id,CASE WHEN b.id IS NOT NULL THEN
          CASE WHEN b.event_id IS NULL THEN 'restaurant' ELSE 'catering' END END AS segment,
        w.reason,w.unit,w.qty,w.cost_numerator,w.cost_denominator
      FROM waste w LEFT JOIN movement m ON w.movement_id=m.id
      LEFT JOIN prep_batch b ON w.batch_id=b.id
      WHERE w.occurred_at>=(CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')
        AND w.occurred_at<(CAST(:end AS timestamp) AT TIME ZONE 'Asia/Kolkata')
    )
    SELECT {period(q, "day")} AS period,outlet_id,stage,ingredient_id,dish_id,segment,reason,
      unit,cost_denominator AS divisor,count(*) AS n,sum(qty) AS qty,
      sum(cost_numerator) AS amount,bool_and(cost_numerator IS NOT NULL AND cost_denominator>0)
        AS known
    FROM facts f WHERE true
      {dimensions(q, "f", "outlet_id", "stage", "ingredient_id", "dish_id", "reason")}
    GROUP BY 1,2,3,4,5,6,7,8,9 ORDER BY 1,2,3,4,5,6,7,8"""
    return losses(rows(s, sql, q.model_dump()))


def losses(records):
    grouped = {}
    for r in records:
        dims = {
            k: r[k]
            for k in (
                "period",
                "outlet_id",
                "stage",
                "ingredient_id",
                "dish_id",
                "segment",
                "reason",
                "unit",
            )
        }
        entry = grouped.setdefault(tuple(dims.values()), dict(**dims, qty=0, incidents=0))
        bounded(grouped)
        entry["qty"] += r["qty"]
        entry["incidents"] += r["n"]
        add_fraction(entry, "cost", r, 100000)
    return list(grouped.values())


def raw_rate_sql(q):
    # Aggregate the signed ledger before joining labels. Keep reversals until
    # their original kind is known, including those reversing an earlier period.
    return f"""
    WITH journal AS ({postings(q, segments=False)}), raw_totals AS MATERIALIZED (
      SELECT dataset_id,{period(q, "day")} AS period,outlet_id,ingredient_id,basis,
             sum(qty) AS net
      FROM journal
      WHERE effective_at >= (CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')
        AND kind IN ('raw','issue','reversal')
      GROUP BY 1,2,3,4,5
    )
    SELECT j.period,j.outlet_id,j.ingredient_id,u.symbol AS unit,
        -coalesce(sum(net) FILTER(WHERE basis='raw'),0) AS discarded,
        -sum(net) AS denominator
    FROM raw_totals j JOIN ingredient i ON i.dataset_id=j.dataset_id AND i.id=j.ingredient_id
    JOIN unit u ON u.dataset_id=i.dataset_id AND u.id=i.unit_id
    WHERE basis IN ('raw','issue')
    GROUP BY 1,2,3,4 ORDER BY 1,2,3 LIMIT {MAX_ROWS + 1}"""


def raw_rates(s, q):
    return [rate(r, "raw") for r in rows(s, raw_rate_sql(q), q.model_dump())]


def prepared_rates(s, q, day):
    sql = f"""
    WITH disposed AS (
      SELECT batch_id,sum(qty) AS lost FROM waste WHERE batch_id IS NOT NULL
        AND occurred_at<(CAST(:cutoff AS timestamp) AT TIME ZONE 'Asia/Kolkata') GROUP BY 1
    ), served AS (
      SELECT batch_id,sum(served_portions) AS used FROM serving
      WHERE served_at<(CAST(:cutoff AS timestamp) AT TIME ZONE 'Asia/Kolkata') GROUP BY 1
    )
    SELECT {period(q, local("b.completed_at"))} AS period,b.outlet_id,b.dish_id,'portion' AS unit,
      sum(coalesce(d.lost,0)) AS discarded,sum(b.prepared_portions) AS denominator,
      sum(coalesce(v.used,0)) AS served,
      sum(b.prepared_portions-coalesce(v.used,0)-coalesce(d.lost,0)) AS remaining,
      CASE WHEN count(b.food_cost)=count(*) THEN sum(b.food_cost) END AS batch_cost,
      bool_and(b.closed_at IS NOT NULL AND
        b.closed_at<(CAST(:cutoff AS timestamp) AT TIME ZONE 'Asia/Kolkata')
        AND coalesce(v.used,0)+coalesce(d.lost,0)=b.prepared_portions) AS closed
    FROM prep_batch b LEFT JOIN disposed d ON d.batch_id=b.id
    LEFT JOIN served v ON v.batch_id=b.id
    WHERE b.completed_at>=(CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')
      AND b.completed_at<(CAST(:end AS timestamp) AT TIME ZONE 'Asia/Kolkata')
      {dimensions(q, "b", "outlet_id", "dish_id")}
    GROUP BY 1,2,3,4 ORDER BY 1,2,3 LIMIT {MAX_ROWS + 1}"""
    return [rate(r, "prepared") for r in rows(s, sql, q.model_dump() | dict(cutoff=day + DAY))]


def rate(r, stage):
    reason = None
    if not r.get("closed", True):
        reason = "INCOMPLETE_COHORT"
    elif r["denominator"] <= 0:
        reason = "NONPOSITIVE_DENOMINATOR"
    return Rate(
        ingredient_id=r.get("ingredient_id"),
        dish_id=r.get("dish_id"),
        period=r["period"],
        outlet_id=r["outlet_id"],
        unit=r["unit"],
        discarded=r["discarded"],
        denominator=r["denominator"],
        served_portions=r.get("served"),
        remaining_portions=r.get("remaining"),
        batch_food_cost=r.get("batch_cost"),
        cost_reason="MISSING_BATCH_COST"
        if stage == "prepared" and r.get("batch_cost") is None
        else None,
        stage=stage,
        pct=None if reason else display(ratio(r["discarded"], r["denominator"])),
        basis="raw_plus_issues" if stage == "raw" else "prepared_portions",
        reason=reason,
    )


def recurring(now, prior):
    def totals(records):
        groups = defaultdict(lambda: [0, 0])
        for r in records:
            key = r["outlet_id"], r["stage"], r["ingredient_id"] or r["dish_id"], r["reason"]
            groups[key][0] += r["incidents"]
            groups[key][1] += r["cost"]
        return groups

    if any(r["cost"] is None for r in now + prior):
        return [], "INCOMPLETE_COMPARISON_COST"
    current, previous = totals(now), totals(prior)
    candidates = current.keys() & previous.keys()
    if not candidates:
        return [], "NO_RECURRING_LOSS"
    highest = max(current[k][1] for k in candidates)
    reviews = []
    for k in sorted(candidates):
        n, cost = current[k]
        m, old = previous[k]
        if cost == highest and cost > old:
            reviews.append(
                Review(
                    outlet_id=k[0],
                    stage=k[1],
                    material_id=k[2],
                    reason=k[3],
                    incidents=n,
                    previous_incidents=m,
                    cost=display(cost),
                    previous_cost=display(old),
                    action="Review receiving and storage records"
                    if k[1] == "raw"
                    else "Review batch yields and serving counts",
                )
            )
    return reviews, "HIGHEST_RECURRING_COST_INCREASE" if reviews else "NO_INCREASE_AT_TOP_COST"


def waste(s, ctx, q, rid):
    day = q.as_of or q.end - DAY
    if q.as_of and (q.stage == "raw" or q.ingredient_id or q.reason):
        raise HTTPException(422)
    if day < q.end - DAY or day > date.fromisoformat(ctx.coverage[1]):
        raise HTTPException(422)
    now = incidents(s, q)
    cost = known_sum(r["cost"] for r in now)
    items = [Loss(**(r | dict(cost=display(r["cost"])))) for r in now]
    warnings = ["INCIDENT_COST_INCLUDED_ONCE_IN_K10", "RAW_SEGMENT_UNKNOWN"]
    if cost is None:
        warnings.append("MISSING_HISTORICAL_COST")
    rates = []
    if q.reason:
        warnings.append("NO_REASON_SPECIFIC_RATE")
    else:
        if q.stage != "prepared" and not q.dish_id:
            rates.extend(raw_rates(s, q))
        if q.stage != "raw" and not q.ingredient_id:
            rates.extend(prepared_rates(s, q, day))
    start = q.start - (q.end - q.start)
    reviews = []
    if complete(s, ctx, start, q.start, q.outlet_id):
        prior = incidents(s, q.model_copy(update=dict(start=start, end=q.start, grain="total")))
        reviews, reason = recurring(now, prior)
        warnings.append(reason)
    else:
        warnings.append("NO_COMPLETE_PRIOR_PERIOD")
        start = None
    return envelope(ctx, q, rid, q.start, q.end, items, *warnings, as_of=day) | dict(
        incidents=sum(i.incidents for i in items),
        cost=display(cost),
        rates=bounded(rates),
        reviews=reviews,
        comparison_start=start,
    )
