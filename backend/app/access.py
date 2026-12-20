"""Loopback operator access. HTTP grants can only narrow the database grant."""

import hashlib
import hmac
from contextlib import contextmanager
from datetime import datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from scripts.hospitality.validate import Invalid
from sqlalchemy import select, text

from .database import scoped_session
from .etl import storage
from .etl.source import RELEASES, WORK, catalogue


class Context(BaseModel):
    dataset_id: str
    release: str
    name: str
    source_type: str
    version: str
    attribution: str | None
    source_ref: str
    license: str
    timezone: str | None
    currency: str | None
    source_units: str
    units: str
    limitations: str | None
    revision: int
    coverage: list[str]
    capabilities: list[str]
    import_mode: str
    import_status: str
    last_import: datetime | None = None
    unavailable: dict[str, str]


class Envelope(BaseModel):
    request_id: str
    context: Context


def authenticate(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
):
    cfg = request.app.state.settings
    if not credentials or len(request.headers.getlist("authorization")) != 1:
        raise HTTPException(401)
    digest = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    if (
        cfg.app_env == "production"
        or not cfg.operator_sha256
        or not hmac.compare_digest(digest, cfg.operator_sha256)
    ):
        raise HTTPException(401)
    if request.headers.get("origin") and request.headers["origin"] not in cfg.cors_origins:
        raise HTTPException(403)
    if len(request.query_params.multi_items()) != len(request.query_params):
        raise HTTPException(422)
    if request.method == "GET" and (
        request.headers.get("content-length", "0") != "0" or "transfer-encoding" in request.headers
    ):
        raise HTTPException(400)
    return [catalogue(code) for code in (*RELEASES, WORK) if code in cfg.operator_releases]


def permitted(request: Request, dataset_id: str):
    for src in request.state.sources:
        if src.scope == dataset_id:
            request.state.release = src.code
            return src
    raise HTTPException(404)


def authorize(request: Request, sources: Annotated[list, Depends(authenticate)]):
    request.state.sources = sources


@contextmanager
def access(request, src):
    engine = request.app.state.engine
    with scoped_session(engine, src.scope) as s:
        table = storage.TABLES["dataset"]
        if not s.scalar(select(table.c.dataset_id).where(table.c.dataset_id == src.scope)):
            raise HTTPException(404)
    try:
        snapshot = engine.execution_options(isolation_level="REPEATABLE READ")
        with storage.runtime(snapshot, src) as s:
            s.execute(text("SET LOCAL statement_timeout='10s'"))
            revision = storage.scalar(s, "SELECT revision FROM dataset")
            yield s, revision
    except Invalid:
        raise HTTPException(403) from None
