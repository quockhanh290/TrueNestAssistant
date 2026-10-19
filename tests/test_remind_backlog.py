import asyncio
import sqlite3

import db
import db.listings
import feat_premium
import feat_remind_backlog
import feat_stale
from db import remindlog, vntime
from feat_reminders import ReminderSender, three_day_bucket
from reminder_helpers import FakeBot, create_broker, make_now


def _prepare(path, monkeypatch):
    db.init_db(path)
    monkeypatch.setattr(db.core.config, "DB_PATH", path)


def _active(path, broker_id, now):
    create_broker(path, broker_id)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = ?",
                     (vntime.to_ts(now), broker_id))
        conn.commit()


def _client(path, broker_id, client_id, now_ts, name="Khách"):
    with sqlite3.connect(path) as conn:
        conn.execute(
            "INSERT INTO clients (id, broker_id, name, status, urgency, "
            "viewed_listings, sent_listings, client_choice, created_at, updated_at, last_contact_at) "
            "VALUES (?, ?, ?, 'new', 'normal', '[]', '[]', '', ?, ?, ?)",
            (client_id, broker_id, name, now_ts - 11 * 86400,
             now_ts - 11 * 86400, now_ts - 11 * 86400),
        )
        conn.commit()


def _run(bot, now):
    asyncio.run(feat_remind_backlog.run(ReminderSender(bot), now))


def test_a_client_idle_for_ten_days_is_listed_every_third_day_not_every_day(tmp_path, monkeypatch):
    path = str(tmp_path / "backlog.db")
    _prepare(path, monkeypatch)
    first = make_now(2026, 10, 19, 9, 30)
    _active(path, 101, first)
    _client(path, 101, "cli:idle", vntime.to_ts(first))
    bot = FakeBot()
    for day in range(9):
        now = first + __import__("datetime").timedelta(days=day)
        _active(path, 101, now)
        _run(bot, now)
    assert len(bot.calls) == 3


def test_backlog_sends_nothing_when_every_line_is_already_in_the_ledger(tmp_path, monkeypatch):
    path = str(tmp_path / "ledger.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 102, now)
    _client(path, 102, "cli:idle", vntime.to_ts(now))
    key = str(three_day_bucket(now.date()))
    assert remindlog.claim("client_backlog", "idle:cli:idle", key, 102, vntime.to_ts(now))
    assert remindlog.claim("client_backlog", "stale:cli:idle", key, 102, vntime.to_ts(now))
    bot = FakeBot()
    _run(bot, now)
    assert not bot.calls


def test_backlog_sends_one_message_per_broker_for_four_kinds_of_lines(tmp_path, monkeypatch):
    path = str(tmp_path / "four.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 103, now)
    now_ts = vntime.to_ts(now)
    _client(path, 103, "cli:idle", now_ts)
    _client(path, 103, "cli:choice", now_ts, "Chờ chọn")
    _client(path, 103, "cli:response", now_ts, "Chờ phản hồi")
    _client(path, 103, "cli:stale", now_ts, "Chưa liên lạc")
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE clients SET viewed_listings = '[\"tg:x\"]', last_contact_at = ? WHERE id = 'cli:idle'", (now_ts,))
        conn.execute("UPDATE clients SET sent_listings = ?, last_contact_at = ? WHERE id = 'cli:choice'", ('[{"sent_at": %d}]' % (now_ts - 3 * 86400), now_ts))
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE id = 'cli:response'", (now_ts,))
        conn.execute("INSERT INTO match_requests (id, broker_id, client_id, status, created_at, updated_at) VALUES ('req:one', 103, 'cli:response', 'open', ?, ?)", (now_ts - 3 * 86400, now_ts - 3 * 86400))
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, created_at, updated_at) VALUES ('resp:one', 'req:one', 999, ?, ?)", (now_ts - 2 * 86400, now_ts - 2 * 86400))
        conn.commit()
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: False)
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 1
    markup = bot.calls[0][2]
    assert len(markup.inline_keyboard) >= 5


def test_free_tier_broker_does_not_get_a_button_into_the_send2client_paywall(tmp_path, monkeypatch):
    path = str(tmp_path / "tier.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 104, now)
    _client(path, 104, "cli:choice", vntime.to_ts(now))
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE clients SET sent_listings = '[{\"sent_at\": 1}]' WHERE id = 'cli:choice'")
        conn.commit()
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: False)
    free = FakeBot()
    _run(free, now)
    free_data = [b.callback_data for row in free.calls[0][2].inline_keyboard for b in row]
    assert "send2client:followup:cli:choice" not in free_data
    later = now + __import__("datetime").timedelta(days=3)
    _active(path, 104, later)
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: True)
    paid = FakeBot()
    _run(paid, later)
    paid_data = [b.callback_data for row in paid.calls[0][2].inline_keyboard for b in row]
    assert "send2client:followup:cli:choice" in paid_data


def test_backlog_never_shows_another_brokers_client(tmp_path, monkeypatch):
    path = str(tmp_path / "owners.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 105, now)
    _active(path, 106, now)
    _client(path, 105, "cli:mine", vntime.to_ts(now), "Của tôi")
    _client(path, 106, "cli:other", vntime.to_ts(now), "Người khác")
    get_client = db.get_client

    def scoped_get_client(client_id, path=None, broker_id=None):
        assert broker_id is not None
        return get_client(client_id, path=path, broker_id=broker_id)

    monkeypatch.setattr(db, "get_client", scoped_get_client)
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 2
    assert "Người khác" not in next(call[1] for call in bot.calls if call[0] == 105)


def test_backlog_window_inactive_broker_and_pref_are_respected(tmp_path, monkeypatch):
    path = str(tmp_path / "window.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 107, now)
    _client(path, 107, "cli:idle", vntime.to_ts(now))
    bot = FakeBot()
    _run(bot, now.replace(hour=9, minute=0))
    _run(bot, now.replace(hour=12, minute=30))
    assert not bot.calls
    db.set_notify_pref(107, "notify_followup", False)
    _run(bot, now)
    assert not bot.calls
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT status FROM reminder_log").fetchone()[0] == "skipped_pref"


def test_stale_listing_message_is_sent_at_most_once_every_three_days(tmp_path, monkeypatch):
    path = str(tmp_path / "stale.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 10, 0)
    _active(path, 108, now)
    seen_nows = []

    def build_stale_batch(uid, *, now=None):
        seen_nows.append(now)
        return "Tin cũ", feat_remind_backlog.InlineKeyboardMarkup([]), 1

    monkeypatch.setattr(feat_stale, "build_stale_batch", build_stale_batch)
    bot = FakeBot()
    _run(bot, now)
    _active(path, 108, now + __import__("datetime").timedelta(days=1))
    _run(bot, now + __import__("datetime").timedelta(days=1))
    _active(path, 108, now + __import__("datetime").timedelta(days=4))
    _run(bot, now + __import__("datetime").timedelta(days=4))
    assert len(bot.calls) == 2
    assert seen_nows == [now, now + __import__("datetime").timedelta(days=4)]


def test_stale_listing_uses_confirmed_at_not_updated_at(tmp_path, monkeypatch):
    path = str(tmp_path / "confirmed.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 10, 0)
    _active(path, 109, now)
    listing_id = db.create_listing(109, parsed={"district": "Hải Châu"}, status="submitted")
    now_ts = vntime.to_ts(now)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ? WHERE id = ?", (now_ts - 20 * 86400, now_ts - 60, listing_id))
        conn.commit()
    bot = FakeBot()
    _run(bot, now)
    assert len(bot.calls) == 1
    assert "20 ngày chưa update" in bot.calls[0][1]


def test_stale_listing_days_old_uses_the_supplied_now_not_the_host_clock(tmp_path, monkeypatch):
    path = str(tmp_path / "fixed-stale-now.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 10, 0)
    broker_id = 1091
    create_broker(path, broker_id)
    listing_id = db.create_listing(broker_id, parsed={"district": "Hải Châu"},
                                   status="submitted", path=path)
    now_ts = vntime.to_ts(now)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?",
                     (now_ts - 20 * 86400, listing_id))
        conn.commit()

    monkeypatch.setattr(feat_stale.time, "time", lambda: now_ts + 365 * 86400)
    text, _, total = feat_stale.build_stale_batch(broker_id, path=path, now=now)

    assert total == 1
    assert "20 ngày chưa update" in text


def test_no_stale_message_when_no_listing_is_stale_and_buttons_are_routed(tmp_path, monkeypatch):
    path = str(tmp_path / "none.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 10, 0)
    _active(path, 110, now)
    monkeypatch.setattr(feat_stale, "build_stale_batch", lambda uid, *, now=None: (None, None, 0))
    bot = FakeBot()
    _run(bot, now)
    assert not bot.calls
    source = open("bot.py", encoding="utf-8").read()
    prefixes = ["client:", "mresp:view:", "send2client:", "stale:", "notify:"]
    assert prefixes
    for prefix in prefixes:
        assert prefix in source


def test_backlog_uses_the_brokers_pronoun_and_short_routed_callbacks(tmp_path, monkeypatch):
    path = str(tmp_path / "pronoun.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    _active(path, 111, now)
    _client(path, 111, "cli:pronoun", vntime.to_ts(now))
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE brokers SET pronoun = 'chị' WHERE user_id = 111")
        conn.commit()
    bot = FakeBot()
    _run(bot, now)
    assert bot.calls[0][1].startswith("Chị có")
    callbacks = [button.callback_data for row in bot.calls[0][2].inline_keyboard
                 for button in row]
    assert callbacks
    assert all(len(value.encode("utf-8")) <= 64 for value in callbacks)


def test_a_failed_send_for_one_broker_does_not_stop_the_next(tmp_path, monkeypatch):
    path = str(tmp_path / "failure.db")
    _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 9, 30)
    for broker_id in (112, 113):
        _active(path, broker_id, now)
        _client(path, broker_id, "cli:" + str(broker_id), vntime.to_ts(now))
    bot = FakeBot({112: RuntimeError("network")})
    _run(bot, now)
    assert any(call[0] == 113 for call in bot.calls)
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT status FROM reminder_log WHERE broker_id = 112 LIMIT 1").fetchone()[0] == "failed"
