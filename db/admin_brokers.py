"""ADMINBROKERS (Khanh 05/12/2026): the data layer of Quản trị › Môi giới. Read only; knows nothing about HTTP.

Spec: docs/specs/adminbrokers-2026-12-05.md (section 1 signs, section 4 module). One row per broker; every count is one
grouped SQL statement (never one query per broker), except ``db.deals.overdue_fees`` which runs only for brokers that
have an unpaid deal, because the debt rule (grace days, fee, free-of-charge) lives there and nowhere else.
"""
import importlib
import math
import sqlite3
import time
import unicodedata
from contextlib import closing

from . import settings
from .brokers import TIER_ALIASES
from .core import connect

FLAG_CODES = ("debt", "quiet", "reports", "outside_group", "missed_lead", "deal_gap", "stale_viewing",
              "low_rating", "premium_ending")
DAY = 86400
ACTIVE_DAYS = 7                  # «Hoạt động 7 ngày» (a constant of the list, not a setting)
LEAD_WINDOW_DAYS = 30            # leads older than this are no longer reported as missed (Khanh 05/12)
VIEWING_WINDOW_DAYS = 30         # same for abandoned viewings
REVIEW_WINDOW_DAYS = 90          # the window of renter.broker_review.admin_summary
LOW_RATING_AVG = 3.0             # average below this (with enough rounds) is «Điểm thấp» (Khanh 05/12)
DRAFT_STATUSES = ("draft",)
HIDDEN_STATUSES = ("draft", "deleted")
RENTER_CLIENT_PREFIX = "renter-client:"


def detail_url(base, broker_id):
    """Deep link of a broker's detail screen for a bot ops web_app button."""
    return "%s/v3/admin/brokers/%d" % (str(base or "").rstrip("/"), int(broker_id))


def thresholds(path=None):
    """The five admin settings, as the list API returns them."""
    return {"quiet_days": int(settings.get("ADMIN_QUIET_DAYS", path=path)),
            "lead_reply_hours": int(settings.get("ADMIN_LEAD_REPLY_HOURS", path=path)),
            "viewing_stale_hours": int(settings.get("ADMIN_VIEWING_STALE_HOURS", path=path)),
            "review_min_count": int(settings.get("ADMIN_REVIEW_MIN_COUNT", path=path)),
            "premium_soon_days": int(settings.get("ADMIN_PREMIUM_SOON_DAYS", path=path))}


def _grouped(conn, sql, args=()):
    """{key: value or tuple} from a two-or-more column grouped query; a missing table counts as no rows."""
    try:
        out = {}
        for r in conn.execute(sql, args).fetchall():
            out[r[0]] = r[1] if len(r) == 2 else tuple(r)[1:]
        return out
    except sqlite3.OperationalError:
        return {}


def _vn_money(vnd):
    """3_000_000 -> «3,0» (millions, one decimal, comma)."""
    return ("%.1f" % (float(vnd) / 1_000_000)).replace(".", ",")


def _flag(code, label, tone, n):
    return {"code": code, "label_vi": label, "tone": tone, "n": int(n)}


def _tier_of(stored, tier_expires_at, trial_ends_at, now):
    tier = TIER_ALIASES.get(stored or "free", stored or "free")
    if tier == "premium" and (tier_expires_at is None or tier_expires_at > now):
        return "premium"
    if trial_ends_at is not None and trial_ends_at > now:
        return "trial"
    return "free"


def rows(now=None, path=None):
    """One dict per broker, most recently active first (then broker_id). Keys: spec section 4."""
    now = time.time() if now is None else float(now)
    cfg = thresholds(path)
    deals_mod = importlib.import_module("db.deals")
    with closing(connect(path)) as conn:
        brokers = conn.execute(
            "SELECT user_id, username, display_name, name, phone, tier, tier_expires_at, trial_ends_at, created_at, "
            "last_seen_at FROM brokers").fetchall()
        hidden = ",".join("'%s'" % s for s in HIDDEN_STATUSES)
        from .broker_page import OPEN_STATUSES
        from .viewings import OPEN_VIEWING_STATUSES
        opened = ",".join("'%s'" % s for s in OPEN_STATUSES)
        open_v = ",".join("'%s'" % s for s in OPEN_VIEWING_STATUSES)
        listings = _grouped(
            conn, "SELECT broker_id, SUM(status IN (%s)), SUM(status NOT IN (%s)), "
                  "SUM(status != 'draft' AND created_at >= ?) FROM tg_listings GROUP BY broker_id" % (opened, hidden),
            (now - 7 * DAY,))
        sends = _grouped(conn, "SELECT broker_id, COUNT(*) FROM share_pages WHERE sent_confirmed_at >= ? "
                               "AND cancelled_at IS NULL GROUP BY broker_id", (now - 30 * DAY,))
        clients = _grouped(conn, "SELECT broker_id, COUNT(*) FROM clients WHERE id NOT LIKE ? GROUP BY broker_id",
                           (RENTER_CLIENT_PREFIX + "%",))
        viewings = _grouped(
            conn, "SELECT broker_id, SUM(status != 'cancelled' AND created_at >= ?), "
                  "SUM(status = 'done' AND scheduled_at >= ?) FROM viewings GROUP BY broker_id",
            (now - 30 * DAY, now - 30 * DAY))
        deal_count = _grouped(conn, "SELECT broker_id, COUNT(*) FROM deals GROUP BY broker_id")
        # Candidates for the debt sign: an unpaid deal old enough to be past the grace days (a necessary condition of
        # overdue_fees, which still decides: fee, free-of-charge and the rest of the rule live there only).
        grace = int(deals_mod.debt_grace_days(path))
        debt_candidates = [r[0] for r in conn.execute(
            "SELECT DISTINCT broker_id FROM deals WHERE paid = 0 AND commission_vnd > 0 "
            "AND closed_at IS NOT NULL AND closed_at <= ?", (now - (grace + 1) * DAY,)).fetchall()] \
            if _has_table(conn, "deals") else []
        bridge_last = _grouped(conn, "SELECT broker_id, MAX(last_at) FROM bridge_sessions GROUP BY broker_id")
        reports = _grouped(conn, "SELECT broker_id, COUNT(*) FROM listing_reports WHERE reviewed = 0 "
                                 "GROUP BY broker_id")
        reviews = _grouped(conn, "SELECT broker_id, COUNT(*), AVG(stars) FROM renter_broker_review "
                                 "WHERE stars IS NOT NULL AND created_at >= ? GROUP BY broker_id",
                           (now - REVIEW_WINDOW_DAYS * DAY,))
        gaps = _grouped(conn, "SELECT CAST(json_extract(data, '$.broker_id') AS INTEGER), COUNT(*) FROM ops_alerts "
                              "WHERE signal = 'deal_gap' AND status = 'open' GROUP BY 1")
        lead_cut = cfg["lead_reply_hours"] * 3600
        # lượt 3: a lead the broker answered «Không có căn hợp» (db.lead_decline) is not missed
        declined = ("AND NOT EXISTS (SELECT 1 FROM lead_declines d WHERE d.request_id = q.request_id "
                    "AND d.broker_id = q.broker_id) " if _has_table(conn, "lead_declines") else "")
        missed = _grouped(
            conn, "SELECT q.broker_id, COUNT(DISTINCT q.request_id) FROM send_queue q "
                  "JOIN match_requests m ON m.id = q.request_id "
                  "WHERE q.kind = 'renter_lead' AND q.status = 'sent' AND q.sent_at >= ? AND q.sent_at < ? "
                  "AND (m.status = 'open' OR m.updated_at > q.sent_at + ?) "
                  "AND NOT EXISTS (SELECT 1 FROM match_responses r WHERE r.request_id = q.request_id "
                  "AND r.responder_broker_id = q.broker_id AND r.created_at <= q.sent_at + ?) "
                  "AND NOT EXISTS (SELECT 1 FROM match_slot_history h WHERE h.request_id = q.request_id "
                  "AND h.broker_id = q.broker_id AND h.held_at <= q.sent_at + ?) " + declined + "GROUP BY q.broker_id",
            (now - LEAD_WINDOW_DAYS * DAY, now - lead_cut, lead_cut, lead_cut, lead_cut))
        stale = _grouped(
            conn, "SELECT broker_id, COUNT(*) FROM viewings WHERE status IN (%s) AND scheduled_at < ? "
                  "AND scheduled_at >= ? GROUP BY broker_id" % open_v,
            (now - cfg["viewing_stale_hours"] * 3600, now - VIEWING_WINDOW_DAYS * DAY))

    debts = {}
    for bid in debt_candidates:
        fee = deals_mod.overdue_fees(bid, now=now, path=path)
        if fee and fee.get("count", 0) > 0:
            debts[bid] = fee

    outside = set()                  # newest getChatMember answer = not in the group, switch on, broker not exempt
    if settings.get("GROUPGATE_ENABLED", path=path):
        from core import group_gate
        from . import group_status
        outside = {i for i in group_status.outside_ids(path) if not group_gate.exempt(i)}

    out = []
    for b in brokers:
        bid = b["user_id"]
        stamps = [b["created_at"]] + [v for v in (b["last_seen_at"], bridge_last.get(bid)) if v]
        last_active = max(float(v) for v in stamps if v is not None)
        tier = _tier_of(b["tier"], b["tier_expires_at"], b["trial_ends_at"], now)
        stored = TIER_ALIASES.get(b["tier"] or "free", b["tier"] or "free")
        l_open, l_total, l_new = (int(x or 0) for x in listings.get(bid, (0, 0, 0)))
        booked, done = (int(x or 0) for x in viewings.get(bid, (0, 0)))
        flags = []
        fee = debts.get(bid)
        if fee:
            flags.append(_flag("debt", "Nợ phí %str" % _vn_money(fee["total_vnd"]), "urgent", fee["count"]))
        idle = now - last_active
        if idle > cfg["quiet_days"] * DAY:
            flags.append(_flag("quiet", "Im %d ngày" % int(idle // DAY), "soon", 1))
        if reports.get(bid):
            flags.append(_flag("reports", "Báo sai ×%d" % reports[bid], "urgent", reports[bid]))
        if bid in outside:
            flags.append(_flag("outside_group", "Ngoài nhóm", "muted", 1))
        if missed.get(bid):
            flags.append(_flag("missed_lead", "Bỏ lỡ %d khách" % missed[bid], "urgent", missed[bid]))
        if gaps.get(bid):
            flags.append(_flag("deal_gap", "Sót deal ×%d" % gaps[bid], "urgent", gaps[bid]))
        if stale.get(bid):
            flags.append(_flag("stale_viewing", "Lịch bỏ dở ×%d" % stale[bid], "soon", stale[bid]))
        n_rev, avg = reviews.get(bid, (0, None))
        if avg is not None and n_rev >= cfg["review_min_count"] and float(avg) < LOW_RATING_AVG:
            flags.append(_flag("low_rating", "Điểm %s ★" % ("%.1f" % float(avg)).replace(".", ","), "soon", n_rev))
        exp = b["tier_expires_at"]
        if stored != "free" and exp is not None and now < exp <= now + cfg["premium_soon_days"] * DAY:
            flags.append(_flag("premium_ending", "Premium còn %d ngày" % math.ceil((exp - now) / DAY), "soon", 1))
        out.append({
            "broker_id": bid,
            "name": b["display_name"] or b["name"] or b["username"] or str(bid),
            "username": b["username"], "phone": b["phone"], "tier": tier, "tier_expires_at": exp,
            "joined_at": b["created_at"], "last_active_at": last_active,
            "listings_open": l_open, "listings_total": l_total, "listings_new_7d": l_new,
            "sends_30d": int(sends.get(bid, 0)), "clients": int(clients.get(bid, 0)),
            "viewings_booked_30d": booked, "viewings_done_30d": done, "deals": int(deal_count.get(bid, 0)),
            "flags": flags})
    out.sort(key=lambda r: (-r["last_active_at"], r["broker_id"]))
    return out


def _has_table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)).fetchone() is not None


def fold(text):
    """Lower-case, accents removed (đ -> d): the search key."""
    s = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def digits(text):
    """Phone digits with +84 read as 0."""
    d = "".join(c for c in str(text or "") if c.isdigit())
    return "0" + d[2:] if str(text or "").strip().startswith("+84") and d.startswith("84") else d


def matches(row, q):
    """Search: name/username without accents, or (when q has 3+ digits) the digits of the phone."""
    q = (q or "").strip()
    if not q:
        return True
    needle = fold(q)
    hay = fold(" ".join(str(row.get(k) or "") for k in ("name", "username")))
    if needle in hay:
        return True
    qd = digits(q)
    phone = digits(row.get("phone"))
    # The acceptance test pins "8899" to the broker whose number ENDS with it (0905888999 contains it in the middle and
    # must not match), so digits match at the start or at the end of the number, never in the middle.
    return len(qd) >= 3 and (phone.startswith(qd) or phone.endswith(qd))


FILTERS = ("all", "active", "attention", "premium")


def summary(items, now):
    """The tile numbers and per-sign counts over a full list of rows."""
    counts = {code: 0 for code in FLAG_CODES}
    for r in items:
        for f in r["flags"]:
            counts[f["code"]] += 1
    totals = {"all": len(items),
              "active_7d": sum(1 for r in items if now - r["last_active_at"] <= ACTIVE_DAYS * DAY),
              "premium": sum(1 for r in items if r["tier"] == "premium"),
              "premium_soon": counts["premium_ending"],
              "trial": sum(1 for r in items if r["tier"] == "trial"),
              "attention": sum(1 for r in items if r["flags"])}
    return totals, counts


def in_filter(row, flt, now):
    if flt == "active":
        return now - row["last_active_at"] <= ACTIVE_DAYS * DAY
    if flt == "attention":
        return bool(row["flags"])
    if flt == "premium":
        return row["tier"] == "premium"
    return True


def view_button(data):
    """Lượt 2: the one «Xem môi giới» web_app button of a bot ops message about a broker ([] without an https app address)."""
    from core import config
    base = str(getattr(config, "WEBAPP_URL", "") or "")
    try:
        bid = int((data or {}).get("broker_id"))
    except (TypeError, ValueError):
        return []
    if not base.startswith("https://"):
        return []
    return [("Xem môi giới", {"web_app": {"url": detail_url(base, bid)}})]


def detail(broker_id, now=None, path=None):
    """One broker for the detail screen (spec 5.2), or None. Flags equal the list's flags."""
    now = time.time() if now is None else float(now)
    try:
        broker_id = int(broker_id)
    except (TypeError, ValueError):
        return None
    row = next((r for r in rows(now=now, path=path) if r["broker_id"] == broker_id), None)
    if row is None:
        return None
    deals_mod = importlib.import_module("db.deals")
    fee = deals_mod.overdue_fees(broker_id, now=now, path=path) or {}
    with closing(connect(path)) as conn:
        new30 = _grouped(conn, "SELECT broker_id, COUNT(*) FROM tg_listings WHERE broker_id = ? AND status != 'draft' "
                               "AND created_at >= ? GROUP BY broker_id", (broker_id, now - 30 * DAY)).get(broker_id, 0)
        reports = _grouped(conn, "SELECT broker_id, COUNT(*) FROM listing_reports WHERE broker_id = ? AND reviewed = 0 "
                                 "GROUP BY broker_id", (broker_id,)).get(broker_id, 0)
        rate = _grouped(conn, "SELECT broker_id, COUNT(*), AVG(stars) FROM renter_broker_review WHERE broker_id = ? "
                              "AND stars IS NOT NULL AND created_at >= ? GROUP BY broker_id",
                        (broker_id, now - REVIEW_WINDOW_DAYS * DAY)).get(broker_id, (0, None))
        chans = []
        try:
            chans = [r[0] for r in conn.execute("SELECT DISTINCT channel FROM bridge_sessions WHERE broker_id = ?",
                                                (broker_id,)).fetchall()]
        except sqlite3.OperationalError:
            pass
    by = {f["code"]: f["n"] for f in row["flags"]}
    out = dict(row)
    out.update({
        "listings_new_30d": int(new30),
        "channels": ["telegram"] + [c for c in ("zalo", "whatsapp") if c in chans],
        "debt": {"count": int(fee.get("count", 0)), "total_vnd": int(fee.get("total_vnd", 0)),
                 "oldest_overdue_days": int(fee.get("oldest_overdue_days", 0))},
        "reports_open": int(reports),
        "rating": {"avg": round(float(rate[1]), 2) if rate[1] is not None else None, "n": int(rate[0])},
        "deal_gaps": by.get("deal_gap", 0), "missed_leads": by.get("missed_lead", 0),
        "stale_viewings": by.get("stale_viewing", 0), "group": _group_of(broker_id, by, path)})
    return {"broker": out, "flags": row["flags"],
            "links": {"timeline": "/admin/timeline/broker/%d" % broker_id, "reviews": "/admin/reviews/%d" % broker_id}}


def _group_of(broker_id, by, path):
    """'in' | 'out' | 'unknown' for the detail pill; unknown while the switch is off or nothing was asked."""
    if not settings.get("GROUPGATE_ENABLED", path=path):
        return "unknown"
    if "outside_group" in by:
        return "out"
    from . import group_status
    return "in" if group_status.status_of(broker_id, path) == "in" else "unknown"


def exists(broker_id, path=None):
    try:
        bid = int(broker_id)
    except (TypeError, ValueError):
        return False
    with closing(connect(path)) as conn:
        return conn.execute("SELECT 1 FROM brokers WHERE user_id = ?", (bid,)).fetchone() is not None


def chart(broker_id, now=None, path=None):
    """30 Vietnam-time days, oldest first, three series of integers (spec 5.3)."""
    import datetime
    from . import vntime
    now = time.time() if now is None else float(now)
    today = vntime.from_ts(now).date()
    dates = [today - datetime.timedelta(days=29 - i) for i in range(30)]
    start = vntime.to_ts(datetime.datetime.combine(dates[0], datetime.time()))
    index = {d: i for i, d in enumerate(dates)}
    series = {"new_listings": [0] * 30, "sends": [0] * 30, "viewings_booked": [0] * 30}
    queries = (("new_listings", "SELECT created_at FROM tg_listings WHERE broker_id = ? AND status != 'draft' AND created_at >= ?"),
               ("sends", "SELECT sent_confirmed_at FROM share_pages WHERE broker_id = ? AND cancelled_at IS NULL "
                         "AND sent_confirmed_at >= ?"),
               ("viewings_booked", "SELECT created_at FROM viewings WHERE broker_id = ? AND status != 'cancelled' "
                                   "AND created_at >= ?"))
    with closing(connect(path)) as conn:
        for key, sql in queries:
            try:
                for (ts,) in conn.execute(sql, (int(broker_id), start)).fetchall():
                    i = index.get(vntime.from_ts(ts).date())
                    if i is not None:
                        series[key][i] += 1
            except sqlite3.OperationalError:
                pass
    return {"days": 30, "dates": [d.isoformat() for d in dates], "series": series}
