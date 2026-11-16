"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

MORNINGBRIEF acceptance (3/11). Real incident: reminder_log holds morning_brief rows with status
'failed', Telegram error "Can't parse inlinekeyboardbutton: text buttons are not allowed in the
inline keyboard". Part 3: the bot log is flooded by the apscheduler executor.
The fake bot below refuses a button with no action field, like Telegram does (the repo's FakeBot
accepts anything, which is why the old tests never saw it).
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/morningbrief -q -p no:cacheprovider
"""
from contextlib import closing
import asyncio
import datetime as dt
import logging
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("MB_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="morningbrief_"), "scratch.db")
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import pytest  # noqa: E402
from telegram.error import BadRequest  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from reminders import feat_remind_digests  # noqa: E402
from db import remind_budget, vntime  # noqa: E402
from reminders.feat_reminders import ReminderSender  # noqa: E402
from reminder_helpers import make_now  # noqa: E402

# Exactly one of these must be set on every inline button (Bot API InlineKeyboardButton).
ACTION_FIELDS = ("callback_data", "url", "web_app", "switch_inline_query",
                 "switch_inline_query_current_chat", "switch_inline_query_chosen_chat",
                 "login_url", "copy_text", "pay", "callback_game")


def actions_of(button):
    return [f for f in ACTION_FIELDS if getattr(button, f, None)]


def all_buttons(markup):
    return [b for row in markup.inline_keyboard for b in row]


class StrictBot:
    """Records reply_markup and rejects text-only buttons the way Telegram does."""

    def __init__(self):
        self.calls = []

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        self.calls.append((chat_id, text, reply_markup))
        if reply_markup is not None:
            for b in all_buttons(reply_markup):
                if not actions_of(b):
                    raise BadRequest("Can't parse inlinekeyboardbutton: text buttons are not "
                                     "allowed in the inline keyboard")


BROKER = 7101
CLIENT = "cli:idle"


def _build(tmp_path, monkeypatch):
    path = tmp_path / "mb.db"
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db()
    now = make_now(2026, 11, 3, 8, 0)
    db.get_or_create_broker(BROKER, path=str(path))
    ts = vntime.to_ts(now)
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = ?", (ts, BROKER))
        conn.execute(
            "INSERT INTO clients (id, broker_id, name, status, urgency, viewed_listings, "
            "sent_listings, client_choice, created_at, updated_at, last_contact_at) "
            "VALUES (?, ?, 'Khach cu', 'new', 'normal', '[]', '[]', '', ?, ?, ?)",
            (CLIENT, BROKER, ts - 11 * 86400, ts - 11 * 86400, ts - 11 * 86400))
    # Backlog line already mentioned on two earlier days -> it is folded into
    # "Còn 1 việc cũ" and the brief gets the web-app "Hôm nay" shortcut button.
    for back in (2, 1):
        remind_budget.record_mentions(BROKER, ["client:" + CLIENT], now - dt.timedelta(days=back))
    db.set_notify_pref(BROKER, "notify_digest", False)  # keep the text small, brief comes from backlog
    return path, now


def _send_brief(now):
    bot = StrictBot()
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))
    return bot


def _brief_markups(bot):
    return [m for (_cid, _t, m) in bot.calls if m is not None]


def test_brief_has_content_for_the_broker(tmp_path, monkeypatch):
    # Guard: if the setup stops producing a brief, the button tests below would be vacuous.
    _path, now = _build(tmp_path, monkeypatch)
    bot = _send_brief(now)
    assert any(c[0] == BROKER and "Còn 1 việc cũ" in c[1] for c in bot.calls), bot.calls


def test_every_button_has_exactly_one_action(tmp_path, monkeypatch):
    _path, now = _build(tmp_path, monkeypatch)
    bot = _send_brief(now)
    markups = _brief_markups(bot)
    assert markups, "no brief with a keyboard was sent"
    bad = [(b.text, actions_of(b)) for m in markups for b in all_buttons(m)
           if len(actions_of(b)) != 1]
    assert not bad, "buttons without exactly one action field: %r" % bad


def test_callback_data_within_64_bytes(tmp_path, monkeypatch):
    _path, now = _build(tmp_path, monkeypatch)
    bot = _send_brief(now)
    for m in _brief_markups(bot):
        for b in all_buttons(m):
            if b.callback_data:
                assert len(str(b.callback_data).encode("utf-8")) <= 64, b.callback_data


def test_brief_is_logged_as_not_failed(tmp_path, monkeypatch):
    path, now = _build(tmp_path, monkeypatch)
    _send_brief(now)
    with closing(sqlite3.connect(path)) as conn, conn:
        rows = conn.execute("SELECT status FROM reminder_log WHERE kind = 'morning_brief' "
                            "AND broker_id = ?", (BROKER,)).fetchall()
    assert rows, "no morning_brief row in reminder_log"
    assert all(r[0] != "failed" for r in rows), rows


# ---------------------------------------------------------------- part 3: log flood
def test_apscheduler_executor_logger_is_not_info():
    # bot.py configures logging at import time (logging.basicConfig(INFO) + httpx set to WARNING).
    # Under pytest the root logger already has handlers, so basicConfig may be a no-op: the
    # effective level then tells nothing. The fix must set the logger's OWN level explicitly,
    # like the httpx line does, so we read .level (0 = not set).
    import bot  # noqa: F401
    lg = logging.getLogger("apscheduler.executors.default")
    assert lg.level >= logging.WARNING, (
        "apscheduler.executors.default own level=%s (0=unset): renter_send_tick logs 2 INFO lines/second"
        % lg.level)
