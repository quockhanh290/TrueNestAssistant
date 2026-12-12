"""Configuration for TrueNest Assistant bot."""
import os

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
BOT_NAME = "Daisy"
# Bot username (without @) for t.me deep links, e.g. referral invites.
# Khanh: set BOT_USERNAME env once the BotFather bot is created.
BOT_USERNAME = os.getenv("BOT_USERNAME", "")
BOT_FULL_NAME = "Daisy - Trợ lý TrueNest"

DB_PATH = os.environ.get("BOT_DB_PATH", "broker_bot.db")
USD_TO_VND = 26_000

# C1a event log; this emergency switch does not change legacy intake routing.
INTAKE_EVENTS = os.getenv("INTAKE_EVENTS", "1") == "1"

# Policies (Khanh to confirm)
MIN_PHOTOS = 3
# Rate limits per tier: listings per hour
RATE_LIMITS_PER_HOUR = {
    "free": 10,
    "premium": 30,
}
# Backward compat
RATE_LIMIT_PER_HOUR = 5
QUALIFY_APPROVED_COUNT = 3
NUDGE_DAYS = 7
MAX_MISSING_QUESTIONS = 2

# Critical fields — bot asks if missing (max 2)
CRITICAL_FIELDS = ("price_vnd", "primary_phone", "district", "photos", "bedrooms", "bathrooms", "property_type", "furnishing", "available_from", "min_lease_months", "deposit_months", "pet_policy")

# Response delay to feel natural (seconds) — kept short; the longer
# "writing" pause lives only in the FB-post generator.
REPLY_DELAY_MIN = 0
REPLY_DELAY_MAX = 0

# Private broker group for cross-broker matching broadcasts.
# Set to the group's chat id (e.g. -1001234567890). Empty = feature disabled.
BROKER_GROUP_ID = os.getenv("BROKER_GROUP_ID", "")
BOARD_CHANNEL_ID = os.getenv("BOARD_CHANNEL_ID", "")

# Anti-spam for cross-broker broadcasts.
BROADCAST_DAILY_LIMIT = int(os.getenv("BROADCAST_DAILY_LIMIT", "3"))      # max broadcasts/broker/day
BROADCAST_WEEKLY_LIMIT = int(os.getenv("BROADCAST_WEEKLY_LIMIT", "10"))   # max broadcasts/broker/week
BROADCAST_COOLDOWN_HOURS = int(os.getenv("BROADCAST_COOLDOWN_HOURS", "6")) # min hours between broadcasts

# Premium tiers
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))  # Khanh's Telegram user id


def is_admin(uid) -> bool:
    """The single application-wide administrator identity check."""
    return (isinstance(uid, int) and not isinstance(uid, bool)
            and ADMIN_TELEGRAM_ID > 0 and uid == ADMIN_TELEGRAM_ID)


def _unlimited_telegram_ids():
    """Configured owner test accounts; malformed optional entries are ignored."""
    ids = {ADMIN_TELEGRAM_ID} if ADMIN_TELEGRAM_ID > 0 else set()
    for raw in os.getenv("UNLIMITED_TELEGRAM_IDS", "").split(","):
        value = raw.strip()
        if value.isdigit() and int(value) > 0:
            ids.add(int(value))
    return frozenset(ids)


UNLIMITED_TELEGRAM_IDS = _unlimited_telegram_ids()


def _secretary_test_ids():
    """Accounts allowed into the internal secretary trial."""
    raw = os.getenv("SECRETARY_TEST_IDS")
    if not raw:
        return UNLIMITED_TELEGRAM_IDS
    return frozenset(int(value) for item in raw.split(",")
                     if (value := item.strip()).isdigit() and int(value) > 0)


SECRETARY_TEST_IDS = _secretary_test_ids()

# Payment info for premium upgrades (shown in /premium)
PAYMENT_BANK = os.getenv("PAYMENT_BANK", "")
PAYMENT_MOMO = os.getenv("PAYMENT_MOMO", "")

# Old platform fee, kept only as the fallback rate in db/deals._audit (both callers pass fee_rate).
# Default equals settings TRUENEST_FEE_RATE (25% of one month of rent, Khanh 12/12); tests/test_fee_rate_parity.py locks
# them equal.
PLATFORM_FEE_RATE = float(os.getenv("PLATFORM_FEE_RATE", "0.25"))

# Claude translation for saved posts and public listing descriptions.
# When a broker edits the Vietnamese post, other language versions are
# auto-translated.
TRANSLATION_ENABLED = os.getenv("TRANSLATION_ENABLED", "1") == "1"

# Telegram WebApp for listing management. Telegram requires HTTPS for the
# public URL; localhost is fine for local dev/testing.
WEBAPP_URL = os.getenv("WEBAPP_URL", "http://localhost:8080")
WEBAPP_PORT = int(os.getenv("WEBAPP_PORT", "8080"))
# Tien to giao dien mini app cho MOI GIOI: "v2" (mac dinh) hoac "v3"; gia tri khac -> "v2".
WEBAPP_UI = os.getenv("WEBAPP_UI", "v2").strip().lower()
if WEBAPP_UI not in ("v2", "v3"):
    WEBAPP_UI = "v2"
