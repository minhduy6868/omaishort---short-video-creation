"""User support tickets + public contact channels."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from omaishort import config, db
from omaishort.auth import CurrentUser, OperatorUser

router = APIRouter()

CATEGORIES = frozenset({"account", "billing", "payment", "bug", "other"})


def contact_info() -> dict[str, str | None]:
    email = (db.get_setting("support_email") or config.SUPPORT_EMAIL or "").strip() or None
    zalo = (db.get_setting("support_zalo_url") or config.SUPPORT_ZALO_URL or "").strip() or None
    return {"support_email": email, "support_zalo_url": zalo}


@router.get("/support/contact")
def public_contact() -> dict[str, Any]:
    return contact_info()


class TicketCreateBody(BaseModel):
    category: str = Field(min_length=2, max_length=32)
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=5, max_length=8000)


class TicketMessageBody(BaseModel):
    body: str = Field(min_length=1, max_length=8000)


class TicketStatusBody(BaseModel):
    status: str = Field(min_length=3, max_length=32)


@router.post("/support/tickets", status_code=201)
def create_ticket(body: TicketCreateBody, user: CurrentUser) -> dict[str, Any]:
    cat = body.category.strip().lower()
    if cat not in CATEGORIES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"category must be one of {', '.join(sorted(CATEGORIES))}")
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
    )
    return {"ticket": ticket, "messages": db.list_support_messages(tid)}


@router.get("/support/tickets")
def list_my_tickets(
    user: CurrentUser,
    limit: int = Query(30, ge=1, le=100),
) -> dict[str, Any]:
    tickets = db.list_support_tickets(user_id=str(user["id"]), limit=limit)
    return {"tickets": tickets}


@router.get("/support/tickets/{ticket_id}")
def get_ticket(ticket_id: str, user: CurrentUser) -> dict[str, Any]:
    ticket = db.get_support_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    if user.get("role") != "operator" and ticket.get("user_id") != user["id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    return {"ticket": ticket, "messages": db.list_support_messages(ticket_id)}


@router.post("/support/tickets/{ticket_id}/messages", status_code=201)
def reply_ticket(ticket_id: str, body: TicketMessageBody, user: CurrentUser) -> dict[str, Any]:
    ticket = db.get_support_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    is_op = user.get("role") == "operator"
    if not is_op and ticket.get("user_id") != user["id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    if ticket.get("status") == "closed" and not is_op:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "ticket closed")
    msg = db.add_support_message(
        secrets.token_hex(8),
        ticket_id,
        str(user["id"]),
        "operator" if is_op else "creator",
        body.body.strip(),
    )
    if ticket.get("status") == "open" and is_op:
        db.update_support_ticket(ticket_id, status="answered")
    if is_op:
        owner = db.get_user_by_id(str(ticket["user_id"]))
        if owner and owner.get("email"):
            try:
                from omaishort import emailer

                emailer.notify_support_reply(str(owner["email"]), ticket_id, body.body.strip()[:400])
                emailer.flush_pending(limit=3)
            except Exception:
                pass
    return {"message": msg, "ticket": db.get_support_ticket(ticket_id)}


@router.get("/admin/support/tickets")
def admin_list_tickets(
    _admin: OperatorUser,
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    tickets = db.list_support_tickets(status=status_filter, limit=limit, offset=offset)
    users = {str(u["id"]): u for u in db.list_users()}
    out = []
    for t in tickets:
        item = dict(t)
        owner = users.get(str(t.get("user_id") or ""))
        item["user_email"] = owner.get("email") if owner else None
        out.append(item)
    return {"tickets": out}


@router.patch("/admin/support/tickets/{ticket_id}")
def admin_patch_ticket(ticket_id: str, body: TicketStatusBody, admin: OperatorUser) -> dict[str, Any]:
    ticket = db.get_support_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "ticket not found")
    next_status = body.status.strip().lower()
    if next_status not in ("open", "answered", "closed"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "status must be open, answered, or closed")
    fields: dict[str, Any] = {"status": next_status}
    if next_status == "closed":
        from datetime import datetime, timezone

        fields["closed_at"] = datetime.now(timezone.utc).isoformat()
    updated = db.update_support_ticket(ticket_id, **fields)
    db.add_admin_audit(
        secrets.token_hex(8),
        str(admin["id"]),
        "support_status",
        target_type="support_ticket",
        target_id=ticket_id,
        detail={"status": next_status},
    )
    return {"ticket": updated}
