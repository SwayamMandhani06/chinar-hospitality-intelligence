"""K17-K19 and K28. Keep exact line amounts and distinct service tickets."""

from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from statistics import median
from typing import Literal

from pydantic import model_validator
from sqlalchemy import text

from ..analytics.metrics import display
from ..analytics.metrics import ratio as fraction_ratio
from ..analytics.queries import CREDIT, GROSS, coverage
from ..analytics.schemas import Key, Snapshot, Window


def ratio(a, b):
    value = display(fraction_ratio(a, b, 1))
    return str(value) if value is not None else None


class Period(Snapshot):
    start: date
    end: date
    outlet_id: Key | None = None
    segment: Literal["restaurant", "catering"] | None = None

    @model_validator(mode="after")
    def bounds(self):
        if (
            not 0 < (self.end - self.start).days <= 1100
            or self.start.year < 1901
            or self.end.year > 2100
        ):
            raise ValueError("Invalid window")
        return self


def window(end):
    return Period(start=end - timedelta(days=180), end=end)


def predicate(q):
    conditions = ["o.status='completed'", "o.business_date<:end"]
    if q.outlet_id:
        conditions.append("o.outlet_id=:outlet_id")
    if q.segment:
        conditions.append("o.segment=:segment")
    return " AND ".join(conditions)


def statement(q):
    return f"""
    SELECT o.customer_id,o.id,o.business_date,o.outlet_id,o.channel,o.segment,
           l.dish_id,d.category_id,l.qty,{GROSS}-l.discount_amount-({CREDIT}) AS net
    FROM sales_order o JOIN order_line l ON l.order_id=o.id
    JOIN dish d ON d.id=l.dish_id
    LEFT JOIN (SELECT line_id,sum(amount) AS paid FROM refund
      WHERE status='posted' AND posted_at < (CAST(:end AS date)::timestamp
      AT TIME ZONE 'Asia/Kolkata') GROUP BY line_id) r ON r.line_id=l.id
    WHERE {predicate(q)} AND o.business_date>=:start"""


def extract(s, q):
    if (
        len(coverage(s, Window(**q.model_dump(include=set(Window.model_fields)))))
        != (q.end - q.start).days
    ):
        raise ValueError("INCOMPLETE_SERVICE_COVERAGE")
    args = q.model_dump()
    first = dict(
        s.execute(
            text(f"""SELECT customer_id,min(business_date) FROM sales_order o
        WHERE {predicate(q)} AND customer_id IS NOT NULL GROUP BY customer_id"""),
            args,
        ).all()
    )
    registered = s.scalar(text("SELECT count(*) FROM customer"))
    return aggregate(q, registered, first, s.execute(text(statement(q)), args))


def winners(counts):
    maximum = max(counts.values(), default=None)
    return sorted(k for k, v in counts.items() if v == maximum and k is not None)


def scores(features):
    # Equal values share one midrank. Avoid artificial variation in constant columns.
    result = {i: [] for i in features}
    for j in range(3):
        counts = Counter(row[j] for row in features.values())
        rank = {}
        before = 0
        for v in sorted(counts, reverse=j == 0):
            rank[v] = 1 + 3 * (2 * before + counts[v]) // (2 * len(features))
            before += counts[v]
        for i, row in features.items():
            result[i].append(rank[row[j]])
    return result


def months(start, end):
    m = start.replace(day=1)
    while m < end:
        following = (m + timedelta(days=32)).replace(day=1)
        yield m, following
        m = following


def cohorts(q, first, monthly):
    base = Counter(d.replace(day=1) for d in first.values())
    cells = []
    for cohort, size in sorted(base.items()):
        for month, following in months(max(cohort, q.start), q.end):
            amounts = monthly.get((cohort, month), {})
            complete = month >= q.start and following <= q.end
            cells.append(
                dict(
                    cohort=cohort,
                    month=month,
                    initial=size,
                    buyers=len(amounts),
                    revenue=sum(amounts.values(), Decimal(0)),
                    complete=complete,
                    retention_pct=ratio(100 * len(amounts), size)
                    if complete and month > cohort
                    else None,
                )
            )
    return cells


def aggregate(q, registered, first, lines):
    tickets = defaultdict(dict)
    spend = Counter()
    monthly = defaultdict(Counter)
    prefs = defaultdict(lambda: defaultdict(Counter))
    for i, ticket, day, outlet, channel, segment, dish, category, qty, net in lines:
        if net is None:
            raise ValueError("MISSING_CONSIDERATION")
        tickets[i][ticket] = day
        spend[i] += net
        if i is None:
            continue
        monthly[first[i].replace(day=1), day.replace(day=1)][i] += net
        for key, v in (
            ("dish", dish),
            ("category", category),
            ("outlet", outlet),
            ("channel", channel),
            ("segment", segment),
        ):
            if v is not None:
                prefs[i][key][v] += qty
    anon = len(tickets.pop(None, {}))
    anonymous = spend.pop(None, Decimal(0))
    active = len(tickets)
    orders = sum(map(len, tickets.values()))
    revenue = sum(spend.values(), Decimal(0))
    values = sorted(spend.values(), reverse=True)
    top = (active + 4) // 5
    top_revenue = sum(values[:top], Decimal(0))
    repeat = sum(len(t) >= 2 for t in tickets.values())
    new = sum(first[i] >= q.start for i in tickets)
    features = {i: ((q.end - max(t.values())).days, len(t), spend[i]) for i, t in tickets.items()}
    summary = dict(
        registered=registered,
        active=active,
        without_window_purchase=registered - active,
        inactive=len(first) - active,
        never_observed=registered - len(first),
        new=new,
        returning=active - new,
        repeat=repeat,
        repeat_pct=ratio(100 * repeat, active),
        identified_orders=orders,
        anonymous_orders=anon,
        coverage_pct=ratio(100 * orders, orders + anon),
        identified_revenue=revenue,
        anonymous_revenue=anonymous,
        total_revenue=revenue + anonymous,
        revenue_coverage_pct=ratio(100 * revenue, revenue + anonymous),
        average_spend=ratio(revenue, active),
        median_spend=median(values) if values else None,
        orders_per_buyer=ratio(orders, active),
        aov=ratio(revenue, orders),
        top_count=top,
        top_revenue=top_revenue,
        top_pct=ratio(100 * top_revenue, revenue),
        frequency=dict(sorted(Counter(map(len, tickets.values())).items())),
        spend_deciles=[values[(active * j - 1) // 10] for j in range(1, 11)] if active else [],
    )
    ranks = scores(features)
    buyers = []
    for i, (days, n, money) in sorted(features.items()):
        dates = tickets[i].values()
        buyers.append(
            dict(
                customer_id=i,
                days=days,
                orders=n,
                monetary=money,
                score=ranks[i],
                first_observed=first[i],
                first_in_window=min(dates),
                last=max(dates),
                average_gap_days=ratio((max(dates) - min(dates)).days, n - 1),
                aov=ratio(money, n),
                preferences={k: winners(c) for k, c in prefs[i].items()},
            )
        )
    return summary, buyers, cohorts(q, first, monthly), features
