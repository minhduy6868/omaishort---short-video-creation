"""The public portal must refuse desktop work before reading request bodies."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def portal_client(tmp_path, monkeypatch):
    from omaishort import config
    import omaishort.main as main

    url = f"sqlite:///{(tmp_path / 'portal.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setattr(config, "DATABASE_URL", url)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "WEB_PORTAL_ONLY", True)
    monkeypatch.setattr(config, "CLOUD_API_URL", "")

    def unexpected_work(*_args, **_kwargs):
        pytest.fail("Portal started desktop work")

    monkeypatch.setattr(main, "_resume_interrupted_jobs", unexpected_work)
    monkeypatch.setattr(main, "run_job", unexpected_work)
    monkeypatch.setattr(main, "rerender_job", unexpected_work)
    with TestClient(main.app) as client:
        yield client


@pytest.mark.parametrize("method,path", [
    ("POST", "/jobs"),
    ("POST", "/jobs/"),
    ("POST", "/jobs/example/resume"),
    ("POST", "/jobs/example/rerender"),
    ("POST", "/jobs/example/fill-stills"),
    ("POST", "/jobs/example/scenes/0/regenerate-still"),
    ("POST", "/jobs/example/scenes/0/upload-still"),
    ("POST", "/jobs/example/ai-rewrite"),
    ("PATCH", "/jobs/example/scenes/0"),
    ("POST", "/templates/reverse"),
    ("POST", "/scripts/draft"),
    ("POST", "/scripts/rewrite"),
    ("POST", "/scripts/viral-boost"),
    ("POST", "/providers/chatgpt-login"),
    ("POST", "/providers/chatgpt-open"),
    ("POST", "/providers/chatgpt-check"),
    ("POST", "/providers/grok-login"),
    ("POST", "/providers/muse-login"),
    ("PUT", "/providers/elevenlabs"),
])
def test_portal_blocks_desktop_routes_before_validation(portal_client, method, path):
    response = portal_client.request(method, path, content=b"invalid-body", headers={"Content-Type": "application/json"})
    assert response.status_code == 403, response.text
    assert "Desktop" in response.json()["detail"]


def test_portal_keeps_accounts_billing_and_history(portal_client):
    health = portal_client.get("/health").json()
    assert health == {"status": "ok", "mode": "portal", "can_create_video": False}
    response = portal_client.post("/auth/register", json={"email": "portal@example.test", "password": "test-password-2026"})
    assert response.status_code == 201, response.text
    assert portal_client.get("/auth/me").status_code == 200
    assert portal_client.get("/jobs").status_code == 200
    assert portal_client.get("/billing/me").status_code == 200


def test_portal_does_not_consume_video_upload(portal_client):
    def video_stream():
        pytest.fail("Portal consumed a video upload")
        yield b"video"

    response = portal_client.post(
        "/templates/reverse",
        content=video_stream(),
        headers={"Content-Type": "multipart/form-data; boundary=preview"},
    )
    assert response.status_code == 403
