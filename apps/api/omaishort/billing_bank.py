"""Bank transfer display helpers for billing checkout."""

from __future__ import annotations

from typing import Any

from omaishort import config, db
from omaishort.providers import sepay


def bank_settings() -> dict[str, str]:
    return {
        "bank_name": (db.get_setting("billing_bank_name") or config.BILLING_BANK_NAME or "").strip(),
        "bank_account": (db.get_setting("billing_bank_account") or config.BILLING_BANK_ACCOUNT or "").strip(),
        "bank_holder": (db.get_setting("billing_bank_holder") or config.BILLING_BANK_HOLDER or "").strip(),
        "bank_bin": (db.get_setting("billing_bank_bin") or config.BILLING_BANK_BIN or "").strip(),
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
        "transfer_note": raw["transfer_note"],
        "sepay_enabled": sepay.sepay_ready(),
    }


def make_reference(order_id: str) -> str:
    return f"OMAI{order_id.upper()}"


def attach_qr(order: dict[str, Any]) -> dict[str, Any]:
    out = dict(order)
    if out.get("qr_url"):
        return out
    bank = bank_settings()
    content = str(out.get("transfer_content") or out.get("reference_code") or make_reference(str(out["id"])))
    url = sepay.vietqr_image_url(
        amount_vnd=int(out.get("amount_vnd") or 0),
        add_info=content,
        account_no=bank["bank_account"] or None,
        account_name=bank["bank_holder"] or None,
        bank_bin=bank["bank_bin"] or None,
    )
    if url:
        out["qr_url"] = url
    return out
