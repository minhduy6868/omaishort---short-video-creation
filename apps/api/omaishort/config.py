from __future__ import annotations

from pathlib import Path
import os

from dotenv import load_dotenv

_raw_root = os.environ.get("OMAISHORT_ROOT", "").strip()
ROOT = Path(_raw_root).resolve() if _raw_root else Path(__file__).resolve().parents[3]
_raw_env = os.environ.get("OMAISHORT_ENV_FILE", "").strip()
load_dotenv(Path(_raw_env) if _raw_env else (ROOT / ".env"))


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_bool(name: str, default: bool = True) -> bool:
    raw = _env(name, "1" if default else "0").lower()
    if not raw:
        return default
    return raw not in ("0", "false", "no", "off")


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)) or default)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)) or default)
    except ValueError:
        return default


OPENAI_API_KEY = _env("OPENAI_API_KEY")
OPENAI_BASE_URL = _env("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
OPENAI_MODEL = _env("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_IMAGE_MODEL = _env("OPENAI_IMAGE_MODEL", "dall-e-3")
CHATGPT_WEB_ENABLED = _env_bool("CHATGPT_WEB_ENABLED", True)
CHATGPT_WEB_HEADED = _env_bool("CHATGPT_WEB_HEADED", False)
CHATGPT_WEB_MODEL = _env("CHATGPT_WEB_MODEL")
CHATGPT_WEB_TIMEOUT_MIN = _env_int("CHATGPT_WEB_TIMEOUT_MIN", 8)
GEMINI_API_KEY = _env("GEMINI_API_KEY") or _env("GOOGLE_API_KEY")
GEMINI_IMAGE_MODEL = _env("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image") or "gemini-2.5-flash-image"
GEMINI_VISION_MODEL = _env("GEMINI_VISION_MODEL", "gemini-2.0-flash") or "gemini-2.0-flash"
REA_VLM_BASE_URL = _env("REA_VLM_BASE_URL").rstrip("/")
REA_VLM_API_KEY = _env("REA_VLM_API_KEY")
REA_VLM_MODEL = _env("REA_VLM_MODEL", "gpt-4o-mini") or "gpt-4o-mini"
XAI_API_KEY = _env("XAI_API_KEY") or _env("GROK_API_KEY")
XAI_URL = _env("XAI_URL", "https://api.x.ai/v1").rstrip("/")
XAI_IMAGE_MODEL = _env("XAI_IMAGE_MODEL", "grok-imagine-image") or "grok-imagine-image"
XAI_VIDEO_ENABLED = _env_bool("XAI_VIDEO_ENABLED", True)
XAI_VIDEO_MODEL = _env("XAI_VIDEO_MODEL", "grok-imagine-video-1.5") or "grok-imagine-video-1.5"
XAI_VIDEO_RESOLUTION = _env("XAI_VIDEO_RESOLUTION", "720p") or "720p"
GROK_WEB_ENABLED = _env_bool("GROK_WEB_ENABLED", True)
GROK_WEB_HEADED = _env_bool("GROK_WEB_HEADED", False)
HUB_HEADLESS = _env_bool("HUB_HEADLESS", False)
GROK_WEB_VIDEO_ENABLED = _env_bool("GROK_WEB_VIDEO_ENABLED", True)
GROK_WEB_TIMEOUT_MIN = _env_int("GROK_WEB_TIMEOUT_MIN", 12)
MUSE_WEB_ENABLED = _env_bool("MUSE_WEB_ENABLED", True)
MUSE_WEB_HEADED = _env_bool("MUSE_WEB_HEADED", False)
MUSE_WEB_VIDEO_ENABLED = _env_bool("MUSE_WEB_VIDEO_ENABLED", True)
MUSE_WEB_TIMEOUT_MIN = _env_int("MUSE_WEB_TIMEOUT_MIN", 12)
COMFYUI_URL = _env("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
POLLINATIONS_ENABLED = _env_bool("POLLINATIONS_ENABLED", True)
POLLINATIONS_URL = _env("POLLINATIONS_URL", "https://image.pollinations.ai").rstrip("/")
POLLINATIONS_MODEL = _env("POLLINATIONS_MODEL", "turbo") or "turbo"
POLLINATIONS_KEY = _env("POLLINATIONS_KEY")
POLLINATIONS_VIDEO_ENABLED = _env_bool("POLLINATIONS_VIDEO_ENABLED", True)
POLLINATIONS_VIDEO_URL = _env("POLLINATIONS_VIDEO_URL", "https://gen.pollinations.ai").rstrip("/")
POLLINATIONS_VIDEO_MODEL = _env("POLLINATIONS_VIDEO_MODEL", "wan-fast") or "wan-fast"
WAVESPEED_API_KEY = _env("WAVESPEED_API_KEY")
WAVESPEED_ENABLED = _env_bool("WAVESPEED_ENABLED", True)
WAVESPEED_URL = _env("WAVESPEED_URL", "https://api.wavespeed.ai/api/v3").rstrip("/")
WAVESPEED_MODEL = _env("WAVESPEED_MODEL", "wavespeed-ai/wan-2.2/i2v-480p-ultra-fast") or (
    "wavespeed-ai/wan-2.2/i2v-480p-ultra-fast"
)
HF_I2V_ENABLED = _env_bool("HF_I2V_ENABLED", True)
HF_I2V_SPACE_URL = _env("HF_I2V_SPACE_URL", "https://lightricks-ltx-video-distilled.hf.space").rstrip("/")
HF_I2V_WAN_URL = _env("HF_I2V_WAN_URL", "https://multimodalart-wan2-1-fast.hf.space").rstrip("/")
HF_TOKEN = _env("HF_TOKEN") or _env("HUGGINGFACE_HUB_TOKEN")
ELEVENLABS_API_KEY = _env("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = _env("ELEVENLABS_VOICE_ID")
WHISPER_MODEL = _env("WHISPER_MODEL", "tiny")
API_HOST = _env("API_HOST", "127.0.0.1")
API_PORT = int(_env("API_PORT", "8765") or "8765")
PORTABLE_MODE = _env_bool("OMAISHORT_PORTABLE", False)
SERVE_WEB_DIST = _env_bool("SERVE_WEB_DIST", False)
WEB_PORTAL_ONLY = _env_bool("WEB_PORTAL_ONLY", False)
AUTH_SECRET = _env("AUTH_SECRET")
AUTH_SIGNUP = _env_bool("AUTH_SIGNUP", True)
AUTH_COOKIE_SECURE = _env_bool("AUTH_COOKIE_SECURE", False)
AUTH_COOKIE_SAMESITE = _env("AUTH_COOKIE_SAMESITE", "lax").lower()
if AUTH_COOKIE_SAMESITE not in ("lax", "strict", "none"):
    AUTH_COOKIE_SAMESITE = "lax"
AUTH_ACCESS_TTL_SEC = _env_int("AUTH_ACCESS_TTL_SEC", 900)
AUTH_REFRESH_TTL_SEC = _env_int("AUTH_REFRESH_TTL_SEC", 14 * 24 * 3600)
CORS_ORIGINS = _env("CORS_ORIGINS")
DATABASE_URL = _env("DATABASE_URL")
D1_WORKER_URL = _env("D1_WORKER_URL")
D1_WORKER_KEY = _env("D1_WORKER_KEY")
CLOUD_API_URL = _env("CLOUD_API_URL").rstrip("/")
_raw_data = _env("DATA_DIR")
DATA_DIR = Path(_raw_data) if _raw_data else (ROOT / "data")
if not DATA_DIR.is_absolute():
    DATA_DIR = (ROOT / DATA_DIR).resolve()
PROMPTS_DIR = ROOT / "prompts"
ASSETS_DIR = ROOT / "assets"
SAMPLES_DIR = ROOT / "samples"

# Billing / bank transfer (P0). Prefer settings table; env is fallback seed.
# Default MB Bank receive account (ops can override in Admin or .env).
BILLING_BANK_NAME = _env("BILLING_BANK_NAME", "MB Bank")
BILLING_BANK_ACCOUNT = _env("BILLING_BANK_ACCOUNT", "0398389726")
BILLING_BANK_HOLDER = _env("BILLING_BANK_HOLDER", "BUI THI LE THAM")
BILLING_BANK_BIN = _env("BILLING_BANK_BIN", "970422")  # MB NAPAS BIN
BILLING_ORDER_TTL_HOURS = _env_int("BILLING_ORDER_TTL_HOURS", 48)
# If > 0, pending orders expire after this many minutes (countdown in Studio).
BILLING_ORDER_TTL_MINUTES = _env_int("BILLING_ORDER_TTL_MINUTES", 30)
# Manual international rails (display only; admin still marks paid).
BILLING_PAYPAL_EMAIL = _env("BILLING_PAYPAL_EMAIL", "caongao999@gmail.com")
BILLING_USDT_BEP20 = _env(
    "BILLING_USDT_BEP20",
    "0x5707a31EB17B995911e0D058E3ee144812Bb303e",
)
# Convert plan VND → USD/USDT shown on PayPal & BEP20 QR (admin can override later).
BILLING_VND_PER_USD = _env_float("BILLING_VND_PER_USD", 25000.0)
# USDT contract on BSC (BEP20).
BILLING_USDT_BSC_CONTRACT = _env(
    "BILLING_USDT_BSC_CONTRACT",
    "0x55d398326f99059fF775485246999027B3197955",
)
REFERRAL_INVITER_CREDITS = _env_int("REFERRAL_INVITER_CREDITS", 2)
REFERRAL_INVITEE_CREDITS = _env_int("REFERRAL_INVITEE_CREDITS", 1)
REFERRAL_MAX_PER_USER = _env_int("REFERRAL_MAX_PER_USER", 50)

# SePay webhook (P1). Empty = integration idle; manual admin paid still works.
SEPAY_WEBHOOK_SECRET = _env("SEPAY_WEBHOOK_SECRET")
SEPAY_API_KEY = _env("SEPAY_API_KEY")  # Authorization: Apikey … when HMAC not used
SEPAY_ENABLED = _env_bool("SEPAY_ENABLED", False)
SEPAY_TEST_MODE = _env_bool("SEPAY_TEST_MODE", True)

# Google OIDC for Studio users (P2) — not provider hubs.
GOOGLE_CLIENT_ID = _env("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = _env("GOOGLE_CLIENT_SECRET")
GOOGLE_REDIRECT_URI = _env("GOOGLE_REDIRECT_URI")  # e.g. http://127.0.0.1:8765/auth/google/callback
PUBLIC_WEB_ORIGIN = _env("PUBLIC_WEB_ORIGIN", "http://127.0.0.1:5173").rstrip("/")

# Transactional email (P2)
SMTP_HOST = _env("SMTP_HOST")
SMTP_PORT = _env_int("SMTP_PORT", 587)
SMTP_USER = _env("SMTP_USER")
SMTP_PASSWORD = _env("SMTP_PASSWORD")
SMTP_FROM = _env("SMTP_FROM")  # "Omaishort <noreply@example.com>"
SMTP_USE_TLS = _env_bool("SMTP_USE_TLS", True)
EMAIL_ENABLED = _env_bool("EMAIL_ENABLED", False)

# Support / contact (P3) — public links only; do not invent Zalo URLs.
SUPPORT_EMAIL = _env("SUPPORT_EMAIL", "thambtl.23it@vku.udn.vn")
SUPPORT_ZALO_URL = _env("SUPPORT_ZALO_URL", "https://zalo.me/84398389726")

DATA_DIR.mkdir(parents=True, exist_ok=True)


def cors_origins_list() -> list[str]:
    """Build allowed CORS origins for local Vite dev + PUBLIC_WEB_ORIGIN + CORS_ORIGINS (EC2/Pages)."""
    origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    candidates = [PUBLIC_WEB_ORIGIN]
    raw_extra = os.environ.get("CORS_ORIGINS", "").strip() or CORS_ORIGINS
    if raw_extra:
        candidates.extend(raw_extra.split(","))
    for item in candidates:
        clean = item.strip().rstrip("/")
        if clean and clean not in origins:
            origins.append(clean)
    return origins


def default_subtitle_style():
    from omaishort_schema.models import SubtitleStyle

    return SubtitleStyle(
        font=_env("SUBTITLE_FONT", "Arial") or "Arial",
        font_size=min(120, max(24, _env_int("SUBTITLE_SIZE", 64))),
        primary_hex=_env("SUBTITLE_PRIMARY", "#FFFFFF") or "#FFFFFF",
        highlight_hex=_env("SUBTITLE_HIGHLIGHT", "#FFE000") or "#FFE000",
        outline_hex=_env("SUBTITLE_OUTLINE", "#101010") or "#101010",
        outline=min(12, max(0, _env_int("SUBTITLE_OUTLINE_W", 5))),
        margin_v=min(400, max(20, _env_int("SUBTITLE_MARGIN_V", 120))),
    )


def default_mix_settings():
    from omaishort_schema.models import MixSettings

    return MixSettings(
        bgm_enabled=_env_bool("BGM_ENABLED", True),
        bgm_volume=min(1.0, max(0.0, _env_float("BGM_VOLUME", 0.14))),
        duck=_env_bool("BGM_DUCK", True),
        logo_enabled=_env_bool("LOGO_ENABLED", False),
    )
