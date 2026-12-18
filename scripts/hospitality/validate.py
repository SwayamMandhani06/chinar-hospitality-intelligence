"""Independent replay of the scenario contract, including one batch per fulfilled line."""

import argparse
import csv
import json
from collections import Counter, defaultdict, namedtuple
from datetime import date, datetime, timedelta
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from .files import ROOT, digest, inventory, save
from .schema import TABLES, Config, metadata


class Invalid(ValueError):
    pass


def require(condition, rule):
    if not condition:
        raise Invalid(rule)


@lru_cache(16384)
def timestamp(value):
    try:
        t = datetime.fromisoformat(value)
        require(t.isoformat(timespec="minutes") == value, "timestamp format")
        return t
    except ValueError as err:
        raise Invalid("invalid timestamp") from err


@lru_cache(8192)
def calendar(value):
    try:
        d = date.fromisoformat(value)
        require(d.isoformat() == value, "date format")
        return d
    except ValueError as err:
        raise Invalid("invalid date") from err


def columns(table):
    for spec in TABLES[table].split():
        name, _, kind = spec.partition(":")
        yield name.rstrip("?"), name.endswith("?"), kind


def convert(value, optional, kind, limits):
    if not value:
        require(optional, "missing required field")
        return None
    if kind == "text":
        require(value[0].isalnum() and value.isprintable(), "unsafe text")
        return value
    if kind == "date":
        return calendar(value)
    if kind == "time":
        return timestamp(value)
    if "|" in kind or kind in ("posted", "shrinkage"):
        require(value in kind.split("|"), "category")
        return value
    try:
        n = int(value)
    except ValueError as err:
        raise Invalid("integer type") from err
    require(str(n) == value, "integer format")
    if kind.startswith("@"):
        require(1 <= n <= limits[kind[1:]], "foreign key")
    elif kind == "int":
        require(n != 0, "signed quantity")
    else:
        require(n >= 0 if kind == "zero" else n > 0, "quantity or price")
    return n


class Reader:
    def __init__(self, path, meta):
        self.path = path
        self.scope = meta["dataset_id"]
        self.files = meta["files"]
        self.limits = {t: self.files[t + ".csv"]["rows"] for t in TABLES}
        self.mismatches = []
        self.done = set()
        self.position = None
        self.start, self.end = map(calendar, meta["date_coverage"])

    def rows(self, table):
        spec = list(columns(table))
        names = [k for k, _, _ in spec]
        record = namedtuple(table, ["id", *names])
        path = self.path / (table + ".csv")
        count = 0
        with path.open(encoding="utf8", newline="") as f:
            rows = csv.reader(f, strict=True)
            require(next(rows, None) == ["dataset_id", "id", *names], table + " header")
            for count, row in enumerate(rows, 1):
                self.position = (table, count)
                require(len(row) == len(names) + 2, "field count")
                require(row[0] == self.scope, "dataset isolation")
                require(row[1] == str(count), "primary key")
                values = []
                for v, (field, nullable, kind) in zip(row[2:], spec, strict=True):
                    item = convert(v, nullable, kind, self.limits)
                    if kind in ("date", "time"):
                        day = item if kind == "date" else item.date()
                        if field != "expiry":
                            require(self.start <= day <= self.end, "date coverage")
                    values.append(item)
                yield record(count, *values)
        if inventory(path, count) != self.files[path.name]:
            self.mismatches.append(table)
        self.done.add(table)
        self.position = None

    def index(self, t):
        return {r.id: r for r in self.rows(t)}


def unique(rows, key):
    result = {}
    for r in rows:
        k = key(r)
        require(k not in result, "duplicate business key")
        result[k] = r
    return result


def masters(db, cfg):
    n, customers, suppliers, _ = cfg.scale
    for t, size in [
        ("outlet", n),
        ("customer", customers),
        ("supplier", suppliers),
        ("category", 8),
    ]:
        require(len(unique(db.rows(t), lambda r: r[1])) == size, "master coverage")
    units = db.index("unit")
    require([r.symbol for r in units.values()] == ["g", "mL"], "base units")
    dishes = db.index("dish")
    ingredients = db.index("ingredient")
    recipes = db.index("recipe")
    require(len(ingredients) == 104 and len(dishes) == len(recipes) == 64, "menu coverage")
    require(len({r.dish for r in recipes.values()}) == len(dishes), "recipe versions")
    parts = defaultdict(dict)
    for p in db.rows("part"):
        require(p.unit == ingredients[p.ingredient].unit, "recipe unit")
        require(p.ingredient not in parts[p.recipe], "duplicate recipe input")
        parts[p.recipe][p.ingredient] = p.qty
    require(set(parts) == recipes.keys(), "recipe inputs")
    policies = db.index("policy")
    require(
        len(unique(policies.values(), lambda p: (p.outlet, p.ingredient))) == n * len(ingredients),
        "policy coverage",
    )
    return dishes, ingredients, recipes, parts, policies


def bookings(db, recipes, parts, dishes):
    events = db.index("event")
    by_dish = {r.dish: r for r in recipes.values()}
    plans = defaultdict(dict)
    held = {}
    quotes = Counter()
    for m in db.rows("event_menu"):
        e = events[m.event]
        require(m.dish not in plans[e.id] and m.portions == e.expected, "booking menu")
        plans[e.id][m.dish] = m.portions
        quotes[e.id] += m.portions * (
            dishes[m.dish].unit_price + 500 * ((e.booked - db.start).days // 365)
        )
        recipe = by_dish[m.dish]
        for i, q in parts[recipe.id].items():
            key = e.id, i
            held[key] = held.get(key, 0) + Fraction(q * m.portions, recipe.yield_qty)
    for e in events.values():
        require(e.booked < e.decided < e.service, "booking dates")
        require((e.status == "delivered") == bool(e.actual), "attendance")
        require(len(plans[e.id]) == 4 and quotes[e.id] == e.quote, "booking quote")
    for r in db.rows("reservation"):
        require(held.pop((r.event, r.ingredient), None) == r.qty, "reservation quantity")
        require(
            (r.status == "released") == (events[r.event].status == "cancelled"), "reservation state"
        )
    require(not held, "missing reservation")
    return events, plans


def operations(db, events):
    coverage = unique(db.rows("coverage"), lambda r: (r.outlet, r.day))
    require(len(coverage) == db.limits["outlet"] * ((db.end - db.start).days + 1), "daily coverage")
    for r in db.rows("rejected"):
        require(coverage[r.outlet, r.at.date()].state == "complete", "closed demand")
    costs = set()
    for x in db.rows("expense"):
        if x.event:
            e = events[x.event]
            require(
                x.kind == "transport"
                and (x.outlet, x.day) == (e.outlet, e.service)
                and e.status == "delivered",
                "direct expense",
            )
        else:
            require(x.kind != "transport", "expense category")
        key = x.outlet, x.day, x.kind, x.event
        require(key not in costs, "duplicate expense")
        costs.add(key)
    expected = {
        (o, d, k, None)
        for (o, d), c in coverage.items()
        for k in (["rent", "labour", "utilities"] if c.state == "complete" else ["rent"])
    }
    expected.update(
        (e.outlet, e.service, "transport", e.id) for e in events.values() if e.status == "delivered"
    )
    require(expected == costs, "expense coverage")
    return coverage


def sales(db, events, plans, coverage, dishes, summary):
    orders = db.index("orders")
    billed = set()
    for o in orders.values():
        require(coverage[o.outlet, o.at.date()].state == "complete", "closed sale")
        require(bool(o.event) == (o.channel == "catering"), "segment")
        if o.event:
            e = events[o.event]
            require(o.event not in billed, "duplicate catering revenue")
            require(
                e.status == "delivered"
                and o.status == "completed"
                and (e.outlet, e.service, e.customer) == (o.outlet, o.at.date(), o.customer),
                "event sale",
            )
            billed.add(o.event)
    require(billed == {e.id for e in events.values() if e.status == "delivered"}, "unbilled event")
    lines = db.index("line")
    totals = defaultdict(Counter)
    served = defaultdict(set)
    for x in lines.values():
        o = orders[x.orders]
        require(o.status == "completed", "cancelled sale")
        price = dishes[x.dish].unit_price + 500 * ((o.at.date() - db.start).days // 365)
        require(x.price == price and x.gross == x.price * x.qty, "line price")
        require(
            x.discount * 100 in {0, 5 * x.gross, 10 * x.gross}
            and x.discount * o.gross == o.discount * x.gross,
            "discount allocation",
        )
        require(x.tax == ((x.gross - x.discount) * 5 + 50) // 100, "tax")
        totals[o.id].update(gross=x.gross, discount=x.discount, tax=x.tax)
        if o.event:
            require(
                x.qty == events[o.event].actual and x.dish not in served[o.event], "event portions"
            )
            served[o.event].add(x.dish)
    for key in billed:
        require(served[key] == plans[key].keys(), "catering menu")
    for o in orders.values():
        t = totals[o.id]
        require((o.status == "completed") == bool(t), "order status")
        require(
            (o.gross, o.discount, o.tax) == (t["gross"], t["discount"], t["tax"])
            and o.amount_due == o.gross - o.discount + o.tax,
            "financial reconciliation",
        )
        summary.update(t)
    credits = Counter()
    for r in db.rows("refund"):
        x = lines[r.line]
        require(r.posted >= orders[x.orders].at, "refund date")
        credits[r.line] += r.amount
        require(credits[r.line] <= x.gross - x.discount, "refund cap")
    summary.update(
        refunds=credits.total(),
        delivered=len(billed),
        cancelled_events=len(events) - len(billed),
        completed=len(totals) - sum(not t for t in totals.values()),
    )
    return orders, lines


def production(db, orders, lines, recipes, summary):
    batches = db.index("batch")
    remaining = {b.id: b.prepared for b in batches.values()}
    allocated = set()
    discarded = Fraction(0)
    served = Fraction(0)
    for s in db.rows("serving"):
        b = batches[s.batch]
        x = lines[s.line]
        o = orders[x.orders]
        recipe = recipes[b.recipe]
        require(s.id == s.batch == s.line and s.line not in allocated, "duplicate fulfilment")
        allocated.add(s.line)
        require(
            (b.outlet, b.event, b.at, recipe.dish) == (o.outlet, o.event, o.at, x.dish)
            and recipe.valid_from <= b.at.date(),
            "batch lineage",
        )
        require(s.qty == x.qty and s.qty <= b.prepared, "serving quantity")
        remaining[b.id] -= s.qty
        served += Fraction(b.cost * s.qty, b.prepared)
    require(allocated == lines.keys() == batches.keys(), "unserved lines")
    raw = {}
    for w in db.rows("waste"):
        require(bool(w.movement) != bool(w.batch), "waste source")
        if w.batch:
            b = batches[w.batch]
            require(
                w.at == b.at and w.unit == "portion" and w.reason == "surplus", "prepared waste"
            )
            remaining[b.id] -= w.qty
            require(
                w.cost_numerator * b.prepared == w.qty * b.cost * w.cost_denominator,
                "prepared cost",
            )
            discarded += Fraction(w.cost_numerator, w.cost_denominator)
            summary.update(discarded=w.qty)
        else:
            require(w.movement not in raw and w.reason != "surplus", "duplicate raw waste")
            raw[w.movement] = w
    require(not any(remaining.values()), "batch conservation")
    summary["served_millipaise_exact"] = str(served)
    require(served + discarded == sum(b.cost for b in batches.values()), "cost conservation")
    summary["discard_millipaise_exact"] = str(discarded)
    return batches, raw


def receiving(db, policies):
    purchases = db.index("purchase")
    lots = db.index("lot")
    openings = set()
    for lot in lots.values():
        p = policies[lot.policy]
        require(lot.expiry > lot.received.date(), "expiry")
        if lot.purchase:
            po = purchases.pop(lot.purchase, None)
            require(
                po
                and po.policy == lot.policy
                and po.due == po.ordered + timedelta(days=p.lead_days)
                and po.due == lot.received.date(),
                "purchase chronology",
            )
            require(
                (po.cost, po.qty) == (lot.cost, lot.qty) and po.qty % p.pack == 0, "receipt terms"
            )
        else:
            require(
                lot.policy not in openings and lot.received.date() == db.start, "duplicate opening"
            )
            openings.add(lot.policy)
    require(openings == policies.keys() and not purchases, "receipt completeness")
    return lots


def ledger(db, policies, ingredients, batches, raw, recipes, parts, summary):
    lots = receiving(db, policies)
    adjusts = unique(db.rows("adjustment"), lambda a: a.movement)
    balance = {}
    last = {}
    next_batch = 1
    issued = {}
    cost = 0
    split = set()
    for m in db.rows("movement"):
        lot = lots[m.lot]
        p = policies[lot.policy]
        require(
            last.get(p.outlet, lot.received) <= m.at and lot.received <= m.at, "ledger chronology"
        )
        last[p.outlet] = m.at
        require((m.kind == "issue") == bool(m.batch), "issue reference")
        if m.kind in ("opening", "receipt"):
            require(
                m.lot not in balance
                and (m.kind == "receipt") == bool(lot.purchase)
                and m.signed == lot.qty
                and m.at == lot.received,
                "duplicate or invalid inflow",
            )
            balance[m.lot] = 0
        else:
            require(m.signed < 0 and m.lot in balance, "outflow sign or missing inflow")
        balance[m.lot] += m.signed
        require(balance[m.lot] >= 0, "negative stock")
        expired = m.at.date() >= lot.expiry
        require(not expired or m.kind == "raw", "expired stock used")
        summary[m.kind] += 1
        summary[m.kind + "_value"] += abs(m.signed) * lot.cost
        if m.kind == "issue":
            b = batches[m.batch]
            require(not issued or b.id <= next_batch, "incomplete recipe issue")
            require(b.id == next_batch and m.lot not in split, "duplicate or unordered issue")
            split.add(m.lot)
            require((b.outlet, b.at) == (p.outlet, m.at), "issue lineage")
            if not issued:
                issued = {i: q * b.prepared for i, q in parts[b.recipe].items()}
            require(p.ingredient in issued, "unexpected ingredient")
            issued[p.ingredient] += m.signed * recipes[b.recipe].yield_qty
            require(issued[p.ingredient] >= 0, "excess issue")
            if issued[p.ingredient] == 0:
                del issued[p.ingredient]
            cost -= m.signed * lot.cost
            if not issued:
                require(cost == b.cost, "batch valuation")
                cost = 0
                split.clear()
                next_batch += 1
        elif m.kind == "raw":
            waste = raw.pop(m.id, None)
            require(
                waste
                and waste.at == m.at
                and waste.qty == -m.signed
                and waste.cost_numerator == waste.qty * lot.cost * waste.cost_denominator
                and (waste.reason == "expired") == expired
                and waste.unit == ("g" if ingredients[p.ingredient].unit == 1 else "mL"),
                "raw loss",
            )
        elif m.kind == "adjustment":
            require(adjusts.pop(m.id, None), "unexplained adjustment")
    require(not raw and not adjusts and next_batch == len(batches) + 1, "unmatched posting")
    require(lots.keys() == balance.keys(), "unposted lot")
    closing = Counter()
    for key, qty in balance.items():
        lot = lots[key]
        require(not qty or lot.expiry > db.end, "expired closing")
        closing[lot.policy] += qty
        summary["closing_value"] += qty * lot.cost
    for row in db.rows("closing"):
        require(closing.pop(row.policy, None) == row.qty, "closing balance")
    require(not closing, "missing closing balance")
    require(
        summary["opening_value"]
        + summary["receipt_value"]
        - summary["issue_value"]
        - summary["raw_value"]
        - summary["adjustment_value"]
        == summary["closing_value"],
        "stock value",
    )


def validate(path):
    db = None
    report = {"critical": [], "warnings": [], "totals": Counter()}
    try:
        meta = json.loads((path / "manifest.json").read_text(encoding="utf8"))
        cfg = Config(**meta["config"])
        require(
            all(meta[k] == v for k, v in metadata(cfg).items())
            and meta["requirements_sha256"] == digest(ROOT / "backend" / "requirements.txt")
            and datetime.fromisoformat(meta["generated_at"]).tzinfo,
            "provenance",
        )
        require(
            set(meta["files"])
            == {t + ".csv" for t in TABLES}
            == {p.name for p in path.glob("*.csv")},
            "file inventory",
        )
        db = Reader(path, meta)
        report.update(rows=db.limits)
        for field in (
            "dataset_id",
            "name",
            "version",
            "revision",
            "source_type",
            "currency",
            "units",
        ):
            report[field] = meta[field]
        summary = report["totals"]
        dishes, ingredients, recipes, parts, policies = masters(db, cfg)
        events, plans = bookings(db, recipes, parts, dishes)
        coverage = operations(db, events)
        orders, lines = sales(db, events, plans, coverage, dishes, summary)
        batches, raw = production(db, orders, lines, recipes, summary)
        ledger(db, policies, ingredients, batches, raw, recipes, parts, summary)
        require(db.done == TABLES.keys() and not db.mismatches, "manifest count, size or SHA-256")
        if db.limits["rejected"]:
            report["warnings"].append("Rejected requests limit demand coverage")
        if not events:
            report["warnings"].append("No events in this window")
    except (OSError, KeyError, TypeError, ValueError, OverflowError, csv.Error) as exc:
        report["totals"].clear()
        reason = str(exc) if isinstance(exc, Invalid) else "unreadable or malformed input"
        report["critical"].append(dict(rule=reason, position=db.position if db else None))
    report["ok"] = not report["critical"]
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = validate(args.directory)
    if args.report:
        save(args.report, report)
    print("PASS" if report["ok"] else "FAIL", report.get("dataset_id", "unverified"))
    print("Critical", report["critical"], "Warnings", report["warnings"])
    if report["ok"]:
        print("Reconciled", dict(report["totals"]))
    return int(not report["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
