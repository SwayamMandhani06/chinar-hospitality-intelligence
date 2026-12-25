"""Offline registry and transaction-local runtime permissions."""

from contextlib import contextmanager

from scripts.hospitality.validate import require
from sqlalchemy import text

from app.database import scoped_session
from app.models import Base

from .source import MAPPING

TABLES = Base.metadata.tables


def scalar(s, sql, **params):
    return s.scalar(text(sql), params)


def guard(s):
    require(
        scalar(
            s,
            """SELECT NOT (rolsuper OR rolbypassrls OR rolcreaterole OR rolcreatedb)
            AND current_setting('server_version_num')::integer / 10000 = 17
            AND (current_database()='chinar_dev'
                 OR current_database() ~ '^chinar_test_[0-9a-f]{16}$')
            FROM pg_roles WHERE rolname=current_user""",
        ),
        "unsafe database or role",
    )
    s.execute(text("SET LOCAL statement_timeout='15min'"))
    s.execute(text("SET LOCAL lock_timeout='20s'"))
    s.execute(text("SET LOCAL search_path=pg_catalog,public,pg_temp"))


def register(owner, src, principal):
    src.verify()
    with scoped_session(owner, src.scope) as s:
        guard(s)
        require(
            scalar(s, "SELECT version_num FROM alembic_version")
            in ("0005_customers", "0006_workspace_auth", "0007_bi_reporting_views"),
            "migration",
        )
        require(
            scalar(
                s,
                """SELECT NOT (rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole)
            AND rolname<>current_user AND NOT has_schema_privilege(rolname,'public','CREATE')
            FROM pg_roles WHERE rolname=:actor""",
                actor=principal,
            ),
            "invalid operator",
        )
        if scalar(s, "SELECT count(*) FROM dataset"):
            require(
                scalar(s, "SELECT manifest_hash FROM dataset") == src.identity
                and scalar(
                    s, "SELECT permission FROM dataset_access WHERE principal=:p", p=principal
                )
                == "operator",
                "registration conflict",
            )
            return
        s.execute(TABLES["dataset"].insert(), src.registry())
        s.execute(
            TABLES["dataset_access"].insert(),
            dict(dataset_id=src.scope, id=1, principal=principal, permission="operator"),
        )


@contextmanager
def runtime(engine, src):
    with scoped_session(engine, src.scope) as s:
        guard(s)
        require(
            scalar(s, "SELECT has_table_privilege('dataset_access','SELECT')"),
            "private role required",
        )
        require(
            scalar(
                s,
                """SELECT NOT has_schema_privilege('public','CREATE')
            AND NOT has_table_privilege('dataset','INSERT')
            AND EXISTS (SELECT 1 FROM dataset_access WHERE principal=current_user
                        AND permission='operator')""",
            ),
            "operator grant required",
        )
        secured = s.scalars(
            text("""SELECT relname FROM pg_class
            WHERE relnamespace='public'::regnamespace AND relrowsecurity AND relforcerowsecurity
            AND row_security_active(oid)""")
        )
        require(set(TABLES) <= set(secured), "forced dataset isolation required")
        expected = src.registry()
        row = s.execute(TABLES["dataset"].select()).mappings().one()
        require(
            all(row[k] == v for k, v in expected.items() if k not in ("revision", "source_at")),
            "release or version conflict",
        )
        yield s


def audit(s, src, batch, revision, outcome, action):
    s.execute(
        text("""INSERT INTO audit_entry(dataset_id,id,actor,import_batch_id,action,outcome,revision)
        SELECT :scope,coalesce(max(id),0)+1,current_user,:batch,:action,:outcome,:revision
        FROM audit_entry"""),
        dict(scope=src.scope, batch=batch, action=action, outcome=outcome, revision=revision),
    )


def attempt(engine, src):
    # Caller holds the release advisory lock. This separate commit survives a process exit.
    with runtime(engine, src) as s:
        rev = scalar(s, "SELECT revision FROM dataset")
        for old in s.scalars(
            text("""UPDATE import_batch SET status='failed',finished_at=clock_timestamp()
            WHERE status in ('committing','previewing','ready')
            AND mapping_version=:v RETURNING id"""),
            {"v": MAPPING},
        ).all():
            audit(s, src, old, rev, "failure", "interrupted")
        batch = scalar(s, "SELECT coalesce(max(id),0)+1 FROM import_batch")
        s.execute(
            TABLES["import_batch"].insert(),
            dict(
                dataset_id=src.scope,
                id=batch,
                manifest_hash=src.identity,
                mapping_version=MAPPING,
                actor=scalar(s, "SELECT current_user"),
                base_revision=rev,
                status="previewing",
            ),
        )
        s.execute(
            TABLES["source_file"].insert(),
            [
                dict(
                    dataset_id=src.scope,
                    id=batch * 100 + i,
                    import_batch_id=batch,
                    position=i,
                    file_name=n,
                    sha256=src.files[n]["sha256"],
                    size_bytes=src.files[n]["bytes"],
                    format="csv",
                )
                for i, n in enumerate(sorted(src.files), 1)
            ],
        )
        return batch, rev


def finish(s, src, batch, status, action):
    revision = scalar(s, "SELECT revision FROM dataset")
    result = s.execute(
        text("""UPDATE import_batch SET status=:status,finished_at=clock_timestamp(),
        committed_revision=:rev WHERE id=:id AND status IN ('previewing','committing','ready')"""),
        dict(status=status, id=batch, rev=revision if status == "committed" else None),
    )
    if result.rowcount:
        outcome = {"replayed": "replayed", "committed": "success"}.get(status, "failure")
        audit(s, src, batch, revision, outcome, action)
    else:
        require(status in ("invalid", "failed"), "stale attempt")


def receipt(s, src):
    row = s.execute(
        text("""SELECT id,manifest_hash,mapping_version FROM import_batch
        WHERE status='committed'""")
    ).one_or_none()
    if row:
        require(row[1:] == (src.identity, MAPPING), "different committed release")
        return row.id
    return None


def history(s):
    return [
        dict(r)
        for r in s.execute(
            text("""WITH totals AS (
          SELECT f.import_batch_id,count(*) as rows_read,
            count(*) FILTER (WHERE outcome='accepted') AS accepted,
            count(*) FILTER (WHERE outcome='duplicate') AS duplicates,
            count(*) FILTER (WHERE outcome='quarantined') AS quarantined,
            count(*) FILTER (WHERE outcome='rejected') AS rejected
          FROM source_file f JOIN source_row r ON r.source_file_id=f.id GROUP BY f.import_batch_id
        )
        SELECT b.id,b.status,b.actor,b.started_at,b.finished_at,
        b.base_revision,b.committed_revision,b.manifest_hash,b.mapping_version,a.action,
        t.rows_read,t.accepted,t.duplicates,t.quarantined,t.rejected,
        extract(epoch from b.finished_at-b.started_at) as duration
        FROM import_batch b LEFT JOIN audit_entry a ON a.import_batch_id=b.id
        LEFT JOIN totals t ON t.import_batch_id=b.id
        ORDER BY b.id DESC LIMIT 100""")
        ).mappings()
    ]


def issues(s):
    return [
        dict(r)
        for r in s.execute(
            text("""SELECT f.import_batch_id,f.file_name,i.field,
        i.error_code,i.severity,count(*) AS occurrences,min(r.row_number) AS first_row
        FROM issue i JOIN source_row r ON r.id=i.source_row_id
        JOIN source_file f ON f.id=r.source_file_id
        GROUP BY 1,2,3,4,5 ORDER BY 1,2,4""")
        ).mappings()
    ]
