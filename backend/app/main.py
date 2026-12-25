import json
import logging
import secrets
from collections.abc import Callable
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException

from . import auth, database, imports, workspace
from .analytics.router import router as analytics
from .config import Settings
from .customers.router import router as customers
from .forecast.router import router as forecasts
from .operations.router import router as operations
from .operations.writes import router as writes
from .reports.router import router as reports

logger = logging.getLogger("uvicorn.error.chinar")
router = APIRouter(prefix="/api/v1")


def database_failure(exc):
    """Only fixed labels and a validated SQLSTATE may leave the exception."""
    if isinstance(exc, PoolTimeout):
        return "pool_timeout"
    original = getattr(exc, "orig", None)
    state = getattr(original, "sqlstate", None)
    if not (state and len(state) == 5 and state.isascii() and state.isalnum()):
        state = "unknown"
    message = getattr(getattr(original, "diag", None), "message_primary", "") or ""
    if state == "57014" and "statement timeout" in message:
        state += "_statement_timeout"
    elif state == "53100" and "shared memory" in message:
        state += "_shared_memory"
    sql = getattr(exc, "statement", None) or ""
    for marker, label in (
        ("WITH tickets AS", "tickets"),
        ("WITH allocations AS", "allocations"),
        ("FROM receipt_observation", "receipts"),
        ("FROM daily_demand", "demand"),
        ("FROM coverage", "coverage"),
        ("FROM waste", "losses"),
        ("FROM movement", "movements"),
        ("FROM expense", "expenses"),
    ):
        if marker in sql:
            return f"{label}_{state}"
    return f"database_{state}"


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Ready(BaseModel):
    status: Literal["ready"] = "ready"


class Failure(BaseModel):
    code: str
    message: str
    request_id: str


def error(request: Request, status: int, code: str, message: str) -> JSONResponse:
    request.state.failure_code = code
    body = Failure(code=code, message=message, request_id=request.state.request_id)
    return JSONResponse(body.model_dump(), status_code=status)


@router.get("/health")
def health() -> Health:
    """Liveness only. This route does not acquire a database connection."""
    return Health()


@router.get("/ready", responses={503: {"model": Failure}})
def ready(request: Request) -> Ready:
    """Check the application role against PostgreSQL on every request."""
    try:
        if database.probe(request.app.state.engine):
            return Ready()
    except SQLAlchemyError:
        pass
    raise HTTPException(503)


def create_app(
    settings: Settings | None = None,
    engine_factory: Callable[[Settings], Engine] = database.open_engine,
) -> FastAPI:
    config = settings or Settings()
    development = config.app_env == "development"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = engine_factory(config)
        try:
            yield
        finally:
            app.state.engine.dispose()

    app = FastAPI(
        title="Chinar Intelligence",
        version="0.8.0",
        docs_url="/docs" if development else None,
        redoc_url=None,
        openapi_url="/openapi.json" if development else None,
        lifespan=lifespan,
    )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code, message = {
            400: ("BAD_REQUEST", "Check request encoding."),
            401: ("AUTH_REQUIRED", "Supply operator credentials."),
            403: ("FORBIDDEN", "Check operator access."),
            409: ("CONFLICT", "Refresh the release or preview."),
            413: ("TOO_LARGE", "Use the offline loader."),
            415: ("UNSUPPORTED_MEDIA", "Check file format."),
            422: ("INVALID_REQUEST", "Check fields and release capabilities."),
            429: ("RATE_LIMITED", "Too many authentication attempts. Try again later."),
            404: ("NOT_FOUND", "Resource not found."),
            405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
            503: ("DATABASE_UNAVAILABLE", "PostgreSQL is unavailable."),
        }.get(exc.status_code, ("REQUEST_FAILED", "Request failed."))
        return error(request, exc.status_code, code, message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        if any(e["type"] == "json_invalid" for e in exc.errors()):
            return error(request, 400, "BAD_REQUEST", "Check JSON encoding.")
        return error(request, 422, "INVALID_REQUEST", "Check request parameters.")

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = uuid4().hex
        start = perf_counter()
        try:
            body_limit = (
                4096
                if request.url.path.endswith("/commit")
                else 1_000_000
                if request.url.path.endswith("/imports/expenses")
                else 32768
            )
            if (
                request.method in ("POST", "PATCH")
                and not request.url.path.endswith("/imports/preview")
                and (
                    "transfer-encoding" in request.headers
                    or not request.headers.get("content-length", "").isdigit()
                    or int(request.headers["content-length"]) > body_limit
                )
            ):
                response = error(request, 413, "TOO_LARGE", "Use a bounded confirmation.")
            else:
                response = await call_next(request)
        except SQLAlchemyError as exc:
            response = error(request, 503, "DATABASE_UNAVAILABLE", "PostgreSQL is unavailable.")
            request.state.failure_code = database_failure(exc)
        except Exception:
            # Never log a DB exception, URL, query string or supplied payload.
            response = error(request, 500, "INTERNAL_ERROR", "Request failed.")
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if config.app_env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        event = {
            "event": "http_request",
            "request_id": request.state.request_id,
            "route": getattr(request.scope.get("route"), "path", "unmatched"),
            "method": request.method,
            "status": response.status_code,
            "duration_ms": round((perf_counter() - start) * 1000, 1),
        }
        for key in ("release", "batch", "outcome", "failure_code"):
            if hasattr(request.state, key):
                event[key] = getattr(request.state, key)
        level = logging.WARNING if response.status_code == 503 else logging.INFO
        logger.log(level, json.dumps(event))
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token"],
        allow_credentials=True,
        expose_headers=["X-Request-ID", "Content-Disposition"],
    )
    app.state.settings = config
    app.state.signing_key = secrets.token_bytes(32)
    app.include_router(router)
    app.include_router(
        auth.router,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 422, 429, 500, 503)},
    )
    app.include_router(
        workspace.router,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 422, 500, 503)},
    )
    app.include_router(
        customers,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (401, 403, 404, 409, 422, 500, 503)},
    )
    app.include_router(
        forecasts,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (401, 403, 404, 409, 422, 500, 503)},
    )
    app.include_router(
        writes,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 422, 500, 503)},
    )
    app.include_router(
        operations,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 422, 500, 503)},
    )
    app.include_router(
        analytics,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 422, 500, 503)},
    )
    app.include_router(
        imports.router,
        prefix="/api/v1",
        responses={
            n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 415, 422, 500, 503)
        },
    )
    app.include_router(
        reports,
        prefix="/api/v1",
        responses={n: {"model": Failure} for n in (400, 401, 403, 404, 409, 413, 422, 500, 503)},
    )
    return app
