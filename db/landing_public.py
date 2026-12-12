"""LANDING4 (Khanh 05/12/2026): the numbers the public landing (truenest.vn) shows, read from the admin settings.

One place decides what leaves the server for the landing: numbers and the launch phase only, never a group id, a
token or a payment account. The Cloudflare Pages Function of landing/ reads this through GET /api/public/landing and
writes the numbers into the page before it reaches the visitor.

TERMSYNC 08/12 (Khanh): the Terms page no longer prints fixed money numbers. The Pages Function writes the four
(Premium price, fee rate, fee period, payment deadline) from the numbers in force, like every other landing number;
a new value waits 7 days (db.terms_sync) and the page shows it as a «Thay đổi từ dd/mm» block meanwhile.
TERMS_PRINTED stays only as the numbers printed at build time (landing/src/numbers.json).

LIMITS-LIVE 09/12 (Khanh): «Điều khoản tự theo, áp ngay» for the eight limits too (TERMS8 added the source-agent cap) (listing rate free/Premium per hour,
daily photo cap, homes per send, the three broadcast limits): the Terms page, like every other landing page, prints the
number in force (<!--n:field--> comments, rewritten by the Pages Function) the moment the admin saves it: no 7-day wait,
no agent re-consent, nothing in db.terms_sync. Only TERMS_MONEY_KEYS (the four money numbers) keep the 7-day wait.
"""
from db import settings

# Launch phase (setting LAUNCH_PHASE, Khanh 06/12): 1 = trial with agents, 2 = trial with renters, 3 = open.
PHASES = {1: "broker_trial", 2: "renter_trial", 3: "open"}

# Setting key -> the value the Terms page prints. Keep in step with landing/src/pages/TrueNest-dieu-khoan.html
# (elements marked data-terms="<key>"); tests/test_landing4.py fails when they drift.
TERMS_PRINTED = {
    "PREMIUM_PRICE_VND": 149_000,
    "TRUENEST_FEE_RATE": 0.25,
    "TRUENEST_FEE_WINDOW_DAYS": 90,
    "DEBT_GRACE_DAYS": 7,
    "LISTING_RATE_FREE_PER_HOUR": 10,
    "LISTING_RATE_PREMIUM_PER_HOUR": 30,
    "PHOTO_DAILY_CAP": 500,
    "SEND_MAX_LISTINGS": 5,
    "BROADCAST_DAILY_LIMIT": 3,
    "BROADCAST_WEEKLY_LIMIT": 10,
    "BROADCAST_COOLDOWN_HOURS": 6,
    "SHARE_START_DAILY_CAP": 20,
}

# The four money numbers: editing one in the admin page asks first when it moves away from the Terms (Khanh 05/12).
TERMS_MONEY_KEYS = ("PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE", "TRUENEST_FEE_WINDOW_DAYS", "DEBT_GRACE_DAYS",
                    # FEERENT 5: the rent-basis switch and its numbers wait 7 days too (terms_sync.KEYS)
                    "TRUENEST_FEE_ON_RENT", "TRUENEST_FEE_FLOOR_VND", "TRUENEST_FEE_CAP_VND",
                    "TRUENEST_FEE_SHORT_LEASE_MONTHS", "TRUENEST_FEE_ROUND_VND", "TRUENEST_FEE_MAX_SHARE")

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
    ("source_daily_cap", "SHARE_START_DAILY_CAP"),     # TERMS8: Điều 8.5
    ("avail_priority_days", "AVAIL_PRIORITY_DAYS"),    # UI độ tươi 11/12: Hỏi đáp hd.066 đọc số này
    ("avail_warn_days", "AVAIL_WARN_DAYS"),
    ("avail_hide_days", "AVAIL_HIDE_DAYS"),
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
    # FEERENT 5: the landing's fee sentence follows the admin switch «Tính phí theo tiền nhà» and its numbers
    out.update({"fee_on_rent": bool(settings.get("TRUENEST_FEE_ON_RENT", path)),
                "fee_floor_vnd": int(settings.get("TRUENEST_FEE_FLOOR_VND", path)),
                "fee_cap_vnd": int(settings.get("TRUENEST_FEE_CAP_VND", path)),
                "fee_max_share_pct": round(float(settings.get("TRUENEST_FEE_MAX_SHARE", path)) * 100, 2),
                "fee_short_months": int(settings.get("TRUENEST_FEE_SHORT_LEASE_MONTHS", path))})
    out.update(terms_texts(path))
    return out


def terms_texts(path=None):
    """TERMSYNC 08/12: the date the Terms in force apply from, and the waiting change (empty strings when none), as
    ready-made text for the landing's Terms page. The numbers themselves are the settings in force (public_numbers)."""
    from . import broker_terms, terms_sync, vntime
    at = terms_sync.now()
    row = broker_terms.current_version_row(path, at)
    pend = terms_sync.pending(path, at)
    return {"terms_effective_date": vntime.fmt(broker_terms.version_effective_at(row)),
            "terms_pending_date": vntime.fmt(pend["effective_at"], "%d/%m") if pend else "",
            "terms_pending_changes": terms_sync.changes_text(pend["changes"], on_rent=_pend_on_rent(pend)) if pend else "",
            "terms_pending_changes_en": terms_sync.changes_text(pend["changes"], "en", on_rent=_pend_on_rent(pend))
            if pend else ""}


def _pend_on_rent(pend):
    """The waiting version's own switch (its values), so the label matches the Terms it describes."""
    return bool((pend.get("values") or {}).get("TRUENEST_FEE_ON_RENT"))
