"""DEAL30: where a deal's renter came from, and the fee terms frozen on the deal (domain layer, R24).

One function decides the source (truenest_link) and one the terms (fee_terms); every deal writer goes through
db.deals.create_deal, which calls fee_terms. Switch, rate, window and payment text are read at call time through
db.settings.get (DB > env > default).
"""
from contextlib import closing
import sqlite3

from .core import connect, _now
from . import settings


def window_seconds(path=None):
    try:
        days = int(settings.get("TRUENEST_FEE_WINDOW_DAYS", path))
    except (TypeError, ValueError):
        days = 90
    return max(1, days) * 86400


# FEEWINDOW 07/12 (Khanh): the window counts from the FIRST introduction of the renter-broker pair (Điều khoản: «Ngày
# giới thiệu là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách»). A renter who comes back with a new request
# to the same broker is a re-introduction: it does not move the window. SQL expression on an intent `i` joined to its
# request `r`: the earliest release of any intent of the same renter (renter_telegram_id) with the same broker.
FIRST_RELEASE_SQL = (
    "COALESCE((SELECT MIN(i2.contact_released_at) FROM renter_contact_intents i2"
    " JOIN renter_requests r2 ON r2.id = i2.request_id"
    " WHERE i2.broker_id = i.broker_id AND r2.renter_telegram_id = r.renter_telegram_id"
    " AND i2.contact_released_at IS NOT NULL), i.contact_released_at)")


def released_intents(broker_id, path=None, now=None):
    """The broker's released TrueNest contacts whose FIRST introduction (FIRST_RELEASE_SQL) is inside the attribution
    window, newest first. first_released_at = that first introduction."""
    since = (now if now is not None else _now()) - window_seconds(path)
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT i.request_id, i.viewing_id, i.client_id, i.contact_released_at, r.name AS renter_name,"
                " " + FIRST_RELEASE_SQL + " AS first_released_at"
                " FROM renter_contact_intents i LEFT JOIN renter_requests r ON r.id = i.request_id"
                " WHERE i.broker_id = ? AND i.contact_released_at IS NOT NULL AND " + FIRST_RELEASE_SQL + " >= ?"
                " ORDER BY i.contact_released_at DESC", (broker_id, since)).fetchall()
            return [dict(r) for r in rows]
    except sqlite3.OperationalError:
        return []


def _closed_for(conn, viewing_id, listing_id):
    if not viewing_id or not listing_id:
        return False
    try:
        return conn.execute("SELECT 1 FROM deal_outcomes WHERE viewing_id = ? AND listing_id = ?"
                            " AND outcome = 'closed'", (viewing_id, listing_id)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


def truenest_link(broker_id, client_id=None, listing_id=None, path=None):
    """None, or {"request_id", "viewing_id", "renter_name", "client_id"} when the deal's renter came from TrueNest:
    the deal is on the card renter_schedule.confirm made, or the broker reported "closed" for this home on that
    renter's viewing, and the contact was released inside the window."""
    intents = released_intents(broker_id, path)
    if not intents:
        return None
    with closing(connect(path)) as conn:
        for it in intents:
            if (client_id and it["client_id"] == client_id) or _closed_for(conn, it["viewing_id"], listing_id):
                return {"request_id": it["request_id"], "viewing_id": it["viewing_id"],
                        "renter_name": it["renter_name"], "client_id": it["client_id"]}
    return None


def fee_reason_now(path=None):
    """SMALLFIX 3: why a TrueNest deal recorded now would (not) owe a fee: "pilot" (trial mode), "switch_off" (fee
    switch off) or "charged". The one place both fee_terms and fee_charging_now read the two checks."""
    from . import gate
    if gate.pilot_mode_status(path).get("enabled"):
        return "pilot"
    return "charged" if settings.get("TRUENEST_FEE_ENABLED", path) else "switch_off"


def fee_charging_now(path=None):
    """COMMREC 29/11: a TrueNest deal recorded now would owe a fee (trial mode off AND the fee switch on).
    For texts that promise a fee before the deal exists."""
    return fee_reason_now(path) == "charged"


def fee_enforced(path=None):
    """Whether overdue-fee reminders and restrictions are currently enforced."""
    return bool(settings.get("TRUENEST_FEE_ENABLED", path))


def fee_started_at(path=None):
    """The newest audit timestamp that turned fee charging on, while the switch is on."""
    if not fee_enforced(path):
        return None
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT at FROM settings_audit WHERE key='TRUENEST_FEE_ENABLED' AND new_value='true' "
                "ORDER BY id DESC LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return None
    return float(row[0]) if row else None


def shadow_fee_vnd(commission_vnd, path=None):
    """COMMREC 29/11 (Khanh): the fee a trial-mode TrueNest deal would have owed (TRUENEST_FEE_RATE x commission).
    Stored as fee_shadow_vnd for the admin page only: never in fee_vnd, never in a reminder or a broker screen."""
    if (commission_vnd or 0) <= 0:
        return 0
    return round(int(commission_vnd) * float(settings.get("TRUENEST_FEE_RATE", path)))


def pilot_fee_shadow(path=None, since=None):
    """Admin stats: trial-mode TrueNest deals and the sum of the fee they would have owed.
    since (unix time, optional): only deals closed from then on, the same window /metrics uses."""
    with closing(connect(path)) as conn:
        try:
            r = conn.execute(
                "SELECT COUNT(*) n, COALESCE(SUM(fee_shadow_vnd), 0) total FROM deals"
                " WHERE fee_reason = 'pilot' AND source = 'truenest' AND fee_shadow_vnd > 0"
                + (" AND closed_at >= ?" if since is not None else ""),
                (since,) if since is not None else ()).fetchone()
        except sqlite3.OperationalError:
            return {"deals": 0, "total_vnd": 0}
    return {"deals": int(r[0] or 0), "total_vnd": int(r[1] or 0)}


# FEERENT 11/12: product switch. "commission" = fee is a share of the commission (as before); "rent" = a share of one
# month of rent (docs/design/feerent-spec-2026-12-11.md). FEERENT 4: the switch is the admin setting TRUENEST_FEE_ON_RENT.
FEE_MAX_SHARE = 0.25        # default of TRUENEST_FEE_MAX_SHARE: never more than 25% of one month of rent
_ROUND_TO = 100_000         # default of TRUENEST_FEE_ROUND_VND
SHORT_LEASE_MONTHS = 6      # default of TRUENEST_FEE_SHORT_LEASE_MONTHS
# FEEMONTH 13/12 (Khanh «Làm luôn đi», hoa hồng thị trường chia theo tháng: hợp đồng 12 tháng = 1 tháng tiền nhà; Khanh
# «Hđồng 12 tháng trở lên thì tính đúng số tháng thực tế»): a new "rent" deal pays rate x rent x months / FULL_LEASE_MONTHS,
# the real months (24 months = twice the 12-month fee), blank = FULL_LEASE_MONTHS; no floor, no half fee. Frozen on the
# deal as fee_full_months; a deal with fee_full_months NULL keeps the old rule.
FULL_LEASE_MONTHS = 12
# NOCOMM 13/12 Q3 (Khanh «Có hỏi đi»): a TrueNest deal on a home with no listed price. Under RENT_REQUIRED_REASONS (a
# real charge) the monthly rent is REQUIRED (bot asks, «bỏ qua» saves nothing, mini app/API refuse without it). Under
# RENT_ASKED_REASONS (free trial, shadow fee) the bot asks it too (terms["ask_rent"]) but «bỏ qua» still saves the deal.
RENT_REQUIRED_REASONS = ("charged",)
RENT_ASKED_REASONS = ("pilot",)


def fee_basis(path=None):
    """"rent" while the admin setting TRUENEST_FEE_ON_RENT is on, else "commission"."""
    return "rent" if settings.get("TRUENEST_FEE_ON_RENT", path) else "commission"


def rent_fee_vnd(rent_vnd, lease_months, rate, floor_vnd, cap_vnd, *, short_months=SHORT_LEASE_MONTHS,
                 round_vnd=_ROUND_TO, max_share=FEE_MAX_SHARE, full_months=None):
    """Fee on one month of rent (spec sections 1 and 9): rate x rent, floor min(floor; max_share x rent), cap (<= 0 =
    none), half for a lease under short_months (None = full), rounded to round_vnd half up (integers), rounded down
    when that passes max_share x rent. Never above max_share x rent, even when the rate is higher (FEECAP25 12/12).
    FEEMONTH 13/12: with full_months (> 0) the base is rent x months / full_months (blank or invalid months =
    full_months) and the fee is rate x base, at most max_share x base and the cap (<= 0 = none), rounded down to
    round_vnd; floor and half fee unused."""
    if not rent_vnd or int(rent_vnd) <= 0:
        return 0
    rent = int(rent_vnd)
    share = float(max_share if max_share is not None else FEE_MAX_SHARE)
    unit_vnd = int(round_vnd or _ROUND_TO)
    short = int(short_months if short_months is not None else SHORT_LEASE_MONTHS)
    if full_months and int(full_months) > 0:
        full = int(full_months)
        valid = isinstance(lease_months, int) and not isinstance(lease_months, bool) and lease_months > 0
        base = rent * (lease_months if valid else full) / full
        fee = min(float(rate) * base, share * base)
        if cap_vnd and int(cap_vnd) > 0:
            fee = min(fee, float(int(cap_vnd)))
        return (int(round(fee * 1000)) // (unit_vnd * 1000)) * unit_vnd   # rounded DOWN to unit_vnd (Điều khoản 2.1)
    fee = float(rate) * rent
    fee = max(fee, min(float(floor_vnd or 0), share * rent))
    if cap_vnd and int(cap_vnd) > 0:
        fee = min(fee, float(int(cap_vnd)))
    fee = min(fee, share * rent)                         # FEECAP25 12/12: «không quá 25% tiền nhà» holds whatever the rate
    if isinstance(lease_months, int) and not isinstance(lease_months, bool) and lease_months < short:
        fee = fee / 2
    return _round_fee(fee, unit_vnd, share * rent)


def _round_fee(fee, unit_vnd, limit):
    """fee rounded to unit_vnd half up (integers), rounded down when that passes limit (max_share of the base)."""
    micro = int(round(fee * 1000))                       # exact integer thousandths of a dong: no float edge cases
    unit = unit_vnd * 1000
    up = ((micro + unit // 2) // unit) * unit_vnd        # nearest, half up
    down = (micro // unit) * unit_vnd
    max_share_micro = int(round(limit * 1000))
    if up * 1000 > micro and up * 1000 > max_share_micro:
        return down
    return up


def _listing_price(listing_id, path=None):
    if not listing_id:
        return 0
    import json
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT parsed FROM tg_listings WHERE id = ?", (str(listing_id),)).fetchone()
    except sqlite3.OperationalError:
        return 0
    if not row or not row[0]:
        return 0
    try:
        value = (json.loads(row[0]) or {}).get("price_vnd")
        return int(value or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def _budget_min(client_id, path=None):
    if not client_id:
        return 0
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT budget_min FROM clients WHERE id = ?", (client_id,)).fetchone()
    except sqlite3.OperationalError:
        return 0
    try:
        return int(row[0] or 0) if row else 0
    except (TypeError, ValueError):
        return 0


def declared_base(rent_price_vnd, client_id, path=None):
    """Spec section 2 (2): the typed rent, never below the renter's budget_min. 0 when nothing typed and no budget."""
    typed = int(rent_price_vnd or 0)
    return max(typed, _budget_min(client_id, path)) if typed > 0 else 0


def fee_terms(broker_id, client_id, listing_id, commission_vnd, path=None, *, rent_price_vnd=None, lease_months=None):
    """The fields stored on the deal when it is created (spec D2 table)."""
    link = truenest_link(broker_id, client_id, listing_id, path)
    basis = fee_basis(path)
    rent_basis = basis == "rent"
    extra = {"fee_basis": basis, "fee_base_vnd": None, "fee_base_source": None,
             "fee_floor_vnd": None, "fee_cap_vnd": None, "fee_short_months": None, "fee_round_vnd": None,
             "fee_max_share": None, "fee_full_months": None}
    if not link:
        return {"source": "own", "renter_request_id": None, "viewing_id": None,
                "fee_rate": 0.0, "fee_vnd": 0, "fee_reason": "own_client", "fee_shadow_vnd": 0, **extra}
    terms = {"source": "truenest", "renter_request_id": link["request_id"], "viewing_id": link["viewing_id"],
             "fee_rate": 0.0, "fee_vnd": 0, "fee_shadow_vnd": 0, **extra}
    reason = fee_reason_now(path)
    if not rent_basis:
        if reason == "pilot":
            terms["fee_reason"] = "pilot"
            terms["fee_shadow_vnd"] = shadow_fee_vnd(commission_vnd, path)
        elif reason == "switch_off":
            terms["fee_reason"] = "switch_off"
        else:
            rate = float(settings.get("TRUENEST_FEE_RATE", path))
            terms.update(fee_rate=rate, fee_reason="charged",
                         fee_vnd=round(int(commission_vnd or 0) * rate) if (commission_vnd or 0) > 0 else 0)
        return terms
    terms["fee_reason"] = reason
    if reason == "switch_off":
        return terms
    base = _listing_price(listing_id, path)
    source = "listing"
    if base <= 0:
        base = declared_base(rent_price_vnd, link.get("client_id") or client_id, path)
        source = "declared"
    if base <= 0:
        if reason in RENT_REQUIRED_REASONS:
            terms["needs_rent"] = True
            return terms
        if reason in RENT_ASKED_REASONS:
            terms["ask_rent"] = True
        terms["fee_base_source"] = "missing"
        return terms
    rate = float(settings.get("TRUENEST_FEE_RATE", path))
    floor = int(settings.get("TRUENEST_FEE_FLOOR_VND", path))
    cap = int(settings.get("TRUENEST_FEE_CAP_VND", path))
    short = int(settings.get("TRUENEST_FEE_SHORT_LEASE_MONTHS", path))
    round_to = int(settings.get("TRUENEST_FEE_ROUND_VND", path))
    share = float(settings.get("TRUENEST_FEE_MAX_SHARE", path))
    fee = rent_fee_vnd(base, lease_months, rate, floor, cap, short_months=short, round_vnd=round_to, max_share=share,
                       full_months=FULL_LEASE_MONTHS)
    terms.update(fee_rate=rate, fee_base_vnd=base, fee_base_source=source, fee_floor_vnd=floor, fee_cap_vnd=cap,
                 fee_short_months=short, fee_round_vnd=round_to, fee_max_share=share, fee_full_months=FULL_LEASE_MONTHS)
    if reason == "pilot":
        terms["fee_shadow_vnd"] = fee
    else:
        terms["fee_vnd"] = fee
    return terms


def recompute_rent_fee(deal, lease_months, base_vnd):
    """The fee of a "rent" deal from the numbers frozen on it (edit of lease_months or the declared rent)."""
    short, round_to, share = deal.get("fee_short_months"), deal.get("fee_round_vnd"), deal.get("fee_max_share")
    return rent_fee_vnd(base_vnd, lease_months, float(deal.get("fee_rate") or 0),
                        int(deal.get("fee_floor_vnd") or 0), int(deal.get("fee_cap_vnd") or 0),
                        short_months=SHORT_LEASE_MONTHS if short is None else int(short),
                        round_vnd=_ROUND_TO if not round_to else int(round_to),
                        max_share=FEE_MAX_SHARE if share is None else float(share),
                        full_months=deal.get("fee_full_months"))


def deal_fee_vnd(deal, commission_vnd=None):
    """The platform fee of a deal: the stored fee_vnd; for an edit preview, the new commission times the STORED rate.
    A row with no stored terms (made before DEAL30) owes nothing. A "rent" deal's fee ignores the commission."""
    if not deal:
        return 0
    stored = int(deal.get("fee_vnd") or 0)
    if commission_vnd is None:
        return stored
    if deal.get("fee_basis") == "rent":
        return stored
    if deal.get("fee_reason") != "charged":
        return stored
    return round(int(commission_vnd) * float(deal.get("fee_rate") or 0)) if commission_vnd > 0 else 0


# COMMREC 29/11: the one sentence bot and mini app show after recording a deal that owes no fee (own client, or the
# fee switch was off). Before, the mini app said "trial mode hides the fee" here even with the trial off.
NO_FEE_NOTE_VI = "Khoản này không tính phí giới thiệu."


def fee_state(deal, shown):
    """"charged" (bank text follows) | "hidden" (trial mode hides fees) | "none" (nothing to pay). Bot and web."""
    if not shown:
        return "hidden"
    return "charged" if deal_fee_vnd(deal) > 0 else "none"


def fee_rate_of(deal):
    return float((deal or {}).get("fee_rate") or 0)
