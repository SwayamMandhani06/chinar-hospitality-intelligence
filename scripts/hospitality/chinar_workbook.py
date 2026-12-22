"""Generate a reviewer-ready Excel source workbook from the 1-year Chinar CSV dataset.

All monetary values are converted from integer paise / milli-paise into numeric INR
for spreadsheet readability while retaining exact source totals and reconciliation.
"""

import argparse
import csv
import hashlib
import json
from datetime import UTC, date, datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill

from .chinar_menu import DISHES_SPEC
from .chinar_validate import validate_chinar
from .files import DATA, ROOT, digest

INR_FMT = "₹#,##0.00"
INT_FMT = "#,##0"
QTY_FMT = "#,##0.###"
DATE_FMT = "yyyy-mm-dd"

HEADER_FILL = PatternFill("solid", fgColor="702B3B")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
SUBHEADER_FILL = PatternFill("solid", fgColor="EFE9DC")
SUBHEADER_FONT = Font(name="Calibri", size=11, bold=True, color="211C1A")
BODY_FONT = Font(name="Calibri", size=10, color="211C1A")
MONEY_FONT = Font(name="Calibri", size=10, color="211C1A")

PROVENANCE_BY_DISH_ID = {
    idx: (spec[3], Decimal(spec[2]) / 100 if spec[3] == "verified_dinein" else None)
    for idx, spec in enumerate(DISHES_SPEC, 1)
}


def cell(ws, value, *, header=False, num_format=None, bold=False):
    c = WriteOnlyCell(ws, value=value)
    if header:
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="left", vertical="center")
    else:
        c.font = Font(name="Calibri", size=10, bold=bold, color="211C1A")
        if num_format:
            c.number_format = num_format
    return c


def read_csv_rows(path: Path):
    with path.open(encoding="utf8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        return header, list(reader)


def paise_to_inr(val: str) -> Decimal | None:
    return Decimal(val) / Decimal(100) if val else None


def mp_to_inr(val: str) -> Decimal | None:
    return Decimal(val) / Decimal(100000) if val else None


def build_workbook(data_dir: Path, out_xlsx: Path, out_manifest: Path) -> dict:
    report = validate_chinar(data_dir)
    if not report["ok"]:
        raise RuntimeError(f"Refusing to build workbook from invalid dataset: {report['critical']}")

    meta = json.loads((data_dir / "manifest.json").read_text(encoding="utf8"))
    totals = report["totals"]

    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook(write_only=True)
    sheet_counts = {}

    def add_kv_sheet(title: str, headers: list[str], rows: list[list], widths: list[int]):
        ws = wb.create_sheet(title=title)
        ws.freeze_panes = "A2"
        for idx, w in enumerate(widths, 1):
            ws.column_dimensions[chr(64 + idx) if idx <= 26 else "A"].width = w
        ws.append([cell(ws, h, header=True) for h in headers])
        for row in rows:
            out_row = []
            for v in row:
                if isinstance(v, Decimal):
                    out_row.append(cell(ws, float(v), num_format=INR_FMT))
                elif isinstance(v, date):
                    out_row.append(cell(ws, v, num_format=DATE_FMT))
                elif isinstance(v, int):
                    out_row.append(cell(ws, v, num_format=INT_FMT))
                else:
                    out_row.append(cell(ws, v))
            ws.append(out_row)
        ws.auto_filter.ref = f"A1:{chr(64 + len(headers))}{len(rows) + 1}"
        sheet_counts[title] = len(rows)

    # 1. README_Provenance
    readme_rows = [
        ["Dataset Identifier", meta["dataset_id"]],
        ["Workspace Title", "Chinar Hospitality & Catering — 1-Year Business Dataset"],
        ["Source Type", "Simulated (reproducible deterministic operational simulation)"],
        ["Date Coverage", f"{meta['date_coverage'][0]} to {meta['date_coverage'][1]} (365 days)"],
        ["Currency & Units", "INR (Indian Rupees); physical inventory in g, mL, and portions"],
        ["Timezone", meta["timezone"]],
        ["Random Seed", meta["config"]["seed"]],
        ["Generator SHA-256", meta["generator_sha256"]],
        ["Workbook Generated At (UTC)", datetime.now(UTC).isoformat(timespec="seconds")],
        ["Official Menu Reference URL", "https://www.chinarhospitality.com/dine-in (2026-12-20)"],
        [
            "Additional Official References",
            "https://www.chinarhospitality.com/, /services, /weddings",
        ],
        [
            "Verified Menu Items (10)",
            "Mutton Seekh Kebabs (INR 550), Chicken Kebabs (INR 400), Chicken Leg Fry (INR 300), "
            "Chicken Tikka Fry (INR 300), Chicken Kanti (INR 450), Fried Chicken (INR 450), "
            "Mutton Kanti (INR 600), Tabakmaaz (INR 600), Paneer Pakoda Fry (INR 350), "
            "Nadroo Monj (INR 450)",
        ],
        [
            "Simulated Additions (18)",
            "Kashmiri Rogan Josh, Mutton Rista, Mutton Gushtaba, Mutton Yakhni, Chicken Yakhni, "
            "Kashmiri Dum Aloo, Nadru Yakhni, Kashmiri Haakh Saag, Chaman Qaliya, Modur Pulao, "
            "Kashmiri Mutton Biryani, Sheermal & Lavasa Basket, Traditional Wazwan Platter, "
            "Kashmiri Vegetarian Thali, Kashmiri Saffron Kahwa, Kashmiri Noon Chai, "
            "Saffron Badam Phirni, Walnut Halwa",
        ],
        [
            "Academic & Commercial Disclosure",
            "All transactions, customers, suppliers, purchases, stock movements, waste incidents, "
            "and operating expenses in this workbook are deterministically simulated for an "
            "internship demonstration and evaluation. They are NOT Chinar Hospitality records.",
        ],
        [
            "Public Research Benchmarks",
            "Real public restaurant benchmarks (Mendeley A1 bfkvybtpj6/2 and A2 xv5kp6mxv7/1, "
            "CC BY 4.0) are stored and evaluated separately in PostgreSQL and never mixed.",
        ],
    ]
    add_kv_sheet("README_Provenance", ["Attribute", "Value"], readme_rows, [32, 95])

    # 2. Data_Dictionary
    dict_rows = [
        ["Outlets", "id", "Integer", "PK", "Unique outlet identifier (1..3)"],
        ["Outlets", "name", "Text", "-", "Chinar outlet / kitchen name"],
        ["Menu_Categories", "id, name", "Integer, Text", "PK", "Menu category classification"],
        [
            "Menu_Items",
            "id, name, category_id, unit_price_inr, provenance, verified_ref_price_inr",
            "Mixed",
            "INR",
            "Dishes with verified vs simulated provenance",
        ],
        [
            "Ingredients",
            "id, name, unit_id",
            "Mixed",
            "g / mL",
            "Raw ingredients with base measurement unit",
        ],
        [
            "Recipes",
            "id, dish_id, valid_from, yield_portions",
            "Mixed",
            "portions",
            "Active dish recipe effective date and yield",
        ],
        [
            "Recipe_Ingredients",
            "id, recipe_id, ingredient_id, qty, unit_id",
            "Mixed",
            "g / mL",
            "Recipe bill of materials per portion",
        ],
        ["Suppliers", "id, code", "Integer, Text", "PK", "Supplier vendor code"],
        [
            "Customers",
            "id, alias",
            "Integer, Text",
            "PK",
            "Pseudonymous customer ID (C00001..C01500)",
        ],
        [
            "Stock_Policies",
            "id, outlet_id, ingredient_id, supplier_id, pack_qty, safety_qty, lead_days",
            "Mixed",
            "g / mL",
            "Replenishment policy parameters",
        ],
        [
            "Purchases",
            "id, policy_id, ordered_on, due_on, qty, unit_cost_inr",
            "Mixed",
            "INR/unit",
            "Purchase orders placed to suppliers",
        ],
        [
            "Stock_Lots",
            "id, policy_id, purchase_id, received_at, expiry_date, qty, unit_cost_inr",
            "Mixed",
            "INR/unit",
            "Received and opening stock lots with expiry",
        ],
        [
            "Inventory_Movements",
            "id, lot_id, effective_at, kind, signed_qty, batch_id",
            "Mixed",
            "g / mL",
            "Signed inventory ledger postings (FIFO)",
        ],
        [
            "Stock_Adjustments",
            "id, movement_id, reason",
            "Mixed",
            "-",
            "Non-waste shrinkage adjustments",
        ],
        [
            "Closing_Balances",
            "id, policy_id, closing_qty",
            "Mixed",
            "g / mL",
            "End-of-period stock reconciliation control",
        ],
        [
            "Catering_Events",
            "id, outlet_id, customer_id, booked, service, decided, kind, guests, status, quote_inr",
            "Mixed",
            "INR",
            "Catering bookings, attendance, and quotes",
        ],
        [
            "Catering_Event_Menus",
            "id, event_id, dish_id, planned_portions",
            "Integer",
            "portions",
            "Planned menu dishes per catering event",
        ],
        [
            "Event_Reservations",
            "id, event_id, ingredient_id, qty, status",
            "Mixed",
            "g / mL",
            "Ingredient reservations for confirmed events",
        ],
        [
            "Sales_Orders",
            "id, outlet_id, ordered_at, customer_id, event_id, channel, status, totals",
            "Mixed",
            "INR",
            "Restaurant and catering order headers",
        ],
        [
            "Sales_Order_Lines",
            "id, order_id, dish_id, qty, unit_price_inr, gross_inr, discount_inr, tax_inr",
            "Mixed",
            "INR",
            "Line-level sales with allocated discount and tax",
        ],
        [
            "Discounts_and_Refunds",
            "record_type, order_or_line_id, date_or_time, amount_inr, status",
            "Mixed",
            "INR",
            "All order discounts and posted line refunds",
        ],
        [
            "Prep_Batches",
            "id, recipe_id, outlet_id, prepared_at, event_id, prepared_portions, food_cost_inr",
            "Mixed",
            "INR",
            "Kitchen prep batches valued at FIFO lot cost",
        ],
        [
            "Servings",
            "id, batch_id, line_id, qty",
            "Integer",
            "portions",
            "Mapping of prep batch portions to order lines",
        ],
        [
            "Waste_Records",
            "id, occurred_at, movement_id, batch_id, qty, unit, reason, cost_inr",
            "Mixed",
            "INR",
            "Raw and prepared food waste incidents with exact cost",
        ],
        [
            "Operating_Expenses",
            "id, outlet_id, incurred_on, event_id, kind, amount_inr",
            "Mixed",
            "INR",
            "Labour, rent, utilities, and catering transport expenses",
        ],
        [
            "Daily_Coverage",
            "id, outlet_id, business_date, state, promotion_pct",
            "Mixed",
            "%",
            "Daily outlet operating status and promotional flag",
        ],
        [
            "Rejected_Requests",
            "id, outlet_id, requested_at, dish_id, qty, reason",
            "Mixed",
            "portions",
            "Unfulfilled requests due to stockout or capacity",
        ],
    ]
    add_kv_sheet(
        "Data_Dictionary",
        ["Worksheet", "Column(s)", "Type", "Unit / Key", "Description"],
        dict_rows,
        [24, 48, 16, 14, 58],
    )

    # 3. Reconciliation_Summary (independent calculation from validated totals)
    gross_inr = Decimal(totals["gross"]) / 100
    discount_inr = Decimal(totals["discount"]) / 100
    refund_inr = Decimal(totals["refunds"]) / 100
    tax_inr = Decimal(totals["tax"]) / 100
    net_revenue_inr = gross_inr - discount_inr - refund_inr
    def frac_to_inr(text_val: str) -> Decimal:
        f = Fraction(text_val)
        return Decimal(f.numerator) / Decimal(f.denominator) / Decimal(100000)

    served_cogs_inr = frac_to_inr(totals["served_millipaise_exact"])
    gross_profit_inr = net_revenue_inr - served_cogs_inr
    expenses_inr = Decimal(totals["expenses_paise"]) / 100
    raw_waste_inr = Decimal(totals["raw_value"]) / 100000
    prep_waste_inr = frac_to_inr(totals["discard_millipaise_exact"])
    total_waste_inr = raw_waste_inr + prep_waste_inr
    shrinkage_inr = Decimal(totals["adjustment_value"]) / 100000
    operating_profit_inr = gross_profit_inr - expenses_inr - total_waste_inr - shrinkage_inr
    opening_stock_inr = Decimal(totals["opening_value"]) / 100000
    receipt_stock_inr = Decimal(totals["receipt_value"]) / 100000
    issue_stock_inr = Decimal(totals["issue_value"]) / 100000
    closing_stock_inr = Decimal(totals["closing_value"]) / 100000

    # Compute catering revenue independently from orders + lines + refunds
    _, order_rows = read_csv_rows(data_dir / "orders.csv")
    _, line_rows = read_csv_rows(data_dir / "line.csv")
    _, refund_rows = read_csv_rows(data_dir / "refund.csv")
    catering_order_ids = {r[1] for r in order_rows if r[5]}
    catering_line_ids = {r[1] for r in line_rows if r[2] in catering_order_ids}
    catering_gross = sum(int(r[6]) for r in line_rows if r[2] in catering_order_ids)
    catering_disc = sum(int(r[7]) for r in line_rows if r[2] in catering_order_ids)
    catering_ref = sum(int(r[4]) for r in refund_rows if r[2] in catering_line_ids)
    catering_rev_inr = Decimal(catering_gross - catering_disc - catering_ref) / 100
    restaurant_rev_inr = net_revenue_inr - catering_rev_inr

    recon_rows = [
        [
            "K01 · Gross Sales (excl. tax)",
            round(gross_inr, 2),
            "INR",
            "Sum of completed order line gross amounts",
        ],
        [
            "K30.discount · Allocated Discounts",
            round(discount_inr, 2),
            "INR",
            "Sum of order line discounts",
        ],
        [
            "K30.refund · Posted Refunds",
            round(refund_inr, 2),
            "INR",
            "Sum of posted tax-exclusive refunds",
        ],
        [
            "K03 · Net Revenue (K01 - Discounts - Refunds)",
            round(net_revenue_inr, 2),
            "INR",
            "Authoritative top-line hospitality revenue",
        ],
        [
            "  Restaurant Segment Revenue",
            round(restaurant_rev_inr, 2),
            "INR",
            "Dine-in, delivery, and takeaway net revenue",
        ],
        [
            "  Catering Segment Revenue",
            round(catering_rev_inr, 2),
            "INR",
            "Billed catering event net revenue",
        ],
        [
            "Tax Collected (GST)",
            round(tax_inr, 2),
            "INR",
            "Excluded from K03 net revenue per KPI contract",
        ],
        ["K04 · Completed Orders", totals["completed"], "orders", "Distinct fulfilled orders"],
        [
            "K30.cancelled · Cancelled Orders",
            report["rows"]["orders"] - totals["completed"],
            "orders",
            "Excluded from K01-K05",
        ],
        [
            "K07 · Food COGS (Served Batch Cost)",
            round(served_cogs_inr, 2),
            "INR",
            "FIFO lot cost of served portions",
        ],
        [
            "K08 · Gross Profit (K03 - K07)",
            round(gross_profit_inr, 2),
            "INR",
            "Gross profit after served food cost",
        ],
        [
            "K09 · Gross Margin (%)",
            float(round(100 * gross_profit_inr / net_revenue_inr, 2)),
            "%",
            "100 * K08 / K03",
        ],
        [
            "K33 · Operating & Event Expenses",
            round(expenses_inr, 2),
            "INR",
            "Labour, rent, utilities, and event transport",
        ],
        [
            "K13 · Total Food Waste Cost",
            round(total_waste_inr, 2),
            "INR",
            "Raw waste + prepared surplus waste",
        ],
        [
            "  Raw Waste Cost",
            round(raw_waste_inr, 2),
            "INR",
            "Spoilage, damage, prep, expired lot disposals",
        ],
        [
            "  Prepared Surplus Waste Cost",
            round(prep_waste_inr, 2),
            "INR",
            "Unserved batch portions cost",
        ],
        [
            "Inventory Shrinkage Expense",
            round(shrinkage_inr, 2),
            "INR",
            "Non-waste negative stock adjustments",
        ],
        [
            "K10 · Operating Profit",
            round(operating_profit_inr, 2),
            "INR",
            "K08 - Expenses - K13 - Shrinkage",
        ],
        [
            "K14/K22 · Opening Stock Value",
            round(opening_stock_inr, 2),
            "INR",
            "Opening inventory lots valuation",
        ],
        [
            "Purchases Received Stock Value",
            round(receipt_stock_inr, 2),
            "INR",
            "31,382 received purchase lots",
        ],
        [
            "Production Issues Stock Value",
            round(issue_stock_inr, 2),
            "INR",
            "340,936 FIFO batch issue movements",
        ],
        [
            "K14/K22 · Closing Stock Value",
            round(closing_stock_inr, 2),
            "INR",
            "Reconciles Opening + Receipts - Issues - Raw - Shrinkage",
        ],
        [
            "Delivered Catering Events",
            totals["delivered"],
            "events",
            "Completed catering events with actual guests",
        ],
        [
            "Cancelled Catering Events",
            totals["cancelled_events"],
            "events",
            "Cancelled prior to service",
        ],
        [
            "Registered Customers",
            report["rows"]["customer"],
            "customers",
            "Pseudonymous loyalty/identified profiles",
        ],
    ]
    add_kv_sheet(
        "Reconciliation_Summary",
        ["Measure / Control", "Value", "Unit", "Basis / Formula"],
        recon_rows,
        [44, 18, 12, 54],
    )

    # Helper to stream CSV tables into formatted worksheets
    def stream_table(
        csv_name: str,
        sheet_name: str,
        headers: list[str],
        transform_row,
        formats: list[str | None],
        widths: list[int],
    ):
        _, rows = read_csv_rows(data_dir / csv_name)
        ws = wb.create_sheet(title=sheet_name)
        ws.freeze_panes = "A2"
        for idx, w in enumerate(widths, 1):
            col_letter = chr(64 + idx) if idx <= 26 else f"A{chr(64 + idx - 26)}"
            ws.column_dimensions[col_letter].width = w
        ws.append([cell(ws, h, header=True) for h in headers])
        count = 0
        for r in rows:
            vals = transform_row(r)
            if count < 50000 and any(formats):
                ws.append(
                    [
                        cell(ws, v, num_format=fmt) if fmt and v is not None else v
                        for v, fmt in zip(vals, formats, strict=True)
                    ]
                )
            else:
                ws.append(vals)
            count += 1
        end_col = chr(64 + len(headers)) if len(headers) <= 26 else "Z"
        ws.auto_filter.ref = f"A1:{end_col}{count + 1}"
        sheet_counts[sheet_name] = count

    # 4-29: Stream every source table cleanly
    stream_table(
        "outlet.csv",
        "Outlets",
        ["outlet_id", "outlet_name"],
        lambda r: [int(r[1]), r[2]],
        [INT_FMT, None],
        [12, 30],
    )
    stream_table(
        "unit.csv",
        "Units",
        ["unit_id", "symbol"],
        lambda r: [int(r[1]), r[2]],
        [INT_FMT, None],
        [12, 14],
    )
    stream_table(
        "category.csv",
        "Menu_Categories",
        ["category_id", "category_name"],
        lambda r: [int(r[1]), r[2]],
        [INT_FMT, None],
        [14, 28],
    )

    def dish_row(r):
        did = int(r[1])
        prov, ref_p = PROVENANCE_BY_DISH_ID[did]
        return [
            did,
            r[2],
            int(r[3]),
            float(paise_to_inr(r[4])),
            prov,
            float(ref_p) if ref_p is not None else None,
        ]

    stream_table(
        "dish.csv",
        "Menu_Items",
        [
            "dish_id",
            "dish_name",
            "category_id",
            "unit_price_inr",
            "provenance",
            "verified_ref_price_inr",
        ],
        dish_row,
        [INT_FMT, None, INT_FMT, INR_FMT, None, INR_FMT],
        [10, 30, 14, 16, 26, 22],
    )
    stream_table(
        "ingredient.csv",
        "Ingredients",
        ["ingredient_id", "ingredient_name", "unit_id"],
        lambda r: [int(r[1]), r[2], int(r[3])],
        [INT_FMT, None, INT_FMT],
        [14, 24, 10],
    )
    stream_table(
        "recipe.csv",
        "Recipes",
        ["recipe_id", "dish_id", "valid_from", "yield_portions"],
        lambda r: [int(r[1]), int(r[2]), date.fromisoformat(r[3]), int(r[4])],
        [INT_FMT, INT_FMT, DATE_FMT, INT_FMT],
        [12, 10, 14, 16],
    )
    stream_table(
        "part.csv",
        "Recipe_Ingredients",
        ["part_id", "recipe_id", "ingredient_id", "qty", "unit_id"],
        lambda r: [int(r[1]), int(r[2]), int(r[3]), int(r[4]), int(r[5])],
        [INT_FMT, INT_FMT, INT_FMT, INT_FMT, INT_FMT],
        [10, 12, 14, 12, 10],
    )
    stream_table(
        "supplier.csv",
        "Suppliers",
        ["supplier_id", "supplier_code"],
        lambda r: [int(r[1]), r[2]],
        [INT_FMT, None],
        [12, 24],
    )
    stream_table(
        "customer.csv",
        "Customers",
        ["customer_id", "pseudonym"],
        lambda r: [int(r[1]), r[2]],
        [INT_FMT, None],
        [14, 18],
    )
    stream_table(
        "policy.csv",
        "Stock_Policies",
        [
            "policy_id",
            "outlet_id",
            "ingredient_id",
            "supplier_id",
            "pack_qty",
            "safety_qty",
            "lead_days",
        ],
        lambda r: [int(r[1]), int(r[2]), int(r[3]), int(r[4]), int(r[5]), int(r[6]), int(r[7])],
        [INT_FMT] * 7,
        [12, 12, 14, 12, 12, 12, 12],
    )
    stream_table(
        "purchase.csv",
        "Purchases",
        ["purchase_id", "policy_id", "ordered_on", "due_on", "qty", "unit_cost_inr"],
        lambda r: [
            int(r[1]),
            int(r[2]),
            date.fromisoformat(r[3]),
            date.fromisoformat(r[4]),
            int(r[5]),
            float(mp_to_inr(r[6])),
        ],
        [INT_FMT, INT_FMT, DATE_FMT, DATE_FMT, INT_FMT, INR_FMT],
        [12, 12, 14, 14, 12, 16],
    )
    stream_table(
        "lot.csv",
        "Stock_Lots",
        [
            "lot_id",
            "policy_id",
            "purchase_id",
            "received_at",
            "expiry_date",
            "qty",
            "unit_cost_inr",
        ],
        lambda r: [
            int(r[1]),
            int(r[2]),
            int(r[3]) if r[3] else None,
            r[4],
            date.fromisoformat(r[5]),
            int(r[6]),
            float(mp_to_inr(r[7])),
        ],
        [INT_FMT, INT_FMT, INT_FMT, None, DATE_FMT, INT_FMT, INR_FMT],
        [12, 12, 12, 20, 14, 12, 16],
    )
    stream_table(
        "movement.csv",
        "Inventory_Movements",
        ["movement_id", "lot_id", "effective_at", "kind", "signed_qty", "batch_id"],
        lambda r: [int(r[1]), int(r[2]), r[3], r[4], int(r[5]), int(r[6]) if r[6] else None],
        [INT_FMT, INT_FMT, None, None, INT_FMT, INT_FMT],
        [14, 12, 20, 14, 14, 12],
    )
    stream_table(
        "adjustment.csv",
        "Stock_Adjustments",
        ["adjustment_id", "movement_id", "reason"],
        lambda r: [int(r[1]), int(r[2]), r[3]],
        [INT_FMT, INT_FMT, None],
        [14, 14, 18],
    )
    stream_table(
        "closing.csv",
        "Closing_Balances",
        ["closing_id", "policy_id", "closing_qty"],
        lambda r: [int(r[1]), int(r[2]), int(r[3])],
        [INT_FMT, INT_FMT, INT_FMT],
        [12, 12, 14],
    )
    stream_table(
        "event.csv",
        "Catering_Events",
        [
            "event_id",
            "outlet_id",
            "customer_id",
            "booked_on",
            "service_date",
            "decided_on",
            "event_type",
            "expected_guests",
            "actual_guests",
            "status",
            "quote_inr",
        ],
        lambda r: [
            int(r[1]),
            int(r[2]),
            int(r[3]),
            date.fromisoformat(r[4]),
            date.fromisoformat(r[5]),
            date.fromisoformat(r[6]),
            r[7],
            int(r[8]),
            int(r[9]) if r[9] else None,
            r[10],
            float(paise_to_inr(r[11])),
        ],
        [
            INT_FMT,
            INT_FMT,
            INT_FMT,
            DATE_FMT,
            DATE_FMT,
            DATE_FMT,
            None,
            INT_FMT,
            INT_FMT,
            None,
            INR_FMT,
        ],
        [10, 10, 12, 13, 13, 13, 14, 16, 14, 12, 16],
    )
    stream_table(
        "event_menu.csv",
        "Catering_Event_Menus",
        ["id", "event_id", "dish_id", "planned_portions"],
        lambda r: [int(r[1]), int(r[2]), int(r[3]), int(r[4])],
        [INT_FMT] * 4,
        [10, 10, 10, 16],
    )
    stream_table(
        "reservation.csv",
        "Event_Reservations",
        ["reservation_id", "event_id", "ingredient_id", "reserved_qty", "status"],
        lambda r: [int(r[1]), int(r[2]), int(r[3]), int(r[4]), r[5]],
        [INT_FMT, INT_FMT, INT_FMT, INT_FMT, None],
        [14, 10, 14, 14, 12],
    )
    stream_table(
        "orders.csv",
        "Sales_Orders",
        [
            "order_id",
            "outlet_id",
            "ordered_at",
            "customer_id",
            "event_id",
            "channel",
            "status",
            "gross_inr",
            "discount_inr",
            "tax_inr",
            "amount_due_inr",
        ],
        lambda r: [
            int(r[1]),
            int(r[2]),
            r[3],
            int(r[4]) if r[4] else None,
            int(r[5]) if r[5] else None,
            r[6],
            r[7],
            float(paise_to_inr(r[8])),
            float(paise_to_inr(r[9])),
            float(paise_to_inr(r[10])),
            float(paise_to_inr(r[11])),
        ],
        [INT_FMT, INT_FMT, None, INT_FMT, INT_FMT, None, None, INR_FMT, INR_FMT, INR_FMT, INR_FMT],
        [10, 10, 18, 12, 10, 12, 12, 14, 14, 14, 16],
    )
    stream_table(
        "line.csv",
        "Sales_Order_Lines",
        [
            "line_id",
            "order_id",
            "dish_id",
            "qty",
            "unit_price_inr",
            "gross_inr",
            "discount_inr",
            "tax_inr",
        ],
        lambda r: [
            int(r[1]),
            int(r[2]),
            int(r[3]),
            int(r[4]),
            float(paise_to_inr(r[5])),
            float(paise_to_inr(r[6])),
            float(paise_to_inr(r[7])),
            float(paise_to_inr(r[8])),
        ],
        [INT_FMT, INT_FMT, INT_FMT, INT_FMT, INR_FMT, INR_FMT, INR_FMT, INR_FMT],
        [10, 10, 10, 8, 16, 14, 14, 14],
    )

    # Discounts & Refunds combined worksheet
    concession_rows = []
    for r in order_rows:
        disc = int(r[9])
        if disc > 0:
            concession_rows.append(["order_discount", int(r[1]), r[3], paise_to_inr(r[9]), r[7]])
    for r in refund_rows:
        concession_rows.append(["line_refund", int(r[2]), r[3], paise_to_inr(r[4]), r[5]])
    add_kv_sheet(
        "Discounts_and_Refunds",
        ["concession_type", "order_or_line_id", "timestamp", "amount_inr", "status"],
        concession_rows,
        [18, 18, 20, 16, 14],
    )

    stream_table(
        "batch.csv",
        "Prep_Batches",
        [
            "batch_id",
            "recipe_id",
            "outlet_id",
            "prepared_at",
            "event_id",
            "prepared_portions",
            "food_cost_inr",
        ],
        lambda r: [
            int(r[1]),
            int(r[2]),
            int(r[3]),
            r[4],
            int(r[5]) if r[5] else None,
            int(r[6]),
            float(mp_to_inr(r[7])),
        ],
        [INT_FMT, INT_FMT, INT_FMT, None, INT_FMT, INT_FMT, INR_FMT],
        [10, 10, 10, 18, 10, 18, 16],
    )
    stream_table(
        "serving.csv",
        "Servings",
        ["serving_id", "batch_id", "line_id", "qty"],
        lambda r: [int(r[1]), int(r[2]), int(r[3]), int(r[4])],
        [INT_FMT] * 4,
        [12, 10, 10, 10],
    )
    stream_table(
        "waste.csv",
        "Waste_Records",
        ["waste_id", "occurred_at", "movement_id", "batch_id", "qty", "unit", "reason", "cost_inr"],
        lambda r: [
            int(r[1]),
            r[2],
            int(r[3]) if r[3] else None,
            int(r[4]) if r[4] else None,
            int(r[5]),
            r[6],
            r[7],
            float(Decimal(r[8]) / Decimal(r[9]) / Decimal(100000)),
        ],
        [INT_FMT, None, INT_FMT, INT_FMT, INT_FMT, None, None, INR_FMT],
        [10, 18, 14, 10, 10, 10, 14, 14],
    )
    stream_table(
        "expense.csv",
        "Operating_Expenses",
        ["expense_id", "outlet_id", "incurred_on", "event_id", "kind", "amount_inr"],
        lambda r: [
            int(r[1]),
            int(r[2]),
            date.fromisoformat(r[3]),
            int(r[4]) if r[4] else None,
            r[5],
            float(paise_to_inr(r[6])),
        ],
        [INT_FMT, INT_FMT, DATE_FMT, INT_FMT, None, INR_FMT],
        [12, 10, 14, 10, 14, 16],
    )
    stream_table(
        "coverage.csv",
        "Daily_Coverage",
        ["coverage_id", "outlet_id", "business_date", "state", "promotion_pct"],
        lambda r: [int(r[1]), int(r[2]), date.fromisoformat(r[3]), r[4], int(r[5])],
        [INT_FMT, INT_FMT, DATE_FMT, None, INT_FMT],
        [12, 10, 14, 12, 14],
    )
    stream_table(
        "rejected.csv",
        "Rejected_Requests",
        ["rejected_id", "outlet_id", "requested_at", "dish_id", "qty", "reason"],
        lambda r: [int(r[1]), int(r[2]), r[3], int(r[4]), int(r[5]), r[6]],
        [INT_FMT, INT_FMT, None, INT_FMT, INT_FMT, None],
        [12, 10, 18, 10, 10, 14],
    )

    wb.save(out_xlsx)

    workbook_sha = digest(out_xlsx)
    manifest = {
        "workbook_path": str(out_xlsx.relative_to(ROOT)),
        "workbook_sha256": workbook_sha,
        "workbook_bytes": out_xlsx.stat().st_size,
        "dataset_id": meta["dataset_id"],
        "manifest_hash": hashlib.sha256((data_dir / "manifest.json").read_bytes()).hexdigest(),
        "date_coverage": meta["date_coverage"],
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "worksheet_row_counts": sheet_counts,
        "reconciliation": {
            "gross_sales_inr": str(round(gross_inr, 2)),
            "discounts_inr": str(round(discount_inr, 2)),
            "refunds_inr": str(round(refund_inr, 2)),
            "net_revenue_inr": str(round(net_revenue_inr, 2)),
            "restaurant_revenue_inr": str(round(restaurant_rev_inr, 2)),
            "catering_revenue_inr": str(round(catering_rev_inr, 2)),
            "tax_inr": str(round(tax_inr, 2)),
            "completed_orders": totals["completed"],
            "cancelled_orders": report["rows"]["orders"] - totals["completed"],
            "served_cogs_inr": str(round(served_cogs_inr, 2)),
            "gross_profit_inr": str(round(gross_profit_inr, 2)),
            "expenses_inr": str(round(expenses_inr, 2)),
            "waste_cost_inr": str(round(total_waste_inr, 2)),
            "shrinkage_inr": str(round(shrinkage_inr, 2)),
            "operating_profit_inr": str(round(operating_profit_inr, 2)),
            "opening_stock_inr": str(round(opening_stock_inr, 2)),
            "receipt_stock_inr": str(round(receipt_stock_inr, 2)),
            "closing_stock_inr": str(round(closing_stock_inr, 2)),
        },
    }
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA / "generated" / "chinar")
    parser.add_argument(
        "--out", type=Path, default=ROOT / "artifacts" / "Chinar_Hospitality_Business_Data.xlsx"
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "artifacts" / "Chinar_Hospitality_Workbook_Manifest.json",
    )
    args = parser.parse_args()
    info = build_workbook(args.data, args.out, args.manifest)
    print(
        "Workbook written:",
        info["workbook_path"],
        "sha256=",
        info["workbook_sha256"],
        "bytes=",
        info["workbook_bytes"],
        "sheets=",
        len(info["worksheet_row_counts"]),
    )
