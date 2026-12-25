"""Deterministic builder for the editable Chinar Power BI Project.

Generates PBIP, PBIR, and TMDL project files.
"""

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POWERBI_DIR = ROOT / "powerbi"
PROJECT_NAME = "Chinar_Hospitality_Analytics"

# Official Microsoft Fabric / Power BI JSON Schema URIs
SCHEMA_PBIP = "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json"
SCHEMA_PLATFORM = "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json"
SCHEMA_PBISM = "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.1.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json"
SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.5.0/schema.json"

CURRENCY_FMT = '"₹"#,##,##0.00'
CURRENCY_INT_FMT = '"₹"#,##,##0'
INT_FMT = "#,##0"
PCT_FMT = "0.00%"
DEC_FMT = "#,##0.00"

# Exact view schema aligned with backend/alembic/versions/0007_bi_reporting_views.sql
TABLES_SPEC: list[dict] = [
    {
        "name": "v_bi_dim_dataset",
        "cols": [
            ("dataset_id", "string", True, None),
            ("name", "string", False, None),
            ("source_type", "string", False, None),
            ("version", "string", False, None),
            ("currency", "string", False, None),
            ("timezone", "string", False, None),
            ("units", "string", False, None),
            ("revision", "int64", False, None),
            ("status", "string", False, None),
            ("source_at", "dateTime", False, None),
            ("limitations", "string", False, None),
            ("coverage_start", "dateTime", False, None),
            ("coverage_end", "dateTime", False, None),
        ],
    },
    {
        "name": "v_bi_dim_date",
        "data_category": "Time",
        "cols": [
            ("dataset_id", "string", False, None),
            ("date_key", "dateTime", True, "dd MMM yyyy"),
            ("year", "int64", False, None),
            ("quarter", "int64", False, None),
            ("month_num", "int64", False, None),
            ("year_month", "string", False, None),
            ("month_label", "string", False, None, "year_month"),
            ("week_start", "dateTime", False, "dd MMM yyyy"),
            ("iso_weekday", "int64", False, None),
            ("weekday_name", "string", False, None, "iso_weekday"),
            ("is_weekend", "boolean", False, None),
        ],
    },
    {
        "name": "v_bi_dim_outlet",
        "cols": [
            ("dataset_id", "string", False, None),
            ("outlet_id", "int64", True, None),
            ("outlet_name", "string", False, None),
            ("timezone", "string", False, None),
        ],
    },
    {
        "name": "v_bi_dim_category",
        "cols": [
            ("dataset_id", "string", False, None),
            ("category_id", "int64", True, None),
            ("category_name", "string", False, None),
        ],
    },
    {
        "name": "v_bi_dim_dish",
        "cols": [
            ("dataset_id", "string", False, None),
            ("dish_id", "int64", True, None),
            ("dish_name", "string", False, None),
            ("category_id", "int64", False, None),
            ("category_name", "string", False, None),
            ("serving_unit", "string", False, None),
            ("unit_price", "decimal", False, CURRENCY_FMT),
            ("dish_revision", "int64", False, None),
        ],
    },
    {
        "name": "v_bi_dim_ingredient",
        "cols": [
            ("dataset_id", "string", False, None),
            ("ingredient_id", "int64", True, None),
            ("ingredient_name", "string", False, None),
            ("material_kind", "string", False, None),
            ("unit_id", "int64", False, None),
            ("unit_symbol", "string", False, None),
        ],
    },
    {
        "name": "v_bi_fact_sales_orders",
        "cols": [
            ("dataset_id", "string", False, None),
            ("order_id", "int64", True, None),
            ("ticket_key", "string", False, None),
            ("outlet_id", "int64", False, None),
            ("customer_id", "int64", False, None),
            ("event_id", "int64", False, None),
            ("business_date", "dateTime", False, "dd MMM yyyy"),
            ("ordered_on", "dateTime", False, "dd MMM yyyy"),
            ("local_hour", "int64", False, None),
            ("segment", "string", False, None),
            ("channel", "string", False, None),
            ("status", "string", False, None),
            ("completed_order_count", "int64", False, INT_FMT),
            ("cancelled_order_count", "int64", False, INT_FMT),
            ("line_count", "int64", False, INT_FMT),
            ("portions_sold", "decimal", False, DEC_FMT),
            ("gross_amount", "decimal", False, CURRENCY_FMT),
            ("discount_amount", "decimal", False, CURRENCY_FMT),
            ("tax_amount", "decimal", False, CURRENCY_FMT),
            ("refund_amount", "decimal", False, CURRENCY_FMT),
            ("net_revenue", "decimal", False, CURRENCY_FMT),
            ("served_food_cost", "decimal", False, CURRENCY_FMT),
            ("gross_profit", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_sales_lines",
        "cols": [
            ("dataset_id", "string", False, None),
            ("line_id", "int64", True, None),
            ("order_id", "int64", False, None),
            ("outlet_id", "int64", False, None),
            ("customer_id", "int64", False, None),
            ("event_id", "int64", False, None),
            ("business_date", "dateTime", False, "dd MMM yyyy"),
            ("ordered_on", "dateTime", False, "dd MMM yyyy"),
            ("local_hour", "int64", False, None),
            ("segment", "string", False, None),
            ("channel", "string", False, None),
            ("order_status", "string", False, None),
            ("dish_id", "int64", False, None),
            ("category_id", "int64", False, None),
            ("qty", "decimal", False, DEC_FMT),
            ("unit_price", "decimal", False, CURRENCY_FMT),
            ("gross_amount", "decimal", False, CURRENCY_FMT),
            ("discount_amount", "decimal", False, CURRENCY_FMT),
            ("tax_amount", "decimal", False, CURRENCY_FMT),
            ("refund_amount", "decimal", False, CURRENCY_FMT),
            ("net_revenue", "decimal", False, CURRENCY_FMT),
            ("served_food_cost", "decimal", False, CURRENCY_FMT),
            ("gross_profit", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_inventory_lots",
        "cols": [
            ("dataset_id", "string", False, None),
            ("lot_id", "int64", True, None),
            ("policy_id", "int64", False, None),
            ("outlet_id", "int64", False, None),
            ("ingredient_id", "int64", False, None),
            ("supplier_id", "int64", False, None),
            ("received_on", "dateTime", False, "dd MMM yyyy"),
            ("expiry_date", "dateTime", False, "dd MMM yyyy"),
            ("as_of_date", "dateTime", False, "dd MMM yyyy"),
            ("received_qty", "decimal", False, DEC_FMT),
            ("closing_qty", "decimal", False, DEC_FMT),
            ("is_expired", "boolean", False, None),
            ("usable_qty", "decimal", False, DEC_FMT),
            ("unit_cost", "decimal", False, CURRENCY_FMT),
            ("closing_value", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_inventory_movements",
        "cols": [
            ("dataset_id", "string", False, None),
            ("movement_id", "int64", True, None),
            ("outlet_id", "int64", False, None),
            ("ingredient_id", "int64", False, None),
            ("lot_id", "int64", False, None),
            ("effective_date", "dateTime", False, "dd MMM yyyy"),
            ("effective_at", "dateTime", False, None),
            ("kind", "string", False, None),
            ("basis_kind", "string", False, None),
            ("signed_qty", "decimal", False, DEC_FMT),
            ("unit_cost", "decimal", False, CURRENCY_FMT),
            ("valued_amount", "decimal", False, CURRENCY_FMT),
            ("batch_id", "int64", False, None),
            ("segment", "string", False, None),
        ],
    },
    {
        "name": "v_bi_fact_catering_events",
        "cols": [
            ("dataset_id", "string", False, None),
            ("event_id", "int64", True, None),
            ("outlet_id", "int64", False, None),
            ("customer_id", "int64", False, None),
            ("booking_date", "dateTime", False, "dd MMM yyyy"),
            ("decision_date", "dateTime", False, "dd MMM yyyy"),
            ("service_date", "dateTime", False, "dd MMM yyyy"),
            ("event_type", "string", False, None),
            ("status", "string", False, None),
            ("expected_guests", "int64", False, INT_FMT),
            ("actual_guests", "int64", False, INT_FMT),
            ("guest_variance", "int64", False, INT_FMT),
            ("quote", "decimal", False, CURRENCY_FMT),
            ("bill_count", "int64", False, INT_FMT),
            ("discount_amount", "decimal", False, CURRENCY_FMT),
            ("refund_amount", "decimal", False, CURRENCY_FMT),
            ("billed_revenue", "decimal", False, CURRENCY_FMT),
            ("served_food_cost", "decimal", False, CURRENCY_FMT),
            ("prepared_loss_cost", "decimal", False, CURRENCY_FMT),
            ("direct_expense_amount", "decimal", False, CURRENCY_FMT),
            ("direct_total_cost", "decimal", False, CURRENCY_FMT),
            ("event_contribution", "decimal", False, CURRENCY_FMT),
            ("revenue_per_guest", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_waste",
        "cols": [
            ("dataset_id", "string", False, None),
            ("waste_id", "int64", True, None),
            ("occurred_date", "dateTime", False, "dd MMM yyyy"),
            ("occurred_at", "datetimezone", False, None),
            ("outlet_id", "int64", False, None),
            ("stage", "string", False, None),
            ("reason", "string", False, None),
            ("ingredient_id", "int64", False, None),
            ("dish_id", "int64", False, None),
            ("event_id", "int64", False, None),
            ("qty", "decimal", False, DEC_FMT),
            ("unit", "string", False, None),
            ("waste_cost_inr", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_expenses",
        "cols": [
            ("dataset_id", "string", False, None),
            ("expense_id", "int64", True, None),
            ("outlet_id", "int64", False, None),
            ("incurred_on", "dateTime", False, "dd MMM yyyy"),
            ("event_id", "int64", False, None),
            ("kind", "string", False, None),
            ("entry_type", "string", False, None),
            ("signed_amount", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_shrinkage",
        "cols": [
            ("dataset_id", "string", False, None),
            ("movement_id", "int64", True, None),
            ("outlet_id", "int64", False, None),
            ("ingredient_id", "int64", False, None),
            ("lot_id", "int64", False, None),
            ("effective_date", "dateTime", False, "dd MMM yyyy"),
            ("reason", "string", False, None),
            ("signed_qty", "decimal", False, DEC_FMT),
            ("unit_cost", "decimal", False, CURRENCY_FMT),
            ("shrinkage_cost_inr", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_fact_forecasts",
        "cols": [
            ("dataset_id", "string", False, None),
            ("forecast_run_id", "int64", False, None),
            ("model_run_id", "int64", False, None),
            ("revision", "int64", False, None),
            ("is_current", "boolean", False, None),
            ("series", "string", False, None),
            ("outlet_id", "int64", False, None),
            ("dish_id", "int64", False, None),
            ("target", "string", False, None),
            ("grain", "string", False, None),
            ("segment", "string", False, None),
            ("model", "string", False, None),
            ("unit", "string", False, None),
            ("origin", "dateTime", False, "dd MMM yyyy"),
            ("horizon", "int64", False, None),
            ("created_at", "datetimezone", False, None),
            ("forecast_date", "dateTime", False, "dd MMM yyyy"),
            ("predicted_value", "decimal", False, DEC_FMT),
        ],
    },
    {
        "name": "v_bi_fact_customer_segments",
        "cols": [
            ("dataset_id", "string", False, None),
            ("segment_run_id", "int64", False, None),
            ("revision", "int64", False, None),
            ("is_current", "boolean", False, None),
            ("start_date", "dateTime", False, "dd MMM yyyy"),
            ("cutoff", "dateTime", False, "dd MMM yyyy"),
            ("outcome", "string", False, None),
            ("created_at", "datetimezone", False, None),
            ("chosen_k", "int64", False, None),
            ("population", "int64", False, INT_FMT),
            ("cluster_id", "int64", False, None),
            ("cluster_label", "string", False, None),
            ("customer_count", "int64", False, INT_FMT),
            ("cluster_revenue", "decimal", False, CURRENCY_FMT),
            ("avg_recency_days", "decimal", False, DEC_FMT),
            ("avg_frequency", "decimal", False, DEC_FMT),
            ("avg_monetary", "decimal", False, CURRENCY_FMT),
        ],
    },
    {
        "name": "v_bi_reconciliation_summary",
        "cols": [
            ("dataset_id", "string", True, None),
            ("name", "string", False, None),
            ("revision", "int64", False, None),
            ("currency", "string", False, None),
            ("coverage_start", "dateTime", False, "dd MMM yyyy"),
            ("coverage_end", "dateTime", False, "dd MMM yyyy"),
            ("completed_orders", "int64", False, INT_FMT),
            ("cancelled_orders", "int64", False, INT_FMT),
            ("gross_sales_inr", "decimal", False, CURRENCY_FMT),
            ("discounts_inr", "decimal", False, CURRENCY_FMT),
            ("refunds_inr", "decimal", False, CURRENCY_FMT),
            ("net_revenue_inr", "decimal", False, CURRENCY_FMT),
            ("served_cogs_inr", "decimal", False, CURRENCY_FMT),
            ("gross_profit_inr", "decimal", False, CURRENCY_FMT),
            ("expenses_inr", "decimal", False, CURRENCY_FMT),
            ("waste_cost_inr", "decimal", False, CURRENCY_FMT),
            ("shrinkage_inr", "decimal", False, CURRENCY_FMT),
            ("operating_profit_inr", "decimal", False, CURRENCY_FMT),
            ("closing_stock_inr", "decimal", False, CURRENCY_FMT),
        ],
    },
]

RELATIONSHIPS: list[tuple[str, str, str, bool]] = [
    (
        "SalesOrders_To_Date",
        "v_bi_fact_sales_orders.business_date",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "SalesOrders_To_Outlet",
        "v_bi_fact_sales_orders.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "SalesLines_To_Date",
        "v_bi_fact_sales_lines.business_date",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "SalesLines_To_Outlet",
        "v_bi_fact_sales_lines.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "SalesLines_To_Dish",
        "v_bi_fact_sales_lines.dish_id",
        "v_bi_dim_dish.dish_id",
        True,
    ),
    (
        "SalesLines_To_Category",
        "v_bi_fact_sales_lines.category_id",
        "v_bi_dim_category.category_id",
        True,
    ),
    (
        "InventoryLots_To_Outlet",
        "v_bi_fact_inventory_lots.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "InventoryLots_To_Ingredient",
        "v_bi_fact_inventory_lots.ingredient_id",
        "v_bi_dim_ingredient.ingredient_id",
        True,
    ),
    (
        "Movements_To_Date",
        "v_bi_fact_inventory_movements.effective_date",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "Movements_To_Outlet",
        "v_bi_fact_inventory_movements.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "Movements_To_Ingredient",
        "v_bi_fact_inventory_movements.ingredient_id",
        "v_bi_dim_ingredient.ingredient_id",
        True,
    ),
    (
        "Events_To_Date",
        "v_bi_fact_catering_events.service_date",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "Events_To_Outlet",
        "v_bi_fact_catering_events.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    ("Waste_To_Date", "v_bi_fact_waste.occurred_date", "v_bi_dim_date.date_key", True),
    ("Waste_To_Outlet", "v_bi_fact_waste.outlet_id", "v_bi_dim_outlet.outlet_id", True),
    (
        "Waste_To_Ingredient",
        "v_bi_fact_waste.ingredient_id",
        "v_bi_dim_ingredient.ingredient_id",
        True,
    ),
    ("Waste_To_Dish", "v_bi_fact_waste.dish_id", "v_bi_dim_dish.dish_id", True),
    (
        "Expenses_To_Date",
        "v_bi_fact_expenses.incurred_on",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "Expenses_To_Outlet",
        "v_bi_fact_expenses.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "Shrinkage_To_Date",
        "v_bi_fact_shrinkage.effective_date",
        "v_bi_dim_date.date_key",
        True,
    ),
    (
        "Shrinkage_To_Outlet",
        "v_bi_fact_shrinkage.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    (
        "Shrinkage_To_Ingredient",
        "v_bi_fact_shrinkage.ingredient_id",
        "v_bi_dim_ingredient.ingredient_id",
        True,
    ),
    (
        "Forecasts_To_Date",
        "v_bi_fact_forecasts.forecast_date",
        "v_bi_dim_date.date_key",
        False,
    ),
    (
        "Forecasts_To_Outlet",
        "v_bi_fact_forecasts.outlet_id",
        "v_bi_dim_outlet.outlet_id",
        True,
    ),
    ("Forecasts_To_Dish", "v_bi_fact_forecasts.dish_id", "v_bi_dim_dish.dish_id", True),
]

PQ_TYPE_MAP = {
    "string": "type text",
    "int64": "Int64.Type",
    "decimal": "Currency.Type",
    "dateTime": "type date",
    "datetimezone": "type datetimezone",
    "boolean": "type logical",
}


def _det_uuid(seed: str) -> str:
    import hashlib

    h = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def _col_expr(entity: str, prop: str) -> dict:
    return {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
    }


def _meas_expr(prop: str) -> dict:
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": "_Measures"}},
                "Property": prop,
            }
        },
        "queryRef": f"_Measures.{prop}",
        "nativeQueryRef": prop,
    }


def _lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def _card_objects(accent_hex: str = "#702B3B", label_size: int = 24) -> dict:
    return {
        "labels": [
            {
                "properties": {
                    "color": {"solid": {"color": _lit(f"'{accent_hex}'")}},
                    "fontSize": _lit(f"{label_size}D"),
                    "fontFamily": _lit("'Plus Jakarta Sans'"),
                }
            }
        ],
        "categoryLabels": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#5E534D'")}},
                    "fontSize": _lit("10D"),
                    "fontFamily": _lit("'Plus Jakarta Sans'"),
                }
            }
        ],
    }


def _container_objects(title: str | None = None, show_tooltip: bool = True) -> dict:
    objs: dict = {
        "background": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#FFFDFA'")}},
                    "transparency": _lit("0D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit("'#E2D9C8'")}},
                    "radius": _lit("12D"),
                    "width": _lit("1D"),
                }
            }
        ],
        "dropShadow": [{"properties": {"show": _lit("false")}}],
        "visualTooltip": [
            {
                "properties": {
                    "show": _lit("true" if show_tooltip else "false"),
                    **(
                        {
                            "type": _lit("'ReportPage'"),
                            "section": _lit("'tooltipSummary'"),
                        }
                        if show_tooltip
                        else {}
                    ),
                }
            }
        ],
    }
    if title is not None:
        objs["title"] = [
            {
                "properties": {
                    "show": _lit("true"),
                    "text": _lit(f"'{title}'"),
                    "fontColor": {"solid": {"color": _lit("'#211C1A'")}},
                    "fontSize": _lit("12D"),
                    "fontFamily": _lit("'Cormorant Garamond'"),
                    "bold": _lit("true"),
                }
            }
        ]
    else:
        objs["title"] = [{"properties": {"show": _lit("false")}}]
    return objs


def _make_visual(
    page_id: str,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab: int,
    visual_type: str,
    query_state: dict | None = None,
    *,
    title: str | None = None,
    objects: dict | None = None,
    sync_group: str | None = None,
    tooltip_report_page: bool = False,
    filter_config: dict | None = None,
) -> dict:
    vis: dict = {
        "visualType": visual_type,
        "drillFilterOtherVisuals": True,
    }
    if query_state is not None:
        vis["query"] = {"queryState": query_state}
    if objects:
        vis["objects"] = objects
    if sync_group:
        vis["syncGroup"] = {
            "groupName": sync_group,
            "fieldChanges": True,
            "filterChanges": True,
        }
    vis["visualContainerObjects"] = _container_objects(
        title, show_tooltip=tooltip_report_page
    )
    payload: dict = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {
            "x": x,
            "y": y,
            "z": z,
            "height": h,
            "width": w,
            "tabOrder": tab,
        },
        "visual": vis,
    }
    if filter_config:
        payload["filterConfig"] = filter_config
    return payload


def _textbox(
    page_id: str,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab: int,
    text_val: str,
    *,
    font_size: str = "16pt",
    bold: bool = True,
    color: str = "#211C1A",
    font_family: str = "Cormorant Garamond",
    bg_hex: str | None = None,
    border: bool = False,
) -> dict:
    bg_obj = (
        [
            {
                "properties": {
                    "show": _lit("true"),
                    "color": {"solid": {"color": _lit(f"'{bg_hex}'")}},
                    "transparency": _lit("0D"),
                }
            }
        ]
        if bg_hex
        else [{"properties": {"show": _lit("false")}}]
    )
    bdr_obj = [
        {
            "properties": {
                "show": _lit("true" if border else "false"),
                "color": {"solid": {"color": _lit("'#E2D9C8'")}},
                "radius": _lit("10D"),
            }
        }
    ]
    return {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": tab},
        "visual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": text_val,
                                            "textStyle": {
                                                "fontFamily": font_family,
                                                "fontSize": font_size,
                                                "fontWeight": "bold"
                                                if bold
                                                else "normal",
                                                "color": color,
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
            "visualContainerObjects": {
                "background": bg_obj,
                "border": bdr_obj,
                "title": [{"properties": {"show": _lit("false")}}],
            },
        },
    }


def _slicer(
    page_id: str,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab: int,
    entity: str,
    prop: str,
    title: str,
    sync: str,
) -> dict:
    return _make_visual(
        page_id,
        name,
        x,
        y,
        w,
        h,
        z,
        tab,
        "slicer",
        {"Values": {"projections": [_col_expr(entity, prop) | {"active": True}]}},
        title=None,
        sync_group=sync,
        objects={
            "data": [{"properties": {"mode": _lit("'Dropdown'")}}],
            "header": [
                {
                    "properties": {
                        "show": _lit("true"),
                        "text": _lit(f"'{title}'"),
                        "fontSize": _lit("8.5D"),
                    }
                }
            ],
        },
    )


def _page_navigator(page_id: str) -> dict:
    """Create a horizontal Power BI native pageNavigator visual bar."""
    return {
        "$schema": SCHEMA_VISUAL,
        "name": f"{page_id}_nav_pages",
        "position": {
            "x": 20,
            "y": 54,
            "z": 5,
            "height": 34,
            "width": 1240,
            "tabOrder": 40,
        },
        "visual": {
            "visualType": "pageNavigator",
            "drillFilterOtherVisuals": False,
            "objects": {
                "pages": [
                    {
                        "properties": {
                            "showHiddenPages": _lit("false"),
                            "showTooltipPages": _lit("false"),
                            "showDrillthroughPages": _lit("false"),
                        }
                    }
                ],
                "layout": [
                    {
                        "properties": {
                            "orientation": _lit("0D"),
                            "cellPadding": _lit("2D"),
                        }
                    }
                ],
                "shape": [
                    {
                        "properties": {
                            "tileShape": _lit("'roundedRectangle'"),
                            "roundEdge": _lit("8D"),
                        }
                    }
                ],
                "fill": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "fillColor": {"solid": {"color": _lit("'#FFFDFA'")}},
                            "transparency": _lit("0D"),
                        },
                        "selector": {"id": "default"},
                    },
                    {
                        "properties": {
                            "show": _lit("true"),
                            "fillColor": {"solid": {"color": _lit("'#702B3B'")}},
                            "transparency": _lit("0D"),
                        },
                        "selector": {"id": "selected"},
                    },
                ],
                "text": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "fontFamily": _lit("'Plus Jakarta Sans'"),
                            "fontSize": _lit("8D"),
                            "fontColor": {"solid": {"color": _lit("'#211C1A'")}},
                        },
                        "selector": {"id": "default"},
                    },
                    {
                        "properties": {
                            "show": _lit("true"),
                            "fontFamily": _lit("'Plus Jakarta Sans'"),
                            "fontSize": _lit("8D"),
                            "bold": _lit("true"),
                            "fontColor": {"solid": {"color": _lit("'#FFFDFA'")}},
                        },
                        "selector": {"id": "selected"},
                    },
                ],
                "outline": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "lineColor": {"solid": {"color": _lit("'#E2D9C8'")}},
                            "weight": _lit("1D"),
                        }
                    }
                ],
            },
            "visualContainerObjects": {
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "title": [{"properties": {"show": _lit("false")}}],
            },
        },
        "howCreated": "InsertVisualButton",
    }


def _back_button(page_id: str) -> dict:
    """Create a native Power BI Back actionButton for drill-through return."""
    return {
        "$schema": SCHEMA_VISUAL,
        "name": f"{page_id}_back_btn",
        "position": {
            "x": 1090,
            "y": 10,
            "z": 2,
            "height": 38,
            "width": 170,
            "tabOrder": 15,
        },
        "visual": {
            "visualType": "actionButton",
            "objects": {
                "shape": [
                    {
                        "properties": {
                            "tileShape": _lit("'roundedRectangle'"),
                            "roundEdge": _lit("10D"),
                        }
                    }
                ],
                "text": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "text": _lit("'← Return to Report'"),
                            "fontFamily": _lit("'Plus Jakarta Sans'"),
                            "fontSize": _lit("10D"),
                            "bold": _lit("true"),
                            "fontColor": {"solid": {"color": _lit("'#702B3B'")}},
                        }
                    }
                ],
                "fill": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "fillColor": {"solid": {"color": _lit("'#FFFDFA'")}},
                        }
                    }
                ],
                "outline": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "lineColor": {"solid": {"color": _lit("'#702B3B'")}},
                            "weight": _lit("1D"),
                        }
                    }
                ],
            },
            "visualContainerObjects": {
                "visualLink": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "type": _lit("'Back'"),
                        }
                    }
                ],
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "title": [{"properties": {"show": _lit("false")}}],
            },
        },
        "howCreated": "InsertVisualButton",
    }


def _header_and_footer(
    page_id: str,
    heading: str,
    subtitle: str | None = None,
    *,
    extra_slicer: tuple[str, str, str] | None = None,
) -> list[dict]:
    items = [
        _textbox(
            page_id,
            f"{page_id}_hdr_title",
            20,
            6,
            520,
            40,
            1,
            10,
            f"Chinar Intelligence · {heading}",
            font_size="17pt",
            bold=True,
            color="#702B3B",
            font_family="Cormorant Garamond",
        ),
        _slicer(
            page_id,
            f"{page_id}_slc_outlet",
            740,
            6,
            240,
            42,
            2,
            20,
            "v_bi_dim_outlet",
            "outlet_name",
            "Kitchen Outlet",
            "OutletSync",
        ),
        _slicer(
            page_id,
            f"{page_id}_slc_month",
            996,
            6,
            264,
            42,
            3,
            30,
            "v_bi_dim_date",
            "month_label",
            "Month",
            "MonthSync",
        ),
        _page_navigator(page_id),
        _textbox(
            page_id,
            f"{page_id}_ftr_disc",
            20,
            688,
            1240,
            24,
            99,
            990,
            (
                "Simulated academic business dataset (INR, Asia/Kolkata) · "
                "Workspace B-chinar · Authoritative PostgreSQL views "
                "(not company records)."
            ),
            font_size="8.5pt",
            bold=False,
            color="#5E534D",
            font_family="Plus Jakarta Sans",
        ),
    ]
    if extra_slicer:
        ent, prop, lbl = extra_slicer
        items.append(
            _slicer(
                page_id,
                f"{page_id}_slc_extra",
                548,
                6,
                178,
                42,
                4,
                25,
                ent,
                prop,
                lbl,
                f"{prop}Sync",
            )
        )
    elif subtitle:
        items.append(
            _textbox(
                page_id,
                f"{page_id}_hdr_sub",
                548,
                12,
                180,
                30,
                4,
                15,
                subtitle,
                font_size="9.5pt",
                bold=False,
                color="#5E534D",
                font_family="Plus Jakarta Sans",
            )
        )
    return items


def _kpi_row(
    page_id: str, y: int, metrics: list[tuple[str, str]], *, start_tab: int = 100
) -> list[dict]:
    n = len(metrics)
    gap = 14
    total_w = 1240
    card_w = (total_w - gap * (n - 1)) // n
    out = []
    colors = ["#702B3B", "#211C1A", "#577568", "#8A6D46", "#702B3B", "#211C1A"]
    for idx, (meas_name, label_txt) in enumerate(metrics):
        x = 20 + idx * (card_w + gap)
        out.append(
            _make_visual(
                page_id,
                f"{page_id}_kpi_{idx + 1}",
                x,
                y,
                card_w,
                92,
                10 + idx,
                start_tab + idx * 10,
                "card",
                {
                    "Values": {
                        "projections": [
                            _meas_expr(meas_name) | {"displayName": label_txt}
                        ]
                    }
                },
                objects=_card_objects(colors[idx % len(colors)], 22 if n <= 5 else 19),
                tooltip_report_page=True,
            )
        )
    return out


def _parse_dax_measures() -> list[tuple[str, str, str, str]]:
    """Return structured (name, expression, formatString, displayFolder) tuples."""
    return [
        # 1. Sales & Revenue (Order grain)
        (
            "Completed Orders",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[completed_order_count] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            INT_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Cancelled Orders",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[cancelled_order_count] ), "
                'v_bi_fact_sales_orders[status] = "cancelled" )'
            ),
            INT_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Gross Sales (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[gross_amount] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Discounts (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[discount_amount] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Refunds (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[refund_amount] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Net Revenue (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[net_revenue] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Net Sales (INR)",
            "[Net Revenue (INR)]",
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Portions Sold",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_orders[portions_sold] ), "
                'v_bi_fact_sales_orders[status] = "completed" )'
            ),
            INT_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Average Order Value (INR)",
            "DIVIDE ( [Net Revenue (INR)], [Completed Orders] )",
            CURRENCY_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Cancellation Rate %",
            "DIVIDE ( [Cancelled Orders], [Completed Orders] + [Cancelled Orders] )",
            PCT_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        (
            "Revenue Growth MoM %",
            (
                "VAR PrevRev = CALCULATE ( [Net Revenue (INR)], "
                "DATEADD ( v_bi_dim_date[date_key], -1, MONTH ) )\n"
                "RETURN IF ( ISBLANK ( PrevRev ) || PrevRev <= 0, BLANK (), "
                "DIVIDE ( [Net Revenue (INR)] - PrevRev, PrevRev ) )"
            ),
            PCT_FMT,
            "01 · Sales & Revenue (K01-K05, K29-K30)",
        ),
        # 2. Menu Performance (Line grain)
        (
            "Dish Quantity Sold",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_lines[qty] ), "
                'v_bi_fact_sales_lines[order_status] = "completed" )'
            ),
            INT_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Net Revenue (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_sales_lines[net_revenue] ), "
                'v_bi_fact_sales_lines[order_status] = "completed" )'
            ),
            CURRENCY_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Served Food Cost (INR)",
            (
                "VAR CompletedRows = FILTER ( v_bi_fact_sales_lines, "
                'v_bi_fact_sales_lines[order_status] = "completed" )\n'
                "VAR MissingCost = COUNTROWS ( FILTER ( CompletedRows, "
                "ISBLANK ( v_bi_fact_sales_lines[served_food_cost] ) ) )\n"
                "RETURN IF ( COUNTROWS ( CompletedRows ) = 0 || MissingCost > 0, "
                "BLANK (), SUMX ( CompletedRows, v_bi_fact_sales_lines[served_food_cost] ) )"
            ),
            CURRENCY_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Gross Profit (INR)",
            (
                "VAR Rev = [Dish Net Revenue (INR)]\n"
                "VAR Cost = [Dish Served Food Cost (INR)]\n"
                "RETURN IF ( ISBLANK ( Rev ) || ISBLANK ( Cost ), BLANK (), Rev - Cost )"
            ),
            CURRENCY_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Gross Margin %",
            "DIVIDE ( [Dish Gross Profit (INR)], [Dish Net Revenue (INR)] )",
            PCT_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Revenue Share %",
            (
                "DIVIDE ( [Dish Net Revenue (INR)], CALCULATE ( "
                "[Dish Net Revenue (INR)], ALLSELECTED ( v_bi_dim_dish ) ) )"
            ),
            PCT_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        (
            "Dish Revenue Rank",
            (
                "IF ( ISINSCOPE ( v_bi_dim_dish[dish_name] ) && NOT ISBLANK ( "
                "[Dish Net Revenue (INR)] ), RANKX ( ALLSELECTED ( v_bi_dim_dish ), "
                "[Dish Net Revenue (INR)], , DESC, DENSE ), BLANK () )"
            ),
            INT_FMT,
            "02 · Menu Performance (K27, K29)",
        ),
        # 3. Profitability & Expenses (K07-K11, K33)
        (
            "Served Food Cost (INR)",
            (
                "VAR CompletedOrders = FILTER ( v_bi_fact_sales_orders, "
                'v_bi_fact_sales_orders[status] = "completed" )\n'
                "VAR UnknownOrders = COUNTROWS ( FILTER ( CompletedOrders, "
                "ISBLANK ( v_bi_fact_sales_orders[served_food_cost] ) ) )\n"
                "RETURN IF ( COUNTROWS ( CompletedOrders ) = 0 || UnknownOrders > 0, "
                "BLANK (), SUMX ( CompletedOrders, v_bi_fact_sales_orders[served_food_cost] ) )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Gross Profit (INR)",
            (
                "VAR Rev = [Net Revenue (INR)]\n"
                "VAR Cogs = [Served Food Cost (INR)]\n"
                "RETURN IF ( ISBLANK ( Rev ) || ISBLANK ( Cogs ), BLANK (), Rev - Cogs )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Gross Margin %",
            "DIVIDE ( [Gross Profit (INR)], [Net Revenue (INR)] )",
            PCT_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Food Cost %",
            "DIVIDE ( [Served Food Cost (INR)], [Net Revenue (INR)] )",
            PCT_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Operating Expenses (INR)",
            "COALESCE ( SUM ( v_bi_fact_expenses[signed_amount] ), 0 )",
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Direct Catering Expenses (INR)",
            (
                "CALCULATE ( [Operating Expenses (INR)], "
                "NOT ISBLANK ( v_bi_fact_expenses[event_id] ) )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Common Operating Expenses (INR)",
            (
                "CALCULATE ( [Operating Expenses (INR)], "
                "ISBLANK ( v_bi_fact_expenses[event_id] ) )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Food Waste Cost (INR)",
            (
                "VAR MissingWasteCost = COUNTROWS ( FILTER ( v_bi_fact_waste, "
                "ISBLANK ( v_bi_fact_waste[waste_cost_inr] ) ) )\n"
                "RETURN IF ( MissingWasteCost > 0, BLANK (), "
                "COALESCE ( SUM ( v_bi_fact_waste[waste_cost_inr] ), 0 ) )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Inventory Shrinkage Cost (INR)",
            (
                "VAR MissingShrinkCost = COUNTROWS ( FILTER ( v_bi_fact_shrinkage, "
                'v_bi_fact_shrinkage[reason] = "shrinkage" && '
                "ISBLANK ( v_bi_fact_shrinkage[shrinkage_cost_inr] ) ) )\n"
                "RETURN IF ( MissingShrinkCost > 0, BLANK (), "
                "COALESCE ( SUM ( v_bi_fact_shrinkage[shrinkage_cost_inr] ), 0 ) )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Operating Profit (INR)",
            (
                "VAR GP = [Gross Profit (INR)]\n"
                "VAR Exp = [Operating Expenses (INR)]\n"
                "VAR WasteCost = [Food Waste Cost (INR)]\n"
                "VAR ShrinkCost = [Inventory Shrinkage Cost (INR)]\n"
                "RETURN IF ( ISBLANK ( GP ) || ISBLANK ( WasteCost ) || "
                "ISBLANK ( ShrinkCost ), BLANK (), GP - Exp - WasteCost - ShrinkCost )"
            ),
            CURRENCY_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        (
            "Operating Margin %",
            "DIVIDE ( [Operating Profit (INR)], [Net Revenue (INR)] )",
            PCT_FMT,
            "03 · Profitability (K07-K11, K33)",
        ),
        # 4. Inventory & Procurement (K14-K16, K22-K24)
        (
            "Closing Inventory Qty",
            "SUM ( v_bi_fact_inventory_lots[closing_qty] )",
            DEC_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Usable Inventory Qty",
            "SUM ( v_bi_fact_inventory_lots[usable_qty] )",
            DEC_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Expired Inventory Qty",
            (
                "CALCULATE ( SUM ( v_bi_fact_inventory_lots[closing_qty] ), "
                "v_bi_fact_inventory_lots[is_expired] = TRUE () )"
            ),
            DEC_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Closing Inventory Value (INR)",
            (
                "VAR UnvaluedLots = COUNTROWS ( FILTER ( v_bi_fact_inventory_lots, "
                "v_bi_fact_inventory_lots[closing_qty] <> 0 && "
                "ISBLANK ( v_bi_fact_inventory_lots[closing_value] ) ) )\n"
                "RETURN IF ( UnvaluedLots > 0, BLANK (), "
                "SUM ( v_bi_fact_inventory_lots[closing_value] ) )"
            ),
            CURRENCY_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Usable Inventory Ratio %",
            "DIVIDE ( [Usable Inventory Qty], [Closing Inventory Qty] )",
            PCT_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Inventory Issue Usage Qty",
            (
                "- CALCULATE ( SUM ( v_bi_fact_inventory_movements[signed_qty] ), "
                'v_bi_fact_inventory_movements[basis_kind] = "issue" )'
            ),
            DEC_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Inventory Issue Value (INR)",
            (
                "- CALCULATE ( SUM ( v_bi_fact_inventory_movements[valued_amount] ), "
                'v_bi_fact_inventory_movements[basis_kind] = "issue" )'
            ),
            CURRENCY_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        (
            "Inventory Turnover (vs Closing)",
            "DIVIDE ( [Inventory Issue Value (INR)], [Closing Inventory Value (INR)] )",
            DEC_FMT,
            "04 · Inventory & Procurement (K14-K16, K22-K24)",
        ),
        # 5. Catering Performance (K20-K21, K25-K26)
        (
            "Catering Events",
            "DISTINCTCOUNT ( v_bi_fact_catering_events[event_id] )",
            INT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Delivered Catering Events",
            (
                "CALCULATE ( DISTINCTCOUNT ( v_bi_fact_catering_events[event_id] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            INT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Billed Revenue (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_catering_events[billed_revenue] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            CURRENCY_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Direct Cost (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_catering_events[direct_total_cost] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            CURRENCY_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Contribution (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_catering_events[event_contribution] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            CURRENCY_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Margin %",
            "DIVIDE ( [Catering Contribution (INR)], [Catering Billed Revenue (INR)] )",
            PCT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Actual Guests",
            (
                "CALCULATE ( SUM ( v_bi_fact_catering_events[actual_guests] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            INT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Expected Guests",
            (
                "CALCULATE ( SUM ( v_bi_fact_catering_events[expected_guests] ), "
                'v_bi_fact_catering_events[status] = "delivered" )'
            ),
            INT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Guest Variance",
            "[Catering Actual Guests] - [Catering Expected Guests]",
            INT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Attendance Variance %",
            "DIVIDE ( [Catering Guest Variance], [Catering Expected Guests] )",
            PCT_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Revenue per Guest (INR)",
            "DIVIDE ( [Catering Billed Revenue (INR)], [Catering Actual Guests] )",
            CURRENCY_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        (
            "Catering Cost per Guest (INR)",
            "DIVIDE ( [Catering Direct Cost (INR)], [Catering Actual Guests] )",
            CURRENCY_FMT,
            "05 · Catering Intelligence (K20-K21, K25-K26)",
        ),
        # 6. Food Waste (K12-K13, K32)
        (
            "Waste Incidents",
            "COUNTROWS ( v_bi_fact_waste )",
            INT_FMT,
            "06 · Food Waste (K12-K13, K32)",
        ),
        (
            "Waste Quantity",
            "SUM ( v_bi_fact_waste[qty] )",
            DEC_FMT,
            "06 · Food Waste (K12-K13, K32)",
        ),
        (
            "Waste % of Net Revenue",
            "DIVIDE ( [Food Waste Cost (INR)], [Net Revenue (INR)] )",
            PCT_FMT,
            "06 · Food Waste (K12-K13, K32)",
        ),
        (
            "Raw Waste Cost (INR)",
            'CALCULATE ( [Food Waste Cost (INR)], v_bi_fact_waste[stage] = "raw" )',
            CURRENCY_FMT,
            "06 · Food Waste (K12-K13, K32)",
        ),
        (
            "Prepared Waste Cost (INR)",
            (
                "CALCULATE ( [Food Waste Cost (INR)], "
                'v_bi_fact_waste[stage] = "prepared" )'
            ),
            CURRENCY_FMT,
            "06 · Food Waste (K12-K13, K32)",
        ),
        # 7. Forecasting & Customer Intelligence (K17-K19, K28, K31)
        (
            "Current Revenue Forecast (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_forecasts[predicted_value] ), "
                "v_bi_fact_forecasts[is_current] = TRUE (), "
                'v_bi_fact_forecasts[target] = "revenue" )'
            ),
            CURRENCY_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Current Demand Forecast (Portions)",
            (
                "CALCULATE ( SUM ( v_bi_fact_forecasts[predicted_value] ), "
                "v_bi_fact_forecasts[is_current] = TRUE (), "
                'v_bi_fact_forecasts[target] = "demand" )'
            ),
            DEC_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Active Forecast Series",
            (
                "CALCULATE ( DISTINCTCOUNT ( v_bi_fact_forecasts[series] ), "
                "v_bi_fact_forecasts[is_current] = TRUE () )"
            ),
            INT_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Customer Segment Population",
            (
                "CALCULATE ( SUM ( v_bi_fact_customer_segments[customer_count] ), "
                "v_bi_fact_customer_segments[is_current] = TRUE (), "
                'v_bi_fact_customer_segments[outcome] = "selected" )'
            ),
            INT_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Segmented Customer Revenue (INR)",
            (
                "CALCULATE ( SUM ( v_bi_fact_customer_segments[cluster_revenue] ), "
                "v_bi_fact_customer_segments[is_current] = TRUE (), "
                'v_bi_fact_customer_segments[outcome] = "selected" )'
            ),
            CURRENCY_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Avg Segment Recency (Days)",
            (
                "DIVIDE ( CALCULATE ( SUMX ( FILTER ( v_bi_fact_customer_segments, "
                "v_bi_fact_customer_segments[is_current] = TRUE () && "
                'v_bi_fact_customer_segments[outcome] = "selected" ), '
                "v_bi_fact_customer_segments[avg_recency_days] * "
                "v_bi_fact_customer_segments[customer_count] ) ), "
                "[Customer Segment Population] )"
            ),
            DEC_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Avg Segment Frequency (Orders)",
            (
                "DIVIDE ( CALCULATE ( SUMX ( FILTER ( v_bi_fact_customer_segments, "
                "v_bi_fact_customer_segments[is_current] = TRUE () && "
                'v_bi_fact_customer_segments[outcome] = "selected" ), '
                "v_bi_fact_customer_segments[avg_frequency] * "
                "v_bi_fact_customer_segments[customer_count] ) ), "
                "[Customer Segment Population] )"
            ),
            DEC_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        (
            "Avg Segment Spend (INR)",
            (
                "DIVIDE ( [Segmented Customer Revenue (INR)], "
                "[Customer Segment Population] )"
            ),
            CURRENCY_FMT,
            "07 · Forecasting & Customers (K17-K19, K28, K31)",
        ),
        # 8. Cross-Platform Reconciliation & Disclosure
        (
            "Recon Summary Net Revenue (INR)",
            "SUM ( v_bi_reconciliation_summary[net_revenue_inr] )",
            CURRENCY_FMT,
            "08 · Reconciliation & Provenance",
        ),
        (
            "Recon Net Revenue Variance (INR)",
            (
                "CALCULATE ( [Net Revenue (INR)], ALL ( v_bi_dim_date ) ) - "
                "[Recon Summary Net Revenue (INR)]"
            ),
            CURRENCY_FMT,
            "08 · Reconciliation & Provenance",
        ),
        (
            "Recon Operating Profit Variance (INR)",
            (
                "CALCULATE ( [Operating Profit (INR)], ALL ( v_bi_dim_date ) ) - "
                "SUM ( v_bi_reconciliation_summary[operating_profit_inr] )"
            ),
            CURRENCY_FMT,
            "08 · Reconciliation & Provenance",
        ),
        (
            "Simulated Data Disclosure",
            (
                '"Simulated hospitality academic dataset (INR, Asia/Kolkata) · '
                'Workspace B-chinar · Source: PostgreSQL v_bi_* views"'
            ),
            None,
            "08 · Reconciliation & Provenance",
        ),
    ]


def _m_partition(table_name: str, cols: list[tuple]) -> str:
    col_types = ", ".join(f'{{"{c[0]}", {PQ_TYPE_MAP[c[1]]}}}' for c in cols)
    lines = [
        "\tpartition " + table_name + " = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\tlet",
        f'\t\t\t    Raw = LoadChinarTable("{table_name}"),',
        f"\t\t\t    Typed = Table.TransformColumnTypes(Raw, {{{col_types}}})",
        "\t\t\tin",
        "\t\t\t    Typed",
    ]
    return "\n".join(lines)


def build_semantic_model() -> None:
    sm_dir = POWERBI_DIR / f"{PROJECT_NAME}.SemanticModel"
    if sm_dir.exists():
        shutil.rmtree(sm_dir)

    _write_json(
        sm_dir / ".platform",
        {
            "$schema": SCHEMA_PLATFORM,
            "metadata": {"type": "SemanticModel", "displayName": PROJECT_NAME},
            "config": {"version": "2.0", "logicalId": _det_uuid("platform-sm")},
        },
    )
    _write_json(
        sm_dir / "definition.pbism",
        {"$schema": SCHEMA_PBISM, "version": "4.2", "settings": {"qnaEnabled": False}},
    )
    def_dir = sm_dir / "definition"
    _write_text(def_dir / "database.tmdl", "database\n\tcompatibilityLevel: 1567")

    model_lines = [
        "model Model",
        "\tculture: en-IN",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tdiscourageImplicitMeasures",
        "\tsourceQueryCulture: en-IN",
        "",
        "ref table _Measures",
    ]
    for tbl in TABLES_SPEC:
        model_lines.append(f"ref table {tbl['name']}")
    model_lines.extend(
        [
            "",
            "ref expression PgHost",
            "ref expression PgDatabase",
            "ref expression DatasetScope",
            "ref expression ConnectionMode",
            "ref expression SnapshotFolder",
            "ref expression LoadChinarTable",
        ]
    )
    _write_text(def_dir / "model.tmdl", "\n".join(model_lines))

    pg_host_meta = (
        'meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
    )
    pg_conn_meta = (
        'meta [IsParameterQuery=true, List={"PostgreSQL", "SnapshotFolder"}, '
        'DefaultValue="PostgreSQL", Type="Text", IsParameterQueryRequired=true]'
    )
    pg_snap_meta = (
        'meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=false]'
    )
    pg_sql_select = (
        '"SELECT v.* FROM ('
        "SELECT set_config('chinar.dataset_id', @scope, false) AS s OFFSET 0"
        ") ctx CROSS JOIN LATERAL ("
        'SELECT * FROM public." & Validated & " '
        'WHERE dataset_id = @scope AND ctx.s IS NOT NULL OFFSET 0) v;"'
    )
    pg_csv_opts = '[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]'
    expressions_tmdl = "\n".join(
        [
            f'expression PgHost = "127.0.0.1:5433" {pg_host_meta}',
            f"\tlineageTag: {_det_uuid('expr-PgHost')}",
            "",
            f'expression PgDatabase = "chinar_dev" {pg_host_meta}',
            f"\tlineageTag: {_det_uuid('expr-PgDatabase')}",
            "",
            f'expression DatasetScope = "B-chinar-513d6eeeaacf52" {pg_host_meta}',
            f"\tlineageTag: {_det_uuid('expr-DatasetScope')}",
            "",
            f'expression ConnectionMode = "PostgreSQL" {pg_conn_meta}',
            f"\tlineageTag: {_det_uuid('expr-ConnectionMode')}",
            "",
            (
                'expression SnapshotFolder = "D:\\\\ChinarExports\\\\'
                f'Snapshot_rev1\\\\data" {pg_snap_meta}'
            ),
            f"\tlineageTag: {_det_uuid('expr-SnapshotFolder')}",
            "",
            "expression LoadChinarTable =",
            "\t\t(TableName as text) as table =>",
            "\t\t    let",
            "\t\t        AllowedViews = {",
            '\t\t            "v_bi_dim_dataset",',
            '\t\t            "v_bi_dim_date",',
            '\t\t            "v_bi_dim_outlet",',
            '\t\t            "v_bi_dim_category",',
            '\t\t            "v_bi_dim_dish",',
            '\t\t            "v_bi_dim_ingredient",',
            '\t\t            "v_bi_fact_sales_orders",',
            '\t\t            "v_bi_fact_sales_lines",',
            '\t\t            "v_bi_fact_inventory_lots",',
            '\t\t            "v_bi_fact_inventory_movements",',
            '\t\t            "v_bi_fact_catering_events",',
            '\t\t            "v_bi_fact_waste",',
            '\t\t            "v_bi_fact_expenses",',
            '\t\t            "v_bi_fact_shrinkage",',
            '\t\t            "v_bi_fact_forecasts",',
            '\t\t            "v_bi_fact_customer_segments",',
            '\t\t            "v_bi_reconciliation_summary"',
            "\t\t        },",
            "\t\t        Validated =",
            "\t\t            if List.Contains(AllowedViews, TableName) then",
            "\t\t                TableName",
            "\t\t            else",
            (
                '\t\t                error Error.Record("ValidationError", '
                '"Table not allowlisted for BI access: " & TableName),'
            ),
            "\t\t        Loaded =",
            '\t\t            if ConnectionMode = "SnapshotFolder" then',
            "\t\t                let",
            "\t\t                    Files = Folder.Files(SnapshotFolder),",
            (
                "\t\t                    Match = Table.SelectRows(Files, "
                'each [Name] = Validated & ".csv"),'
            ),
            (
                "\t\t                    RawCsv = Csv.Document(Match{0}[Content], "
                f"{pg_csv_opts}),"
            ),
            (
                "\t\t                    Promoted = Table.PromoteHeaders("
                "RawCsv, [PromoteAllScalars=true])"
            ),
            "\t\t                in",
            "\t\t                    Promoted",
            "\t\t            else",
            "\t\t                let",
            (
                "\t\t                    Source = PostgreSQL.Database(PgHost, PgDatabase),"
            ),
            f"\t\t                    Sql = {pg_sql_select},",
            (
                "\t\t                    Result = Value.NativeQuery(Source, Sql, "
                "[scope = DatasetScope], [EnableFolding = false])"
            ),
            "\t\t                in",
            "\t\t                    Result",
            "\t\t    in",
            "\t\t        Loaded",
            f"\tlineageTag: {_det_uuid('expr-LoadChinarTable')}",
        ]
    )
    _write_text(def_dir / "expressions.tmdl", expressions_tmdl.strip())

    rel_lines = []
    for name, src, dst, active in RELATIONSHIPS:
        rel_lines.append(f"relationship {_det_uuid('rel-' + name)}")
        rel_lines.append(f"\tfromColumn: {src}")
        rel_lines.append(f"\ttoColumn: {dst}")
        if not active:
            rel_lines.append("\tisActive: false")
        rel_lines.append("")
    _write_text(def_dir / "relationships.tmdl", "\n".join(rel_lines))

    # _Measures table
    m_lines = [
        "table _Measures",
        f"\tlineageTag: {_det_uuid('tbl-_Measures')}",
        "",
    ]
    for m_name, m_expr, m_fmt, folder in _parse_dax_measures():
        q_name = f"'{m_name}'" if re.search(r"[^A-Za-z0-9_]", m_name) else m_name
        if "\n" in m_expr:
            m_lines.append(f"\tmeasure {q_name} =")
            for sub in m_expr.splitlines():
                m_lines.append(f"\t\t\t{sub}")
        else:
            m_lines.append(f"\tmeasure {q_name} = {m_expr}")
        if m_fmt:
            m_lines.append(f"\t\tformatString: {m_fmt}")
        m_lines.append(f"\t\tdisplayFolder: {folder}")
        m_lines.append(f"\t\tlineageTag: {_det_uuid('meas-' + m_name)}")
        m_lines.append("")
    m_lines.extend(
        [
            "\tcolumn MeasureScope",
            "\t\tdataType: string",
            "\t\tisHidden",
            f"\t\tlineageTag: {_det_uuid('col-_Measures-MeasureScope')}",
            "\t\tsummarizeBy: none",
            "\t\tsourceColumn: MeasureScope",
            "",
            "\tpartition _Measures = m",
            "\t\tmode: import",
            "\t\tsource =",
            "\t\t\tlet",
            '\t\t\t    Source = #table({"MeasureScope"}, '
            '{{"Chinar KPI Contract K01-K34"}})',
            "\t\t\tin",
            "\t\t\t    Source",
        ]
    )
    _write_text(def_dir / "tables" / "_Measures.tmdl", "\n".join(m_lines))

    for tbl in TABLES_SPEC:
        tname = tbl["name"]
        lines = [f"table {tname}", f"\tlineageTag: {_det_uuid('tbl-' + tname)}"]
        if tbl.get("data_category"):
            lines.append(f"\tdataCategory: {tbl['data_category']}")
        lines.append("")
        for col in tbl["cols"]:
            cname, dtype, is_key, fmt = col[0], col[1], col[2], col[3]
            sort_col = col[4] if len(col) > 4 else None
            tmdl_dtype = "dateTime" if dtype == "datetimezone" else dtype
            lines.append(f"\tcolumn {cname}")
            lines.append(f"\t\tdataType: {tmdl_dtype}")
            if is_key:
                lines.append("\t\tisKey")
            if fmt:
                lines.append(f"\t\tformatString: {fmt}")
            if sort_col:
                lines.append(f"\t\tsortByColumn: {sort_col}")
            lines.append(f"\t\tlineageTag: {_det_uuid(f'col-{tname}-{cname}')}")
            lines.append("\t\tsummarizeBy: none")
            lines.append(f"\t\tsourceColumn: {cname}")
            lines.append("")
        lines.append(_m_partition(tname, tbl["cols"]))
        _write_text(def_dir / "tables" / f"{tname}.tmdl", "\n".join(lines))


def _page_defs() -> list[tuple[str, str, dict, list[dict]]]:
    """Define 9 main pages + 1 drill-through page + 1 custom tooltip page."""
    pages: list[tuple[str, str, dict, list[dict]]] = []

    def add_main(
        pid: str,
        title: str,
        visuals: list[dict],
        *,
        sub: str | None = None,
        extra_slicer: tuple[str, str, str] | None = None,
    ):
        # Shift body bands downward smoothly to leave space for the pageNavigator bar.
        shifted: list[dict] = []
        for vis in visuals:
            pos = vis["position"]
            y = pos["y"]
            h = pos["height"]
            if y == 66 and h == 92:
                pos["y"] = 96
                pos["height"] = 78
            elif y == 172:
                pos["y"] = 184
                pos["height"] = h - 22
            elif y in (446, 456):
                pos["y"] = 442
                pos["height"] = 236
            shifted.append(vis)
        pg = {
            "$schema": SCHEMA_PAGE,
            "name": pid,
            "displayName": title,
            "displayOption": "FitToPage",
            "width": 1280,
            "height": 720,
            "visibility": "AlwaysVisible",
        }
        pages.append(
            (
                pid,
                title,
                pg,
                _header_and_footer(pid, title, sub, extra_slicer=extra_slicer)
                + shifted,
            )
        )

    # 1. Executive Overview
    add_main(
        "execOverview",
        "Executive Overview",
        _kpi_row(
            "execOverview",
            66,
            [
                ("Net Revenue (INR)", "Net Revenue"),
                ("Completed Orders", "Completed Orders"),
                ("Average Order Value (INR)", "Avg Order Value"),
                ("Operating Profit (INR)", "Operating Profit"),
                ("Operating Margin %", "Operating Margin"),
            ],
        )
        + [
            _make_visual(
                "execOverview",
                "exec_combo_trend",
                20,
                172,
                780,
                270,
                20,
                200,
                "lineClusteredColumnComboChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label") | {"active": True}
                        ]
                    },
                    "ColumnY": {"projections": [_meas_expr("Net Revenue (INR)")]},
                    "LineY": {"projections": [_meas_expr("Operating Margin %")]},
                },
                title="Monthly Net Revenue & Operating Margin Trend",
                tooltip_report_page=True,
            ),
            _make_visual(
                "execOverview",
                "exec_seg_donut",
                814,
                172,
                446,
                270,
                21,
                210,
                "donutChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_sales_orders", "segment")
                            | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Net Revenue (INR)")]},
                },
                title="Restaurant vs Catering Revenue Mix",
                tooltip_report_page=True,
            ),
            _make_visual(
                "execOverview",
                "exec_top_dishes",
                20,
                456,
                612,
                222,
                22,
                220,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_dish", "dish_name") | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Dish Net Revenue (INR)")]},
                },
                title="Menu Net Revenue Leaders (Right-Click Dish to Drill Through)",
                tooltip_report_page=True,
            ),
            _make_visual(
                "execOverview",
                "exec_recon_tbl",
                646,
                456,
                614,
                222,
                23,
                230,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _meas_expr("Net Revenue (INR)"),
                            _meas_expr("Gross Profit (INR)"),
                            _meas_expr("Operating Expenses (INR)"),
                            _meas_expr("Food Waste Cost (INR)"),
                            _meas_expr("Operating Profit (INR)"),
                            _meas_expr("Recon Net Revenue Variance (INR)"),
                        ]
                    }
                },
                title="Outlet Executive & Reconciliation Summary",
            ),
        ],
        sub="Workspace B-chinar",
    )

    # 2. Sales and Revenue
    add_main(
        "salesRevenue",
        "Sales and Revenue",
        _kpi_row(
            "salesRevenue",
            66,
            [
                ("Gross Sales (INR)", "Gross Sales"),
                ("Discounts (INR)", "Discounts"),
                ("Refunds (INR)", "Posted Refunds"),
                ("Net Revenue (INR)", "Net Revenue"),
                ("Completed Orders", "Orders"),
                ("Revenue Growth MoM %", "MoM Growth"),
            ],
        )
        + [
            _make_visual(
                "salesRevenue",
                "sales_daily_combo",
                20,
                172,
                740,
                260,
                20,
                200,
                "lineClusteredColumnComboChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "date_key") | {"active": True}
                        ]
                    },
                    "ColumnY": {"projections": [_meas_expr("Net Revenue (INR)")]},
                    "LineY": {"projections": [_meas_expr("Completed Orders")]},
                },
                title="Daily Net Revenue & Order Volume",
                tooltip_report_page=True,
            ),
            _make_visual(
                "salesRevenue",
                "sales_channel_col",
                774,
                172,
                486,
                260,
                21,
                210,
                "clusteredColumnChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_sales_orders", "channel")
                            | {"active": True}
                        ]
                    },
                    "Series": {
                        "projections": [_col_expr("v_bi_fact_sales_orders", "segment")]
                    },
                    "Y": {"projections": [_meas_expr("Net Revenue (INR)")]},
                },
                title="Net Revenue by Channel & Segment",
            ),
            _make_visual(
                "salesRevenue",
                "sales_peak_matrix",
                20,
                446,
                680,
                232,
                22,
                220,
                "pivotTable",
                {
                    "Rows": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "weekday_name")
                            | {"active": True}
                        ]
                    },
                    "Columns": {
                        "projections": [
                            _col_expr("v_bi_fact_sales_orders", "local_hour")
                        ]
                    },
                    "Values": {"projections": [_meas_expr("Completed Orders")]},
                },
                title="Weekday × Service Hour Demand Heatmap",
            ),
            _make_visual(
                "salesRevenue",
                "sales_period_table",
                714,
                446,
                546,
                232,
                23,
                230,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label"),
                            _meas_expr("Completed Orders"),
                            _meas_expr("Gross Sales (INR)"),
                            _meas_expr("Discounts (INR)"),
                            _meas_expr("Refunds (INR)"),
                            _meas_expr("Net Revenue (INR)"),
                            _meas_expr("Average Order Value (INR)"),
                        ]
                    }
                },
                title="Monthly Sales Breakdown",
            ),
        ],
        extra_slicer=("v_bi_fact_sales_orders", "channel", "Sales Channel"),
    )

    # 3. Menu Performance
    add_main(
        "menuPerformance",
        "Menu Performance",
        _kpi_row(
            "menuPerformance",
            66,
            [
                ("Dish Quantity Sold", "Portions Sold"),
                ("Dish Net Revenue (INR)", "Dish Net Revenue"),
                ("Dish Served Food Cost (INR)", "Dish Served COGS"),
                ("Dish Gross Profit (INR)", "Dish Gross Profit"),
                ("Dish Gross Margin %", "Dish Margin %"),
            ],
        )
        + [
            _make_visual(
                "menuPerformance",
                "menu_top_bar",
                20,
                172,
                610,
                260,
                20,
                200,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_dish", "dish_name") | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Dish Net Revenue (INR)")]},
                },
                title="Dish Ranking by Net Revenue",
                tooltip_report_page=True,
            ),
            _make_visual(
                "menuPerformance",
                "menu_scatter",
                644,
                172,
                616,
                260,
                21,
                210,
                "scatterChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_dish", "dish_name") | {"active": True}
                        ]
                    },
                    "Series": {
                        "projections": [_col_expr("v_bi_dim_category", "category_name")]
                    },
                    "X": {"projections": [_meas_expr("Dish Net Revenue (INR)")]},
                    "Y": {"projections": [_meas_expr("Dish Gross Margin %")]},
                    "Size": {"projections": [_meas_expr("Dish Quantity Sold")]},
                },
                title="Dish Revenue vs Gross Margin % Matrix",
            ),
            _make_visual(
                "menuPerformance",
                "menu_cat_col",
                20,
                446,
                460,
                232,
                22,
                220,
                "clusteredColumnChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_category", "category_name")
                            | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            _meas_expr("Dish Net Revenue (INR)"),
                            _meas_expr("Dish Gross Profit (INR)"),
                        ]
                    },
                },
                title="Category Revenue vs Gross Profit",
            ),
            _make_visual(
                "menuPerformance",
                "menu_tbl",
                494,
                446,
                766,
                232,
                23,
                230,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_dish", "dish_name"),
                            _col_expr("v_bi_dim_category", "category_name"),
                            _meas_expr("Dish Revenue Rank"),
                            _meas_expr("Dish Quantity Sold"),
                            _meas_expr("Dish Net Revenue (INR)"),
                            _meas_expr("Dish Gross Profit (INR)"),
                            _meas_expr("Dish Gross Margin %"),
                            _meas_expr("Dish Revenue Share %"),
                        ]
                    }
                },
                title="Menu Engineering Ledger (Drill Through Available on Dish)",
            ),
        ],
        extra_slicer=("v_bi_dim_category", "category_name", "Menu Category"),
    )

    # 4. Profitability
    add_main(
        "profitability",
        "Profitability",
        _kpi_row(
            "profitability",
            66,
            [
                ("Net Revenue (INR)", "Net Revenue"),
                ("Served Food Cost (INR)", "Served Food Cost"),
                ("Gross Profit (INR)", "Gross Profit"),
                ("Operating Expenses (INR)", "Operating Expenses"),
                ("Operating Profit (INR)", "Operating Profit"),
                ("Food Cost %", "Food Cost %"),
            ],
        )
        + [
            _make_visual(
                "profitability",
                "prof_margin_line",
                20,
                172,
                620,
                260,
                20,
                200,
                "lineChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label") | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            _meas_expr("Gross Margin %"),
                            _meas_expr("Operating Margin %"),
                            _meas_expr("Food Cost %"),
                        ]
                    },
                },
                title="Gross Margin, Operating Margin & Food Cost % Trend",
                tooltip_report_page=True,
            ),
            _make_visual(
                "profitability",
                "prof_waterfall",
                654,
                172,
                606,
                260,
                21,
                210,
                "waterfallChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name")
                            | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Operating Profit (INR)")]},
                },
                title="Operating Profit Bridge by Kitchen Outlet",
            ),
            _make_visual(
                "profitability",
                "prof_exp_bar",
                20,
                446,
                520,
                232,
                22,
                220,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_expenses", "kind") | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Operating Expenses (INR)")]},
                },
                title="Incurred Expense Breakdown (Net of Reversals)",
            ),
            _make_visual(
                "profitability",
                "prof_tbl",
                554,
                446,
                706,
                232,
                23,
                230,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _meas_expr("Net Revenue (INR)"),
                            _meas_expr("Served Food Cost (INR)"),
                            _meas_expr("Gross Profit (INR)"),
                            _meas_expr("Operating Expenses (INR)"),
                            _meas_expr("Food Waste Cost (INR)"),
                            _meas_expr("Inventory Shrinkage Cost (INR)"),
                            _meas_expr("Operating Profit (INR)"),
                            _meas_expr("Operating Margin %"),
                        ]
                    }
                },
                title="Consolidated Outlet P&L Reconciliation",
            ),
        ],
        sub="Authoritative P&L",
    )

    # 5. Inventory and Procurement
    add_main(
        "inventoryProcurement",
        "Inventory and Procurement",
        _kpi_row(
            "inventoryProcurement",
            66,
            [
                ("Closing Inventory Value (INR)", "Closing Stock Value"),
                ("Closing Inventory Qty", "Closing Qty"),
                ("Usable Inventory Qty", "Usable Qty"),
                ("Expired Inventory Qty", "Expired Qty"),
                ("Usable Inventory Ratio %", "Usable Share %"),
                ("Inventory Issue Value (INR)", "Production Issue Value"),
            ],
        )
        + [
            _make_visual(
                "inventoryProcurement",
                "inv_val_bar",
                20,
                172,
                620,
                260,
                20,
                200,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_ingredient", "ingredient_name")
                            | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Closing Inventory Value (INR)")]},
                },
                title="Closing Stock Valuation by Ingredient (INR)",
            ),
            _make_visual(
                "inventoryProcurement",
                "inv_mov_col",
                654,
                172,
                606,
                260,
                21,
                210,
                "clusteredColumnChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_inventory_movements", "basis_kind")
                            | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Inventory Issue Usage Qty")]},
                },
                title="Inventory Movements & Production Issue Volume",
            ),
            _make_visual(
                "inventoryProcurement",
                "inv_lots_tbl",
                20,
                446,
                1240,
                232,
                22,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _col_expr("v_bi_dim_ingredient", "ingredient_name"),
                            _col_expr("v_bi_dim_ingredient", "unit_symbol"),
                            _col_expr("v_bi_fact_inventory_lots", "received_on"),
                            _col_expr("v_bi_fact_inventory_lots", "expiry_date"),
                            _col_expr("v_bi_fact_inventory_lots", "is_expired"),
                            _meas_expr("Closing Inventory Qty"),
                            _meas_expr("Usable Inventory Qty"),
                            _meas_expr("Closing Inventory Value (INR)"),
                            _meas_expr("Inventory Turnover (vs Closing)"),
                        ]
                    }
                },
                title="Stock Lot Valuation, Expiry Status & Turnover Ledger",
            ),
        ],
        extra_slicer=("v_bi_dim_ingredient", "material_kind", "Material Kind"),
    )

    # 6. Catering Analytics
    add_main(
        "cateringIntelligence",
        "Catering Analytics",
        _kpi_row(
            "cateringIntelligence",
            66,
            [
                ("Delivered Catering Events", "Delivered Events"),
                ("Catering Billed Revenue (INR)", "Billed Revenue"),
                ("Catering Direct Cost (INR)", "Direct Event Cost"),
                ("Catering Contribution (INR)", "Contribution"),
                ("Catering Margin %", "Contribution Margin"),
                ("Catering Revenue per Guest (INR)", "Revenue / Guest"),
            ],
        )
        + [
            _make_visual(
                "cateringIntelligence",
                "cat_month_combo",
                20,
                172,
                650,
                260,
                20,
                200,
                "lineClusteredColumnComboChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label") | {"active": True}
                        ]
                    },
                    "ColumnY": {
                        "projections": [
                            _meas_expr("Catering Billed Revenue (INR)"),
                            _meas_expr("Catering Contribution (INR)"),
                        ]
                    },
                    "LineY": {"projections": [_meas_expr("Catering Margin %")]},
                },
                title="Monthly Catering Revenue, Contribution & Margin %",
                tooltip_report_page=True,
            ),
            _make_visual(
                "cateringIntelligence",
                "cat_type_bar",
                684,
                172,
                576,
                260,
                21,
                210,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_catering_events", "event_type")
                            | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            _meas_expr("Catering Billed Revenue (INR)"),
                            _meas_expr("Catering Direct Cost (INR)"),
                        ]
                    },
                },
                title="Revenue vs Direct Cost by Event Type",
            ),
            _make_visual(
                "cateringIntelligence",
                "cat_tbl",
                20,
                446,
                1240,
                232,
                22,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_fact_catering_events", "service_date"),
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _col_expr("v_bi_fact_catering_events", "event_type"),
                            _col_expr("v_bi_fact_catering_events", "status"),
                            _meas_expr("Catering Expected Guests"),
                            _meas_expr("Catering Actual Guests"),
                            _meas_expr("Catering Attendance Variance %"),
                            _meas_expr("Catering Billed Revenue (INR)"),
                            _meas_expr("Catering Direct Cost (INR)"),
                            _meas_expr("Catering Contribution (INR)"),
                            _meas_expr("Catering Cost per Guest (INR)"),
                        ]
                    }
                },
                title="Catering Events Economics & Guest Attendance Detail",
            ),
        ],
        extra_slicer=("v_bi_fact_catering_events", "event_type", "Event Type"),
    )

    # 7. Food Waste
    add_main(
        "foodWaste",
        "Food Waste",
        _kpi_row(
            "foodWaste",
            66,
            [
                ("Waste Incidents", "Incidents"),
                ("Food Waste Cost (INR)", "Total Waste Cost"),
                ("Raw Waste Cost (INR)", "Raw Disposal Cost"),
                ("Prepared Waste Cost (INR)", "Prepared Discard Cost"),
                ("Waste % of Net Revenue", "Waste % Revenue"),
            ],
        )
        + [
            _make_visual(
                "foodWaste",
                "waste_reason_bar",
                20,
                172,
                610,
                260,
                20,
                200,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_waste", "reason") | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Food Waste Cost (INR)")]},
                },
                title="Food Waste Financial Loss Pareto by Reason (INR)",
                tooltip_report_page=True,
            ),
            _make_visual(
                "foodWaste",
                "waste_stage_line",
                644,
                172,
                616,
                260,
                21,
                210,
                "lineChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label") | {"active": True}
                        ]
                    },
                    "Series": {"projections": [_col_expr("v_bi_fact_waste", "stage")]},
                    "Y": {"projections": [_meas_expr("Food Waste Cost (INR)")]},
                },
                title="Monthly Raw vs Prepared Waste Cost Trend",
            ),
            _make_visual(
                "foodWaste",
                "waste_tbl",
                20,
                446,
                1240,
                232,
                22,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_fact_waste", "occurred_date"),
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _col_expr("v_bi_fact_waste", "stage"),
                            _col_expr("v_bi_fact_waste", "reason"),
                            _col_expr("v_bi_fact_waste", "unit"),
                            _meas_expr("Waste Incidents"),
                            _meas_expr("Waste Quantity"),
                            _meas_expr("Food Waste Cost (INR)"),
                        ]
                    }
                },
                title="Waste Incident Detail (Cost Converted from Milli-Paise)",
            ),
        ],
        extra_slicer=("v_bi_fact_waste", "stage", "Loss Stage"),
    )

    # 8. Demand Forecasting
    add_main(
        "demandForecasting",
        "Demand Forecasting",
        _kpi_row(
            "demandForecasting",
            66,
            [
                ("Active Forecast Series", "Active Forecast Series"),
                ("Current Revenue Forecast (INR)", "Projected Revenue Total"),
                ("Current Demand Forecast (Portions)", "Projected Portions Total"),
                ("Net Revenue (INR)", "Realized Net Revenue"),
            ],
        )
        + [
            _make_visual(
                "demandForecasting",
                "fc_rev_line",
                20,
                172,
                610,
                260,
                20,
                200,
                "lineChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_forecasts", "forecast_date")
                            | {"active": True}
                        ]
                    },
                    "Series": {
                        "projections": [_col_expr("v_bi_dim_outlet", "outlet_name")]
                    },
                    "Y": {
                        "projections": [_meas_expr("Current Revenue Forecast (INR)")]
                    },
                },
                title="Active Revision Projected Revenue Horizon by Outlet (INR)",
            ),
            _make_visual(
                "demandForecasting",
                "fc_dem_bar",
                644,
                172,
                616,
                260,
                21,
                210,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_dish", "dish_name") | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            _meas_expr("Current Demand Forecast (Portions)")
                        ]
                    },
                },
                title="Projected Dish Demand by Menu Item (Portions)",
            ),
            _make_visual(
                "demandForecasting",
                "fc_tbl",
                20,
                446,
                1240,
                232,
                22,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _col_expr("v_bi_fact_forecasts", "target"),
                            _col_expr("v_bi_fact_forecasts", "grain"),
                            _col_expr("v_bi_dim_dish", "dish_name"),
                            _col_expr("v_bi_fact_forecasts", "model"),
                            _col_expr("v_bi_fact_forecasts", "origin"),
                            _col_expr("v_bi_fact_forecasts", "forecast_date"),
                            _col_expr("v_bi_fact_forecasts", "is_current"),
                            _col_expr("v_bi_fact_forecasts", "predicted_value"),
                        ]
                    }
                },
                title="Active & Historical Model Runs Forecast Horizon Detail",
            ),
        ],
        extra_slicer=("v_bi_fact_forecasts", "target", "Forecast Target"),
    )

    # 9. Customer Intelligence
    add_main(
        "customerIntelligence",
        "Customer Intelligence",
        _kpi_row(
            "customerIntelligence",
            66,
            [
                ("Customer Segment Population", "Segmented Guests"),
                ("Segmented Customer Revenue (INR)", "Segmented Revenue"),
                ("Avg Segment Recency (Days)", "Avg Recency (Days)"),
                ("Avg Segment Frequency (Orders)", "Avg Frequency"),
                ("Avg Segment Spend (INR)", "Avg Spend / Guest"),
            ],
        )
        + [
            _make_visual(
                "customerIntelligence",
                "cust_rev_col",
                20,
                172,
                620,
                260,
                20,
                200,
                "clusteredColumnChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_customer_segments", "cluster_label")
                            | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [_meas_expr("Segmented Customer Revenue (INR)")]
                    },
                },
                title="Aggregate Customer Cluster Revenue Distribution (INR)",
            ),
            _make_visual(
                "customerIntelligence",
                "cust_spend_bar",
                654,
                172,
                606,
                260,
                21,
                210,
                "clusteredBarChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_fact_customer_segments", "cluster_label")
                            | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Avg Segment Spend (INR)")]},
                },
                title="Average Customer Spend by Segment Tier (INR)",
            ),
            _make_visual(
                "customerIntelligence",
                "cust_tbl",
                20,
                446,
                1240,
                232,
                22,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_fact_customer_segments", "cluster_label"),
                            _col_expr("v_bi_fact_customer_segments", "cutoff"),
                            _col_expr("v_bi_fact_customer_segments", "is_current"),
                            _col_expr("v_bi_fact_customer_segments", "customer_count"),
                            _col_expr(
                                "v_bi_fact_customer_segments", "avg_recency_days"
                            ),
                            _col_expr("v_bi_fact_customer_segments", "avg_frequency"),
                            _col_expr("v_bi_fact_customer_segments", "avg_monetary"),
                            _col_expr("v_bi_fact_customer_segments", "cluster_revenue"),
                        ]
                    }
                },
                title=(
                    "Aggregate RFM Cluster Profiles "
                    "(Individual Pseudonymized Records Isolated from BI Reader)"
                ),
            ),
        ],
        sub="Aggregate RFM Only (Privacy Guarded)",
    )

    # 10. Drillthrough Page (Hidden in view mode, triggered via Dish right-click)
    drill_id = "dishDrillthrough"
    drill_pg = {
        "$schema": SCHEMA_PAGE,
        "name": drill_id,
        "displayName": "Dish Drill-Through",
        "displayOption": "FitToPage",
        "width": 1280,
        "height": 720,
        "type": "Drillthrough",
        "visibility": "HiddenInViewMode",
        "pageBinding": {
            "name": "DishDrillBinding",
            "type": "Drillthrough",
            "referenceScope": "Default",
            "acceptsFilterContext": "Default",
            "parameters": [
                {
                    "name": "DishParam",
                    "boundFilter": "DishDrillFilter",
                    "fieldExpr": _col_expr("v_bi_dim_dish", "dish_name")["field"],
                }
            ],
        },
        "filterConfig": {
            "filters": [
                {
                    "name": "DishDrillFilter",
                    "field": _col_expr("v_bi_dim_dish", "dish_name")["field"],
                    "type": "Categorical",
                    "howCreated": "Drillthrough",
                }
            ]
        },
    }
    drill_visuals = (
        [
            _textbox(
                drill_id,
                "drill_hdr",
                20,
                12,
                820,
                40,
                1,
                10,
                (
                    "Chinar Dish Deep-Dive · Line Economics, "
                    "Kitchen Breakdown & Prepared Waste"
                ),
                font_size="18pt",
                color="#702B3B",
            ),
            _back_button(drill_id),
        ]
        + _kpi_row(
            drill_id,
            66,
            [
                ("Dish Quantity Sold", "Portions Sold"),
                ("Dish Net Revenue (INR)", "Dish Net Revenue"),
                ("Dish Served Food Cost (INR)", "Served Food Cost"),
                ("Dish Gross Profit (INR)", "Dish Gross Profit"),
                ("Dish Gross Margin %", "Dish Margin %"),
            ],
        )
        + [
            _make_visual(
                drill_id,
                "drill_outlet_col",
                20,
                174,
                580,
                250,
                10,
                200,
                "clusteredColumnChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_outlet", "outlet_name")
                            | {"active": True}
                        ]
                    },
                    "Y": {
                        "projections": [
                            _meas_expr("Dish Net Revenue (INR)"),
                            _meas_expr("Dish Gross Profit (INR)"),
                        ]
                    },
                },
                title="Dish Performance by Kitchen Outlet",
            ),
            _make_visual(
                drill_id,
                "drill_month_line",
                614,
                174,
                646,
                250,
                11,
                210,
                "lineChart",
                {
                    "Category": {
                        "projections": [
                            _col_expr("v_bi_dim_date", "month_label") | {"active": True}
                        ]
                    },
                    "Y": {"projections": [_meas_expr("Dish Net Revenue (INR)")]},
                },
                title="Monthly Dish Revenue Trend",
            ),
            _make_visual(
                drill_id,
                "drill_lines_tbl",
                20,
                438,
                1240,
                240,
                12,
                220,
                "tableEx",
                {
                    "Values": {
                        "projections": [
                            _col_expr("v_bi_fact_sales_lines", "business_date"),
                            _col_expr("v_bi_dim_outlet", "outlet_name"),
                            _col_expr("v_bi_fact_sales_lines", "segment"),
                            _col_expr("v_bi_fact_sales_lines", "channel"),
                            _col_expr("v_bi_fact_sales_lines", "qty"),
                            _col_expr("v_bi_fact_sales_lines", "unit_price"),
                            _col_expr("v_bi_fact_sales_lines", "discount_amount"),
                            _col_expr("v_bi_fact_sales_lines", "refund_amount"),
                            _col_expr("v_bi_fact_sales_lines", "net_revenue"),
                            _col_expr("v_bi_fact_sales_lines", "gross_profit"),
                        ]
                    }
                },
                title="Filtered Order Line Audit Detail",
            ),
            _textbox(
                drill_id,
                "drill_ftr",
                20,
                688,
                1240,
                24,
                99,
                990,
                (
                    "Simulated academic business dataset (INR, Asia/Kolkata) · "
                    "Workspace B-chinar."
                ),
                font_size="8.5pt",
                bold=False,
                color="#5E534D",
                font_family="Plus Jakarta Sans",
            ),
        ]
    )
    pages.append((drill_id, "Dish Drill-Through", drill_pg, drill_visuals))

    # 11. Custom Report Tooltip Page (Hidden in view mode, 340 x 210)
    tt_id = "tooltipSummary"
    tt_pg = {
        "$schema": SCHEMA_PAGE,
        "name": tt_id,
        "displayName": "Chinar KPI Tooltip",
        "displayOption": "ActualSize",
        "width": 340,
        "height": 210,
        "type": "Tooltip",
        "visibility": "HiddenInViewMode",
        "pageBinding": {
            "name": "ChinarTooltipBinding",
            "type": "Tooltip",
            "referenceScope": "Default",
        },
    }
    tt_visuals = [
        _textbox(
            tt_id,
            "tt_hdr",
            10,
            8,
            320,
            24,
            1,
            10,
            "Chinar Performance Snapshot",
            font_size="11pt",
            color="#702B3B",
        ),
        _make_visual(
            tt_id,
            "tt_c1",
            10,
            38,
            155,
            76,
            2,
            20,
            "card",
            {
                "Values": {
                    "projections": [
                        _meas_expr("Net Revenue (INR)") | {"displayName": "Net Revenue"}
                    ]
                }
            },
            objects=_card_objects("#702B3B", 15),
        ),
        _make_visual(
            tt_id,
            "tt_c2",
            175,
            38,
            155,
            76,
            3,
            30,
            "card",
            {
                "Values": {
                    "projections": [
                        _meas_expr("Gross Margin %") | {"displayName": "Gross Margin"}
                    ]
                }
            },
            objects=_card_objects("#577568", 15),
        ),
        _make_visual(
            tt_id,
            "tt_c3",
            10,
            122,
            155,
            76,
            4,
            40,
            "card",
            {
                "Values": {
                    "projections": [
                        _meas_expr("Completed Orders") | {"displayName": "Orders"}
                    ]
                }
            },
            objects=_card_objects("#211C1A", 15),
        ),
        _make_visual(
            tt_id,
            "tt_c4",
            175,
            122,
            155,
            76,
            5,
            50,
            "card",
            {
                "Values": {
                    "projections": [
                        _meas_expr("Food Waste Cost (INR)")
                        | {"displayName": "Waste Cost"}
                    ]
                }
            },
            objects=_card_objects("#A13545", 15),
        ),
    ]
    pages.append((tt_id, "Chinar KPI Tooltip", tt_pg, tt_visuals))

    return pages


def build_report() -> None:
    rep_dir = POWERBI_DIR / f"{PROJECT_NAME}.Report"
    if rep_dir.exists():
        shutil.rmtree(rep_dir)

    _write_json(
        rep_dir / ".platform",
        {
            "$schema": SCHEMA_PLATFORM,
            "metadata": {"type": "Report", "displayName": PROJECT_NAME},
            "config": {"version": "2.0", "logicalId": _det_uuid("platform-report")},
        },
    )
    _write_json(
        rep_dir / "definition.pbir",
        {
            "$schema": SCHEMA_PBIR,
            "version": "4.0",
            "datasetReference": {
                "byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"}
            },
        },
    )
    # Copy theme into RegisteredResources
    theme_src = POWERBI_DIR / "Chinar_Theme.json"
    theme_dst = (
        rep_dir / "StaticResources" / "RegisteredResources" / "Chinar_Theme.json"
    )
    theme_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(theme_src, theme_dst)

    def_dir = rep_dir / "definition"
    _write_json(
        def_dir / "version.json", {"$schema": SCHEMA_VERSION, "version": "2.0.0"}
    )
    _write_json(
        def_dir / "report.json",
        {
            "$schema": SCHEMA_REPORT,
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU10",
                    "reportVersionAtImport": {
                        "visual": "2.5.0",
                        "page": "2.0.0",
                        "report": "3.1.0",
                    },
                    "type": "SharedResources",
                },
                "customTheme": {
                    "name": "Chinar_Theme.json",
                    "reportVersionAtImport": {
                        "visual": "2.5.0",
                        "page": "2.0.0",
                        "report": "3.1.0",
                    },
                    "type": "RegisteredResources",
                },
            },
            "resourcePackages": [
                {
                    "name": "RegisteredResources",
                    "type": "RegisteredResources",
                    "items": [
                        {
                            "name": "Chinar_Theme.json",
                            "path": "Chinar_Theme.json",
                            "type": "CustomTheme",
                        }
                    ],
                }
            ],
            "settings": {
                "useStylableVisualContainerHeader": True,
                "exportDataMode": "AllowSummarized",
                "defaultDrillFilterOtherVisuals": True,
            },
        },
    )

    pages = _page_defs()
    _write_json(
        def_dir / "pages" / "pages.json",
        {
            "$schema": SCHEMA_PAGES,
            "pageOrder": [pid for pid, _, _, _ in pages],
            "activePageName": "execOverview",
        },
    )
    for pid, _, pg_json, visuals in pages:
        pg_dir = def_dir / "pages" / pid
        _write_json(pg_dir / "page.json", pg_json)
        for vis in visuals:
            vdir = pg_dir / "visuals" / vis["name"]
            _write_json(vdir / "visual.json", vis)


def build_pbip() -> Path:
    pbip_path = POWERBI_DIR / f"{PROJECT_NAME}.pbip"
    _write_json(
        pbip_path,
        {
            "$schema": SCHEMA_PBIP,
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{PROJECT_NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    build_semantic_model()
    build_report()
    return pbip_path


if __name__ == "__main__":
    p = build_pbip()
    print(f"Generated Power BI Project: {p}")
