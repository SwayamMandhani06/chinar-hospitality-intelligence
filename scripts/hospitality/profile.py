"""Read-only, release-specific CSV inspection. No row samples or staff values leave memory."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .acquire import PINS, SOURCES
from .files import DATA, digest, save

PRODUCTS = "CALAMARI FISCH GARNELEN HAEHNCHEN KOEFTE LAMM STEAK".split()
DAYS = "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()
DATES = {
    "Date": "%m/%d/%y",
    "DEMAND_DATE": "%m.%d.%Y",
    "Start_Time": "%H:%M",
    "End_Time": "%H:%M",
    "embedded_date": "%m/%d/%Y",
}
CATEGORIES = {
    "Cat_Description",
    "Sub_Cat_Description",
    "Discount_Type",
    "Unit",
    "Return",
    "Drive_Thru",
}
KEYS = {
    "Receipt_ID",
    "Store_Num",
    "Check_Num",
    "Inv_Num",
    "Ingredient_ID",
    "Cat_ID",
    "Sub_Cat_ID",
    "",
}
TEXT = {"Item_Description", "Description", "Size"}
PRIVATE = {"Server_Name", "Cashier_Name", "Server_Title", "Cashier_Title"}


def describe(field, counts):
    missing = counts.pop("", 0)
    stats = dict(blank=missing, distinct=len(counts))
    if field in PRIVATE:
        return dict(stats, expected="restricted text", inferred="suppressed")
    if field in DATES:
        parsed = []
        bad = 0
        for value, n in counts.items():
            try:
                stamp = datetime.strptime(value, DATES[field])
                parsed.append(str(stamp.time() if "Time" in field else stamp.date()))
            except ValueError:
                bad += n
        return dict(
            stats,
            expected=DATES[field],
            inferred="time" if "Time" in field else "date",
            invalid=bad,
            min=min(parsed, default=None),
            max=max(parsed, default=None),
        )
    if field in CATEGORIES:
        return dict(stats, expected="category", inferred="category", frequencies=dict(counts))
    if field in KEYS or field in TEXT:
        return dict(stats, expected="code" if field in KEYS else "text", inferred="text")
    numbers = Counter()
    bad = 0
    for value, n in counts.items():
        if re.fullmatch(r"-?\d+(?:\.\d+)?(?:[Ee][+-]?\d{1,3})?", value):
            numbers[Decimal(value)] += n
        else:
            bad += n
    total = sum(numbers.values())
    if not total:
        return dict(stats, expected="numeric?", inferred="text", non_numeric=bad)
    ordered = sorted(numbers)

    def quantile(p):
        cumulative = 0
        for v in ordered:
            cumulative += numbers[v]
            if cumulative > (total - 1) * p // 100:
                return v

    low, median, high = map(quantile, (25, 50, 75))
    fence = (high - low) * Decimal("1.5")
    return dict(
        stats,
        expected="integer" if field in PRODUCTS + ["Count"] else "numeric?",
        inferred="mixed" if bad else "integer" if all(v == int(v) for v in ordered) else "decimal",
        invalid=bad,
        zero=numbers[0],
        negative=sum(n for v, n in numbers.items() if v < 0),
        min=str(ordered[0]),
        q1=str(low),
        median=str(median),
        q3=str(high),
        max=str(ordered[-1]),
        mean=str(sum(v * n for v, n in numbers.items()) / total),
        outside_iqr_fences=sum(
            n for v, n in numbers.items() if v < low - fence or v > high + fence
        ),
    )


def inspect_csv(path, separator=",", observe=None):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, delimiter=separator, strict=True)
        fields = next(reader)
        if len(fields) != len(set(fields)):
            raise ValueError("duplicate header")
        counts = [Counter() for _ in fields]
        seen = set()
        rows = 0
        for row in reader:
            rows += 1
            if len(row) != len(fields):
                raise ValueError(f"wrong width at record {rows}")
            seen.add(hashlib.sha256(repr(row).encode()).digest())
            for freq, value in zip(counts, row, strict=True):
                freq[value] += 1
            if observe:
                observe(dict(zip(fields, row, strict=True)))
    columns = {k: describe(k, c) for k, c in zip(fields, counts, strict=True)}
    return dict(
        rows=rows,
        width=len(fields),
        fields=fields,
        duplicate_records=rows - len(seen),
        columns=columns,
        separator=separator,
        unique_nonblank_columns=[
            k
            for k, v in columns.items()
            if v["distinct"] == rows and not v["blank"] and k not in PRIVATE
        ],
    )


def transaction_profiles(root):
    files = {}
    checks = Counter(coupon_rows=0, negative_coupon_sales=0)
    ingredients = set()
    menu = {}
    links = set()

    def part(row):
        item, ing = row["Inv_Num"], row["Ingredient_ID"]
        checks["unknown_recipe_items"] += item not in menu
        checks["unknown_recipe_ingredients"] += ing not in ingredients
        checks["repeated_recipe_pair"] += (item, ing) in links
        links.add((item, ing))

    for name, observer in [
        ("Ingredient.csv", lambda r: ingredients.add(r["Ingredient_ID"])),
        ("Menu_item.csv", lambda r: menu.update({r["Inv_Num"]: r["Cat_Description"]})),
        ("Ing_in_item.csv", part),
    ]:
        files[name] = inspect_csv(root / name, observe=observer)
    checks["menu_codes_with_links"] = len({item for item, _ in links} & menu.keys())
    receipts = {}
    natural = set()

    def header(r):
        key = r["Receipt_ID"]
        checks["end_before_start"] += r["Start_Time"].zfill(5) > r["End_Time"].zfill(5)
        checks["repeated_receipt_id"] += key in receipts
        candidate = (r["Store_Num"], r["Date"], r["Check_Num"])
        checks["repeated_store_date_check"] += candidate in natural
        natural.add(candidate)
        subtotal = Decimal(r["Sub_Total"])
        receipts[key] = subtotal
        checks["subtotal_plus_tax_differs"] += subtotal + Decimal(r["Tax"]) != Decimal(r["Total"])
        checks["subtotal_less_discount_plus_tax_differs"] += subtotal - Decimal(
            r["Discount_Amt"]
        ) + Decimal(r["Tax"]) != Decimal(r["Total"])

    files["Receipt.csv"] = inspect_csv(root / "Receipt.csv", observe=header)
    natural.clear()
    pairs = set()
    totals = defaultdict(Decimal)
    dates = Counter()

    def item(r):
        key, sku = r["Receipt_ID"], r["Inv_Num"]
        checks["item_without_header"] += key not in receipts
        checks["item_without_menu"] += sku not in menu
        checks["repeated_receipt_menu_pair"] += (key, sku) in pairs
        pairs.add((key, sku))
        dates[key.split("_")[1]] += 1
        price, cost, count, sales, food = map(
            Decimal, (r["Price"], r["Food_Cost"], r["Count"], r["Sales_Total"], r["Cost_Total"])
        )
        checks["price_count_differs"] += price * count != sales
        checks["cost_count_differs"] += cost * count != food
        if menu.get(sku) == "COUPONS":
            checks["coupon_rows"] += 1
            checks["negative_coupon_sales"] += sales < 0
        totals[key] += sales

    files["Item_on_receipt.csv"] = inspect_csv(root / "Item_on_receipt.csv", observe=item)
    checks["header_ids_without_items"] = len(receipts.keys() - totals.keys())
    checks["item_ids_without_header"] = len(totals.keys() - receipts.keys())
    checks["item_ticket_ids"] = len(totals)
    checks["matched_id_sales_differ_from_last_subtotal"] = sum(
        v != receipts[key] for key, v in totals.items() if key in receipts
    )
    checks["inferred_item_dates"] = describe("embedded_date", dates)
    return files, checks


def benchmark(root):
    name = "data_preprocessed.csv"
    days = set()
    checks = Counter()

    def daily(r):
        day = datetime.strptime(r["DEMAND_DATE"], DATES["DEMAND_DATE"]).date()
        checks["duplicate_dates"] += day in days
        days.add(day)
        checks["weekday_mismatch"] += any(
            int(r[k]) != (day.weekday() == i) for i, k in enumerate(DAYS)
        )
        for total, cols in [
            ("TOTAL", PRODUCTS),
            ("TOTAL_FISCHPROD", PRODUCTS[:3]),
            ("TOTAL_FLEISCH", PRODUCTS[3:]),
        ]:
            checks[total + "_mismatch"] += sum(Decimal(r[c]) for c in cols) != Decimal(r[total])
        checks["zero_total_days"] += Decimal(r["TOTAL"]) == 0

    files = {name: inspect_csv(root / name, ";", daily)}
    checks["missing_calendar_dates"] = (max(days) - min(days)).days + 1 - len(days)
    checks["gap_dates"] = [
        str(min(days) + timedelta(days=i))
        for i in range((max(days) - min(days)).days + 1)
        if min(days) + timedelta(days=i) not in days
    ]
    return files, checks


def profile(scope, raw, out):
    root = raw / scope
    meta = json.loads((root / "source.json").read_text(encoding="utf8"))
    if any(meta[k] != v for k, v in SOURCES[scope].items()) or set(meta["files"]) != set(
        PINS[scope]
    ):
        raise ValueError("wrong release")
    key, version = SOURCES[scope]["dataset_id"].split(".")
    if (
        meta["version"] != version
        or meta["source_type"] != "public"
        or meta["source_url"] != f"https://data.mendeley.com/datasets/{key}/{version}"
        or meta["license"] != "https://creativecommons.org/licenses/by/4.0/"
        or meta["doi"] != "10.17632/" + meta["dataset_id"]
    ):
        raise ValueError("invalid release information")
    for name, (uid, sha) in PINS[scope].items():
        url = f"https://data.mendeley.com/public-files/datasets/{key}/files/{uid}/file_downloaded"
        info = dict(url=url, sha256=sha, bytes=(root / name).stat().st_size)
        if info["bytes"] > 80_000_000 or digest(root / name) != sha or meta["files"][name] != info:
            raise ValueError("original changed")
    files, checks = (transaction_profiles if scope == "A1" else benchmark)(root)
    for name, v in files.items():
        meta["files"][name]["rows"] = v["rows"]
    date = (
        files["Receipt.csv"]["columns"]["Date"]
        if scope == "A1"
        else (files["data_preprocessed.csv"]["columns"]["DEMAND_DATE"])
    )
    meta["date_coverage"] = [date["min"], date["max"]]
    out.mkdir(parents=True, exist_ok=True)
    save(
        out / f"{scope}.profile.json",
        dict(source=meta, files=files, checks=checks),
    )
    save(out / f"{scope}.json", meta)
    print(scope, checks)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("scope", choices=SOURCES)
    p.add_argument("--raw", type=Path, default=DATA / "raw")
    p.add_argument("--out", type=Path, default=DATA / "profiles")
    args = p.parse_args()
    profile(args.scope, args.raw, args.out)
