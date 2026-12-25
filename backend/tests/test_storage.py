"""Live PostgreSQL assertions. The module owns only its randomly created test database."""

from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest
import sqlalchemy as sa
from disposable import disposable
from sqlalchemy.exc import DBAPIError, IntegrityError

from alembic import command
from app.database import scoped_session
from app.etl.source import WORK_SCOPE
from app.models import Base
from app.models.sales import OrderLine

pytestmark = pytest.mark.integration
D = date(2024, 1, 2)
AT = datetime.fromisoformat("2024-01-02T00:10:00+05:30")
HASH = "a" * 64
TABLES = Base.metadata.tables


def insert(session, table, key=1, scope=WORK_SCOPE, **fields):
    model = TABLES[table]
    values = {"dataset_id": scope, "id": key}
    if "source_key" in model.c:
        values.update(source_key=str(key), revision=1, source_row_id=1)
    session.execute(model.insert().values({**values, **fields}))


def seed(engines, scope):
    # Constraint probes exercise source inserts before promotion. Only the command
    # provenance test promotes this seed, within a rolled-back savepoint.
    public = scope != WORK_SCOPE
    with scoped_session(engines["owner"], scope) as session:
        session.execute(
            TABLES["dataset"]
            .insert()
            .values(
                dataset_id=scope,
                name="Fictional test fixture",
                source_type="public" if public else "simulated",
                source_ref=scope,
                version="1",
                schema_version=1,
                license="test only",
                attribution="fixture",
                manifest_hash=HASH,
                currency=None if public else "INR",
                units="servings",
                revision=0,
                status="active",
                seed=None if public else 7,
                config_hash=None if public else HASH,
                generator_hash=None if public else HASH,
                timezone=None if public else "Asia/Kolkata",
            )
        )
    with scoped_session(engines["runtime"], scope) as s:
        insert(
            s,
            "import_batch",
            scope=scope,
            manifest_hash=HASH,
            mapping_version="1",
            actor="tester",
            base_revision=0,
            started_at=AT,
            status="committing",
        )
        insert(
            s,
            "source_file",
            scope=scope,
            import_batch_id=1,
            position=1,
            file_name="fixture.csv",
            sha256=HASH,
            size_bytes=20,
            format="csv",
        )
        insert(
            s,
            "source_row",
            scope=scope,
            source_file_id=1,
            row_number=2,
            row_hash=HASH,
            outcome="accepted",
        )
        insert(s, "outlet", scope=scope, name=scope)
        insert(
            s,
            "dish",
            scope=scope,
            name="Soup",
            serving_unit="portion",
            unit_price=None if public else 125,
        )
        if scope == "A2":
            insert(
                s, "daily_demand", scope=scope, outlet_id=1, dish_id=1, business_date=D, servings=0
            )
            return
        if scope == "A1":
            insert(
                s,
                "source_row",
                99,
                scope=scope,
                source_file_id=1,
                row_number=3,
                row_hash=HASH,
                outcome="accepted",
            )
            insert(s, "category", 99, scope=scope, name="Only in A1")
            insert(
                s,
                "sales_order",
                scope=scope,
                outlet_id=1,
                ticket_key="0001",
                business_date=D,
                local_time=AT.time(),
                status="open",
            )
            return
        insert(s, "unit", symbol="g")
        insert(s, "unit", 2, symbol="mL")
        insert(s, "ingredient", name="Rice", material_kind="food", unit_id=1)
        insert(s, "ingredient", 2, name="Flour", material_kind="food", unit_id=1)
        insert(s, "supplier", code="S01")
        insert(s, "recipe", dish_id=1, valid_from=D, yield_portions=1)
        insert(s, "recipe_part", ingredient_id=1, recipe_id=1, unit_id=1, input_qty=2)
        insert(
            s,
            "stock_policy",
            outlet_id=1,
            ingredient_id=1,
            supplier_id=1,
            valid_from=D,
            pack_qty=10,
            safety_qty=0,
            lead_days=0,
        )
        insert(s, "purchase", outlet_id=1, supplier_id=1, ordered_on=D, due_on=D, status="received")
        insert(
            s,
            "purchase_line",
            purchase_id=1,
            line_no=1,
            policy_id=1,
            outlet_id=1,
            supplier_id=1,
            ingredient_id=1,
            ordered_qty=10,
            agreed_cost=Decimal("0.00123"),
        )
        insert(
            s,
            "stock_lot",
            policy_id=1,
            outlet_id=1,
            ingredient_id=1,
            supplier_id=1,
            purchase_line_id=1,
            received_on=D,
            received_at=AT,
            expiry_date=D + timedelta(days=1),
            qty=10,
            unit_cost=Decimal("0.00123"),
        )
        insert(
            s,
            "event",
            outlet_id=1,
            booking_date=D,
            service_date=D,
            event_type="office",
            expected_guests=1,
            actual_guests=1,
            status="delivered",
            quote=190,
        )
        insert(
            s,
            "event",
            2,
            outlet_id=1,
            booking_date=D,
            service_date=D,
            event_type="office",
            expected_guests=1,
            status="cancelled",
        )
        insert(s, "event_menu", event_id=1, dish_id=1, planned_portions=1)
        insert(s, "reservation", event_id=1, ingredient_id=1, reserved_qty=2, status="consumed")
        insert(
            s,
            "sales_order",
            outlet_id=1,
            event_id=1,
            billed_state="delivered",
            ticket_key="0001",
            business_date=D,
            ordered_on=D,
            served_at=AT,
            status="completed",
            segment="catering",
            channel="catering",
            gross=100,
            discount=10,
            tax=Decimal("4.50"),
            amount_due=Decimal("94.50"),
        )
        insert(
            s,
            "order_line",
            order_id=1,
            outlet_id=1,
            line_key="01",
            dish_id=1,
            qty=1,
            unit_price=100,
            gross_amount=100,
            discount_amount=10,
            tax_amount=Decimal("4.50"),
            cost_basis="batch",
        )
        insert(
            s,
            "refund",
            line_id=1,
            credit_key="r1",
            posted_at=AT,
            amount=Decimal("3.123456"),
            status="posted",
        )
        insert(
            s,
            "prep_batch",
            recipe_id=1,
            dish_id=1,
            outlet_id=1,
            event_id=1,
            completed_at=AT,
            prepared_portions=2,
            food_cost=Decimal("0.00492"),
        )
        for key, kind, qty in [
            (1, "receipt", 10),
            (2, "issue", -4),
            (3, "raw", -1),
            (4, "adjustment", Decimal("-0.000000001")),
        ]:
            insert(
                s,
                "movement",
                key,
                outlet_id=1,
                ingredient_id=1,
                lot_id=1,
                effective_at=AT,
                kind=kind,
                signed_qty=qty,
                batch_id=1 if kind == "issue" else None,
            )
        insert(s, "adjustment", movement_id=4, movement_kind="adjustment", reason="shrinkage")
        insert(
            s,
            "serving",
            batch_id=1,
            line_id=1,
            dish_id=1,
            outlet_id=1,
            served_at=AT,
            served_portions=1,
        )
        insert(
            s,
            "waste",
            occurred_at=AT,
            movement_id=3,
            movement_kind="raw",
            qty=1,
            unit="g",
            reason="damage",
            cost_numerator=123,
            cost_denominator=1,
        )
        insert(
            s,
            "waste",
            2,
            occurred_at=AT,
            batch_id=1,
            qty=1,
            unit="portion",
            reason="surplus",
            cost_numerator=492,
            cost_denominator=2,
        )
        insert(s, "expense", outlet_id=1, incurred_on=D, event_id=1, kind="transport", amount=25)


@pytest.fixture(scope="module")
def db():
    with disposable() as (cfg, engines):
        command.upgrade(cfg, "head")
        command.check(cfg)
        command.downgrade(cfg, "base")
        assert set(sa.inspect(engines["owner"]).get_table_names()) == {"alembic_version"}
        command.upgrade(cfg, "head")
        command.check(cfg)
        print("Fresh upgrade, downgrade, re-upgrade and both Alembic comparisons succeeded")
        for scope in ("A1", "A2", WORK_SCOPE):
            seed(engines, scope)
        yield engines


def test_migrated_catalog(db):
    with db["owner"].connect() as c:
        assert (
            c.scalar(sa.text("SELECT version_num FROM alembic_version"))
            == "0007_bi_reporting_views"
        )
        assert set(sa.inspect(c).get_table_names()) == set(TABLES) | {"alembic_version"}
        bi_views = set(
            c.scalars(
                sa.text(
                    "SELECT viewname FROM pg_views "
                    "WHERE schemaname='public' AND viewname LIKE 'v_bi_%'"
                )
            )
        )
        assert len(bi_views) == 19
        forced = c.scalars(
            sa.text("""
            SELECT relname FROM pg_class WHERE relnamespace='public'::regnamespace
              AND relrowsecurity AND relforcerowsecurity
        """)
        )
        assert set(forced) == set(TABLES)
        indexes = set(
            c.scalars(sa.text("SELECT indexname FROM pg_indexes WHERE schemaname='public'"))
        )
        assert {i.name for t in TABLES.values() for i in t.indexes} <= indexes
        constraints = set(
            c.scalars(
                sa.text("""
            SELECT conname FROM pg_constraint WHERE connamespace='public'::regnamespace
        """)
            )
        )
        assert {k.name for t in TABLES.values() for k in t.constraints} <= constraints


def test_round_trip(db):
    with scoped_session(db["runtime"], WORK_SCOPE) as s:
        line = s.get(OrderLine, (WORK_SCOPE, 1))
        assert (line.unit_price, line.discount_amount, line.tax_amount) == (100, 10, Decimal("4.5"))
        assert s.scalar(sa.text("SELECT unit_price FROM dish")) == 125
        assert s.scalar(sa.text("SELECT amount FROM refund")) == Decimal("3.123456")
        assert s.scalar(sa.text("SELECT unit_cost FROM stock_lot")) == Decimal("0.00123")
        assert s.scalar(sa.text("SELECT sum(signed_qty) FROM movement")) == Decimal("4.999999999")
        assert s.scalar(sa.text("SELECT count(*) FROM waste")) == 2
        assert s.scalar(sa.text("SELECT amount FROM expense WHERE event_id=1")) == 25
        assert s.scalar(sa.text("SELECT sum(served_portions) FROM serving")) == 1
        s.execute(sa.text("SET LOCAL TIME ZONE 'UTC'"))
        row = s.execute(
            sa.text("SELECT business_date, served_at, customer_id FROM sales_order")
        ).one()
        assert tuple(row) == (D, AT, None)
        assert row.served_at.date() == D - timedelta(days=1)


def test_public_unknowns_and_scope_reuse(db):
    for scope in ("A1", WORK_SCOPE, "A2", "A1"):
        with scoped_session(db["runtime"], scope) as s:
            assert s.scalars(sa.text("SELECT name FROM outlet")).all() == [scope]
            if scope == "A1":
                assert s.scalar(sa.text("SELECT currency FROM dataset")) is None
                assert tuple(
                    s.execute(
                        sa.text(
                            "SELECT ticket_key,local_time,served_at,gross,customer_id "
                            "FROM sales_order"
                        )
                    ).one()
                ) == ("0001", AT.time(), None, None, None)
            if scope == "A2":
                assert s.scalar(sa.text("SELECT servings FROM daily_demand")) == 0
                assert s.scalar(sa.text("SELECT count(*) FROM sales_order")) == 0
        with db["runtime"].connect() as c:
            assert c.scalar(sa.text("SELECT count(*) FROM outlet")) == 0


def test_role_limits(db):
    for login in ("runtime", "reader"):
        with scoped_session(db[login], WORK_SCOPE) as s:
            assert s.scalar(sa.text("SELECT count(*) FROM outlet")) == 1
            assert not s.scalar(
                sa.text("""
                SELECT rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls
                    OR has_schema_privilege('public','CREATE')
                    OR has_table_privilege('dataset_access','INSERT')
                    OR has_table_privilege('movement','DELETE')
                    OR has_table_privilege('order_line','UPDATE')
                FROM pg_roles WHERE rolname = current_user
            """)
            )
    with pytest.raises(DBAPIError) as exc, scoped_session(db["reader"], WORK_SCOPE) as s:
        insert(s, "outlet", 10, name="Denied")
    assert exc.value.orig.sqlstate == "42501"


def test_command_provenance_and_multiple_bills(db):
    with scoped_session(db["runtime"], WORK_SCOPE) as s:
        trial = s.begin_nested()
        promoted = s.execute(sa.text("UPDATE dataset SET revision=1 WHERE revision=0"))
        assert promoted.rowcount == 1
        s.execute(
            sa.text("""
            UPDATE import_batch SET status='committed',committed_revision=1,finished_at=started_at
            WHERE id=1
        """)
        )
        insert(
            s, "command", actor="operator", request_key="invoice-2", payload_hash=HASH, revision=2
        )
        insert(
            s,
            "sales_order",
            2,
            source_row_id=None,
            command_id=1,
            revision=2,
            outlet_id=1,
            event_id=1,
            billed_state="delivered",
            ticket_key="0002",
            business_date=D,
            status="completed",
            segment="catering",
        )
        insert(
            s,
            "order_line",
            2,
            source_row_id=None,
            command_id=1,
            revision=2,
            order_id=2,
            outlet_id=1,
            line_key="1",
            dish_id=1,
            qty=1,
            unit_price=20,
        )
        assert s.scalar(sa.text("SELECT count(*) FROM sales_order WHERE event_id=1")) == 2
        trial.rollback()


def test_wrong_scope_write(db):
    with pytest.raises(DBAPIError) as exc, scoped_session(db["runtime"], WORK_SCOPE) as s:
        insert(s, "outlet", 10, scope="A1", name="Denied")
    assert exc.value.orig.sqlstate == "42501"


def test_rollback_and_cleanup(db):
    engine = db["runtime"]
    with pytest.raises(IntegrityError), scoped_session(engine, WORK_SCOPE) as s:
        insert(s, "supplier", 12, code="rollback")
        insert(s, "supplier", 13, code="rollback")
    assert not s.in_transaction() and engine.pool.checkedout() == 0
    with scoped_session(engine, WORK_SCOPE) as s:
        assert not s.scalar(sa.text("SELECT count(*) FROM supplier WHERE id=12"))
    assert engine.pool.checkedout() == 0


MOVEMENT = dict(outlet_id=1, ingredient_id=1, lot_id=1, effective_at=AT)
BILL = dict(
    outlet_id=1,
    segment="catering",
    ticket_key="bad",
    business_date=D,
    status="completed",
    billed_state="delivered",
)
LOSS = dict(occurred_at=AT, qty=1, unit="g", reason="damage")


@pytest.mark.parametrize(
    ("table", "fields", "state"),
    [
        ("dish", dict(source_row_id=99, name="Bad", serving_unit="portion"), "23503"),
        ("dish", dict(name="Bad", category_id=99, serving_unit="portion"), "23503"),  # A1 only
        ("outlet", dict(name="Duplicate", source_key="1"), "23505"),
        ("outlet", dict(name=None), "23502"),
        ("outlet", dict(name="Untraced", source_row_id=None), "23514"),
        (
            "recipe",
            dict(dish_id=1, valid_from=D + timedelta(days=1), valid_to=D, yield_portions=2),
            "23514",
        ),
        ("recipe_part", dict(recipe_id=1, ingredient_id=2, unit_id=2, input_qty=1), "23503"),
        ("sales_order", dict(**BILL, event_id=2), "23503"),
        ("sales_order", dict(**BILL, event_id=None), "23514"),
        (
            "sales_order",
            dict(outlet_id=1, ticket_key="bad", business_date=D, status="paid"),
            "23514",
        ),
        ("order_line", dict(order_id=1, outlet_id=1, line_key="x", dish_id=1, qty=0), "23514"),
        (
            "order_line",
            dict(
                order_id=1,
                outlet_id=1,
                line_key="x",
                dish_id=1,
                qty=1,
                gross_amount=5,
                discount_amount=6,
            ),
            "23514",
        ),
        (
            "refund",
            dict(line_id=77, credit_key="x", posted_at=AT, amount=1, status="posted"),
            "23503",
        ),
        (
            "refund",
            dict(line_id=1, credit_key="x", posted_at=AT, amount=-1, status="posted"),
            "23514",
        ),
        (
            "refund",
            dict(line_id=1, credit_key="x", posted_at=AT, amount=Decimal("NaN"), status="posted"),
            "23514",
        ),
        ("movement", dict(**MOVEMENT, kind="issue", signed_qty=-2), "23514"),
        ("movement", dict(**MOVEMENT, kind="raw", signed_qty=1), "23514"),
        ("movement", dict(**MOVEMENT, kind="opening", signed_qty=1), "23505"),
        ("movement", dict(**MOVEMENT, kind="issue", signed_qty=-1, batch_id=1), "23505"),
        ("movement", dict(**MOVEMENT, kind="issue", signed_qty=-1, batch_id=88), "23503"),
        ("waste", dict(**LOSS, batch_id=1, movement_id=3, movement_kind="raw"), "23514"),
        ("waste", dict(**LOSS, movement_id=2, movement_kind="raw"), "23503"),
        ("waste", dict(**LOSS, movement_id=3, movement_kind="raw"), "23505"),
        ("waste", dict(**LOSS, movement_id=2), "23514"),
        (
            "coverage",
            dict(
                outlet_id=1,
                business_date=D,
                family="service",
                segment="all",
                state="complete",
                evidence="test",
                promotion=101,
            ),
            "23514",
        ),
        (
            "source_row",
            dict(source_file_id=1, row_number=2, row_hash=HASH, outcome="accepted"),
            "23505",
        ),
    ],
)
def test_rejection(db, table, fields, state):
    with pytest.raises(IntegrityError) as exc, scoped_session(db["runtime"], WORK_SCOPE) as s:
        insert(s, table, 50, **fields)
    assert exc.value.orig.sqlstate == state


def test_duplicate_pk(db):
    with pytest.raises(IntegrityError) as exc, scoped_session(db["runtime"], WORK_SCOPE) as s:
        insert(s, "outlet", 1, source_key="other", name="Duplicate")
    assert exc.value.orig.diag.constraint_name == "pk_outlet"


def test_ledger_plan(db):
    # Roll back synthetic stock postings after measuring a bounded chronological lookup.
    with scoped_session(db["owner"], WORK_SCOPE) as s:
        trial = s.begin_nested()
        s.execute(sa.text("SET LOCAL statement_timeout = 30000"))
        s.execute(
            sa.text("""
            INSERT INTO movement(dataset_id,id,outlet_id,ingredient_id,lot_id,effective_at,
                                 kind,signed_qty,source_key,source_row_id,revision)
            SELECT :scope,n,1,1,1,:at + n * interval '1 second','adjustment',
                   CASE WHEN n % 2 = 0 THEN 1 ELSE -1 END,'trial-' || n,1,1
            FROM generate_series(100,5099) AS n
        """),
            {"at": AT, "scope": WORK_SCOPE},
        )
        s.execute(sa.text("ANALYZE movement"))
        plan = s.scalars(
            sa.text("""
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT id,signed_qty FROM movement
            WHERE dataset_id=:scope AND outlet_id=1 AND ingredient_id=1 AND effective_at >= :start
            ORDER BY effective_at,id LIMIT 25
        """),
            {"start": AT + timedelta(seconds=4500), "scope": WORK_SCOPE},
        ).all()
        print("Ledger plan for 5,004 synthetic postings", *plan, sep="\n")
        assert any("rows=25 loops=1" in line for line in plan)
        trial.rollback()
