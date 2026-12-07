"""OPSACT scanning and action rules, independent from Telegram handlers."""
from __future__ import annotations

import importlib
import json
import re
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
PILOT_SIGNALS = ("pilot_bug", "pilot_draft")
SUPPORT_SIGNAL = "support"                            # HOTRO 07/12: một tin O1/O4 = một dòng ops_alerts
_APART = PILOT_SIGNALS + (SUPPORT_SIGNAL,)           # gửi bởi pilot_ops_sender / support_ops_sender, không qua scan
DRAFT_HEAD = "📝 Nháp tin cho nhóm thử nghiệm:\n\n"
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
    for signal in PILOT_SIGNALS + (SUPPORT_SIGNAL,):   # PILOTBUG/HOTRO: handled apart, listed so reports can print them
        texts[signal] = lambda data: str(data.get("text") or "")
        labels[signal] = lambda data, _s=signal: ()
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
            # TGFIX 07/12: dòng của PILOTBUG/HOTRO do sender riêng gửi (kèm nút riêng) lúc tạo; quét không gửi lại lần hai
            row = conn.execute(
                "SELECT * FROM ops_alerts WHERE status='open' AND notified_at IS NULL AND signal NOT IN (%s) "
                % ",".join("?" for _ in _APART) + excluded + " ORDER BY COALESCE(tried_at,0), created_at, id LIMIT 1",
                list(_APART) + attempted).fetchone()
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
    if row["signal"] in PILOT_SIGNALS:
        return _pilot_act(row, plain, actor, now, path)
    if row["signal"] == SUPPORT_SIGNAL:
        return _support_act(row, plain, actor, now, path)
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


# ---------------------------------------------------------------- PILOTBUG (báo lỗi + bản nháp tin nhóm)
def pilot_alert(signal, data, path=None):
    """Alert row for one PILOTBUG ops message (key is stable, so a resend reuses the row). Returns its id."""
    _ensure_tables(path)
    ref = data.get("bug_id") if signal == "pilot_bug" else data.get("draft_id")
    key = f"{signal}:{ref}"
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR IGNORE INTO ops_alerts (key, signal, target, data, created_at, status) "
                     "VALUES (?, ?, ?, ?, ?, 'open')",
                     (key, signal, str(ref), json.dumps(data, ensure_ascii=False), time.time()))
        conn.commit()
        return int(conn.execute("SELECT id FROM ops_alerts WHERE key=?", (key,)).fetchone()[0])


def pilot_buttons(signal, data, alert_id):
    if signal == "pilot_bug":
        base = str(getattr(config, "WEBAPP_URL", "") or "").rstrip("/")
        return [[("Mở báo lỗi", {"web_app": {"url": base + f"/v3/admin/bugs/{data['bug_id']}"}}),
                 ("Đang xử lý", _callback(alert_id, "doing"))]]
    return [[("Gửi vào nhóm", _callback(alert_id, "send")), ("Sửa chữ", _callback(alert_id, "edit")),
             ("Bỏ", _callback(alert_id, "drop"))]]


def pilot_ops_sender(kind, path=None):
    """notify_ops callable for pilot_bugs.create_report ('bug_report') / update_report ('group_draft'): saves the alert
    row, sends the ops message with OPSACT buttons."""
    def send(payload):
        from tgkit import admin_notify
        if kind == "bug_report":
            signal, data = "pilot_bug", {"bug_id": payload["bug_id"], "broker_id": payload["broker_id"],
                                         "text": payload["text"]}
            scope = {"kind": "bug_report", "ref": f"bug:{payload['bug_id']}", "level": "info",
                     "broker_id": payload["broker_id"]}
        else:
            signal, data = "pilot_draft", {"draft_id": payload["draft_id"], "bug_id": payload.get("bug_id"),
                                           "text": payload["text"]}
            scope = {"kind": "group_draft", "ref": f"draft:{payload['draft_id']}", "level": "info"}
        alert_id = pilot_alert(signal, data, path)
        from tgkit import ops_topics
        with admin_notify.event_scope(**scope):      # HOTRO 07/12: tin Báo lỗi về chủ đề «Hỗ trợ»
            return admin_notify.send_ops_sync(data["text"], pilot_buttons(signal, data, alert_id),
                                              topic=ops_topics.HO_TRO)
    return send


def _pilot_done(alert_id, code, actor, now, path, status="done"):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE ops_alerts SET status=?, decided_at=?, actor_id=?, action=?, confirm_code=NULL, "
                     "confirm_until=NULL WHERE id=?", (status, now, actor, code, alert_id))
        conn.commit()


def _pilot_act(row, code, actor, now, path):
    from db import pilot_bugs
    alert_id, signal = row["id"], row["signal"]
    data = _data(row)
    base = str(data.get("text") or "")
    buttons = pilot_buttons(signal, data, alert_id)
    log = lambda ok, result: _log_only(path, alert_id, signal, row["target"], code, actor, now, ok, result)  # noqa: E731
    if signal == "pilot_bug":
        if code != "doing":
            log(False, "bad_action")
            return _answer(False, "bad_action", base, buttons)
        bug = pilot_bugs.admin_get(data["bug_id"], path)
        if not bug:
            log(False, "not_found")
            return _answer(False, "stale", base, [])
        pilot_bugs.update_report(bug["id"], "doing", bug.get("admin_note") or "", now_ts=now, path=path)
        _pilot_done(alert_id, code, actor, now, path)
        log(True, "done")
        return _answer(True, "done", base + "\n\n" + f"Đã chuyển #{bug['id']} sang «Đang xử lý».", [])
    draft = pilot_bugs.get_draft(data["draft_id"], path)
    if not draft or draft["status"] != "draft":
        log(False, "stale")
        return _answer(False, "stale", base, [])
    shown = DRAFT_HEAD + draft["text"]
    if code == "drop":
        pilot_bugs.set_draft(draft["id"], status="dropped", path=path)
        _pilot_done(alert_id, code, actor, now, path)
        log(True, "done")
        return _answer(True, "done", shown + "\n\nĐã bỏ bản nháp.", [])
    if code == "edit":
        with closing(connect(path)) as conn:
            conn.execute("UPDATE ops_alerts SET confirm_code='edit', confirm_until=? WHERE id=?", (now + 600, alert_id))
            conn.commit()
        log(True, "edit")
        return _answer(True, "edit", shown + "\n\nGõ lại cả tin, em thay bản nháp.", buttons)
    if code != "send":
        log(False, "bad_action")
        return _answer(False, "bad_action", shown, buttons)
    from core import group_gate
    from tgkit import admin_notify
    try:
        chat = group_gate.group_id()
        if chat is None:
            raise RuntimeError("chưa đặt nhóm thử nghiệm")
        admin_notify._post(admin_notify._broker_token(), "sendMessage", {"chat_id": chat, "text": draft["text"]})
    except Exception as exc:  # noqa: BLE001 - the draft stays; Khanh can press again
        reason = str(exc).strip().rstrip(".") or type(exc).__name__
        pilot_bugs.set_draft(draft["id"], error=reason[:300], path=path)
        log(False, "failed")
        return _answer(False, "failed", shown + f"\n\nKhông gửi được vào nhóm: {reason}. Bản nháp vẫn giữ.", buttons)
    pilot_bugs.set_draft(draft["id"], status="sent", sent_at=now, error=None, path=path)
    _pilot_done(alert_id, code, actor, now, path)
    log(True, "sent")
    return _answer(True, "done", shown + f"\n\nĐã gửi vào nhóm thử nghiệm lúc {vntime.fmt(now, '%H:%M')}.", [])


# ---------------------------------------------------------------- HOTRO 07/12 (yêu cầu hỗ trợ: O1-O9)
def support_alert(data, tag, path=None):
    """Dòng ops_alerts cho một tin O1/O4 (khoá support:<yêu cầu>:<tag>, gửi lại thì dùng lại dòng). Trả id."""
    _ensure_tables(path)
    key = f"{SUPPORT_SIGNAL}:{int(data['ticket_id'])}:{tag}"
    with closing(connect(path)) as conn:
        conn.execute("INSERT OR IGNORE INTO ops_alerts (key, signal, target, data, created_at, status) "
                     "VALUES (?, ?, ?, ?, ?, 'open')",
                     (key, SUPPORT_SIGNAL, str(int(data["ticket_id"])), json.dumps(data, ensure_ascii=False),
                      time.time()))
        conn.commit()
        return int(conn.execute("SELECT id FROM ops_alerts WHERE key=?", (key,)).fetchone()[0])


def support_buttons(data, alert_id):
    from db import support
    base = str(getattr(config, "WEBAPP_URL", "") or "").rstrip("/")
    return [[(support.OPS_REPLY, _callback(alert_id, "ht.reply")), (support.OPS_DOING, _callback(alert_id, "ht.doing"))],
            [(support.OPS_CLOSE, _callback(alert_id, "ht.close")),
             (support.OPS_OPEN, {"web_app": {"url": base + f"/v3/admin/support/{int(data['ticket_id'])}"}})]]


def support_ops_sender(path=None):
    """notify_ops cho db.support.create_ticket / add_message: lưu dòng alert, gửi O1/O4 kèm nút vào chủ đề «Hỗ trợ»."""
    def send(payload):
        from tgkit import admin_notify, ops_topics
        data = {"ticket_id": int(payload["ticket_id"]), "broker_id": int(payload["broker_id"]),
                "text": payload["text"]}
        alert_id = support_alert(data, f"{payload.get('kind', 'open')}:{time.time():.6f}", path)
        with admin_notify.event_scope(kind="support", ref=f"support:{data['ticket_id']}", level="info",
                                      broker_id=data["broker_id"]):
            return admin_notify.send_ops_sync(data["text"], support_buttons(data, alert_id), topic=ops_topics.HO_TRO)
    return send


def support_notice_sender(kind="support"):
    """Tin ops không nút (O5 không nhắn được môi giới, O6 chạm trần) vào chủ đề «Hỗ trợ»."""
    def send(payload):
        from tgkit import admin_notify, ops_topics
        with admin_notify.event_scope(kind=kind, ref=f"broker:{payload.get('broker_id')}", level="warn",
                                      broker_id=payload.get("broker_id")):
            return admin_notify.send_ops_sync(payload["text"], [], topic=ops_topics.HO_TRO)
    return send


def _support_act(row, code, actor, now, path):
    from db import support
    alert_id = row["id"]
    data = _data(row)
    base = str(data.get("text") or "")
    buttons = support_buttons(data, alert_id) if data.get("ticket_id") else []
    log = lambda ok, result: _log_only(path, alert_id, SUPPORT_SIGNAL, row["target"], code, actor, now, ok, result)  # noqa: E731
    ticket = support.admin_get(data.get("ticket_id"), path) if data.get("ticket_id") else None
    if not ticket:
        log(False, "not_found")
        return _answer(False, "stale", base, [])
    so = ticket["id"]
    if ticket["status"] == "closed":
        _pilot_done(alert_id, code, actor, now, path)
        log(False, "already")
        return _answer(False, "already", base + "\n\n" + support.text("O9", so=so, status=ticket["status_name"]), [])
    if code == "ht.reply":
        # O2 đi thành tin MỚI dạng ForceReply (ops_bot), tin O1 giữ nguyên; Khanh trả lời (reply) tin O2.
        log(True, "force_reply")
        return _answer(True, "force_reply", support.text("O2", so=so), [])
    if code == "ht.doing":
        _t, changed = support.set_status(so, "doing", now_ts=now, path=path)
        log(True, "done" if changed else "already")
        return _answer(True, "done", base + "\n\n" + support.text("O9", so=so, status=support.STATUS_NAME["doing"]),
                       buttons)
    if code == "ht.close" and ticket["category"] in support.BUG_CATEGORIES:
        log(True, "ask_outcome")
        return _answer(True, "confirm", base + "\n\n" + support.text("O8", so=so),
                       [[(support.OPS_FIXED, _callback(alert_id, "ht.fixed")),
                         (support.OPS_NOTBUG, _callback(alert_id, "ht.notbug"))],
                        [(support.OPS_CLOSEONLY, _callback(alert_id, "ht.closeonly"))]])
    outcome = {"ht.close": None, "ht.closeonly": None, "ht.fixed": "fixed", "ht.notbug": "notbug"}
    if code not in outcome:
        log(False, "bad_action")
        return _answer(False, "bad_action", base, buttons)
    out, changed = support.set_status(so, "closed", outcome[code], now_ts=now, path=path)
    _pilot_done(alert_id, code, actor, now, path)
    log(True, "done" if changed else "already")
    if changed and outcome[code] == "fixed":                       # G1 vẫn sinh khi đóng «Đã sửa» (mục 2.4)
        try:
            from db import pilot_bugs
            body = support.group_draft_text(out)
            draft_id = pilot_bugs.create_draft("support", body, now_ts=now, path=path)
            ddata = {"draft_id": draft_id, "bug_id": None, "text": DRAFT_HEAD + body}
            pilot_ops_sender("group_draft", path)(ddata)
        except Exception:  # noqa: BLE001 - the ticket is closed; a lost draft never undoes it
            pass
    return _answer(True, "done", base + "\n\n" + support.text("O9", so=so, status=out["status_name"]), [])


SUPPORT_REPLY_RE = re.compile(r"^Trả lời yêu cầu #(\d+):")


def support_reply(ticket_id, message, actor, now=None, path=None):
    """O2 -> O3: Khanh trả lời (reply) tin O2 trong bot ops; ops_bot gọi `opsreport <env> support-reply <số>`, chữ qua
    stdin. Ghi sự kiện reply + outbox support_reply (Daisy gửi S7 nguyên văn). Cùng dạng {ok, kind, text, buttons}."""
    from db import support
    now = _now(now)
    if not config.is_admin(actor):
        return _answer(False, "not_admin", "Chỉ quản trị mới dùng được việc này.", [])
    try:
        t = support.reply(int(ticket_id), str(message or ""), actor_id=actor, now_ts=now, path=path)
    except support.SupportError as exc:
        msg = (support.text("O9", so=ticket_id, status=support.STATUS_NAME["closed"]) if exc.code == "closed"
               else (exc.error_vi or "Chưa gửi được."))
        return _answer(False, exc.code, msg, [])
    except (TypeError, ValueError):
        return _answer(False, "bad_args", "Số yêu cầu không hợp lệ.", [])
    return _answer(True, "done", support.text("O3", so=t["id"], name=t["broker_name"]), [])


def command(name, text, actor, now=None, path=None):
    """Ops-bot commands that reach product code (PILOTBUG: /thongbao <nội dung>). Same answer shape as act()."""
    from db import pilot_bugs
    now = _now(now)
    if not config.is_admin(actor):
        return _answer(False, "not_admin", "Chỉ quản trị mới dùng được lệnh này.", [])
    if name != "thongbao":
        return _answer(False, "bad_action", "Lệnh không hợp lệ.", [])
    body = str(text or "").strip()
    if not body:
        return _answer(False, "bad_args", "Gõ /thongbao kèm nội dung tin.", [])
    draft_id = pilot_bugs.create_draft("thongbao", body, now_ts=now, path=path)
    data = {"draft_id": draft_id, "bug_id": None, "text": DRAFT_HEAD + body}
    alert_id = pilot_alert("pilot_draft", data, path)
    return _answer(True, "draft", data["text"], pilot_buttons("pilot_draft", data, alert_id))


def text(message, actor, now=None, path=None):
    """Next free text of Khanh in the ops chat: replaces the draft whose «Sửa chữ» was pressed in the last 10 minutes.
    None when no draft waits for text (the message is not ours)."""
    from db import pilot_bugs
    now = _now(now)
    if not config.is_admin(actor):
        return None
    _ensure_tables(path)
    with closing(connect(path)) as conn:
        raw = conn.execute("SELECT * FROM ops_alerts WHERE signal='pilot_draft' AND status='open' "
                           "AND confirm_code='edit' AND confirm_until>=? ORDER BY confirm_until DESC LIMIT 1",
                           (now,)).fetchone()
    body = str(message or "").strip()
    if not raw or not body:
        return None
    row = dict(raw)
    data = _data(row)
    draft = pilot_bugs.get_draft(data["draft_id"], path)
    if not draft or draft["status"] != "draft":
        return None
    pilot_bugs.set_draft(draft["id"], text=body, path=path)
    data["text"] = DRAFT_HEAD + body
    with closing(connect(path)) as conn:
        conn.execute("UPDATE ops_alerts SET data=?, confirm_code=NULL, confirm_until=NULL WHERE id=?",
                     (json.dumps(data, ensure_ascii=False), row["id"]))
        conn.commit()
    _log_only(path, row["id"], "pilot_draft", row["target"], "text", actor, now, True, "replaced")
    return _answer(True, "draft", data["text"], pilot_buttons("pilot_draft", data, row["id"]))
