"""One explicit calendar. No target imputation or implicit date compression."""

from datetime import date, timedelta
from decimal import Decimal
from statistics import correlation, mean, median, pstdev
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ..analytics.schemas import Key, Snapshot

DAY = timedelta(days=1)


class Scope(Snapshot):
    target: Literal["demand", "revenue"] = "demand"
    grain: Literal["day", "week"] = "day"
    outlet_id: Key
    dish_id: Key | None = None
    segment: Literal["restaurant", "catering"] | None = None

    @property
    def key(self):
        return "/".join(
            str(v or "all")
            for v in (self.target, self.grain, self.outlet_id, self.dish_id, self.segment)
        )

    @property
    def horizon(self):
        return 7 if self.grain == "day" else 4


class History(Scope):
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def bounds(self):
        if self.start and self.end and self.start >= self.end:
            raise ValueError("Invalid range")
        return self


class Point(BaseModel):
    day: date
    value: Decimal | None = Field(ge=0)
    state: Literal["observed", "closed", "missing"]
    constrained: bool | None = None


class Unavailable(ValueError):
    """Only constant, non-sensitive reason codes."""


def calendar(start, end, records, weekly):
    lookup = {}
    for p in records:
        if (
            p.day in lookup
            or not start <= p.day <= end
            or (p.state == "missing") != (p.value is None)
            or (p.state == "closed" and p.value != 0)
        ):
            raise Unavailable("INVALID_CALENDAR")
        lookup[p.day] = p
    days = [
        lookup.get(d) or Point(day=d, state="missing", value=None)
        for d in (start + i * DAY for i in range((end - start).days + 1))
    ]
    if not weekly:
        return days
    weeks = []
    for i in range((-start.weekday()) % 7, len(days) - 6, 7):
        block = days[i : i + 7]
        missing = any(p.value is None for p in block)
        flags = [p.constrained for p in block]
        weeks.append(
            Point(
                day=block[-1].day,
                value=None if missing else sum(p.value for p in block),
                state="missing"
                if missing
                else "closed"
                if all(p.state == "closed" for p in block)
                else "observed",
                constrained=True if any(flags) else None if None in flags else False,
            )
        )
    return weeks


def profile(points, grain):
    pairs = [(i, float(p.value)) for i, p in enumerate(points) if p.value is not None]
    ys = [v for _, v in pairs]
    out = dict(
        periods=len(points),
        observed=len(ys),
        missing=[str(p.day) for p in points if p.value is None],
        zeros=ys.count(0),
        closed=sum(p.state == "closed" for p in points),
        flagged=sum(p.constrained is True for p in points),
    )
    if not ys:
        return out
    avg = mean(ys)
    center = mean(i for i, _ in pairs)
    denom = sum((i - center) ** 2 for i, _ in pairs)
    vals = dict(pairs)
    ac = {}
    for lag in [1, 7, 28, 365] if grain == "day" else [1, 4, 13, 52]:
        samples = [(v, vals[i - lag]) for i, v in pairs if i - lag in vals]
        if len(samples) >= max(3, lag):
            a, b = zip(*samples, strict=True)
            ac[str(lag)] = correlation(a, b) if pstdev(a) and pstdev(b) else None
    sd = pstdev(ys)
    out.update(
        mean=avg,
        median=median(ys),
        sd=sd,
        zero_share=ys.count(0) / len(ys),
        slope=sum((i - center) * (v - avg) for i, v in pairs) / denom if denom else None,
        autocorrelation=ac,
        extreme_count=sum(abs(v - avg) > 3 * sd for v in ys),
    )
    for name, flag in (("flagged_mean", True), ("unflagged_mean", False)):
        group = [v for i, v in pairs if points[i].constrained is flag]
        out[name] = mean(group) if group else None
    return out
