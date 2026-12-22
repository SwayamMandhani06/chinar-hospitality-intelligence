from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    operator_sha256: str | None = Field(None, pattern=r"^[a-f0-9]{64}$", repr=False)
    operator_releases: list[
        Literal["A1", "A2", "B-small", "B-full", "B-work", "B-chinar"]
    ] = Field(default_factory=list)
    session_cookie_name: str = "chinar_session"
    session_ttl_minutes: int = Field(default=480, ge=15, le=1440)
    login_rate_limit_attempts: int = Field(default=8, ge=3, le=50)
    login_rate_limit_window_seconds: int = Field(default=300, ge=30, le=3600)
    db_host: str = Field(min_length=1)
    db_driver: Literal["psycopg", "psycopg2"] = "psycopg"
    db_port: int = Field(default=5433, ge=1, le=65535)
    postgres_db: str = Field(pattern=r"^[a-z][a-z0-9_]{0,62}$")
    db_user: str = Field(pattern=r"^[a-z][a-z0-9_]{0,62}$")
    db_password: SecretStr = Field(min_length=16)
    cors_origins: list[str] = Field(min_length=1)

    @field_validator("db_user")
    @classmethod
    def require_app_user(cls, value: str) -> str:
        if value == "postgres":
            raise ValueError("Use a dedicated application role")
        return value

    @field_validator("cors_origins")
    @classmethod
    def require_origins(cls, values: list[str]) -> list[str]:
        for origin in values:
            parts = urlsplit(origin)
            if (
                parts.scheme not in {"http", "https"}
                or not parts.hostname
                or parts.username is not None
                or "*" in origin
                or any(c.isspace() for c in origin)
                or origin != f"{parts.scheme}://{parts.netloc}"
                or parts.port == 0
            ):
                raise ValueError("Use explicit HTTP origins without paths or credentials")
        return values

    def database_url(self) -> URL:
        return URL.create(
            f"postgresql+{self.db_driver}",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.postgres_db,
        )
