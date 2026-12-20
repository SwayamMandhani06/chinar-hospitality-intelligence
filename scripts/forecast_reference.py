"""Independent source controls. Never scores the held-out block."""

import csv
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from statistics import mean

from scripts.hospitality.profile import DATES, DAYS, PRODUCTS

from app.etl.source import release


def audit(name):
    if name == "DEMAND_DATE":
        return "local date"
    if name in PRODUCTS:
        return "target only"
    if not name:
        return "index"
    if name.startswith(("WIND", "BEWOELKUNG", "NIEDERSCHLAG", "SONNE", "LUFTTEMPERATUR")):
        return "weather"
    if name.startswith("TOTAL"):
        return "target aggregates"
    if name.startswith("ISOUTLIER"):
        return "realized outlier"
    if name == "ISHOLIDAY":
        return "unverified holiday"
    if name in DAYS or name.startswith(("MONTH_", "YEAR_")) or name == "WEEKEND":
        return "calendar flags"
    if any(name.startswith(p + "_") for p in PRODUCTS):
        return "precomputed demand"
    raise ValueError("Unknown A2 input")


def source_rows():
    src = release("A2")
    src.verify()
    data = {}
    with (src.root / "data_preprocessed.csv").open(encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, delimiter=";")
        print(
            "A2",
            src.scope,
            len(reader.fieldnames),
            Counter(map(audit, reader.fieldnames)),
        )
        for row in reader:
            d = datetime.strptime(row["DEMAND_DATE"], DATES["DEMAND_DATE"]).date()
            assert d not in data
            values = {k: int(row[k]) for k in PRODUCTS}
            data[d] = values | {"site": sum(values.values())}
    return data


def aligned(data, key, width):
    first, last = min(data), max(data)
    if width == 7:
        first += timedelta(days=(-first.weekday()) % 7)
    values = []
    dates = []
    while first + timedelta(days=width - 1) <= last:
        days = [first + timedelta(days=i) for i in range(width)]
        values.append(sum(data[d][key] for d in days) if all(d in data for d in days) else None)
        dates.append(days[-1])
        first += timedelta(days=width)
    return values, dates


def reference(values, h):
    errors = [[] for _ in range(6)]
    for cut in range(len(values) - 4 * h, len(values) - h, h):
        train = [v for v in values[:cut] if v is not None]
        recent = values[cut - h : cut]
        levels = [train[0]] * 2
        for v in train[1:]:
            levels = [(4 * levels[0] + v) / 5, (2 * levels[1] + 3 * v) / 5]
        for j, y in enumerate(values[cut : cut + h]):
            preds = [train[-1], recent[j], mean(train), mean(recent), *levels]
            for cells, p in zip(errors, preds, strict=True):
                cells.append(abs(y - p))
    return [mean(e) for e in errors]


def simulated_totals(code):
    """Independently extend completed tickets in integer paise and physical portions."""
    src = release(code)
    src.verify()

    def read(table):
        with (src.root / (table + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)

    orders = {
        r["id"]: (int(r["outlet"]), r["at"][:10])
        for r in read("orders")
        if r["status"] == "completed"
    }
    credits = Counter()
    dates = {}
    for r in read("refund"):
        if r["status"] == "posted":
            credits[r["line"]] += int(r["amount"])
            assert dates.setdefault(r["line"], r["posted"][:10]) == r["posted"][:10]
    counts, net = Counter(), Counter()
    for r in read("line"):
        if r["orders"] not in orders:
            continue
        key = orders[r["orders"]]
        qty = int(r["qty"])
        bill = qty * int(r["price"]) - int(r["discount"])
        credit = credits[r["id"]]
        assert 0 <= credit <= bill and dates.get(r["id"], key[1]) == key[1]
        counts[key] += qty
        net[key] += bill - credit
    return counts, {k: Decimal(v) / 100 for k, v in net.items()}


def main():
    data = source_rows()
    from app.forecast.evaluation import compare, split
    from app.forecast.models import BASE
    from app.forecast.series import Point, Scope, profile

    for width, grain, h in [(1, "day", 7), (7, "week", 4)]:
        for key in [*PRODUCTS, "site"]:
            values, dates = aligned(data, key, width)
            points = [
                Point(day=d, value=v, state="observed" if v is not None else "missing")
                for d, v in zip(dates, values, strict=True)
            ]
            q = Scope(outlet_id=1, grain=grain)
            cuts, _ = split(points, q)
            scores = compare(points, q, cuts[:-1], BASE)
            oracle = reference(values, h)
            assert all(
                abs(scores[name]["scores"]["mae"] - v) < 1e-9
                for name, v in zip(BASE, oracle[:4], strict=True)
            )
            stats = profile(points[: cuts[0]], grain)
            print(
                grain,
                key,
                len(values),
                values.count(None),
                values.count(0),
                *[round(v, 3) for v in oracle],
                "initial",
                round(stats["mean"], 2),
                stats["median"],
                round(stats["sd"], 2),
                round(stats["autocorrelation"][str(h)], 3),
            )
            if key == "site":
                print("origins", *[dates[i - 1] for i in cuts], "last", dates[-1], stats)


if __name__ == "__main__":
    main()
