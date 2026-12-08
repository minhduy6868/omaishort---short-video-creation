"""Google OIDC callback must 302 with session cookies (Starlette has no Headers.multi_items)."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_SECRET", "unit-test-secret-unit-test-secret")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'omaishort.db').as_posix()}")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8765/auth/google/callback")
    import omaishort.config as cfg

    monkeypatch.setattr(cfg, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cfg, "DATABASE_URL", os.environ["DATABASE_URL"])
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setattr(cfg, "GOOGLE_REDIRECT_URI", "http://127.0.0.1:8765/auth/google/callback")
    from omaishort.main import app

    with TestClient(app) as test_client:
        yield test_client


async def _fake_profile(_code: str) -> dict:
    return {"sub": "google-sub-1", "email": "new.google@example.com", "name": "Google User"}


def test_google_callback_redirects_to_work_with_auth_cookie(client: TestClient, monkeypatch):
    monkeypatch.setattr("omaishort.oauth_google._fetch_google_profile", _fake_profile)
    start = client.get("/auth/google/start")
    assert start.status_code == 200
    state = client.cookies.get("omaishort_oauth_state")
    assert state
    res = client.get(
        "/auth/google/callback",
        params={"code": "unused-code", "state": state},
        follow_redirects=False,
    )
    assert res.status_code == 302, res.text
    assert "/work" in (res.headers.get("location") or "")
    assert client.cookies.get("omaishort_at") or "omaishort_at" in res.headers.get("set-cookie", "")


def test_google_callback_bad_state_redirects_login(client: TestClient):
    res = client.get(
        "/auth/google/callback",
        params={"code": "x", "state": "wrong"},
        follow_redirects=False,
    )
    assert res.status_code == 302
    assert "oauth_error=bad_state" in (res.headers.get("location") or "")
