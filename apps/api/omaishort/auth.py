"""Local-first HTTP auth: scrypt passwords, HS256 access JWT, rotating refresh.

See docs/AUTH.md. Planner never imports this module.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

from fastapi import Cookie, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from omaishort import config, db
from omaishort.config import (
    AUTH_ACCESS_TTL_SEC,
    AUTH_COOKIE_SAMESITE,
    AUTH_COOKIE_SECURE,
    AUTH_REFRESH_TTL_SEC,
    AUTH_SECRET,
)

ACCESS_COOKIE = "omaishort_at"
REFRESH_COOKIE = "omaishort_rt"
# Password hash that verify_password always rejects (Google-only accounts).
OAUTH_PASSWORD_PLACEHOLDER = "oauth$google$disabled"
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_DUMMY_HASH = ""
_unknown_fails: dict[str, tuple[int, float]] = {}


class RegisterBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=80)
    invite_code: str | None = Field(default=None, max_length=16)


class LoginBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class RefreshBody(BaseModel):
    refresh_token: str | None = None


class ForgotPasswordBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class ResetPasswordBody(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def auth_secret() -> str:
    env = os.environ.get("AUTH_SECRET", "").strip() or (AUTH_SECRET or "").strip()
    if env:
        return env
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    path = config.DATA_DIR / ".auth_secret"
    if path.is_file():
        stored = path.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    secret = secrets.token_urlsafe(48)
    path.write_text(secret, encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return secret


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if not stored or stored == OAUTH_PASSWORD_PLACEHOLDER or stored.startswith("oauth$"):
        return False
    try:
        algo, salt_hex, dk_hex = stored.split("$", 2)
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(dk_hex)
    got = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
    return hmac.compare_digest(got, expected)


def request_password_reset(email_raw: str) -> None:
    """Always succeed from caller's view; enqueue mail only if account exists."""
    email = normalize_email(email_raw)
    user = find_account(email) if valid_email(email) else None
    if not user:
        return
    if str(user.get("password_hash") or "").startswith("oauth$"):
        return
    raw = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(hours=1)
    db.create_password_reset(secrets.token_hex(8), str(user["id"]), hash_refresh(raw), expires.isoformat())
    origin = (config.PUBLIC_WEB_ORIGIN or "http://127.0.0.1:5173").rstrip("/")
    reset_url = f"{origin}/login?reset_token={urllib.parse.quote(raw)}"
    try:
        from omaishort import emailer

        emailer.notify_password_reset(str(user["email"]), reset_url)
        emailer.flush_pending(limit=3)
    except Exception:
        pass


def reset_password_with_token(token: str, new_password: str) -> dict[str, Any]:
    row = db.get_password_reset_by_hash(hash_refresh(token))
    if not row or row.get("used_at"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or expired reset token")
    expires = _parse_iso(row.get("expires_at"))
    if not expires or expires < datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or expired reset token")
    user = db.get_user_by_id(str(row["user_id"]))
    if not user:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid or expired reset token")
    db.update_user(str(user["id"]), password_hash=hash_password(new_password), failed_logins=0, locked_until=None)
    db.mark_password_reset_used(str(row["id"]))
    db.revoke_user_refresh(str(user["id"]))
    fresh = db.get_user_by_id(str(user["id"]))
    assert fresh
    return fresh


def dummy_hash() -> str:
    global _DUMMY_HASH
    if not _DUMMY_HASH:
        _DUMMY_HASH = hash_password("omaishort-dummy-lock-not-a-user")
    return _DUMMY_HASH


def normalize_email(raw: str) -> str:
    return raw.strip().lower()


def canonical_email(raw: str) -> str:
    """Gmail ignores dots and +tags, so those addresses are one account."""
    email = normalize_email(raw)
    local, sep, domain = email.partition("@")
    if sep != "@":
        return email
    if domain in {"gmail.com", "googlemail.com"}:
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


def find_account(raw: str) -> dict[str, Any] | None:
    normalized = normalize_email(raw)
    wanted = canonical_email(normalized)
    direct = db.get_user_by_email(normalized) or db.get_user_by_email(wanted)
    if direct:
        return direct
    if not wanted.endswith("@gmail.com"):
        return None
    for row in db.list_users():
        if canonical_email(str(row.get("email") or "")) == wanted:
            return row
    return None


def valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email)) and ".." not in email


def encode_access(user: dict[str, Any]) -> str:
    now = int(time.time())
    payload = {
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
        "typ": "access",
        "iat": now,
        "exp": now + AUTH_ACCESS_TTL_SEC,
    }
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(auth_secret().encode("utf-8"), f"{header}.{body}".encode("ascii"), hashlib.sha256).digest()
    return f"{header}.{body}.{_b64url(sig)}"


def decode_access(token: str) -> dict[str, Any]:
    try:
        header_b64, body_b64, sig_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        if header.get("alg") != "HS256":
            raise ValueError("alg")
        expected = hmac.new(
            auth_secret().encode("utf-8"),
            f"{header_b64}.{body_b64}".encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(expected, _b64url_decode(sig_b64)):
            raise ValueError("sig")
        payload = json.loads(_b64url_decode(body_b64))
        if payload.get("typ") != "access":
            raise ValueError("typ")
        if int(payload["exp"]) < int(time.time()):
            raise ValueError("exp")
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, binascii.Error):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated") from None


def hash_refresh(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def _cookie_samesite() -> str:
    # Browsers reject SameSite=None without Secure; fall back to lax on plain HTTP.
    if AUTH_COOKIE_SAMESITE == "none" and not AUTH_COOKIE_SECURE:
        return "lax"
    return AUTH_COOKIE_SAMESITE


def set_auth_cookies(response: Response, access: str, refresh: str) -> None:
    samesite = _cookie_samesite()
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        max_age=AUTH_ACCESS_TTL_SEC,
        httponly=True,
        samesite=samesite,
        secure=AUTH_COOKIE_SECURE,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        max_age=AUTH_REFRESH_TTL_SEC,
        httponly=True,
        samesite=samesite,
        secure=AUTH_COOKIE_SECURE,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    for name in (ACCESS_COOKIE, REFRESH_COOKIE):
        response.set_cookie(
            name,
            "",
            max_age=0,
            expires=0,
            httponly=True,
            samesite="lax",
            secure=AUTH_COOKIE_SECURE,
            path="/",
        )


def token_payload(user: dict[str, Any], refresh: str) -> dict[str, Any]:
    from omaishort.billing import public_user_with_billing

    access = encode_access(user)
    return {
        "user": public_user_with_billing(user),
        "access_token": access,
        "token_type": "bearer",
        "expires_in": AUTH_ACCESS_TTL_SEC,
        "refresh_token": refresh,
    }


def issue_refresh(user_id: str, user_agent: str | None) -> str:
    expires = datetime.now(timezone.utc) + timedelta(seconds=AUTH_REFRESH_TTL_SEC)
    agent = (user_agent or "")[:200] or None
    last: Exception | None = None
    for _ in range(2):
        raw = new_refresh_token()
        try:
            db.insert_refresh(
                secrets.token_hex(8),
                user_id,
                hash_refresh(raw),
                expires.isoformat(),
                agent,
            )
            return raw
        except RuntimeError as exc:
            last = exc
            if "UNIQUE" not in str(exc):
                raise
    raise RuntimeError("could not store session") from last


def rotate_refresh(raw: str, user_agent: str | None) -> tuple[dict[str, Any], str]:
    row = db.get_refresh_by_hash(hash_refresh(raw))
    if not row:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    # A stale tab presenting an old cookie must not sign out the window that is still working.
    if row.get("revoked_at"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    expires = datetime.fromisoformat(row["expires_at"])
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        db.revoke_refresh(row["id"])
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    user = db.get_user_by_id(row["user_id"])
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    locked = _parse_iso(user.get("locked_until"))
    if locked and locked > datetime.now(timezone.utc):
        db.revoke_refresh(row["id"])
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    db.revoke_refresh(row["id"])
    return user, issue_refresh(user["id"], user_agent)


def _parse_iso(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def register_user(body: RegisterBody) -> dict[str, Any]:
    email = canonical_email(body.email)
    if not valid_email(email):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid email")
    if find_account(email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email này đã có tài khoản. Hãy đăng nhập.")
    if db.count_users() == 0:
        role = "operator"
    else:
        if not db.signup_enabled():
            raise HTTPException(status.HTTP_403_FORBIDDEN, "signup closed")
        role = "creator"
    name = (body.display_name or "").strip() or email.split("@", 1)[0]
    try:
        user = db.create_user(secrets.token_hex(6), email, hash_password(body.password), name, role)
    except ValueError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email này đã có tài khoản. Hãy đăng nhập.") from None
    if role == "creator":
        from omaishort.billing import apply_referral, ensure_trial

        ensure_trial(str(user["id"]))
        apply_referral(str(user["id"]), body.invite_code)
    return user


def authenticate(body: LoginBody) -> dict[str, Any]:
    email = normalize_email(body.email)
    user = find_account(email) if valid_email(email) else None
    now = datetime.now(timezone.utc)
    if user:
        locked = _parse_iso(user.get("locked_until"))
        if locked and locked > now:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "account locked")
        if verify_password(body.password, user["password_hash"]):
            db.update_user(user["id"], failed_logins=0, locked_until=None)
            fresh = db.get_user_by_id(user["id"])
            assert fresh
            return fresh
        fails = int(user.get("failed_logins") or 0) + 1
        lock = (now + timedelta(minutes=15)).isoformat() if fails >= 8 else None
        db.update_user(user["id"], failed_logins=fails, locked_until=lock)
        if lock:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "account locked")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid email or password")
    verify_password(body.password, dummy_hash())
    key = hashlib.sha256(email.encode()).hexdigest()
    count, until = _unknown_fails.get(key, (0, 0.0))
    if until > time.time():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "account locked")
    count += 1
    lock_until = time.time() + 15 * 60 if count >= 8 else 0.0
    _unknown_fails[key] = (count if lock_until == 0 else 0, lock_until)
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid email or password")


def session_from_user(user: dict[str, Any], response: Response, user_agent: str | None) -> dict[str, Any]:
    refresh = issue_refresh(user["id"], user_agent)
    payload = token_payload(user, refresh)
    set_auth_cookies(response, payload["access_token"], refresh)
    return payload


async def _resolve_user_from_token(token: str | None) -> dict[str, Any]:
    from omaishort import cloud_client

    if not token:
        cloud_client.set_request_token(None)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    if cloud_client.cloud_mode_enabled():
        cloud_client.set_request_token(token)
        return cloud_client.auth_me(token)
    payload = decode_access(token)
    user = db.get_user_by_id(str(payload.get("sub") or ""))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    locked = _parse_iso(user.get("locked_until"))
    if locked and locked > datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    return user


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    omaishort_at: Annotated[str | None, Cookie()] = None,
) -> dict[str, Any]:
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif omaishort_at:
        token = omaishort_at
    return await _resolve_user_from_token(token)


async def get_media_user(
    authorization: Annotated[str | None, Header()] = None,
    omaishort_at: Annotated[str | None, Cookie()] = None,
    token: Annotated[str | None, Query()] = None,
) -> dict[str, Any]:
    """Auth for <img>/<video>/<a download> endpoints where cross-origin requests cannot attach headers."""
    raw = None
    if authorization and authorization.lower().startswith("bearer "):
        raw = authorization[7:].strip()
    elif omaishort_at:
        raw = omaishort_at
    elif token:
        raw = token.strip()
    return await _resolve_user_from_token(raw)


CurrentUser = Annotated[dict[str, Any], Depends(get_current_user)]
MediaUser = Annotated[dict[str, Any], Depends(get_media_user)]


def require_operator(user: CurrentUser) -> dict[str, Any]:
    if user.get("role") != "operator":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ admin (operator) mới có quyền thực hiện thao tác này.")
    return user


OperatorUser = Annotated[dict[str, Any], Depends(require_operator)]


def can_read_job(row: dict[str, Any], user: dict[str, Any]) -> bool:
    if user.get("role") == "operator":
        return True
    owner = row.get("user_id")
    if owner and owner == user["id"]:
        return True
    return False


def require_job(job_id: str, user: dict[str, Any]) -> dict[str, Any]:
    from omaishort import cloud_client

    row = db.get_job(job_id)
    if not row and cloud_client.cloud_mode_enabled():
        remote = cloud_client.jobs_get(job_id)
        if remote:
            cloud_client.bind_job_token(job_id)
            row = db.upsert_job_from_cloud(remote)
    if not row or not can_read_job(row, user):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "job not found")
    return row
