"""Only internal dimensions select SQL expressions. All user values are bound.

Each call runs inside access() with forced RLS on every relation.
"""

from collections import defaultdict
from fractions import Fraction

from sqlalchemy import text

from .schemas import Menu, Peak, Profit, Trend


def dimension(q):
    if isinstance(q, Trend):
        return q.grain
    if isinstance(q, Menu | Peak | Profit):
        return q.group
    return "total"


def bucket(group, day, outlet, clock="o.local_time"):
    if group in {"day", "week", "month", "quarter", "year"}:
        return f"CAST(date_trunc('{group}', {day}) AS date)"
    return {
        "total": "CAST('total' AS text)",
        "outlet": outlet,
        "segment": "o.segment",
        "dish": "l.dish_id",
        "category": "coalesce(d.category_id,0)",
        "hour": f"extract(hour from {clock})",
        "weekday": f"extract(isodow from {day})",
        "weekend": f"CASE WHEN extract(isodow from {day})>=6 THEN 'weekend' ELSE 'weekday' END",
        "month_of_year": f"extract(month from {day})",
        "expense": "kind",
    }[group]


def where(q, day, outlet, *, sales=False, demand=False):
    parts = [f"{day} >= :start", f"{day} < :end"]
    if q.outlet_id:
        parts.append(f"{outlet} = :outlet_id")
    if sales and q.segment:
        parts.append("o.segment = :segment")
    if q.dish_id and (sales or demand):
        parts.append("l.dish_id = :dish_id")
    if sales and q.category_id:
        parts.append("d.category_id = :category_id")
    return " AND ".join(parts)


def execute(session, q, sql):
    return session.execute(text(sql), q.model_dump()).mappings()


def coverage(session, q):
    condition = where(q, "business_date", "outlet_id")
    required = 1 if q.outlet_id else session.scalar(text("SELECT count(*) FROM outlet"))
    return {
        row["business_date"]
        for row in execute(
            session,
            q,
            f"""
        SELECT business_date,count(*) AS n FROM coverage
        WHERE family='service' AND segment='all' AND state IN ('complete','closed')
        AND {condition} GROUP BY business_date""",
        )
        if row["n"] == required
    }


CREDITS = """
SELECT line_id,sum(amount) AS paid FROM refund WHERE status='posted' GROUP BY line_id
"""
GROSS = "coalesce(l.gross_amount,l.qty*l.unit_price)"
CREDIT = f"""CASE WHEN {GROSS} IS NOT NULL AND l.discount_amount IS NOT NULL
             THEN least(coalesce(r.paid,0),{GROSS}-l.discount_amount) END"""


def sales(session, q, *, by_event=False):
    group = dimension(q)
    key = "o.event_id" if by_event else bucket(group, "o.business_date", "o.outlet_id")
    source = """
        FROM sales_order o JOIN order_line l ON l.order_id=o.id
        JOIN dish d ON d.id=l.dish_id
    """
    condition = where(q, "o.business_date", "o.outlet_id", sales=True)
    eligible = f"o.status='completed' AND {condition}"
    result = defaultdict(dict)
    if q.status != "cancelled":
        # One line after the credit join, one qualifying ticket within each group.
        rows = execute(
            session,
            q,
            f"""
            WITH tickets AS (
                SELECT {key} AS k,o.id,count(*) AS lines,sum(l.qty) AS quantity,
                       sum({GROSS}) AS gross,sum(l.discount_amount) AS discount,
                       sum(l.tax_amount) AS tax,sum({CREDIT}) AS refund,
                       bool_and({GROSS} IS NOT NULL) AS priced,
                       bool_and(l.discount_amount IS NOT NULL) AS allocated,
                       bool_and(l.tax_amount IS NOT NULL) AS taxed
                {source} LEFT JOIN ({CREDITS}) r ON r.line_id=l.id
                WHERE {eligible} GROUP BY 1,o.id
            )
            SELECT k,count(*) AS orders,sum(lines) AS lines,sum(quantity) AS quantity,
                sum(gross) AS gross,sum(discount) AS discount,sum(refund) AS refund,
                sum(tax) AS tax,bool_and(priced) AS priced,bool_and(allocated) AS allocated,
                bool_and(taxed) AS taxed,
                count(*) FILTER (WHERE discount>0) AS discounted,
                count(*) FILTER (WHERE refund>0) AS refunded,
                count(*) FILTER (WHERE refund>0 AND refund=gross-discount) AS full_refunds
            FROM tickets GROUP BY k""",
        )
        for row in rows:
            result[str(row["k"])].update(row)

        # Aggregate exact numerators by yield, never divide per serving in SQL.
        costs = execute(
            session,
            q,
            f"""
            WITH allocations AS (
                SELECT {key} AS k,l.qty,l.cost_basis,l.actual_food_cost,
                       sum(v.served_portions) OVER (PARTITION BY l.id) AS supplied,
                       v.served_portions,b.food_cost,b.prepared_portions
                {source}
                LEFT JOIN serving v ON v.line_id=l.id AND l.cost_basis='batch'
                LEFT JOIN prep_batch b ON b.id=v.batch_id
                WHERE {eligible}
            )
            SELECT k,coalesce(prepared_portions,1) AS divisor,
                   sum(CASE WHEN cost_basis='actual' THEN actual_food_cost
                            ELSE served_portions*food_cost END) AS amount,
                   bool_and(CASE WHEN cost_basis='actual' THEN actual_food_cost IS NOT NULL
                            ELSE food_cost IS NOT NULL AND supplied=qty END) AS known
            FROM allocations GROUP BY 1,2""",
        )
        for row in costs:
            target = result[str(row["k"])]
            add_fraction(target, "cogs", row)

    if not q.product and not isinstance(q, Menu) and q.status != "completed":
        key = bucket(group, "o.ordered_on", "o.outlet_id")
        condition = where(q, "o.ordered_on", "o.outlet_id", sales=True)
        for row in execute(
            session,
            q,
            f"""
            SELECT {key} AS k,count(*) AS cancelled FROM sales_order o
            WHERE o.status='cancelled' AND {condition} GROUP BY 1""",
        ):
            result[str(row["k"])]["cancelled"] = row["cancelled"]
    return result


def add_fraction(target, name, row, scale=1):
    if not row["known"] or row["amount"] is None or target.get(name, 0) is None:
        target[name] = None
    else:
        target[name] = target.get(name, 0) + Fraction(row["amount"]) / (row["divisor"] * scale)


def charges(session, q, result):
    group = dimension(q)
    if q.product or isinstance(q, Menu | Peak) or q.status:
        return
    # Only event-linked direct charges have an evidenced segment. Do not
    # assign the balance to restaurant or claim a complete segment K33.
    segment_only = group == "segment" or q.segment is not None
    if q.segment == "restaurant":
        return
    key = "CAST('catering' AS text)" if group == "segment" else bucket(group, "day", "outlet_id")
    condition = where(q, "day", "outlet_id")
    if segment_only:
        condition += " AND event_id IS NOT NULL"
    for row in execute(
        session,
        q,
        f"""
        SELECT {key} AS k,sum(amount) AS expenses,count(*) AS entries,
               sum(amount) FILTER (WHERE event_id IS NULL) AS common,
               sum(amount) FILTER (WHERE event_id IS NOT NULL) AS event_charges,
               count(event_id) AS event_entries
        FROM (SELECT incurred_on AS day,outlet_id,kind,event_id,
              CASE WHEN reversal_of IS NULL THEN amount ELSE -amount END AS amount
              FROM expense) e WHERE {condition} GROUP BY 1""",
    ):
        result[str(row["k"])].update(row)
    if group == "expense" or segment_only:
        return

    for row in execute(
        session,
        q,
        f"""
        SELECT {key} AS k,cost_denominator AS divisor,sum(cost_numerator) AS amount,count(*) AS n,
               bool_and(cost_numerator IS NOT NULL AND cost_denominator>0) AS known
        FROM (SELECT CAST(w.occurred_at AT TIME ZONE 'Asia/Kolkata' AS date) AS day,
              coalesce(m.outlet_id,b.outlet_id) AS outlet_id,cost_numerator,cost_denominator
              FROM waste w LEFT JOIN movement m ON m.id=w.movement_id
              LEFT JOIN prep_batch b ON b.id=w.batch_id) losses
        WHERE {condition} GROUP BY 1,2""",
    ):
        add_fraction(result[str(row["k"])], "loss", row, 100000)
        entry = result[str(row["k"])]
        entry["loss_count"] = entry.get("loss_count", 0) + row["n"]

    for row in execute(
        session,
        q,
        f"""
        SELECT {key} AS k,sum(amount) AS amount,bool_and(known) AS known,1 AS divisor,count(*) AS n
        FROM (SELECT CAST(m.effective_at AT TIME ZONE 'Asia/Kolkata' AS date) AS day,
              m.outlet_id,-m.signed_qty*l.unit_cost AS amount,
              (a.reason IS NOT DISTINCT FROM 'shrinkage' AND l.unit_cost IS NOT NULL
               AND (m.kind='reversal' OR m.signed_qty<0)) AS known
              FROM movement m JOIN stock_lot l ON l.id=m.lot_id
              LEFT JOIN adjustment a ON a.movement_id=coalesce(m.reversal_of,m.id)
              WHERE m.kind IN ('adjustment','reversal')) postings
        WHERE {condition} GROUP BY 1""",
    ):
        add_fraction(result[str(row["k"])], "shrinkage", row)
        result[str(row["k"])]["shrinkage_count"] = row["n"]


def observations(session, q, code):
    a1 = code == "A1"
    day = "l.observed_on" if a1 else "l.business_date"
    key = bucket(dimension(q), day, "l.outlet_id", "l.started")
    condition = where(q, day, "l.outlet_id", demand=not a1)
    if a1:
        facts = "receipt_observation l"
        columns = """count(*) AS receipts,sum(coalesce(i.n,0)) AS accepted_items,
                     count(*) FILTER (WHERE l.item_rows=0) AS without_items"""
        facts += """ LEFT JOIN (SELECT receipt_id,count(*) AS n FROM item_observation
                    GROUP BY receipt_id) i ON i.receipt_id=l.id"""
    else:
        facts = "daily_demand l"
        columns = "sum(l.servings) AS servings,count(*) AS observations"
    return {
        str(row["k"]): row
        for row in execute(
            session,
            q,
            f"""
        SELECT {key} AS k,count(DISTINCT {day}) AS days,{columns}
        FROM {facts} WHERE {condition} GROUP BY 1""",
        )
    }


def ticket_lines(session, order_id):
    return (
        session.execute(
            text(f"""
        SELECT l.id,l.dish_id,l.qty,l.unit_price,l.gross_amount,l.discount_amount,
               l.tax_amount,{CREDIT} AS posted_refund,
               (SELECT sum(served_portions) FROM serving v WHERE v.line_id=l.id)
                   AS served_portions
        FROM order_line l LEFT JOIN ({CREDITS}) r ON r.line_id=l.id
        WHERE l.order_id=:id ORDER BY l.id LIMIT 201"""),
            {"id": order_id},
        )
        .mappings()
        .all()
    )
