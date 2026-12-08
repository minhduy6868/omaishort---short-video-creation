"""User support tickets + public contact channels."""

from __future__ import annotations

import base64
import re
import secrets
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from omaishort import config, db
from omaishort.auth import CurrentUser, OperatorUser

router = APIRouter()

CATEGORIES = frozenset({"account", "billing", "payment", "bug", "other"})
PRIORITIES = frozenset({"low", "normal", "high", "urgent"})
STATUSES = frozenset({"pending", "in_progress", "waiting_user", "resolved", "closed"})
_LEGACY_STATUS = {"open": "pending", "answered": "waiting_user"}
_DATA_URL = re.compile(r"^data:(image/(?:png|jpeg|jpg|webp|gif));base64,(.+)$", re.IGNORECASE | re.DOTALL)
_MAX_IMAGE_BYTES = 4 * 1024 * 1024


def contact_info() -> dict[str, str | None]:
    email = (db.get_setting("support_email") or config.SUPPORT_EMAIL or "").strip() or None
    zalo = (db.get_setting("support_zalo_url") or config.SUPPORT_ZALO_URL or "").strip() or None
    return {"support_email": email, "support_zalo_url": zalo}


def canonical_status(raw: str | None) -> str:
    key = (raw or "").strip().lower()
    return _LEGACY_STATUS.get(key, key or "pending")


def user_capabilities(status_value: str) -> dict[str, bool]:
    st = canonical_status(status_value)
    return {
        "can_edit": st == "pending",
        "can_delete": st == "pending",
        "can_reply": st in {"pending", "in_progress", "waiting_user"},
        "can_confirm": st == "resolved",
        "can_reopen": st == "resolved",
    }


def public_ticket(ticket: dict[str, Any] | None) -> dict[str, Any] | None:
    if not ticket:
        return None
    item = dict(ticket)
    item["status"] = canonical_status(str(item.get("status") or ""))
    item["priority"] = (str(item.get("priority") or "normal").strip().lower() or "normal")
    item["capabilities"] = user_capabilities(item["status"])
    return item


def public_message(msg: dict[str, Any]) -> dict[str, Any]:
    item = dict(msg)
    mid = str(item.get("id") or "")
    if item.get("image_rel"):
        item["image_url"] = f"/support/messages/{mid}/image"
    else:
        item["image_url"] = None
    item.pop("image_rel", None)
    return item


def _owned_ticket(ticket_id: str, user: dict[str, Any], *, allow_operator: bool = True) -> dict[str, Any]:
    ticket = db.get_support_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    is_op = user.get("role") == "operator"
    if not (allow_operator and is_op) and str(ticket.get("user_id") or "") != str(user.get("id") or ""):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    return ticket


def _support_dir(ticket_id: str) -> Path:
    return Path(config.DATA_DIR) / "support" / ticket_id


def _save_image(ticket_id: str, message_id: str, data_url: str) -> str:
    match = _DATA_URL.match((data_url or "").strip())
    if not match:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "image must be a PNG/JPEG/WebP/GIF data URL")
    mime = match.group(1).lower()
    try:
        raw = base64.b64decode(match.group(2), validate=False)
    except Exception as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid image data") from exc
    if not raw or len(raw) > _MAX_IMAGE_BYTES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "image too large")
    ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/jpg": ".jpg", "image/webp": ".webp", "image/gif": ".gif"}[mime]
    rel = f"support/{ticket_id}/{message_id}{ext}"
    path = Path(config.DATA_DIR) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return rel.replace("\\", "/")


def _purge_ticket_files(ticket_id: str) -> None:
    folder = _support_dir(ticket_id)
    if folder.is_dir():
        shutil.rmtree(folder, ignore_errors=True)


@router.get("/support/contact")
def public_contact() -> dict[str, Any]:
    return contact_info()


class TicketCreateBody(BaseModel):
    category: str = Field(min_length=2, max_length=32)
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=5, max_length=8000)
    priority: str = Field(default="normal", max_length=16)


class TicketMessageBody(BaseModel):
    body: str = Field(default="", max_length=8000)
    image_data_url: str | None = None


class TicketStatusBody(BaseModel):
    status: str = Field(min_length=3, max_length=32)


class TicketUserPatchBody(BaseModel):
    category: str | None = Field(default=None, max_length=32)
    subject: str | None = Field(default=None, max_length=200)
    body: str | None = Field(default=None, max_length=8000)
    priority: str | None = Field(default=None, max_length=16)
    action: str | None = Field(default=None, max_length=16)


@router.post("/support/tickets", status_code=201)
def create_ticket(body: TicketCreateBody, user: CurrentUser) -> dict[str, Any]:
    cat = body.category.strip().lower()
    if cat not in CATEGORIES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"category must be one of {', '.join(sorted(CATEGORIES))}")
    priority = (body.priority or "normal").strip().lower()
    if priority not in PRIORITIES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"priority must be one of {', '.join(sorted(PRIORITIES))}")
    tid = secrets.token_hex(6)
    mid = secrets.token_hex(8)
    ticket = db.create_support_ticket(
        tid,
        str(user["id"]),
        cat,
        body.subject.strip(),
        body.body.strip(),
        mid,
        str(user.get("role") or "creator"),
        priority=priority,
    )
    return {
        "ticket": public_ticket(ticket),
        "messages": [public_message(m) for m in db.list_support_messages(tid)],
    }


@router.get("/support/tickets")
def list_my_tickets(
    user: CurrentUser,
    limit: int = Query(30, ge=1, le=100),
) -> dict[str, Any]:
    tickets = db.list_support_tickets(user_id=str(user["id"]), limit=limit)
    return {"tickets": [public_ticket(t) for t in tickets]}


@router.get("/support/tickets/{ticket_id}")
def get_ticket(ticket_id: str, user: CurrentUser) -> dict[str, Any]:
    ticket = _owned_ticket(ticket_id, user)
    return {
        "ticket": public_ticket(ticket),
        "messages": [public_message(m) for m in db.list_support_messages(ticket_id)],
    }


@router.patch("/support/tickets/{ticket_id}")
def patch_my_ticket(ticket_id: str, body: TicketUserPatchBody, user: CurrentUser) -> dict[str, Any]:
    ticket = _owned_ticket(ticket_id, user, allow_operator=False)
    st = canonical_status(str(ticket.get("status") or ""))
    action = (body.action or "").strip().lower()
    if action == "delete":
        _delete_owned_pending(ticket_id, user)
        return {"ok": True}
    if action == "confirm":
        if st != "resolved":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "only a resolved ticket can be confirmed")
        updated = db.update_support_ticket(
            ticket_id,
            status="closed",
            closed_at=datetime.now(timezone.utc).isoformat(),
        )
        return {"ticket": public_ticket(updated), "messages": [public_message(m) for m in db.list_support_messages(ticket_id)]}
    if action == "reopen":
        if st != "resolved":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "only a resolved ticket can be reopened")
        updated = db.update_support_ticket(ticket_id, status="pending", closed_at=None)
        return {"ticket": public_ticket(updated), "messages": [public_message(m) for m in db.list_support_messages(ticket_id)]}
    if st != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "ticket can only be edited while pending")
    fields: dict[str, Any] = {}
    if body.category is not None:
        cat = body.category.strip().lower()
        if cat not in CATEGORIES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"category must be one of {', '.join(sorted(CATEGORIES))}")
        fields["category"] = cat
    if body.subject is not None:
        subject = body.subject.strip()
        if len(subject) < 3:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "subject too short")
        fields["subject"] = subject
    if body.priority is not None:
        priority = body.priority.strip().lower()
        if priority not in PRIORITIES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"priority must be one of {', '.join(sorted(PRIORITIES))}")
        fields["priority"] = priority
    if fields:
        db.update_support_ticket(ticket_id, **fields)
    if body.body is not None:
        text = body.body.strip()
        if len(text) < 5:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "body too short")
        msgs = db.list_support_messages(ticket_id)
        if msgs:
            db.update_support_message(str(msgs[0]["id"]), body=text)
    return {
        "ticket": public_ticket(db.get_support_ticket(ticket_id)),
        "messages": [public_message(m) for m in db.list_support_messages(ticket_id)],
    }


def _delete_owned_pending(ticket_id: str, user: dict[str, Any]) -> None:
    ticket = _owned_ticket(ticket_id, user, allow_operator=False)
    if canonical_status(str(ticket.get("status") or "")) != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "ticket can only be deleted while pending")
    db.delete_support_ticket(ticket_id)
    _purge_ticket_files(ticket_id)


@router.delete("/support/tickets/{ticket_id}", status_code=204, response_model=None)
def delete_my_ticket(ticket_id: str, user: CurrentUser) -> None:
    _delete_owned_pending(ticket_id, user)


@router.post("/support/tickets/{ticket_id}/delete", status_code=204, response_model=None)
def delete_my_ticket_post(ticket_id: str, user: CurrentUser) -> None:
    _delete_owned_pending(ticket_id, user)


@router.post("/support/tickets/{ticket_id}/messages", status_code=201)
def reply_ticket(ticket_id: str, body: TicketMessageBody, user: CurrentUser) -> dict[str, Any]:
    ticket = _owned_ticket(ticket_id, user)
    is_op = user.get("role") == "operator"
    st = canonical_status(str(ticket.get("status") or ""))
    if not is_op and st not in {"pending", "in_progress", "waiting_user"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "ticket is not accepting replies")
    text = (body.body or "").strip()
    if not text and not (body.image_data_url or "").strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "message or image required")
    mid = secrets.token_hex(8)
    image_rel = None
    if (body.image_data_url or "").strip():
        if not is_op and st not in {"pending", "in_progress", "waiting_user"}:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "cannot attach an image on this ticket")
        image_rel = _save_image(ticket_id, mid, body.image_data_url or "")
    msg = db.add_support_message(
        mid,
        ticket_id,
        str(user["id"]),
        "operator" if is_op else "creator",
        text or "(image)",
        image_rel=image_rel,
    )
    if is_op and st in {"pending", "in_progress"}:
        db.update_support_ticket(ticket_id, status="waiting_user")
    elif not is_op and st == "waiting_user":
        db.update_support_ticket(ticket_id, status="in_progress")
    if is_op:
        owner = db.get_user_by_id(str(ticket["user_id"]))
        if owner and owner.get("email"):
            try:
                from omaishort import emailer

                emailer.notify_support_reply(str(owner["email"]), ticket_id, text[:400] or "image")
                emailer.flush_pending(limit=3)
            except Exception:
                pass
    return {"message": public_message(msg), "ticket": public_ticket(db.get_support_ticket(ticket_id))}


@router.get("/support/messages/{message_id}/image")
def support_message_image(message_id: str, user: CurrentUser) -> FileResponse:
    msg = db.get_support_message(message_id)
    if not msg or not msg.get("image_rel"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "image not found")
    ticket = _owned_ticket(str(msg["ticket_id"]), user)
    path = Path(config.DATA_DIR) / str(msg["image_rel"])
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "image not found")
    del ticket
    suffix = path.suffix.lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}.get(
        suffix, "application/octet-stream"
    )
    return FileResponse(path, media_type=mime, filename=path.name)


@router.get("/admin/support/tickets")
def admin_list_tickets(
    _admin: OperatorUser,
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    wanted = canonical_status(status_filter) if status_filter else None
    if wanted and wanted not in STATUSES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid status")
    tickets = db.list_support_tickets(status=wanted, limit=limit, offset=offset)
    users = {str(u["id"]): u for u in db.list_users()}
    out = []
    for t in tickets:
        item = public_ticket(t) or {}
        owner = users.get(str(t.get("user_id") or ""))
        item["user_email"] = owner.get("email") if owner else None
        out.append(item)
    return {"tickets": out}


@router.patch("/admin/support/tickets/{ticket_id}")
def admin_patch_ticket(ticket_id: str, body: TicketStatusBody, admin: OperatorUser) -> dict[str, Any]:
    ticket = db.get_support_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    next_status = canonical_status(body.status)
    if next_status not in STATUSES:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "status must be pending, in_progress, waiting_user, resolved, or closed",
        )
    fields: dict[str, Any] = {"status": next_status}
    if next_status == "closed":
        fields["closed_at"] = datetime.now(timezone.utc).isoformat()
    elif next_status != "closed":
        fields["closed_at"] = None
    updated = db.update_support_ticket(ticket_id, **fields)
    db.add_admin_audit(
        secrets.token_hex(8),
        str(admin["id"]),
        "support_status",
        target_type="support_ticket",
        target_id=ticket_id,
        detail={"status": next_status},
    )
    return {"ticket": public_ticket(updated)}
