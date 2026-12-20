"""Scope derived runs independently of immutable historical records."""

import re
from pathlib import Path

from alembic import op

revision = "0005_customers"
down_revision = "0004_forecasts"
branch_labels = None
depends_on = None
TABLES = ("segment_run", "segment_assignment")


def upgrade():
    runtime = op.get_context().config.attributes["runtime"]
    if not re.fullmatch("[a-z][a-z0-9_]{0,62}", runtime):
        raise ValueError("Invalid role")
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf8")
    for statement in ddl.strip().removesuffix(";").split(";\n"):
        op.execute(statement)
    predicate = "dataset_id = nullif(current_setting('chinar.dataset_id', true), '')"
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"""CREATE POLICY release_scope ON {table} USING ({predicate})
          WITH CHECK ({predicate} AND revision=(SELECT revision FROM dataset)
            AND EXISTS (SELECT 1 FROM dataset_access WHERE principal=current_user
               AND permission='operator'))""")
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
