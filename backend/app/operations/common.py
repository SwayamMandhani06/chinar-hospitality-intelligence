"""All SQL runs under the same authenticated repeatable-read snapshot."""

from datetime import date, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction

from fastapi import HTTPException
from sqlalchemy import select, text

from ..analytics import queries
from ..analytics.periods import DAY, floor
from ..analytics.schemas import Overview
from ..etl.storage import TABLES

MAX_ROWS = 5000


def quantity(value):
    if value is None:
        return None
    n = Fraction(value)
    with localcontext() as ctx:
        ctx.prec = 60
        return (Decimal(n.numerator) / n.denominator).quantize(Decimal("0.000000001"))


def known_sum(values):
    values = list(values)
    return None if None in values else sum(map(Fraction, values))


def dimensions(q, alias, *columns):
    return "".join(f" AND {alias}.{c}=:{c}" for c in columns if getattr(q, c, None) is not None)


def local(field):
    return f"CAST({field} AT TIME ZONE 'Asia/Kolkata' AS date)"


def period(q, day):
    return "CAST(:start AS date)" if q.grain == "total" else queries.bucket(q.grain, day, None)


def bounded(items):
    if len(items) > MAX_ROWS:
        raise HTTPException(413)
    return items


def rows(s, sql, params):
    return s.execute(text(sql), params).mappings()


def check_scope(s, ctx, q, **ids):
    if "movement" not in ctx.capabilities or ctx.release not in (
        "B-small",
        "B-full",
        "B-work",
        "B-chinar",
    ):
        raise HTTPException(422)
    if ctx.currency != "INR" or ctx.timezone != "Asia/Kolkata":
        raise HTTPException(409)
    for name in ("outlet", "ingredient", "supplier", "dish", "event"):
        key = ids.get(name) or getattr(q, name + "_id", None)
        if key:
            table = TABLES[name]
            if not s.scalar(select(table.c.id).where(table.c.id == key)):
                raise HTTPException(404)


def complete(s, ctx, start, end, outlet_id=None):
    first, last = map(date.fromisoformat, ctx.coverage)
    if not first <= start < end <= last + DAY:
        return False
    if (end - start) > timedelta(days=1100):
        return False
    q = Overview(start=start, end=end, outlet_id=outlet_id)
    return len(queries.coverage(s, q)) == (end - start).days


def envelope(ctx, q, request_id, start, end, items, *warnings, as_of=None):
    return dict(
        context=ctx,
        filters=q,
        request_id=request_id,
        start=start,
        end=end,
        as_of=as_of or end - DAY,
        coverage="complete" if items else "empty",
        items=bounded(items),
        warnings=[
            (
                "WRITABLE_SIMULATION"
                if ctx.release in ("B-work", "B-chinar")
                else "SIMULATED_HISTORICAL"
            ),
            *warnings,
        ],
    )


def bucket_days(q, key):
    if q.grain == "total":
        return (q.end - q.start).days
    last = key + dict(day=1, week=7, month=32)[q.grain] * DAY
    return (min(q.end, floor(last, q.grain)) - max(q.start, key)).days
