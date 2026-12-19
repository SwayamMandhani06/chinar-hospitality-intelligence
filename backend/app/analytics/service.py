"""Assemble reports from bounded aggregate rows within one database snapshot."""

from bisect import bisect_left
from collections import defaultdict
from datetime import date
from urllib.parse import urlencode

from fastapi import HTTPException
from sqlalchemy import select, text

from ..etl.storage import TABLES
from . import queries
from .metrics import contribution, financial, measure, ratio, subtract
from .periods import buckets, previous
from .schemas import Comparison, Insight, Menu, Overview, Peak, Period, Profit, Report, Trend


def validate(session, ctx, q):
    if "sales_order" not in ctx.capabilities:
        if (
            isinstance(q, (Menu, Profit))
            or q.segment
            or q.status
            or q.category_id
            or getattr(q, "compare", None)
            or (ctx.release == "A1" and q.dish_id)
            or (ctx.release == "A2" and (q.outlet_id or getattr(q, "group", None) == "hour"))
        ):
            raise HTTPException(422)
    if isinstance(q, Menu) and q.status == "cancelled":
        raise HTTPException(422)
    if isinstance(q, Profit) and q.group == "expense" and (q.segment or q.product or q.status):
        raise HTTPException(422)
    if isinstance(q, Overview) and q.status == "cancelled" and q.compare:
        raise HTTPException(422)
    for name in ("dish", "category", "outlet"):
        key = getattr(q, name + "_id")
        if key:
            table = TABLES[name]
            stmt = select(table.c.id).where(table.c.id == key)
            if name == "dish" and q.category_id:
                stmt = stmt.where(table.c.category_id == q.category_id)
            if session.scalar(stmt) is None:
                raise HTTPException(404)


def bounds(q):
    if isinstance(q, Trend):
        return list(buckets(q))
    return [("total", q.start, q.end)]


def outside(ctx, start, end):
    return end <= date.fromisoformat(ctx.coverage[0]) or start > date.fromisoformat(ctx.coverage[1])


def public(session, ctx, q):
    rows = queries.observations(session, q, ctx.release)
    periods = []
    a1 = ctx.release == "A1"
    names = ("receipts", "accepted_items", "without_items") if a1 else ("servings",)
    intervals = bounds(q)
    if isinstance(q, Peak):
        intervals = [(k, q.start, q.end) for k in sorted(rows, key=natural)]
    for key, start, end in intervals:
        row = rows.get(key, {})
        days = row.get("days", 0)
        state = "observed" if row else "outside" if outside(ctx, start, end) else "missing"
        if row and (a1 or (not isinstance(q, Peak) and days < (end - start).days)):
            state = "partial"
        evidence = row.get("receipts", row.get("observations", 0))
        items = [
            measure(
                "K29" if not a1 else n,
                row.get(n),
                n,
                evidence,
                "OUTSIDE_COVERAGE" if state == "outside" else "NO_OBSERVATION",
                observed=True,
            )
            for n in names
        ]
        periods.append(
            Period(
                key=key,
                label=key,
                start=start,
                end=end,
                coverage=state,
                observed_days=days,
                measures=items,
            )
        )
    if isinstance(q, Peak) and not a1:
        # A local date belongs to exactly one of the available A2 groups.
        observed = sum(p.observed_days for p in periods)
        if observed == (q.end - q.start).days:
            mark_peaks(periods, "K29")
        else:
            for p in periods:
                p.coverage = "partial"
    return periods


def natural(key):
    return (int(key) if key.isdecimal() else 0, key)


def mark_peaks(periods, metric):
    values = [(p, m.value) for p in periods for m in p.measures if m.id == metric]
    if values and all(v is not None for _, v in values):
        maximum = max(v for _, v in values)
        for p, v in values:
            p.peak = v == maximum and v > 0


def labels(session, q, rows):
    group = queries.dimension(q)
    if group in {"category", "dish", "outlet"}:
        table = TABLES[group]
        names = {str(k): v for k, v in session.execute(select(table.c.id, table.c.name))}
        if group == "outlet":
            for k in names:
                if not q.outlet_id or k == str(q.outlet_id):
                    rows.setdefault(k, {})
        names["0"] = "Uncategorized"
        return names
    if group == "segment":
        for key in [q.segment] if q.segment else ["restaurant", "catering"]:
            rows.setdefault(key, {})
    return {}


def simulate(session, ctx, q):
    group = queries.dimension(q)
    complete = sorted(queries.coverage(session, q))
    expense_only = group == "expense"
    rows = defaultdict(dict) if expense_only else queries.sales(session, q)
    queries.charges(session, q, rows)
    names = labels(session, q, rows)
    intervals = bounds(q)
    split = isinstance(q, (Menu, Peak)) or group in {"outlet", "segment", "expense"}
    if split:
        intervals = [(k, q.start, q.end) for k in sorted(rows, key=natural)]
    result = []
    whole = not (q.product or isinstance(q, Menu))
    operating = not (
        q.status or q.segment or q.product or isinstance(q, (Menu, Peak)) or group == "segment"
    )
    for key, start, end in intervals:
        row = rows.get(key, {})
        days = bisect_left(complete, end) - bisect_left(complete, start)
        if days != (end - start).days:
            state = "outside" if outside(ctx, start, end) else "partial" if days else "missing"
            failure = "OUTSIDE_COVERAGE" if state == "outside" else "INCOMPLETE_PERIOD"
        else:
            state = "complete" if row else "empty"
            failure = None
        numbers, items = (
            ({}, [])
            if q.status == "cancelled"
            else financial(
                row,
                whole=whole,
                operating=operating,
                failure=failure,
                currency=ctx.currency,
                expense_only=expense_only,
            )
        )
        if whole and not expense_only and q.status != "completed":
            count = row.get("cancelled", 0)
            items.append(
                measure("K30.cancelled", None if failure else count, "orders", count, failure)
            )
        if (
            not q.status
            and whole
            and not isinstance(q, Peak)
            and q.segment != "restaurant"
            and (group != "segment" or key == "catering")
        ):
            error = failure or ("UNKNOWN_CURRENCY" if ctx.currency != "INR" else None)
            items.append(
                measure(
                    "event_expenses",
                    None if error else row.get("event_charges") or 0,
                    "INR",
                    row.get("event_entries", 0),
                    error,
                )
            )
        result.append(
            (
                Period(
                    key=key,
                    label=names.get(key, key),
                    start=start,
                    end=end,
                    coverage=state,
                    observed_days=days,
                    measures=items,
                ),
                numbers,
            )
        )
    if group in ("dish", "category", "segment", "outlet") and q.status != "cancelled":
        for source, name in (
            ("K03", "revenue"),
            ("K30.discount", "discount"),
            ("K30.refund", "refund"),
        ):
            amounts = [n[source] for _, n in result]
            base = None if None in amounts else sum(amounts)
            for p, n in result:
                p.measures.append(
                    contribution(
                        name, n[source], base, n.get("K04", n.get("qualifying_orders")) or 0
                    )
                )
        if isinstance(q, Menu):
            condition = queries.where(q, "o.business_date", "o.outlet_id", sales=True)
            total = session.scalar(
                text(f"""
                SELECT count(DISTINCT o.id) FROM sales_order o
                JOIN order_line l ON o.id=l.order_id JOIN dish d ON d.id=l.dish_id
                WHERE o.status='completed' AND {condition}"""),
                q.model_dump(),
            )
            for p, n in result:
                p.measures.append(contribution("order", n["qualifying_orders"], total, total))
    return result


def comparison(q, current, prior):
    now = current[1]["K03"]
    before = prior[1]["K03"] if prior else None
    change = subtract(now, before)
    reason = "INCOMPLETE_PERIOD" if prior else "NONCOMPARABLE_DATES"
    count = int(now is not None) + int(before is not None)
    return Comparison(
        method=q.compare or "previous",
        prior=prior[0] if prior else None,
        change=measure("revenue_change", change, "INR", count, reason),
        growth=measure(
            "K06",
            ratio(change, before),
            "%",
            count,
            reason
            if change is None
            else "ZERO_DENOMINATOR"
            if before == 0
            else "NEGATIVE_DENOMINATOR",
        ),
    )


def report(session, ctx, q, request_id, insights=False):
    validate(session, ctx, q)
    warnings = [ctx.limitations] if ctx.limitations else []
    response = Report(
        context=ctx,
        request_id=request_id,
        filters=q,
        ordering="key ascending",
        periods=[],
        warnings=warnings,
    )
    if "sales_order" not in ctx.capabilities:
        if insights:
            raise HTTPException(422)
        response.periods = public(session, ctx, q)
        response.warnings.append("Observed records only. Sales and financial KPIs unsupported.")
        if ctx.release == "A1":
            response.warnings.append(
                "Unverified currency, fulfilment and historical cost. "
                "Quarantined rows excluded. Header and item coverage differ."
            )
    else:
        values = simulate(session, ctx, q)
        if isinstance(q, Menu):
            metric = {"quantity": "K29", "revenue": "K03", "gross_profit": "K08"}[q.rank]
            if all(n[metric] is not None for _, n in values):
                values.sort(key=lambda pair: -pair[1][metric])
                last = None
                rank = 0
                for i, (p, n) in enumerate(values, 1):
                    if n[metric] != last:
                        last = n[metric]
                        rank = i
                    p.rank = rank
                response.ordering = q.rank + " descending, ID ascending"
                if len(values) > q.limit and values[q.limit - 1][0].rank == values[q.limit][0].rank:
                    response.warnings.append("Tie at limit. Increase limit to include peers.")
            else:
                response.warnings.append("Incomplete measure. Ranking unavailable.")
            response.truncated = len(values) > q.limit
            values = values[: q.limit]
        response.periods = [p for p, _ in values]
        if isinstance(q, Peak):
            mark_peaks(
                response.periods,
                "K30.cancelled"
                if q.status == "cancelled"
                else "qualifying_orders"
                if q.product
                else "K04",
            )
        if isinstance(q, Overview) and q.status != "cancelled":
            span = previous(q)
            prior = None
            if span:
                prior = simulate(
                    session, ctx, q.model_copy(update={"start": span[0], "end": span[1]})
                )[0]
            comp = comparison(q, values[0], prior)
            response.comparison = comp
            if insights and comp.growth.value is not None:
                delta = comp.change.value
                response.insight = Insight(
                    rule="REVENUE_CHANGE",
                    direction="higher" if delta > 0 else "lower" if delta < 0 else "unchanged",
                    evidence_path=f"/api/v1/datasets/{ctx.dataset_id}/overview?"
                    + urlencode(q.model_dump(exclude_none=True) | {"revision": ctx.revision}),
                )
    if not response.periods:
        response.warnings.append(
            "OUTSIDE_COVERAGE" if outside(ctx, q.start, q.end) else "NO_MATCHING_OBSERVATIONS"
        )
    return response
