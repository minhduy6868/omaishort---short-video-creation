"""P0–P3 billing upgrade: reference codes, idempotent paid, SePay webhook, auth reset, support."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

import pytest
from fastapi.testclient import TestClient


async def _skip_run_job(_job_id: str) -> None:
    return None


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_SECRET", "unit-test-secret-unit-test-secret")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'omaishort.db').as_posix()}")
    monkeypatch.setenv("SEPAY_ENABLED", "1")
    monkeypatch.setenv("SEPAY_WEBHOOK_SECRET", "sepay-test-secret")
    monkeypatch.setenv("SEPAY_TEST_MODE", "1")
    monkeypatch.setenv("BILLING_BANK_BIN", "970436")
    monkeypatch.setenv("BILLING_BANK_ACCOUNT", "0123456789")
    monkeypatch.setenv("BILLING_BANK_HOLDER", "OMAISHORT TEST")
    monkeypatch.setenv("EMAIL_ENABLED", "0")
    import omaishort.config as cfg

    monkeypatch.setattr(cfg, "DATA_DIR", tmp_path)
    monkeypatch.setattr(cfg, "DATABASE_URL", os.environ["DATABASE_URL"])
    monkeypatch.setattr(cfg, "SEPAY_ENABLED", True)
    monkeypatch.setattr(cfg, "SEPAY_WEBHOOK_SECRET", "sepay-test-secret")
    monkeypatch.setattr(cfg, "SEPAY_API_KEY", "")
    monkeypatch.setattr(cfg, "BILLING_BANK_BIN", "970436")
    monkeypatch.setattr(cfg, "BILLING_BANK_ACCOUNT", "0123456789")
    monkeypatch.setattr(cfg, "BILLING_BANK_HOLDER", "OMAISHORT TEST")
    from omaishort.main import app

    monkeypatch.setattr("omaishort.main.run_job", _skip_run_job)
    with TestClient(app) as test_client:
        yield test_client


def _register(client: TestClient, email: str, password: str = "password1") -> dict:
    res = client.post(
        "/auth/register",
        json={"email": email, "password": password, "display_name": email.split("@")[0]},
    )
    assert res.status_code == 201, res.text
    return res.json()


def _auth(payload: dict) -> dict[str, str]:
    return {"Authorization": f"Bearer {payload['access_token']}"}


def test_checkout_has_reference_and_qr(client: TestClient):
    _register(client, "admin@example.com")
    creator = _register(client, "buyer@example.com")
    res = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=_auth(creator))
    assert res.status_code == 201, res.text
    order = res.json()["order"]
    assert order["reference_code"].startswith("OMAI")
    assert order["transfer_content"] == order["reference_code"]
    assert order["qr_url"] and "vietqr.io" in order["qr_url"]
    me = client.get("/billing/me", headers=_auth(creator)).json()
    assert me["pending_order"]["id"] == order["id"]
    assert me["bank"]["bank_account"] == "0123456789"
    assert any(o["id"] == order["id"] for o in me["orders"])


def test_admin_paid_idempotent(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "buyer2@example.com")
    order = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=_auth(creator)).json()["order"]
    first = client.patch(
        f"/admin/billing/orders/{order['id']}",
        json={"status": "paid"},
        headers=_auth(admin),
    )
    assert first.status_code == 200, first.text
    assert first.json()["billing"]["credits_remaining"] == 20
    second = client.patch(
        f"/admin/billing/orders/{order['id']}",
        json={"status": "paid"},
        headers=_auth(admin),
    )
    assert second.status_code == 400
    # Credits must not double
    me = client.get("/billing/me", headers=_auth(creator)).json()
    assert me["billing"]["credits_remaining"] == 20


def test_creator_cannot_admin_billing(client: TestClient):
    _register(client, "admin@example.com")
    creator = _register(client, "creator@example.com")
    res = client.get("/admin/billing/overview", headers=_auth(creator))
    assert res.status_code == 403
    order = client.post("/billing/checkout", json={"plan_code": "pro"}, headers=_auth(creator)).json()["order"]
    patch = client.patch(
        f"/admin/billing/orders/{order['id']}",
        json={"status": "paid"},
        headers=_auth(creator),
    )
    assert patch.status_code == 403


def test_sepay_webhook_pays_once(client: TestClient):
    _register(client, "admin@example.com")
    creator = _register(client, "sep@example.com")
    order = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=_auth(creator)).json()["order"]
    ref = order["reference_code"]
    payload = {
        "id": 999001,
        "gateway": "Vietcombank",
        "transactionDate": "2026-03-30 10:00:00",
        "accountNumber": "0123456789",
        "code": ref,
        "content": f"{ref} chuyen tien",
        "transferType": "in",
        "transferAmount": 199000,
        "referenceCode": "FTTEST1",
    }
    body = json.dumps(payload, separators=(",", ":")).encode()
    ts = str(int(time.time()))
    sig = "sha256=" + hmac.new(
        b"sepay-test-secret",
        f"{ts}.{body.decode()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    res = client.post(
        "/billing/webhooks/sepay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-SePay-Signature": sig,
            "X-SePay-Timestamp": ts,
        },
    )
    assert res.status_code == 200, res.text
    assert res.json().get("success") is True
    me = client.get("/billing/me", headers=_auth(creator)).json()
    assert me["billing"]["plan_code"] == "starter"
    assert me["billing"]["credits_remaining"] == 20

    # Duplicate webhook
    res2 = client.post(
        "/billing/webhooks/sepay",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-SePay-Signature": sig,
            "X-SePay-Timestamp": ts,
        },
    )
    assert res2.status_code == 200
    me2 = client.get("/billing/me", headers=_auth(creator)).json()
    assert me2["billing"]["credits_remaining"] == 20


def test_sepay_underpaid_ignored(client: TestClient):
    _register(client, "admin@example.com")
    creator = _register(client, "under@example.com")
    order = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=_auth(creator)).json()["order"]
    payload = {
        "id": 999002,
        "code": order["reference_code"],
        "content": order["reference_code"],
        "transferType": "in",
        "transferAmount": 1000,
    }
    body = json.dumps(payload).encode()
    ts = str(int(time.time()))
    sig = "sha256=" + hmac.new(
        b"sepay-test-secret",
        f"{ts}.{body.decode()}".encode(),
        hashlib.sha256,
    ).hexdigest()
    res = client.post(
        "/billing/webhooks/sepay",
        content=body,
        headers={"Content-Type": "application/json", "X-SePay-Signature": sig, "X-SePay-Timestamp": ts},
    )
    assert res.json().get("ignored") == "underpaid"
    me = client.get("/billing/me", headers=_auth(creator)).json()
    assert me["pending_order"] is not None


def test_forgot_password_no_enumeration(client: TestClient):
    _register(client, "admin@example.com")
    _register(client, "real@example.com")
    a = client.post("/auth/forgot-password", json={"email": "real@example.com"})
    b = client.post("/auth/forgot-password", json={"email": "missing@example.com"})
    assert a.status_code == 200
    assert b.status_code == 200
    assert a.json()["detail"] == b.json()["detail"]


def test_password_reset_flow(client: TestClient, monkeypatch):
    from omaishort import db
    from omaishort.auth import hash_refresh, request_password_reset

    _register(client, "admin@example.com")
    user = _register(client, "resetme@example.com")
    # Capture token by creating reset manually
    import secrets
    from datetime import datetime, timedelta, timezone

    raw = secrets.token_urlsafe(32)
    db.create_password_reset(
        secrets.token_hex(8),
        user["user"]["id"],
        hash_refresh(raw),
        (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
    )
    res = client.post("/auth/reset-password", json={"token": raw, "password": "newpass12"})
    assert res.status_code == 200, res.text
    # Old password fails
    bad = client.post("/auth/login", json={"email": "resetme@example.com", "password": "password1"})
    assert bad.status_code == 401
    ok = client.post("/auth/login", json={"email": "resetme@example.com", "password": "newpass12"})
    assert ok.status_code == 200


def test_support_ticket_flow(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "help@example.com")
    created = client.post(
        "/support/tickets",
        json={"category": "billing", "subject": "Chua nhan credit", "body": "Da ck nhung chua active"},
        headers=_auth(creator),
    )
    assert created.status_code == 201, created.text
    tid = created.json()["ticket"]["id"]
    listed = client.get("/support/tickets", headers=_auth(creator))
    assert listed.status_code == 200
    assert any(t["id"] == tid for t in listed.json()["tickets"])
    admin_list = client.get("/admin/support/tickets", headers=_auth(admin))
    assert admin_list.status_code == 200
    reply = client.post(
        f"/support/tickets/{tid}/messages",
        json={"body": "Admin dang kiem tra don cua ban."},
        headers=_auth(admin),
    )
    assert reply.status_code == 201
    detail = client.get(f"/support/tickets/{tid}", headers=_auth(creator)).json()
    assert len(detail["messages"]) >= 2


def test_admin_billing_settings_and_revenue(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "rev@example.com")
    order = client.post("/billing/checkout", json={"plan_code": "pro"}, headers=_auth(creator)).json()["order"]
    client.patch(f"/admin/billing/orders/{order['id']}", json={"status": "paid"}, headers=_auth(admin))
    ov = client.get("/admin/billing/overview", headers=_auth(admin)).json()
    assert ov["stats"]["paid_revenue_vnd"] == 499000
    assert ov["stats"]["paid_orders"] >= 1
    save = client.put(
        "/admin/billing/settings",
        json={
            "bank_name": "TPBank",
            "bank_account": "111",
            "bank_holder": "CTY",
            "bank_bin": "970423",
            "transfer_note": "CK dung ma OMAI",
        },
        headers=_auth(admin),
    )
    assert save.status_code == 200
    assert save.json()["bank"]["bank_name"] == "TPBank"


def test_checkout_shows_paypal_and_usdt_and_cancel_unlocks(client: TestClient):
    admin = _register(client, "admin@example.com")
    creator = _register(client, "intl@example.com")
    headers = _auth(creator)
    res = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=headers)
    assert res.status_code == 201, res.text
    bank = res.json()["bank"]
    assert bank["paypal_email"] == "caongao999@gmail.com"
    assert bank["usdt_bep20"].lower().startswith("0x5707")
    assert bank["usdt_network"] == "BEP20"
    order = res.json()["order"]
    methods = {m["id"]: m for m in order["payment_methods"]}
    assert set(methods) >= {"bank", "paypal", "usdt"}
    assert "cgi-bin/webscr" in methods["paypal"]["pay_url"]
    assert "amount=" in methods["paypal"]["pay_url"]
    assert methods["paypal"]["oauth"] is False
    assert methods["usdt"]["qr_url"]
    assert methods["usdt"]["network"] == "BEP20"
    order_id = order["id"]
    locked = client.post("/billing/checkout", json={"plan_code": "pro"}, headers=headers)
    assert locked.status_code == 409
    cancel = client.post(f"/billing/orders/{order_id}/cancel", headers=headers)
    assert cancel.status_code == 200
    second = client.post("/billing/checkout", json={"plan_code": "pro"}, headers=headers)
    assert second.status_code == 201, second.text

    bad = client.put(
        "/admin/billing/settings",
        json={"paypal_email": "not-an-email"},
        headers=_auth(admin),
    )
    assert bad.status_code == 422
    ok = client.put(
        "/admin/billing/settings",
        json={"paypal_email": "ops@paypal.example", "usdt_bep20": "0x" + "a" * 40},
        headers=_auth(admin),
    )
    assert ok.status_code == 200
    assert ok.json()["bank"]["paypal_email"] == "ops@paypal.example"


def test_expired_pending_unlocks_checkout(client: TestClient):
    from datetime import datetime, timedelta, timezone

    from omaishort import db

    _register(client, "admin@example.com")
    creator = _register(client, "ttl@example.com")
    headers = _auth(creator)
    order = client.post("/billing/checkout", json={"plan_code": "starter"}, headers=headers).json()["order"]
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    db.update_payment_order(order["id"], expires_at=past)
    me = client.get("/billing/me", headers=headers).json()
    assert me["pending_order"] is None
    again = client.post("/billing/checkout", json={"plan_code": "pro"}, headers=headers)
    assert again.status_code == 201, again.text
    assert again.json()["order"]["expires_at"]
