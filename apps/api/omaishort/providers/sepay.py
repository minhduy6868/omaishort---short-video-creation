"""SePay bank-transfer webhook + VietQR image URL helpers.

Official webhook auth: API Key (`Authorization: Apikey …`) or HMAC-SHA256
(`X-SePay-Signature: sha256=…` over `{timestamp}.{raw_body}`).
Docs: https://developer.sepay.vn/en/sepay-webhooks/
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.parse
from typing import Any

from omaishort import config


def sepay_ready() -> bool:
    """True when auto-confirm is allowed (secret/key present and enabled)."""
    if not config.SEPAY_ENABLED:
        return False
    return bool(config.SEPAY_WEBHOOK_SECRET or config.SEPAY_API_KEY)


def verify_request(
    *,
    raw_body: bytes,
    authorization: str | None,
    signature: str | None,
    timestamp: str | None,
) -> bool:
    """Verify SePay sender. Prefer HMAC when secret set; else API key."""
    secret = (config.SEPAY_WEBHOOK_SECRET or "").strip()
    api_key = (config.SEPAY_API_KEY or "").strip()
    if secret:
        if not signature or not timestamp:
            return False
        try:
            ts = int(timestamp)
        except ValueError:
            return False
        if abs(int(time.time()) - ts) > 300:
            return False
        body_text = raw_body.decode("utf-8")
        expected = "sha256=" + hmac.new(
            secret.encode("utf-8"),
            f"{timestamp}.{body_text}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature.strip())
    if api_key:
        if not authorization:
            return False
        # SePay: Authorization: Apikey YOUR_API_KEY
        parts = authorization.strip().split(None, 1)
        if len(parts) != 2:
            return False
        scheme, token = parts[0], parts[1]
        if scheme.lower() not in ("apikey", "api-key", "bearer"):
            return False
        return hmac.compare_digest(token.strip(), api_key)
    # No credentials configured: reject in production-like mode; allow only explicit test.
    return bool(config.SEPAY_TEST_MODE and not config.SEPAY_ENABLED)


def parse_payload(raw_body: bytes) -> dict[str, Any]:
    data = json.loads(raw_body.decode("utf-8") or "{}")
    if not isinstance(data, dict):
        raise ValueError("invalid payload")
    return data


def vietqr_image_url(
    *,
    amount_vnd: int,
    add_info: str,
    account_no: str | None = None,
    account_name: str | None = None,
    bank_bin: str | None = None,
) -> str | None:
    """Build public VietQR img URL (img.vietqr.io). Returns None if bank not configured."""
    bin_code = (bank_bin or config.BILLING_BANK_BIN or "").strip()
    acct = (account_no or config.BILLING_BANK_ACCOUNT or "").strip()
    holder = (account_name or config.BILLING_BANK_HOLDER or "").strip()
    if not bin_code or not acct:
        return None
    q = {
        "amount": max(0, int(amount_vnd)),
        "addInfo": add_info,
    }
    if holder:
        q["accountName"] = holder
    return (
        f"https://img.vietqr.io/image/{urllib.parse.quote(bin_code)}-"
        f"{urllib.parse.quote(acct)}-compact2.png?{urllib.parse.urlencode(q)}"
    )


def extract_order_reference(payload: dict[str, Any]) -> str | None:
    """Prefer SePay `code` (payment code), else scan content for OMAI…"""
    code = payload.get("code")
    if isinstance(code, str) and code.strip():
        return code.strip().upper()
    content = str(payload.get("content") or payload.get("description") or "")
    import re

    m = re.search(r"\b(OMAI[A-Z0-9]{6,16})\b", content.upper())
    return m.group(1) if m else None
