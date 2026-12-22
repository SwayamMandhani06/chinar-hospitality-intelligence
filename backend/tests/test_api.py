import json
import logging
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine
from sqlalchemy.exc import OperationalError

from app.config import Settings
from app.main import create_app


def config(**overrides):
    values = {
        "app_env": "test",
        "db_host": "127.0.0.1",
        "db_port": 5433,
        "postgres_db": "probe_test",
        "db_user": "test_app",
        "db_password": "fixture-only-value",
        "cors_origins": ["http://127.0.0.1:3001"],
    }
    return Settings(_env_file=None, **(values | overrides))


@pytest.fixture
def engine():
    return MagicMock(spec=Engine)


@pytest.fixture
def client(engine):
    with TestClient(create_app(config(), lambda _: engine)) as test_client:
        yield test_client
    engine.dispose.assert_called_once()


def test_liveness_never_acquires_connection(client, engine):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["cache-control"] == "no-store"
    engine.connect.assert_not_called()


def test_readiness_probes_on_every_request(client, engine):
    query = engine.connect.return_value.__enter__.return_value.scalar
    query.side_effect = [1, 0, 1]
    for status in (200, 503, 200):
        response = client.get("/api/v1/ready")
        assert response.status_code == status
        if status == 200:
            assert response.json() == {"status": "ready"}
    assert [str(call.args[0]) for call in query.call_args_list] == ["SELECT 1"] * 3


@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        (OperationalError("private", {}, ValueError("secret")), 503, "DATABASE_UNAVAILABLE"),
        (RuntimeError("secret"), 500, "INTERNAL_ERROR"),
    ],
)
def test_failure_is_sanitized(client, engine, failure, status, code, caplog):
    caplog.set_level(logging.INFO, logger="uvicorn.error.chinar")
    engine.connect.side_effect = failure
    response = client.get("/api/v1/ready")
    assert response.status_code == status
    assert response.json()["code"] == code
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert "secret" not in response.text + caplog.text
    assert "private" not in response.text + caplog.text
    event = next(r for r in caplog.records if r.name == "uvicorn.error.chinar")
    assert json.loads(event.message)["status"] == status
    assert client.get("/api/v1/health").status_code == 200


@pytest.mark.parametrize(
    "invalid",
    [
        {"db_password": ""},
        {"db_port": 65536},
        {"db_user": "postgres"},
        {"cors_origins": ["*"]},
        {"cors_origins": ["https://example.org/path"]},
        {"cors_origins": ["http://user:password@example.org"]},
        {"cors_origins": []},
    ],
)
def test_invalid_settings(invalid):
    with pytest.raises(ValidationError):
        config(**invalid)


def test_url_escapes_and_redacts_password():
    settings = config(db_password="a:@/?secret&other")
    assert settings.database_url().password == settings.db_password.get_secret_value()
    assert "secret&other" not in str(settings.database_url()) + str(settings)


def test_missing_password(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    with pytest.raises(ValidationError, match="db_password"):
        Settings(_env_file=None)


def test_errors_and_docs(client, engine):
    assert client.get("/docs").status_code == 404
    assert client.get("/api/v1/unknown").json()["code"] == "NOT_FOUND"
    assert client.post("/api/v1/ready").json()["code"] == "METHOD_NOT_ALLOWED"
    with TestClient(create_app(config(app_env="development"), lambda _: MagicMock())) as dev:
        assert dev.get("/docs").status_code == 200
        paths = dev.get("/openapi.json").json()["paths"]
        assert {path for path in paths if not path.startswith("/api/v1/datasets")} == {
            "/api/v1/health",
            "/api/v1/ready",
            "/api/v1/auth/login",
            "/api/v1/auth/session",
            "/api/v1/auth/logout",
            "/api/v1/workspace",
        }
        assert "/api/v1/datasets" in paths


def test_restricted_cors(client):
    allowed = "http://127.0.0.1:3001"
    response = client.get("/api/v1/health", headers={"Origin": allowed})
    assert response.headers["access-control-allow-origin"] == allowed
    assert response.headers["access-control-allow-credentials"] == "true"
    response = client.options(
        "/api/v1/health",
        headers={"Origin": "https://other.invalid", "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
