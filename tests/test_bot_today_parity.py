"""BOT-D6: reminder and Today API selections share db.today readers."""
import asyncio
import datetime as dt
import os
import sqlite3
import tempfile

import config
import db
import db.today as today
import feat_remind_backlog
import feat_remind_digests
import feat_stale
from db import vntime
from feat_reminders import ReminderSender
from parity_helpers import snapshot, web_call
from reminder_helpers import FakeBot


BROKER = 916006


def _setup(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(prefix="tn_bot_today_"), "bot_today.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    now = dt.datetime(2026, 10, 18, 9, 30, tzinfo=vntime.VN_TZ)
    now_ts = vntime.to_ts(now)
    db.get_or_create_broker(BROKER, "bot-d6", "BOT-D6")
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE brokers SET last_seen_at = ? WHERE user_id = ?",
                     (now_ts, BROKER))
        for index in range(7):
            urgency = "urgent" if index == 0 else "normal"
            created = now_ts if index == 0 else now_ts - 5 * 86400
            conn.execute(
                "INSERT INTO clients (id, broker_id, name, status, urgency, "
                "viewed_listings, sent_listings, created_at, updated_at, last_contact_at) "
                "VALUES (?, ?, ?, 'new', ?, '[]', '[]', ?, ?, ?)",
                ("bot-d6-client-%s" % index, BROKER, "Khách %s" % index,
                 urgency, created, created, created),
            )
        conn.commit()
    old = now_ts - 20 * 86400
    stale_ids = [db.create_listing(BROKER, status=status)
                 for status in ("submitted", "submitted", "uncertain")]
    recent = db.create_listing(BROKER, status="submitted")
    ten_days = now_ts - 10 * 86400
    with sqlite3.connect(path) as conn:
        for listing_id in stale_ids:
            conn.execute(
                "UPDATE tg_listings SET confirmed_at = NULL, updated_at = ?, created_at = ? WHERE id = ?",
                (old, old, listing_id),
            )
        conn.execute(
            "UPDATE tg_listings SET confirmed_at = NULL, updated_at = ?, created_at = ? WHERE id = ?",
            (ten_days, ten_days, recent),
        )
        conn.commit()
    for hour in (10, 15):
        db.create_viewing(BROKER, client_name="Khách xem %s" % hour,
                          scheduled_at=vntime.to_ts(now.replace(hour=hour)))
    return now, recent


def _shared(now):
    now_ts = vntime.to_ts(now)
    start = vntime.to_ts(now.replace(hour=0, minute=0, second=0, microsecond=0))
    end = start + 86400
    return (today.followup_clients_for(BROKER, limit=None, now=now_ts),
            today.viewings_for_day(BROKER, start, end),
            today.listings_to_refresh(BROKER, limit=None, now=now_ts))


def test_morning_digest_uses_today_counts_and_lists(monkeypatch):
    now, recent = _setup(monkeypatch)
    start = vntime.to_ts(now.replace(hour=0, minute=0, second=0, microsecond=0))
    bot = FakeBot()
    asyncio.run(feat_remind_digests._send_window(
        ReminderSender(bot), now.replace(hour=8), "digest_morning",
        feat_remind_digests._morning))
    followups, viewings, listings = _shared(now)
    text = bot.calls[0][1]
    assert len(followups) == 7 and len(viewings) == 2 and len(listings) == 3
    assert "7 khách cần follow-up" in text
    assert "3 tin hơn 14 ngày chưa xác nhận" in text
    assert text.count("Dẫn ") == 2
    assert recent not in {row["id"] for row in listings}
    assert snapshot(("clients", "viewings", "tg_listings"))["clients"]


def test_backlog_includes_urgent_today_followup(monkeypatch):
    now, _recent = _setup(monkeypatch)
    bot = FakeBot()
    asyncio.run(feat_remind_backlog.run(ReminderSender(bot), now))
    followups, _viewings, _listings = _shared(now)
    text = next(call[1] for call in bot.calls if call[0] == BROKER)
    assert len(followups) == 7
    # The backlog has no aggregate count; every shared follow-up row,
    # including the urgent client created today, appears once.
    assert all("Khách %s" % index in text for index in range(7))


def test_stale_reminder_uses_today_count_and_excludes_ten_day_listing(monkeypatch):
    now, recent = _setup(monkeypatch)
    bot = FakeBot()
    asyncio.run(feat_remind_backlog.run(ReminderSender(bot), now.replace(hour=10)))
    _followups, _viewings, listings = _shared(now)
    text = next(call[1] for call in bot.calls if "tin cũ cần cập nhật" in call[1])
    assert len(listings) == 3
    assert "<b>3</b>" in text
    assert recent not in {row["id"] for row in listings}


def test_today_http_uses_the_same_shared_rows(monkeypatch):
    now, recent = _setup(monkeypatch)
    followups, viewings, listings = _shared(now)
    # The real HTTP handler derives its Vietnam-day window from this clock.
    monkeypatch.setattr(vntime, "now", lambda: now)
    status, body = web_call("GET", "/api/today", None, BROKER)
    assert status == 200, body
    assert len(body["followups"]) == len(followups) == 7
    assert len(body["viewings"]) == len(viewings) == 2
    assert body["stale_listings"]["count"] == len(listings) == 3
    assert recent not in {row["id"] for row in listings}
