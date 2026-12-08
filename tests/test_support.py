"""User support ticket lifecycle: edit/delete only while pending."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_SECRET", "unit-test-secret-unit-test-secret")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'omaishort.db').as_posix()}")
    import omaishort.config as cfg

    monkeypatch.setattr(cfg, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cfg, "DATABASE_URL", os.environ["DATABASE_URL"])
    from omaishort.main import app

    with TestClient(app) as test_client:
        yield test_client


def _register(client: TestClient, email: str) -> dict:
    res = client.post(
        "/auth/register",
        json={"email": email, "password": "password1", "display_name": email.split("@")[0]},
    )
    assert res.status_code == 201, res.text
    return res.json()


def _auth(payload: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {payload['access_token']}"}


def _tiny_png() -> str:
    return (
        "data:image/png;base64,"
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    )


def test_pending_user_can_edit_and_delete(client: TestClient):
    _register(client, "admin@example.com")
    creator = _register(client, "creator@example.com")
    headers = _auth(creator)
    created = client.post(
        "/support/tickets",
        json={"category": "billing", "subject": "Sai so credit", "body": "Con 0 credit sau khi mua"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    ticket = created.json()["ticket"]
    assert ticket["status"] == "pending"
    assert ticket["capabilities"]["can_edit"] is True
    assert ticket["capabilities"]["can_delete"] is True
    tid = ticket["id"]

    patched = client.patch(
        f"/support/tickets/{tid}",
        json={"subject": "Sai so credit — sua", "body": "Con 0 credit sau khi mua goi starter"},
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["ticket"]["subject"].startswith("Sai so")
    assert patched.json()["messages"][0]["body"].startswith("Con 0")

    deleted = client.patch(f"/support/tickets/{tid}", json={"action": "delete"}, headers=headers)
    assert deleted.status_code == 200, deleted.text
    missing = client.get(f"/support/tickets/{tid}", headers=headers)
    assert missing.status_code == 404


def test_in_progress_blocks_edit_delete_allows_reply(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "creator@example.com")
    headers = _auth(creator)
    created = client.post(
        "/support/tickets",
        json={"category": "bug", "subject": "Render fail", "body": "Job fail o stage stills"},
        headers=headers,
    )
    tid = created.json()["ticket"]["id"]
    moved = client.patch(
        f"/admin/support/tickets/{tid}",
        json={"status": "in_progress"},
        headers=_auth(admin),
    )
    assert moved.status_code == 200
    assert moved.json()["ticket"]["status"] == "in_progress"

    blocked = client.patch(
        f"/support/tickets/{tid}",
        json={"subject": "khong duoc sua"},
        headers=headers,
    )
    assert blocked.status_code == 400
    deleted = client.delete(f"/support/tickets/{tid}", headers=headers)
    assert deleted.status_code == 400

    reply = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "Them log ffmpeg"},
        headers=headers,
    )
    assert reply.status_code == 201, reply.text
    assert reply.json()["ticket"]["status"] == "in_progress"


def test_waiting_user_image_then_resolved_confirm_and_reopen(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "creator@example.com")
    headers = _auth(creator)
    created = client.post(
        "/support/tickets",
        json={"category": "payment", "subject": "Chua nhan QR", "body": "Don pending khong co QR"},
        headers=headers,
    )
    tid = created.json()["ticket"]["id"]
    admin_reply = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "Gui screenshot don hang"},
        headers=_auth(admin),
    )
    assert admin_reply.status_code == 201
    assert admin_reply.json()["ticket"]["status"] == "waiting_user"

    with_image = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "Day la anh don", "image_data_url": _tiny_png()},
        headers=headers,
    )
    assert with_image.status_code == 201, with_image.text
    assert with_image.json()["ticket"]["status"] == "in_progress"
    image_url = with_image.json()["message"]["image_url"]
    assert image_url
    img = client.get(image_url, headers=headers)
    assert img.status_code == 200
    assert img.headers["content-type"].startswith("image/")

    client.patch(f"/admin/support/tickets/{tid}", json={"status": "resolved"}, headers=_auth(admin))
    no_reply = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "van muon noi"},
        headers=headers,
    )
    assert no_reply.status_code == 400

    reopened = client.patch(f"/support/tickets/{tid}", json={"action": "reopen"}, headers=headers)
    assert reopened.status_code == 200
    assert reopened.json()["ticket"]["status"] == "pending"

    client.patch(f"/admin/support/tickets/{tid}", json={"status": "resolved"}, headers=_auth(admin))
    confirmed = client.patch(f"/support/tickets/{tid}", json={"action": "confirm"}, headers=headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["ticket"]["status"] == "closed"
    assert confirmed.json()["ticket"]["capabilities"]["can_edit"] is False
    closed_reply = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "sau khi dong"},
        headers=headers,
    )
    assert closed_reply.status_code == 400
    closed_delete = client.delete(f"/support/tickets/{tid}", headers=headers)
    assert closed_delete.status_code == 400
