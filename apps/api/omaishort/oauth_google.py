"""Google OIDC for Studio users (not ChatGPT/Grok provider hubs)."""

from __future__ import annotations

import secrets
import urllib.parse
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from omaishort import config, db
from omaishort.auth import (
    CurrentUser,
    OAUTH_PASSWORD_PLACEHOLDER,
    find_account,
    session_from_user,
)

router = APIRouter()

_GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO = "https://openidconnect.googleapis.com/v1/userinfo"
_STATE_COOKIE = "omaishort_oauth_state"
_PENDING_LINK_COOKIE = "omaishort_google_pending"
_INVITE_COOKIE = "omaishort_invite"


def google_configured() -> bool:
    return bool(config.GOOGLE_CLIENT_ID and config.GOOGLE_CLIENT_SECRET and config.GOOGLE_REDIRECT_URI)


def _redirect_uri() -> str:
    return (config.GOOGLE_REDIRECT_URI or "").strip()


@router.get("/auth/google/status")
def google_status() -> dict[str, Any]:
    return {"enabled": google_configured()}


@router.get("/auth/google/start")
def google_start(response: Response, invite: str | None = Query(None)) -> dict[str, Any]:
    if not google_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google login not configured")
    state = secrets.token_urlsafe(24)
    response.set_cookie(
        _STATE_COOKIE,
        state,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=config.AUTH_COOKIE_SECURE,
        path="/",
    )
    code = (invite or "").strip().upper()
    if code:
        response.set_cookie(
            _INVITE_COOKIE,
            code,
            max_age=86400,
            httponly=True,
            samesite="lax",
            secure=config.AUTH_COOKIE_SECURE,
            path="/",
        )
    params = {
        "client_id": config.GOOGLE_CLIENT_ID,
        "redirect_uri": _redirect_uri(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    return {"authorize_url": f"{_GOOGLE_AUTH}?{urllib.parse.urlencode(params)}"}


def _login_redirect(web: str, error: str) -> RedirectResponse:
    redirect = RedirectResponse(f"{web}/login?oauth_error={urllib.parse.quote(error)}", status_code=302)
    redirect.delete_cookie(_STATE_COOKIE, path="/")
    return redirect


@router.get("/auth/google/callback")
async def google_callback(
    request: Request,
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None),
) -> Response:
    web = config.PUBLIC_WEB_ORIGIN or "http://127.0.0.1:5173"
    if error:
        return _login_redirect(web, error)
    if not code or not state:
        return _login_redirect(web, "missing_code")
    cookie_state = request.cookies.get(_STATE_COOKIE)
    if not cookie_state or not secrets.compare_digest(cookie_state, state):
        return _login_redirect(web, "bad_state")

    try:
        profile = await _fetch_google_profile(code)
        user, pending_link, created = _resolve_user(profile)
        if user and created:
            from omaishort.billing import apply_referral

            apply_referral(str(user["id"]), request.cookies.get(_INVITE_COOKIE))
    except HTTPException as exc:
        return _login_redirect(web, str(exc.detail))

    if user is None:
        # Pending link — cookie holds google_sub; user must password-login then POST link.
        redirect = _login_redirect(web, "email_exists_link_required")
        if pending_link:
            redirect.set_cookie(
                _PENDING_LINK_COOKIE,
                pending_link,
                max_age=900,
                httponly=True,
                samesite="lax",
                secure=config.AUTH_COOKIE_SECURE,
                path="/",
            )
        return redirect

    redirect = RedirectResponse(f"{web}/work", status_code=302)
    session_from_user(user, redirect, request.headers.get("user-agent"))
    redirect.delete_cookie(_STATE_COOKIE, path="/")
    redirect.delete_cookie(_INVITE_COOKIE, path="/")
    return redirect


async def _fetch_google_profile(code: str) -> dict[str, Any]:
    if not google_configured():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google login not configured")
    async with httpx.AsyncClient(timeout=20.0) as client:
        token_res = await client.post(
            _GOOGLE_TOKEN,
            data={
                "code": code,
                "client_id": config.GOOGLE_CLIENT_ID,
                "client_secret": config.GOOGLE_CLIENT_SECRET,
                "redirect_uri": _redirect_uri(),
                "grant_type": "authorization_code",
            },
        )
        if token_res.status_code >= 400:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "google token exchange failed")
        access = token_res.json().get("access_token")
        if not access:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "google token missing")
        info_res = await client.get(_GOOGLE_USERINFO, headers={"Authorization": f"Bearer {access}"})
        if info_res.status_code >= 400:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "google userinfo failed")
        info = info_res.json()

    sub = str(info.get("sub") or "").strip()
    email = str(info.get("email") or "").strip().lower()
    verified = bool(info.get("email_verified"))
    name = str(info.get("name") or "").strip() or (email.split("@")[0] if email else "user")
    if not sub or not email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "google profile incomplete")
    if not verified:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "google email not verified")
    return {"sub": sub, "email": email, "name": name}


def _resolve_user(profile: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None, bool]:
    """Return (user, pending_link, created). pending_link is 'sub:email' when password login is required."""
    sub = profile["sub"]
    email = profile["email"]
    name = profile["name"]

    existing_google = db.get_user_by_google_sub(sub)
    if existing_google:
        return existing_google, None, False

    by_email = find_account(email)
    if by_email:
        if by_email.get("google_sub") and by_email.get("google_sub") != sub:
            raise HTTPException(status.HTTP_409_CONFLICT, "email linked to another Google account")
        if not by_email.get("google_sub"):
            return None, f"{sub}:{email}", False
        return by_email, None, False

    if not db.signup_enabled() and db.count_users() > 0:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "signup closed")
    role = "operator" if db.count_users() == 0 else "creator"
    user = db.create_user(
        secrets.token_hex(6),
        email,
        OAUTH_PASSWORD_PLACEHOLDER,
        name,
        role,
        google_sub=sub,
        email_verified=True,
    )
    if role == "creator":
        from omaishort.billing import ensure_trial

        ensure_trial(str(user["id"]))
    return user, None, True


class ConfirmLinkBody(BaseModel):
    confirm: bool = True


@router.post("/auth/google/link-account")
def link_google_account(
    body: ConfirmLinkBody,
    user: CurrentUser,
    request: Request,
    response: Response,
) -> dict[str, Any]:
    """Link pending Google identity after password login (same email)."""
    if not body.confirm:
        response.delete_cookie(_PENDING_LINK_COOKIE, path="/")
        return {"linked": False}
    pending = request.cookies.get(_PENDING_LINK_COOKIE) or ""
    if ":" not in pending:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "no pending Google link")
    sub, email = pending.split(":", 1)
    if find_account(email) and str(user.get("email") or "").lower() != email.lower():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "email mismatch")
    if user.get("google_sub") and user.get("google_sub") != sub:
        raise HTTPException(status.HTTP_409_CONFLICT, "already linked to another Google account")
    db.update_user(str(user["id"]), google_sub=sub, email_verified=1)
    response.delete_cookie(_PENDING_LINK_COOKIE, path="/")
    fresh = db.get_user_by_id(str(user["id"]))
    assert fresh
    from omaishort.billing import public_user_with_billing

    return {"linked": True, "user": public_user_with_billing(fresh)}
