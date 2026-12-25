"""Administrator authentication, password hashing, RBAC, CSRF, and rate limiting."""

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from .etl.source import CHINAR_WORK, RELEASES

router = APIRouter(prefix="/auth", tags=["Authentication"])

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "administrator": frozenset({"read", "write", "import", "export", "manage_settings"}),
    "manager": frozenset({"read", "write", "export"}),
    "analyst": frozenset({"read", "export"}),
    "reviewer": frozenset({"read", "export"}),
}

_LOGIN_RATE_LOCKOUT: dict[str, deque[float]] = defaultdict(deque)


def hash_password(password: str) -> str:
    """Hash a password using standard-library scrypt with a 16-byte random salt."""
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    salt = secrets.token_bytes(16)
    n, r, p = 16384, 8, 1
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${derived.hex()}"


_DUMMY_SCRYPT_HASH = hash_password(secrets.token_urlsafe(24))


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored scrypt hash in constant time."""
    try:
        alg, n_s, r_s, p_s, salt_hex, hash_hex = stored_hash.split("$")
        if alg != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(expected),
        )
        return hmac.compare_digest(derived, expected)
    except (ValueError, TypeError):
        return False


def session_digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def client_ip_key(request: Request) -> str:
    host = request.client.host if request.client else "unknown"
    return host


def check_rate_limit(request: Request) -> None:
    cfg = request.app.state.settings
    key = client_ip_key(request)
    now_ts = time.monotonic()
    bucket = _LOGIN_RATE_LOCKOUT[key]
    cutoff = now_ts - cfg.login_rate_limit_window_seconds
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= cfg.login_rate_limit_attempts:
        raise HTTPException(429)


def record_failed_ip(request: Request) -> None:
    key = client_ip_key(request)
    _LOGIN_RATE_LOCKOUT[key].append(time.monotonic())


def clear_failed_ip(request: Request) -> None:
    _LOGIN_RATE_LOCKOUT.pop(client_ip_key(request), None)


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    identifier: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=256)


class AuthUser(BaseModel):
    id: int
    username: str
    email: str
    display_name: str
    role: str
    permissions: list[str]


class SessionEnvelope(BaseModel):
    request_id: str
    authenticated: bool
    user: AuthUser
    csrf_token: str
    expires_at: datetime


class LogoutResponse(BaseModel):
    request_id: str
    logged_out: bool


def resolve_session(request: Request) -> tuple[AuthUser, str, datetime] | None:
    cfg = request.app.state.settings
    raw_token = request.cookies.get(cfg.session_cookie_name)
    if not raw_token or len(raw_token) != 64:
        return None
    try:
        bytes.fromhex(raw_token)
    except ValueError:
        return None
    digest = session_digest(raw_token)
    with Session(request.app.state.engine, autobegin=False) as s, s.begin():
        row = (
            s.execute(
                text(
                    """SELECT s.id, s.csrf_token, s.expires_at,
                              u.id AS user_id, u.username, u.email,
                              u.display_name, u.role, u.is_active
                       FROM auth_session s
                       JOIN admin_user u ON u.id = s.user_id
                       WHERE s.id = :sid AND s.revoked_at IS NULL AND s.expires_at > now()"""
                ),
                {"sid": digest},
            )
            .mappings()
            .one_or_none()
        )
        if not row or not row["is_active"]:
            return None
        s.execute(
            text("UPDATE auth_session SET last_seen_at = now() WHERE id = :sid"),
            {"sid": digest},
        )
        role = row["role"]
        user = AuthUser(
            id=row["user_id"],
            username=row["username"],
            email=row["email"],
            display_name=row["display_name"],
            role=role,
            permissions=sorted(ROLE_PERMISSIONS.get(role, frozenset())),
        )
        return user, row["csrf_token"], row["expires_at"]


def require_csrf(request: Request, expected_csrf: str) -> None:
    cfg = request.app.state.settings
    origin = request.headers.get("origin")
    if origin and origin not in cfg.cors_origins:
        raise HTTPException(403)
    header_csrf = request.headers.get("x-csrf-token", "")
    if not header_csrf or not hmac.compare_digest(header_csrf, expected_csrf):
        raise HTTPException(403)


def _is_https(request: Request, cfg) -> bool:
    fwd_proto = request.headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
    return cfg.app_env == "production" or request.url.scheme == "https" or fwd_proto == "https"


def set_session_cookie(response: Response, request: Request, raw_token: str, max_age: int) -> None:
    cfg = request.app.state.settings
    response.set_cookie(
        key=cfg.session_cookie_name,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=_is_https(request, cfg),
        path="/",
    )


def clear_session_cookie(response: Response, request: Request) -> None:
    cfg = request.app.state.settings
    response.delete_cookie(
        key=cfg.session_cookie_name,
        httponly=True,
        samesite="lax",
        secure=_is_https(request, cfg),
        path="/",
    )


@router.post("/login")
def login(request: Request, response: Response, body: LoginRequest) -> SessionEnvelope:
    cfg = request.app.state.settings
    origin = request.headers.get("origin")
    if origin and origin not in cfg.cors_origins:
        raise HTTPException(403)
    check_rate_limit(request)
    ident = body.identifier.strip().lower()
    with Session(request.app.state.engine, autobegin=False) as s:
        with s.begin():
            row = (
                s.execute(
                    text(
                        """SELECT id, username, email, display_name, role, password_hash,
                                  is_active, failed_attempts, locked_until
                           FROM admin_user
                           WHERE lower(username) = :ident OR lower(email) = :ident"""
                    ),
                    {"ident": ident},
                )
                .mappings()
                .one_or_none()
            )
            now_utc = datetime.now(UTC)
            if row and row["locked_until"] and row["locked_until"] > now_utc:
                record_failed_ip(request)
                raise HTTPException(429)
            if not row or not row["is_active"]:
                # Equalize scrypt verification cost when account is absent/disabled.
                verify_password(body.password, _DUMMY_SCRYPT_HASH)
                invalid_creds = True
            else:
                invalid_creds = not verify_password(body.password, row["password_hash"])
            if invalid_creds:
                record_failed_ip(request)
                if row:
                    attempts = row["failed_attempts"] + 1
                    lock_until = now_utc + timedelta(minutes=15) if attempts >= 5 else None
                    s.execute(
                        text(
                            """UPDATE admin_user
                               SET failed_attempts = :attempts, locked_until = :lock
                               WHERE id = :uid"""
                        ),
                        {"attempts": attempts, "lock": lock_until, "uid": row["id"]},
                    )
        if invalid_creds:
            raise HTTPException(401)
        with s.begin():
            clear_failed_ip(request)
            prior_token = request.cookies.get(cfg.session_cookie_name)
            if prior_token and len(prior_token) == 64:
                s.execute(
                    text(
                        "UPDATE auth_session SET revoked_at = now() "
                        "WHERE id = :sid AND revoked_at IS NULL"
                    ),
                    {"sid": session_digest(prior_token)},
                )
            raw_token = secrets.token_hex(32)
            csrf_token = secrets.token_hex(32)
            expires_at = now_utc + timedelta(minutes=cfg.session_ttl_minutes)
            s.execute(
                text(
                    """UPDATE admin_user
                       SET failed_attempts = 0, locked_until = NULL, last_login_at = now()
                       WHERE id = :uid"""
                ),
                {"uid": row["id"]},
            )
            s.execute(
                text(
                    """INSERT INTO auth_session (id, user_id, csrf_token, expires_at)
                       VALUES (:sid, :uid, :csrf, :exp)"""
                ),
                {
                    "sid": session_digest(raw_token),
                    "uid": row["id"],
                    "csrf": csrf_token,
                    "exp": expires_at,
                },
            )
            user = AuthUser(
                id=row["id"],
                username=row["username"],
                email=row["email"],
                display_name=row["display_name"],
                role=row["role"],
                permissions=sorted(ROLE_PERMISSIONS.get(row["role"], frozenset())),
            )
    set_session_cookie(response, request, raw_token, cfg.session_ttl_minutes * 60)
    request.state.outcome = "login"
    return SessionEnvelope(
        request_id=request.state.request_id,
        authenticated=True,
        user=user,
        csrf_token=csrf_token,
        expires_at=expires_at,
    )


@router.get("/session")
def get_session(request: Request) -> SessionEnvelope:
    resolved = resolve_session(request)
    if not resolved:
        raise HTTPException(401)
    user, csrf_token, expires_at = resolved
    return SessionEnvelope(
        request_id=request.state.request_id,
        authenticated=True,
        user=user,
        csrf_token=csrf_token,
        expires_at=expires_at,
    )


@router.post("/logout")
def logout(request: Request, response: Response) -> LogoutResponse:
    resolved = resolve_session(request)
    if not resolved:
        raise HTTPException(401)
    _, csrf_token, _ = resolved
    require_csrf(request, csrf_token)
    cfg = request.app.state.settings
    raw_token = request.cookies.get(cfg.session_cookie_name)
    if raw_token:
        with Session(request.app.state.engine, autobegin=False) as s, s.begin():
            s.execute(
                text("UPDATE auth_session SET revoked_at = now() WHERE id = :sid"),
                {"sid": session_digest(raw_token)},
            )
    clear_session_cookie(response, request)
    request.state.outcome = "logout"
    return LogoutResponse(request_id=request.state.request_id, logged_out=True)


def permitted_codes_for_role(role: str) -> list[str]:
    if role == "administrator":
        return [CHINAR_WORK, "B-work", *RELEASES]
    if role in ROLE_PERMISSIONS:
        return [CHINAR_WORK, "B-work"]
    return []
