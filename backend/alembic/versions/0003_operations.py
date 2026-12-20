"""Close reference promotion and restrict updates to command-owned simulation records."""

import re

from alembic import op

revision = "0003_operations"
down_revision = "0002_observations"
branch_labels = depends_on = None

WORK = "'B-work-a8c70231b2443961'"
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
    # Forced RLS scopes the revision lookup. Every release can receive its initial
    # seed, but only the designated workspace can accept subsequent commands.
    for table in FACTS:
        op.execute(f"""CREATE POLICY immutable_seed ON {table} AS RESTRICTIVE FOR INSERT
            WITH CHECK (
              (command_id IS NULL AND revision=1 AND (SELECT revision FROM dataset)=0)
              OR (dataset_id={WORK} AND command_id IS NOT NULL AND revision>1
                  AND revision=(SELECT revision+1 FROM dataset))
            )""")
    op.execute(f"""CREATE POLICY no_reference_commands ON command AS RESTRICTIVE
        FOR INSERT WITH CHECK (dataset_id={WORK} AND revision>1
          AND revision=(SELECT revision+1 FROM dataset))""")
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
    for table, cols in UPDATES.items():
        predicate = f"dataset_id={WORK} AND command_id IS NOT NULL"
        op.execute(f"""CREATE POLICY workspace_edits ON {table} AS RESTRICTIVE FOR UPDATE
            USING ({predicate}) WITH CHECK ({predicate})""")
        op.execute(f"GRANT UPDATE ({cols}) ON {table} TO {runtime}")


def downgrade():
    context = op.get_context()
    if not context.as_sql:
        name = op.get_bind().exec_driver_sql("SELECT current_database()").scalar_one()
        if not re.fullmatch("chinar_test_[0-9a-f]{16}", name) or (
            name != context.config.attributes.get("disposable")
        ):
            raise RuntimeError("Disposable databases only")
    for table, cols in UPDATES.items():
        op.execute(f"REVOKE UPDATE ({cols}) ON {table} FROM {role()}")
        op.execute(f"DROP POLICY workspace_edits ON {table}")
    op.execute("DROP TRIGGER check_revision ON dataset")
    op.execute("DROP FUNCTION public.check_revision()")
    op.execute("DROP POLICY no_reference_commands ON command")
    for table in FACTS:
        op.execute(f"DROP POLICY immutable_seed ON {table}")
