"""Event economics reuse the ticket allocation and credit code without a second bill."""

from collections import defaultdict
from datetime import date

from fastapi import HTTPException

from ..analytics import queries
from ..analytics.metrics import display, financial, ratio, subtract
from ..analytics.periods import DAY, floor
from ..analytics.schemas import Overview
from .common import MAX_ROWS, dimensions, envelope, known_sum, rows
from .schemas import Economics, EventDetail, EventGroup, Events


def state(event, day):
    if event["booking_date"] > day:
        return None
    if event["service_date"] <= day:
        return event["status"]
    if not event["decision_date"] or event["decision_date"] > day:
        return "booked"
    return "cancelled" if event["status"] == "cancelled" else "confirmed"


def event_rows(s, q, event_id=None):
    condition = "e.service_date>=:start AND e.service_date<:end" if q else "e.id=:id"
    if q:
        condition += dimensions(q, "e", "outlet_id", "event_type")
    sql = f"""SELECT e.id AS event_id,e.outlet_id,e.event_type,e.booking_date,e.decision_date,
      e.service_date,e.status,e.quote,e.expected_guests,e.actual_guests,
      coalesce(x.expenses,0) AS expenses FROM event e LEFT JOIN (
        SELECT event_id,sum(CASE WHEN reversal_of IS NULL THEN amount ELSE -amount END) AS expenses
        FROM expense WHERE event_id IS NOT NULL GROUP BY 1
      ) x ON e.id=x.event_id WHERE {condition} ORDER BY e.id LIMIT {MAX_ROWS + 1}"""
    result = list(rows(s, sql, q.model_dump() if q else dict(id=event_id)))
    if len(result) > MAX_ROWS:
        raise HTTPException(413)
    return result


def components(s, q):
    span = Overview(
        start=q.start, end=q.end, segment="catering", status="completed", outlet_id=q.outlet_id
    )
    sales = queries.sales(s, span, by_event=True)
    losses = defaultdict(dict)
    for r in rows(
        s,
        """
        SELECT b.event_id,w.cost_denominator AS divisor,sum(w.cost_numerator) AS amount,
         bool_and(w.cost_numerator IS NOT NULL AND w.cost_denominator>0) AS known
        FROM waste w JOIN prep_batch b ON b.id=w.batch_id WHERE b.event_id IS NOT NULL
        GROUP BY 1,2""",
        {},
    ):
        queries.add_fraction(losses[r["event_id"]], "loss", r, 100000)
    # A delivered bill can precede disposal of surplus. Contribution is incomplete
    # until the last event batch closes, even when no waste has yet been posted.
    for r in rows(
        s,
        """SELECT DISTINCT event_id FROM prep_batch
           WHERE event_id IS NOT NULL AND closed_at IS NULL""",
        {},
    ):
        losses[r["event_id"]]["loss"] = None
    return sales, losses


def line(event, sales, losses):
    key = event["event_id"]
    billed = sales.get(str(key), {})
    numbers, _ = financial(billed, operating=False)
    return dict(
        actual=event["actual_guests"],
        expected=event["expected_guests"],
        bills=billed.get("orders", 0),
        discount=numbers["K30.discount"],
        refunds=numbers["K30.refund"],
        revenue=numbers["K03"] if billed else None,
        served=numbers["K07"] if billed else None,
        lost=losses.get(key, {}).get("loss", 0),
        expenses=event["expenses"],
    )


def summary(lines):
    if not lines:
        return None

    def total(key):
        return known_sum(item[key] for item in lines)

    actual, expected, net, food, lost, expenses = map(
        total, ("actual", "expected", "revenue", "served", "lost", "expenses")
    )
    variance = subtract(actual, expected)
    cost = known_sum([food, lost, expenses])
    profit = subtract(net, cost)
    reasons = []
    if not actual:
        reasons.append("MISSING_ATTENDANCE" if actual is None else "ZERO_GUESTS")
    if not expected:
        reasons.append("ZERO_EXPECTED")
    if net is None or net <= 0:
        reasons.append("MISSING_BILL_OR_PRICE" if net is None else "NONPOSITIVE_REVENUE")
    if cost is None:
        reasons.append("MISSING_DIRECT_COST")
    return Economics(
        actual_guests=int(actual) if actual is not None else None,
        expected_guests=int(expected),
        variance=int(variance) if variance is not None else None,
        variance_pct=display(ratio(variance, expected)),
        bills=int(total("bills")),
        discount=display(total("discount")),
        refunds=display(total("refunds")),
        revenue=display(net),
        served_cost=display(food),
        prepared_loss=display(lost),
        expenses=display(expenses),
        direct_cost=display(cost),
        contribution=display(profit),
        margin_pct=display(ratio(profit, net)),
        revenue_per_guest=display(ratio(net, actual, 1)),
        cost_per_guest=display(ratio(cost, actual, 1)),
        contribution_per_guest=display(ratio(profit, actual, 1)),
        reasons=reasons,
    )


def events(s, ctx, q, rid):
    day = q.as_of or date.fromisoformat(ctx.coverage[1])
    groups = defaultdict(list)
    delivered = []
    parts = components(s, q)
    for e in event_rows(s, q):
        status = state(e, day)
        if not status or (q.status and status != q.status):
            continue
        period = q.start if q.grain == "total" else floor(e["service_date"], q.grain)
        entry = line(e, *parts) if status == "delivered" else None
        if entry:
            delivered.append(entry)
        groups[period, e["outlet_id"], e["event_type"], status].append(
            (entry, e["service_date"] > day and status in ("booked", "confirmed"))
        )
    items = []
    for (key, outlet, kind, status), group in sorted(groups.items()):
        result = summary([v for v, _ in group if v])
        items.append(
            EventGroup(
                period=key,
                outlet_id=outlet,
                event_type=kind,
                status=status,
                events=len(group),
                upcoming=sum(flag for _, flag in group),
                result=result,
                mean_actual_guests=display(ratio(result.actual_guests, len(group), 1))
                if result
                else None,
            )
        )
    return envelope(
        ctx,
        q,
        rid,
        q.start,
        q.end,
        items,
        "SERVICE_DATE",
        "DELIVERED_TOTALS_ONLY",
        "DIRECT_CONTRIBUTION",
        "NO_REJECTED_EVENT_STATE",
        as_of=day,
    ) | dict(
        total_events=sum(i.events for i in items),
        delivered=len(delivered),
        totals=summary(delivered),
    )


def detail(s, ctx, q, rid, event_id):
    e = event_rows(s, None, event_id)[0]
    start = e["service_date"]
    span = Events(start=start, end=start + DAY, outlet_id=e["outlet_id"])
    result = None
    if e["status"] == "delivered":
        result = summary([line(e, *components(s, span))])
    item = EventDetail(**e, incurred_expenses=e["expenses"], result=result)
    return envelope(
        ctx,
        q,
        rid,
        start,
        start + DAY,
        [item],
        "POSTED_REVISION",
        "DIRECT_CONTRIBUTION",
        as_of=date.fromisoformat(ctx.coverage[1]),
    )
