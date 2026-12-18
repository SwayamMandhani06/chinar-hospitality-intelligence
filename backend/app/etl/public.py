"""Pinned public releases. No cross-release identities or imputed service facts."""

import hashlib
import re
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from functools import lru_cache

from scripts.hospitality.files import DATA
from scripts.hospitality.profile import DATES, DAYS, PRIVATE, PRODUCTS
from scripts.hospitality.validate import require

from .source import read_json, records


def number(value):
    require(re.fullmatch(r"-?\d{1,14}(?:\.\d{1,6})?", value), "invalid decimal or precision")
    return Decimal(value)


def count(value):
    require(re.fullmatch(r"\d{1,18}", value), "nonnegative integer required")
    return int(value)


@lru_cache(4096)
def parse(field, value):
    return datetime.strptime(value, DATES[field])


def observation(day, row, seen):
    values = tuple(count(row[k]) for k in PRODUCTS)
    if day in seen:
        require(seen[day] == values, "conflicting observation")
        return None
    seen[day] = values
    return values


def demand(stage, rows):
    days = {}
    for n, r in rows:
        day = parse("DEMAND_DATE", r["DEMAND_DATE"]).date()
        values = observation(day, r, days)
        require(all(int(r[k]) == (day.weekday() == i) for i, k in enumerate(DAYS)), "weekday")
        if values is None:
            stage.coordinate(
                "data_preprocessed.csv",
                n,
                day,
                tuple(r.values()),
                "duplicate",
                [("same_day", "DEMAND_DATE", "warning")],
            )
            continue
        for k, group in [
            ("TOTAL", values),
            ("TOTAL_FISCHPROD", values[:3]),
            ("TOTAL_FLEISCH", values[3:]),
        ]:
            require(count(r[k]) == sum(group), "observation totals")
        origin = stage.coordinate("data_preprocessed.csv", n, day, tuple(r.values()))
        if len(days) == 1:
            stage.fact("outlet", 1, origin, "single-site", name="A2 single site")
            for i, product in enumerate(PRODUCTS, 1):
                stage.fact("dish", i, origin, product, name=product, serving_unit="serving")
        for i, v in enumerate(values, 1):
            stage.fact(
                "daily_demand",
                (n - 2) * len(PRODUCTS) + i,
                origin,
                f"{day}/{PRODUCTS[i - 1]}",
                business_date=day,
                outlet_id=1,
                dish_id=i,
                servings=v,
            )
    check_dates(stage, days)
    gaps = [
        str(d)
        for i in range((max(days) - min(days)).days + 1)
        if (d := min(days) + timedelta(days=i)) not in days
    ]
    stage.controls.update(
        gaps=gaps,
        observed_days=len(days),
        zeros=sum(v.count(0) for v in days.values()),
        servings=sum(map(sum, days.values())),
    )


def check_dates(stage, days):
    require(
        days and [str(min(days)), str(max(days))] == stage.release.meta["date_coverage"],
        "date coverage",
    )


def classify_item(r, known_menu, known_receipt, repeated):
    flags = []
    qty = count(r["Count"])
    price, total = number(r["Price"]), number(r["Sales_Total"])
    if repeated:
        flags.append(("possible_repeat", "Receipt_ID", "warning"))
    if not known_menu:
        flags.append(("unresolved_menu", "Inv_Num", "error"))
    if not known_receipt:
        flags.append(("unresolved_receipt", "Receipt_ID", "error"))
    if not qty or price < 0 or price * qty != total:
        flags.append(("ambiguous_amount", "Price", "error"))
    return ("quarantined" if any(x[2] == "error" for x in flags) else "accepted", flags)


def transactions(stage, read):
    # The manifest bounds all indexes. Keep only keys, counters and opaque digests in RAM.
    menu = set()
    materials = set()
    for name, field, keys in [
        ("Menu_item.csv", "Inv_Num", menu),
        ("Ingredient.csv", "Ingredient_ID", materials),
    ]:
        for n, r in read(name):
            key = r[field]
            require(key and key not in keys, "conflicting reference")
            keys.add(key)
            stage.coordinate(
                name,
                n,
                key,
                tuple(r.values()),
                "quarantined",
                [("unverified_classification", field, "warning")],
            )
    for n, r in read("Ing_in_item.csv"):
        flags = [("unknown_yield", "Quantity", "warning")]
        if r["Inv_Num"] not in menu or r["Ingredient_ID"] not in materials:
            flags.append(("unresolved_recipe", "Inv_Num", "error"))
        if not r["Unit"] or number(r["Quantity"]) <= 0:
            flags.append(("invalid_recipe_input", "Unit", "error"))
        stage.coordinate("Ing_in_item.csv", n, n, tuple(r.values()), "quarantined", flags)

    receipts = {}
    for n, r in read("Receipt.csv"):
        key = r["Receipt_ID"]
        require(key and key not in receipts, "duplicate receipt identifier")
        receipts[key] = n - 1
    occurrences = Counter()
    sums = Counter()
    seen = set()
    for n, r in read("Item_on_receipt.csv"):
        key, sku = r["Receipt_ID"], r["Inv_Num"]
        values = tuple(r.values())
        digest = hashlib.sha256(repr(values).encode()).digest()
        outcome, flags = classify_item(r, sku in menu, key in receipts, digest in seen)
        seen.add(digest)
        origin = stage.coordinate("Item_on_receipt.csv", n, f"{key}/{n}", values, outcome, flags)
        occurrences[key] += 1
        sums[key] += number(r["Sales_Total"])
        if outcome == "accepted":
            stage.fact(
                "item_observation",
                n - 1,
                origin,
                n,
                receipt_id=receipts[key],
                menu_code=sku,
                source_count=count(r["Count"]),
                source_price=number(r["Price"]),
                source_total=number(r["Sales_Total"]),
            )
    del seen
    outlets = {}
    days = set()
    for n, r in read("Receipt.csv"):
        key, store = r["Receipt_ID"], r["Store_Num"]
        day = parse("Date", r["Date"]).date()
        start = parse("Start_Time", r["Start_Time"]).time()
        end = parse("End_Time", r["End_Time"]).time()
        days.add(day)
        subtotal, discount, tax, total = [
            number(r[k]) for k in ("Sub_Total", "Discount_Amt", "Tax", "Total")
        ]
        require(subtotal - discount + tax == total and store, "header control")
        require({r["Return"], r["Drive_Thru"]} <= {"0", "1"}, "header flags")
        flags = []
        if not occurrences[key]:
            flags.append(("no_items", "Receipt_ID", "warning"))
        elif sums[key] != subtotal:
            flags.append(("subtotal_difference", "Sub_Total", "warning"))
        if end < start:
            flags.append(("clock_order", "End_Time", "warning"))
        origin = stage.coordinate("Receipt.csv", n, key, tuple(r.values()), issues=flags)
        if store not in outlets:
            outlets[store] = len(outlets) + 1
            stage.fact("outlet", outlets[store], origin, store, name=f"Store {store}")
        stage.fact(
            "receipt_observation",
            receipts[key],
            origin,
            key,
            outlet_id=outlets[store],
            observed_on=day,
            started=start,
            ended=end,
            return_flag=r["Return"] == "1",
            drive_thru=r["Drive_Thru"] == "1",
            subtotal=subtotal,
            discount=discount,
            tax=tax,
            total=total,
            item_rows=occurrences[key],
        )
    check_dates(stage, days)
    stage.controls.update(
        receipts=len(receipts),
        with_items=len(receipts.keys() & occurrences.keys()),
        observed_days=len(days),
        raw_items=occurrences.total(),
    )


def transform(stage):
    source = stage.release
    profile = read_json(DATA / "evidence" / f"{source.code}.profile.json")

    def read(name):
        f = profile["files"][name]
        for n, r in records(source.root / name, f["fields"], f["separator"]):
            if name == "Receipt.csv":
                for field in PRIVATE:
                    del r[field]
            yield n, r

    if source.code == "A2":
        demand(stage, read("data_preprocessed.csv"))
        require(stage.controls["gaps"] == profile["checks"]["gap_dates"], "calendar gaps")
    else:
        transactions(stage, read)
        checks = profile["checks"]
        require(
            stage.issues["possible_repeat"]
            == profile["files"]["Item_on_receipt.csv"]["duplicate_records"]
            and stage.issues["no_items"] == checks["header_ids_without_items"]
            and stage.issues["unresolved_menu"] == checks["item_without_menu"]
            and stage.issues["subtotal_difference"]
            == checks["matched_id_sales_differ_from_last_subtotal"],
            "A1 profile drift",
        )


def validate_files(src):
    profile = read_json(DATA / "evidence" / f"{src.code}.profile.json")
    for name, spec in profile["files"].items():
        rows = records(src.root / name, spec["fields"], spec["separator"])
        require(sum(1 for _ in rows) == src.files[name]["rows"], "public record count")
