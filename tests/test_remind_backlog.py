import asyncio
import datetime as dt
import sqlite3

import config
import db
import feat_premium
import feat_remind_backlog
import feat_remind_digests
import feat_reminders
from db import remindlog, vntime
from feat_reminders import ReminderSender, three_day_bucket
from reminder_helpers import FakeBot, create_broker, make_now


def _prepare(path, monkeypatch):
    path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(config, "DB_PATH", str(path))
    db.init_db()


def _active(path, broker_id, now):
    create_broker(str(path), broker_id)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = ?", (vntime.to_ts(now), broker_id))


def _client(path, broker_id, client_id, now_ts, name="Khách"):
    with sqlite3.connect(path) as conn:
        conn.execute("INSERT INTO clients (id, broker_id, name, status, urgency, viewed_listings, sent_listings, client_choice, created_at, updated_at, last_contact_at) VALUES (?, ?, ?, 'new', 'normal', '[]', '[]', '', ?, ?, ?)", (client_id, broker_id, name, now_ts - 11 * 86400, now_ts - 11 * 86400, now_ts - 11 * 86400))


def _run(bot, now):
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))


def test_a_client_idle_for_ten_days_is_listed_every_third_day_not_every_day(tmp_path, monkeypatch):
    path = tmp_path / "bucket.db"; _prepare(path, monkeypatch)
    first = make_now(2026, 10, 19, 8, 0); _active(path, 101, first); _client(path, 101, "cli:idle", vntime.to_ts(first))
    db.set_notify_pref(101, "notify_digest", False)
    bot = FakeBot()
    for day in range(9):
        now = first + dt.timedelta(days=day); _active(path, 101, now); _run(bot, now)
    assert len(bot.calls) == 3


def test_backlog_sends_nothing_when_every_line_is_already_in_the_ledger(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"; _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 8, 0); _active(path, 102, now); _client(path, 102, "cli:idle", vntime.to_ts(now))
    key = str(three_day_bucket(now.date()))
    db.set_notify_pref(102, "notify_digest", False)
    assert remindlog.claim("client_backlog", "idle:cli:idle", key, 102, vntime.to_ts(now))
    assert remindlog.claim("client_backlog", "stale:cli:idle", key, 102, vntime.to_ts(now))
    bot = FakeBot(); _run(bot, now); assert not bot.calls


def test_unseen_reply_line_is_sent_on_days_zero_three_and_six(tmp_path, monkeypatch):
    path = tmp_path / "responses.db"; _prepare(path, monkeypatch)
    first = make_now(2026, 10, 19, 8, 0); _active(path, 120, first)
    _client(path, 120, "cli:reply", vntime.to_ts(first), "Reply client")
    ts = vntime.to_ts(first)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE clients SET created_at = ?, updated_at = ? WHERE id = 'cli:reply'", (ts, ts))
        conn.execute("INSERT INTO match_requests (id, broker_id, client_id, status, created_at, updated_at) VALUES ('req:reply', 120, 'cli:reply', 'open', ?, ?)", (ts - 4 * 86400, ts - 4 * 86400))
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, created_at, updated_at) VALUES ('resp:reply', 'req:reply', 999, ?, ?)", (ts - 2 * 86400, ts - 2 * 86400))
    db.set_notify_pref(120, "notify_digest", False)
    bot = FakeBot(); ctx = type("Ctx", (), {"bot": bot})()
    for day in range(7):
        current = first + dt.timedelta(days=day); _active(path, 120, current)
        asyncio.run(feat_reminders.reminder_tick(ctx, current))
    assert sum("phản hồi chưa xem" in call[1] for call in bot.calls) == 3, [call[1] for call in bot.calls]


def test_backlog_sends_one_message_per_broker_for_four_kinds_of_lines(tmp_path, monkeypatch):
    path = tmp_path / "four.db"; _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 8, 0); _active(path, 103, now); ts = vntime.to_ts(now)
    for suffix, name in (("idle", "Idle"), ("choice", "Choice"), ("response", "Response"), ("stale", "Stale")):
        _client(path, 103, "cli:" + suffix, ts, name)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE clients SET created_at = ? WHERE id IN ('cli:choice', 'cli:response', 'cli:stale')", (ts,))
        conn.execute("UPDATE clients SET sent_listings = ?, last_contact_at = ? WHERE id = 'cli:choice'", ('[{"sent_at": %d}]' % (ts - 3 * 86400), ts))
        conn.execute("INSERT INTO match_requests (id, broker_id, client_id, status, created_at, updated_at) VALUES ('req:one', 103, 'cli:response', 'open', ?, ?)", (ts - 3 * 86400, ts - 3 * 86400))
        conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, created_at, updated_at) VALUES ('resp:one', 'req:one', 999, ?, ?)", (ts - 2 * 86400, ts - 2 * 86400))
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: False)
    db.set_notify_pref(103, "notify_digest", False)
    bot = FakeBot(); _run(bot, now)
    assert len(bot.calls) == 1
    assert all(name in bot.calls[0][1] for name in ("Idle", "Choice", "Response", "Stale")), bot.calls[0][1]


def test_free_tier_broker_does_not_get_a_button_into_the_send2client_paywall(tmp_path, monkeypatch):
    path = tmp_path / "tier.db"; _prepare(path, monkeypatch)
    now = make_now(2026, 10, 18, 8, 0); _active(path, 104, now); _client(path, 104, "cli:choice", vntime.to_ts(now))
    with sqlite3.connect(path) as conn: conn.execute("UPDATE clients SET viewed_listings = '[\"tg:x\"]', sent_listings = '[{\"sent_at\": 1}]' WHERE id = 'cli:choice'")
    db.set_notify_pref(104, "notify_digest", False)
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: False); bot = FakeBot(); _run(bot, now)
    callbacks = [b.callback_data for row in bot.calls[0][2].inline_keyboard for b in row if b.callback_data]
    assert "send2client:followup:cli:choice" not in callbacks
    later = now + dt.timedelta(days=3); _active(path, 104, later)
    monkeypatch.setattr(feat_premium, "requires_tier", lambda *_: True)
    paid = FakeBot(); _run(paid, later)
    paid_callbacks = [b.callback_data for row in paid.calls[0][2].inline_keyboard for b in row if b.callback_data]
    assert "send2client:followup:cli:choice" in paid_callbacks


def test_backlog_never_shows_another_brokers_client(tmp_path, monkeypatch):
    path = tmp_path / "owners.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0)
    for broker in (105, 106): _active(path, broker, now)
    _client(path, 105, "cli:mine", vntime.to_ts(now), "Của tôi"); _client(path, 106, "cli:other", vntime.to_ts(now), "Người khác")
    original_get_client = db.get_client
    def scoped_get_client(client_id, path=None, broker_id=None):
        assert broker_id is not None
        return original_get_client(client_id, path=path, broker_id=broker_id)
    monkeypatch.setattr(db, "get_client", scoped_get_client)
    bot = FakeBot(); _run(bot, now); mine = next(call[1] for call in bot.calls if call[0] == 105)
    assert "Của tôi" in mine and "Người khác" not in mine


def test_morning_window_inactive_broker_and_preference_are_respected(tmp_path, monkeypatch):
    path = tmp_path / "window.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 107, now); _client(path, 107, "cli:idle", vntime.to_ts(now))
    bot = FakeBot(); _run(bot, now.replace(hour=7, minute=59)); assert not bot.calls
    db.set_notify_pref(107, "notify_followup", False); db.set_notify_pref(107, "notify_digest", False); _run(bot, now); assert not bot.calls
    _active(path, 108, now - dt.timedelta(days=31)); _client(path, 108, "cli:inactive", vntime.to_ts(now - dt.timedelta(days=31)))
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE brokers SET last_seen_at = ?, updated_at = ? WHERE user_id = 108", (vntime.to_ts(now - dt.timedelta(days=31)), vntime.to_ts(now - dt.timedelta(days=31))))
    _run(bot, now)
    assert not any(call[0] == 108 for call in bot.calls)
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = 107").fetchone()[0] == 0


def test_stale_listing_part_is_sent_at_most_once_every_three_days(tmp_path, monkeypatch):
    path = tmp_path / "stale.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 108, now)
    listing = db.create_listing(108, status="uncertain")
    with sqlite3.connect(path) as conn: conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?", (vntime.to_ts(now) - 15 * 86400, listing))
    bot = FakeBot()
    for offset in (0, 1, 2, 3, 6):
        current = now + dt.timedelta(days=offset); _active(path, 108, current); _run(bot, current)
    assert sum("Tin cũ:" in call[1] for call in bot.calls) == 3


def test_stale_listing_uses_confirmed_at_not_updated_at(tmp_path, monkeypatch):
    path = tmp_path / "confirmed.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 109, now)
    listing = db.create_listing(109, status="submitted"); ts = vntime.to_ts(now)
    with sqlite3.connect(path) as conn: conn.execute("UPDATE tg_listings SET confirmed_at = ?, updated_at = ? WHERE id = ?", (ts - 20 * 86400, ts - 60, listing))
    bot = FakeBot(); _run(bot, now); assert "quá 14 ngày" in bot.calls[0][1]


def test_stale_listing_days_old_uses_the_supplied_now_not_the_host_clock(tmp_path, monkeypatch):
    path = tmp_path / "fixed.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 1091, now)
    listing = db.create_listing(1091, status="submitted")
    with sqlite3.connect(path) as conn: conn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?", (vntime.to_ts(now) - 10 * 86400, listing))
    monkeypatch.setattr(db.today, "_now", lambda: vntime.to_ts(now) + 365 * 86400)
    assert db.today.listings_to_refresh(1091, limit=None, now=vntime.to_ts(now)) == []


def test_no_stale_part_when_nothing_is_old_and_buttons_are_routed(tmp_path, monkeypatch):
    path = tmp_path / "none.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 110, now); _client(path, 110, "cli:idle", vntime.to_ts(now))
    bot = FakeBot(); _run(bot, now); callbacks = [b.callback_data for row in bot.calls[0][2].inline_keyboard for b in row if b.callback_data]
    assert "Tin cũ:" not in bot.calls[0][1] and any(value.startswith("client:") for value in callbacks)


def test_backlog_uses_the_brokers_pronoun_and_short_routed_callbacks(tmp_path, monkeypatch):
    path = tmp_path / "pronoun.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0); _active(path, 111, now); _client(path, 111, "cli:pronoun", vntime.to_ts(now))
    db.update_broker(111, pronoun="chị"); bot = FakeBot(); _run(bot, now)
    callbacks = [b.callback_data for row in bot.calls[0][2].inline_keyboard for b in row if b.callback_data]
    assert bot.calls[0][1].startswith("☀️ Chào buổi sáng chị!")
    assert callbacks and all(len(value.encode()) <= 64 for value in callbacks)


def test_a_failed_send_for_one_broker_does_not_stop_the_next(tmp_path, monkeypatch):
    path = tmp_path / "failure.db"; _prepare(path, monkeypatch); now = make_now(2026, 10, 18, 8, 0)
    for broker in (112, 113): _active(path, broker, now); _client(path, broker, "cli:" + str(broker), vntime.to_ts(now))
    bot = FakeBot({112: RuntimeError("network")}); _run(bot, now)
    assert any(call[0] == 113 for call in bot.calls)
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT status FROM reminder_log WHERE broker_id = 112 LIMIT 1").fetchone()[0] == "failed"
