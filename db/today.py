"""Shared selection rules for the broker's Today summary."""
import contextlib
from contextlib import closing
import datetime as dt
import json
import pickle
import threading

from core import config

from .clients import CLOSED_CLIENT_STATUSES
from .brokers import broker_pronoun
from .core import _now, connect
from . import vntime
from . import listing_rules
from . import viewings as viewing_rules
from .listings import list_broker_listings


FOLLOWUP_QUIET_DAYS = 3
REFRESH_AFTER_DAYS = 14
NO_SHOW_TEXT = "Khách không đến"
# Listings treated as currently published on Today. db.listings.py has no
# shared published-status constant; its duplicate check uses this same pair.
PUBLISHED_LISTING_STATUSES = ("submitted", "uncertain")


def _safe_json_list(value):
    if isinstance(value, list):
        return value
    try:
        value = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _age_days_float(row, now=None):
    """Days since the broker last confirmed (confirmed_at, then updated_at, then created_at)."""
    freshness_at = (row.get("confirmed_at") if row.get("confirmed_at") is not None
                    else row.get("updated_at") if row.get("updated_at") is not None
                    else row.get("created_at"))
    from db import listings          # SHAREFRESH: confirmed send extends it by <= N days
    freshness_at = listings.fresh_ts(dict(row, confirmed_at=freshness_at))
    now_ts = _now() if now is None else now
    return (now_ts - freshness_at) / 86400


def listing_age_days(row, now=None):
    """Whole days since the last confirmation, never below 0 (KHOREVIEW2: shown on the admin pair screen)."""
    return max(0, int(_age_days_float(row, now)))


def listing_needs_refresh(row, now=None):
    """Return whole unconfirmed days when a published listing needs refresh.

    Only submitted and uncertain listings become due, strictly after the
    fourteen-day window. Confirmation is the broker's explicit freshness
    signal; legacy rows fall back to their last edit and then creation time.
    """
    if row.get("status") not in PUBLISHED_LISTING_STATUSES:
        return None
    age_days = _age_days_float(row, now)
    if age_days <= REFRESH_AFTER_DAYS:
        return None
    return int(age_days)


def _client_row(row):
    return {**dict(row), "accepted_bedrooms": _safe_json_list(row["accepted_bedrooms"]),
            "viewed_listings": json.loads(row["viewed_listings"])}


# One follow-up rule for followup_clients_for and open_clients_for.
_FOLLOWUP_WHERE = ("(urgency = 'urgent' OR noshow_at IS NOT NULL"
                   " OR COALESCE(last_contact_at, created_at) < ?)")


def open_clients_for(broker_id, *, now=None, limit=None, path=None):
    """Every open client once: call-back block first, then the rest.

    Call-back block is exactly followup_clients_for (same ids and order) and
    carries needs_callback True; the rest is oldest contact first, ties by id.
    """
    now_ts = _now() if now is None else now
    callback = followup_clients_for(broker_id, limit=None, now=now_ts, path=path)
    seen = {c["id"] for c in callback}
    cutoff = now_ts - FOLLOWUP_QUIET_DAYS * 86400
    placeholders = ", ".join("?" for _ in CLOSED_CLIENT_STATUSES)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            f" AND status NOT IN ({placeholders})"
            f" AND NOT {_FOLLOWUP_WHERE}"
            " ORDER BY COALESCE(last_contact_at, created_at) ASC, id ASC",
            (broker_id, *CLOSED_CLIENT_STATUSES, cutoff),
        ).fetchall()
    out = [{**c, "needs_callback": True} for c in callback]
    out += [{**_client_row(r), "needs_callback": False}
            for r in rows if r["id"] not in seen]
    return out if limit is None else out[:limit]


def followup_clients_for(broker_id, limit=10, *, now=None, path=None):
    """Open urgent clients and clients silent for more than three days.

    Silence is measured from the last client contact, falling back to when
    the client was created for legacy rows.  Urgent clients lead the limited
    list so they are never displaced by quiet normal-priority clients.
    """
    now_ts = _now() if now is None else now
    cutoff = now_ts - FOLLOWUP_QUIET_DAYS * 86400
    placeholders = ", ".join("?" for _ in CLOSED_CLIENT_STATUSES)
    with closing(connect(path)) as conn:
        limit_sql = "" if limit is None else " LIMIT ?"
        values = (broker_id, *CLOSED_CLIENT_STATUSES, cutoff)
        if limit is not None:
            values += (limit,)
        rows = conn.execute(
            "SELECT * FROM clients WHERE broker_id = ?"
            f" AND status NOT IN ({placeholders})"
            f" AND {_FOLLOWUP_WHERE}"
            " ORDER BY CASE urgency WHEN 'urgent' THEN 0 ELSE 1 END,"
             " CASE WHEN noshow_at IS NOT NULL THEN 0 ELSE 1 END,"
             " CASE WHEN noshow_at IS NOT NULL THEN noshow_at END DESC,"
             " CASE WHEN noshow_at IS NULL THEN COALESCE(last_contact_at, created_at) END ASC" + limit_sql,
            values,
        ).fetchall()
        return [_client_row(row) for row in rows]


def listings_to_refresh(broker_id, limit=10, *, now=None, path=None):
    """Published listings not confirmed available for more than 14 days.

    ``limit=None`` returns every matching listing for callers that need an
    uncapped count; the default remains the ten-item list used by the UI.
    """
    now_ts = _now() if now is None else now
    placeholders = ", ".join("?" for _ in PUBLISHED_LISTING_STATUSES)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM tg_listings WHERE broker_id = ?"
            f" AND status IN ({placeholders})",
            (broker_id, *PUBLISHED_LISTING_STATUSES),
        ).fetchall()
    # Keep the numeric comparison in the shared function, as the existing
    # freshness readers do. In particular, malformed legacy time data must
    # surface as an error instead of SQLite silently comparing it as text.
    stale = [
        dict(row) for row in rows
        if listing_needs_refresh(dict(row), now=now_ts) is not None
    ]
    stale.sort(key=lambda row: row.get("confirmed_at") if row.get("confirmed_at")
               is not None else row.get("updated_at") if row.get("updated_at")
               is not None else row.get("created_at"))
    return stale if limit is None else stale[:limit]


def stale_listing_count(broker_id, *, now=None, path=None):
    """Return the uncapped stale-listing count for every Today surface."""
    return len(listings_to_refresh(broker_id, limit=None, now=now, path=path))


# MISSINGLIST 08/12: from two listings up, the Today line opens the filtered list instead of the first row.
MISSING_LIST_TARGET = "/listings?filter=missing"


# PERF5 13/12: one /api/today request builds the Today rows twice (the bot-capped list and the full hub list) and
# each build re-read and re-judged every published home. Inside request_memo() the second read reuses the first
# (stored as a pickle, so every caller still gets its own copy). Outside the scope nothing is remembered.
_SCOPE = threading.local()


@contextlib.contextmanager
def request_memo():
    outer = getattr(_SCOPE, "memo", None) is not None
    if not outer:
        _SCOPE.memo = {}
    try:
        yield
    finally:
        if not outer:
            _SCOPE.memo = None


def _memoised(key, compute):
    memo = getattr(_SCOPE, "memo", None)
    if memo is None:
        return compute()
    if key not in memo:
        memo[key] = pickle.dumps(compute(), pickle.HIGHEST_PROTOCOL)
    return pickle.loads(memo[key])


def incomplete_listings_for(broker_id):
    return _memoised(("incomplete", config.DB_PATH, broker_id), lambda: _incomplete_listings_for(broker_id))


def _incomplete_listings_for(broker_id):
    rows = list_broker_listings(broker_id, limit=100000,
                                statuses=PUBLISHED_LISTING_STATUSES)
    out = []
    for row in rows:
        # Today reads persisted rows; the write gate deliberately remains strict.
        missing = listing_rules.missing_required_fields(
            row, allow_legacy_pet_friendly=True)
        if missing:
            out.append((row, missing))
    out.sort(key=lambda pair: (pair[0].get("created_at") or 0, pair[0].get("id") or ""))
    return out


def viewings_for_day(broker_id, day_start, day_end, *, path=None):
    """All of one broker's viewings in the Vietnam-day window, all statuses."""
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT * FROM viewings WHERE broker_id = ?"
            " AND scheduled_at >= ? AND scheduled_at < ?"
            " ORDER BY scheduled_at ASC",
            (broker_id, day_start, day_end),
        ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["listing_ids"] = json.loads(item.get("listing_ids") or "[]")
        except (TypeError, ValueError):
            item["listing_ids"] = []
        if not item["listing_ids"] and item.get("listing_id"):
            item["listing_ids"] = [item["listing_id"]]
        result.append(item)
    return result


def _client_summary(client):
    """The compact client requirement text used by the Today surface."""
    if client.get("noshow_at") is not None:
        return NO_SHOW_TEXT
    parts = []
    bedrooms = client.get("bedrooms")
    if bedrooms is not None:
        parts.append("Studio" if bedrooms == 0 else f"{int(bedrooms)}PN")
    budget_max = client.get("budget_max")
    if budget_max:
        millions = budget_max / 1000000
        parts.append("<%s tr" % (int(millions) if millions == int(millions)
                                 else round(millions, 1)))
    if client.get("district"):
        parts.append(client["district"])
    # The web renderer falls back to elapsed days when its compact summary is
    # empty. Keep that empty value here so both surfaces take the same branch.
    return " · ".join(parts) or client.get("requirements_raw") or ""


def _listing_title(listing):
    return listing_rules.listing_display_name(listing.get("parsed"))


def today_items(broker_id, now=None):
    """At most three hub items, in the exact order shown on the v2 home.

    CANXEM 08/11: when the bot is holding something for the broker, one "canxem" line
    comes first and the same rule below runs with two slots, so the lowest-priority line
    (follow-up, then a viewing) drops, never a reserved stale / missing-info line.

    The returned values are presentation-ready but remain plain data so both
    chat and Mini App can render one shared Today decision: open viewings
    first, then stale listings, then only the first follow-up. A stale row
    reserves one of the three slots.
    """
    if now is None:
        now_vn = vntime.now()
    elif isinstance(now, (int, float)):
        now_vn = vntime.from_ts(now)
    else:
        now_vn = now.astimezone(vntime.VN_TZ) if now.tzinfo else now.replace(tzinfo=vntime.VN_TZ)
    now_ts = vntime.to_ts(now_vn)
    held = _held_count(broker_id)
    pending = _pending_viewing_count(broker_id, now=now_ts)
    xb = _xbroker_item(broker_id)          # XBROKER2 R2B: last line, reserves one slot
    head = []
    if held:
        who = broker_pronoun(broker_id)
        head.append({"kind": "canxem", "label": f"{held} tin chờ {who} xem",
                     "sub": f"Bot đang giữ, {who} chọn cách xử lý",
                     "label_tpl": "{n} tin chờ __ADDRESS__ xem",
                     "sub_tpl": "Bot đang giữ, __ADDRESS__ chọn cách xử lý", "args": {"n": held},
                     "target": "/canxem", "count": held})
    if pending:
        who = broker_pronoun(broker_id)
        head.append({"kind": "pending_viewings", "label": f"{pending} yêu cầu chờ chốt",
                     "sub": f"Khách đã gửi giờ xem, chờ {who} xác nhận",
                     "label_tpl": "{n} yêu cầu chờ chốt",
                     "sub_tpl": "Khách đã gửi giờ xem, chờ __ADDRESS__ xác nhận", "args": {"n": pending},
                     "target": "/viewings?tab=pending", "count": pending})
    tail = [xb] if xb else []
    return head + _today_slots(
        broker_id, now_vn, now_ts, max(0, 3 - len(head) - len(tail))) + tail


def _pending_viewing_count(broker_id, now=None, path=None):
    """All pending share bookings plus renter requests for the broker."""
    with closing(connect(path)) as conn:
        share_count = conn.execute(
            "SELECT COUNT(*) FROM viewings WHERE broker_id = ? AND status = 'pending'",
            (broker_id,),
        ).fetchone()[0]
    from . import renter
    return share_count + len(renter.pending_viewing_requests(broker_id, now=now, path=path))


def _xbroker_item(broker_id):
    """One "Yêu cầu đang tìm" line when other brokers' requests fit this
    broker's stock and are unanswered (db.xbroker.pending_count). It makes the
    screen 1 tap from the hub; a failing reader must never blank the home."""
    try:
        from . import xbroker
        n = xbroker.pending_count(broker_id)
    except Exception:
        return None
    if not n:
        return None
    return {"kind": "xbroker", "label": f"{n} yêu cầu đang tìm căn",
            "sub": "Phù hợp với căn trong danh mục cho thuê",
            "label_tpl": "{n} yêu cầu đang tìm căn",
            "sub_tpl": "Phù hợp với căn trong danh mục cho thuê", "args": {"n": n},
            "target": "/xbroker", "count": n}


def _held_count(broker_id):
    """Items on the Cần xem screen; a broken queue must never blank the home."""
    try:
        from intake import review_queue
        return review_queue.count_items(broker_id)
    except Exception:
        return 0


def _today_slots(broker_id, now_vn, now_ts, slots):
    start_dt = dt.datetime(now_vn.year, now_vn.month, now_vn.day)
    start = vntime.to_ts(start_dt)
    end = vntime.to_ts(start_dt + dt.timedelta(days=1))

    stale = listings_to_refresh(broker_id, limit=None, now=now_ts)
    # UI độ tươi (11/12, F-Q4): bật thì «căn sắp hết ưu tiên» (vàng) THAY «Tin cần làm mới».
    from . import fresh_ui
    use_fresh = fresh_ui.enabled()
    if use_fresh:
        stale = fresh_ui.yellow_rows(broker_id, now_ts)
    incomplete = incomplete_listings_for(broker_id)
    viewings = []
    for viewing in viewings_for_day(broker_id, start, end):
        state = viewing_rules.viewing_state(viewing, now=now_ts)
        if state not in ("done", "cancelled"):
            viewing["state"] = state
            viewings.append(viewing)
    reserved_slots = int(bool(stale)) + int(bool(incomplete))
    max_viewings = max(0, slots - reserved_slots)
    items = []
    for viewing in viewings[:max_viewings]:
        client_id = viewing.get("client_id")
        name = viewing.get("client_name") or ""
        if not name and client_id:
            from .clients import get_client
            client = get_client(client_id, broker_id=broker_id)
            name = (client or {}).get("name") or ""
        listing_id = (viewing.get("listing_ids") or [viewing.get("listing_id")])[0]
        listing_title = ""
        if listing_id:
            from .listings import get_listing
            listing = get_listing(listing_id)
            if listing and listing.get("broker_id") == broker_id:
                listing_title = _listing_title(listing)
        sub = " · ".join(part for part in
                           (vntime.fmt(viewing["scheduled_at"], "%H:%M"), listing_title)
                           if part)
        if viewing["state"] == "past":
            sub = " · ".join(part for part in
                             (sub, viewing_rules.status_label("past")) if part)
        item = {
            "kind": "viewing", "label": name or "Buổi xem", "sub": sub,
            "state": viewing["state"],
            # EN: the part before the status label, so the app can translate the label alone.
            "sub_base": " · ".join(part for part in
                                   (vntime.fmt(viewing["scheduled_at"], "%H:%M"), listing_title)
                                   if part),
            "target": (f"/clients/{client_id}" if client_id
                       else "/viewings"),
        }
        if not name:
            item["label_tpl"] = "Buổi xem"
        items.append(item)
    if stale and use_fresh:
        items.append(fresh_ui.hub_item(stale))
    elif stale:
        items.append({"kind": "stale", "label": "Tin cần làm mới",
                      "sub": f"{len(stale)} căn quá {REFRESH_AFTER_DAYS} ngày",
                      "label_tpl": "Tin cần làm mới", "sub_tpl": "{n} căn quá {days} ngày",
                      "args": {"n": len(stale), "days": REFRESH_AFTER_DAYS},
                      "target": "/listings"})
    if incomplete and len(items) < slots:
        row, missing = incomplete[0]
        items.append({"kind": "missing_info",
                      "label": f"{len(incomplete)} căn thiếu thông tin",
                      "sub": "",
                      "label_tpl": "{n} căn thiếu thông tin", "args": {"n": len(incomplete)},
                      "target": (f"/listings/{row['id']}/edit?field={missing[0]['field']}"
                                 if len(incomplete) == 1 else MISSING_LIST_TARGET),
                      "listing_id": row["id"], "field": missing[0]["field"]})
    if len(items) >= slots:
        return items

    followups = followup_clients_for(broker_id, now=now_ts)
    if followups:
        client = followups[0]
        contact_at = client.get("last_contact_at") or client.get("created_at") or now_ts
        summary = _client_summary(client)
        days = int(max(0, now_ts - contact_at) // 86400)
        item = {
            "kind": "followup", "label": client.get("name") or "Khách cần theo dõi",
            "sub": summary or f"{days} ngày chưa cập nhật",
            "target": f"/clients/{client['id']}",
        }
        if not client.get("name"):
            item["label_tpl"] = "Khách cần theo dõi"
        if not summary:
            item["sub_tpl"], item["args"] = "{n} ngày chưa cập nhật", {"n": days}
        elif summary == NO_SHOW_TEXT:
            item["sub_tpl"] = NO_SHOW_TEXT
        items.append(item)
    return items
