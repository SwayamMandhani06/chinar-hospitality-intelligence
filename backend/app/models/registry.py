"""Release metadata, source coordinates, validation and write history."""

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, Scoped, check, one_of, ref, unique


class Dataset(Base):
    __tablename__ = "dataset"
    dataset_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    source_type: Mapped[str]
    source_ref: Mapped[str]
    version: Mapped[str]
    schema_version: Mapped[int]
    license: Mapped[str]
    attribution: Mapped[str | None]
    manifest_hash: Mapped[str]
    seed: Mapped[int | None]
    generator_hash: Mapped[str | None]
    config_hash: Mapped[str | None]
    currency: Mapped[str | None]
    units: Mapped[str]
    timezone: Mapped[str | None]
    limitations: Mapped[str | None]
    revision: Mapped[int]
    status: Mapped[str]
    source_at: Mapped[datetime | None]
    registered_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    __table_args__ = (
        sa.UniqueConstraint("source_type", "source_ref", "version"),
        one_of("source_type", "public", "simulated", "authorized"),
        one_of("status", "registered", "active", "archived"),
        check(
            "identity",
            "btrim(dataset_id) <> '' AND btrim(source_ref) <> '' "
            "AND btrim(license) <> '' AND btrim(version) <> ''",
        ),
        check("version", "revision >= 0 AND schema_version > 0"),
        check("digest", "manifest_hash ~ '^[0-9a-f]{64}$'"),
        check("currency", "currency ~ '^[A-Z]{3}$'"),
        check("author", "source_type <> 'public' OR coalesce(btrim(attribution), '') <> ''"),
        check(
            "scenario",
            "source_type <> 'simulated' OR (seed IS NOT NULL "
            "AND generator_hash IS NOT NULL AND generator_hash ~ '^[0-9a-f]{64}$' "
            "AND config_hash IS NOT NULL AND config_hash ~ '^[0-9a-f]{64}$')",
        ),
    )


class DatasetAccess(Scoped):
    __tablename__ = "dataset_access"
    principal: Mapped[str]
    permission: Mapped[str]
    __table_args__ = (unique("principal"), one_of("permission", "operator", "reviewer"))


class ImportBatch(Scoped):
    __tablename__ = "import_batch"
    manifest_hash: Mapped[str]
    mapping_version: Mapped[str]
    actor: Mapped[str]
    base_revision: Mapped[int]
    committed_revision: Mapped[int | None]
    started_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    finished_at: Mapped[datetime | None]
    status: Mapped[str]
    __table_args__ = (
        one_of(
            "status",
            "previewing",
            "invalid",
            "ready",
            "committing",
            "committed",
            "failed",
            "replayed",
            "expired",
        ),
        check("digest", "manifest_hash ~ '^[0-9a-f]{64}$'"),
        check("interval", "finished_at >= started_at"),
        check(
            "receipt",
            "base_revision >= 0 AND ((status = 'committed') = "
            "(committed_revision IS NOT NULL)) AND (status <> 'committed' OR "
            "(finished_at IS NOT NULL AND committed_revision = base_revision + 1))",
        ),
        sa.Index(
            "uq_import_committed",
            "dataset_id",
            "manifest_hash",
            unique=True,
            postgresql_where=sa.text("status = 'committed'"),
        ),
        unique("committed_revision"),
    )


class SourceFile(Scoped):
    __tablename__ = "source_file"
    import_batch_id: Mapped[int]
    position: Mapped[int]
    file_name: Mapped[str]
    sha256: Mapped[str]
    size_bytes: Mapped[int]
    format: Mapped[str]
    __table_args__ = (
        ref("import_batch"),
        unique("import_batch_id", "position"),
        check("file", "size_bytes >= 0 AND position > 0 AND sha256 ~ '^[0-9a-f]{64}$'"),
        one_of("format", "csv", "xlsx"),
    )


class SourceRow(Scoped):
    __tablename__ = "source_row"
    source_file_id: Mapped[int]
    sheet: Mapped[str | None]
    row_number: Mapped[int]
    row_hash: Mapped[str]
    business_key: Mapped[str | None]
    outcome: Mapped[str]
    __table_args__ = (
        ref("source_file"),
        sa.UniqueConstraint(
            "dataset_id",
            "source_file_id",
            "sheet",
            "row_number",
            postgresql_nulls_not_distinct=True,
        ),
        check("position", "row_number > 0 AND row_hash ~ '^[0-9a-f]{64}$'"),
        one_of("outcome", "pending", "accepted", "rejected", "duplicate", "quarantined"),
    )


class Issue(Scoped):
    __tablename__ = "issue"
    source_row_id: Mapped[int]
    field: Mapped[str | None]
    error_code: Mapped[str]
    severity: Mapped[str]
    __table_args__ = (
        ref("source_row"),
        one_of("severity", "warning", "error"),
        sa.Index("ix_issue_row", "dataset_id", "source_row_id"),
    )


class Command(Scoped):
    __tablename__ = "command"
    actor: Mapped[str]
    request_key: Mapped[str]
    payload_hash: Mapped[str]
    revision: Mapped[int]
    __table_args__ = (
        unique("request_key"),
        check("request", "payload_hash ~ '^[0-9a-f]{64}$' AND revision > 0"),
    )


class AuditEntry(Scoped):
    __tablename__ = "audit_entry"
    command_id: Mapped[int | None]
    import_batch_id: Mapped[int | None]
    actor: Mapped[str]
    action: Mapped[str]
    outcome: Mapped[str]
    revision: Mapped[int]
    recorded_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    __table_args__ = (
        ref("command"),
        ref("import_batch"),
        check("context", "revision >= 0 AND num_nonnulls(command_id, import_batch_id) = 1"),
        one_of("outcome", "success", "failure", "replayed", "denied"),
    )
