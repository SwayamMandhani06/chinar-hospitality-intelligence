"""Offline checks compare the actual versioned migration with PostgreSQL model DDL."""

from io import StringIO
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateIndex, CreateTable

from alembic import command
from app.database import scoped_session
from app.etl.source import RELEASES, WORK_SCOPE, catalogue
from app.models import Base

INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def normalized(ddl):
    return " ".join(str(ddl).split())


def test_frozen_schema_and_policies():
    configure_mappers()
    output = StringIO()
    cfg = Config(str(INI), output_buffer=output)
    assert ScriptDirectory.from_config(cfg).get_heads() == ["0007_bi_reporting_views"]
    command.upgrade(cfg, "head", sql=True)
    upgrade = normalized(output.getvalue())
    tables = Base.metadata.sorted_tables
    assert len(tables) == len(Base.registry.mappers) == 45
    assert upgrade.count("CREATE TABLE ") == len(tables) + 1  # + alembic_version
    assert upgrade.count("CREATE VIEW v_bi_") == 19
    assert "WITH (security_invoker = true)" in upgrade
    assert "CREATE TRIGGER check_revision BEFORE UPDATE OF revision ON dataset" in upgrade
    assert WORK_SCOPE == catalogue("B-work").scope
    assert all(catalogue(code).scope != WORK_SCOPE for code in RELEASES)
    assert f"OLD.dataset_id NOT IN ('{WORK_SCOPE}'," in upgrade
    assert (
        "CREATE POLICY no_reference_commands ON command AS RESTRICTIVE FOR INSERT "
        f"WITH CHECK (dataset_id IN ('{WORK_SCOPE}',"
    ) in upgrade
    assert upgrade.count("CREATE POLICY workspace_edits ON ") == 13
    assert f"dataset_id IN ('{WORK_SCOPE}'," in upgrade
    for table in tables:
        if "source_key" in table.c:
            assert (
                f"CREATE POLICY immutable_seed ON {table.name} AS RESTRICTIVE FOR INSERT "
                "WITH CHECK ( (command_id IS NULL AND revision=1 "
                "AND (SELECT revision FROM dataset)=0) "
                f"OR (dataset_id IN ('{WORK_SCOPE}',"
            ) in upgrade
        for ddl in [CreateTable(table), *(CreateIndex(i) for i in table.indexes)]:
            assert normalized(ddl.compile(dialect=dialect())) in upgrade
        assert f"ALTER TABLE {table.name} FORCE ROW LEVEL SECURITY" in upgrade
        assert all(c.name and len(c.name) <= 63 for c in table.constraints)
        assert not any(isinstance(c.type, sa.Float) for c in table.columns)
        if table.name in {"admin_user", "auth_session"}:
            continue
        assert f"CREATE POLICY release_scope ON {table.name} " in upgrade
        for fk in table.foreign_key_constraints:
            assert fk.column_keys[0] == fk.elements[0].column.name == "dataset_id"
            assert fk.ondelete == "RESTRICT"
            parent = fk.referred_table
            assert any(
                list(key.columns) == [link.column for link in fk.elements]
                for key in parent.constraints
                if isinstance(key, (sa.PrimaryKeyConstraint, sa.UniqueConstraint))
            )
    reverse = StringIO()
    command.downgrade(Config(str(INI), output_buffer=reverse), "head:base", sql=True)
    drops = [line for line in reverse.getvalue().splitlines() if line.startswith("DROP TABLE ")]
    added = [
        "receipt_observation",
        "item_observation",
        "model_run",
        "forecast_run",
        "segment_run",
        "segment_assignment",
        "admin_user",
        "auth_session",
    ]
    migration_order = [t for t in tables if t.name not in added] + [
        Base.metadata.tables[n] for n in added
    ]
    assert drops == [
        *(f"DROP TABLE {table.name};" for table in reversed(migration_order)),
        "DROP TABLE alembic_version;",
    ]


def test_blank_scope_fails_before_checkout():
    with pytest.raises(ValueError, match="dataset"):
        with scoped_session(None, " "):
            pytest.fail("unexpected checkout")
