"""SMTP transactional email with outbox retry. Never blocks payment activation."""

from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any

from omaishort import config, db

log = logging.getLogger("omaishort.emailer")


def email_configured() -> bool:
    if not config.EMAIL_ENABLED:
        return False
    return bool(config.SMTP_HOST and config.SMTP_FROM)


def enqueue(
    to_email: str,
    subject: str,
    body_text: str,
    *,
    kind: str = "generic",
    meta: dict[str, Any] | None = None,
) -> str | None:
    """Queue an email. Returns outbox id or None if skipped."""
    if not to_email.strip():
        return None
    if not email_configured():
        log.info("email skipped (not configured): kind=%s to=%s", kind, to_email)
        return None
    return db.enqueue_email(to_email.strip().lower(), subject, body_text, kind=kind, meta=meta)


def send_outbox_row(row: dict[str, Any]) -> bool:
    if not email_configured():
        return False
    msg = EmailMessage()
    msg["Subject"] = str(row["subject"])
    msg["From"] = config.SMTP_FROM
    msg["To"] = str(row["to_email"])
    msg.set_content(str(row["body_text"]))
    try:
        if config.SMTP_USE_TLS:
            context = ssl.create_default_context()
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as smtp:
                smtp.starttls(context=context)
                if config.SMTP_USER:
                    smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=30) as smtp:
                if config.SMTP_USER:
                    smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
                smtp.send_message(msg)
        db.mark_email_sent(str(row["id"]))
        return True
    except Exception as exc:
        log.warning("email send failed id=%s: %s", row.get("id"), exc)
        db.mark_email_failed(str(row["id"]), str(exc)[:400])
        return False


def flush_pending(limit: int = 20) -> dict[str, int]:
    rows = db.list_pending_emails(limit=limit)
    sent = 0
    failed = 0
    for row in rows:
        if send_outbox_row(row):
            sent += 1
        else:
            failed += 1
    return {"sent": sent, "failed": failed, "attempted": len(rows)}


def notify_payment_paid(user_email: str, order: dict[str, Any]) -> None:
    enqueue(
        user_email,
        f"Omaishort — đã nhận thanh toán đơn {order.get('reference_code') or order.get('id')}",
        (
            f"Thanh toán thành công.\n\n"
            f"Mã đơn: {order.get('reference_code') or order.get('id')}\n"
            f"Gói: {order.get('plan_code')}\n"
            f"Số tiền: {int(order.get('amount_vnd') or 0):,} VND\n\n"
            f"Gói đã được kích hoạt trên tài khoản của bạn."
        ),
        kind="payment_paid",
        meta={"order_id": order.get("id")},
    )


def notify_password_reset(user_email: str, reset_url: str) -> None:
    enqueue(
        user_email,
        "Omaishort — đặt lại mật khẩu",
        (
            "Bạn (hoặc ai đó) đã yêu cầu đặt lại mật khẩu Omaishort.\n\n"
            f"Mở liên kết này trong vòng 1 giờ:\n{reset_url}\n\n"
            "Nếu không phải bạn, hãy bỏ qua email này."
        ),
        kind="password_reset",
    )


def notify_email_verify(user_email: str, verify_url: str) -> None:
    enqueue(
        user_email,
        "Omaishort — xác minh email",
        f"Xác minh email tài khoản Omaishort:\n{verify_url}\n\nLiên kết hết hạn sau 48 giờ.",
        kind="email_verify",
    )


def notify_support_reply(user_email: str, ticket_id: str, reply_preview: str) -> None:
    enqueue(
        user_email,
        f"Omaishort hỗ trợ — phản hồi ticket {ticket_id}",
        f"Ticket {ticket_id} có phản hồi mới:\n\n{reply_preview}\n\nĐăng nhập Studio → Hỗ trợ để xem đầy đủ.",
        kind="support_reply",
        meta={"ticket_id": ticket_id},
    )


def notify_plan_expiring(user_email: str, plan_code: str, ends_at: str) -> None:
    enqueue(
        user_email,
        "Omaishort — gói sắp hết hạn",
        f"Gói {plan_code} sẽ hết hạn lúc {ends_at} (UTC). Vào Tài khoản để gia hạn.",
        kind="plan_expiring",
    )
