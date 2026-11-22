"""OPSACT scanning and action rules, independent from Telegram handlers."""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from contextlib import closing

import db
from account import admin_billing
from core import config
from db import ops_act as store
from db import vntime
from db.brokers import broker_pronoun
from db.core import connect
from db.money import format_vnd_full

from . import ops_signals_money

log = logging.getLogger(__name__)
_ACTIONS = {"bill_wait": ("confirm", "reject"), "premium_wait": ("approve", "reject"),
            "premium_due": ("remind",), "fee_overdue": ("remind",)}
_LABELS = {"bill_wait": (("Đã nhận tiền", "confirm"), ("Chưa thấy tiền", "reject")),
           "premium_wait": (("Duyệt", "approve"), ("Từ chối", "reject")),
           "premium_due": (("Nhắc gia hạn", "remind"),),
           "fee_overdue": (("Nhắc trả phí", "remind"),)}
_GONE = {"changed", "not_found", "already_paid", "already_decided", "no_request", "no_broker"}


def _now(value):
    return time.time() if value is None else value


def _data(row):
    try:
        return json.loads(row.get("data") or "{}")
    except (TypeError, ValueError):
        return {}


def _callback(alert_id, code):
    return f"act:{os.environ.get('TRUENEST_ENV', '').strip()}:{alert_id}:{code}"


def _buttons(signal, alert_id):
    actions = [(label, _callback(alert_id, code)) for label, code in _LABELS.get(signal, ())]
    return [actions, [("Bỏ qua", _callback(alert_id, "dismiss"))]]


def _ask_buttons(alert_id, code):
    return [[("Xác nhận", _callback(alert_id, code + ".ok")), ("Hủy", _callback(alert_id, "back"))]]


def _text(signal, data):
    if signal == "bill_wait":
        return (f"🧾 Bill của {data['name']} đã chờ {data['hours']} giờ, số phí {format_vnd_full(data['fee'])}.\n\n"
                "Nếu bỏ mặc: môi giới đã chuyển tiền nhưng vẫn bị tính còn nợ.\n\n"
                "Nên làm: đối chiếu tài khoản rồi xác nhận hoặc từ chối bill.")
    if signal == "premium_wait":
        return (f"💎 {data['name']} xin Premium đã chờ {data['hours']} giờ.\n\n"
                "Nếu bỏ mặc: môi giới đã trả tiền nhưng chưa được dùng gói.\n\n"
                "Nên làm: đối chiếu tiền rồi duyệt hoặc từ chối.")
    if signal == "premium_due":
        return (f"⏳ Premium của {data['name']} còn {data['days']} ngày, hết hạn "
                f"{vntime.fmt(data['expires_at'])}.\n\n"
                "Nếu bỏ mặc: tài khoản về gói Free, mất một khoản gia hạn.\n\n"
                "Nên làm: nhắc gia hạn.")
    return (f"💰 {data['name']} còn nợ {format_vnd_full(data['amount'])} phí TrueNest, khoản cũ nhất "
            f"{data['days']} ngày ({data['count']} deal).\n\n"
            "Nếu bỏ mặc: khoản phí càng cũ càng khó thu.\n\n"
            "Nên làm: nhắc gửi bill chuyển khoản.")


def _reminder(signal, data, path):
    broker_id = data["broker_id"]
    pn = broker_pronoun(broker_id, path=path)
    cap = pn[:1].upper() + pn[1:]
    if signal == "premium_due":
        date = vntime.fmt(data["expires_at"])
        return (f"{cap} ơi, gói Premium của {pn} hết hạn ngày {date} ạ.\n"
                f"{cap} gia hạn trước ngày đó để không bị gián đoạn nhé.")
    return (f"{cap} ơi, {pn} còn {format_vnd_full(data['amount'])} phí TrueNest chưa thanh toán, "
            f"khoản cũ nhất đã {data['days']} ngày ạ.\n"
            f"{cap} up bill chuyển khoản vào chat riêng với em giúp em nhé.")


def _read(now, path):
    found, healthy = [], set()
    for reader in ops_signals_money.READERS:
        try:
            rows = reader(now, path=path)
            found.extend(rows)
            healthy.add(reader.__name__)
        except Exception as exc:
            log.warning("ops signal %s failed (%s)", reader.__name__, type(exc).__name__)
    return found, healthy


def scan(now=None, path=None, send=None):
    now = _now(now)
    store.ensure_tables(path)
    signals, healthy = _read(now, path)
    current = {s: set() for s in healthy}
    encoded = {}
    created = stale = 0
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            "UPDATE ops_alerts SET status='open', acting_at=NULL, notified_at=NULL, tried_at=NULL "
            "WHERE status='acting' AND COALESCE(acting_at, tried_at, created_at) < ?", (now - 300,))
        conn.execute(
            "UPDATE ops_alerts SET notified_at=NULL "
            "WHERE status='open' AND notified_at=-1 AND tried_at < ?", (now - 300,))
        for item in signals:
            current[item["signal"]].add(item["key"])
            raw = json.dumps(item["data"], ensure_ascii=False, separators=(",", ":"))
            encoded[item["key"]] = raw
            cur = conn.execute(
                "INSERT OR IGNORE INTO ops_alerts (key, signal, target, data, created_at) VALUES (?, ?, ?, ?, ?)",
                (item["key"], item["signal"], item["target"], raw, now))
            created += cur.rowcount
            if not cur.rowcount:
                row = conn.execute("SELECT status, notified_at FROM ops_alerts WHERE key=?", (item["key"],)).fetchone()
                if row and row["status"] == "stale" and (row["notified_at"] is None or now - row["notified_at"] >= 86400):
                    conn.execute(
                        "UPDATE ops_alerts SET status='open', notified_at=NULL, tried_at=NULL, data=?, "
                        "confirm_text=NULL, confirm_code=NULL, confirm_until=NULL, decided_at=NULL, actor_id=NULL, action=NULL "
                        "WHERE key=? AND status='stale'", (raw, item["key"]))
                elif row and row["status"] == "open" and row["notified_at"] is None:
                    conn.execute("UPDATE ops_alerts SET data=? WHERE key=? AND status='open' AND notified_at IS NULL",
                                 (raw, item["key"]))
        for signal, keys in current.items():
            rows = conn.execute("SELECT id, key FROM ops_alerts WHERE signal=? AND status='open'", (signal,)).fetchall()
            for row in rows:
                if row["key"] not in keys:
                    stale += conn.execute("UPDATE ops_alerts SET status='stale' WHERE id=? AND status='open'",
                                          (row["id"],)).rowcount
        conn.commit()
    if send is None:
        from tgkit.admin_notify import send_ops_sync
        send = send_ops_sync
    sent = failed = 0
    attempted = []
    for _ in range(5):
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            excluded = "" if not attempted else " AND id NOT IN (%s)" % ",".join("?" for _ in attempted)
            row = conn.execute(
                "SELECT * FROM ops_alerts WHERE status='open' AND notified_at IS NULL "
                + excluded + " ORDER BY COALESCE(tried_at,0), created_at, id LIMIT 1", attempted).fetchone()
            if not row:
                conn.commit()
                break
            old_tried = row["tried_at"]
            clause = "tried_at IS NULL" if old_tried is None else "tried_at=?"
            args = [now, -1.0, row["id"]] + ([] if old_tried is None else [old_tried])
            won = conn.execute(
                f"UPDATE ops_alerts SET tried_at=?, notified_at=? WHERE id=? AND status='open' "
                f"AND notified_at IS NULL AND {clause}", args).rowcount
            conn.commit()
        if not won:
            continue
        record = dict(row)
        attempted.append(record["id"])
        try:
            ok = bool(send(_text(record["signal"], _data(record)), _buttons(record["signal"], record["id"])))
        except Exception:
            ok = False
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET notified_at=? WHERE id=? AND notified_at=-1",
                         (now if ok else None, record["id"]))
            conn.commit()
        sent += int(ok)
        failed += int(not ok)
    return {"created": created, "sent": sent, "failed": failed, "stale": stale}


def _current(row, now, path):
    signal, original = row["signal"], _data(row)
    reader = getattr(ops_signals_money, signal)
    for item in reader(now, path=path):
        data = item["data"]
        if item["key"] != row["key"]:
            continue
        if signal == "bill_wait" and data["bill_sent_at"] != original.get("bill_sent_at"):
            continue
        return data
    return None


def _answer(ok, kind, text, buttons):
    return {"ok": bool(ok), "kind": kind, "text": text, "buttons": buttons}


def _log_only(path, alert_id, signal, target, code, actor, now, ok, result):
    with closing(connect(path)) as conn:
        store.log_action(conn, alert_id, signal, target, code, actor, now, ok, result)
        conn.commit()


def _finish_text(base, result, now, warning=False):
    parts = [base]
    if warning:
        parts.append("⚠ Chưa xếp được tin báo môi giới, cần tự nhắn.")
    parts.append(f"✓ {result} · {vntime.fmt(now, '%H:%M %d/%m')}")
    return "\n".join(parts)


def act(alert_id, code, actor, now=None, path=None):
    now = _now(now)
    store.ensure_tables(path)
    if not config.is_admin(actor):
        _log_only(path, alert_id, None, None, code, actor, now, False, "not_admin")
        return _answer(False, "not_admin", "Chỉ quản trị mới dùng được nút này.", [])
    with closing(connect(path)) as conn:
        raw = conn.execute("SELECT * FROM ops_alerts WHERE id=?", (alert_id,)).fetchone()
    if not raw:
        _log_only(path, alert_id, None, None, code, actor, now, False, "not_found")
        return _answer(False, "not_found", "Việc này không còn nữa.", [])
    row = dict(raw)
    if (row["status"] == "acting" and
            (row.get("acting_at") or row.get("tried_at") or row.get("created_at") or now) < now - 300):
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET status='open', acting_at=NULL "
                         "WHERE id=? AND status='acting' AND COALESCE(acting_at, tried_at, created_at) < ?",
                         (alert_id, now - 300))
            conn.commit()
            refreshed = conn.execute("SELECT * FROM ops_alerts WHERE id=?", (alert_id,)).fetchone()
        row = dict(refreshed)
    base = _text(row["signal"], _data(row))
    original_buttons = _buttons(row["signal"], alert_id)
    if row["status"] != "open":
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "already")
        return _answer(False, "already", base, [])
    valid = set(_ACTIONS[row["signal"]]) | {"dismiss", "back"}
    plain = code[:-3] if code.endswith(".ok") else code
    if plain not in valid or (code.endswith(".ok") and plain in {"dismiss", "back"}):
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "bad_action")
        return _answer(False, "bad_action", base, original_buttons)
    if code == "dismiss":
        with closing(connect(path)) as conn:
            cur = conn.execute("UPDATE ops_alerts SET status='dismissed', decided_at=?, actor_id=?, action=? "
                               "WHERE id=? AND status='open'", (now, actor, code, alert_id))
            kind, ok = ("dismissed", True) if cur.rowcount else ("already", False)
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, ok, kind)
            conn.commit()
        return _answer(ok, kind, base, [] if ok else [])
    if code == "back":
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET confirm_text=NULL, confirm_code=NULL, confirm_until=NULL WHERE id=?", (alert_id,))
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, True, "back")
            conn.commit()
        return _answer(True, "back", base, original_buttons)
    if code.endswith(".ok"):
        if row.get("confirm_code") != plain or row.get("confirm_until") is None or now > row["confirm_until"]:
            _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "expired")
            return _answer(False, "expired", base, original_buttons)
    try:
        current = _current(row, now, path)
    except Exception:
        return _failed(row, code, actor, now, path, base, original_buttons)
    if current is None:
        with closing(connect(path)) as conn:
            changed = conn.execute("UPDATE ops_alerts SET status='stale' WHERE id=? AND status='open'", (alert_id,)).rowcount
            kind = "stale" if changed else "already"
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, False, kind)
            conn.commit()
        return _answer(False, kind, base, [])
    reminder = _reminder(row["signal"], current, path) if plain == "remind" else None
    label = next(label for label, action in _LABELS[row["signal"]] if action == plain)
    confirm_text = reminder if reminder is not None else f"Xác nhận «{label}»? Không hoàn tác được."
    if not code.endswith(".ok") or (plain == "remind" and confirm_text != row.get("confirm_text")):
        shown = base + "\n\n" + (("Sẽ gửi tới môi giới:\n" + confirm_text) if reminder is not None else confirm_text)
        with closing(connect(path)) as conn:
            changed = conn.execute(
                "UPDATE ops_alerts SET confirm_code=?, confirm_text=?, confirm_until=? WHERE id=? AND status='open'",
                (plain, confirm_text, now + 60, alert_id)).rowcount
            kind = "confirm" if changed else "already"
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now,
                             bool(changed), kind)
            conn.commit()
        return _answer(bool(changed), kind, shown if changed else base,
                       _ask_buttons(alert_id, plain) if changed else [])
    with closing(connect(path)) as conn:
        claimed = conn.execute("UPDATE ops_alerts SET status='acting', acting_at=? WHERE id=? AND status='open'",
                               (now, alert_id)).rowcount
        conn.commit()
    if not claimed:
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "already")
        return _answer(False, "already", base, [])
    if plain == "remind":
        payload = {"broker_id": current["broker_id"], "text": confirm_text, "parse_mode": None}
        if row["signal"] == "premium_due":
            payload["button"] = "premium_plans"
        try:
            db.pop_unsent_notifications(path=path)
            with closing(connect(path)) as conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("INSERT INTO outbox_notifications (id, ntype, request_id, payload, created_at) "
                             "VALUES (?, 'admin_action_notice', NULL, ?, ?)",
                             (f"notif:{uuid.uuid4().hex[:12]}", json.dumps(payload, ensure_ascii=False), now))
                conn.execute("UPDATE ops_alerts SET status='done', acting_at=NULL, decided_at=?, actor_id=?, action=? WHERE id=? AND status='acting'",
                             (now, actor, plain, alert_id))
                store.log_action(conn, alert_id, row["signal"], row["target"], plain, actor, now, True, "queued")
                conn.commit()
            return _answer(True, "done", _finish_text(base, "Đã xếp gửi", now), [])
        except Exception:
            with closing(connect(path)) as conn:
                conn.execute("UPDATE ops_alerts SET status='open', acting_at=NULL WHERE id=? AND status='acting'", (alert_id,))
                conn.commit()
            return _failed(row, code, actor, now, path, base, original_buttons)
    try:
        if row["signal"] == "bill_wait":
            fn = admin_billing.confirm_bill if plain == "confirm" else admin_billing.reject_bill
            result = fn(current["deal_id"], path=path, expected_sent_at=current["bill_sent_at"])
        else:
            fn = admin_billing.approve_premium if plain == "approve" else admin_billing.reject_premium
            if plain == "approve":
                result = fn(current["broker_id"], current["tier_requested"], path=path,
                            request_id=current["request_id"])
            else:
                result = fn(current["broker_id"], path=path, request_id=current["request_id"])
    except Exception:
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET status='open', acting_at=NULL WHERE id=? AND status='acting'", (alert_id,))
            conn.commit()
        return _failed(row, code, actor, now, path, base, original_buttons)
    if not result.get("ok"):
        with closing(connect(path)) as conn:
            status = "stale" if result.get("kind") in _GONE else "open"
            conn.execute("UPDATE ops_alerts SET status=?, acting_at=NULL WHERE id=? AND status='acting'", (status, alert_id))
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, False,
                             "stale" if status == "stale" else "failed")
            conn.commit()
        return _answer(False, "stale" if status == "stale" else "failed", base,
                       [] if status == "stale" else original_buttons)
    notice_failed = False
    try:
        notice = result.get("notice") or {}
        db.queue_notification("admin_action_notice", payload=notice, path=path)
    except Exception:
        notice_failed = True
    with closing(connect(path)) as conn:
        conn.execute("UPDATE ops_alerts SET status='done', acting_at=NULL, decided_at=?, actor_id=?, action=? WHERE id=? AND status='acting'",
                     (now, actor, plain, alert_id))
        store.log_action(conn, alert_id, row["signal"], row["target"], plain, actor, now, True,
                         "notice_failed" if notice_failed else "queued")
        conn.commit()
    return _answer(True, "done", _finish_text(base, result.get("text") or "Đã xử lý", now, notice_failed), [])


def _failed(row, code, actor, now, path, base, buttons):
    _log_only(path, row["id"], row["signal"], row["target"], code, actor, now, False, "failed")
    return _answer(False, "failed", base, buttons)
