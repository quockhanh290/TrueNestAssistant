"""OPSACT scanning and action rules, independent from Telegram handlers."""
from __future__ import annotations

import importlib
import json
import logging
import os
import sqlite3
import time
import uuid
from contextlib import closing

import db
from core import config
from db import ops_act as store
from db import vntime
from db.core import connect

log = logging.getLogger(__name__)
# ops_signals_creds first: its Anthropic probe must land before ops_signals_system.ai_broken reads
MODULES = ("account.ops_signals_creds", "account.ops_signals_money", "account.ops_signals_ai",
           "account.ops_signals_system", "account.ops_signals_data", "account.ops_signals_bridge",
           "account.ops_signals_gaps", "account.ops_signals_deal", "account.ops_signals_outbox")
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


def _registries():
    modules, texts, labels, actions = [], {}, {}, {}
    for name in MODULES:
        try:
            module = importlib.import_module(name)
        except ImportError:
            continue
        modules.append(module)
        texts.update(getattr(module, "TEXTS", {}))
        labels.update(getattr(module, "LABELS", {}))
        actions.update(getattr(module, "ACTIONS", {}))
    return modules, texts, labels, actions


def _buttons(signal, data, alert_id, labels):
    # A module declares a web_app button as (label, {"web_app": {"url": ...}}): a dict is kept as is (no callback).
    actions = [(label, code if isinstance(code, dict) else _callback(alert_id, code))
               for label, code in labels.get(signal, lambda _d: ())(data)]
    return _detail_rows(alert_id) + [actions, [("Bỏ qua", _callback(alert_id, "dismiss"))]]


def _detail_rows(alert_id):
    """OPSLOG 06/12: «Xem chi tiết» (web_app, own first row) opening this alert in the ops log; [] without https."""
    from tgkit import admin_notify
    url = admin_notify.detail_url("a%d" % int(alert_id))
    return [[(admin_notify.DETAIL_LABEL, {"web_app": {"url": url}})]] if url else []


def _event_meta(record):
    from account import ops_log
    data = _data(record)
    signal = record.get("signal") or ""
    return {"kind": signal, "ref": "alert:%d" % int(record["id"]), "source": ops_log._SIGNAL_SOURCE.get(signal, "system"),
            "level": ops_log._SIGNAL_LEVEL.get(signal, "warn"), "broker_id": data.get("broker_id")}


def _ask_buttons(alert_id, code):
    return [[("Xác nhận", _callback(alert_id, code + ".ok")), ("Hủy", _callback(alert_id, "back"))]]


def _text(signal, data, texts=None):
    if texts is None:
        texts = _registries()[1]
    return texts[signal](data)


def _read(now, path):
    found, healthy = [], set()
    modules, _, _, _ = _registries()
    for module in modules:
        for reader in getattr(module, "READERS", ()):
            try:
                rows = reader(now, path=path)
                found.extend(rows)
                healthy.add(reader.__name__)
            except Exception as exc:
                log.warning("ops signal %s failed (%s)", reader.__name__, type(exc).__name__)
    return found, healthy


def _ensure_tables(path):
    store.ensure_tables(path)
    with closing(connect(path)) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(ops_alerts)")}
        if "undone_at" not in columns:
            try:
                conn.execute("ALTER TABLE ops_alerts ADD COLUMN undone_at REAL")
            except sqlite3.OperationalError as exc:
                if "duplicate column name" not in str(exc).lower():
                    raise
        conn.commit()


def scan(now=None, path=None, send=None):
    now = _now(now)
    _ensure_tables(path)
    signals, healthy = _read(now, path)
    modules, texts, labels, _ = _registries()
    current = {s: set() for s in healthy}
    encoded = {}
    created = stale = 0
    resolved = []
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
            rows = conn.execute("SELECT * FROM ops_alerts WHERE signal=? AND status='open'", (signal,)).fetchall()
            for row in rows:
                if row["key"] not in keys:
                    changed = conn.execute("UPDATE ops_alerts SET status='stale' WHERE id=? AND status='open'",
                                           (row["id"],)).rowcount
                    stale += changed
                    if changed and (row["notified_at"] or 0) > 0:
                        resolved.append(dict(row))
        conn.commit()
    if send is None:
        from tgkit.admin_notify import send_ops_sync
        send = send_ops_sync
    sent = failed = 0
    resolvers = {signal: fn for module in modules
                 for signal, fn in getattr(module, "RESOLVED", {}).items()}
    for record in resolved:
        resolver = resolvers.get(record["signal"])
        if resolver is None:
            continue
        try:
            text = resolver(_data(record), now, path)
        except Exception:
            text = None
        if text:
            try:
                # OPSTHREAD: a recovery note (no button) of a system signal goes to Hệ thống; the rest to Cần xử lý
                from tgkit import admin_notify, ops_topics
                with admin_notify.topic_scope(ops_topics.topic_for_signal(record["signal"], resolved=True)), \
                        admin_notify.event_scope(**{**_event_meta(record), "level": "info"}):
                    ok = bool(send(text, []))
            except Exception:
                ok = False
            sent += int(ok)
            failed += int(not ok)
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
            data = _data(record)
            from tgkit import admin_notify
            with admin_notify.event_scope(**_event_meta(record)):
                ok = bool(send(_text(record["signal"], data, texts),
                               _buttons(record["signal"], data, record["id"], labels)))
        except Exception:
            ok = False
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET notified_at=? WHERE id=? AND notified_at=-1",
                         (now if ok else None, record["id"]))
            conn.commit()
        sent += int(ok)
        failed += int(not ok)
    return {"created": created, "sent": sent, "failed": failed, "stale": stale}


def _current(row, now, path, modules):
    signal = row["signal"]
    for module in modules:
        for registered in getattr(module, "READERS", ()):
            if registered.__name__ != signal:
                continue
            reader = getattr(module, signal, registered)
            original = _data(row)
            for item in reader(now, path=path):
                if item["key"] != row["key"]:
                    continue
                # turn 2: a bill sent again under the same key is another bill (the button carries the old time)
                if signal == "bill_wait" and item["data"].get("bill_sent_at") != original.get("bill_sent_at"):
                    continue
                return item["data"]
            return None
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
    """One button press. OPSLOG 06/12: the edited message keeps «Xem chi tiết» as its own first row."""
    out = _act(alert_id, code, actor, now, path)
    if out.get("kind") not in ("not_admin", "not_found"):
        try:
            rows = _detail_rows(alert_id)
        except (TypeError, ValueError):
            rows = []
        if rows and not any(r == rows[0] for r in out.get("buttons") or []):
            out["buttons"] = rows + list(out.get("buttons") or [])
    return out


def _act(alert_id, code, actor, now=None, path=None):
    now = _now(now)
    _ensure_tables(path)
    modules, texts, labels, actions = _registries()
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
    original_data = _data(row)
    base = _text(row["signal"], original_data, texts)
    original_buttons = _buttons(row["signal"], original_data, alert_id, labels)
    action = actions.get((row["signal"], code))
    if row["status"] == "done" and action and action.get("undo_of") == row.get("action"):
        with closing(connect(path)) as conn:
            claimed = conn.execute(
                "UPDATE ops_alerts SET undone_at=? WHERE id=? AND status='done' AND action=? AND undone_at IS NULL",
                (now, alert_id, action["undo_of"])).rowcount
            conn.commit()
        if not claimed:
            _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "already")
            return _answer(False, "already", base, [])
        try:
            result = action["run"](original_data, actor, now, path)
        except Exception:
            result = {"ok": False, "kind": "failed"}
        if not result.get("ok"):
            with closing(connect(path)) as conn:
                conn.execute("UPDATE ops_alerts SET undone_at=NULL WHERE id=? AND undone_at=?", (alert_id, now))
                store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, False,
                                 result.get("kind") or "failed")
                conn.commit()
            return _answer(False, result.get("kind") or "failed", base, [])
        with closing(connect(path)) as conn:
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, True, "undone")
            conn.commit()
        return _answer(True, "undone", _finish_text(base, result.get("text") or "Đã hoàn tác", now), [])
    if row["status"] != "open":
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "already")
        return _answer(False, "already", base, [])
    plain = code[:-3] if code.endswith(".ok") else code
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
    action = actions.get((row["signal"], plain))
    if action is None or "confirm" not in action:
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "bad_action")
        return _answer(False, "bad_action", base, original_buttons)
    if code.endswith(".ok") and not action.get("confirm"):
        _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "bad_action")
        return _answer(False, "bad_action", base, original_buttons)
    if code.endswith(".ok"):
        if row.get("confirm_code") != plain or row.get("confirm_until") is None or now > row["confirm_until"]:
            _log_only(path, alert_id, row["signal"], row["target"], code, actor, now, False, "expired")
            return _answer(False, "expired", base, original_buttons)
    try:
        current = _current(row, now, path, modules)
    except Exception:
        return _failed(row, code, actor, now, path, base, original_buttons)
    if current is None:
        with closing(connect(path)) as conn:
            changed = conn.execute("UPDATE ops_alerts SET status='stale' WHERE id=? AND status='open'", (alert_id,)).rowcount
            kind = "stale" if changed else "already"
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, False, kind)
            conn.commit()
        return _answer(False, kind, base, [])
    preview = action["run"](current, actor, now, path) if plain == "remind" else None
    reminder = preview.get("confirm_text") if preview else None
    original_labels = labels[row["signal"]](original_data)
    label = next((shown for shown, action_code in original_labels if action_code == plain), plain)
    # "confirm_tail": an action that has an undo button says so (Ẩn căn, Khanh 23/11); every other button keeps the shared line.
    tail = action.get("confirm_tail") or "Không hoàn tác được."
    confirm_text = reminder if reminder is not None else f"Xác nhận «{label}»? {tail}"
    if action.get("confirm") and (not code.endswith(".ok") or
                                  (plain == "remind" and confirm_text != row.get("confirm_text"))):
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
    try:
        run_data = original_data if action.get("sent") else current
        result = preview if preview is not None else action["run"](run_data, actor, now, path)
    except Exception:
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET status='open', acting_at=NULL WHERE id=? AND status='acting'", (alert_id,))
            conn.commit()
        return _failed(row, code, actor, now, path, base, original_buttons)
    if result.get("ok") and result.get("kind") == "remind":
        payload = result["notice"]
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
    if not result.get("ok"):
        with closing(connect(path)) as conn:
            kind = result.get("kind")
            status = "stale" if kind in _GONE else "open"
            conn.execute("UPDATE ops_alerts SET status=?, acting_at=NULL WHERE id=? AND status='acting'", (status, alert_id))
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, False,
                             "stale" if status == "stale" else "already" if kind == "already" else "failed")
            conn.commit()
        if status == "stale":
            return _answer(False, "stale", base, [])
        current_buttons = _buttons(row["signal"], current, alert_id, labels)
        return _answer(False, "already" if kind == "already" else "failed", base,
                       current_buttons if kind == "already" else original_buttons)
    if action.get("keep"):
        # spec-4 section 6: the action succeeded but the alert stays open with its buttons (a command, a view).
        with closing(connect(path)) as conn:
            kept = conn.execute(
                "UPDATE ops_alerts SET status='open', acting_at=NULL, confirm_text=NULL, confirm_code=NULL, "
                "confirm_until=NULL WHERE id=? AND status='acting'", (alert_id,)).rowcount
            store.log_action(conn, alert_id, row["signal"], row["target"], code, actor, now, bool(kept),
                             result.get("kind") or "ok")
            conn.commit()
        answer = _answer(True, "run" if "run" in result else "done",
                         _finish_text(base, result.get("text") or "Đã xử lý", now),
                         _buttons(row["signal"], current, alert_id, labels))
        if "run" in result:
            answer["run"] = result["run"]
        return answer
    notice_failed = False
    try:
        notice = result.get("notice")
        if notice:
            db.queue_notification("admin_action_notice", payload=notice, path=path)
    except Exception:
        notice_failed = True
    with closing(connect(path)) as conn:
        conn.execute("UPDATE ops_alerts SET status='done', acting_at=NULL, decided_at=?, actor_id=?, action=? WHERE id=? AND status='acting'",
                     (now, actor, plain, alert_id))
        store.log_action(conn, alert_id, row["signal"], row["target"], plain, actor, now, True,
                         "notice_failed" if notice_failed else "queued" if notice else "done")
        conn.commit()
    undo = action.get("undo")
    done_buttons = ([[(action.get("undo_label"), _callback(alert_id, undo))]] if undo else [])
    return _answer(True, "done", _finish_text(base, result.get("text") or "Đã xử lý", now, notice_failed),
                   done_buttons)


def _failed(row, code, actor, now, path, base, buttons):
    _log_only(path, row["id"], row["signal"], row["target"], code, actor, now, False, "failed")
    return _answer(False, "failed", base, buttons)
