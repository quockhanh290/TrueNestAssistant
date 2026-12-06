"""LANDING4 (Khanh 05/12/2026): the numbers the public landing (truenest.vn) shows, read from the admin settings.

One place decides what leaves the server for the landing: numbers and the launch phase only, never a group id, a
token or a payment account. The Cloudflare Pages Function of landing/ reads this through GET /api/public/landing and
writes the numbers into the page before it reaches the visitor.

The Terms page (landing/src/pages/TrueNest-dieu-khoan.html) stays fixed. TERMS_PRINTED is what it prints;
tests/test_landing4.py checks the two agree, and the admin page warns when a setting differs from it.
"""
from db import settings

# Launch phase (setting LAUNCH_PHASE, Khanh 06/12): 1 = trial with agents, 2 = trial with renters, 3 = open.
PHASES = {1: "broker_trial", 2: "renter_trial", 3: "open"}

# Setting key -> the value the Terms page prints. Keep in step with landing/src/pages/TrueNest-dieu-khoan.html
# (elements marked data-terms="<key>"); tests/test_landing4.py fails when they drift.
TERMS_PRINTED = {
    "PREMIUM_PRICE_VND": 149_000,
    "TRUENEST_FEE_RATE": 0.30,
    "TRUENEST_FEE_WINDOW_DAYS": 90,
    "DEBT_GRACE_DAYS": 7,
    "LISTING_RATE_FREE_PER_HOUR": 10,
    "LISTING_RATE_PREMIUM_PER_HOUR": 30,
    "PHOTO_DAILY_CAP": 500,
    "SEND_MAX_LISTINGS": 5,
    "BROADCAST_DAILY_LIMIT": 3,
    "BROADCAST_WEEKLY_LIMIT": 10,
    "BROADCAST_COOLDOWN_HOURS": 6,
}

# The four money numbers: editing one in the admin page asks first when it moves away from the Terms (Khanh 05/12).
TERMS_MONEY_KEYS = ("PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE", "TRUENEST_FEE_WINDOW_DAYS", "DEBT_GRACE_DAYS")

# Public field -> setting key. Integers except the fee, which leaves as a percent (0.30 -> 30).
_INT_FIELDS = (
    ("premium_price_vnd", "PREMIUM_PRICE_VND"),
    ("trial_days", "PERSONAL_TRIAL_DAYS"),
    ("fee_window_days", "TRUENEST_FEE_WINDOW_DAYS"),
    ("debt_grace_days", "DEBT_GRACE_DAYS"),
    ("listing_rate_free_per_hour", "LISTING_RATE_FREE_PER_HOUR"),
    ("listing_rate_premium_per_hour", "LISTING_RATE_PREMIUM_PER_HOUR"),
    ("photo_daily_cap", "PHOTO_DAILY_CAP"),
    ("send_max_listings", "SEND_MAX_LISTINGS"),
    ("broadcast_daily_limit", "BROADCAST_DAILY_LIMIT"),
    ("broadcast_weekly_limit", "BROADCAST_WEEKLY_LIMIT"),
    ("broadcast_cooldown_hours", "BROADCAST_COOLDOWN_HOURS"),
)


def phase(path=None):
    """The launch phase as a word; an out-of-range stored value reads as the first phase."""
    try:
        code = int(settings.get("LAUNCH_PHASE", path))
    except (TypeError, ValueError):
        code = 1
    return PHASES.get(code, PHASES[1])


def fee_waived(path=None):
    """The landing says «not charged during the pilot» when the fee is off or the trial mode is on (Khanh 05/12)."""
    return (not bool(settings.get("TRUENEST_FEE_ENABLED", path))) or bool(settings.get("PILOT_MODE", path))


def public_numbers(path=None):
    """Every number of the landing + the phase + whether the referral fee is waived. Nothing secret."""
    out = {"phase": phase(path), "fee_waived": fee_waived(path),
           "fee_rate_pct": round(float(settings.get("TRUENEST_FEE_RATE", path)) * 100, 2)}
    for field, key in _INT_FIELDS:
        out[field] = int(settings.get(key, path))
    return out


def _same(a, b):
    return abs(float(a) - float(b)) < 1e-9


def terms_check(path=None):
    """For the admin page: the Terms values, and the keys whose setting differs from them (in TERMS_PRINTED order)."""
    mismatch = [key for key, printed in TERMS_PRINTED.items() if not _same(settings.get(key, path), printed)]
    return {"printed": dict(TERMS_PRINTED), "money_keys": list(TERMS_MONEY_KEYS), "mismatch": mismatch}
