from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from omaishort import config

_lock = threading.Lock()
_DEFAULT_PG = "postgresql://omaishort:omaishort@127.0.0.1:5432/omaishort"

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None  # type: ignore[assignment]
    dict_row = None  # type: ignore[assignment]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def database_url() -> str:
    env = os.environ.get("DATABASE_URL", "").strip()
    if env.startswith("sqlite"):
        return env
    if config.D1_WORKER_URL and config.D1_WORKER_KEY:
        return "d1://worker"
    if env:
        return env
    configured = (getattr(config, "DATABASE_URL", "") or "").strip()
    if configured.startswith("sqlite"):
        return configured
    if config.D1_WORKER_URL and config.D1_WORKER_KEY:
        return "d1://worker"
    if configured:
        return configured
    if getattr(config, "PORTABLE_MODE", False) or os.environ.get("OMAISHORT_PORTABLE", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }:
        return f"sqlite:///{(config.DATA_DIR / 'omaishort.db').as_posix()}"
    if os.environ.get("CLOUD_API_URL", "").strip() or getattr(config, "CLOUD_API_URL", ""):
        return f"sqlite:///{(config.DATA_DIR / 'omaishort.db').as_posix()}"
    return _DEFAULT_PG


def is_d1(url: str | None = None) -> bool:
    raw = (url or database_url()).lower()
    return raw.startswith("d1:")


def is_postgres(url: str | None = None) -> bool:
    raw = (url or database_url()).lower()
    return raw.startswith("postgres")


def sqlite_path(url: str | None = None) -> Path:
    raw = url or database_url()
    if raw.startswith("sqlite:///"):
        return Path(raw[len("sqlite:///") :])
    if raw.startswith("sqlite://"):
        return Path(raw[len("sqlite://") :])
    return config.DATA_DIR / "omaishort.db"


def db_path() -> Path:
    return sqlite_path()


def _sql(sql: str) -> str:
    if is_postgres():
        return sql.replace("?", "%s")
    return sql


def _row(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    if isinstance(row, dict):
        return dict(row)
    return dict(row)


def _unique_violation(exc: BaseException) -> bool:
    name = type(exc).__name__
    if name in {"IntegrityError", "UniqueViolation"}:
        return True
    text = str(exc).lower()
    return "unique" in text or "duplicate key" in text


def connect():
    url = database_url()
    if is_d1(url):
        from omaishort.d1 import D1Connection

        if not config.D1_WORKER_URL or not config.D1_WORKER_KEY:
            raise RuntimeError("Set D1_WORKER_URL and D1_WORKER_KEY for the Cloudflare database.")
        return D1Connection(config.D1_WORKER_URL, config.D1_WORKER_KEY)
    if is_postgres(url):
        if psycopg is None:
            raise RuntimeError("install psycopg (see apps/api/requirements.txt) for PostgreSQL")
        try:
            conn = psycopg.connect(url, row_factory=dict_row)
        except Exception as exc:
            raise RuntimeError(
                "PostgreSQL connection failed. Create the database/user then set DATABASE_URL "
                "(see .env.example and scripts/init_postgres.sql)."
            ) from exc
        return conn
    path = sqlite_path(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn, table: str, name: str, ddl: str) -> None:
    if is_d1():
        rows = conn.execute(f"SELECT name FROM pragma_table_info('{table}')").fetchall()
        names = {(_row(row) or {}).get("name") for row in rows}
        if name not in names:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
        return
    if is_postgres():
        found = conn.execute(
            _sql(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_schema = current_schema() AND table_name = ? AND column_name = ?"
            ),
            (table, name),
        ).fetchone()
        if not found:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
        return
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if name not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def init_db() -> None:
    with _lock:
        conn = connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    input_json TEXT NOT NULL,
                    bible_json TEXT,
                    structure_json TEXT,
                    storyboard_json TEXT,
                    timeline_json TEXT,
                    artifacts_json TEXT,
                    storage_json TEXT,
                    progress TEXT,
                    user_id TEXT
                )
                """
            )
            _ensure_column(conn, "jobs", "user_id", "TEXT")
            _ensure_column(conn, "jobs", "storage_json", "TEXT")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    display_name TEXT,
                    role TEXT NOT NULL,
                    failed_logins INTEGER NOT NULL DEFAULT 0,
                    locked_until TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS refresh_tokens (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT,
                    created_at TEXT NOT NULL,
                    user_agent TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS attachments (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    mime TEXT NOT NULL,
                    byte_size INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    content_b64 TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            _ensure_column(conn, "attachments", "content_b64", "TEXT")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS plans (
                    code TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    credits INTEGER NOT NULL,
                    period_days INTEGER NOT NULL,
                    price_vnd INTEGER NOT NULL DEFAULT 0,
                    active INTEGER NOT NULL DEFAULT 1,
                    features_json TEXT,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS subscriptions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    plan_code TEXT NOT NULL,
                    status TEXT NOT NULL,
                    credits_remaining INTEGER NOT NULL,
                    credits_total INTEGER NOT NULL,
                    starts_at TEXT NOT NULL,
                    ends_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS credit_ledger (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    job_id TEXT,
                    delta INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    note TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS payment_orders (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    plan_code TEXT NOT NULL,
                    amount_vnd INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    paid_at TEXT,
                    admin_note TEXT
                )
                """
            )
            for col, ddl in (
                ("reference_code", "TEXT"),
                ("transfer_content", "TEXT"),
                ("expires_at", "TEXT"),
                ("provider", "TEXT"),
                ("provider_txn_id", "TEXT"),
                ("qr_url", "TEXT"),
                ("paid_amount_vnd", "INTEGER"),
            ):
                _ensure_column(conn, "payment_orders", col, ddl)
            _ensure_column(conn, "users", "google_sub", "TEXT")
            _ensure_column(conn, "users", "email_verified", "INTEGER DEFAULT 0")
            _ensure_column(conn, "users", "invite_code", "TEXT")
            _ensure_column(conn, "users", "referred_by", "TEXT")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS admin_audit_log (
                    id TEXT PRIMARY KEY,
                    actor_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    target_type TEXT,
                    target_id TEXT,
                    detail_json TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS password_resets (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    token_hash TEXT NOT NULL UNIQUE,
                    expires_at TEXT NOT NULL,
                    used_at TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS email_outbox (
                    id TEXT PRIMARY KEY,
                    to_email TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body_text TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    meta_json TEXT,
                    status TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    sent_at TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS support_tickets (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    closed_at TEXT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS support_messages (
                    id TEXT PRIMARY KEY,
                    ticket_id TEXT NOT NULL,
                    author_id TEXT NOT NULL,
                    author_role TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id, created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status, created_at)")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_attachments_user ON attachments(user_id, created_at)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role, created_at)")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id, created_at)"
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_ledger_user ON credit_ledger(user_id, created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_user ON payment_orders(user_id, created_at)")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_orders_status ON payment_orders(status, created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_orders_ref ON payment_orders(reference_code)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_audit_created ON admin_audit_log(created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_support_user ON support_tickets(user_id, created_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_support_status ON support_tickets(status, created_at)"
            )
            _ensure_column(conn, "support_tickets", "priority", "TEXT")
            _ensure_column(conn, "support_messages", "image_rel", "TEXT")
            conn.execute(
                _sql("UPDATE support_tickets SET priority = 'normal' WHERE priority IS NULL OR priority = ''")
            )
            conn.execute(_sql("UPDATE support_tickets SET status = 'pending' WHERE status = 'open'"))
            conn.execute(
                _sql("UPDATE support_tickets SET status = 'waiting_user' WHERE status = 'answered'")
            )
            _seed_plans(conn)
            _seed_billing_settings(conn)
            conn.commit()
        finally:
            conn.close()


def _seed_setting(conn, key: str, value: str, *, fill_if_empty: bool = False) -> None:
    row = conn.execute(_sql("SELECT value FROM settings WHERE key = ?"), (key,)).fetchone()
    data = _row(row)
    now = _now()
    if data:
        if fill_if_empty and value and not str(data.get("value") or "").strip():
            conn.execute(
                _sql("UPDATE settings SET value = ?, updated_at = ? WHERE key = ?"),
                (value, now, key),
            )
        return
    if is_postgres():
        conn.execute(
            _sql(
                "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT (key) DO NOTHING"
            ),
            (key, value, now),
        )
    else:
        conn.execute(
            _sql("INSERT OR IGNORE INTO settings (key, value, updated_at) VALUES (?, ?, ?)"),
            (key, value, now),
        )


def _seed_billing_settings(conn) -> None:
    from omaishort import config as cfg

    _seed_setting(
        conn,
        "billing_transfer_note",
        (
            "Chuyển khoản MB Bank đúng số tiền đơn hàng. "
            "Nội dung CK bắt buộc đúng mã tham chiếu OMAI… trên đơn. "
            "Admin/hệ thống kích hoạt gói sau khi nhận tiền."
        ),
    )
    _seed_setting(
        conn,
        "billing_bank_name",
        getattr(cfg, "BILLING_BANK_NAME", "") or "MB Bank",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "billing_bank_account",
        getattr(cfg, "BILLING_BANK_ACCOUNT", "") or "0398389726",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "billing_bank_holder",
        getattr(cfg, "BILLING_BANK_HOLDER", "") or "BUI THI LE THAM",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "billing_bank_bin",
        getattr(cfg, "BILLING_BANK_BIN", "") or "970422",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "billing_paypal_email",
        getattr(cfg, "BILLING_PAYPAL_EMAIL", "") or "caongao999@gmail.com",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "billing_usdt_bep20",
        getattr(cfg, "BILLING_USDT_BEP20", "")
        or "0x5707a31EB17B995911e0D058E3ee144812Bb303e",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "support_email",
        getattr(cfg, "SUPPORT_EMAIL", "") or "thambtl.23it@vku.udn.vn",
        fill_if_empty=True,
    )
    _seed_setting(
        conn,
        "support_zalo_url",
        getattr(cfg, "SUPPORT_ZALO_URL", "") or "https://zalo.me/84398389726",
        fill_if_empty=True,
    )


DEFAULT_PLANS: list[dict[str, Any]] = [
    {
        "code": "trial",
        "name": "Dùng thử",
        "credits": 5,
        "period_days": 14,
        "price_vnd": 0,
        "active": 1,
        "features_json": json.dumps({"kinds": ["drama", "news", "knowledge"]}),
    },
    {
        "code": "starter",
        "name": "Starter",
        "credits": 20,
        "period_days": 30,
        "price_vnd": 199000,
        "active": 1,
        "features_json": json.dumps({"kinds": ["drama", "news", "knowledge"]}),
    },
    {
        "code": "pro",
        "name": "Pro",
        "credits": 60,
        "period_days": 30,
        "price_vnd": 499000,
        "active": 1,
        "features_json": json.dumps({"kinds": ["drama", "news", "knowledge"]}),
    },
]


def _seed_plans(conn) -> None:
    now = _now()
    for plan in DEFAULT_PLANS:
        existing = conn.execute(
            _sql("SELECT code FROM plans WHERE code = ?"), (plan["code"],)
        ).fetchone()
        if existing:
            if plan["code"] == "trial" and int(plan["credits"]) >= 5:
                conn.execute(
                    _sql(
                        "UPDATE plans SET credits = ?, updated_at = ? WHERE code = 'trial' AND credits < ?"
                    ),
                    (plan["credits"], now, plan["credits"]),
                )
                conn.execute(
                    _sql(
                        """
                        UPDATE subscriptions
                        SET credits_remaining = credits_remaining + (? - credits_total),
                            credits_total = ?,
                            updated_at = ?
                        WHERE plan_code = 'trial'
                          AND credits_total < ?
                          AND status IN ('trial', 'active')
                        """
                    ),
                    (plan["credits"], plan["credits"], now, plan["credits"]),
                )
            continue
        conn.execute(
            _sql(
                """
                INSERT INTO plans (
                    code, name, credits, period_days, price_vnd, active, features_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """
            ),
            (
                plan["code"],
                plan["name"],
                plan["credits"],
                plan["period_days"],
                plan["price_vnd"],
                plan["active"],
                plan["features_json"],
                now,
            ),
        )


def create_job(job_id: str, input_json: str, user_id: str | None = None) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO jobs (id, status, stage, error, created_at, updated_at, input_json, progress, user_id)
                    VALUES (?, 'queued', 'queued', NULL, ?, ?, ?, 'queued', ?)
                    """
                ),
                (job_id, now, now, input_json, user_id),
            )
            conn.commit()
        finally:
            conn.close()


def update_job(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    sync_payload = dict(fields)
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE jobs SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()
    from omaishort import cloud_client

    cloud_client.sync_job_fields(job_id, sync_payload)


def get_job(job_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM jobs WHERE id = ?"), (job_id,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def _to_json_col(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, str):
        return val
    return json.dumps(val)


def upsert_job_from_cloud(pub: dict[str, Any]) -> dict[str, Any]:
    """Materialize a cloud-fetched public job into local SQLite without bouncing a PATCH back to cloud."""
    job_id = str(pub["id"])
    now = _now()
    created_at = str(pub.get("created_at") or now)
    updated_at = str(pub.get("updated_at") or now)
    input_raw = _to_json_col(pub.get("input")) or _to_json_col(pub.get("input_json")) or "{}"
    bible_raw = _to_json_col(pub.get("bible")) if "bible" in pub else _to_json_col(pub.get("bible_json"))
    structure_raw = _to_json_col(pub.get("structure")) if "structure" in pub else _to_json_col(pub.get("structure_json"))
    storyboard_raw = (
        _to_json_col(pub.get("storyboard")) if "storyboard" in pub else _to_json_col(pub.get("storyboard_json"))
    )
    timeline_raw = _to_json_col(pub.get("timeline")) if "timeline" in pub else _to_json_col(pub.get("timeline_json"))
    artifacts_raw = _to_json_col(pub.get("artifacts")) if "artifacts" in pub else _to_json_col(pub.get("artifacts_json"))
    storage_raw = _to_json_col(pub.get("storage")) if "storage" in pub else _to_json_col(pub.get("storage_json"))
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO jobs (
                        id, status, stage, error, created_at, updated_at,
                        input_json, bible_json, structure_json, storyboard_json,
                        timeline_json, artifacts_json, storage_json, progress, user_id
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (id) DO UPDATE SET
                        status = excluded.status,
                        stage = excluded.stage,
                        error = excluded.error,
                        updated_at = excluded.updated_at,
                        input_json = excluded.input_json,
                        bible_json = COALESCE(excluded.bible_json, jobs.bible_json),
                        structure_json = COALESCE(excluded.structure_json, jobs.structure_json),
                        storyboard_json = COALESCE(excluded.storyboard_json, jobs.storyboard_json),
                        timeline_json = COALESCE(excluded.timeline_json, jobs.timeline_json),
                        artifacts_json = COALESCE(excluded.artifacts_json, jobs.artifacts_json),
                        storage_json = COALESCE(excluded.storage_json, jobs.storage_json),
                        progress = excluded.progress,
                        user_id = COALESCE(excluded.user_id, jobs.user_id)
                    """
                ),
                (
                    job_id,
                    str(pub.get("status") or "queued"),
                    str(pub.get("stage") or "queued"),
                    pub.get("error"),
                    created_at,
                    updated_at,
                    input_raw,
                    bible_raw,
                    structure_raw,
                    storyboard_raw,
                    timeline_raw,
                    artifacts_raw,
                    storage_raw,
                    pub.get("progress"),
                    pub.get("user_id"),
                ),
            )
            conn.commit()
        finally:
            conn.close()
    row = get_job(job_id)
    assert row
    return row


def upsert_attachment_from_cloud(att: dict[str, Any]) -> dict[str, Any]:
    """Cache a cloud attachment row in local SQLite so pipeline & /files resolve it seamlessly."""
    att_id = str(att["id"])
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO attachments (
                        id, user_id, kind, filename, mime, byte_size, sha256, rel_path, content_b64, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (id) DO UPDATE SET
                        content_b64 = COALESCE(excluded.content_b64, attachments.content_b64),
                        rel_path = excluded.rel_path
                    """
                ),
                (
                    att_id,
                    str(att["user_id"]),
                    str(att["kind"]),
                    str(att["filename"]),
                    str(att.get("mime") or "application/octet-stream"),
                    int(att.get("byte_size") or 0),
                    str(att.get("sha256") or ""),
                    str(att.get("rel_path") or ""),
                    att.get("content_b64"),
                    str(att.get("created_at") or _now()),
                ),
            )
            conn.commit()
        finally:
            conn.close()
    row = get_attachment(att_id)
    assert row
    return row


def list_jobs(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    cap = min(50, max(1, limit))
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM jobs WHERE user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """
                ),
                (user_id, cap),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def get_setting(key: str) -> str | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT value FROM settings WHERE key = ?"), (key,)).fetchone()
            data = _row(row)
            return str(data["value"]) if data else None
        finally:
            conn.close()


def set_setting(key: str, value: str) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
                    ON CONFLICT (key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                    """
                ),
                (key, value, now),
            )
            conn.commit()
        finally:
            conn.close()


def count_users() -> int:
    with _lock:
        conn = connect()
        try:
            row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
            data = _row(row) or {}
            return int(data.get("n") or 0)
        finally:
            conn.close()


def create_user(
    user_id: str,
    email: str,
    password_hash: str,
    display_name: str | None,
    role: str,
    *,
    google_sub: str | None = None,
    email_verified: bool = False,
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO users (
                        id, email, password_hash, display_name, role,
                        failed_logins, locked_until, created_at, updated_at,
                        google_sub, email_verified
                    )
                    VALUES (?, ?, ?, ?, ?, 0, NULL, ?, ?, ?, ?)
                    """
                ),
                (
                    user_id,
                    email,
                    password_hash,
                    display_name,
                    role,
                    now,
                    now,
                    google_sub,
                    1 if email_verified else 0,
                ),
            )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            if _unique_violation(exc):
                raise ValueError("email taken") from exc
            raise
        finally:
            conn.close()
    row = get_user_by_id(user_id)
    assert row
    return row


def get_user_by_invite_code(code: str) -> dict[str, Any] | None:
    raw = (code or "").strip().upper()
    if not raw:
        return None
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM users WHERE upper(invite_code) = ? LIMIT 1"),
                (raw,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def count_referred(inviter_id: str) -> int:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT COUNT(*) FROM users WHERE referred_by = ?"),
                (inviter_id,),
            ).fetchone()
            if row is None:
                return 0
            if isinstance(row, dict):
                return int(next(iter(row.values())))
            return int(row[0])
        finally:
            conn.close()


def get_user_by_id(user_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM users WHERE id = ?"), (user_id,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_users() -> list[dict[str, Any]]:
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(_sql("SELECT * FROM users ORDER BY created_at")).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def interrupted_job_ids() -> list[str]:
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql("SELECT id FROM jobs WHERE status IN ('queued', 'running') ORDER BY created_at")
            ).fetchall()
            ids: list[str] = []
            for row in rows:
                item = _row(row)
                if item and item.get("id"):
                    ids.append(str(item["id"]))
            return ids
        finally:
            conn.close()


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM users WHERE email = ?"), (email,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def update_user(user_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [user_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE users SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()


def insert_refresh(
    token_id: str,
    user_id: str,
    token_hash: str,
    expires_at: str,
    user_agent: str | None,
) -> None:
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO refresh_tokens (id, user_id, token_hash, expires_at, revoked_at, created_at, user_agent)
                    VALUES (?, ?, ?, ?, NULL, ?, ?)
                    """
                ),
                (token_id, user_id, token_hash, expires_at, _now(), user_agent),
            )
            conn.commit()
        finally:
            conn.close()


def get_refresh_by_hash(token_hash: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM refresh_tokens WHERE token_hash = ?"),
                (token_hash,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def revoke_refresh(token_id: str) -> None:
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql("UPDATE refresh_tokens SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL"),
                (_now(), token_id),
            )
            conn.commit()
        finally:
            conn.close()


def revoke_user_refresh(user_id: str) -> None:
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql("UPDATE refresh_tokens SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL"),
                (_now(), user_id),
            )
            conn.commit()
        finally:
            conn.close()


def insert_attachment(
    attachment_id: str,
    user_id: str,
    kind: str,
    filename: str,
    mime: str,
    byte_size: int,
    sha256: str,
    rel_path: str,
    content_b64: str | None = None,
) -> dict[str, Any]:
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO attachments (
                        id, user_id, kind, filename, mime, byte_size, sha256, rel_path, content_b64, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (attachment_id, user_id, kind, filename, mime, byte_size, sha256, rel_path, content_b64, _now()),
            )
            conn.commit()
        finally:
            conn.close()
    row = get_attachment(attachment_id)
    assert row
    return row


def get_attachment(attachment_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM attachments WHERE id = ?"), (attachment_id,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def find_attachment_by_hash(user_id: str, kind: str, sha256: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql(
                    """
                    SELECT * FROM attachments
                    WHERE user_id = ? AND kind = ? AND sha256 = ?
                    ORDER BY created_at DESC LIMIT 1
                    """
                ),
                (user_id, kind, sha256),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_attachments(user_id: str, limit: int = 80) -> list[dict[str, Any]]:
    cap = min(80, max(1, limit))
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM attachments WHERE user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """
                ),
                (user_id, cap),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def attachment_quota(user_id: str) -> tuple[int, int]:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql(
                    "SELECT COUNT(*) AS n, COALESCE(SUM(byte_size), 0) AS bytes FROM attachments WHERE user_id = ?"
                ),
                (user_id,),
            ).fetchone()
            data = _row(row) or {}
            return int(data.get("n") or 0), int(data.get("bytes") or 0)
        finally:
            conn.close()


def delete_attachment(attachment_id: str) -> dict[str, Any] | None:
    row = get_attachment(attachment_id)
    if not row:
        return None
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql("DELETE FROM attachments WHERE id = ?"), (attachment_id,))
            conn.commit()
        finally:
            conn.close()
    return row


def public_user(row: dict[str, Any], billing: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "id": row["id"],
        "email": row["email"],
        "display_name": row.get("display_name"),
        "role": row["role"],
        "email_verified": bool(int(row.get("email_verified") or 0)),
        "has_google": bool(row.get("google_sub")),
        "billing": billing,
    }


def public_attachment(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "kind": row["kind"],
        "filename": row["filename"],
        "mime": row["mime"],
        "byte_size": row["byte_size"],
        "sha256": row["sha256"],
        "created_at": row["created_at"],
    }


_JSON_FIELDS = {
    "input_json": "input",
    "bible_json": "bible",
    "structure_json": "structure",
    "storyboard_json": "storyboard",
    "timeline_json": "timeline",
    "artifacts_json": "artifacts",
    "storage_json": "storage",
}


def public_job(row: dict[str, Any]) -> dict[str, Any]:
    payload = dict(row)
    for src, dest in _JSON_FIELDS.items():
        raw = payload.pop(src, None)
        if not raw:
            continue
        try:
            payload[dest] = json.loads(raw)
        except json.JSONDecodeError:
            payload[dest] = raw
    return payload


def artifacts_of(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("artifacts_json") or "{}"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def storage_of(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("storage_json") or "{}"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def list_all_jobs(
    limit: int = 50,
    status: str | None = None,
    user_id: str | None = None,
) -> list[dict[str, Any]]:
    cap = min(200, max(1, limit))
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if user_id:
        clauses.append("user_id = ?")
        params.append(user_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(cap)
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(f"SELECT * FROM jobs {where} ORDER BY created_at DESC LIMIT ?"),
                params,
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def delete_job(job_id: str) -> dict[str, Any] | None:
    row = get_job(job_id)
    if not row:
        return None
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql("DELETE FROM jobs WHERE id = ?"), (job_id,))
            conn.commit()
        finally:
            conn.close()
    return row


def count_operators() -> int:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT COUNT(*) AS n FROM users WHERE role = ?"), ("operator",)).fetchone()
            data = _row(row) or {}
            return int(data.get("n") or 0)
        finally:
            conn.close()


def admin_stats() -> dict[str, Any]:
    with _lock:
        conn = connect()
        try:
            u_row = _row(conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()) or {}
            op_row = (
                _row(conn.execute(_sql("SELECT COUNT(*) AS n FROM users WHERE role = ?"), ("operator",)).fetchone())
                or {}
            )
            j_rows = conn.execute("SELECT status, COUNT(*) AS n FROM jobs GROUP BY status").fetchall()
            att_row = (
                _row(
                    conn.execute(
                        "SELECT COUNT(*) AS n, COALESCE(SUM(byte_size), 0) AS bytes FROM attachments"
                    ).fetchone()
                )
                or {}
            )
        finally:
            conn.close()
    by_status: dict[str, int] = {"queued": 0, "running": 0, "done": 0, "failed": 0}
    total_jobs = 0
    for r in j_rows:
        item = _row(r) or {}
        st = str(item.get("status") or "")
        n = int(item.get("n") or 0)
        total_jobs += n
        if st:
            by_status[st] = n
    return {
        "users_total": int(u_row.get("n") or 0),
        "operators_total": int(op_row.get("n") or 0),
        "jobs_total": total_jobs,
        "jobs_by_status": by_status,
        "attachments_total": int(att_row.get("n") or 0),
        "attachments_bytes": int(att_row.get("bytes") or 0),
        "db_backend": "cloudflare-d1" if is_d1() else ("postgres" if is_postgres() else "sqlite"),
    }


def signup_enabled() -> bool:
    stored = get_setting("signup_enabled")
    if stored is not None:
        return stored.strip().lower() not in ("0", "false", "no", "off")
    raw = os.environ.get("AUTH_SIGNUP", "1" if config.AUTH_SIGNUP else "0").strip().lower()
    return raw not in ("0", "false", "no", "off")


def dump_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def list_plans(active_only: bool = False) -> list[dict[str, Any]]:
    with _lock:
        conn = connect()
        try:
            if active_only:
                rows = conn.execute(
                    _sql("SELECT * FROM plans WHERE active = 1 ORDER BY price_vnd, code")
                ).fetchall()
            else:
                rows = conn.execute(_sql("SELECT * FROM plans ORDER BY price_vnd, code")).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def get_plan(code: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM plans WHERE code = ?"), (code,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def update_plan(code: str, **fields: Any) -> dict[str, Any] | None:
    if not fields:
        return get_plan(code)
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [code]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE plans SET {assignments} WHERE code = ?"), values)
            conn.commit()
        finally:
            conn.close()
    return get_plan(code)


def create_subscription(
    sub_id: str,
    user_id: str,
    plan_code: str,
    status: str,
    credits_remaining: int,
    credits_total: int,
    starts_at: str,
    ends_at: str,
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO subscriptions (
                        id, user_id, plan_code, status, credits_remaining, credits_total,
                        starts_at, ends_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (
                    sub_id,
                    user_id,
                    plan_code,
                    status,
                    credits_remaining,
                    credits_total,
                    starts_at,
                    ends_at,
                    now,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    row = get_subscription(sub_id)
    assert row
    return row


def get_subscription(sub_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM subscriptions WHERE id = ?"), (sub_id,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_user_subscriptions(user_id: str) -> list[dict[str, Any]]:
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql("SELECT * FROM subscriptions WHERE user_id = ? ORDER BY created_at DESC"),
                (user_id,),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def update_subscription(sub_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [sub_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE subscriptions SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()


def user_had_trial(user_id: str) -> bool:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql(
                    "SELECT id FROM subscriptions WHERE user_id = ? AND plan_code = ? LIMIT 1"
                ),
                (user_id, "trial"),
            ).fetchone()
            return _row(row) is not None
        finally:
            conn.close()


def current_subscription(user_id: str, now_iso: str | None = None) -> dict[str, Any] | None:
    """Newest trial/active subscription that has not ended."""
    now = now_iso or _now()
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM subscriptions
                    WHERE user_id = ? AND status IN ('trial', 'active')
                    ORDER BY created_at DESC
                    """
                ),
                (user_id,),
            ).fetchall()
        finally:
            conn.close()
    for row in (_row(r) for r in rows):
        if not row:
            continue
        ends = str(row.get("ends_at") or "")
        if ends and ends > now:
            return row
    return None


def add_ledger(
    ledger_id: str,
    user_id: str,
    delta: int,
    reason: str,
    job_id: str | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO credit_ledger (id, user_id, job_id, delta, reason, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (ledger_id, user_id, job_id, delta, reason, note, now),
            )
            conn.commit()
        finally:
            conn.close()
    return {
        "id": ledger_id,
        "user_id": user_id,
        "job_id": job_id,
        "delta": delta,
        "reason": reason,
        "note": note,
        "created_at": now,
    }


def find_ledger_by_job(job_id: str, reason: str | None = None) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            if reason:
                row = conn.execute(
                    _sql("SELECT * FROM credit_ledger WHERE job_id = ? AND reason = ? LIMIT 1"),
                    (job_id, reason),
                ).fetchone()
            else:
                row = conn.execute(
                    _sql("SELECT * FROM credit_ledger WHERE job_id = ? ORDER BY created_at LIMIT 1"),
                    (job_id,),
                ).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_ledger(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    cap = min(50, max(1, limit))
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM credit_ledger WHERE user_id = ?
                    ORDER BY created_at DESC LIMIT ?
                    """
                ),
                (user_id, cap),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def hold_credit_atomic(user_id: str, job_id: str, ledger_id: str) -> dict[str, Any]:
    """Decrement current subscription by 1 and write job_hold. Raises ValueError on failure."""
    now = _now()
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM subscriptions
                    WHERE user_id = ? AND status IN ('trial', 'active')
                    ORDER BY created_at DESC
                    """
                ),
                (user_id,),
            ).fetchall()
            sub = None
            for r in rows:
                item = _row(r)
                if item and str(item.get("ends_at") or "") > now:
                    sub = item
                    break
            if not sub:
                raise ValueError("no active subscription")
            remaining = int(sub.get("credits_remaining") or 0)
            if remaining <= 0:
                raise ValueError("credits exhausted")
            existing = conn.execute(
                _sql("SELECT id FROM credit_ledger WHERE job_id = ? AND reason = ?"),
                (job_id, "job_hold"),
            ).fetchone()
            if existing:
                return sub
            conn.execute(
                _sql(
                    """
                    UPDATE subscriptions SET credits_remaining = ?, updated_at = ?
                    WHERE id = ?
                    """
                ),
                (remaining - 1, now, sub["id"]),
            )
            conn.execute(
                _sql(
                    """
                    INSERT INTO credit_ledger (id, user_id, job_id, delta, reason, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (ledger_id, user_id, job_id, -1, "job_hold", None, now),
            )
            conn.commit()
            sub["credits_remaining"] = remaining - 1
            return sub
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def refund_credit_atomic(user_id: str, job_id: str, ledger_id: str) -> bool:
    """Refund a prior job_hold if not already refunded. Returns True if refunded."""
    now = _now()
    with _lock:
        conn = connect()
        try:
            hold = conn.execute(
                _sql("SELECT * FROM credit_ledger WHERE job_id = ? AND reason = ?"),
                (job_id, "job_hold"),
            ).fetchone()
            if not hold:
                return False
            refunded = conn.execute(
                _sql("SELECT id FROM credit_ledger WHERE job_id = ? AND reason = ?"),
                (job_id, "job_refund"),
            ).fetchone()
            if refunded:
                return False
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM subscriptions
                    WHERE user_id = ? AND status IN ('trial', 'active')
                    ORDER BY created_at DESC
                    """
                ),
                (user_id,),
            ).fetchall()
            sub = None
            for r in rows:
                item = _row(r)
                if item:
                    sub = item
                    break
            if not sub:
                # Still record refund ledger against history; no balance to restore.
                conn.execute(
                    _sql(
                        """
                        INSERT INTO credit_ledger (id, user_id, job_id, delta, reason, note, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """
                    ),
                    (ledger_id, user_id, job_id, 1, "job_refund", "no active sub", now),
                )
                conn.commit()
                return True
            remaining = int(sub.get("credits_remaining") or 0)
            conn.execute(
                _sql(
                    "UPDATE subscriptions SET credits_remaining = ?, updated_at = ? WHERE id = ?"
                ),
                (remaining + 1, now, sub["id"]),
            )
            conn.execute(
                _sql(
                    """
                    INSERT INTO credit_ledger (id, user_id, job_id, delta, reason, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (ledger_id, user_id, job_id, 1, "job_refund", None, now),
            )
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def grant_credits_atomic(
    user_id: str,
    credits: int,
    ledger_id: str,
    note: str | None = None,
    extend_days: int | None = None,
    reason: str = "admin_grant",
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM subscriptions
                    WHERE user_id = ? AND status IN ('trial', 'active')
                    ORDER BY created_at DESC
                    """
                ),
                (user_id,),
            ).fetchall()
            sub = None
            for r in rows:
                item = _row(r)
                if item and str(item.get("ends_at") or "") > now:
                    sub = item
                    break
            if not sub:
                for r in rows:
                    item = _row(r)
                    if item:
                        sub = item
                        break
            if not sub:
                raise ValueError("no subscription")
            remaining = int(sub.get("credits_remaining") or 0) + credits
            total = int(sub.get("credits_total") or 0) + credits
            fields: dict[str, Any] = {
                "credits_remaining": remaining,
                "credits_total": total,
                "updated_at": now,
            }
            if extend_days and extend_days > 0:
                from datetime import datetime, timedelta, timezone

                ends = datetime.fromisoformat(str(sub["ends_at"]).replace("Z", "+00:00"))
                if ends.tzinfo is None:
                    ends = ends.replace(tzinfo=timezone.utc)
                base = max(ends, datetime.now(timezone.utc))
                fields["ends_at"] = (base + timedelta(days=extend_days)).isoformat()
                if str(sub.get("status")) == "expired":
                    fields["status"] = "active" if sub.get("plan_code") != "trial" else "trial"
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                _sql(f"UPDATE subscriptions SET {sets} WHERE id = ?"),
                list(fields.values()) + [sub["id"]],
            )
            conn.execute(
                _sql(
                    """
                    INSERT INTO credit_ledger (id, user_id, job_id, delta, reason, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (ledger_id, user_id, None, credits, reason, note, now),
            )
            conn.commit()
            sub.update(fields)
            return sub
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def create_payment_order(
    order_id: str,
    user_id: str,
    plan_code: str,
    amount_vnd: int,
    *,
    reference_code: str | None = None,
    transfer_content: str | None = None,
    expires_at: str | None = None,
    provider: str | None = None,
    qr_url: str | None = None,
) -> dict[str, Any]:
    now = _now()
    ref = reference_code or f"OMAI{order_id.upper()}"
    content = transfer_content or ref
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO payment_orders (
                        id, user_id, plan_code, amount_vnd, status, created_at, updated_at,
                        paid_at, admin_note, reference_code, transfer_content, expires_at,
                        provider, provider_txn_id, qr_url, paid_amount_vnd
                    ) VALUES (?, ?, ?, ?, 'pending', ?, ?, NULL, NULL, ?, ?, ?, ?, NULL, ?, NULL)
                    """
                ),
                (
                    order_id,
                    user_id,
                    plan_code,
                    amount_vnd,
                    now,
                    now,
                    ref,
                    content,
                    expires_at,
                    provider,
                    qr_url,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    row = get_payment_order(order_id)
    assert row
    return row


def get_payment_order(order_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(_sql("SELECT * FROM payment_orders WHERE id = ?"), (order_id,)).fetchone()
            return _row(row)
        finally:
            conn.close()


def get_payment_order_by_reference(reference_code: str) -> dict[str, Any] | None:
    ref = reference_code.strip().upper()
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM payment_orders WHERE UPPER(reference_code) = ? LIMIT 1"),
                (ref,),
            ).fetchone()
            if row:
                return _row(row)
            # Fallback: reference embeds order id after OMAI
            if ref.startswith("OMAI") and len(ref) > 4:
                oid = ref[4:].lower()
                row = conn.execute(_sql("SELECT * FROM payment_orders WHERE id = ?"), (oid,)).fetchone()
                return _row(row)
            return None
        finally:
            conn.close()


def get_payment_order_by_provider_txn(provider_txn_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM payment_orders WHERE provider_txn_id = ? LIMIT 1"),
                (provider_txn_id,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def pending_order_for_user(user_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql(
                    """
                    SELECT * FROM payment_orders
                    WHERE user_id = ? AND status = 'pending'
                    ORDER BY created_at DESC LIMIT 1
                    """
                ),
                (user_id,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_payment_orders(
    status: str | None = None,
    limit: int = 50,
    *,
    offset: int = 0,
    plan_code: str | None = None,
    user_id: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
) -> list[dict[str, Any]]:
    cap = min(200, max(1, limit))
    off = max(0, offset)
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if plan_code:
        clauses.append("plan_code = ?")
        params.append(plan_code)
    if user_id:
        clauses.append("user_id = ?")
        params.append(user_id)
    if created_from:
        clauses.append("created_at >= ?")
        params.append(created_from)
    if created_to:
        clauses.append("created_at <= ?")
        params.append(created_to)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.extend([cap, off])
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    f"""
                    SELECT * FROM payment_orders
                    {where}
                    ORDER BY created_at DESC LIMIT ? OFFSET ?
                    """
                ),
                tuple(params),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def count_payment_orders(
    status: str | None = None,
    *,
    plan_code: str | None = None,
    user_id: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
) -> int:
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if plan_code:
        clauses.append("plan_code = ?")
        params.append(plan_code)
    if user_id:
        clauses.append("user_id = ?")
        params.append(user_id)
    if created_from:
        clauses.append("created_at >= ?")
        params.append(created_from)
    if created_to:
        clauses.append("created_at <= ?")
        params.append(created_to)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with _lock:
        conn = connect()
        try:
            row = _row(
                conn.execute(
                    _sql(f"SELECT COUNT(*) AS n FROM payment_orders {where}"),
                    tuple(params),
                ).fetchone()
            ) or {}
            return int(row.get("n") or 0)
        finally:
            conn.close()


def list_user_payment_orders(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    return list_payment_orders(user_id=user_id, limit=limit)


def update_payment_order(order_id: str, **fields: Any) -> dict[str, Any] | None:
    if not fields:
        return get_payment_order(order_id)
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [order_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE payment_orders SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()
    return get_payment_order(order_id)


def mark_order_paid_atomic(
    order_id: str,
    *,
    paid_at: str,
    admin_note: str | None = None,
    provider: str | None = None,
    provider_txn_id: str | None = None,
    paid_amount_vnd: int | None = None,
) -> dict[str, Any] | None:
    """Flip pending → paid only once. Returns updated row or None if not pending."""
    now = _now()
    with _lock:
        conn = connect()
        try:
            if provider_txn_id:
                dup = conn.execute(
                    _sql(
                        "SELECT id FROM payment_orders WHERE provider_txn_id = ? AND id != ? LIMIT 1"
                    ),
                    (provider_txn_id, order_id),
                ).fetchone()
                if dup:
                    raise ValueError("provider_txn_id already used")
            row = _row(
                conn.execute(
                    _sql("SELECT * FROM payment_orders WHERE id = ?"),
                    (order_id,),
                ).fetchone()
            )
            if not row:
                return None
            if row.get("status") != "pending":
                return None
            conn.execute(
                _sql(
                    """
                    UPDATE payment_orders SET
                        status = 'paid',
                        paid_at = ?,
                        updated_at = ?,
                        admin_note = COALESCE(?, admin_note),
                        provider = COALESCE(?, provider),
                        provider_txn_id = COALESCE(?, provider_txn_id),
                        paid_amount_vnd = COALESCE(?, paid_amount_vnd)
                    WHERE id = ? AND status = 'pending'
                    """
                ),
                (
                    paid_at,
                    now,
                    admin_note,
                    provider,
                    provider_txn_id,
                    paid_amount_vnd,
                    order_id,
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    return get_payment_order(order_id)


def create_plan(
    code: str,
    name: str,
    credits: int,
    period_days: int,
    price_vnd: int,
    *,
    active: bool = True,
    features_json: str | None = None,
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO plans (
                        code, name, credits, period_days, price_vnd, active, features_json, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (
                    code,
                    name,
                    credits,
                    period_days,
                    price_vnd,
                    1 if active else 0,
                    features_json,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    plan = get_plan(code)
    assert plan
    return plan


def billing_overview_stats(
    *,
    created_from: str | None = None,
    created_to: str | None = None,
) -> dict[str, Any]:
    now = _now()
    day = now[:10]
    month = now[:7]
    with _lock:
        conn = connect()
        try:
            trial_row = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COUNT(*) AS n FROM subscriptions
                            WHERE status = 'trial' AND ends_at > ?
                            """
                        ),
                        (now,),
                    ).fetchone()
                )
                or {}
            )
            active_row = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COUNT(*) AS n FROM subscriptions
                            WHERE status = 'active' AND ends_at > ?
                            """
                        ),
                        (now,),
                    ).fetchone()
                )
                or {}
            )
            pending_row = (
                _row(
                    conn.execute(
                        _sql("SELECT COUNT(*) AS n FROM payment_orders WHERE status = 'pending'")
                    ).fetchone()
                )
                or {}
            )
            used_row = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COALESCE(SUM(CASE WHEN delta < 0 THEN -delta ELSE 0 END), 0) AS n
                            FROM credit_ledger
                            WHERE reason = 'job_hold' AND created_at >= ?
                            """
                        ),
                        (day,),
                    ).fetchone()
                )
                or {}
            )
            paid_all = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COALESCE(SUM(amount_vnd), 0) AS s, COUNT(*) AS n
                            FROM payment_orders WHERE status = 'paid'
                            """
                        )
                    ).fetchone()
                )
                or {}
            )
            paid_today = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COALESCE(SUM(amount_vnd), 0) AS s, COUNT(*) AS n
                            FROM payment_orders
                            WHERE status = 'paid' AND paid_at >= ?
                            """
                        ),
                        (day,),
                    ).fetchone()
                )
                or {}
            )
            paid_month = (
                _row(
                    conn.execute(
                        _sql(
                            """
                            SELECT COALESCE(SUM(amount_vnd), 0) AS s, COUNT(*) AS n
                            FROM payment_orders
                            WHERE status = 'paid' AND paid_at >= ?
                            """
                        ),
                        (month,),
                    ).fetchone()
                )
                or {}
            )
            range_params: list[Any] = []
            range_where = "status = 'paid'"
            if created_from:
                range_where += " AND paid_at >= ?"
                range_params.append(created_from)
            if created_to:
                range_where += " AND paid_at <= ?"
                range_params.append(created_to)
            paid_range = (
                _row(
                    conn.execute(
                        _sql(
                            f"""
                            SELECT COALESCE(SUM(amount_vnd), 0) AS s, COUNT(*) AS n
                            FROM payment_orders WHERE {range_where}
                            """
                        ),
                        tuple(range_params),
                    ).fetchone()
                )
                or {}
            )
            top_plans = conn.execute(
                _sql(
                    """
                    SELECT plan_code, COUNT(*) AS n, COALESCE(SUM(amount_vnd), 0) AS revenue
                    FROM payment_orders WHERE status = 'paid'
                    GROUP BY plan_code ORDER BY revenue DESC LIMIT 10
                    """
                )
            ).fetchall()
        finally:
            conn.close()
    return {
        "trials_active": int(trial_row.get("n") or 0),
        "subscriptions_active": int(active_row.get("n") or 0),
        "orders_pending": int(pending_row.get("n") or 0),
        "credits_used_today": int(used_row.get("n") or 0),
        "paid_revenue_vnd": int(paid_all.get("s") or 0),
        "paid_orders": int(paid_all.get("n") or 0),
        "revenue_today_vnd": int(paid_today.get("s") or 0),
        "orders_paid_today": int(paid_today.get("n") or 0),
        "revenue_month_vnd": int(paid_month.get("s") or 0),
        "orders_paid_month": int(paid_month.get("n") or 0),
        "revenue_range_vnd": int(paid_range.get("s") or 0),
        "orders_paid_range": int(paid_range.get("n") or 0),
        "top_plans": [
            {
                "plan_code": (_row(r) or {}).get("plan_code"),
                "orders": int((_row(r) or {}).get("n") or 0),
                "revenue_vnd": int((_row(r) or {}).get("revenue") or 0),
            }
            for r in top_plans
        ],
    }


def add_admin_audit(
    audit_id: str,
    actor_id: str,
    action: str,
    *,
    target_type: str | None = None,
    target_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO admin_audit_log (
                        id, actor_id, action, target_type, target_id, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (
                    audit_id,
                    actor_id,
                    action,
                    target_type,
                    target_id,
                    json.dumps(detail) if detail is not None else None,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()


def list_admin_audit(limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
    cap = min(200, max(1, limit))
    off = max(0, offset)
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM admin_audit_log
                    ORDER BY created_at DESC LIMIT ? OFFSET ?
                    """
                ),
                (cap, off),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def enqueue_email(
    to_email: str,
    subject: str,
    body_text: str,
    *,
    kind: str,
    meta: dict[str, Any] | None = None,
) -> str:
    import secrets

    eid = secrets.token_hex(8)
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO email_outbox (
                        id, to_email, subject, body_text, kind, meta_json, status,
                        attempts, last_error, created_at, updated_at, sent_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 'pending', 0, NULL, ?, ?, NULL)
                    """
                ),
                (
                    eid,
                    to_email,
                    subject,
                    body_text,
                    kind,
                    json.dumps(meta) if meta else None,
                    now,
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    return eid


def list_pending_emails(limit: int = 20) -> list[dict[str, Any]]:
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM email_outbox
                    WHERE status IN ('pending', 'failed') AND attempts < 5
                    ORDER BY created_at ASC LIMIT ?
                    """
                ),
                (min(100, max(1, limit)),),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def mark_email_sent(email_id: str) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    UPDATE email_outbox SET status = 'sent', sent_at = ?, updated_at = ?,
                    attempts = attempts + 1 WHERE id = ?
                    """
                ),
                (now, now, email_id),
            )
            conn.commit()
        finally:
            conn.close()


def mark_email_failed(email_id: str, error: str) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    UPDATE email_outbox SET status = 'failed', last_error = ?, updated_at = ?,
                    attempts = attempts + 1 WHERE id = ?
                    """
                ),
                (error, now, email_id),
            )
            conn.commit()
        finally:
            conn.close()


def create_password_reset(reset_id: str, user_id: str, token_hash: str, expires_at: str) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO password_resets (id, user_id, token_hash, expires_at, used_at, created_at)
                    VALUES (?, ?, ?, ?, NULL, ?)
                    """
                ),
                (reset_id, user_id, token_hash, expires_at, now),
            )
            conn.commit()
        finally:
            conn.close()


def get_password_reset_by_hash(token_hash: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM password_resets WHERE token_hash = ? LIMIT 1"),
                (token_hash,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def mark_password_reset_used(reset_id: str) -> None:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql("UPDATE password_resets SET used_at = ? WHERE id = ?"),
                (now, reset_id),
            )
            conn.commit()
        finally:
            conn.close()


def get_user_by_google_sub(google_sub: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM users WHERE google_sub = ? LIMIT 1"),
                (google_sub,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def create_support_ticket(
    ticket_id: str,
    user_id: str,
    category: str,
    subject: str,
    first_message: str,
    message_id: str,
    author_role: str,
    priority: str = "normal",
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO support_tickets (
                        id, user_id, category, subject, status, priority, created_at, updated_at, closed_at
                    ) VALUES (?, ?, ?, ?, 'pending', ?, ?, ?, NULL)
                    """
                ),
                (ticket_id, user_id, category, subject, priority, now, now),
            )
            conn.execute(
                _sql(
                    """
                    INSERT INTO support_messages (
                        id, ticket_id, author_id, author_role, body, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """
                ),
                (message_id, ticket_id, user_id, author_role, first_message, now),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    ticket = get_support_ticket(ticket_id)
    assert ticket
    return ticket


def get_support_ticket(ticket_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM support_tickets WHERE id = ?"),
                (ticket_id,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def list_support_tickets(
    *,
    user_id: str | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if user_id:
        clauses.append("user_id = ?")
        params.append(user_id)
    if status:
        clauses.append("status = ?")
        params.append(status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.extend([min(200, max(1, limit)), max(0, offset)])
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    f"""
                    SELECT * FROM support_tickets
                    {where}
                    ORDER BY updated_at DESC LIMIT ? OFFSET ?
                    """
                ),
                tuple(params),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def list_support_messages(ticket_id: str) -> list[dict[str, Any]]:
    with _lock:
        conn = connect()
        try:
            rows = conn.execute(
                _sql(
                    """
                    SELECT * FROM support_messages WHERE ticket_id = ?
                    ORDER BY created_at ASC
                    """
                ),
                (ticket_id,),
            ).fetchall()
            return [item for item in (_row(row) for row in rows) if item]
        finally:
            conn.close()


def add_support_message(
    message_id: str,
    ticket_id: str,
    author_id: str,
    author_role: str,
    body: str,
    image_rel: str | None = None,
) -> dict[str, Any]:
    now = _now()
    with _lock:
        conn = connect()
        try:
            conn.execute(
                _sql(
                    """
                    INSERT INTO support_messages (
                        id, ticket_id, author_id, author_role, body, created_at, image_rel
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """
                ),
                (message_id, ticket_id, author_id, author_role, body, now, image_rel),
            )
            conn.execute(
                _sql("UPDATE support_tickets SET updated_at = ? WHERE id = ?"),
                (now, ticket_id),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    msgs = list_support_messages(ticket_id)
    return msgs[-1]


def update_support_ticket(ticket_id: str, **fields: Any) -> dict[str, Any] | None:
    if not fields:
        return get_support_ticket(ticket_id)
    fields["updated_at"] = _now()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [ticket_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE support_tickets SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()
    return get_support_ticket(ticket_id)


def get_support_message(message_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = connect()
        try:
            row = conn.execute(
                _sql("SELECT * FROM support_messages WHERE id = ?"),
                (message_id,),
            ).fetchone()
            return _row(row)
        finally:
            conn.close()


def update_support_message(message_id: str, **fields: Any) -> dict[str, Any] | None:
    if not fields:
        return get_support_message(message_id)
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [message_id]
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql(f"UPDATE support_messages SET {assignments} WHERE id = ?"), values)
            conn.commit()
        finally:
            conn.close()
    return get_support_message(message_id)


def delete_support_ticket(ticket_id: str) -> None:
    with _lock:
        conn = connect()
        try:
            conn.execute(_sql("DELETE FROM support_messages WHERE ticket_id = ?"), (ticket_id,))
            conn.execute(_sql("DELETE FROM support_tickets WHERE id = ?"), (ticket_id,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
