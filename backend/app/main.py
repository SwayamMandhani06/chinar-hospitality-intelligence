import json
import logging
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
from starlette.exceptions import HTTPException

from . import database
from .config import Settings

logger = logging.getLogger("uvicorn.error.chinar")
router = APIRouter(prefix="/api/v1")


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class Ready(BaseModel):
    status: Literal["ready"] = "ready"


class Failure(BaseModel):
    code: str
    message: str
    request_id: str


def error(request: Request, status: int, code: str, message: str) -> JSONResponse:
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
        version="0.1.0",
        docs_url="/docs" if development else None,
        redoc_url=None,
        openapi_url="/openapi.json" if development else None,
        lifespan=lifespan,
    )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code, message = {
            404: ("NOT_FOUND", "Resource not found."),
            405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
            503: ("DATABASE_UNAVAILABLE", "PostgreSQL is unavailable."),
        }.get(exc.status_code, ("REQUEST_FAILED", "Request failed."))
        return error(request, exc.status_code, code, message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        return error(request, 422, "INVALID_REQUEST", "Check request parameters.")

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request.state.request_id = uuid4().hex
        start = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            # Never log a DB exception, URL, query string or supplied payload.
            response = error(request, 500, "INTERNAL_ERROR", "Request failed.")
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        event = {
            "event": "http_request",
            "request_id": request.state.request_id,
            "route": getattr(request.scope.get("route"), "path", "unmatched"),
            "method": request.method,
            "status": response.status_code,
            "duration_ms": round((perf_counter() - start) * 1000, 1),
        }
        logger.info(json.dumps(event))
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET"],
        allow_credentials=False,
        expose_headers=["X-Request-ID"],
    )
    app.include_router(router)
    return app
