"""T13FIX 06/12: the «căn mới phù hợp với khách» notice must leave reminder_log status='sent' once Telegram accepted it,
because core/pilot_progress.py T13 counts reminder_log kind='listing_match' AND status='sent'. Before the fix the row
stayed 'claimed' forever (send_listing_match_notice never called mark_sent), so T13 stayed «Chưa» for every broker.
Failed sends must NOT count: mark_failed (or skipped_blocked when the broker blocked the bot)."""
import asyncio
import time
from contextlib import closing

import pytest
from telegram.error import Forbidden, NetworkError

import db
from core import config
from core import pilot_progress as pp
from db.core import connect

OWNER = 7731


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t13.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    db.get_or_create_broker(OWNER, "b7731", "B7731")
    db.set_tier(OWNER, "pro")
    db.create_client(OWNER, name="Lan", requirements_raw="2PN Sơn Trà",
                     requirements={"bedrooms": 2, "district": "Sơn Trà", "min_price": 10_000_000, "max_price": 20_000_000})
    lid = db.create_listing(OWNER, status="submitted", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                            raw_text="", photo_file_ids=["p1", "p2", "p3"])
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?", (now, now, now, lid))
        conn.commit()
    return lid


class _Bot:
    def __init__(self, exc=None):
        self.exc, self.sent = exc, []

    async def send_message(self, **kw):
        if self.exc:
            raise self.exc
        self.sent.append(kw)


class _Ctx:
    def __init__(self, bot):
        self.bot = bot


T13 = next(t for t in pp.TASKS if t.code == "T13")


def _t13():
    with closing(connect()) as conn:
        return pp._measure(conn, T13, OWNER)


def _statuses():
    with closing(connect()) as conn:
        return [r[0] for r in conn.execute("SELECT status FROM reminder_log WHERE kind='listing_match' AND broker_id=?", (OWNER,))]


def _send(lid, bot):
    from reminders import feat_notify
    return asyncio.run(feat_notify.send_listing_match_notice(_Ctx(bot), {"broker_id": OWNER, "listing_id": lid, "now_ts": time.time()}))


def test_sent_notice_marks_sent_and_t13_done(world):
    assert _t13()["status"] == "todo"
    bot = _Bot()
    _send(world, bot)
    assert len(bot.sent) == 1
    assert _statuses() == ["sent"]
    m = _t13()
    assert m["status"] == "done" and m["count"] == 1 and m["first_at"]


def test_failed_send_is_not_counted(world):
    with pytest.raises(NetworkError):
        _send(world, _Bot(NetworkError("boom")))
    assert _statuses() == ["failed"]
    assert _t13()["status"] == "todo"


def test_blocked_broker_is_not_counted(world):
    with pytest.raises(Forbidden):
        _send(world, _Bot(Forbidden("bot was blocked by the user")))
    assert _statuses() == ["skipped_blocked"]
    assert _t13()["status"] == "todo"


def test_second_send_is_still_once_per_pair(world):
    bot = _Bot()
    _send(world, bot)
    _send(world, bot)
    assert len(bot.sent) == 1 and _statuses() == ["sent"]
