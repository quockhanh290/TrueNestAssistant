"""OPSLOG (Khanh 06/12): read-only «Nhật ký vận hành» of the admin mini app.

One list built from the tables that already exist, read at request time (nothing copied):
  a<id>  ops_alerts (+ ops_action_log)      signals with buttons of account.ops_act.scan
  e<id>  ops_events                         messages of tgkit.admin_notify, incidents, renter page /s/ errors
  p<id>  pilot_errors                       bot / webapp / AI / outbox failures, tied to a broker when known
  f<id>  ai_failures                        failed AI calls (kept 2 days by ai.ai_health)
  o<rowid> outbox_drop_events               web->bot messages of an unknown kind, dropped (one row per kind and day)
An ops_events row that only mirrors an alert message (ref "alert:<id>") or closes an incident (kind "resolve") is not
an event of its own: it shows in the tab «Tin đã gửi» and in the detail of the event it belongs to.

Never returned: broker message text (intake_events), bill images, tokens (db.logsetup.redact), full phone numbers.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import time
from contextlib import closing

from db import ops_events
from db import vntime
from db.core import connect

log = logging.getLogger(__name__)

LEVELS = ops_events.LEVELS
SOURCES = ops_events.SOURCES
TABS = ("open", "all", "mg", "sent")
SINCE = {"1h": 3600, "7d": 7 * 86400, "30d": 30 * 86400}     # "today" = since 00:00 Vietnam time; "" = any time
PER_SOURCE = 1000          # newest rows read from each table before merging
RELATED_WINDOW = 600       # «cùng môi giới, ±10 phút»
RELATED_MAX = 5

# ------------------------------------------------------------------ signal -> source / level (ops_alerts)
_SIGNAL_SOURCE = {
    "bridge_conn": "bridge", "bridge_session": "bridge", "bridge_service": "bridge", "bridge_tunnel": "bridge",
    "web_slow": "web", "web_5xx": "web", "webapp_dev": "web",
    "queue_stuck": "outbox", "outbox_unknown_kind": "outbox",
    "broker_blocked_bot": "bot", "spam_lock": "bot", "report_fake": "bot", "report_wait": "bot",
    "photo_fail": "bot", "deal_gap": "bot", "deal_trace": "bot", "price_drop": "bot",
    "ai_spend": "ai", "ai_cap": "ai", "ai_new_broker": "ai", "ai_share": "ai", "ai_broken": "ai", "ai_fail": "ai",
    "bill_wait": "money", "premium_wait": "money", "premium_due": "money", "fee_overdue": "money",
    "maps_usage": "money",
    "kho_wait": "kho",
}
_SIGNAL_LEVEL = {
    "web_5xx": "crit", "ai_cap": "crit", "ai_broken": "crit", "restore_fail": "crit", "service_silent": "crit",
    "ssh_login": "crit", "admin_stranger": "crit", "cred_bad": "crit",
    "bridge_conn": "error", "bridge_session": "error", "bridge_service": "error", "bridge_tunnel": "error",
    "deploy_fail": "error", "ai_fail": "error", "photo_fail": "error", "login_probe": "error",
    "ssh_password": "error", "webapp_dev": "error", "queue_stuck": "error", "outbox_unknown_kind": "error",
}
_ALERT_STATE = {"open": "open", "acting": "open", "done": "done", "dismissed": "skip", "stale": "done"}
# pilot_errors.source -> (source, level)
_PILOT = {"bot": ("bot", "error"), "webapp": ("web", "error"), "ai": ("ai", "warn"), "outbox": ("outbox", "warn")}


def _rows(conn, sql, args=()):
    try:
        return [dict(r) for r in conn.execute(sql, tuple(args))]
    except sqlite3.OperationalError as exc:
        if "no such table" in str(exc).lower() or "no such column" in str(exc).lower():
            return []
        raise


def _data(raw):
    try:
        value = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _bid(value):
    if isinstance(value, bool):
        return None
    try:
        v = int(value)
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None


def _texts():
    try:
        from account import ops_act
        return ops_act._registries()[1]
    except Exception:  # noqa: BLE001
        return {}


def alert_text(signal, data, texts=None):
    """The full message text of an alert, masked; "" when the signal has no text any more."""
    texts = _texts() if texts is None else texts
    fn = texts.get(signal)
    if fn is None:
        return ""
    try:
        return ops_events.mask(fn(data))
    except Exception:  # noqa: BLE001 - an old row whose data no longer fits the text
        return ""


# ------------------------------------------------------------------ one event per row
def _ev(eid, at, level, source, kind, title, broker_id, state, **extra):
    out = {"id": eid, "at": float(at or 0), "level": level, "source": source, "kind": kind or "",
           "title": title or "", "broker_id": broker_id, "state": state}
    out.update(extra)
    return out


def _from_alert(r, texts):
    data = _data(r.get("data"))
    signal = r.get("signal") or ""
    title = ops_events.title_of(alert_text(signal, data, texts)) or signal
    return _ev("a%d" % r["id"], r.get("created_at"), _SIGNAL_LEVEL.get(signal, "warn"),
               _SIGNAL_SOURCE.get(signal, "system"), signal, title, _bid(data.get("broker_id")),
               _ALERT_STATE.get(r.get("status") or "open", "open"))


def _from_event(r, resolved_refs):
    state = None
    if r.get("kind") == "incident" and r.get("ref"):
        state = "done" if r["ref"] in resolved_refs.get(r["id"], ()) else "open"
    return _ev("e%d" % r["id"], r["at"], r["level"], r["source"], r.get("kind"), r.get("title"), r.get("broker_id"),
               state)


def _from_pilot(r):
    source, level = _PILOT.get(r.get("source"), ("system", "error"))
    if r.get("source") == "webapp" and str(r.get("kind") or "").startswith("5"):
        level = "error"
    title = " · ".join(x for x in (r.get("step"), r.get("kind")) if x) or r.get("source") or ""
    return _ev("p%d" % r["id"], r["at"], level, source, r.get("kind"), ops_events.mask(title)[:120],
               r.get("broker_id"), None)


def _from_ai_failure(r):
    title = "AI %s · %s%s" % (r.get("module") or "?", r.get("kind") or "?",
                              (" · %s" % r["status"]) if r.get("status") else "")
    return _ev("f%d" % r["id"], r["at"], "error", "ai", r.get("kind"), title, None, None)


def _from_drop(r):
    title = "outbox · %s · %s lần" % (str(r.get("kind") or "?")[:40], int(r.get("n") or 0))
    return _ev("o%d" % r["rid"], r.get("first_at"), "warn", "outbox", r.get("kind"), title, None, None)


def _resolved(conn, incidents):
    """{incident row id: {ref}} when a resolve row with the same ref came after it."""
    out = {}
    refs = sorted({r["ref"] for r in incidents if r.get("ref")})
    if not refs:
        return out
    marks = ",".join("?" for _ in refs)
    closes = _rows(conn, "SELECT ref, at FROM ops_events WHERE kind='resolve' AND ref IN (%s)" % marks, refs)
    for r in incidents:
        if any(c["ref"] == r["ref"] and c["at"] >= r["at"] for c in closes):
            out[r["id"]] = {r["ref"]}
    return out


def events(conn, since=None):
    """Every event (newest first), each source cut to its PER_SOURCE newest rows."""
    since = float(since or 0)
    texts = _texts()
    out = []
    for r in _rows(conn, "SELECT * FROM ops_alerts WHERE created_at >= ? ORDER BY created_at DESC LIMIT ?",
                   (since, PER_SOURCE)):
        out.append(_from_alert(r, texts))
    own = _rows(conn, "SELECT * FROM ops_events WHERE at >= ? AND ref NOT LIKE 'alert:%' AND kind != 'resolve'"
                      " ORDER BY at DESC LIMIT ?", (since, PER_SOURCE))
    resolved = _resolved(conn, [r for r in own if r.get("kind") == "incident"])
    out.extend(_from_event(r, resolved) for r in own)
    out.extend(_from_pilot(r) for r in _rows(
        conn, "SELECT * FROM pilot_errors WHERE at >= ? ORDER BY at DESC LIMIT ?", (since, PER_SOURCE)))
    out.extend(_from_ai_failure(r) for r in _rows(
        conn, "SELECT * FROM ai_failures WHERE at >= ? ORDER BY at DESC LIMIT ?", (since, PER_SOURCE)))
    out.extend(_from_drop(r) for r in _rows(
        conn, "SELECT rowid AS rid, * FROM outbox_drop_events WHERE first_at >= ? ORDER BY first_at DESC LIMIT ?",
        (since, PER_SOURCE)))
    out.sort(key=lambda e: (-e["at"], e["id"]))
    return out


# ------------------------------------------------------------------ filters
def parse_filters(q):
    """(filters, None) or (None, field name) for a bad value. Empty = no filter."""
    q = q or {}
    f = {"level": str(q.get("level") or ""), "source": str(q.get("source") or ""),
         "broker": str(q.get("broker") or ""), "since": str(q.get("since") or ""),
         "result": str(q.get("result") or "")}       # tab «Tin đã gửi» only: ok | fail
    if f["level"] and f["level"] not in LEVELS:
        return None, "level"
    if f["source"] and f["source"] not in SOURCES:
        return None, "source"
    if f["broker"] and f["broker"] != "none" and not _bid(f["broker"]):
        return None, "broker"
    if f["since"] and f["since"] not in SINCE and f["since"] != "today":
        return None, "since"
    if f["result"] and f["result"] not in ("ok", "fail"):
        return None, "result"
    return f, None


def since_ts(code, now):
    if code == "today":
        return vntime.to_ts(vntime.from_ts(now).replace(hour=0, minute=0, second=0, microsecond=0))
    return now - SINCE[code] if code in SINCE else 0.0


def _match(e, f):
    if f["level"] and e["level"] != f["level"]:
        return False
    if f["source"] and e["source"] != f["source"]:
        return False
    if f["broker"] == "none":
        return e["broker_id"] is None
    if f["broker"]:
        return e["broker_id"] == int(f["broker"])
    return True


def _names(conn, ids):
    ids = sorted({i for i in ids if i})
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    rows = _rows(conn, "SELECT user_id, COALESCE(NULLIF(name,''), NULLIF(display_name,''), username) AS n"
                       " FROM brokers WHERE user_id IN (%s)" % marks, ids)
    return {r["user_id"]: ops_events.mask(r["n"] or "") for r in rows}


def _sent(conn, since, f, limit, offset):
    where, args = ["delivered IS NOT NULL", "at >= ?"], [since]
    if f["result"]:
        where.append("delivered = ?"); args.append(f["result"])
    if f["level"]:
        where.append("level = ?"); args.append(f["level"])
    if f["source"]:
        where.append("source = ?"); args.append(f["source"])
    if f["broker"] == "none":
        where.append("broker_id IS NULL")
    elif f["broker"]:
        where.append("broker_id = ?"); args.append(int(f["broker"]))
    rows = ops_events.rows(conn, " AND ".join(where), args, limit=offset + limit + 1)
    items = [{"id": "e%d" % r["id"], "at": r["at"], "level": r["level"], "source": r["source"],
              "title": r["title"], "text": r["detail"], "topic": r["topic"], "delivered": r["delivered"],
              "send_error": r["send_error"], "broker_id": r["broker_id"],
              "event_id": ("a" + r["ref"][6:]) if str(r["ref"]).startswith("alert:") else "e%d" % r["id"]}
             for r in rows]
    return items


def list_view(tab, q, now=None, path=None):
    """The list screen. Returns (body, None) or (None, bad field)."""
    if tab not in TABS:
        return None, "tab"
    f, bad = parse_filters(q)
    if bad:
        return None, bad
    try:
        limit = max(1, min(200, int((q or {}).get("limit") or 100)))
        offset = max(0, int((q or {}).get("offset") or 0))
    except (TypeError, ValueError):
        return None, "limit"
    now = float(time.time() if now is None else now)
    since = since_ts(f["since"], now)
    with closing(connect(path)) as conn:
        everything = [e for e in events(conn, since) if _match(e, f)]
        open_n = sum(1 for e in everything if e["state"] == "open")
        body = {"tab": tab, "filters": f, "open_count": open_n, "now": now}
        if tab == "sent":
            items = _sent(conn, since, f, limit, offset)
            body["total"] = None
        elif tab == "mg":
            groups = {}
            for e in everything:
                g = groups.setdefault(e["broker_id"], {"broker_id": e["broker_id"], "events": 0, "errors": 0,
                                                       "open": 0, "last_title": e["title"], "last_at": e["at"]})
                g["events"] += 1
                g["errors"] += int(e["level"] in ("error", "crit"))
                g["open"] += int(e["state"] == "open")
            system = groups.pop(None, None)
            items = sorted(groups.values(), key=lambda g: (-g["open"], -g["last_at"]))
            if system:
                items.insert(0, system)
            body["total"] = len(items)
        else:
            items = [e for e in everything if tab == "all" or e["state"] == "open"]
            body["total"] = len(items)
        page = items[offset:offset + limit]
        body["more"] = len(items) > offset + limit
        names = _names(conn, [i.get("broker_id") for i in page])
        for i in page:
            i["broker_name"] = names.get(i.get("broker_id")) if i.get("broker_id") else None
        body["items"] = page
    return body, None


# ------------------------------------------------------------------ detail
def _split(eid):
    eid = str(eid or "")
    if len(eid) < 2 or eid[0] not in "aepfo" or not eid[1:].isdigit():
        return None, None
    return eid[0], int(eid[1:])


def _messages(conn, ref=None, event_id=None):
    if event_id is not None:
        rows = ops_events.rows(conn, "id = ? AND delivered IS NOT NULL", (event_id,), limit=1)
    else:
        rows = ops_events.rows(conn, "ref = ? AND delivered IS NOT NULL", (ref,), limit=20)
    return [{"at": r["at"], "text": r["detail"], "topic": r["topic"], "delivered": r["delivered"],
             "send_error": r["send_error"], "kind": r["kind"]} for r in sorted(rows, key=lambda r: r["at"])]


def _kv(pairs):
    return [{"k": k, "v": ops_events.mask(v)[:300]} for k, v in pairs if v not in (None, "")]


def _button_labels(signal, data):
    """{action code: button label} of one alert, plus «Bỏ qua»; {} when the signal has no buttons any more."""
    out = {"dismiss": "Bỏ qua"}
    try:
        from account import ops_act
        fn = ops_act._registries()[2].get(signal)
        for label, code in (fn(data) if fn else ()):
            if isinstance(code, str):
                out[code] = label
    except Exception:  # noqa: BLE001
        pass
    return out


def _detail_alert(conn, n):
    rows = _rows(conn, "SELECT * FROM ops_alerts WHERE id = ?", (n,))
    if not rows:
        return None
    r = rows[0]
    texts = _texts()
    ev = _from_alert(r, texts)
    data = _data(r.get("data"))
    names = _button_labels(r.get("signal"), data)

    def label(code):
        code = str(code or "")
        return names.get(code[:-3] if code.endswith(".ok") else code, "")
    steps = [{"step": "created", "at": r.get("created_at")}]
    msgs = _messages(conn, ref="alert:%d" % n)
    for m in msgs:
        steps.append({"step": "notified", "at": m["at"], "delivered": m["delivered"], "topic": m["topic"]})
    if not msgs and (r.get("notified_at") or 0) > 0:
        steps.append({"step": "notified", "at": r["notified_at"], "delivered": "ok", "topic": None})
    for a in _rows(conn, "SELECT action, at, ok, result FROM ops_action_log WHERE alert_id = ? ORDER BY at, id", (n,)):
        steps.append({"step": "action", "at": a["at"], "action": a["action"], "label": label(a["action"]),
                      "ok": bool(a["ok"]), "result": a["result"]})
    status = r.get("status")
    if status in ("done", "dismissed") and r.get("decided_at"):
        steps.append({"step": "closed", "at": r["decided_at"], "how": "dismissed" if status == "dismissed" else "done",
                      "action": r.get("action"), "label": label(r.get("action"))})
    elif status == "stale":
        steps.append({"step": "closed", "at": None, "how": "auto"})
    if not msgs:
        text = alert_text(r.get("signal"), data, texts)
        if text and (r.get("notified_at") or 0) > 0:
            msgs = [{"at": r["notified_at"], "text": text[:ops_events.DETAIL_MAX], "topic": None, "delivered": "ok",
                     "send_error": "", "kind": "act"}]
    tech = _kv([("signal", r.get("signal")), ("key", r.get("key")), ("target", r.get("target"))])
    same = _rows(conn, "SELECT * FROM ops_alerts WHERE signal = ? AND id != ? ORDER BY created_at DESC LIMIT ?",
                 (r.get("signal"), n, RELATED_MAX))
    ev["related_kind"] = [_from_alert(x, texts) for x in same]
    ev.update(messages=msgs, tech=tech, steps=steps, request_id=data.get("request_id"))
    return ev


def _detail_event(conn, n):
    rows = ops_events.rows(conn, "id = ?", (n,), limit=1)
    if not rows:
        return None
    r = rows[0]
    if str(r.get("ref") or "").startswith("alert:"):
        return {"redirect": "a" + r["ref"][6:]}
    resolved = _resolved(conn, [r] if r.get("kind") == "incident" else [])
    ev = _from_event(r, resolved)
    steps = [{"step": "created", "at": r["at"]}]
    msgs = _messages(conn, event_id=n)
    if r.get("delivered"):
        steps.append({"step": "notified", "at": r["at"], "delivered": r["delivered"], "topic": r["topic"]})
    if r.get("kind") == "incident" and r.get("ref"):
        for c in ops_events.rows(conn, "kind = 'resolve' AND ref = ? AND at >= ?", (r["ref"], r["at"]), limit=1):
            steps.append({"step": "closed", "at": c["at"], "how": "auto"})
            msgs += _messages(conn, event_id=c["id"])
    if not msgs and r.get("detail"):
        tech_detail = r["detail"]
    else:
        tech_detail = ""
    ev["tech"] = _kv([("kind", r.get("kind")), ("ref", r.get("ref")), ("detail", tech_detail),
                      ("send_error", r.get("send_error"))])
    same = ops_events.rows(conn, "kind = ? AND source = ? AND id != ? AND ref NOT LIKE 'alert:%' AND kind != 'resolve'",
                           (r.get("kind") or "", r["source"], n), limit=RELATED_MAX)
    ev["related_kind"] = [_from_event(x, {}) for x in same]
    ev.update(messages=msgs, steps=steps, request_id=None)
    return ev


def _detail_pilot(conn, n):
    rows = _rows(conn, "SELECT * FROM pilot_errors WHERE id = ?", (n,))
    if not rows:
        return None
    r = rows[0]
    ev = _from_pilot(r)
    same = _rows(conn, "SELECT * FROM pilot_errors WHERE source = ? AND kind = ? AND id != ?"
                       " ORDER BY at DESC LIMIT ?", (r["source"], r.get("kind") or "", n, RELATED_MAX))
    ev.update(tech=_kv([("step", r.get("step")), ("kind", r.get("kind")), ("detail", r.get("detail")),
                        ("source", r.get("source"))]),
              steps=[{"step": "created", "at": r["at"]}], messages=[], request_id=None,
              related_kind=[_from_pilot(x) for x in same])
    return ev


def _detail_ai(conn, n):
    rows = _rows(conn, "SELECT * FROM ai_failures WHERE id = ?", (n,))
    if not rows:
        return None
    r = rows[0]
    ev = _from_ai_failure(r)
    same = _rows(conn, "SELECT * FROM ai_failures WHERE module = ? AND id != ? ORDER BY at DESC LIMIT ?",
                 (r.get("module"), n, RELATED_MAX))
    ev.update(tech=_kv([("module", r.get("module")), ("kind", r.get("kind")),
                        ("status", str(r["status"]) if r.get("status") is not None else "")]),
              steps=[{"step": "created", "at": r["at"]}], messages=[], request_id=None,
              related_kind=[_from_ai_failure(x) for x in same])
    return ev


def _detail_drop(conn, n):
    rows = _rows(conn, "SELECT rowid AS rid, * FROM outbox_drop_events WHERE rowid = ?", (n,))
    if not rows:
        return None
    r = rows[0]
    ev = _from_drop(r)
    same = _rows(conn, "SELECT rowid AS rid, * FROM outbox_drop_events WHERE kind = ? AND rowid != ?"
                       " ORDER BY first_at DESC LIMIT ?", (r.get("kind"), n, RELATED_MAX))
    ev.update(tech=_kv([("kind", r.get("kind")), ("day", r.get("day")), ("n", str(r.get("n") or 0))]),
              steps=[{"step": "created", "at": r.get("first_at")}], messages=[], request_id=None,
              related_kind=[_from_drop(x) for x in same])
    return ev


_DETAIL = {"a": _detail_alert, "e": _detail_event, "p": _detail_pilot, "f": _detail_ai, "o": _detail_drop}


def detail(eid, path=None):
    """One event with its message(s), technical fields, steps and related events; None when unknown."""
    prefix, n = _split(eid)
    if prefix is None:
        return None
    with closing(connect(path)) as conn:
        ev = _DETAIL[prefix](conn, n)
        if ev is None or "redirect" in ev:
            return ev
        near = []
        if ev.get("broker_id"):
            lo, hi = ev["at"] - RELATED_WINDOW, ev["at"] + RELATED_WINDOW
            near = [e for e in events(conn, lo) if e["broker_id"] == ev["broker_id"] and e["at"] <= hi
                    and e["id"] != ev["id"]][:RELATED_MAX]
        ev["related_broker"] = near
        everyone = [ev] + ev["related_kind"] + near
        names = _names(conn, [e.get("broker_id") for e in everyone])
        for e in everyone:
            e["broker_name"] = names.get(e.get("broker_id")) if e.get("broker_id") else None
    return ev
