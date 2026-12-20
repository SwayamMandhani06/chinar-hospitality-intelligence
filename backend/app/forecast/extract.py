"""Aggregate exact source values in the existing scoped PostgreSQL transaction."""

from datetime import date

from sqlalchemy import text

from ..analytics.queries import CREDIT, GROSS
from .series import DAY, Point, Unavailable, calendar


def supported(src, q):
    if src.code == "A1":
        raise Unavailable("INCOMPLETE_A1_COVERAGE")
    if src.code == "A2" and (q.target != "demand" or q.segment):
        raise Unavailable("A2_OBSERVATIONS_ONLY")
    if q.target == "revenue" and (q.dish_id or q.segment or src.meta["currency"] != "INR"):
        raise Unavailable("REVENUE_OUTLET_ONLY")
    return "INR" if q.target == "revenue" else "servings" if src.code == "A2" else "portions"


def extract(s, src, q):
    supported(src, q)
    start, end = map(date.fromisoformat, src.meta["date_coverage"])
    for key in ("outlet", "dish"):
        value = getattr(q, key + "_id")
        if value and not s.scalar(text(f"SELECT id FROM {key} WHERE id=:id"), {"id": value}):
            raise Unavailable("UNKNOWN_SERIES")
    params = q.model_dump()
    if src.code == "A2":
        condition = "AND dish_id=:dish_id" if q.dish_id else ""
        sql = f"""SELECT business_date AS day,sum(servings) AS value,'observed' AS state,
            NULL AS constrained FROM daily_demand WHERE outlet_id=:outlet_id {condition}
            GROUP BY business_date
            HAVING count(*)={"1" if q.dish_id else "(SELECT count(*) FROM dish)"}"""
    else:
        condition = (" AND l.dish_id=:dish_id" if q.dish_id else "") + (
            " AND o.segment=:segment" if q.segment else ""
        )
        rejected = "AND dish_id=:dish_id" if q.dish_id else ""
        amount = "sum(l.qty)"
        credits = join = ""
        if q.target == "revenue":
            # Same local day credits are mature by the nightly origin. Reject later vintages.
            credits = """r AS (SELECT line_id,sum(amount) paid,
             min((posted_at AT TIME ZONE 'Asia/Kolkata')::date) first_day,
             max((posted_at AT TIME ZONE 'Asia/Kolkata')::date) last_day
             FROM refund WHERE status='posted' GROUP BY line_id),"""
            join = "LEFT JOIN r ON r.line_id=l.id"
            amount = f"""CASE WHEN bool_and({GROSS} IS NOT NULL AND l.discount_amount IS NOT NULL
             AND (r.line_id IS NULL OR (r.first_day=o.business_date
                 AND r.last_day=o.business_date)))
             THEN sum({GROSS}-l.discount_amount-({CREDIT})) END"""
        sql = f"""WITH {credits} sales AS (
            SELECT o.business_date AS day,{amount} AS total FROM sales_order o
            JOIN order_line l ON l.order_id=o.id {join}
            WHERE o.outlet_id=:outlet_id AND o.status='completed' {condition}
            GROUP BY o.business_date), constrained_days AS (
            SELECT DISTINCT (requested_at AT TIME ZONE 'Asia/Kolkata')::date AS day
            FROM rejected WHERE outlet_id=:outlet_id {rejected})
            SELECT c.business_date AS day,CASE WHEN a.day IS NULL THEN 0 ELSE a.total END AS value,
              CASE WHEN c.state='closed' THEN 'closed' ELSE 'observed' END AS state,
              d.day IS NOT NULL AS constrained
            FROM coverage c LEFT JOIN sales a ON a.day=c.business_date
            LEFT JOIN constrained_days d ON d.day=c.business_date
            WHERE c.family='service' AND c.segment='all' AND c.outlet_id=:outlet_id
            AND c.state IN ('closed','complete')"""
    records = []
    for row in s.execute(text(sql), params).mappings():
        if row["value"] is None:
            raise Unavailable("IMMATURE_OR_UNKNOWN_REVENUE")
        records.append(Point(**row))
    points = calendar(start, end, records, q.grain == "week")
    if isinstance(getattr(q, "start", None), date) or getattr(q, "end", None):
        lo, hi = q.start or start, q.end or end + DAY
        if not start <= lo < hi <= end + DAY:
            raise Unavailable("OUTSIDE_COVERAGE")
        points = [
            p for p in points if lo <= p.day < hi and (q.grain == "day" or p.day - 6 * DAY >= lo)
        ]
    return points
