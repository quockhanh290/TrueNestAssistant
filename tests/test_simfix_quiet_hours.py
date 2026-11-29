"""SIMFIX 2: a broker's own quiet hours (db.notify.set_quiet_hours) hold proactive messages until they end.

Rules kept from DECIDE25 (tests/acceptance/decide25/test_d25_quiet_hours.py): the viewing reminder always goes.
"""
import asyncio
import datetime as dt
import sqlite3
from contextlib import closing

import pytest

import db
from core import config
from db import send_queue, vntime
from reminders import feat_reminders
from reminder_helpers import FakeBot, create_broker, create_client, create_viewing, make_now

BROKER = 8561
DAY = (2026, 11, 3)


@pytest.fixture
def path(monkeypatch, tmp_path):
    p = str(tmp_path / "simfix_quiet.db")
    monkeypatch.setattr(config, "DB_PATH", p)
    monkeypatch.setenv("BOT_DB_PATH", p)
    db.init_db()
    create_broker(p, BROKER)
    return p


def _ts(h, m=0, day=DAY):
    return vntime.to_ts(make_now(day[0], day[1], day[2], h, m))


def _sent(path):
    with closing(sqlite3.connect(path)) as conn:
        rows = conn.execute("SELECT kind, sent_at FROM reminder_log WHERE status='sent' AND broker_id=?",
                            (BROKER,)).fetchall()
    return [(k, dt.datetime.fromtimestamp(t, vntime.VN_TZ)) for k, t in rows if t]


def _day_with_work(path):
    y, m, d = DAY
    client = create_client(path, BROKER, make_now(y, m, d, 7, 0))
    create_viewing(path, BROKER, make_now(y, m, d, 10, 0), client)


def _run(path, start_h, end_h):
    bot = FakeBot()

    class Ctx:
        pass
    ctx = Ctx()
    ctx.bot = bot
    t = make_now(*DAY, start_h, 0)
    end = make_now(*DAY, end_h, 0)
    while t < end:
        asyncio.run(feat_reminders.reminder_tick(ctx, now=t))
        t += dt.timedelta(minutes=5)
    return bot


def test_quiet_until_helper(path):
    assert db.broker_quiet_until(BROKER, _ts(9)) == _ts(9)                       # mode off
    db.set_quiet_hours(BROKER, {"mode": "night"})
    assert db.broker_quiet_until(BROKER, _ts(23)) == _ts(7, day=(2026, 11, 4))   # evening: ends tomorrow 07:00
    assert db.broker_quiet_until(BROKER, _ts(3)) == _ts(7)                       # small hours: ends today 07:00
    assert db.broker_quiet_until(BROKER, _ts(12)) == _ts(12)
    db.set_quiet_hours(BROKER, {"mode": "custom", "start": "08:00", "end": "10:00"})
    assert db.broker_quiet_until(BROKER, _ts(9, 30)) == _ts(10)
    assert db.broker_quiet_until(BROKER, _ts(10)) == _ts(10)


def test_morning_brief_waits_for_the_end_of_the_brokers_quiet_hours(path):
    _day_with_work(path)
    db.set_quiet_hours(BROKER, {"mode": "custom", "start": "08:00", "end": "09:30"})
    _run(path, 8, 11)
    brief = [t for k, t in _sent(path) if k == "morning_brief"]
    assert len(brief) == 1, _sent(path)
    assert brief[0].hour * 60 + brief[0].minute >= 9 * 60 + 30, f"sent inside the broker's quiet hours: {brief[0]}"


def test_without_quiet_hours_the_morning_brief_goes_at_eight(path):
    _day_with_work(path)
    _run(path, 8, 11)
    brief = [t for k, t in _sent(path) if k == "morning_brief"]
    assert len(brief) == 1 and brief[0].hour == 8, brief


def test_the_viewing_reminder_ignores_the_brokers_quiet_hours(path):
    y, m, d = DAY
    client = create_client(path, BROKER, make_now(y, m, d, 7, 0))
    create_viewing(path, BROKER, make_now(y, m, d, 11, 0), client)
    db.set_quiet_hours(BROKER, {"mode": "custom", "start": "08:00", "end": "12:00"})
    _run(path, 8, 11)
    assert any(k == "viewing_pre" for k, _ in _sent(path)), _sent(path)


def test_the_send_queue_holds_a_lead_style_message_until_quiet_hours_end(path):
    db.set_quiet_hours(BROKER, {"mode": "custom", "start": "12:00", "end": "14:00"})
    assert send_queue.enqueue("share_booking_nudge", "sb1", BROKER, {}, now=_ts(11), path=path)
    sent = []

    async def send(broker_id, payload):
        sent.append((broker_id, payload["_kind"]))

    asyncio.run(send_queue.send_due(send, now=_ts(12, 30), path=path))
    assert sent == [], "sent inside the broker's quiet hours"
    with closing(sqlite3.connect(path)) as conn:
        row = conn.execute("SELECT status, next_try_at FROM send_queue").fetchone()
    assert row[0] == "queued" and row[1] == _ts(14)
    asyncio.run(send_queue.send_due(send, now=_ts(14, 1), path=path))
    assert sent == [(BROKER, "share_booking_nudge")]
