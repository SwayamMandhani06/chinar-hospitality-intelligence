"""Add administrator authentication tables and enable the Chinar business workspace."""

import re
from pathlib import Path

from alembic import op

revision = "0006_workspace_auth"
down_revision = "0005_customers"
branch_labels = None
depends_on = None

WORK = "'B-work-a8c70231b2443961'"
CHINAR = "'B-chinar-513d6eeeaacf52'"
WRITABLE = f"({WORK}, {CHINAR})"

FACTS = """outlet unit category dish ingredient supplier customer recipe recipe_part event
event_menu
reservation prep_batch expense stock_policy purchase purchase_line stock_lot movement adjustment
waste closing_control coverage sales_order order_line refund serving daily_demand rejected
receipt_observation item_observation""".split()

UPDATES = {
    "event": "decision_date,status,actual_guests,expected_guests,revision",
    "event_menu": "planned_portions,revision",
    "reservation": "status,revision",
    "prep_batch": "closed_at,revision",
    "purchase": "status,revision",
    "sales_order": "status,served_at,local_time,billed_state,revision",
}


def role():
    name = op.get_context().config.attributes["runtime"]
    if not re.fullmatch("[a-z][a-z0-9_]{0,62}", name):
        raise ValueError("Invalid runtime")
    return f'"{name}"'


def upgrade():
    runtime = role()
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf8")
    for statement in ddl.strip().removesuffix(";").split(";\n"):
        op.execute(statement.strip())

    for table in ("admin_user", "auth_session"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY auth_runtime_access ON {table} USING (true) WITH CHECK (true)")
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON {table} TO {runtime}")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE admin_user_id_seq TO {runtime}")

    # Expand writable workspace policies to include both B-work and B-chinar while preserving
    # strict immutability for A1, A2, B-small, and B-full.
    for table in FACTS:
        op.execute(f"DROP POLICY immutable_seed ON {table}")
        op.execute(f"""CREATE POLICY immutable_seed ON {table} AS RESTRICTIVE FOR INSERT
            WITH CHECK (
              (command_id IS NULL AND revision=1 AND (SELECT revision FROM dataset)=0)
              OR (dataset_id IN {WRITABLE} AND command_id IS NOT NULL AND revision>1
                  AND revision=(SELECT revision+1 FROM dataset))
            )""")

    op.execute("DROP POLICY no_reference_commands ON command")
    op.execute(f"""CREATE POLICY no_reference_commands ON command AS RESTRICTIVE
        FOR INSERT WITH CHECK (dataset_id IN {WRITABLE} AND revision>1
          AND revision=(SELECT revision+1 FROM dataset))""")

    op.execute("DROP TRIGGER check_revision ON dataset")
    op.execute("DROP FUNCTION public.check_revision()")
    op.execute(f"""CREATE FUNCTION public.check_revision() RETURNS trigger
        LANGUAGE plpgsql SET search_path=pg_catalog AS $$
        BEGIN
          IF NEW.revision <> OLD.revision + 1 OR
             (OLD.dataset_id NOT IN {WRITABLE} AND OLD.revision <> 0) THEN
            RAISE EXCEPTION 'Invalid revision transition' USING ERRCODE='23514';
          END IF;
          RETURN NEW;
        END; $$""")
    op.execute("""CREATE TRIGGER check_revision BEFORE UPDATE OF revision ON dataset
        FOR EACH ROW EXECUTE FUNCTION public.check_revision()""")

    for table in UPDATES:
        predicate = f"dataset_id IN {WRITABLE} AND command_id IS NOT NULL"
        op.execute(f"DROP POLICY workspace_edits ON {table}")
        op.execute(f"""CREATE POLICY workspace_edits ON {table} AS RESTRICTIVE FOR UPDATE
            USING ({predicate}) WITH CHECK ({predicate})""")

    # Allow audited menu item updates in the Chinar business workspace without altering lines.
    op.execute(f"""CREATE POLICY workspace_edits ON dish AS RESTRICTIVE FOR UPDATE
        USING (dataset_id={CHINAR}) WITH CHECK (dataset_id={CHINAR})""")
    op.execute(f"GRANT UPDATE (name,category_id,unit_price,revision) ON dish TO {runtime}")


def downgrade():
    context = op.get_context()
    if not context.as_sql:
        name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
        if not re.fullmatch(
            "chinar_test_[0-9a-f]{16}", name
        ) or name != context.config.attributes.get("disposable"):
            raise RuntimeError("Disposable databases only")
    runtime = role()

    op.execute(f"REVOKE UPDATE (name,category_id,unit_price,revision) ON dish FROM {runtime}")
    op.execute("DROP POLICY workspace_edits ON dish")

    for table in UPDATES:
        predicate = f"dataset_id={WORK} AND command_id IS NOT NULL"
        op.execute(f"DROP POLICY workspace_edits ON {table}")
        op.execute(f"""CREATE POLICY workspace_edits ON {table} AS RESTRICTIVE FOR UPDATE
            USING ({predicate}) WITH CHECK ({predicate})""")

    op.execute("DROP TRIGGER check_revision ON dataset")
    op.execute("DROP FUNCTION public.check_revision()")
    op.execute(f"""CREATE FUNCTION public.check_revision() RETURNS trigger
        LANGUAGE plpgsql SET search_path=pg_catalog AS $$
        BEGIN
          IF NEW.revision <> OLD.revision + 1 OR
             (OLD.dataset_id <> {WORK} AND OLD.revision <> 0) THEN
            RAISE EXCEPTION 'Invalid revision transition' USING ERRCODE='23514';
          END IF;
          RETURN NEW;
        END; $$""")
    op.execute("""CREATE TRIGGER check_revision BEFORE UPDATE OF revision ON dataset
        FOR EACH ROW EXECUTE FUNCTION public.check_revision()""")

    op.execute("DROP POLICY no_reference_commands ON command")
    op.execute(f"""CREATE POLICY no_reference_commands ON command AS RESTRICTIVE
        FOR INSERT WITH CHECK (dataset_id={WORK} AND revision>1
          AND revision=(SELECT revision+1 FROM dataset))""")

    for table in FACTS:
        op.execute(f"DROP POLICY immutable_seed ON {table}")
        op.execute(f"""CREATE POLICY immutable_seed ON {table} AS RESTRICTIVE FOR INSERT
            WITH CHECK (
              (command_id IS NULL AND revision=1 AND (SELECT revision FROM dataset)=0)
              OR (dataset_id={WORK} AND command_id IS NOT NULL AND revision>1
                  AND revision=(SELECT revision+1 FROM dataset))
            )""")

    op.drop_table("auth_session")
    op.drop_table("admin_user")
