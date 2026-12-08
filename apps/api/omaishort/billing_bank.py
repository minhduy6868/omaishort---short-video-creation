"""Bank transfer display helpers for billing checkout."""

from __future__ import annotations

import urllib.parse
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from omaishort import config, db
from omaishort.providers import sepay


def bank_settings() -> dict[str, str]:
    return {
        "bank_name": (db.get_setting("billing_bank_name") or config.BILLING_BANK_NAME or "").strip(),
        "bank_account": (db.get_setting("billing_bank_account") or config.BILLING_BANK_ACCOUNT or "").strip(),
        "bank_holder": (db.get_setting("billing_bank_holder") or config.BILLING_BANK_HOLDER or "").strip(),
        "bank_bin": (db.get_setting("billing_bank_bin") or config.BILLING_BANK_BIN or "").strip(),
        "paypal_email": (
            db.get_setting("billing_paypal_email") or config.BILLING_PAYPAL_EMAIL or ""
        ).strip(),
        "usdt_bep20": (
            db.get_setting("billing_usdt_bep20") or config.BILLING_USDT_BEP20 or ""
        ).strip(),
        "transfer_note": (
            db.get_setting("billing_transfer_note")
            or "Chuyển khoản đúng số tiền và nội dung tham chiếu."
        ).strip(),
    }


def public_bank_info() -> dict[str, Any]:
    raw = bank_settings()
    return {
        "bank_name": raw["bank_name"] or None,
        "bank_account": raw["bank_account"] or None,
        "bank_holder": raw["bank_holder"] or None,
        "bank_bin": raw["bank_bin"] or None,
        "paypal_email": raw["paypal_email"] or None,
        "usdt_bep20": raw["usdt_bep20"] or None,
        "usdt_network": "BEP20" if raw["usdt_bep20"] else None,
        "transfer_note": raw["transfer_note"],
        "sepay_enabled": sepay.sepay_ready(),
        "paypal_rest": False,
        "vnd_per_usd": float(config.BILLING_VND_PER_USD or 25000),
    }


def make_reference(order_id: str) -> str:
    return f"OMAI{order_id.upper()}"


def usd_from_vnd(amount_vnd: int) -> str:
    rate = Decimal(str(config.BILLING_VND_PER_USD or 25000))
    if rate <= 0:
        rate = Decimal("25000")
    usd = (Decimal(int(amount_vnd or 0)) / rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if usd <= 0:
        return "0.00"
    return f"{usd:.2f}"


def _generic_qr_url(payload: str) -> str:
    return "https://api.qrserver.com/v1/create-qr-code/?" + urllib.parse.urlencode(
        {"size": "220x220", "data": payload}
    )


def paypal_pay_url(*, email: str, amount_usd: str, reference: str) -> str:
    """Hosted PayPal _xclick: opens PayPal with amount filled. Not Connect-with-PayPal OAuth."""
    return "https://www.paypal.com/cgi-bin/webscr?" + urllib.parse.urlencode(
        {
            "cmd": "_xclick",
            "business": email,
            "item_name": f"omaishort {reference}",
            "amount": amount_usd,
            "currency_code": "USD",
            "no_shipping": "1",
            "custom": reference,
        }
    )


def usdt_bep20_uri(*, wallet: str, amount_usd: str) -> str:
    """EIP-681 USDT transfer on BSC (chain id 56)."""
    contract = (config.BILLING_USDT_BSC_CONTRACT or "").strip()
    atoms = int(Decimal(amount_usd) * (Decimal(10) ** 18))
    return (
        f"ethereum:{contract}@56/transfer?address={wallet}&uint256={atoms}"
    )


def payment_methods(order: dict[str, Any]) -> list[dict[str, Any]]:
    bank = bank_settings()
    amount_vnd = int(order.get("amount_vnd") or 0)
    amount_usd = usd_from_vnd(amount_vnd)
    reference = str(
        order.get("transfer_content")
        or order.get("reference_code")
        or make_reference(str(order.get("id") or ""))
    )
    methods: list[dict[str, Any]] = []
    if bank["bank_account"] and bank["bank_bin"]:
        methods.append(
            {
                "id": "bank",
                "label": "Chuyển khoản VN",
                "amount": amount_vnd,
                "amount_label": f"{amount_vnd:,} ₫".replace(",", "."),
                "currency": "VND",
                "qr_url": order.get("qr_url"),
                "account": bank["bank_account"],
                "holder": bank["bank_holder"] or None,
                "bank_name": bank["bank_name"] or None,
                "note": reference,
            }
        )
    if bank["paypal_email"]:
        methods.append(
            {
                "id": "paypal",
                "label": "PayPal",
                "amount": float(amount_usd),
                "amount_label": f"{amount_usd} USD",
                "currency": "USD",
                "pay_url": paypal_pay_url(
                    email=bank["paypal_email"],
                    amount_usd=amount_usd,
                    reference=reference,
                ),
                "account": bank["paypal_email"],
                "note": reference,
                "oauth": False,
            }
        )
    if bank["usdt_bep20"]:
        uri = usdt_bep20_uri(wallet=bank["usdt_bep20"], amount_usd=amount_usd)
        methods.append(
            {
                "id": "usdt",
                "label": "USDT BEP20",
                "amount": float(amount_usd),
                "amount_label": f"{amount_usd} USDT",
                "currency": "USDT",
                "network": "BEP20",
                "account": bank["usdt_bep20"],
                "qr_url": _generic_qr_url(uri),
                "uri": uri,
                "note": reference,
            }
        )
    return methods


def attach_qr(order: dict[str, Any]) -> dict[str, Any]:
    out = dict(order)
    bank = bank_settings()
    content = str(out.get("transfer_content") or out.get("reference_code") or make_reference(str(out["id"])))
    if not out.get("qr_url"):
        url = sepay.vietqr_image_url(
            amount_vnd=int(out.get("amount_vnd") or 0),
            add_info=content,
            account_no=bank["bank_account"] or None,
            account_name=bank["bank_holder"] or None,
            bank_bin=bank["bank_bin"] or None,
        )
        if url:
            out["qr_url"] = url
    out["amount_usd"] = usd_from_vnd(int(out.get("amount_vnd") or 0))
    out["payment_methods"] = payment_methods(out)
    return out
