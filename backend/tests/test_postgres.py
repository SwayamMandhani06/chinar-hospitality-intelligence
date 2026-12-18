import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import Settings
from app.main import create_app


@pytest.mark.integration
def test_postgres_application_connection():
    settings = Settings()
    app = create_app(settings)
    with TestClient(app) as client:
        response = client.get("/api/v1/ready")
        assert response.status_code == 200, response.text
        with app.state.engine.connect() as conn:
            row = conn.execute(text("""
                SELECT current_database(), current_user,
                       current_setting('server_version_num')::int / 10000,
                       rolsuper, rolcreatedb, rolcreaterole, rolbypassrls
                FROM pg_roles WHERE rolname = current_user
            """)).one()
            assert tuple(row) == (
                settings.postgres_db, settings.db_user, 17, False, False, False, False
            )
