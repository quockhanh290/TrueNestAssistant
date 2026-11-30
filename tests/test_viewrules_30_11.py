"""Khanh 30/11: (1) a viewing is moved only to a time >= 60 min away; (2) the broker is reminded 30 min before."""
import asyncio
import sqlite3
import time
from contextlib import closing

import pytest

import db
from core import config
from db import vntime
from listings import write_core
from reminders import feat_remind_viewings
from reminders.feat_reminders import ReminderSender
from reminder_helpers import FakeBot, create_broker, create_client, make_now


@pytest.fixture(autouse=True)
def clean_db():
    db.init_db()
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        for (name,) in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            conn.execute("DELETE FROM " + name)


def _viewing(broker, when, *, created_before=7200, phone_hidden=False, phone="0901234567"):
    db.set_notify_pref(broker, "notify_viewing", True)
    client = create_client(config.DB_PATH, broker, when)
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE clients SET phone=?, phone_hidden=? WHERE id=?",
                     (phone, int(phone_hidden), client))
    vid = db.create_viewing(broker, client_id=client, client_name="Lan", listing_ids=[],
                            scheduled_at=vntime.to_ts(when), status="scheduled")
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("UPDATE viewings SET created_at=? WHERE id=?",
                     (vntime.to_ts(when) - created_before, vid))
    return vid


# ---------------------------------------------------------------- rule 1: move >= 60 minutes

def _clock(monkeypatch, now):
    monkeypatch.setattr(time, "time", lambda: now)


def test_move_to_less_than_an_hour_is_refused_on_the_server(monkeypatch):
    broker = 9301
    create_broker(None, broker)
    now = vntime.to_ts(make_now(2026, 12, 1, 10, 0))
    vid = _viewing(broker, make_now(2026, 12, 1, 15, 0))
    _clock(monkeypatch, now)
    result = write_core.reschedule_viewing(broker, vid, now + 59 * 60, source="web")
    assert result["ok"] is False and result["kind"] == "bad_time" and result["reason"] == "move_too_soon"
    assert "1 giờ" in result["text_vi"]
    assert db.get_viewing(vid)["scheduled_at"] == vntime.to_ts(make_now(2026, 12, 1, 15, 0))


def test_move_to_exactly_an_hour_or_more_is_accepted(monkeypatch):
    broker = 9302
    create_broker(None, broker)
    now = vntime.to_ts(make_now(2026, 12, 1, 10, 0))
    vid = _viewing(broker, make_now(2026, 12, 1, 15, 0))
    _clock(monkeypatch, now)
    result = write_core.reschedule_viewing(broker, vid, now + 3600, source="bot")
    assert result["ok"] and result["kind"] == "rescheduled"
    assert db.get_viewing(vid)["scheduled_at"] == now + 3600


def test_web_route_returns_the_same_refusal(monkeypatch):
    from webapp import api_clients_deals
    broker = 9303
    create_broker(None, broker)
    now = vntime.to_ts(make_now(2026, 12, 1, 10, 0))
    vid = _viewing(broker, make_now(2026, 12, 1, 15, 0))
    _clock(monkeypatch, now)
    body, status = api_clients_deals.reschedule_viewing_api(broker, vid, {"scheduled_at": now + 1800})
    assert status == 400 and body["reason"] == "move_too_soon" and "1 giờ" in body["error_vi"]


def test_unchanged_time_is_not_refused_by_the_rule(monkeypatch):
    broker = 9304
    create_broker(None, broker)
    when = make_now(2026, 12, 1, 10, 30)
    vid = _viewing(broker, when)
    _clock(monkeypatch, vntime.to_ts(make_now(2026, 12, 1, 10, 0)))
    result = write_core.reschedule_viewing(broker, vid, vntime.to_ts(when), source="web")
    assert result["ok"] and result["kind"] == "unchanged"


# ---------------------------------------------------------------- rule 2: broker 30-minute reminder

def _run(bot, now):
    return asyncio.run(feat_remind_viewings.run(ReminderSender(bot), now))


def _pre30(bot):
    return [c for c in bot.calls if "SĐT" in c[1] or "lịch xem nhà" in c[1]]


def test_broker_is_reminded_once_30_minutes_before_with_name_phone_and_app_button():
    broker = 9311
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 12, 1, 15, 0))
    bot = FakeBot()
    for hour, minute in ((13, 50), (14, 20), (14, 31), (14, 40), (14, 50)):   # 14:00 is the 60-minute reminder window
        _run(bot, make_now(2026, 12, 1, hour, minute))
    texts = [c[1] for c in bot.calls]
    mine = [c for c in bot.calls if "Điện thoại: 0901234567" in c[1]]
    assert len(mine) == 1, texts
    assert "Khách: Lan" in mine[0][1] and "15:00" in mine[0][1] and "còn" in mine[0][1]
    labels = [b.text for row in mine[0][2].inline_keyboard for b in row]
    assert "Xem lịch trong app" in labels


def test_not_sent_before_the_window_nor_after_the_start():
    broker = 9312
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 12, 1, 15, 0))
    bot = FakeBot()
    _run(bot, make_now(2026, 12, 1, 14, 20))    # 40 minutes ahead: too early
    _run(bot, make_now(2026, 12, 1, 14, 56))    # 4 minutes ahead: too late
    _run(bot, make_now(2026, 12, 1, 15, 5))
    assert not [c for c in bot.calls if "Điện thoại:" in c[1]]


def test_phone_is_left_out_while_the_client_number_is_hidden():
    broker = 9313
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 12, 1, 15, 0), phone_hidden=True)
    bot = FakeBot()
    _run(bot, make_now(2026, 12, 1, 14, 40))
    msgs = [c for c in bot.calls if any(b.text == "Xem lịch trong app"
                                        for row in c[2].inline_keyboard for b in row)]
    assert len(msgs) == 1 and "SĐT" not in msgs[0][1] and "0901234567" not in msgs[0][1]


def test_cancelled_viewing_gets_no_reminder():
    broker = 9314
    create_broker(None, broker)
    vid = _viewing(broker, make_now(2026, 12, 1, 15, 0))
    db.update_viewing(vid, status="cancelled")
    bot = FakeBot()
    _run(bot, make_now(2026, 12, 1, 14, 40))
    assert bot.calls == []


def test_moved_viewing_is_reminded_at_the_new_time_not_the_old_one():
    broker = 9315
    create_broker(None, broker)
    vid = _viewing(broker, make_now(2026, 12, 1, 15, 0))
    db.update_viewing(vid, scheduled_at=vntime.to_ts(make_now(2026, 12, 1, 17, 0)))
    bot = FakeBot()
    _run(bot, make_now(2026, 12, 1, 14, 40))       # old time: nothing
    assert bot.calls == []
    _run(bot, make_now(2026, 12, 1, 16, 40))       # new time: one reminder
    assert len([c for c in bot.calls if "Điện thoại:" in c[1]]) == 1


def test_sent_even_in_the_quiet_hours_like_the_hour_reminder():
    broker = 9316
    create_broker(None, broker)
    _viewing(broker, make_now(2026, 12, 1, 8, 10), created_before=7200)
    bot = FakeBot()
    _run(bot, make_now(2026, 12, 1, 7, 50))
    assert len([c for c in bot.calls if "Điện thoại:" in c[1]]) == 1
