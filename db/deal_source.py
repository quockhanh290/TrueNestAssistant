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


def fee_terms(broker_id, client_id, listing_id, commission_vnd, path=None):
    """The fields stored on the deal when it is created (spec D2 table)."""
    link = truenest_link(broker_id, client_id, listing_id, path)
    if not link:
        return {"source": "own", "renter_request_id": None, "viewing_id": None,
                "fee_rate": 0.0, "fee_vnd": 0, "fee_reason": "own_client", "fee_shadow_vnd": 0}
    terms = {"source": "truenest", "renter_request_id": link["request_id"], "viewing_id": link["viewing_id"],
             "fee_rate": 0.0, "fee_vnd": 0, "fee_shadow_vnd": 0}
    reason = fee_reason_now(path)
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


def deal_fee_vnd(deal, commission_vnd=None):
    """The platform fee of a deal: the stored fee_vnd; for an edit preview, the new commission times the STORED rate.
    A row with no stored terms (made before DEAL30) owes nothing."""
    if not deal:
        return 0
    stored = int(deal.get("fee_vnd") or 0)
    if commission_vnd is None:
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
