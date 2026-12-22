"""Reproducible 1-year simulation for the Chinar Hospitality writable business workspace.

Covers 2025-12-01 through 2026-11-30 (365 days) using the verified Chinar dine-in
menu items alongside proposed Kashmir-inspired simulated additions. Emits standard
hospitality/1 CSV files and manifest without altering B-small or B-full checksums.
"""

import argparse
import csv
import math
import platform
from collections import Counter, defaultdict, deque
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from itertools import accumulate
from pathlib import Path
from random import Random
from time import perf_counter

from .chinar_menu import OUTLETS, SUPPLIERS, build_catalogue
from .files import DATA, ROOT, digest, fingerprint, inventory, now, save
from .schema import TABLES

DAY = timedelta(days=1)
CHANNELS = ("dine_in", "delivery", "takeaway")
EVENT_KINDS = ("wedding", "office", "birthday", "reception")
VERSION = "1.0"
LABEL = "Chinar Hospitality simulated 1-year business workspace (not private company records)"

CATEGORIES, INGREDIENTS, DISHES = build_catalogue()
COST = {ing["id"]: ing["cost_mp"] for ing in INGREDIENTS.values()}
UNIT = {ing["id"]: ing["unit_symbol"] for ing in INGREDIENTS.values()}
LIFE = {ing["id"]: ing["life_days"] for ing in INGREDIENTS.values()}
PACK = {
    ing_id: max(40, max((d["parts"].get(ing_id, 0) for d in DISHES.values()), default=20) * 6)
    for ing_id in COST
}
POPULARITY_WEIGHTS = [DISHES[i]["popularity"] for i in range(1, len(DISHES) + 1)]


@dataclass(frozen=True)
class ChinarConfig:
    profile: str = "chinar"
    seed: int = 20261220
    start: str = "2025-12-01"
    days: int = 365
    customers: int = 1500
    mean_daily_orders: int = 16

    def __post_init__(self):
        if self.profile != "chinar" or not 1 <= self.days <= 731:
            raise ValueError("Invalid Chinar workspace configuration")
        date.fromisoformat(self.start) + timedelta(days=self.days)


def chinar_metadata(cfg: ChinarConfig):
    folder = Path(__file__).parent
    code = fingerprint(
        {n: digest(folder / n) for n in ("chinar_menu.py", "chinar_simulate.py", "schema.py")}
    )
    spec = dict(config=asdict(cfg), version=VERSION, generator_sha256=code)
    return dict(
        spec,
        dataset_id="B-chinar-" + fingerprint(spec)[:14],
        source_type="simulated",
        name=LABEL,
        revision=1,
        schema_version=1,
        source_url="https://www.chinarhospitality.com/dine-in",
        license="Project demonstration only",
        redistribution="Local generated files excluded from Git",
        currency="INR",
        units="Sales and expenses in paise. Lot, batch and waste costs in milli-paise. "
        "g, mL, portion.",
        timezone="Asia/Kolkata",
        intended="Client-facing hospitality operations, forecasting, and customer intelligence",
        limitations=(
            "Simulated 1-year operational dataset inspired by Chinar Hospitality public menu. "
            "Does not represent private company financial or customer records."
        ),
        date_coverage=[
            cfg.start,
            str(date.fromisoformat(cfg.start) + timedelta(days=cfg.days - 1)),
        ],
    )


def requirements(basket):
    result = Counter()
    for dish_id, qty in basket.items():
        for ing_id, grams in DISHES[dish_id]["parts"].items():
            result[ing_id] += grams * qty
    return result


def dish_price(dish_id, elapsed):
    # Mild mid-year seasonal menu price adjustment (+INR 10 on select mains after 270 days)
    base = DISHES[dish_id]["price_paise"]
    if elapsed >= 270 and dish_id in (1, 7, 8, 11, 12, 13, 21, 23):
        return base + 1000
    return base


class Books:
    def __init__(self, out, scope, stack):
        self.scope = scope
        self.writers = {}
        self.counts = Counter()
        for table, fields in TABLES.items():
            writer = csv.writer(
                stack.enter_context((out / f"{table}.csv").open("x", encoding="utf8", newline="")),
                lineterminator="\n",
            )
            writer.writerow(
                ["dataset_id", "id", *[f.split(":")[0].rstrip("?") for f in fields.split()]]
            )
            self.writers[table] = writer

    def add(self, table, *row):
        self.counts[table] += 1
        key = self.counts[table]
        self.writers[table].writerow((self.scope, key, *row))
        return key


class Kitchen:
    def __init__(self, books, outlet, start, n_suppliers, rng):
        self.books = books
        self.outlet = outlet
        self.rng = rng
        self.pending = defaultdict(list)
        self.history = deque(maxlen=28)
        self.used = Counter()
        self.balance = Counter()
        self.lots = defaultdict(deque)
        self.policy = {}
        self.capacity = 520
        for i, pack in PACK.items():
            lead = 1 + (i % 2)
            self.policy[i] = books.add(
                "policy", outlet, i, 1 + (i % n_suppliers), pack, pack * 2, lead
            )
            self.receive(i, start, pack * 4, COST[i], None)

    def receive(self, i, day, qty, cost, purchase):
        at = f"{day}T06:00"
        expiry = day + DAY * LIFE[i]
        lot = self.books.add("lot", self.policy[i], purchase, at, expiry, qty, cost)
        self.lots[i].append([lot, qty, cost, expiry])
        self.balance[i] += qty
        self.books.add("movement", lot, at, "receipt" if purchase else "opening", qty, None)

    def remove(self, i, qty, at, batch=None, reason=None):
        if qty <= 0 or self.balance[i] < qty:
            raise ValueError("insufficient stock")
        value = 0
        while qty:
            lot = self.lots[i][0]
            take = min(qty, lot[1])
            cost = take * lot[2]
            kind = "issue" if batch else "adjustment" if reason == "shrinkage" else "raw"
            mid = self.books.add("movement", lot[0], at, kind, -take, batch)
            if kind == "raw":
                self.books.add("waste", at, mid, None, take, UNIT[i], reason, cost, 1)
            if kind == "adjustment":
                self.books.add("adjustment", mid, reason)
            value += cost
            self.balance[i] -= take
            qty -= take
            lot[1] -= take
            if not lot[1]:
                self.lots[i].popleft()
        return value

    def morning(self, day):
        for i, orders in list(self.pending.items()):
            remaining = []
            for due_day, qty, cost, purchase in orders:
                if due_day <= day:
                    self.receive(i, day, qty, cost, purchase)
                else:
                    remaining.append((due_day, qty, cost, purchase))
            if remaining:
                self.pending[i] = remaining
            else:
                del self.pending[i]
        for i, lots in self.lots.items():
            while lots and lots[0][3] <= day:
                self.remove(i, lots[0][1], f"{day}T06:05", reason="expired")

    def evening(self, day, elapsed, reserved, final):
        for reason in ("spoilage", "damage", "preparation", "shrinkage"):
            if self.rng.random() < 0.24:
                i = self.rng.choice(list(PACK))
                if self.balance[i] > 0:
                    qty = min(self.balance[i], max(1, self.rng.randint(1, max(2, PACK[i] // 12))))
                    self.remove(i, qty, f"{day}T23:00", reason=reason)
        self.history.append(self.used)
        self.used = Counter()
        if final:
            return
        for i, pack in PACK.items():
            lead = 1 + (i % 2)
            due_day = day + DAY * lead
            if due_day >= date.fromisoformat("2026-12-01"):
                continue
            usable = sum(lot[1] for lot in self.lots[i] if lot[3] > due_day)
            in_transit = sum(qty for _, qty, _, _ in self.pending.get(i, []))
            daily = sum(h[i] for h in self.history) // len(self.history)
            need = reserved[i] + pack * 2 + (lead + 2) * daily - usable - in_transit
            if need > 0:
                qty = ((need + pack - 1) // pack) * pack
                seasonal_drift = round(4 * math.sin(2 * math.pi * elapsed / 365.0))
                cost = max(
                    100,
                    COST[i]
                    * (100 + elapsed // 150 + seasonal_drift + self.rng.randint(-3, 4))
                    // 100,
                )
                po = self.books.add("purchase", self.policy[i], day, due_day, qty, cost)
                self.pending[i].append((due_day, qty, cost, po))

    def serve(self, basket, at, customer, channel, event, rate, elapsed, rng):
        add = self.books.add
        prepared = {d: q + int(rng.random() < 0.032) for d, q in basket.items()}
        if any(q > self.balance[i] for i, q in requirements(prepared).items()):
            prepared = basket
        needs = requirements(prepared)
        reason = None
        if sum(prepared.values()) > self.capacity:
            reason = "capacity"
        if any(q > self.balance[i] for i, q in needs.items()):
            reason = "stockout"
        if reason:
            if event:
                raise ValueError("uncovered booking")
            for d, q in basket.items():
                add("rejected", self.outlet, at, d, q, reason)
            return
        self.capacity -= sum(prepared.values())
        if not event:
            self.used.update(needs)
        gross = sum(q * dish_price(d, elapsed) for d, q in basket.items())
        discount = gross * rate // 100
        tax = sum(
            (q * dish_price(d, elapsed) * (100 - rate) * 5 + 5000) // 10000
            for d, q in basket.items()
        )
        order = add(
            "orders",
            self.outlet,
            at,
            customer,
            event,
            channel,
            "completed",
            gross,
            discount,
            tax,
            gross - discount + tax,
        )
        for d, q in basket.items():
            unit = dish_price(d, elapsed)
            net = unit * q * (100 - rate) // 100
            line = add("line", order, d, q, unit, unit * q, unit * q - net, (net * 5 + 50) // 100)
            batch = self.books.counts["batch"] + 1
            cost = sum(
                self.remove(i, n * prepared[d], at, batch)
                for i, n in DISHES[d]["parts"].items()
            )
            add("batch", d, self.outlet, at, event, prepared[d], cost)
            add("serving", batch, line, q)
            if prepared[d] > q:
                add("waste", at, None, batch, 1, "portion", "surplus", cost, prepared[d])
            if not event and rng.random() < 0.015:
                add("refund", line, f"{at[:10]}T23:30", rng.choice([net, net // 2]), "posted")


def operating(day):
    return (day.month, day.day) != (5, 1)


def seasonal_factor(day):
    # Winter + wedding season (Dec-Feb, Oct-Nov) stronger; monsoon (Jul-Aug) softer
    m = day.month
    monthly = {
        12: 1.24,
        1: 1.20,
        2: 1.16,
        3: 1.06,
        4: 1.02,
        5: 0.96,
        6: 0.92,
        7: 0.88,
        8: 0.90,
        9: 0.98,
        10: 1.14,
        11: 1.26,
    }[m]
    return monthly


def booking(rng, day, outlet, customer):
    kind = rng.choice(EVENT_KINDS)
    planned = rng.randint(55, 140) if kind in ("wedding", "reception") else rng.randint(25, 85)
    # Choose 4-5 authentic catering dishes across categories
    starters = rng.sample([1, 2, 5, 7, 8, 9, 10], 2)
    mains = rng.sample([11, 12, 13, 14, 16, 19], 2)
    rice_bev = rng.choice([20, 21, 23, 25, 27])
    dishes = sorted({*starters, *mains, rice_bev})[:4]
    return dict(
        booked=day,
        service=day + DAY * rng.randint(5, 14),
        outlet=outlet,
        customer=customer,
        expected=planned,
        kind=kind,
        menu=dict.fromkeys(dishes, planned),
    )


def occasion(books, info, day, rng, kitchen, elapsed):
    plan = info["menu"]
    guests = (
        None
        if info["cancel"]
        else rng.randint(info["expected"] * 9 // 10, info["expected"] * 11 // 10)
    )
    quote = sum(
        dish_price(d, max(0, elapsed - (day - info["booked"]).days)) * n for d, n in plan.items()
    )
    event = books.add(
        "event",
        info["outlet"],
        info["customer"],
        info["booked"],
        day,
        day - 2 * DAY,
        info["kind"],
        info["expected"],
        guests,
        "delivered" if guests else "cancelled",
        quote,
    )
    for d, q in plan.items():
        books.add("event_menu", event, d, q)
    for i, q in requirements(plan).items():
        books.add("reservation", event, i, q, "consumed" if guests else "released")
    if guests:
        kitchen.serve(
            dict.fromkeys(plan, guests),
            f"{day}T10:00",
            info["customer"],
            "catering",
            event,
            10,
            elapsed,
            rng,
        )
        books.add("expense", info["outlet"], day, event, "transport", 120000 + guests * 1400)


def run(cfg: ChinarConfig, books: Books):
    start = date.fromisoformat(cfg.start)
    end = start + cfg.days * DAY
    add = books.add
    demand, events, stock, people = [
        Random(f"{cfg.seed}/{s}") for s in ("demand", "events", "stock", "people")
    ]
    for u in ("g", "mL"):
        add("unit", u)
    for cat_name in CATEGORIES:
        add("category", cat_name)
    for ing in INGREDIENTS.values():
        add("ingredient", ing["name"], ing["unit_id"])
    for d in DISHES.values():
        add("dish", d["name"], d["category_id"], d["price_paise"])
        add("recipe", d["id"], start, 1)
        for ing_id, q in d["parts"].items():
            add("part", d["id"], ing_id, q, 1 if UNIT[ing_id] == "g" else 2)
    for code in SUPPLIERS:
        add("supplier", code)
    clients = {}
    for c in range(1, cfg.customers + 1):
        add("customer", f"C{c:05}")
        clients[c] = (
            people.choice(CHANNELS),
            people.choices(range(1, len(DISHES) + 1), weights=POPULARITY_WEIGHTS, k=1)[0],
            people.uniform(0.15, 0.85),
        )
    weights = [people.lognormvariate(0, 1.1) for _ in clients]
    cumulative = list(accumulate(weights))
    kitchens = [
        Kitchen(books, add("outlet", outlet_name), start, len(SUPPLIERS), stock)
        for outlet_name in OUTLETS
    ]
    schedule = {}
    for elapsed in range(cfg.days):
        day = start + DAY * elapsed
        weekend = day.weekday() >= 5
        season = seasonal_factor(day)
        for kitchen in kitchens:
            o = kitchen.outlet
            kitchen.capacity = 900
            kitchen.morning(day)
            # Baner hub handles slightly more catering; Flagship handles more dine-in
            catering_bias = 1.3 if o == 3 else 1.0
            if events.random() < (0.20 if weekend else 0.10) * season * catering_bias:
                info = booking(events, day, o, events.randint(1, cfg.customers))
                if info["service"] < end and operating(info["service"]):
                    schedule.setdefault((o, info["service"]), info)
            if pending := schedule.get((o, day + 2 * DAY)):
                pending["cancel"] = events.random() < 0.10
                pending["decided"] = day
            promo = 10 if operating(day) and demand.random() < 0.09 else 0
            add("coverage", o, day, "complete" if operating(day) else "closed", promo)
            if info := schedule.pop((o, day), None):
                if "decided" not in info:
                    info["cancel"] = False
                    info["decided"] = day - 2 * DAY
                occasion(books, info, day, events, kitchen, elapsed)
            if operating(day):
                weekday = (0.80, 0.85, 0.91, 0.98, 1.16, 1.38, 1.30)[day.weekday()]
                outlet_mult = (1.12, 0.98, 0.88)[o - 1]
                rate = (
                    cfg.mean_daily_orders
                    * outlet_mult
                    * season
                    * weekday
                    * (1 + 0.00022 * elapsed)
                    * (1 + promo * 0.015)
                )
                tickets = max(0, round(demand.gauss(rate, math.sqrt(rate) * 1.15)))
                times = sorted(
                    demand.choice([12, 12, 13, 13, 14, 15, 18, 19, 19, 20, 20, 21, 21, 22]) * 60
                    + demand.randrange(60)
                    for _ in range(tickets)
                )
                for minute in times:
                    at = f"{day}T{minute // 60:02}:{minute % 60:02}"
                    c = (
                        demand.choices(range(1, cfg.customers + 1), cum_weights=cumulative)[0]
                        if demand.random() < 0.72
                        else None
                    )
                    channel = demand.choice(CHANNELS)
                    if c and demand.random() < 0.65:
                        channel = clients[c][0]
                    if demand.random() < 0.024:
                        add("orders", o, at, c, None, channel, "cancelled", 0, 0, 0, 0)
                        continue
                    size = (
                        1
                        + demand.randrange(3)
                        + int(demand.random() < (clients[c][2] if c else 0.35))
                    )
                    dishes = demand.choices(
                        range(1, len(DISHES) + 1), weights=POPULARITY_WEIGHTS, k=size
                    )
                    if c and demand.random() < 0.44:
                        dishes[0] = clients[c][1]
                    basket = {d: 1 + int(demand.random() < 0.22) for d in dishes}
                    kitchen.serve(
                        basket,
                        at,
                        c,
                        channel,
                        None,
                        promo or (5 if demand.random() < 0.08 else 0),
                        elapsed,
                        demand,
                    )
                add("expense", o, day, None, "labour", 740000 + 9200 * tickets)
                add("expense", o, day, None, "utilities", 145000 + 2400 * tickets)
            add("expense", o, day, None, "rent", 560000 + 48000 * (3 - o))
            # Reserve across lead horizon (up to 2 days ahead) for non-cancelled confirmed events
            reserve = Counter()
            for lookahead in (1, 2):
                if (info := schedule.get((o, day + lookahead * DAY))) and not info.get("cancel"):
                    reserve.update(
                        requirements(dict.fromkeys(info["menu"], info["expected"] * 11 // 10 + 1))
                    )
            kitchen.evening(day, elapsed, reserve, day == end - DAY)
    for k in kitchens:
        for i, p in k.policy.items():
            add("closing", p, k.balance[i])


def generate(cfg: ChinarConfig, out: Path, manifest_out: Path | None = None):
    start = perf_counter()
    meta = chinar_metadata(cfg)
    if out.exists():
        for item in out.iterdir():
            if item.is_file():
                item.unlink()
    out.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        books = Books(out, meta["dataset_id"], stack)
        run(cfg, books)
    files = {t + ".csv": inventory(out / (t + ".csv"), books.counts[t]) for t in TABLES}
    meta.update(
        files=files,
        generated_at=now(),
        python=platform.python_version(),
        requirements_sha256=digest(ROOT / "backend" / "requirements.txt"),
    )
    save(out / "manifest.json", meta)
    if manifest_out:
        manifest_out.parent.mkdir(parents=True, exist_ok=True)
        if manifest_out.exists():
            manifest_out.unlink()
        save(manifest_out, meta)
    print(
        meta["dataset_id"],
        "rows=",
        sum(books.counts.values()),
        "CSV bytes=",
        sum(f["bytes"] for f in files.values()),
        "in",
        round(perf_counter() - start, 3),
        "s",
    )
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261220)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 12, 1))
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--out", type=Path, default=DATA / "generated" / "chinar")
    parser.add_argument("--manifest", type=Path, default=DATA / "manifests" / "B-chinar.json")
    args = parser.parse_args()
    generate(
        ChinarConfig(seed=args.seed, start=str(args.start), days=args.days),
        args.out,
        args.manifest,
    )
