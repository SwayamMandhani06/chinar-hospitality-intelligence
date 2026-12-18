"""Create scoped hospitality storage and restrict access to the selected release."""

import re
from pathlib import Path

from alembic import op

revision = "0001_hospitality"
down_revision = None
branch_labels = None
depends_on = None

# Frozen PostgreSQL DDL. Statements have no embedded semicolons or procedural blocks.
DDL = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
TABLES = re.findall(r"^CREATE TABLE ([a-z_]+) ", DDL, re.MULTILINE)
PRIVATE = {
    "dataset_access",
    "import_batch",
    "source_file",
    "source_row",
    "issue",
    "command",
    "audit_entry",
    "customer",
}


def role(key):
    value = op.get_context().config.attributes[key]
    if not re.fullmatch("[a-z][a-z0-9_]{0,62}", value):
        raise ValueError("Invalid role identifier")
    return f'"{value}"'


def upgrade() -> None:
    runtime, reader = role("runtime"), role("reader")
    if runtime == reader:
        raise ValueError("Separate read and application roles required")
    for statement in DDL.strip().removesuffix(";").split(";\n"):
        op.execute(statement.strip())

    predicate = "dataset_id = nullif(current_setting('chinar.dataset_id', true), '')"
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY release_scope ON {table} USING ({predicate}) WITH CHECK ({predicate})"
        )
        op.execute(f"GRANT SELECT ON {table} TO {runtime}")
        if table not in PRIVATE:
            op.execute(f"GRANT SELECT ON {table} TO {reader}")
        if table not in {"dataset", "dataset_access"}:
            op.execute(f"GRANT INSERT ON {table} TO {runtime}")
    op.execute(f"GRANT UPDATE (revision) ON dataset TO {runtime}")
    op.execute(
        f"GRANT UPDATE (status, finished_at, committed_revision) ON import_batch TO {runtime}"
    )


def downgrade() -> None:
    context = op.get_context()
    if not context.as_sql:
        name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
        if not re.fullmatch("chinar_test_[0-9a-f]{16}", name) or (
            name != context.config.attributes.get("disposable")
        ):
            raise RuntimeError("Downgrade is limited to the disposable test database")
    for table in reversed(TABLES):
        op.drop_table(table)
