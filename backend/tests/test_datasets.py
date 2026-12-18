"""Synthetic fixtures only. No network or external operational records."""

import csv
import json
import shutil
import subprocess
import sys
from fractions import Fraction

import pytest
from scripts.hospitality.acquire import acquire
from scripts.hospitality.files import ROOT, inventory
from scripts.hospitality.profile import benchmark, inspect_csv, transaction_profiles
from scripts.hospitality.schema import Config
from scripts.hospitality.simulate import generate
from scripts.hospitality.validate import validate


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    folder = tmp_path_factory.mktemp("scenario") / "small"
    generate(Config(), folder)
    return folder


def read(folder, table):
    with (folder / f"{table}.csv").open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def rewrite(folder, table, rows):
    # Recompute the digest to prove that independent domain checks catch the alteration.
    path = folder / f"{table}.csv"
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    manifest = folder / "manifest.json"
    meta = json.loads(manifest.read_text(encoding="utf8"))
    meta["files"][path.name] = inventory(path, len(rows))
    manifest.write_text(json.dumps(meta), encoding="utf8")


def test_repeat_and_change(original, tmp_path):
    same = generate(Config(), tmp_path / "repeat")
    other = generate(Config(seed=12), tmp_path / "other")
    assert same["files"] == json.loads((original / "manifest.json").read_text())["files"]
    assert same["dataset_id"] != other["dataset_id"]
    assert [r["gross"] for r in read(original, "orders")] != [
        r["gross"] for r in read(tmp_path / "other", "orders")
    ]
    assert validate(tmp_path / "other")["ok"]
    with pytest.raises(FileExistsError):
        generate(Config(), original)


def test_full_replay_on_small(original):
    report = validate(original)
    assert report["ok"] and report["warnings"]
    t = report["totals"]
    assert t["issue_value"] == Fraction(t["served_millipaise_exact"]) + Fraction(
        t["discard_millipaise_exact"]
    )
    assert t["discount"] > 0 and t["refunds"] > 0 and t["delivered"] > 0 and t["discarded"] > 0
    assert t["receipt"] == len(read(original, "purchase")) > 0
    assert "stockout" in {r["reason"] for r in read(original, "rejected")}
    assert any(not r["customer"] for r in read(original, "orders"))
    assert any(r["status"] == "cancelled" for r in read(original, "orders"))


def test_closed_day(tmp_path):
    generate(Config(start="2025-05-01", days=1), tmp_path / "closed")
    folder = tmp_path / "closed"
    assert not read(folder, "orders")
    assert read(folder, "coverage")[0]["state"] == "closed"
    assert validate(folder)["ok"]


@pytest.mark.parametrize(
    "table,field,value,rule",
    [
        ("customer", "id", "2", "primary key"),
        ("dish", "category", "999", "foreign key"),
        ("line", "qty", "", "missing required field"),
        ("line", "price", "0", "quantity or price"),
        ("line", "qty", "1.1", "integer type"),
        ("line", "gross", "3", "line price"),
        ("line", "discount", "1", "discount allocation"),
        ("line", "tax", "1", "tax"),
        ("orders", "amount_due", "1", "financial reconciliation"),
        ("orders", "status", "missing", "category"),
        ("refund", "amount", "9999999", "refund cap"),
        ("refund", "posted", "2024-01-01T00:00", "refund date"),
        ("event", "booked", "2024-01-28", "booking dates"),
        ("event", "quote", "1", "booking quote"),
        ("part", "unit", "2", "recipe unit"),
        ("part", "qty", "99999", "incomplete recipe issue"),
        ("reservation", "qty", "1", "reservation quantity"),
        ("purchase", "qty", "1", "receipt terms"),
        ("purchase", "due", "2024-01-01", "purchase chronology"),
        ("closing", "qty", "99999", "closing balance"),
        ("movement", "signed", "-1", "duplicate or invalid inflow"),
        ("batch", "cost", "1", "batch valuation"),
        ("serving", "qty", "9999", "serving quantity"),
        ("waste", "cost_numerator", "1", "raw loss"),
        ("ingredient", "dataset_id", "A1", "dataset isolation"),
    ],
)
def test_corrupt(original, tmp_path, table, field, value, rule):
    folder = shutil.copytree(original, tmp_path / "case")
    rows = read(folder, table)
    row = next(r for r in rows if table != "waste" or r["movement"])
    row[field] = value
    rewrite(folder, table, rows)
    result = validate(folder)
    assert not result["ok"] and result["critical"][0]["rule"] == rule


@pytest.mark.parametrize(
    "table,rule",
    [
        ("orders", "duplicate catering revenue"),
        ("movement", "negative stock"),
        ("waste", "waste source"),
        ("refund", "refund cap"),
        ("serving", "duplicate fulfilment"),
    ],
)
def test_duplicate_or_overdraw(original, tmp_path, table, rule):
    folder = shutil.copytree(original, tmp_path / "case")
    rows = read(folder, table)
    if table == "movement":
        next(r for r in rows if r["kind"] == "issue")["signed"] = "-99999999"
    elif table == "waste":
        next(r for r in rows if r["batch"])["movement"] = "1"
    else:
        row = next(r for r in rows if table != "orders" or r["event"])
        rows.append(dict(row, id=str(len(rows) + 1)))
        if table == "refund":
            rows.append(dict(row, id=str(len(rows) + 1)))
    rewrite(folder, table, rows)
    assert validate(folder)["critical"][0]["rule"] == rule


def test_duplicate_inventory_issue(original, tmp_path):
    folder = shutil.copytree(original, tmp_path / "case")
    rows = read(folder, "movement")
    i = next(i for i, r in enumerate(rows) if r["kind"] == "issue")
    rows[i + 1] = dict(rows[i], id=str(i + 2))
    rows[i]["signed"] = rows[i + 1]["signed"] = "-1"
    rewrite(folder, "movement", rows)
    assert validate(folder)["critical"][0]["rule"] == "duplicate or unordered issue"


def test_invalid_manifest_cli(original, tmp_path):
    folder = shutil.copytree(original, tmp_path / "case")
    path = folder / "manifest.json"
    meta = json.loads(path.read_text())
    meta["currency"] = "USD"
    path.write_text(json.dumps(meta))
    out = tmp_path / "checks.json"
    result = subprocess.run(
        [sys.executable, "-m", "scripts.hospitality.validate", str(folder), "--report", str(out)],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 1
    assert json.loads(out.read_text())["critical"][0]["rule"] == "provenance"


def test_checksum(original, tmp_path):
    folder = shutil.copytree(original, tmp_path / "case")
    file = folder / "customer.csv"
    file.write_bytes(file.read_bytes().replace(b"C00001", b"C99999"))
    assert "SHA-256" in validate(folder)["critical"][0]["rule"]


def test_csv_profile(tmp_path):
    file = tmp_path / "toy.csv"
    file.write_text(
        "Receipt_ID,Date,Count,Server_Name\n01,2/30/24,-2,hidden\n"
        "01,2/30/24,-2,hidden\n02,1/1/24,0,\n"
    )
    report = inspect_csv(file)
    assert report["duplicate_records"] == 1 and "hidden" not in json.dumps(report)
    cols = report["columns"]
    assert cols["Count"]["negative"] == 2 and cols["Count"]["zero"] == 1
    assert cols["Date"]["invalid"] == 2 and cols["Server_Name"]["blank"] == 1
    file.write_text("a,a\n")
    with pytest.raises(ValueError, match="duplicate header"):
        inspect_csv(file)


def test_cross_file_profile(tmp_path):
    key = "1_01/01/2024_12:00_0001_0"
    fixture = {
        "Menu_item": "Inv_Num,Cat_Description\n01,COUPONS\n",
        "Ingredient": "Ingredient_ID\n08\n",
        "Ing_in_item": "Inv_Num,Ingredient_ID\n01,09\n",
        "Receipt": (
            "Receipt_ID,Date,Start_Time,End_Time,Store_Num,Check_Num,"
            "Sub_Total,Discount_Amt,Tax,Total\n"
            f"{key},1/1/24,12:00,12:01,1,0001,10,1,1,10\n"
        ),
        "Item_on_receipt": (
            "Receipt_ID,Inv_Num,Price,Food_Cost,Count,Sales_Total,Cost_Total\n"
            f"{key},01,-1,0,1,-1,0\n{key},1,11,2,1,11,2\n"
        ),
    }
    for name, content in fixture.items():
        (tmp_path / f"{name}.csv").write_text(content)
    _, counts = transaction_profiles(tmp_path)
    assert counts["item_without_menu"] == counts["unknown_recipe_ingredients"] == 1
    assert counts["negative_coupon_sales"] == 1
    assert counts["matched_id_sales_differ_from_last_subtotal"] == 0
    assert counts["subtotal_less_discount_plus_tax_differs"] == 0


def test_exponent_and_empty_count(tmp_path):
    path = tmp_path / "toy.csv"
    path.write_text("measurement,Count\n1.5E-02,\n")
    stats = inspect_csv(path)["columns"]
    assert stats["measurement"]["max"] == "0.015"
    assert stats["Count"]["blank"] == 1


def test_gap_and_totals(tmp_path):
    (tmp_path / "data_preprocessed.csv").write_text(
        "DEMAND_DATE;Montag;Dienstag;Mittwoch;Donnerstag;Freitag;Samstag;Sonntag;"
        "CALAMARI;FISCH;GARNELEN;HAEHNCHEN;KOEFTE;LAMM;STEAK;TOTAL;TOTAL_FISCHPROD;TOTAL_FLEISCH\n"
        "1.1.2024;1;0;0;0;0;0;0;1;1;1;1;1;1;1;7;3;4\n"
        "1.3.2024;1;0;0;0;0;0;0;1;1;1;1;1;1;1;8;3;4\n"
    )
    _, checks = benchmark(tmp_path)
    assert (
        checks["missing_calendar_dates"]
        == checks["TOTAL_mismatch"]
        == checks["weekday_mismatch"]
        == 1
    )


def test_reject_wrong_release_and_overwrite(tmp_path):
    file = tmp_path / "data_preprocessed.csv"
    file.write_text("fictional")
    with pytest.raises(ValueError, match="checksum"):
        acquire("A2", tmp_path, tmp_path)
    assert not (tmp_path / "A2").exists()
    (tmp_path / "A2").mkdir()
    with pytest.raises(FileExistsError):
        acquire("A2", tmp_path, tmp_path)
    assert file.read_text() == "fictional"
