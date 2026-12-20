"""Independent simulated CSV controls. Never serve or persist source-derived assignments."""

import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from scripts.hospitality.files import digest

from app.etl.source import release


def controls(end):
    src = release("B-full")

    def rows(name):
        path = src.root / (name + ".csv")
        assert digest(path) == src.meta["files"][path.name]["sha256"]
        with path.open(encoding="utf8", newline="") as f:
            yield from csv.DictReader(f)

    start = end - timedelta(days=180)
    registry = sum(1 for _ in rows("customer"))
    credits = Counter()
    for r in rows("refund"):
        if r["status"] == "posted" and r["posted"][:10] < end.isoformat():
            credits[r["line"]] += int(r["amount"])
    amounts = Counter()
    for r in rows("line"):
        amounts[r["orders"]] += max(0, int(r["gross"]) - int(r["discount"]) - credits[r["id"]])
    dates = defaultdict(list)
    money = Counter()
    anon = anonymous = 0
    first = {}
    for r in rows("orders"):
        day = date.fromisoformat(r["at"][:10])
        if r["status"] != "completed" or day >= end:
            continue
        customer = int(r["customer"] or 0)
        if customer:
            first[customer] = min(day, first.get(customer, day))
        if day < start:
            continue
        amount = amounts[r["id"]]
        if customer:
            dates[customer].append(day)
            money[customer] += amount
        else:
            anon += 1
            anonymous += amount
    features = {i: ((end - max(d)).days, len(d), Decimal(money[i]) / 100) for i, d in dates.items()}
    counts = Counter(d.replace(day=1).isoformat() for d in first.values())
    cells = Counter(
        (first[i].replace(day=1).isoformat(), month)
        for i, days in dates.items()
        for month in {d.replace(day=1).isoformat() for d in days}
    )
    values = sorted(money.values(), reverse=True)
    return (
        features,
        dict(
            registered=registry,
            active=len(dates),
            anonymous_orders=anon,
            identified_orders=sum(map(len, dates.values())),
            anonymous_revenue=Decimal(anonymous) / 100,
            identified_revenue=Decimal(sum(values)) / 100,
            new=sum(first[i] >= start for i in dates),
            repeat=sum(len(d) > 1 for d in dates.values()),
            median_spend=Decimal(str(median(values))) / 100,
            top_revenue=Decimal(sum(values[: (len(values) + 4) // 5])) / 100,
        ),
        counts,
        cells,
    )
