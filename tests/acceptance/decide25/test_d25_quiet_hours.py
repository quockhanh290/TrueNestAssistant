"""DECIDE25: no automatic message in quiet hours except the viewing reminder (owner 25/10, E2E T5).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decisions 25/10 (memory project-e2e-gap-decisions-25-10):
  - the viewing reminder always goes, even early in the morning;
  - the evening digest and every other automatic message do not go in quiet hours;
  - the viewing reminder does not count toward the 3-automatic-messages-a-day
    cap (the cap itself is not in the code yet: grep of feat_remind*.py and
    db/remindlog.py finds no daily count; it belongs to queue C, T2/T3). The
    guard below keeps the decision when that cap lands.
Measured on main dce9b81 (rule R8): quiet hours are before 08:00 or from 21:00
(feat_reminders.py:87-89, feat_remind_viewings.py:88-89); the evening digest
window is 21:00-22:30 (feat_remind_digests.py:262-264), so it always goes inside
quiet hours (E2E T5: sent at 21:05).
Real path: feat_reminders.reminder_tick, the five-minute job, every 5 minutes
over one Vietnam day; what went out is read from reminder_log (status 'sent').
"""
from contextlib import closing
import asyncio
import datetime as dt
import sqlite3

import pytest

from core import config
import db
from reminders import feat_reminders
from db import vntime
from reminder_helpers import FakeBot, create_broker, create_client, create_viewing, make_now
from d25_harness import XF

BROKER = 8551
DAY = (2026, 11, 3)          # a future Vietnam day: viewings need created_at 20 min before


@pytest.fixture
def path(monkeypatch, tmp_path):
    p = str(tmp_path / "decide25_quiet.db")
    monkeypatch.setattr(config, "DB_PATH", p)
    monkeypatch.setenv("BOT_DB_PATH", p)
    db.init_db()
    create_broker(p, BROKER)
    return p


class _Ctx:
    def __init__(self):
        self.bot = FakeBot()


def _busy_day(path):
    """A day with work for every digest plus two viewings: 19:30 and 06:45 next morning."""
    y, m, d = DAY
    client = create_client(path, BROKER, make_now(y, m, d, 7, 0))
    create_viewing(path, BROKER, make_now(y, m, d, 10, 0), client)       # feedback + digests
    create_viewing(path, BROKER, make_now(y, m, d, 19, 30), client)      # evening viewing
    nxt = dt.date(y, m, d) + dt.timedelta(days=1)
    create_viewing(path, BROKER, make_now(nxt.year, nxt.month, nxt.day, 6, 45), client)


def _run_day(ctx):
    y, m, d = DAY
    t = make_now(y, m, d, 8, 0)
    end = t + dt.timedelta(days=1)
    while t < end:
        asyncio.run(feat_reminders.reminder_tick(ctx, now=t))
        t += dt.timedelta(minutes=5)


def _sent(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        rows = conn.execute("SELECT kind, sent_at FROM reminder_log WHERE status = 'sent'"
                            " AND broker_id = ?", (BROKER,)).fetchall()
    return [(kind, dt.datetime.fromtimestamp(ts, vntime.VN_TZ)) for kind, ts in rows if ts]


def test_only_viewing_reminders_go_out_in_quiet_hours(path):
    _busy_day(path)
    _run_day(_Ctx())
    quiet = [(k, t.strftime("%H:%M")) for k, t in _sent(path)
             if feat_reminders.in_quiet_hours(t) and k != "viewing_pre"]
    assert quiet == [], f"T5: automatic messages sent in quiet hours: {quiet}"


def test_evening_digest_goes_once_before_quiet_hours(path):
    _busy_day(path)
    _run_day(_Ctx())
    evening = [t for k, t in _sent(path) if k == "digest_evening"]
    assert len(evening) == 1, f"the evening digest must still go once a day: {evening}"
    assert not feat_reminders.in_quiet_hours(evening[0]), \
        f"T5: evening digest sent at {evening[0]:%H:%M}, inside quiet hours"


# ---------------------------------------------------------------- controls (green on main, must stay green)

def test_early_morning_viewing_reminder_still_goes_in_quiet_hours(path):
    _busy_day(path)
    _run_day(_Ctx())
    pre = sorted(t.strftime("%H:%M") for k, t in _sent(path) if k == "viewing_pre")
    assert any(feat_reminders.in_quiet_hours(dt.datetime.strptime(x, "%H:%M").replace(
        tzinfo=vntime.VN_TZ)) for x in pre), f"the 06:45 viewing reminder must go early: {pre}"


def test_viewing_reminders_go_out_on_a_busy_day(path):
    # Guard for the owner rule "viewing reminders are outside the 3-a-day cap":
    # on a day with morning, midday and feedback messages, all three viewing
    # reminders (10:00, 19:30 and 06:45 next morning) still go.
    _busy_day(path)
    _run_day(_Ctx())
    kinds = [k for k, _ in _sent(path)]
    assert kinds.count("viewing_pre") == 3, kinds
    assert len([k for k in kinds if k != "viewing_pre"]) >= 3, \
        f"setup: the day must already carry 3 other automatic messages: {kinds}"
