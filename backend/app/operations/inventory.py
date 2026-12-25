"""Aggregate signed postings by lot before pricing. No persisted balance cache."""

from datetime import date

from fastapi import HTTPException
from sqlalchemy import text

from ..analytics.metrics import display, ratio
from ..analytics.periods import DAY
from .common import (
    MAX_ROWS,
    bucket_days,
    complete,
    dimensions,
    envelope,
    local,
    period,
    quantity,
    rows,
)
from .schemas import Flow, Lot, Stock, StockQuery


def interval(s, ctx, q):
    first = date.fromisoformat(ctx.coverage[0])
    day = q.as_of or s.scalar(text(f"SELECT max({local('effective_at')}) FROM movement"))
    if not day or not complete(s, ctx, first, day + DAY, q.outlet_id):
        raise HTTPException(422)
    start = getattr(q, "start", None) or first
    if not first <= start <= day:
        raise HTTPException(422)
    return start, day


def postings(q, *, segments=True):
    # Only reversals need their original row. Avoid building a second full
    # movement hash table while inventory and waste are read concurrently.
    original = "orig.dataset_id=m.dataset_id AND orig.id=m.reversal_of"
    journal = f"""
    SELECT m.dataset_id,m.lot_id,m.outlet_id,m.ingredient_id,m.kind,m.effective_at,
        m.signed_qty AS qty,
        CASE WHEN m.reversal_of IS NULL THEN m.kind
             ELSE (SELECT orig.kind FROM movement orig WHERE {original}) END AS basis,
        {local("m.effective_at")} AS day
    """
    if segments:
        journal += f""",
        CASE WHEN m.reversal_of IS NULL THEN m.batch_id
             ELSE (SELECT orig.batch_id FROM movement orig WHERE {original}) END AS batch_id
        """
    journal += f"""
    FROM movement m
    WHERE m.effective_at < (CAST(:end AS timestamp) AT TIME ZONE 'Asia/Kolkata')
    {dimensions(q, "m", "outlet_id", "ingredient_id")}
    """
    if not segments:
        return journal
    return f"""
    SELECT j.*, CASE WHEN j.batch_id IS NOT NULL
        THEN CASE WHEN b.event_id IS NULL THEN 'restaurant' ELSE 'catering' END END AS segment
    FROM ({journal}) j
    LEFT JOIN prep_batch b ON b.dataset_id=j.dataset_id AND b.id=j.batch_id
    """


def balances(s, q, start, day):
    params = q.model_dump() | dict(start=start, end=day + DAY)
    dim_pre = dimensions(q, "m", "outlet_id", "ingredient_id")
    # Pre-window movements only alter opening, closing, and baseline stock_days
    # (greatest(day, start) == start), so only [start, end) rows need reversal
    # basis or prep_batch segment joins. Aggregating to (outlet, ingredient) in
    # by_pos before joining ingredient/unit prevents NestedLoop row multiplication.
    sql = f"""
    WITH pre AS (
      SELECT m.dataset_id,m.lot_id,sum(m.signed_qty) AS closing,sum(m.signed_qty) AS opening,
        0::numeric AS intake,0::numeric AS receipts,0::numeric AS restaurant,
        0::numeric AS catering,0::numeric AS raw,0::numeric AS adjustments,
        sum(m.signed_qty)*(CAST(:end AS date)-CAST(:start AS date)) AS stock_days
      FROM movement m
      WHERE m.effective_at<(CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')
      {dim_pre}
      GROUP BY m.dataset_id,m.lot_id
    ), win_mov AS (
      SELECT m.dataset_id,m.lot_id,m.signed_qty AS qty,
        {local("m.effective_at")} AS day,
        CASE WHEN m.reversal_of IS NULL THEN m.kind ELSE orig.kind END AS basis,
        CASE WHEN coalesce(m.batch_id,orig.batch_id) IS NOT NULL
          THEN CASE WHEN b.event_id IS NULL THEN 'restaurant' ELSE 'catering' END END AS segment
      FROM movement m
      LEFT JOIN movement orig
        ON orig.dataset_id=m.dataset_id AND orig.id=m.reversal_of AND m.reversal_of IS NOT NULL
      LEFT JOIN prep_batch b
        ON b.dataset_id=m.dataset_id AND b.id=coalesce(m.batch_id,orig.batch_id)
      WHERE m.effective_at>=(CAST(:start AS timestamp) AT TIME ZONE 'Asia/Kolkata')
        AND m.effective_at<(CAST(:end AS timestamp) AT TIME ZONE 'Asia/Kolkata')
      {dim_pre}
    ), win AS (
      SELECT dataset_id,lot_id,sum(qty) AS closing,0::numeric AS opening,
        coalesce(sum(qty) FILTER(WHERE basis='opening'),0) AS intake,
        coalesce(sum(qty) FILTER(WHERE basis='receipt'),0) AS receipts,
        -coalesce(sum(qty) FILTER(WHERE segment='restaurant'),0) AS restaurant,
        -coalesce(sum(qty) FILTER(WHERE segment='catering'),0) AS catering,
        -coalesce(sum(qty) FILTER(WHERE basis='raw'),0) AS raw,
        coalesce(sum(qty) FILTER(WHERE basis='adjustment'),0) AS adjustments,
        sum(qty*(CAST(:end AS date)-day)) AS stock_days
      FROM win_mov GROUP BY dataset_id,lot_id
    ), per_lot AS (
      SELECT dataset_id,lot_id,sum(closing) AS closing,sum(opening) AS opening,
        sum(intake) AS intake,sum(receipts) AS receipts,sum(restaurant) AS restaurant,
        sum(catering) AS catering,sum(raw) AS raw,sum(adjustments) AS adjustments,
        sum(stock_days) AS stock_days
      FROM (SELECT * FROM pre UNION ALL SELECT * FROM win) u
      GROUP BY dataset_id,lot_id
    ), by_pos AS MATERIALIZED (
      SELECT l.dataset_id,l.outlet_id,l.ingredient_id,
        sum(opening) AS opening,sum(intake) AS intake,sum(receipts) AS receipts,
        sum(restaurant) AS restaurant,sum(catering) AS catering,sum(raw) AS raw,
        sum(adjustments) AS adjustments,sum(closing) AS closing,
        CASE WHEN bool_and(closing=0 OR l.unit_cost IS NOT NULL)
          THEN sum(CASE WHEN closing=0 THEN 0 ELSE closing*l.unit_cost END) END AS value,
        CASE WHEN bool_and(restaurant+catering=0 OR l.unit_cost IS NOT NULL)
          THEN sum(CASE WHEN restaurant+catering=0 THEN 0
                        ELSE (restaurant+catering)*l.unit_cost END) END AS issue_value,
        CASE WHEN bool_and(stock_days=0 OR l.unit_cost IS NOT NULL)
          THEN sum(CASE WHEN stock_days=0 THEN 0 ELSE stock_days*l.unit_cost END) END AS integral,
        array_agg(l.id ORDER BY l.id) FILTER(WHERE closing<>0) AS ids,
        array_agg(l.expiry_date ORDER BY l.id) FILTER(WHERE closing<>0) AS dates,
        array_agg(closing ORDER BY l.id) FILTER(WHERE closing<>0) AS quantities
      FROM per_lot t JOIN stock_lot l ON l.dataset_id=t.dataset_id AND l.id=t.lot_id
      GROUP BY 1,2,3
    )
    SELECT p.outlet_id,p.ingredient_id,i.name,u.symbol AS unit,
      p.opening,p.intake,p.receipts,p.restaurant,p.catering,p.raw,p.adjustments,p.closing,
      p.value,p.issue_value,p.integral,p.ids,p.dates,p.quantities
    FROM by_pos p
    JOIN ingredient i ON i.dataset_id=p.dataset_id AND i.id=p.ingredient_id
    JOIN unit u ON u.dataset_id=i.dataset_id AND u.id=i.unit_id
    WHERE i.material_kind='food'
    ORDER BY 1,2 LIMIT {MAX_ROWS + 1}"""
    items = []
    count = 0
    for row in rows(s, sql, params):
        count += len(row["ids"] or [])
        if count > MAX_ROWS:
            raise HTTPException(413)
        items.append(balance(dict(row), day, (day - start).days + 1))
    return items


def usable(lots, day):
    if any(lot.expiry_date is None or lot.remaining < 0 for lot in lots):
        return None
    return sum(lot.remaining for lot in lots if lot.expiry_date > day)


def balance(row, day, days):
    lots = []
    reasons = []
    for key, expiry, qty in zip(
        *(row.pop(k) or [] for k in ("ids", "dates", "quantities")), strict=True
    ):
        lots.append(
            Lot(
                lot_id=key,
                expiry_date=expiry,
                remaining=qty,
                expired=expiry <= day if expiry else None,
            )
        )
    if any(lot.remaining < 0 for lot in lots):
        reasons.append("NEGATIVE_LOT")
    if any(lot.expiry_date is None for lot in lots):
        reasons.append("UNKNOWN_EXPIRY")
    if any(lot.expired for lot in lots):
        reasons.append("EXPIRED_ON_HAND")
    avg = ratio(row.pop("integral"), days, 1)
    if None in (avg, row["issue_value"], row["value"]):
        reasons.append("MISSING_LOT_COST")
    if avg is not None and avg <= 0:
        reasons.append("NONPOSITIVE_AVERAGE")
    if row["closing"] != (
        row["opening"]
        + row["intake"]
        + row["receipts"]
        + row["adjustments"]
        - row["restaurant"]
        - row["catering"]
        - row["raw"]
    ):
        reasons.append("UNCLASSIFIED_POSTING")
    turns = ratio(row["issue_value"], avg, 1)
    if "NEGATIVE_LOT" in reasons or "UNCLASSIFIED_POSTING" in reasons:
        turns = None
    return Stock(
        **row,
        lots=lots,
        usable=usable(lots, day),
        average_value=display(avg),
        turnover=display(turns),
        reasons=reasons,
    )


def stock(s, ctx, q: StockQuery, rid):
    start, day = interval(s, ctx, q)
    items = balances(s, q, start, day)
    return envelope(
        ctx,
        q,
        rid,
        start,
        day + DAY,
        items,
        "USER_CLOSE" if q.as_of else "LATEST_MOVEMENT_CLOSE",
        "NO_TRANSFERS",
    )


def flows(s, ctx, q, rid):
    sql = f"""
    WITH journal AS ({postings(q)})
    SELECT {period(q, "j.day")} AS period,j.outlet_id,j.ingredient_id,i.name,u.symbol AS unit,
      j.kind,j.segment,count(*) AS postings,sum(qty) AS signed_qty,
      -sum(qty) FILTER(WHERE basis='issue') AS usage
    FROM journal j JOIN ingredient i ON i.id=j.ingredient_id JOIN unit u ON u.id=i.unit_id
    WHERE day>=:start {dimensions(q, "j", "kind")}
    GROUP BY 1,2,3,4,5,6,7 ORDER BY 1,2,3,6,7 LIMIT {MAX_ROWS + 1}"""
    items = [
        Flow(**r, daily_usage=quantity(ratio(r["usage"], bucket_days(q, r["period"]), 1)))
        for r in rows(s, sql, q.model_dump())
    ]
    return envelope(ctx, q, rid, q.start, q.end, items, "POSTINGS_BY_KIND", "CALENDAR_DAY_MEAN")


def rejected(s, ctx, q, rid):
    day = local("r.requested_at")
    sql = f"""SELECT {period(q, day)} AS period,outlet_id,dish_id,reason,
        count(*) AS requests,sum(qty) AS requested_portions FROM rejected r
        WHERE {day}>=:start AND {day}<:end {dimensions(q, "r", "outlet_id", "dish_id")}
        GROUP BY 1,2,3,4 ORDER BY 1,2,3,4 LIMIT {MAX_ROWS + 1}"""
    return envelope(
        ctx,
        q,
        rid,
        q.start,
        q.end,
        list(rows(s, sql, q.model_dump())),
        "REJECTED_DISH_REQUESTS_ONLY",
        "NO_INGREDIENT_OR_LOST_REVENUE_ATTRIBUTION",
    )
