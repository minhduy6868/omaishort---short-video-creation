"""Trial, plans, credits, manual + SePay payment orders.

See docs/BILLING.md. Planner/engine must not import this module.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from omaishort import config, db
from omaishort.auth import CurrentUser, OperatorUser
from omaishort.billing_bank import attach_qr, bank_settings, make_reference, public_bank_info
from omaishort.providers import sepay

router = APIRouter()

SELLABLE_PLANS = frozenset({"starter", "pro"})
DEFAULT_TRANSFER_NOTE = (
    "Thanh toán đúng số tiền đơn (CK ngân hàng, PayPal, hoặc USDT BEP20). "
    "Nội dung/ghi chú bắt buộc đúng mã tham chiếu. "
    "Admin kích hoạt gói sau khi nhận tiền."
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def entitlement_snapshot(sub: dict[str, Any] | None) -> dict[str, Any] | None:
    if not sub:
        return None
    return {
        "plan_code": sub.get("plan_code"),
        "status": sub.get("status"),
        "credits_remaining": int(sub.get("credits_remaining") or 0),
        "credits_total": int(sub.get("credits_total") or 0),
        "ends_at": sub.get("ends_at"),
    }


def entitlement(user_id: str) -> dict[str, Any] | None:
    return entitlement_snapshot(db.current_subscription(user_id))


def public_user_with_billing(user: dict[str, Any]) -> dict[str, Any]:
    return db.public_user(user, billing=entitlement(str(user["id"])))


def ensure_invite_code(user_id: str) -> str:
    user = db.get_user_by_id(user_id)
    if not user:
        raise ValueError("user not found")
    existing = str(user.get("invite_code") or "").strip()
    if existing:
        return existing.upper()
    for _ in range(8):
        code = secrets.token_hex(4).upper()
        if not db.get_user_by_invite_code(code):
            db.update_user(user_id, invite_code=code)
            return code
    raise ValueError("could not allocate invite code")


def invite_share_url(code: str) -> str:
    origin = (config.PUBLIC_WEB_ORIGIN or "http://127.0.0.1:5173").rstrip("/")
    return f"{origin}/register?ref={code}"


def apply_referral(invitee_id: str, invite_code: str | None) -> None:
    code = (invite_code or "").strip().upper()
    if not code:
        return
    invitee = db.get_user_by_id(invitee_id)
    if not invitee or invitee.get("referred_by"):
        return
    inviter = db.get_user_by_invite_code(code)
    if not inviter or str(inviter["id"]) == invitee_id:
        return
    cap = int(getattr(config, "REFERRAL_MAX_PER_USER", 50) or 50)
    if db.count_referred(str(inviter["id"])) >= cap:
        return
    db.update_user(invitee_id, referred_by=str(inviter["id"]))
    invitee_bonus = int(getattr(config, "REFERRAL_INVITEE_CREDITS", 1) or 0)
    inviter_bonus = int(getattr(config, "REFERRAL_INVITER_CREDITS", 2) or 0)
    if invitee_bonus > 0:
        try:
            db.grant_credits_atomic(
                invitee_id,
                invitee_bonus,
                secrets.token_hex(8),
                note=f"referral invitee {code}",
                reason="referral_invitee",
            )
        except ValueError:
            pass
    if inviter_bonus > 0:
        try:
            db.grant_credits_atomic(
                str(inviter["id"]),
                inviter_bonus,
                secrets.token_hex(8),
                note=f"referral inviter {invitee_id}",
                reason="referral_inviter",
            )
        except ValueError:
            pass


def ensure_trial(user_id: str) -> dict[str, Any] | None:
    """Create a one-time trial subscription. Returns the sub or None if skipped."""
    if db.user_had_trial(user_id):
        return None
    plan = db.get_plan("trial")
    if not plan or not int(plan.get("active") or 0):
        db.init_db()
        plan = db.get_plan("trial")
    if not plan:
        return None
    credits = int(plan["credits"])
    days = int(plan["period_days"])
    starts = _now()
    ends = starts + timedelta(days=days)
    sub = db.create_subscription(
        secrets.token_hex(6),
        user_id,
        "trial",
        "trial",
        credits,
        credits,
        _iso(starts),
        _iso(ends),
    )
    db.add_ledger(
        secrets.token_hex(8),
        user_id,
        credits,
        "trial_grant",
        note="signup trial",
    )
    return sub


def _expire_current(user_id: str) -> None:
    sub = db.current_subscription(user_id)
    if sub:
        db.update_subscription(str(sub["id"]), status="expired")


def activate_plan(user_id: str, plan_code: str, note: str | None = None) -> dict[str, Any]:
    plan = db.get_plan(plan_code)
    if not plan:
        raise ValueError("plan not found")
    if plan_code == "trial":
        raise ValueError("cannot activate trial via purchase")
    credits = int(plan["credits"])
    days = int(plan["period_days"])
    _expire_current(user_id)
    starts = _now()
    ends = starts + timedelta(days=days)
    sub = db.create_subscription(
        secrets.token_hex(6),
        user_id,
        plan_code,
        "active",
        credits,
        credits,
        _iso(starts),
        _iso(ends),
    )
    db.add_ledger(
        secrets.token_hex(8),
        user_id,
        credits,
        "plan_activate",
        note=note or f"activate {plan_code}",
    )
    return sub


def admin_grant_credits(
    user_id: str,
    credits: int,
    note: str | None = None,
    extend_days: int | None = None,
) -> dict[str, Any]:
    if credits < 1 or credits > 1000:
        raise ValueError("credits must be 1..1000")
    return db.grant_credits_atomic(
        user_id,
        credits,
        secrets.token_hex(8),
        note=note,
        extend_days=extend_days,
    )


class CreditsExhausted(Exception):
    def __init__(self, detail: str, billing: dict[str, Any] | None):
        self.detail = detail
        self.billing = billing
        super().__init__(detail)


def assert_can_create_job(user: dict[str, Any]) -> None:
    from omaishort import cloud_client

    if user.get("role") == "operator":
        return
    if cloud_client.cloud_mode_enabled():
        billing = user.get("billing")
        if not billing:
            raise CreditsExhausted("no subscription", None)
        if int(billing.get("credits_remaining") or 0) <= 0:
            raise CreditsExhausted("credits exhausted", billing)
        return
    sub = db.current_subscription(str(user["id"]))
    snap = entitlement_snapshot(sub)
    if not sub:
        hist = db.list_user_subscriptions(str(user["id"]))
        last = hist[0] if hist else None
        raise CreditsExhausted(
            "subscription expired" if last else "no subscription",
            entitlement_snapshot(last) if last else None,
        )
    if int(sub.get("credits_remaining") or 0) <= 0:
        raise CreditsExhausted("credits exhausted", snap)


def hold_job_credit(user: dict[str, Any], job_id: str) -> None:
    from omaishort import cloud_client

    if user.get("role") == "operator":
        return
    if cloud_client.cloud_mode_enabled():
        cloud_client.billing_hold(job_id)
        return
    try:
        db.hold_credit_atomic(str(user["id"]), job_id, secrets.token_hex(8))
    except ValueError as exc:
        msg = str(exc)
        snap = entitlement(str(user["id"]))
        if "exhausted" in msg:
            raise CreditsExhausted("credits exhausted", snap) from exc
        raise CreditsExhausted("subscription expired", snap) from exc


def refund_job_credit(user_id: str | None, job_id: str) -> None:
    from omaishort import cloud_client

    if not user_id:
        return
    if cloud_client.cloud_mode_enabled():
        cloud_client.billing_refund(job_id)
        return
    user = db.get_user_by_id(user_id)
    if user and user.get("role") == "operator":
        return
    db.refund_credit_atomic(user_id, job_id, secrets.token_hex(8))


def credits_exhausted_response(exc: CreditsExhausted) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        content={"detail": exc.detail, "billing": exc.billing},
    )


def order_ttl() -> timedelta:
    minutes = int(getattr(config, "BILLING_ORDER_TTL_MINUTES", 0) or 0)
    if minutes > 0:
        return timedelta(minutes=max(1, minutes))
    return timedelta(hours=max(1, config.BILLING_ORDER_TTL_HOURS))


def _expires_at_dt(raw: Any) -> datetime | None:
    if not raw:
        return None
    try:
        exp = datetime.fromisoformat(str(raw))
    except ValueError:
        return None
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp


def expire_stale_pending(user_id: str) -> dict[str, Any] | None:
    """Mark overdue pending orders expired. Returns remaining pending or None."""
    pending = db.pending_order_for_user(user_id)
    if not pending:
        return None
    exp = _expires_at_dt(pending.get("expires_at"))
    if exp and exp < _now():
        db.update_payment_order(str(pending["id"]), status="expired")
        return None
    return pending


def transfer_note() -> str:
    return db.get_setting("billing_transfer_note") or DEFAULT_TRANSFER_NOTE


def public_plan(row: dict[str, Any]) -> dict[str, Any]:
    features = row.get("features_json")
    parsed: Any = None
    if isinstance(features, str) and features.strip():
        import json

        try:
            parsed = json.loads(features)
        except json.JSONDecodeError:
            parsed = None
    return {
        "code": row["code"],
        "name": row["name"],
        "credits": int(row["credits"]),
        "period_days": int(row["period_days"]),
        "price_vnd": int(row.get("price_vnd") or 0),
        "active": bool(int(row.get("active") or 0)),
        "features": parsed,
    }


def public_order(row: dict[str, Any]) -> dict[str, Any]:
    return attach_qr(
        {
            "id": row["id"],
            "user_id": row.get("user_id"),
            "plan_code": row.get("plan_code"),
            "amount_vnd": int(row.get("amount_vnd") or 0),
            "status": row.get("status"),
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
            "paid_at": row.get("paid_at"),
            "admin_note": row.get("admin_note"),
            "reference_code": row.get("reference_code") or make_reference(str(row["id"])),
            "transfer_content": row.get("transfer_content")
            or row.get("reference_code")
            or make_reference(str(row["id"])),
            "expires_at": row.get("expires_at"),
            "provider": row.get("provider"),
            "provider_txn_id": row.get("provider_txn_id"),
            "qr_url": row.get("qr_url"),
            "paid_amount_vnd": row.get("paid_amount_vnd"),
            "user_email": row.get("user_email"),
        }
    )


def _audit(actor_id: str, action: str, target_type: str | None = None, target_id: str | None = None, detail: dict | None = None) -> None:
    db.add_admin_audit(secrets.token_hex(8), actor_id, action, target_type=target_type, target_id=target_id, detail=detail)


def finalize_paid_order(
    order: dict[str, Any],
    *,
    actor_id: str | None,
    source: str,
    admin_note: str | None = None,
    provider_txn_id: str | None = None,
    paid_amount_vnd: int | None = None,
) -> dict[str, Any]:
    """Idempotent paid activation. Only pending → paid once, then activate_plan."""
    paid_at = _iso(_now())
    updated = db.mark_order_paid_atomic(
        str(order["id"]),
        paid_at=paid_at,
        admin_note=admin_note,
        provider=source,
        provider_txn_id=provider_txn_id,
        paid_amount_vnd=paid_amount_vnd,
    )
    if not updated:
        # Already paid or missing — do not activate again
        fresh = db.get_payment_order(str(order["id"]))
        if fresh and fresh.get("status") == "paid":
            return {"order": public_order(fresh), "billing": entitlement(str(order["user_id"])), "already_paid": True}
        raise ValueError("order is not pending")
    activate_plan(str(order["user_id"]), str(order["plan_code"]), note=f"{source} order {order['id']}")
    if actor_id:
        _audit(
            actor_id,
            "order_paid",
            target_type="payment_order",
            target_id=str(order["id"]),
            detail={"source": source, "plan_code": order.get("plan_code")},
        )
    try:
        from omaishort import emailer

        owner = db.get_user_by_id(str(order["user_id"]))
        if owner and owner.get("email"):
            emailer.notify_payment_paid(str(owner["email"]), updated)
            emailer.flush_pending(limit=5)
    except Exception:
        pass
    return {"order": public_order(updated), "billing": entitlement(str(order["user_id"])), "already_paid": False}


@router.get("/billing/plans")
def list_billing_plans() -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        data = cloud_client.billing_plans()
        data["bank"] = public_bank_info()
        return data
    plans = [public_plan(p) for p in db.list_plans(active_only=True)]
    return {"plans": plans, "transfer_note": transfer_note(), "bank": public_bank_info()}


@router.get("/billing/me")
def billing_me(user: CurrentUser) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        data = cloud_client.billing_me()
        data["bank"] = public_bank_info()
        return data
    pending = expire_stale_pending(str(user["id"]))
    orders = [public_order(o) for o in db.list_user_payment_orders(str(user["id"]), limit=20)]
    try:
        invite_code = ensure_invite_code(str(user["id"]))
    except ValueError:
        invite_code = ""
    return {
        "billing": entitlement(str(user["id"])),
        "ledger": db.list_ledger(str(user["id"]), limit=20),
        "pending_order": public_order(pending) if pending else None,
        "orders": orders,
        "transfer_note": transfer_note(),
        "bank": public_bank_info(),
        "invite": {
            "code": invite_code or None,
            "url": invite_share_url(invite_code) if invite_code else None,
            "inviter_credits": int(getattr(config, "REFERRAL_INVITER_CREDITS", 2) or 0),
            "invitee_credits": int(getattr(config, "REFERRAL_INVITEE_CREDITS", 1) or 0),
            "referred_count": db.count_referred(str(user["id"])),
        },
    }


@router.get("/billing/orders")
def billing_my_orders(user: CurrentUser, limit: int = Query(20, ge=1, le=50)) -> dict[str, Any]:
    orders = [public_order(o) for o in db.list_user_payment_orders(str(user["id"]), limit=limit)]
    return {"orders": orders, "bank": public_bank_info()}


class CheckoutBody(BaseModel):
    plan_code: str = Field(min_length=2, max_length=32)


@router.post("/billing/checkout", status_code=201)
def billing_checkout(body: CheckoutBody, user: CurrentUser) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        return cloud_client.billing_checkout(body.plan_code)
    if user.get("role") == "operator":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "operator does not need a paid plan")
    code = body.plan_code.strip().lower()
    plan = db.get_plan(code)
    if not plan or not int(plan.get("active") or 0):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "plan not found")
    if code == "trial" or int(plan.get("price_vnd") or 0) <= 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "plan is not sellable")
    if expire_stale_pending(str(user["id"])):
        raise HTTPException(status.HTTP_409_CONFLICT, "pending order already exists")
    order_id = secrets.token_hex(6)
    ref = make_reference(order_id)
    expires = _now() + order_ttl()
    bank = bank_settings()
    qr = sepay.vietqr_image_url(
        amount_vnd=int(plan.get("price_vnd") or 0),
        add_info=ref,
        account_no=bank["bank_account"] or None,
        account_name=bank["bank_holder"] or None,
        bank_bin=bank["bank_bin"] or None,
    )
    order = db.create_payment_order(
        order_id,
        str(user["id"]),
        code,
        int(plan.get("price_vnd") or 0),
        reference_code=ref,
        transfer_content=ref,
        expires_at=_iso(expires),
        provider="manual",
        qr_url=qr,
    )
    return {
        "order": public_order(order),
        "transfer_note": transfer_note(),
        "bank": public_bank_info(),
    }


@router.post("/billing/orders/{order_id}/cancel")
def billing_cancel_order(order_id: str, user: CurrentUser) -> dict[str, Any]:
    order = db.get_payment_order(order_id)
    if not order or order.get("user_id") != user["id"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    if order.get("status") != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "order is not pending")
    updated = db.update_payment_order(order_id, status="canceled")
    assert updated
    return {"order": public_order(updated)}


@router.post("/billing/webhooks/sepay")
async def sepay_webhook(
    request: Request,
    authorization: str | None = Header(default=None),
    x_sepay_signature: str | None = Header(default=None, alias="X-SePay-Signature"),
    x_sepay_timestamp: str | None = Header(default=None, alias="X-SePay-Timestamp"),
) -> dict[str, Any]:
    """SePay bank-in webhook. Returns {"success": true} per SePay contract."""
    raw = await request.body()
    if not sepay.verify_request(
        raw_body=raw,
        authorization=authorization,
        signature=x_sepay_signature,
        timestamp=x_sepay_timestamp,
    ):
        # Still 200 with success false? SePay retries on non-success. Auth fail → 401.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid sepay signature")
    try:
        payload = sepay.parse_payload(raw)
    except ValueError:
        return {"success": True, "ignored": "bad json"}

    if str(payload.get("transferType") or "").lower() not in ("in", ""):
        return {"success": True, "ignored": "not inbound"}

    txn_id = str(payload.get("id") or payload.get("referenceCode") or "").strip()
    if txn_id and db.get_payment_order_by_provider_txn(txn_id):
        return {"success": True, "duplicate": True}

    ref = sepay.extract_order_reference(payload)
    if not ref:
        return {"success": True, "ignored": "no payment code"}

    order = db.get_payment_order_by_reference(ref)
    if not order:
        return {"success": True, "ignored": "order not found"}

    if order.get("status") == "paid":
        return {"success": True, "already_paid": True}

    if order.get("status") != "pending":
        return {"success": True, "ignored": f"status {order.get('status')}"}

    expires = order.get("expires_at")
    if expires:
        try:
            exp = datetime.fromisoformat(str(expires))
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp < _now():
                db.update_payment_order(str(order["id"]), status="expired")
                return {"success": True, "ignored": "order expired"}
        except ValueError:
            pass

    amount = int(payload.get("transferAmount") or 0)
    expected = int(order.get("amount_vnd") or 0)
    if amount < expected:
        db.update_payment_order(
            str(order["id"]),
            admin_note=f"underpaid: got {amount} expected {expected}",
        )
        return {"success": True, "ignored": "underpaid"}

    try:
        finalize_paid_order(
            order,
            actor_id=None,
            source="sepay",
            admin_note="sepay webhook",
            provider_txn_id=txn_id or None,
            paid_amount_vnd=amount,
        )
    except ValueError:
        return {"success": True, "already_paid": True}
    return {"success": True}


@router.get("/admin/billing/overview")
def admin_billing_overview(
    _admin: OperatorUser,
    created_from: str | None = Query(None),
    created_to: str | None = Query(None),
) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        data = cloud_client.admin_billing_overview()
        data["bank"] = public_bank_info()
        return data
    return {
        "stats": db.billing_overview_stats(created_from=created_from, created_to=created_to),
        "plans": [public_plan(p) for p in db.list_plans()],
        "transfer_note": transfer_note(),
        "bank": public_bank_info(),
    }


@router.get("/admin/billing/orders")
def admin_list_orders(
    _admin: OperatorUser,
    order_status: str | None = Query(None, alias="status"),
    plan_code: str | None = Query(None),
    user_id: str | None = Query(None),
    created_from: str | None = Query(None),
    created_to: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if order_status:
            params["status"] = order_status
        if plan_code:
            params["plan_code"] = plan_code
        return cloud_client.admin_billing_orders(params)
    total = db.count_payment_orders(
        status=order_status,
        plan_code=plan_code,
        user_id=user_id,
        created_from=created_from,
        created_to=created_to,
    )
    orders = db.list_payment_orders(
        status=order_status,
        limit=limit,
        offset=offset,
        plan_code=plan_code,
        user_id=user_id,
        created_from=created_from,
        created_to=created_to,
    )
    users = {str(u["id"]): u for u in db.list_users()}
    out = []
    for order in orders:
        item = public_order(order)
        uid = str(order.get("user_id") or "")
        owner = users.get(uid)
        item["user_email"] = owner.get("email") if owner else None
        out.append(item)
    return {"orders": out, "total": total, "limit": limit, "offset": offset}


class OrderPatchBody(BaseModel):
    status: str
    admin_note: str | None = Field(default=None, max_length=500)


@router.patch("/admin/billing/orders/{order_id}")
def admin_patch_order(order_id: str, body: OrderPatchBody, admin: OperatorUser) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        return cloud_client.admin_billing_order_patch(
            order_id, {"status": body.status, "admin_note": body.admin_note}
        )
    order = db.get_payment_order(order_id)
    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    next_status = body.status.strip().lower()
    if next_status == "paid":
        if order.get("status") != "pending":
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "order is not pending")
        try:
            result = finalize_paid_order(
                order,
                actor_id=str(admin["id"]),
                source="admin",
                admin_note=body.admin_note,
            )
        except ValueError as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
        return result
    if next_status not in ("rejected", "canceled", "expired"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "status must be paid, rejected, canceled, or expired")
    if order.get("status") != "pending":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "order is not pending")
    updated = db.update_payment_order(order_id, status=next_status, admin_note=body.admin_note)
    _audit(str(admin["id"]), f"order_{next_status}", target_type="payment_order", target_id=order_id)
    return {"order": public_order(updated or order), "billing": entitlement(str(order["user_id"]))}


class GrantBody(BaseModel):
    credits: int = Field(ge=1, le=1000)
    note: str | None = Field(default=None, max_length=200)
    extend_days: int | None = Field(default=None, ge=1, le=365)


@router.post("/admin/billing/users/{user_id}/grant")
def admin_grant(user_id: str, body: GrantBody, admin: OperatorUser) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        return cloud_client.admin_billing_grant(
            user_id,
            {"credits": body.credits, "note": body.note, "extend_days": body.extend_days},
        )
    target = db.get_user_by_id(user_id)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "user not found")
    try:
        if not db.list_user_subscriptions(user_id):
            ensure_trial(user_id)
        sub = admin_grant_credits(user_id, body.credits, note=body.note, extend_days=body.extend_days)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    _audit(str(admin["id"]), "credit_grant", target_type="user", target_id=user_id, detail={"credits": body.credits})
    return {"subscription": sub, "billing": entitlement(user_id)}


class PlanPatchBody(BaseModel):
    credits: int | None = Field(default=None, ge=1, le=10000)
    price_vnd: int | None = Field(default=None, ge=0)
    active: bool | None = None
    period_days: int | None = Field(default=None, ge=1, le=365)
    name: str | None = Field(default=None, max_length=80)
    features: dict[str, Any] | None = None


class PlanCreateBody(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1, max_length=80)
    credits: int = Field(ge=1, le=10000)
    period_days: int = Field(ge=1, le=365)
    price_vnd: int = Field(ge=0)
    active: bool = True
    features: dict[str, Any] | None = None


@router.post("/admin/billing/plans", status_code=201)
def admin_create_plan(body: PlanCreateBody, admin: OperatorUser) -> dict[str, Any]:
    code = body.code.strip().lower()
    if not code.replace("_", "").isalnum():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid plan code")
    if db.get_plan(code):
        raise HTTPException(status.HTTP_409_CONFLICT, "plan already exists")
    import json

    features_json = json.dumps(body.features) if body.features is not None else None
    plan = db.create_plan(
        code,
        body.name.strip(),
        body.credits,
        body.period_days,
        body.price_vnd,
        active=body.active,
        features_json=features_json,
    )
    if body.price_vnd > 0:
        SELLABLE_PLANS  # informational; checkout allows any active paid plan via price check
    _audit(str(admin["id"]), "plan_create", target_type="plan", target_id=code)
    return {"plan": public_plan(plan)}


@router.patch("/admin/billing/plans/{code}")
def admin_patch_plan(code: str, body: PlanPatchBody, admin: OperatorUser) -> dict[str, Any]:
    from omaishort import cloud_client

    if cloud_client.cloud_mode_enabled():
        payload = {k: v for k, v in body.model_dump().items() if v is not None}
        return cloud_client.admin_billing_plan_patch(code, payload)
    plan = db.get_plan(code)
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "plan not found")
    updates: dict[str, Any] = {}
    if body.credits is not None:
        updates["credits"] = body.credits
    if body.price_vnd is not None:
        updates["price_vnd"] = body.price_vnd
    if body.active is not None:
        updates["active"] = 1 if body.active else 0
    if body.period_days is not None:
        updates["period_days"] = body.period_days
    if body.name is not None:
        updates["name"] = body.name.strip() or plan["name"]
    if body.features is not None:
        import json

        updates["features_json"] = json.dumps(body.features)
    updated = db.update_plan(code, **updates)
    assert updated
    _audit(str(admin["id"]), "plan_patch", target_type="plan", target_id=code, detail=updates)
    return {"plan": public_plan(updated)}


class BillingSettingsBody(BaseModel):
    transfer_note: str | None = Field(default=None, max_length=2000)
    bank_name: str | None = Field(default=None, max_length=120)
    bank_account: str | None = Field(default=None, max_length=64)
    bank_holder: str | None = Field(default=None, max_length=120)
    bank_bin: str | None = Field(default=None, max_length=16)
    paypal_email: str | None = Field(default=None, max_length=254)
    usdt_bep20: str | None = Field(default=None, max_length=64)


@router.put("/admin/billing/settings")
def admin_billing_settings(body: BillingSettingsBody, admin: OperatorUser) -> dict[str, Any]:
    if body.transfer_note is not None:
        db.set_setting("billing_transfer_note", body.transfer_note.strip())
    if body.bank_name is not None:
        db.set_setting("billing_bank_name", body.bank_name.strip())
    if body.bank_account is not None:
        db.set_setting("billing_bank_account", body.bank_account.strip())
    if body.bank_holder is not None:
        db.set_setting("billing_bank_holder", body.bank_holder.strip())
    if body.bank_bin is not None:
        db.set_setting("billing_bank_bin", body.bank_bin.strip())
    if body.paypal_email is not None:
        email = body.paypal_email.strip()
        if email and "@" not in email:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid paypal email")
        db.set_setting("billing_paypal_email", email)
    if body.usdt_bep20 is not None:
        addr = body.usdt_bep20.strip()
        if addr:
            hex_part = addr[2:] if addr.startswith("0x") else addr
            if not addr.startswith("0x") or len(hex_part) != 40 or any(
                c not in "0123456789abcdefABCDEF" for c in hex_part
            ):
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid BEP20 address")
        db.set_setting("billing_usdt_bep20", addr)
    _audit(str(admin["id"]), "billing_settings", target_type="settings", target_id="billing")
    return {"bank": public_bank_info(), "transfer_note": transfer_note()}


@router.get("/admin/billing/audit")
def admin_billing_audit(
    _admin: OperatorUser,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    return {"entries": db.list_admin_audit(limit=limit, offset=offset)}
