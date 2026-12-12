"""DEALGAP: two report-only OPSACT money signals. Spec: docs/design/dealgap-spec-2026-12-01.md.

`deal_gap`: the renter said "deposited" (DEAL30) or "may_close" (S9) about a home 3+ days ago and the broker the
renter dealt with has no deal for that home. `deal_trace`: a TrueNest-booked viewing, then the home went to
rented / deleted / expired within 30 days (and 24 h ago), and still no deal. Neither creates a deal, changes a fee or
a status. One alert at most per (request, home): deal_gap wins; whichever was raised first stays.
"""
import json
import sqlite3
from contextlib import closing
from urllib.parse import quote

from core import config
from db import listing_rules
from db import vntime
from db.brokers import broker_pronoun
from db.core import connect

DAY = 86400
GAP_AFTER = 3 * DAY
TRACE_WINDOW = 30 * DAY
TRACE_GRACE = DAY
POSITIVE = {"deposited": "deposited", "may_close": "may_close"}
KIND_VI = {"deposited": "đã cọc", "may_close": "có thể chốt"}
STATUS_VI = {"rented": "Đã thuê", "deleted": "Đã xóa", "expired": "Hết hạn"}
VIRTUAL_PREFIX = "renter-client:"


MARK = "deal_signals_since"


def _since(now, path):
    """Khanh 01/12: only words and status changes from the moment the signals were switched on count."""
    from db import ops_act as store
    return store.signal_mark(MARK, now, path=path)


def _name(broker_id, path, names):
    """Broker display name, read once per reader call (`names` is that call's cache)."""
    if broker_id not in names:
        import db
        broker = db.get_broker(broker_id, path=path) or {}
        names[broker_id] = str(broker.get("display_name") or broker.get("username") or broker_id)
    return names[broker_id]


def _renter_name(raw):
    """Renter name as the renter-bot request holds it (same source as renter_debrief._broker_summary); "" when empty."""
    return " ".join(str(raw or "").split())


def _who(d, capital=False):
    """"khách Hoa", or just "khách" when the renter left no name (never "khách khách")."""
    word = "Khách" if capital else "khách"
    return f"{word} {d['renter']}" if d.get("renter") else word


def _label(conn, listing_id):
    row = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    try:
        return listing_rules.listing_display_name(json.loads(row["parsed"] or "{}")) if row else ""
    except (TypeError, ValueError):
        return ""


def _has_deal(conn, broker_id, listing_id, request_created):
    return conn.execute("SELECT 1 FROM deals WHERE listing_id=? AND broker_id=? AND created_at>=? LIMIT 1",
                        (listing_id, broker_id, request_created)).fetchone() is not None


def _own_card(cid):
    return cid if cid and not str(cid).startswith(VIRTUAL_PREFIX) else None


def _broker_client(conn, request_id, broker_id):
    row = conn.execute("SELECT client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                       (request_id, broker_id)).fetchone()
    return _own_card(row["client_id"]) if row else None


def _alert_exists(conn, signal, request_id, listing_id):
    """A non-stale alert of `signal` for this pair (open, done, dismissed...)."""
    try:
        return conn.execute("SELECT 1 FROM ops_alerts WHERE key=? AND status<>'stale'",
                            (f"{signal}:{request_id}:{listing_id}",)).fetchone() is not None
    except sqlite3.OperationalError:
        return False


# ------------------------------------------------------------------ deal_gap

def _gap_rows(conn, now, since):
    """[(request_id, listing_id, kind, at, broker_id, request row)] that qualify for deal_gap (no names, no labels)."""
    rows = list(conn.execute("SELECT request_id, listing_id, answer AS word, answered_at AS at, NULL AS broker_id "
                             "FROM renter_deal_checks"))
    rows += list(conn.execute("SELECT request_id, listing_id, verdict AS word, updated_at AS at, broker_id "
                              "FROM renter_debrief"))
    rows.sort(key=lambda r: r["at"] or 0)
    words = {}
    for r in rows:                           # the latest word per (request, home) is the one that counts
        words[(r["request_id"], r["listing_id"])] = r
    out = []
    for (request_id, listing_id), r in sorted(words.items()):
        kind = POSITIVE.get(r["word"])
        if not kind or now - r["at"] <= GAP_AFTER or r["at"] < since:
            continue
        req = conn.execute("SELECT name, created_at FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not req:
            continue
        broker_id = r["broker_id"]
        if kind == "deposited" or not broker_id:
            sl = conn.execute("SELECT broker_id FROM renter_shortlist WHERE request_id=? AND listing_id=? "
                              "AND broker_id>0 ORDER BY created_at, broker_id LIMIT 1",
                              (request_id, listing_id)).fetchone()
            broker_id = sl["broker_id"] if sl else None
        if not broker_id or broker_id <= 0:
            continue
        if _has_deal(conn, broker_id, listing_id, req["created_at"]):
            continue
        out.append((request_id, listing_id, kind, r["at"], broker_id, req))
    return out


def _gap_items(conn, now, path, since):
    names = {}
    return [{"key": f"deal_gap:{request_id}:{listing_id}", "signal": "deal_gap",
             "target": f"{request_id}:{listing_id}",
             "data": {"request_id": request_id, "listing_id": listing_id, "broker_id": broker_id,
                      "kind": kind, "renter": _renter_name(req["name"]), "label": _label(conn, listing_id),
                      "broker_name": _name(broker_id, path, names), "at": at,
                      "days": int((now - at) // DAY),
                      "client_id": _broker_client(conn, request_id, broker_id)}}
            for request_id, listing_id, kind, at, broker_id, req in _gap_rows(conn, now, since)]


def deal_gap(now, path=None):
    since = _since(now, path)
    with closing(connect(path)) as conn:
        try:
            items = _gap_items(conn, now, path, since)
        except sqlite3.OperationalError:
            return []
        return [i for i in items
                if not _alert_exists(conn, "deal_trace", i["data"]["request_id"], i["data"]["listing_id"])]


# ------------------------------------------------------------------ deal_trace

def _trace_items(conn, now, path, since):
    out, seen, names = [], set(), {}
    rows = conn.execute(
        "SELECT i.request_id, i.broker_id, i.client_id, v.id AS viewing_id, v.scheduled_at, v.listing_ids, "
        "v.listing_id AS one, r.name, r.created_at AS req_created "
        "FROM renter_contact_intents i JOIN viewings v ON v.id=i.viewing_id "
        "JOIN renter_requests r ON r.id=i.request_id "
        "WHERE i.status='booked' AND i.contact_released_at IS NOT NULL AND v.status<>'cancelled' "
        "AND v.broker_id=i.broker_id AND v.scheduled_at<=? ORDER BY v.scheduled_at, i.request_id",
        (now,)).fetchall()
    for r in rows:
        try:
            ids = list(json.loads(r["listing_ids"] or "[]"))
        except (TypeError, ValueError):
            ids = []
        if r["one"] and r["one"] not in ids:
            ids.append(r["one"])
        for listing_id in ids:
            if (r["request_id"], listing_id) in seen:
                continue
            ev = conn.execute(
                "SELECT new_status, created_at FROM tg_events WHERE listing_id=? "
                "AND new_status IN ('rented','deleted','expired') AND created_at>=? AND created_at<=? "
                "AND created_at<=? AND created_at>=? ORDER BY created_at, id LIMIT 1",
                (listing_id, r["scheduled_at"], r["scheduled_at"] + TRACE_WINDOW, now - TRACE_GRACE,
                 since)).fetchone()
            if not ev or _has_deal(conn, r["broker_id"], listing_id, r["req_created"]):
                continue
            seen.add((r["request_id"], listing_id))
            out.append({"key": f"deal_trace:{r['request_id']}:{listing_id}", "signal": "deal_trace",
                        "target": f"{r['request_id']}:{listing_id}",
                        "data": {"request_id": r["request_id"], "listing_id": listing_id,
                                 "broker_id": r["broker_id"], "viewing_id": r["viewing_id"],
                                 "status": ev["new_status"], "renter": _renter_name(r["name"]),
                                 "label": _label(conn, listing_id), "broker_name": _name(r["broker_id"], path, names),
                                 "viewed_at": r["scheduled_at"], "changed_at": ev["created_at"],
                                 "days": int((ev["created_at"] - r["scheduled_at"]) // DAY),
                                 "client_id": _own_card(r["client_id"])}})
    return out


def deal_trace(now, path=None):
    since = _since(now, path)
    with closing(connect(path)) as conn:
        try:
            items = _trace_items(conn, now, path, since)
            gap_now = {(row[0], row[1]) for row in _gap_rows(conn, now, since)} if items else set()
        except sqlite3.OperationalError:
            return []
        out = []
        for i in items:
            req, lid = i["data"]["request_id"], i["data"]["listing_id"]
            if _alert_exists(conn, "deal_gap", req, lid):
                continue                      # the renter's own word was reported first
            if (req, lid) in gap_now and not _alert_exists(conn, "deal_trace", req, lid):
                continue                      # both hold in one scan: deal_gap wins
            out.append(i)
        return out


# ------------------------------------------------------------------ price_drop (FEERENT 3)

PRICE_MARK = "price_drop_since"


def price_drop(now, path=None):
    """One alert per deal whose home was cut in price after the TrueNest renter opened it (db.deal_price_flags)."""
    from db import deal_price_flags, ops_act as store
    since = store.signal_mark(PRICE_MARK, now, path=path)
    names = {}
    with closing(connect(path)) as conn:
        try:
            rows = deal_price_flags.flags(since, path=path)
            out = []
            for r in rows:
                req = conn.execute("SELECT name FROM renter_requests WHERE id=?", (r["request_id"],)).fetchone()
                data = {"deal_id": r["deal_id"], "listing_id": r["listing_id"],
                                     "broker_id": r["broker_id"], "request_id": r["request_id"],
                                     "price_open_vnd": r["price_open_vnd"], "price_deal_vnd": r["price_deal_vnd"],
                                     "renter": _renter_name(req["name"]) if req else "",
                                     "label": _label(conn, r["listing_id"]),
                                     "broker_name": _name(r["broker_id"], path, names), "at": r["at"]}
                out.append({"key": f"price_drop:{r['deal_id']}", "signal": "price_drop", "target": r["deal_id"],
                            "data": data, **data})      # fields also flat: readers and tests read item["deal_id"]
        except sqlite3.OperationalError:
            return []
    return out


READERS = (deal_gap, deal_trace, price_drop)


# ------------------------------------------------------------------ texts, buttons, reminder

def _text_gap(d):
    return (f"🤝 {_who(d, True)} báo {KIND_VI[d['kind']]} căn {d['label']} của {d['broker_name']} từ "
            f"{vntime.fmt(d['at'])}, đã {d['days']} ngày mà chưa có deal.\n\n"
            "Nếu bỏ mặc: deal không được ghi, TrueNest mất phí của deal này.\n\n"
            "Nên làm: nhắc môi giới ghi deal.")


def _text_trace(d):
    return (f"🔎 Căn {d['label']} của {d['broker_name']} chuyển «{STATUS_VI[d['status']]}» ngày "
            f"{vntime.fmt(d['changed_at'])}, {d['days']} ngày sau buổi xem với {_who(d)} "
            f"(khách TrueNest, xem ngày {vntime.fmt(d['viewed_at'])}), mà chưa có deal.\n\n"
            "Nếu bỏ mặc: khách có thể đã thuê căn này mà deal không được ghi, TrueNest mất phí.\n\n"
            "Nên làm: nhắc môi giới ghi deal.")


def timeline_url(data):
    """PAIRLOG: the admin screen of this alert's renter/broker pair, or "" when no https app address is set."""
    url = str(getattr(config, "WEBAPP_URL", "") or "")
    if not url.startswith("https://") or not data.get("request_id") or not data.get("broker_id"):
        return ""
    return "%s/v3/admin/timeline/%s/%s" % (url.rstrip("/"), quote(str(data["request_id"]), safe=""), int(data["broker_id"]))


def _labels(data):
    out = [("Nhắc ghi deal", "remind")]
    url = timeline_url(data)
    if url:
        out.append(("Xem dòng thời gian", {"web_app": {"url": url}}))
    from db import admin_brokers
    return out + admin_brokers.view_button(data)


def _vnd(value):
    return f"{int(value):,}".replace(",", ".") + " ₫"


def _text_price_drop(d):
    return (f"Giá hạ sau khi khách mở căn: {d['label']} của {d['broker_name']}, {_who(d)}. "
            f"Lúc khách mở: {_vnd(d['price_open_vnd'])} · lúc ghi deal: {_vnd(d['price_deal_vnd'])}.")


def _labels_price_drop(data):
    url = timeline_url(data)
    return [("Xem dòng thời gian", {"web_app": {"url": url}})] if url else []


def _payload(d, text):
    payload = {"broker_id": d["broker_id"], "text": text, "parse_mode": None, "button": "deal_new",
               "listing_id": d["listing_id"]}
    if d.get("client_id"):
        payload["client_id"] = d["client_id"]
    return {"ok": True, "kind": "remind", "text": "Đã xếp gửi", "notice": payload, "confirm_text": text}


def _remind_gap(d, actor, now, path):
    pn = broker_pronoun(d["broker_id"], path=path)
    cap = pn[:1].upper() + pn[1:]
    text = (f"{cap} ơi, {_who(d)} báo {KIND_VI[d['kind']]} căn {d['label']} từ ngày "
            f"{vntime.fmt(d['at'])} ạ.\n{cap} ghi giao dịch cho căn này trong app giúp em nhé.")
    return _payload(d, text)


def _remind_trace(d, actor, now, path):
    pn = broker_pronoun(d["broker_id"], path=path)
    cap = pn[:1].upper() + pn[1:]
    text = (f"{cap} ơi, căn {d['label']} đã chuyển «{STATUS_VI[d['status']]}» sau buổi xem ngày "
            f"{vntime.fmt(d['viewed_at'])} với {_who(d)} ạ.\n"
            f"Nếu khách đã thuê căn này, {pn} ghi giao dịch trong app giúp em nhé.")
    return _payload(d, text)


TEXTS = {"deal_gap": _text_gap, "deal_trace": _text_trace, "price_drop": _text_price_drop}
LABELS = {"deal_gap": _labels, "deal_trace": _labels, "price_drop": _labels_price_drop}
ACTIONS = {
    ("deal_gap", "remind"): {"run": _remind_gap, "confirm": True, "undo": None, "undo_label": None},
    ("deal_trace", "remind"): {"run": _remind_trace, "confirm": True, "undo": None, "undo_label": None},
}
