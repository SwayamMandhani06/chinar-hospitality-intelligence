"""Calendar calculations on local dates, with exclusive upper bounds."""

from calendar import monthrange
from datetime import date, timedelta

DAY = timedelta(days=1)


def shift(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def floor(day, grain):
    if grain == "day":
        return day
    if grain == "week":
        return day - DAY * day.weekday()
    step = {"month": 1, "quarter": 3, "year": 12}[grain]
    return day.replace(day=1, month=day.month - (day.month - 1) % step)


def buckets(q):
    start = q.start
    while start < q.end:
        key = floor(start, q.grain)
        if q.grain in ("day", "week"):
            stop = key + DAY * (7 if q.grain == "week" else 1)
        else:
            stop = shift(key, {"month": 1, "quarter": 3, "year": 12}[q.grain])
        yield key.isoformat(), start, min(stop, q.end)
        start = stop


def previous(q):
    if q.compare in (None, "previous"):
        return q.start - (q.end - q.start), q.start
    delta = -1 if q.compare == "month" else -12
    first = shift(q.start, delta)
    if q.start.day == q.end.day == 1 and shift(q.end, delta) <= q.start:
        return first, shift(q.end, delta)
    # Partial windows must map to the same dates, without clamping or overlaps.
    last = shift(q.end - DAY, delta)
    if (
        first.day != q.start.day
        or last.day != (q.end - DAY).day
        or last - first != q.end - DAY - q.start
        or last >= q.start
    ):
        return None
    return first, last + DAY
