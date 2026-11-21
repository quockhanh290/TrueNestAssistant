"""KHOREVIEW2 L2 (21/11/2026): age of the public stock (kho). Spec .coord/khoreview/spec.md section 9 (R24: domain layer,
no telegram, no webapp import).

A copy in the kho older than today.REFRESH_AFTER_DAYS without a confirmation is asked through the existing stale flow
(morning/evening brief + stale:* buttons, web Today). tick() keeps one "ask" row per copy: it reminds once after
REMIND_AFTER_DAYS, hides the copy HIDE_AFTER_DAYS after the reminder, and closes the ask when the broker confirms
(listing_rules.refresh_listing) or the copy leaves the kho. A copy is hidden DYNAMICALLY: public_stock.kho_copies asks
excluded_ids() on every read, so a confirmation shows it again at once, without waiting for a tick.

It also watches for answers that disagree (one broker "rented", another "available" for the same home, within
CONFLICT_WINDOW_DAYS): the whole home leaves the kho (a "hold"), Khanh is told once through the ops bot, and the hold ends
when Khanh presses "show" or no live copy is left.
"""
import hashlib
import json
import logging
import sqlite3
import time
from contextlib import closing

from core import config
from db.core import connect

log = logging.getLogger(__name__)

REMIND_AFTER_DAYS = 2
HIDE_AFTER_DAYS = 3
CONFLICT_WINDOW_DAYS = 7
DAY = 86400.0
_EPS = 1.0                      # a day boundary computed from float timestamps may be 1 ulp short: allow one second
KHOAGE_PATH = "/v2/admin/khoage"
BUTTON_TEXT = "Xem tin cũ"


def threshold_days():
    """The shared stale window (read at call time, spec 9.2)."""
    from db import today
    return today.REFRESH_AFTER_DAYS


def _now(now):
    return time.time() if now is None else now


def _err(code, text, status=400):
    from db.kho_review import KhoReviewError
    return KhoReviewError(code, text, status)


# ---- schema -------------------------------------------------------------------------------------------------------

def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_age_asks (
        listing_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL,
        asked_at REAL NOT NULL, reminded_at REAL, hidden_at REAL,
        closed_at REAL, closed_reason TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_age_holds (
        id TEXT PRIMARY KEY, listing_ids TEXT NOT NULL, rented_ids TEXT NOT NULL, available_ids TEXT NOT NULL,
        created_at REAL NOT NULL, notified_at REAL, resolved_at REAL, resolved_by INTEGER)""")


def _ids(value):
    try:
        out = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return []
    return [str(i) for i in out] if isinstance(out, list) else []


# ---- read side used by the stock page -----------------------------------------------------------------------------

def excluded_ids(conn, copies, now=None):
    """Listing ids the stock page must not show: a copy hidden for its age that is still due, and every copy of a
    home held for conflicting answers. A missing table (old database) hides nothing (R14)."""
    from db import today
    out = set()
    try:
        hidden = {r[0] for r in conn.execute(
            "SELECT listing_id FROM kho_age_asks WHERE closed_at IS NULL AND hidden_at IS NOT NULL")}
        if hidden:
            for _, listing in copies:
                if listing["id"] in hidden and today.listing_needs_refresh(listing, now) is not None:
                    out.add(listing["id"])
        for (raw,) in conn.execute("SELECT listing_ids FROM kho_age_holds WHERE resolved_at IS NULL"):
            out.update(_ids(raw))
    except sqlite3.OperationalError:
        return set()
    return out


# ---- tick ---------------------------------------------------------------------------------------------------------

def _freshness(listing):
    for key in ("confirmed_at", "updated_at", "created_at"):
        if listing.get(key) is not None:
            return listing[key]
    return 0


def _detect_holds(conn, path, now, by_id):
    """Holds to create (rows) for every home where a broker says rented and another says available (spec 9.4)."""
    from db import same_unit
    from db.listings import _listing_dict
    if not by_id:
        return []
    rented = {}
    for row in conn.execute("SELECT * FROM tg_listings WHERE status='rented' AND updated_at>=?"
                            " AND photo_hashes IS NOT NULL AND photo_hashes NOT IN ('', '{}', 'null')",
                            (now - CONFLICT_WINDOW_DAYS * DAY,)).fetchall():
        rented[row["id"]] = (row["broker_id"], _listing_dict(row))
    if not rented:
        return []
    ids = list(dict.fromkeys([*by_id, *rented]))
    made = []
    for group in same_unit.same_unit_groups(ids, path, human_labels=True):
        if len(group) < 2:
            continue
        r_items = [rented[i] for i in group if i in rented]
        k_items = [by_id[i] for i in group if i in by_id]
        pairs = [(r, k) for r in r_items for k in k_items
                 if r[0] != k[0] and abs(_freshness(r[1]) - _freshness(k[1])) <= CONFLICT_WINDOW_DAYS * DAY + _EPS]
        if not pairs:
            continue
        hold_id = "h_" + hashlib.sha1(",".join(sorted(group)).encode()).hexdigest()[:12]
        made.append((hold_id, json.dumps(sorted(group)), json.dumps(sorted({r[1]["id"] for r, _ in pairs})),
                     json.dumps(sorted({k[1]["id"] for _, k in pairs})), now))
    return made


def _hold_line(conn, hold):
    """'11,5tr · 2PN · 65m² · Hải Châu' of the copy that was on the kho (no street, phone or broker name)."""
    from db import kho_review
    ids = _ids(hold["available_ids"]) or _ids(hold["listing_ids"])
    listings = kho_review._load(conn, set(ids))
    items = sorted((listings[i] for i in ids if i in listings),
                   key=lambda l: ((l.get("parsed") or {}).get("price_vnd") or 0, l["id"]))
    return kho_review.side_text(items[0]) if items else ""


def _broker_count(conn, ids):
    ids = list(ids)
    if not ids:
        return 0
    marks = ",".join("?" * len(ids))
    return conn.execute("SELECT COUNT(DISTINCT broker_id) FROM tg_listings WHERE id IN (%s)" % marks, ids).fetchone()[0]


def _notify_holds(path, now):
    """Tell Khanh once per hold through the ops bot; a failed send is tried again on the next tick."""
    from db import kho_review
    base = str(getattr(config, "WEBAPP_URL", "") or "")
    if not config.is_admin(getattr(config, "ADMIN_TELEGRAM_ID", 0)) or not base.startswith("https://"):
        return 0
    with closing(connect(path)) as conn:
        holds = conn.execute("SELECT * FROM kho_age_holds WHERE notified_at IS NULL AND resolved_at IS NULL"
                             " ORDER BY created_at, id").fetchall()
        todo = [(h["id"], "Kho: một căn bị báo trái nhau (%s). %d môi giới báo Đã thuê, %d môi giới báo Còn trống."
                 " Căn đã ẩn khỏi kho." % (_hold_line(conn, h), _broker_count(conn, _ids(h["rented_ids"])),
                                           _broker_count(conn, _ids(h["available_ids"])))) for h in holds]
    sent = 0
    for hold_id, text in todo:
        if kho_review.send_via_ops(text, BUTTON_TEXT, base.rstrip("/") + KHOAGE_PATH):
            with closing(connect(path)) as conn:
                conn.execute("UPDATE kho_age_holds SET notified_at=? WHERE id=?", (now, hold_id))
                conn.commit()
            sent += 1
    return sent


def tick(path=None, now=None):
    """One pass of the age rules (spec 9.3 and 9.4). Idempotent: running it twice at the same time changes nothing."""
    from db import notify, public_stock, today
    now = _now(now)
    out = {"asked": 0, "reminded": 0, "hidden": 0, "closed": 0, "holds": 0, "holds_notified": 0}
    remind = {}
    with closing(connect(path)) as conn:
        migrate(conn)
        copies = public_stock.kho_copies(conn, path, now, include_hidden=True)
        by_id = {listing["id"]: (broker_id, listing) for broker_id, listing in copies}
        asks = {r["listing_id"]: r for r in conn.execute("SELECT * FROM kho_age_asks WHERE closed_at IS NULL")}
        conn.execute("BEGIN IMMEDIATE")
        for listing_id, (broker_id, listing) in by_id.items():
            ask = asks.get(listing_id)
            if today.listing_needs_refresh(listing, now) is None:
                if ask:
                    conn.execute("UPDATE kho_age_asks SET closed_at=?, closed_reason='confirmed' WHERE listing_id=?",
                                 (now, listing_id))
                    out["closed"] += 1
                continue
            if ask is None:
                conn.execute("INSERT OR REPLACE INTO kho_age_asks(listing_id, broker_id, asked_at) VALUES (?,?,?)",
                             (listing_id, broker_id, now))
                out["asked"] += 1
            elif ask["hidden_at"] is None:
                if ask["reminded_at"] is None:
                    if now - ask["asked_at"] >= REMIND_AFTER_DAYS * DAY - _EPS:
                        remind.setdefault(broker_id, []).append(listing_id)
                elif now - ask["reminded_at"] >= HIDE_AFTER_DAYS * DAY - _EPS:
                    conn.execute("UPDATE kho_age_asks SET hidden_at=? WHERE listing_id=?", (now, listing_id))
                    out["hidden"] += 1
        for listing_id, ask in asks.items():
            if listing_id not in by_id:
                row = conn.execute("SELECT status FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
                conn.execute("UPDATE kho_age_asks SET closed_at=?, closed_reason=? WHERE listing_id=?",
                             (now, "rented" if row and row["status"] == "rented" else "left_kho", listing_id))
                out["closed"] += 1
        conn.commit()
        new_holds = _detect_holds(conn, path, now, by_id)      # reads other connections: outside the write lock
        conn.execute("BEGIN IMMEDIATE")
        for row in new_holds:
            out["holds"] += conn.execute(
                "INSERT OR IGNORE INTO kho_age_holds(id, listing_ids, rented_ids, available_ids, created_at)"
                " VALUES (?,?,?,?,?)", row).rowcount
        for row in conn.execute("SELECT id, listing_ids FROM kho_age_holds WHERE resolved_at IS NULL").fetchall():
            if not any(i in by_id for i in _ids(row["listing_ids"])):          # no live copy left: the hold is over
                conn.execute("UPDATE kho_age_holds SET resolved_at=? WHERE id=?", (now, row["id"]))
        conn.commit()
    for broker_id, listing_ids in sorted(remind.items()):
        notify.queue_notification("kho_stale_remind", payload={"broker_id": broker_id, "listing_ids": listing_ids},
                                  path=path)
        with closing(connect(path)) as conn:
            marks = ",".join("?" * len(listing_ids))
            conn.execute("UPDATE kho_age_asks SET reminded_at=? WHERE closed_at IS NULL AND listing_id IN (%s)" % marks,
                         [now, *listing_ids])
            conn.commit()
        out["reminded"] += len(listing_ids)
    out["holds_notified"] = _notify_holds(path, now)
    return out


# ---- admin reads --------------------------------------------------------------------------------------------------

def _bucket(days):
    return "le7" if days <= 7 else "d8_14" if days <= 14 else "d15_30" if days <= 30 else "gt30"


def dashboard(path=None, now=None):
    """GET /api/admin/khoage (spec 9.5)."""
    from db import kho_review, public_stock, today
    now = _now(now)
    with closing(connect(path)) as conn:
        migrate(conn)
        copies = public_stock.kho_copies(conn, path, now, include_hidden=True)
        by_id = {listing["id"]: (broker_id, listing) for broker_id, listing in copies}
        asks = conn.execute("SELECT * FROM kho_age_asks WHERE closed_at IS NULL").fetchall()
        holds = conn.execute("SELECT * FROM kho_age_holds ORDER BY created_at, id").fetchall()
        buckets = {"le7": 0, "d8_14": 0, "d15_30": 0, "gt30": 0}
        for _, listing in copies:
            buckets[_bucket(today.listing_age_days(listing, now))] += 1
        waiting = will_hide = hidden = 0
        asking = []
        for ask in asks:
            held = by_id.get(ask["listing_id"])
            if held is None or today.listing_needs_refresh(held[1], now) is None:
                continue
            if ask["hidden_at"] is not None:
                state, left = "hidden", 0
                hidden += 1
            elif ask["reminded_at"] is not None:
                state, left = "reminded", HIDE_AFTER_DAYS - (now - ask["reminded_at"]) / DAY
                will_hide += 1
            else:
                state, left = "new", REMIND_AFTER_DAYS + HIDE_AFTER_DAYS - (now - ask["asked_at"]) / DAY
                waiting += 1
            listing = held[1]
            asking.append({"unit_id": listing["id"], "line": kho_review.side_text(listing),
                           "age_days": today.listing_age_days(listing, now), "asked": ask["asked_at"],
                           "confirmed": listing.get("confirmed_at"), "state": state,
                           "hide_in_days": max(0, int(-(-left // 1)))})
        asking.sort(key=lambda r: (r["hide_in_days"], r["unit_id"]))
        open_holds = [h for h in holds if h["resolved_at"] is None]
        hold_rows = [{"id": h["id"], "line": _hold_line(conn, h), "created_at": h["created_at"],
                      "notified": h["notified_at"] is not None,
                      "rented": _broker_count(conn, _ids(h["rented_ids"])),
                      "available": _broker_count(conn, _ids(h["available_ids"]))} for h in open_holds]
    return {"threshold_days": threshold_days(), "buckets": buckets, "waiting": waiting, "will_hide": will_hide,
            "hidden_stale": hidden, "held_homes": len(open_holds),
            "held_30d": sum(1 for h in holds if h["created_at"] >= now - 30 * DAY),
            "holds": hold_rows, "asking": asking}


def _vn_day(ts):
    import datetime as dt
    return (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=ts + 7 * 3600)).strftime("%Y-%m-%d")


def stock_numbers(path=None, now=None):
    """GET /api/admin/khostock: homes = copies - merged_copies + merged_groups (spec 9.5)."""
    import os
    from db import kho_review, public_stock, unit_pick
    now = _now(now)
    with closing(connect(path)) as conn:
        copies = public_stock.kho_copies(conn, path, now)
        open_groups = kho_review._groups(conn)
        try:
            labels = [r[0] for r in conn.execute(
                "SELECT label FROM kho_review_labels WHERE superseded_at IS NULL").fetchall()]
            meta = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM kho_review_meta")}
        except sqlite3.OperationalError:
            labels, meta = [], {}
    units = unit_pick.lowest_price_units(copies, path=path, human_labels=True)
    merged = [u for u in units if len(u["copies"]) >= 2]
    merged_copies = sum(len(u["copies"]) for u in merged)
    days = [_vn_day(now - (13 - i) * DAY) for i in range(14)]
    per_day = dict.fromkeys(days, 0)
    for _, listing in copies:
        day = _vn_day(listing.get("created_at") or 0)
        if day in per_day:
            per_day[day] += 1
    try:
        last_tick = float(meta.get("last_tick_at")) if meta.get("last_tick_at") else None
    except ValueError:
        last_tick = None
    pairs = sum(len(rows) for _, rows in open_groups)
    oldest = min((g["first_seen"] for g, _ in open_groups), default=None)
    return {"copies": len(copies), "homes": len(copies) - merged_copies + len(merged),
            "merged_groups": len(merged), "merged_copies": merged_copies,
            "merge_rate": round(merged_copies / len(copies), 2) if copies else 0,
            "open_pairs": pairs, "open_groups": len(open_groups),
            "oldest_days": int((now - oldest) // DAY) if oldest is not None else 0,
            "labeled": sum(1 for x in labels if x in ("same", "different")),
            "labeled_same": sum(1 for x in labels if x == "same"),
            "labeled_different": sum(1 for x in labels if x == "different"),
            "new_14d": [per_day[d] for d in days], "last_tick_at": last_tick,
            "ops_ready": bool(os.environ.get("OPS_BOT_TOKEN", "").strip())}


def hold_action(admin_id, hold_id, action, path=None, now=None):
    """POST /api/admin/khoage/hold {"id", "action": "show"}: Khanh lets the home back onto the kho."""
    now = _now(now)
    if not config.is_admin(admin_id):
        raise _err("not_admin", "Trang này chỉ dành cho quản trị.", 403)
    if action != "show":
        raise _err("bad_request", "Hành động không hợp lệ.")
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT resolved_at FROM kho_age_holds WHERE id=?", (str(hold_id or ""),)).fetchone()
        if row is None:
            raise _err("not_found", "Không tìm thấy căn đang giữ này.", 404)
        if row["resolved_at"] is None:
            conn.execute("UPDATE kho_age_holds SET resolved_at=?, resolved_by=? WHERE id=?",
                         (now, admin_id, str(hold_id)))
            conn.commit()
    return {"ok": True, "id": str(hold_id), "action": "show"}
