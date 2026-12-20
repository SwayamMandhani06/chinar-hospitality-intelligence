"""Verification only. Stream pinned CSVs independently of SQL and operational services."""

import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction
from math import ceil

DAY = timedelta(days=1)


def controls(src):
    src.verify()

    def read(name):
        with (src.root / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            yield from csv.DictReader(f)

    first, last = map(date.fromisoformat, src.meta["date_coverage"])
    days = (last - first).days + 1
    calendar = [str(first + n * DAY) for n in range(days)]
    events = {r["id"]: r for r in read("event")}
    delivered = {k: r for k, r in events.items() if r["status"] == "delivered"}
    sample = next(iter(delivered))
    service = delivered[sample]["service"]
    cut = str(date.fromisoformat(service) - DAY)
    units = {r["id"]: r["symbol"] for r in read("unit")}
    ingredients = {int(r["id"]): units[r["unit"]] for r in read("ingredient")}
    policy = {r["id"]: r for r in read("policy")}
    keys = {k: (int(v["outlet"]), int(v["ingredient"])) for k, v in policy.items()}
    policy_by_key_lead = {keys[k]: v["lead_days"] for k, v in policy.items()}
    lots = {r["id"]: (keys[r["policy"]], int(r["cost"]), r["expiry"]) for r in read("lot")}
    orders = {
        r["id"]: (r["policy"], r["ordered"], r["due"], r["qty"], r["cost"])
        for r in read("purchase")
    }
    buying = defaultdict(Counter)
    for r in read("lot"):
        if not r["purchase"]:
            continue
        pid, ordered, due, qty, cost = orders.pop(r["purchase"])
        assert (pid, qty, cost) == (r["policy"], r["qty"], r["cost"])
        received = r["received"][:10]
        group = buying[(*keys[pid], int(policy[pid]["supplier"]))]
        group["orders"] += 1
        group["qty"] += int(qty)
        group["lead"] += (date.fromisoformat(received) - date.fromisoformat(ordered)).days
        group["timely"] += received <= due
        group["cost"] += int(cost) * int(qty)
    assert not orders
    rejected = Counter((int(r["outlet"]), int(r["dish"]), r["reason"]) for r in read("rejected"))
    recipes = {r["id"]: r for r in read("recipe")}
    batches = {
        r["id"]: (
            int(r["cost"]),
            int(r["prepared"]),
            int(r["outlet"]),
            int(recipes[r["recipe"]]["dish"]),
            r["event"],
        )
        for r in read("batch")
    }
    stock = defaultdict(Counter)
    lot_qty = Counter()
    raw = {}
    issued = Counter()
    daily = defaultdict(Counter)
    previous = {}
    for r in read("movement"):
        lot = r["lot"]
        k, price, expiry = lots[lot]
        at, kind, qty, batch = r["at"], r["kind"], int(r["signed"]), r["batch"]
        assert previous.get(lot, "") <= at
        previous[lot] = at
        lot_qty[lot] += qty
        assert lot_qty[lot] >= 0
        day = at[:10]
        c = stock[k]
        c["closing"] += qty
        c["value"] += qty * price
        daily[k][day] += qty * price
        if day <= cut:
            c["historical"] += qty
            if expiry > service:
                c["eligible"] += qty
        if expiry > str(last + int(policy_by_key_lead[k]) * DAY):
            c["through_lead"] += qty
        if kind == "issue":
            event = batches[batch][4]
            assert expiry > day
            issued[batch] -= qty * price
            c["issue_value"] -= qty * price
            c["catering" if event else "restaurant"] -= qty
            if not event and day >= calendar[-28]:
                c["ordinary"] -= qty
        elif kind == "raw":
            c["raw"] -= qty
            raw[r["id"]] = (k, -qty, -qty * price)
        else:
            c[{"opening": "intake", "receipt": "receipts", "adjustment": "adjustments"}[kind]] += (
                qty
            )
    for r in read("closing"):
        k = keys[r["policy"]]
        assert stock[k]["closing"] == int(r["qty"])
    for pid, k in keys.items():
        c = stock[k]
        running = 0
        for d in calendar:
            running += daily[k][d]
            c["integral"] += running
        assert running == c["value"]
        p = policy[pid]
        c["pack"] = int(p["pack"])
        c["safety"] = int(p["safety"])
        c["lead"] = int(p["lead_days"])
        c["threshold"] = Fraction(c["ordinary"] * c["lead"], 28) + c["safety"]
        c["scenario_packs"] = max(
            0, ceil((c["threshold"] + Fraction(c["ordinary"], 28) - c["through_lead"]) / c["pack"])
        )
    tickets = {
        r["id"]: r["event"] for r in read("orders") if r["event"] and r["status"] == "completed"
    }
    bills = Counter(tickets.values())
    assert set(bills) == set(delivered)
    net = Counter()
    event_lines = {}
    for r in read("line"):
        if r["orders"] in tickets:
            event = tickets[r["orders"]]
            event_lines[r["id"]] = event
            net[event] += int(r["price"]) * int(r["qty"]) - int(r["discount"])
    for r in read("refund"):
        if r["status"] == "posted" and r["line"] in event_lines:
            net[event_lines[r["line"]]] -= int(r["amount"])
    expenses = Counter()
    for r in read("expense"):
        if r["event"]:
            expenses[r["event"]] += int(r["amount"])
    portions = Counter()
    served = Counter()
    for r in read("serving"):
        b = r["batch"]
        cost, n, _, _, event = batches[b]
        assert event == event_lines.get(r["line"], "")
        portions[b] += int(r["qty"])
        if event:
            served[event] += Fraction(cost * int(r["qty"]), n)
    waste = defaultdict(Counter)
    discarded = Counter()
    for r in read("waste"):
        qty = int(r["qty"])
        if r["movement"]:
            (outlet, material), lost, cost = raw.pop(r["movement"])
            assert lost == qty and ingredients[material] == r["unit"]
            stage, segment = "raw", None
        else:
            b = r["batch"]
            value, n, outlet, material, event = batches[b]
            cost = Fraction(value * qty, n)
            portions[b] += qty
            if event:
                discarded[event] += cost
            stage, segment = "prepared", "catering" if event else "restaurant"
        assert cost == Fraction(int(r["cost_numerator"]), int(r["cost_denominator"]))
        c = waste[outlet, stage, material, segment, r["reason"], r["unit"]]
        c["cost"] += cost
        c["qty"] += qty
        c["incidents"] += 1
    assert not raw
    for b, (cost, n, *_) in batches.items():
        assert issued[b] == cost and portions[b] == n

    def economics(ids):
        return dict(
            actual_guests=sum(int(delivered[k]["actual"]) for k in ids),
            bills=sum(bills[k] for k in ids),
            revenue=Fraction(sum(net[k] for k in ids), 100),
            expenses=Fraction(sum(expenses[k] for k in ids), 100),
            served_cost=Fraction(sum(served[k] for k in ids), 100000),
            prepared_loss=Fraction(sum(discarded[k] for k in ids), 100000),
        )

    menu = {r["dish"]: int(r["portions"]) for r in read("event_menu") if r["event"] == sample}
    requirements = Counter()
    other = Counter()
    for r in read("part"):
        recipe = recipes[r["recipe"]]
        if recipe["dish"] in menu:
            requirements[int(r["ingredient"])] += Fraction(
                int(r["qty"]) * menu[recipe["dish"]], int(recipe["yield_qty"])
            )
    outlet = int(delivered[sample]["outlet"])
    for r in read("reservation"):
        key = r["event"]
        e = events[key]
        i = int(r["ingredient"])
        if key == sample:
            assert int(r["qty"]) == requirements[i]
        elif int(e["outlet"]) == outlet and e["decided"] <= cut < e["service"] and key in delivered:
            other[i] += int(r["qty"])
    return dict(
        stock=stock,
        days=days,
        units=ingredients,
        cut=cut,
        waste=waste,
        event_count=len(events),
        delivered=len(delivered),
        totals=economics(delivered),
        sample=int(sample),
        detail=economics([sample]),
        outlet=outlet,
        plan=requirements,
        other=other,
        spend=Fraction(sum(v["cost"] for v in buying.values()), 100000),
        buying=buying,
        rejected=rejected,
    )


def preview(src, c):
    print(
        "POs and rejected dish requests",
        sum(v["orders"] for v in c["buying"].values()),
        sum(c["rejected"].values()),
    )
    stock = c["stock"]
    first = next(k for k, v in sorted(stock.items()) if v["scenario_packs"])
    print(
        src.code, "source only", len(stock), "stock keys", first, c["units"][first[1]], stock[first]
    )
    print(
        "closing INR", sum(v["value"] for v in stock.values()) / 100000, "spend", float(c["spend"])
    )
    print(
        "events",
        c["event_count"],
        c["delivered"],
        {k: round(float(v), 6) for k, v in c["totals"].items()},
    )
    i = min(c["plan"])
    print(
        "event",
        c["sample"],
        c["cut"],
        "outlet",
        c["outlet"],
        "ingredient",
        i,
        "need,other",
        c["plan"][i],
        c["other"][i],
        stock[c["outlet"], i],
    )
    for stage in ("raw", "prepared"):
        losses = [v for k, v in c["waste"].items() if k[1] == stage]
        print(
            stage,
            sum(v["incidents"] for v in losses),
            float(sum(v["cost"] for v in losses) / 100000),
        )
