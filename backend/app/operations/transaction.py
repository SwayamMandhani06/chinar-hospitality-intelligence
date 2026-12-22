"""One scoped row lock, one command, one revision. No caller-supplied SQL identifiers."""

import hashlib
import json
from collections import defaultdict
from datetime import date, datetime, time
from decimal import Decimal
from fractions import Fraction

from fastapi import HTTPException
from scripts.hospitality.validate import Invalid
from sqlalchemy import select, text
from sqlalchemy.exc import DataError, IntegrityError

from ..access import permitted
from ..auth import has_permission
from ..etl import storage
from ..etl.simulated import IST
from ..etl.source import CHINAR_WORK, WORK_SCOPE, WRITABLE_CODES, WRITABLE_SCOPES
from .commands import Confirmation
from .common import rows


def ensure(condition, status=422):
    if not condition:
        raise HTTPException(status)


def exact(value, places):
    integer = Fraction(value) * 10**places
    ensure(integer.denominator == 1)
    return Decimal(integer.numerator).scaleb(-places)


class Writer:
    def __init__(self, s, rev, day, actor, key, digest, scope=WORK_SCOPE):
        self.s, self.revision, self.day, self.scope = s, rev, day, scope
        self.at = datetime.combine(day, time(23, 59), tzinfo=IST)
        self.ids = {}
        self.affected = defaultdict(list)
        self.command_id = self.create(
            "command", actor=actor, request_key=key, payload_hash=digest, revision=rev
        )

    def create(self, name, /, **data):
        table = storage.TABLES[name]
        if name not in self.ids:
            self.ids[name] = storage.scalar(self.s, f"SELECT coalesce(max(id),0) FROM {name}")
        self.ids[name] += 1
        key = self.ids[name]
        if "source_key" in table.c:
            data.update(
                command_id=self.command_id,
                source_key=f"op/{self.command_id}/{key}",
                revision=self.revision,
                available_at=self.at,
            )
            self.affected[name].append(key)
        self.s.execute(table.insert().values(dataset_id=self.scope, id=key, **data))
        return key

    def get(self, name, key, owned=False):
        t = storage.TABLES[name]
        row = self.s.execute(select(t).where(t.c.id == key)).mappings().one_or_none()
        ensure(row is not None, 404)
        if owned:
            ensure(row["command_id"] is not None, 403)
        return row

    def update(self, name, key, **changes):
        t = storage.TABLES[name]
        stmt = t.update().where(t.c.id == key)
        if not (name == "dish" and self.scope != WORK_SCOPE):
            stmt = stmt.where(t.c.command_id.is_not(None))
        ensure(self.s.execute(stmt.values(revision=self.revision, **changes)).rowcount == 1, 409)
        self.affected[name].append(key)

    def scalar(self, sql, **params):
        return storage.scalar(self.s, sql, **params)

    def many(self, sql, **params):
        return list(rows(self.s, sql, params))

    def reconcile(self):
        # All new postings share the terminal minute. Sequence ids break ties.
        if "movement" in self.affected:
            ensure(
                not self.scalar(
                    """
              SELECT EXISTS(SELECT 1 FROM (
                SELECT sum(signed_qty) OVER (PARTITION BY lot_id ORDER BY effective_at,id)
                  AS remaining FROM movement WHERE lot_id IN
                    (SELECT lot_id FROM movement WHERE command_id=:cmd)
              ) l WHERE remaining<0)""",
                    cmd=self.command_id,
                ),
                409,
            )


def execute(request, dataset_id, body, key, handler, *args):
    src = permitted(request, dataset_id)
    ensure(src.code in WRITABLE_CODES and dataset_id in WRITABLE_SCOPES, 403)
    ensure(has_permission(getattr(request.state, "actor_role", "administrator"), "write"), 403)
    ensure(not request.query_params and len(request.headers.getlist("idempotency-key")) == 1)
    ensure(body.business_date == date.fromisoformat(src.meta["date_coverage"][1]))
    action = handler.__name__
    digest = hashlib.sha256(
        json.dumps([action, args, body.model_dump(mode="json")], sort_keys=True).encode()
    ).hexdigest()
    key = hashlib.sha256(key.encode()).hexdigest()
    origin_label = (
        "Chinar Hospitality 1-year workspace"
        if src.code == CHINAR_WORK
        else "simulation from B-small"
    )
    try:
        with storage.runtime(request.app.state.engine, src) as s:
            s.execute(text("SET LOCAL statement_timeout='10s'"))
            storage.scalar(
                s, "SELECT pg_advisory_xact_lock(hashtextextended(:scope,0))", scope=dataset_id
            )
            rev = storage.scalar(s, "SELECT revision FROM dataset FOR UPDATE")
            ensure(rev and storage.receipt(s, src), 409)
            db_role = storage.scalar(s, "SELECT current_user")
            actor = getattr(request.state, "actor_username", None) or db_role
            old = s.execute(
                text("""SELECT c.id,c.actor,c.payload_hash,c.revision,a.action
               FROM command c JOIN audit_entry a ON a.command_id=c.id
               WHERE c.request_key=:key"""),
                dict(key=key),
            ).one_or_none()
            if old:
                ensure(old.actor == actor and old.payload_hash == digest, 409)
                return Confirmation(
                    dataset_id=dataset_id,
                    release=src.code,
                    origin=origin_label,
                    command_id=old.id,
                    revision=old.revision,
                    request_id=request.state.request_id,
                    replayed=True,
                    affected=json.loads(old.action)["records"],
                )
            ensure(body.expected_revision == rev, 409)
            writer = Writer(s, rev + 1, body.business_date, actor, key, digest, scope=dataset_id)
            handler(writer, body, *args)
            writer.reconcile()
            audit = json.dumps(
                dict(
                    operation=action,
                    records=writer.affected,
                    business_date=str(writer.day),
                    request_id=request.state.request_id,
                )
            )
            writer.create(
                "audit_entry",
                command_id=writer.command_id,
                actor=actor,
                action=audit,
                outcome="success",
                revision=rev + 1,
            )
            ensure(
                s.execute(
                    text("UPDATE dataset SET revision=revision+1 WHERE revision=:rev"),
                    dict(rev=rev),
                ).rowcount
                == 1,
                409,
            )
            return Confirmation(
                dataset_id=dataset_id,
                release=src.code,
                origin=origin_label,
                command_id=writer.command_id,
                request_id=request.state.request_id,
                revision=rev + 1,
                replayed=False,
                affected=writer.affected,
            )
    except Invalid:
        raise HTTPException(403) from None
    except (IntegrityError, DataError):
        raise HTTPException(409) from None
