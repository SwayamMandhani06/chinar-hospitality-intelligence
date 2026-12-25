"""Bounded HTTP adapter. Only byte-identical, installed releases can be promoted."""

import csv
import hashlib
import hmac
import re
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal

from fastapi import Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from scripts.hospitality.validate import Invalid
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from .access import Envelope, access, permitted
from .auth import has_permission
from .etl import pipeline, template
from .etl.source import MAPPING, release
from .resources import Page, describe, router, seek

ROOT = "/{dataset_id}/imports"
LIMIT = 2_100_000
FORM = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["files"],
                    "properties": {
                        "files": {
                            "type": "array",
                            "maxItems": 32,
                            "items": {"type": "string", "format": "binary"},
                        }
                    },
                }
            }
        },
    }
}


class Preview(Envelope):
    attempt: str
    mapping: str
    digest: str
    status: Literal["ready", "invalid", "preview_only"]
    report: dict
    token: str | None = None
    expires_at: datetime | None = None
    idempotency_key: str | None = None


def parts(media, body):
    # Deliberately narrow multipart profile. No nested parts, encoded names or extra fields.
    match = re.fullmatch(r"multipart/form-data; boundary=([a-zA-Z0-9_-]{1,70})", media)
    if not match:
        raise HTTPException(415)
    boundary = b"--" + match[1].encode()
    chunks = body.split(boundary, 34)
    if chunks[0] or not 3 <= len(chunks) <= 34 or chunks[-1] not in (b"--", b"--\r\n"):
        raise HTTPException(400)
    result = {}
    for chunk in chunks[1:-1]:
        header, sep, data = chunk.partition(b"\r\n\r\n")
        if len(header) > 512 or not sep or not data.endswith(b"\r\n"):
            raise HTTPException(400)
        item = re.fullmatch(
            rb'\r\nContent-Disposition: form-data; name="files"; '
            rb'filename="([a-z0-9_-]{1,80}\.(?:csv|xlsx))"'
            rb"(?:\r\nContent-Type: [a-z0-9.+/-]{1,120})?",
            header,
            re.I,
        )
        if not item:
            raise HTTPException(415)
        name = item[1].decode()
        if name in result or not data[:-2]:
            raise HTTPException(422)
        if len(data) - 2 > 2_000_000:
            raise HTTPException(413)
        result[name] = data[:-2]
    return result


def signature(request, src, attempt, revision, expires):
    payload = f"{src.scope}:{src.identity}:{MAPPING}:{attempt}:{revision}:{expires}"
    return hmac.digest(request.app.state.signing_key, payload.encode(), "sha256").hex()


def inspect_group(request, src, files, mapping):
    with access(request, src) as (_, rev):
        ctx = describe(src, rev)
    attempt = secrets.token_hex(16)
    result = Preview(
        request_id=request.state.request_id,
        context=ctx,
        attempt=attempt,
        mapping=mapping,
        digest=src.identity,
        status="invalid",
        report={"error": "INVALID_SOURCE"},
    )
    if mapping == "demand":
        if src.code != "A2" or len(files) != 1:
            raise HTTPException(422)
        name, data = next(iter(files.items()))
        result.digest = hashlib.sha256(data).hexdigest()
        with TemporaryDirectory(prefix="chinar-demand-") as folder:
            path = Path(folder) / ("input" + Path(name).suffix.lower())
            path.write_bytes(data)
            try:
                report = template.inspect_template(path)
            except Exception:
                result.report = {"error": "INVALID_TEMPLATE", "required": template.FIELDS}
                return result
            result.report = dict(report, columns=template.FIELDS, format=path.suffix)
            if not report["rejected"]:
                result.status = "preview_only"
            return result
    if ctx.import_mode == "cli":
        raise HTTPException(413)
    if files.keys() != src.files.keys() or any(
        hashlib.sha256(data).hexdigest() != src.files[name]["sha256"]
        for name, data in files.items()
    ):
        result.report = {"error": "FILE_SET_OR_DIGEST_MISMATCH", "required": sorted(src.files)}
        return result
    try:
        local = release(src.code)
        report = pipeline.preview(local)
    except (Invalid, OSError, ValueError, KeyError, csv.Error):
        return result
    expires = int(time.time()) + 900
    result.status = "ready"
    result.report = {
        k: report[k] for k in ("files", "outcomes", "issues", "read", "sample", "mapped")
    }
    result.report["columns"] = {
        name: next(
            csv.reader(
                [data.splitlines()[0].decode("utf-8-sig")],
                delimiter=";" if src.code == "A2" else ",",
            )
        )
        for name, data in files.items()
    }
    result.expires_at = datetime.fromtimestamp(expires, UTC)
    result.token = signature(request, src, attempt, rev, expires)
    result.idempotency_key = src.identity
    return result


@router.post(ROOT + "/preview", openapi_extra=FORM, tags=["Imports"])
async def preview(
    request: Request, dataset_id: str, mapping: Literal["hospitality/1", "demand"]
) -> Preview:
    """Upload all pinned CSV files or one A2 demand template for validation only."""
    if not has_permission(getattr(request.state, "actor_role", "administrator"), "import"):
        raise HTTPException(403)
    src = permitted(request, dataset_id)
    if src.code in ("B-work", "B-chinar"):
        raise HTTPException(403)
    if set(request.query_params) != {"mapping"}:
        raise HTTPException(422)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > LIMIT:
            raise HTTPException(413)
        body.extend(chunk)
    files = parts(request.headers.get("content-type", ""), bytes(body))
    result = await run_in_threadpool(inspect_group, request, src, files, mapping)
    request.state.outcome = result.status
    return result


class Confirmation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    token: str = Field(pattern="^[a-f0-9]{64}$")
    digest: str = Field(pattern="^[a-f0-9]{64}$")
    expected_revision: int = Field(ge=0, le=1)
    expires: int = Field(gt=0, le=9999999999)


class Receipt(Envelope):
    batch: int
    attempt_batch: int
    status: Literal["committed", "replayed"]
    inserted: int
    reconciliation: Literal["passed"] = "passed"


@router.post(ROOT + "/{attempt}/commit", tags=["Imports"])
def commit(
    request: Request,
    dataset_id: str,
    attempt: str,
    body: Confirmation,
    key: Annotated[str, Header(alias="Idempotency-Key", pattern="^[a-f0-9]{64}$")],
) -> Receipt:
    """Confirm a validated installed release. Use the manifest digest as the key."""
    if not has_permission(getattr(request.state, "actor_role", "administrator"), "import"):
        raise HTTPException(403)
    src = permitted(request, dataset_id)
    if request.query_params or len(request.headers.getlist("idempotency-key")) != 1:
        raise HTTPException(422)
    if not re.fullmatch("[a-f0-9]{32}", attempt) or src.code not in ("B-small", "A2"):
        raise HTTPException(404)
    expected = signature(request, src, attempt, body.expected_revision, body.expires)
    if (
        key != src.identity
        or body.digest != key
        or body.expires <= time.time()
        or not hmac.compare_digest(expected, body.token)
    ):
        raise HTTPException(409)
    with access(request, src) as (_, rev):
        if rev < body.expected_revision:
            raise HTTPException(409)
    try:
        local = release(src.code)
        local.verify()
        result = pipeline.run(request.app.state.engine, local)
    except (Invalid, OSError, ValueError, KeyError, csv.Error):
        raise HTTPException(409) from None
    request.state.batch = result["batch"]
    request.state.outcome = result["status"]
    return Receipt(
        request_id=request.state.request_id,
        context=describe(src, result["revision"]),
        batch=result.get("receipt", result["batch"]),
        attempt_batch=result["batch"],
        status=result["status"],
        inserted=sum(
            result.get("mapped", {}).get(name, 0) for name in describe(src, 1).capabilities
        ),
    )


class Detail(Envelope):
    batch: int
    status: str
    started_at: datetime
    finished_at: datetime | None
    duration_seconds: str | None
    rows_read: int | None
    actor: str
    action: str | None
    reconciliation: str
    files: dict[str, str]
    outcomes: dict[str, int]
    occurrences: dict[str, int]


def batch_info(s, batch):
    row = (
        s.execute(
            text("""SELECT status,started_at,finished_at,actor,
          (SELECT action FROM audit_entry WHERE import_batch_id=:batch
           ORDER BY id DESC LIMIT 1) AS action,
        extract(epoch from finished_at-started_at)::text AS duration_seconds
        FROM import_batch WHERE id=:batch"""),
            {"batch": batch},
        )
        .mappings()
        .one_or_none()
    )
    if not row:
        raise HTTPException(404)
    return row


Batch = Annotated[int, Field(gt=0, le=2**63 - 1)]


@router.get(ROOT + "/{batch}", tags=["Imports"])
def detail(request: Request, dataset_id: str, batch: Batch) -> Detail:
    if request.query_params:
        raise HTTPException(422)
    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        row = batch_info(s, batch)

        def counts(statement):
            return dict(s.execute(text(statement), {"batch": batch}).tuples().all())

        outcomes = counts("""SELECT outcome,count(*) FROM source_row r JOIN source_file f
                ON f.id=r.source_file_id WHERE f.import_batch_id=:batch GROUP BY outcome""")
        return Detail(
            request_id=request.state.request_id,
            context=describe(src, rev),
            batch=batch,
            **row,
            reconciliation="passed" if row["status"] == "committed" else "unavailable",
            files=counts("SELECT file_name,sha256 FROM source_file WHERE import_batch_id=:batch"),
            outcomes=outcomes,
            rows_read=sum(outcomes.values()) if outcomes else None,
            occurrences=counts("""SELECT severity,count(*) FROM issue i JOIN source_row r
                ON r.id=i.source_row_id JOIN source_file f ON f.id=r.source_file_id
                WHERE f.import_batch_id=:batch GROUP BY severity"""),
        )


class Issue(BaseModel):
    id: int
    file_name: str
    sheet: str | None
    row_number: int
    field: str | None
    error_code: str
    severity: str


class Issues(Envelope):
    items: list[Issue]
    next_cursor: str | None
    filters: dict


@router.get(ROOT + "/{batch}/issues", tags=["Imports"])
def issues(
    request: Request, dataset_id: str, batch: Batch, params: Annotated[Page, Query()]
) -> Issues:
    from sqlalchemy import select

    from .etl.storage import TABLES

    src = permitted(request, dataset_id)
    with access(request, src) as (s, rev):
        batch_info(s, batch)
        i, r, f = (TABLES[name] for name in ("issue", "source_row", "source_file"))
        stmt = (
            select(
                i.c.id,
                f.c.file_name,
                r.c.sheet,
                r.c.row_number,
                i.c.field,
                i.c.error_code,
                i.c.severity,
            )
            .select_from(i.join(r).join(f))
            .where(f.c.import_batch_id == batch)
        )
        stmt, sign, filters = seek(request, params, rev, stmt, i.c.id)
        rows = s.execute(stmt).mappings().all()
        return Issues(
            request_id=request.state.request_id,
            context=describe(src, rev),
            filters=filters,
            items=rows[: params.limit],
            next_cursor=sign(rows[-2]["id"]) if len(rows) > params.limit else None,
        )
