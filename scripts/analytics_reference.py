"""Verification only. Independently extend verified B CSV prices, servings and lot losses."""

import csv
from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction


def reference(src):
    src.verify()

    def records(name):
        with (src.root / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.DictReader(stream)

    output = defaultdict(Counter)

    def scopes(outlet, day):
        return ("total", "outlet/" + outlet, "day/" + day[:10], "month/" + day[:7])

    tickets = {}
    for r in records("orders"):
        keys = scopes(r["outlet"], r["at"]) + (
            "segment/" + ("catering" if r["event"] else "restaurant"),
        )
        if r["status"] != "completed":
            for k in keys:
                output[k]["cancelled"] += 1
            continue
        tickets[r["id"]] = keys
        for k in keys:
            output[k]["orders"] += 1
            output[k]["header"] += int(r["amount_due"]) - int(r["tax"])
    categories = {r["id"]: r["category"] for r in records("dish")}
    refunds = Counter()
    for r in records("refund"):
        if r["status"] == "posted":
            refunds[r["line"]] += int(r["amount"])
    lines = {}
    for r in records("line"):
        keys = tickets[r["orders"]] + ("dish/" + r["dish"], "category/" + categories[r["dish"]])
        lines[r["id"]] = keys
        for k in keys:
            c = output[k]
            c["gross"] += int(r["qty"]) * int(r["price"])
            c["discount"] += int(r["discount"])
            c["refund"] += refunds[r["id"]]
            c["qty"] += int(r["qty"])
    batches = {r["id"]: (int(r["cost"]), int(r["prepared"]), r["outlet"]) for r in records("batch")}
    for r in records("serving"):
        cost, yield_qty, _ = batches[r["batch"]]
        value = Fraction(int(r["qty"]) * cost, yield_qty)
        for k in lines[r["line"]]:
            output[k]["served"] += value
    for r in records("expense"):
        for k in scopes(r["outlet"], r["day"]):
            output[k]["expenses"] += int(r["amount"])
    outlets = {r["id"]: r["outlet"] for r in records("policy")}
    lots = {r["id"]: (outlets[r["policy"]], int(r["cost"])) for r in records("lot")}
    raw = {}
    for r in records("movement"):
        if r["kind"] in ("raw", "adjustment"):
            outlet, price = lots[r["lot"]]
            amount = -int(r["signed"]) * price
            if r["kind"] == "raw":
                raw[r["id"]] = (outlet, amount)
            else:
                for k in scopes(outlet, r["at"]):
                    output[k]["shrinkage"] += amount
    for r in records("waste"):
        if r["movement"]:
            outlet, loss = raw.pop(r["movement"])
        else:
            cost, yield_qty, outlet = batches[r["batch"]]
            loss = Fraction(cost * int(r["qty"]), yield_qty)
        for k in scopes(outlet, r["at"]):
            output[k]["loss"] += loss
    assert not raw
    return output


def expected(c, *, tickets=True, operating=True):
    gross = Fraction(c["gross"], 100)
    net = gross - Fraction(c["discount"] + c["refund"], 100)
    food = Fraction(c["served"], 100000)
    gp = net - food
    result = {
        "K01": gross,
        "K02": net,
        "K03": net,
        "K07": food,
        "K08": gp,
        "K09": 100 * gp / net if net else None,
        "K11": 100 * food / net if net else None,
        "K29": c["qty"],
        "K30.discount": Fraction(c["discount"], 100),
        "K30.refund": Fraction(c["refund"], 100),
    }
    if tickets:
        assert c["gross"] - c["discount"] == c["header"]
        result.update(
            {
                "K04": c["orders"],
                "K05": net / c["orders"] if c["orders"] else None,
                "K30.cancelled": c["cancelled"],
            }
        )
    if operating:
        op = net - Fraction(c["served"] + c["loss"] + c["shrinkage"] + 1000 * c["expenses"], 100000)
        result.update(
            {
                "K10": op,
                "K33": Fraction(c["expenses"], 100),
                "K13": Fraction(c["loss"], 100000),
                "shrinkage": Fraction(c["shrinkage"], 100000),
                "operating_margin_pct": 100 * op / net if net else None,
            }
        )
    return result


def check(period, control, **options):
    values = {m["id"]: m["value"] for m in period["measures"]}
    for name, number in expected(control, **options).items():
        value = values[name]
        if number is None:
            assert value is None, (name, value)
        else:
            assert isinstance(value, str), (name, value, period["key"])
            assert Fraction(Decimal(value)) == round(Fraction(number), 6), (name, value, number)
    return values
