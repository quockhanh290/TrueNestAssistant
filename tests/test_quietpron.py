"""QUIETPRON: a broker's own quiet hours (db.notify.set_quiet_hours) also hold the proactive messages the bot
sends straight, not only the reminders (SIMFIX 2 covered ReminderSender + send_queue).

Held, never dropped: web->bot outbox rows keep their place (not_before), jobs' one-off texts go to the outbox as
``broker_text``, the link reminder is simply not claimed. Replies to something the broker just did are exempt.
"""
import asyncio
import datetime as dt
import time
from types import SimpleNamespace

import pytest

import db
from broker_clients import feat_match
from core import config
from db import notify as db_notify, vntime
from reminder_helpers import FakeBot, make_now
from test_match_parity import BROKER as LEAD_REQUESTER, OTHER as LEAD_RECEIVER, _lead_request, match_db  # noqa: F401

A, B = 8731, 8732
NIGHT = vntime.to_ts(make_now(2026, 11, 3, 23, 0))            # 23:00 VN, inside 23:00-06:00
MORNING = vntime.to_ts(make_now(2026, 11, 4, 6, 0))           # night mode ends


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "quietpron.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (A, B):
        db.get_or_create_broker(uid, "u%d" % uid, "MG %d" % uid)
    return path


class Clock:
    def __init__(self, monkeypatch, ts):
        self.ts = ts
        monkeypatch.setattr(db.core, "_now", lambda: self.ts)
        monkeypatch.setattr(db_notify, "_now", lambda: self.ts)


@pytest.fixture
def clock(env, monkeypatch):
    return Clock(monkeypatch, NIGHT)


def _ctx():
    return SimpleNamespace(bot=FakeBot(), user_data={})


def _flush(ctx):
    asyncio.run(feat_match.send_outbox_notifications(ctx))
    return [(c[0], c[1]) for c in ctx.bot.calls]


def _rows():
    from db.core import connect
    from contextlib import closing
    with closing(connect()) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT ntype, sent_at, not_before FROM outbox_notifications ORDER BY created_at")]


KINDS = {
    # ntype -> payload (feat_match.send_outbox_notifications branches)
    "xbroker_notice": {"broker_id": A, "text_vi": "Căn đã được xác nhận."},          # feat_match.py xbroker_notice
    "broker_text": {"broker_id": A, "text": "Bài chờ đã hết hạn."},                   # QUIETPRON branch
    "listing_report": {"broker_id": A, "listing_id": "L1", "text_html": "Có báo cáo mới X",
                       "buttons": []},                                               # listing_report branch
}


@pytest.mark.parametrize("ntype", sorted(KINDS))
def test_outbox_dm_waits_for_the_end_of_quiet_hours_then_goes(env, clock, ntype):
    db.set_quiet_hours(A, {"mode": "night"})
    db_notify.queue_notification(ntype, None, KINDS[ntype])
    ctx = _ctx()
    assert _flush(ctx) == []                                         # 23:00: held
    [row] = _rows()
    assert row["sent_at"] is None and row["not_before"] == MORNING   # kept, not dropped
    clock.ts = MORNING - 60
    assert _flush(ctx) == []                                         # one minute early: still held
    clock.ts = MORNING
    sent = _flush(ctx)
    assert len(sent) == 1 and sent[0][0] == A                        # goes to the right broker
    assert _rows()[0]["sent_at"] is not None


def test_outbox_dm_without_quiet_hours_goes_at_once(env, clock):
    db_notify.queue_notification("broker_text", None, KINDS["broker_text"])
    assert _flush(_ctx()) == [(A, "Bài chờ đã hết hạn.")]


def test_held_rows_keep_their_order_and_do_not_block_other_brokers(env, clock):
    db.set_quiet_hours(A, {"mode": "night"})
    db_notify.queue_notification("broker_text", None, {"broker_id": A, "text": "một"})
    clock.ts += 1
    db_notify.queue_notification("broker_text", None, {"broker_id": B, "text": "của B"})
    clock.ts += 1
    db_notify.queue_notification("broker_text", None, {"broker_id": A, "text": "hai"})
    ctx = _ctx()
    assert _flush(ctx) == [(B, "của B")]                             # B is not quiet: not held behind A
    clock.ts = MORNING
    assert _flush(ctx) == [(B, "của B"), (A, "một"), (A, "hai")]     # A's two texts in the original order


def test_urgent_or_reply_kinds_are_not_held(env, clock):
    # deal_fee_instructions answers a deal the broker just closed (reply, not unprompted): not in QUIET_OUTBOX_KINDS
    assert "deal_fee_instructions" not in db_notify.QUIET_OUTBOX_KINDS
    assert "bridge_link_send" not in db_notify.QUIET_OUTBOX_KINDS


def test_match_close_holds_only_the_quiet_broker(env, clock):
    db.set_quiet_hours(A, {"mode": "night"})
    db_notify.queue_notification("match_close", "req1", {"notices": [
        {"broker_id": A, "text_vi": "Yêu cầu đã đóng (A)."}, {"broker_id": B, "text_vi": "Yêu cầu đã đóng (B)."}]})
    ctx = _ctx()
    assert _flush(ctx) == [(B, "Yêu cầu đã đóng (B).")]
    clock.ts = MORNING
    assert _flush(ctx) == [(B, "Yêu cầu đã đóng (B)."), (A, "Yêu cầu đã đóng (A).")]


class _Ctx:
    def __init__(self):
        self.sent = []

        async def send_message(**kwargs):
            self.sent.append(kwargs)
        self.bot = type("Bot", (), {"send_message": staticmethod(send_message)})()


def test_cross_broker_lead_waits_for_the_receivers_quiet_hours(match_db, monkeypatch):  # noqa: F811
    clk = Clock(monkeypatch, NIGHT)
    mr = _lead_request()
    db.set_quiet_hours(LEAD_RECEIVER, {"mode": "night"})
    ctx = _Ctx()
    assert asyncio.run(feat_match.notify_matching_brokers(ctx, mr)) == 0
    assert ctx.sent == []
    [row] = _rows()
    assert row["ntype"] == "xbroker_lead" and row["not_before"] == MORNING
    clk.ts = MORNING
    ctx2 = _Ctx()
    asyncio.run(feat_match.send_outbox_notifications(ctx2))
    [msg] = ctx2.sent
    assert msg["chat_id"] == LEAD_RECEIVER and "Có lead mới phù hợp" in msg["text"]   # feat_match.py lead text


def test_expiry_notice_and_draft_nudge_wait_for_quiet_hours(env, clock, monkeypatch):
    import bot
    from intake import review_queue
    db.set_quiet_hours(A, {"mode": "night"})
    monkeypatch.setattr(review_queue, "expire_due", lambda: [
        {"broker_id": A, "label": "Căn Sơn Trà", "parked": None, "messages": None}])
    monkeypatch.setattr(review_queue, "draft_nudges_due", lambda: [{"broker_id": A, "count": 2}])
    ctx = _ctx()
    asyncio.run(bot._expire_duplicate_holds_job(ctx))
    assert ctx.bot.calls == []                                       # nothing sent at 23:00
    held = [r for r in _rows() if r["ntype"] == "broker_text"]
    assert len(held) == 2 and all(r["not_before"] == MORNING for r in held)
    monkeypatch.setattr(review_queue, "expire_due", lambda: [])
    monkeypatch.setattr(review_queue, "draft_nudges_due", lambda: [])
    clock.ts = MORNING
    sent = _flush(ctx)
    assert [c for c, _t in sent] == [A, A]
    assert "Căn Sơn Trà" in sent[0][1] and "Còn 2 căn nháp" in sent[1][1]


def test_bridge_link_reminder_is_not_claimed_in_quiet_hours(env, monkeypatch):
    from db import bridge_links as bl
    from intake import feat_bridge_link as fbl
    bl.issue_code(A, "zalo")
    import sqlite3
    c = sqlite3.connect(env)
    c.execute("UPDATE bridge_link_reminders SET due_at = 0")
    c.commit()
    c.close()
    now = dt.datetime.fromtimestamp(time.time(), vntime.VN_TZ)
    start = (now - dt.timedelta(hours=1)).strftime("%H:%M")
    end = (now + dt.timedelta(hours=1)).strftime("%H:%M")
    db.set_quiet_hours(A, {"mode": "custom", "start": start, "end": end})
    sent = []

    class Bot:
        async def send_photo(self, **kw):
            sent.append(kw)

        async def send_message(self, **kw):
            sent.append(kw)
    asyncio.run(fbl.remind_job(SimpleNamespace(bot=Bot())))
    assert sent == []
    db.set_quiet_hours(A, {"mode": "off"})                           # quiet hours over
    asyncio.run(fbl.remind_job(SimpleNamespace(bot=Bot())))
    assert len(sent) == 1 and sent[0]["chat_id"] == A
