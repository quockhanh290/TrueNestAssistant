"""VIEWFIX 12/12 (luật «không bao giờ im lặng»): taps that used to end with no word now answer with existing words,
and a failed renter time save leaves a server trace."""
import asyncio
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock

BROKER = 7101


def _query(data, text=""):
    message = SimpleNamespace(text=text, reply_text=AsyncMock())
    return SimpleNamespace(data=data, from_user=SimpleNamespace(id=BROKER), answer=AsyncMock(), message=message,
                           edit_message_text=AsyncMock())


def _ctx(user_data=None):
    return SimpleNamespace(bot=SimpleNamespace(send_message=AsyncMock()), user_data=user_data or {})


def test_vw_time_retap_after_booking_says_the_button_is_old(monkeypatch):
    from broker_clients import feat_viewings
    monkeypatch.setattr(feat_viewings, "get_pronoun", lambda uid: "anh")
    q = _query("vw:time:1000", text="Đã đặt lịch xem ✓ Thứ Bảy 10:00")
    asyncio.run(feat_viewings.vw_pick_time(SimpleNamespace(callback_query=q), _ctx()))
    q.message.reply_text.assert_awaited_once()
    assert q.message.reply_text.await_args.args[0] == "Nút này đã cũ, anh bấm Menu để làm tiếp giúp em nhé."


def test_shq_reply_on_a_gone_question_says_closed(monkeypatch):
    from broker_clients import feat_share_questions as fsq
    monkeypatch.setattr(fsq.share_questions, "get_for_broker", lambda qid, broker: None)
    ctx = _ctx()
    asyncio.run(fsq.callback(SimpleNamespace(callback_query=_query("shq:reply:q1")), ctx))
    ctx.bot.send_message.assert_awaited_once()
    assert ctx.bot.send_message.await_args.kwargs == {"chat_id": BROKER, "text": fsq.CLOSED_TEXT}


def test_askq_reply_on_a_gone_question_says_closed(monkeypatch):
    import db.core
    from renter import feat_askq

    def connect(*a, **k):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE renter_questions (id TEXT, broker_id INTEGER, question_src TEXT, status TEXT)")
        return conn
    monkeypatch.setattr(db.core, "connect", connect)
    ctx = _ctx()
    asyncio.run(feat_askq.callback(SimpleNamespace(callback_query=_query("askq:reply:q1")), ctx))
    ctx.bot.send_message.assert_awaited_once()
    assert ctx.bot.send_message.await_args.kwargs == {"chat_id": BROKER, "text": feat_askq.INVITE_FAILED_TEXT}


def test_renter_times_write_failure_is_logged(monkeypatch, caplog):
    from renter import renter_schedule

    def broken(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")
    monkeypatch.setattr(renter_schedule.renter, "migrate", lambda path=None: None)
    monkeypatch.setattr(renter_schedule, "_valid_slots", lambda slots, now: [{"at": 1}])
    monkeypatch.setattr(renter_schedule, "connect", broken)
    with caplog.at_level("ERROR", logger="renter.renter_schedule"):
        out = renter_schedule.save_schedule(42, "req-viewfix", {"slots": []})
    assert out == ({"error": "write_failed"}, 500)
    assert any("req-viewfix" in r.getMessage() and r.exc_info for r in caplog.records)
