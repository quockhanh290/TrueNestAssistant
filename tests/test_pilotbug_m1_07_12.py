"""PILOTBUG lượt D (T13): tin M1 «căn sẵn có hợp khách vừa nhập» (cau-chu mục 8)."""
import asyncio
import time
from contextlib import closing

import pytest
from telegram.error import NetworkError

import db
from core import config
from core import pilot_progress as pp
from db.core import connect

OWNER = 7741
REQ = {"bedrooms": 2, "district": "Sơn Trà", "min_price": 10_000_000, "max_price": 20_000_000}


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


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "m1.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://example.test")
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 0)
    db.init_db()
    db.get_or_create_broker(OWNER, "b7741", "B7741")
    db.set_tier(OWNER, "pro")
    lid = db.create_listing(OWNER, status="submitted", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà"},
                            raw_text="", photo_file_ids=["p1", "p2", "p3"])
    now = time.time()
    with closing(connect()) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?", (now, now, now, lid))
        conn.commit()
    return lid


T13 = next(t for t in pp.TASKS if t.code == "T13")


def _t13():
    with closing(connect()) as conn:
        return pp._measure(conn, T13, OWNER)


def _statuses():
    with closing(connect()) as conn:
        return [r[0] for r in conn.execute("SELECT status FROM reminder_log WHERE kind='listing_match' AND broker_id=?", (OWNER,))]


def _pending():
    with closing(connect()) as conn:
        return conn.execute("SELECT COUNT(*) FROM outbox_notifications WHERE ntype='client_match' AND sent_at IS NULL").fetchone()[0]


def _client(req=REQ):
    cid = db.create_client(OWNER, name="Lan", requirements_raw="2PN Sơn Trà", requirements=req)
    db.queue_client_match_notice(OWNER, cid)
    return cid


def _send_m1(cid, bot):
    from reminders import feat_notify
    return asyncio.run(feat_notify.send_client_match_notice(_Ctx(bot), {"broker_id": OWNER, "client_id": cid, "now_ts": time.time()}))


def test_full_client_sends_m1_once_and_t13_done(world):
    assert _t13()["status"] == "todo"
    cid = _client()
    assert _pending() == 1
    bot = _Bot()
    _send_m1(cid, bot)
    assert len(bot.sent) == 1
    text = bot.sent[0]["text"]
    assert text.startswith("👥 Khách Lan — ")
    assert "Danh mục cho thuê của bạn có 1 căn phù hợp:" in text
    assert "1. " in text and "12tr" in text
    buttons = [b.text for row in bot.sent[0]["reply_markup"].inline_keyboard for b in row]
    assert buttons == ["📱 Xem 1 căn phù hợp", "Tắt thông báo này"]
    assert _statuses() == ["sent"]
    assert _t13()["status"] == "done"


def test_incomplete_client_sends_nothing(world):
    cid = _client({"bedrooms": 2, "district": "Sơn Trà"})      # no price
    assert _pending() == 0
    bot = _Bot()
    _send_m1(cid, bot)
    assert bot.sent == [] and _statuses() == []


def test_second_edit_does_not_repeat_pair(world):
    cid = _client()
    _send_m1(cid, _Bot())
    db.update_client(cid, broker_id=OWNER, requirements_raw="2PN", requirements=REQ)
    db.queue_client_match_notice(OWNER, cid)
    bot = _Bot()
    _send_m1(cid, bot)
    assert bot.sent == [] and _statuses() == ["sent"]


def test_new_listing_notice_does_not_repeat_pair(world):
    cid = _client()
    _send_m1(cid, _Bot())
    from reminders import feat_notify
    bot = _Bot()
    asyncio.run(feat_notify.send_listing_match_notice(_Ctx(bot), {"broker_id": OWNER, "listing_id": world, "now_ts": time.time()}))
    assert bot.sent == [] and _statuses() == ["sent"]


def test_failed_send_marks_failed_and_t13_not_done(world):
    cid = _client()
    with pytest.raises(NetworkError):
        _send_m1(cid, _Bot(NetworkError("down")))
    assert _statuses() == ["failed"]
    assert _t13()["status"] != "done"


def test_notify_off_sends_nothing(world):
    cid = _client()
    db.set_notify_pref(OWNER, "notify_match", False) if hasattr(db, "set_notify_pref") else None
    if not hasattr(db, "set_notify_pref"):
        pytest.skip("no set_notify_pref")
    bot = _Bot()
    _send_m1(cid, bot)
    assert bot.sent == []
