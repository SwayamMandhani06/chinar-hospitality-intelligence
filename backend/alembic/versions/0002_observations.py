"""Preserve non-sales observations under the same forced scope as their sources."""

import re
from pathlib import Path

from alembic import op

revision = "0002_observations"
down_revision = "0001_hospitality"
branch_labels = depends_on = None
TABLES = ("receipt_observation", "item_observation")


def upgrade():
    runtime = op.get_context().config.attributes["runtime"]
    if not re.fullmatch("[a-z][a-z0-9_]{0,62}", runtime):
        raise ValueError("Invalid role")
    statements = Path(__file__).with_suffix(".sql").read_text(encoding="utf8")
    predicate = "dataset_id = nullif(current_setting('chinar.dataset_id', true), '')"
    for table, statement in zip(
        TABLES, statements.strip().removesuffix(";").split(";\n"), strict=True
    ):
        op.execute(statement.strip())
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY release_scope ON {table} USING ({predicate}) WITH CHECK ({predicate})"
        )
        op.execute(f'GRANT SELECT, INSERT ON {table} TO "{runtime}"')


def downgrade():
    context = op.get_context()
    if not context.as_sql:
        name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
        if not re.fullmatch(
            "chinar_test_[0-9a-f]{16}", name
        ) or name != context.config.attributes.get("disposable"):
            raise RuntimeError("Disposable databases only")
    for table in reversed(TABLES):
        op.drop_table(table)
