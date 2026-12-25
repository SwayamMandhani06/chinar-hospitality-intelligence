"""Add PostgreSQL security-invoker reporting star views for Power BI and exports."""

import re
from pathlib import Path

from alembic import op

revision = "0007_bi_reporting_views"
down_revision = "0006_workspace_auth"
branch_labels = None
depends_on = None

PUBLIC_BI_VIEWS = (
    "v_bi_dim_dataset",
    "v_bi_dim_outlet",
    "v_bi_dim_category",
    "v_bi_dim_dish",
    "v_bi_dim_ingredient",
    "v_bi_dim_date",
    "v_bi_fact_sales_lines",
    "v_bi_fact_sales_orders",
    "v_bi_fact_inventory_movements",
    "v_bi_fact_inventory_lots",
    "v_bi_fact_catering_events",
    "v_bi_fact_waste",
    "v_bi_fact_expenses",
    "v_bi_fact_shrinkage",
    "v_bi_fact_forecasts",
    "v_bi_fact_customer_segments",
    "v_bi_reconciliation_summary",
)
RUNTIME_ONLY_BI_VIEWS = (
    "v_bi_dim_customer",
    "v_bi_fact_customer_rfm",
)
ALL_BI_VIEWS = (*PUBLIC_BI_VIEWS, *RUNTIME_ONLY_BI_VIEWS)


def role(key: str) -> str:
    value = op.get_context().config.attributes[key]
    if not re.fullmatch("[a-z][a-z0-9_]{0,62}", value):
        raise ValueError("Invalid database role identifier")
    return f'"{value}"'


READER_SUPPORT_TABLES = (
    "model_run",
    "forecast_run",
    "segment_run",
)


def upgrade() -> None:
    runtime, reader = role("runtime"), role("reader")
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in ddl.strip().removesuffix(";").split(";\n"):
        stmt = statement.strip()
        if stmt:
            op.execute(stmt)
    for table in READER_SUPPORT_TABLES:
        op.execute(f"GRANT SELECT ON {table} TO {reader}")
    for view in PUBLIC_BI_VIEWS:
        op.execute(f"GRANT SELECT ON {view} TO {runtime}")
        op.execute(f"GRANT SELECT ON {view} TO {reader}")
    for view in RUNTIME_ONLY_BI_VIEWS:
        op.execute(f"GRANT SELECT ON {view} TO {runtime}")


def downgrade() -> None:
    context = op.get_context()
    if not context.as_sql:
        name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
        if not re.fullmatch(
            "chinar_test_[0-9a-f]{16}", name
        ) or name != context.config.attributes.get("disposable"):
            raise RuntimeError("Downgrade is limited to the disposable test database")
    reader = role("reader")
    for view in reversed(ALL_BI_VIEWS):
        op.execute(f"DROP VIEW IF EXISTS {view} CASCADE")
    for table in READER_SUPPORT_TABLES:
        op.execute(f"REVOKE SELECT ON {table} FROM {reader}")
