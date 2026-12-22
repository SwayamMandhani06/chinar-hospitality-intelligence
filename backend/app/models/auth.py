"""Administrator accounts and server-side session records."""

from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, check, one_of


class AdminUser(Base):
    __tablename__ = "admin_user"
    id: Mapped[int] = mapped_column(sa.BigInteger(), sa.Identity(), primary_key=True)
    username: Mapped[str]
    email: Mapped[str]
    display_name: Mapped[str]
    role: Mapped[str]
    password_hash: Mapped[str]
    is_active: Mapped[bool] = mapped_column(sa.Boolean(), server_default=sa.text("true"))
    failed_attempts: Mapped[int] = mapped_column(sa.Integer(), server_default=sa.text("0"))
    locked_until: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    last_login_at: Mapped[datetime | None]
    __table_args__ = (
        sa.UniqueConstraint("username"),
        sa.UniqueConstraint("email"),
        one_of("role", "administrator", "manager", "analyst", "reviewer"),
        check(
            "identity",
            "btrim(username) <> '' AND btrim(email) <> '' AND btrim(display_name) <> ''",
        ),
        check("attempts", "failed_attempts >= 0"),
    )


class AuthSession(Base):
    __tablename__ = "auth_session"
    id: Mapped[str] = mapped_column(primary_key=True)
    user_id: Mapped[int]
    csrf_token: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
    last_seen_at: Mapped[datetime] = mapped_column(server_default=sa.func.now())
    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["admin_user.id"],
            name="fk_auth_session_user",
            ondelete="CASCADE",
        ),
        check("id", "id ~ '^[0-9a-f]{64}$'"),
        check("csrf", "csrf_token ~ '^[0-9a-f]{64}$'"),
        check("expiry", "expires_at > created_at"),
        sa.Index("ix_auth_session_user", "user_id", "expires_at"),
    )
