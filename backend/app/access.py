"""Loopback operator and administrator session access with CSRF and RBAC."""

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

from .auth import permitted_codes_for_role, require_csrf, resolve_session
from .database import scoped_session
from .etl import storage
from .etl.source import CHINAR_WORK, RELEASES, WORK, catalogue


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
    if request.headers.get("origin") and request.headers["origin"] not in cfg.cors_origins:
        raise HTTPException(403)
    if len(request.query_params.multi_items()) != len(request.query_params):
        raise HTTPException(422)
    if request.method == "GET" and (
        request.headers.get("content-length", "0") != "0" or "transfer-encoding" in request.headers
    ):
        raise HTTPException(400)

    # 1. Cookie session authentication (primary client-facing path)
    if not credentials and not request.headers.getlist("authorization"):
        resolved = resolve_session(request)
        if not resolved:
            raise HTTPException(401)
        user, csrf_token, _ = resolved
        if request.method in ("POST", "PATCH", "PUT", "DELETE"):
            require_csrf(request, csrf_token)
        request.state.auth_user = user
        request.state.actor_role = user.role
        request.state.actor_username = user.username
        codes = permitted_codes_for_role(user.role)
        return [catalogue(code) for code in (*RELEASES, WORK, CHINAR_WORK) if code in codes]

    # 2. Internal/test Bearer token authentication (development/test automation only)
    if not credentials or len(request.headers.getlist("authorization")) != 1:
        raise HTTPException(401)
    digest = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    if (
        cfg.app_env == "production"
        or not cfg.operator_sha256
        or not hmac.compare_digest(digest, cfg.operator_sha256)
    ):
        raise HTTPException(401)
    request.state.actor_role = "administrator"
    request.state.actor_username = None
    return [
        catalogue(code)
        for code in (*RELEASES, WORK, CHINAR_WORK)
        if code in cfg.operator_releases
    ]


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
