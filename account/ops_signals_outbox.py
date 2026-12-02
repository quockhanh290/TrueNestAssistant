"""OUTBOXDROP (02/12): ops signals for web->bot rows the broker bot could not deliver for good.

Logic only. The facts are written by the outbox dispatchers into db.outbox_block; here they become signals:
  * outbox_unknown_kind: a row of a kind no dispatcher knows (a programming error), once per kind per day.
  * broker_blocked_bot: a broker blocked the bot (or the chat is gone); one signal while the flag stands,
    it ends by itself when the broker writes to the bot again.
"""
from __future__ import annotations

from contextlib import closing

from db import outbox_block
from db import vntime
from db.core import connect

from account.ops_signals_system import _action, _parts


def outbox_unknown_kind(now, path=None):
    day = vntime.fmt(now, "%Y-%m-%d")
    return [{"key": f"outbox_unknown_kind:{item['kind']}:{day}", "signal": "outbox_unknown_kind",
             "target": item["kind"], "data": {"kind": item["kind"], "n": int(item["n"])}}
            for item in outbox_block.unknown_kinds_on(day, path)]


def _name(broker_id, path):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute("SELECT display_name, name FROM brokers WHERE user_id=?", (broker_id,)).fetchone()
        return (row["display_name"] or row["name"] or "") if row else ""
    except Exception:
        return ""


def broker_blocked_bot(now, path=None):
    return [{"key": f"broker_blocked_bot:{row['broker_id']}:{int(row['blocked_at'])}", "signal": "broker_blocked_bot",
             "target": str(row["broker_id"]),
             "data": {"broker_id": int(row["broker_id"]), "name": _name(row["broker_id"], path)[:40],
                      "at": row["blocked_at"]}}
            for row in outbox_block.blocked_rows(path)]


READERS = (outbox_unknown_kind, broker_blocked_bot)


def _text_outbox_unknown_kind(data):
    return _parts(f"📭 Tin web gửi bot loại lạ «{str(data.get('kind') or '?')[:40]}» bị bỏ, "
                  f"{int(data.get('n') or 0)} lần hôm nay.",
                  "Nếu bỏ mặc: môi giới không nhận loại tin này.",
                  "Nên làm: xem log rồi báo lập trình sửa.")


def _text_broker_blocked_bot(data):
    who = data.get("name") or f"mã {data.get('broker_id')}"
    return _parts(f"🚫 Môi giới {who} đã chặn bot hoặc không nhắn được.",
                  "Nếu bỏ mặc: mọi tin gửi cho họ bị bỏ qua.",
                  "Nên làm: nhờ họ nhắn /start cho bot, cờ tự gỡ.")


TEXTS = {"outbox_unknown_kind": _text_outbox_unknown_kind, "broker_blocked_bot": _text_broker_blocked_bot}

LABELS = {
    "outbox_unknown_kind": lambda d: [("Xem log", "logs")],
    "broker_blocked_bot": lambda d: [("Xem log", "logs")],
}


def _logs(data, actor, now, path):
    return {"ok": True, "kind": "run", "text": "Đã lấy log", "run": {"op": "logs", "target": "broker"}}


ACTIONS = {
    ("outbox_unknown_kind", "logs"): _action(_logs, False),
    ("broker_blocked_bot", "logs"): _action(_logs, False),
}
