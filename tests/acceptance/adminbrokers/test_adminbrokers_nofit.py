"""ADMINBROKERS lượt 3 (06/12/2026): nút «Không có căn hợp» trên tin «có khách mới», câu ghi chú, nhãn link mời.

Câu bot trả lời Khanh duyệt nguyên văn 06/12 (db/lead_decline.py DONE_TEXT_VI). Bot và mini app gọi cùng
db.lead_decline.decline (luật «bot = mini app»).
"""
import asyncio
import sqlite3
from contextlib import closing

import pytest

from adminbrokers_harness import ADMIN, DAY, HOUR, NOW, codes, row_of, world, app  # noqa: F401

B = 8101
B2 = 8102
DONE = "Đã ghi: bạn không có căn hợp khách này. Lần này không tính là bỏ lỡ khách."   # Khanh duyệt 06/12


class _User:
    def __init__(self, uid):
        self.id = uid


class _Query:
    def __init__(self, uid, data):
        self.from_user, self.data, self.answers = _User(uid), data, []

    async def answer(self, text=None, **kw):
        self.answers.append(text)


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))


class _Ctx:
    def __init__(self):
        self.bot = _Bot()


class _Update:
    def __init__(self, query):
        self.callback_query = query


def tap(uid, mid, ctx=None):
    from renter import feat_renter_dispatch
    ctx = ctx or _Ctx()
    q = _Query(uid, "nofit:" + mid)
    asyncio.run(feat_renter_dispatch.nofit_cb(_Update(q), ctx))
    return q, ctx


def declines(world, mid=None):
    try:
        return world.sql("SELECT request_id, broker_id FROM lead_declines" + (" WHERE request_id = ?" if mid else ""),
                         (mid,) if mid else ())
    except sqlite3.OperationalError:
        return []


def _snapshot(path):
    """Every row of every table that can carry a message to the renter (queues, outboxes, notifications)."""
    with closing(sqlite3.connect(path)) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        out = {}
        for n in names:
            if any(k in n for k in ("queue", "outbox", "notif", "message")) or n in ("match_requests", "match_responses"):
                out[n] = conn.execute('SELECT * FROM "%s"' % n).fetchall()
        return out


# ---------------------------------------------------------------- nút trong tin lead
def test_lead_keyboard_has_nofit_button_only_on_renter_lead():
    from renter import feat_renter_dispatch as d
    b = d._nofit_button({"_kind": "renter_lead", "request_id": "mr:abcdef123456"})
    assert b.text == "Không có căn hợp" and b.callback_data == "nofit:mr:abcdef123456"
    assert d._nofit_button({"_kind": "renter_lead_full", "request_id": "mr:abcdef123456"}) is None
    assert d._nofit_button({"_kind": "renter_lead", "request_id": ""}) is None


def test_handler_registered_before_catch_all():
    src = open("bot.py", encoding="utf-8").read()
    i = src.index('feat_renter_dispatch.nofit_cb, pattern=r"^nofit:"')
    assert i < src.index("CallbackQueryHandler(on_callback)")


# ---------------------------------------------------------------- bấm nút → không còn bỏ lỡ
def test_tap_removes_missed_lead_and_replies_exact_text(world):
    world.broker(B, "Không Căn")
    mid = world.lead(B, NOW - 3 * DAY)
    assert "missed_lead" in codes(row_of(world, B))
    q, ctx = tap(B, mid)
    assert ctx.bot.sent == [(B, DONE)]
    assert declines(world) == [{"request_id": mid, "broker_id": B}]
    assert "missed_lead" not in codes(row_of(world, B))


def test_decline_one_lead_keeps_other_missed(world):
    world.broker(B, "Hai Khách")
    m1 = world.lead(B, NOW - 3 * DAY)
    world.lead(B, NOW - 2 * DAY)
    tap(B, m1)
    row = row_of(world, B)
    f = [x for x in row["flags"] if x["code"] == "missed_lead"]
    assert f and f[0]["label_vi"] == "Bỏ lỡ 1 khách", row["flags"]


def test_tap_twice_one_row_one_message(world):
    world.broker(B, "Bấm Hai")
    mid = world.lead(B, NOW - 3 * DAY)
    ctx = _Ctx()
    tap(B, mid, ctx)
    q2, _ = tap(B, mid, ctx)
    assert ctx.bot.sent == [(B, DONE)]           # lần hai không gửi tin mới
    assert q2.answers == [DONE]                  # chỉ nhắc lại câu ở dạng toast
    assert len(declines(world, mid)) == 1


def test_tap_after_listings_sent_no_error(world):
    world.broker(B, "Đã Gửi Căn")
    mid = world.lead(B, NOW - 3 * DAY)
    world.respond(mid, B, NOW - 3 * DAY + HOUR)
    q, ctx = tap(B, mid)
    assert ctx.bot.sent == [(B, DONE)]
    assert "missed_lead" not in codes(row_of(world, B))
    assert len(declines(world, mid)) == 1


def test_other_broker_button_records_nothing(world):
    world.broker(B, "Chủ Lead")
    world.broker(B2, "Người Khác")
    mid = world.lead(B, NOW - 3 * DAY)
    q, ctx = tap(B2, mid)
    assert ctx.bot.sent == [] and q.answers == [None]
    assert declines(world) == []
    assert "missed_lead" in codes(row_of(world, B))


def test_unsent_lead_cannot_be_declined(world):
    world.broker(B, "Chưa Gửi")
    mid = world.lead(B, NOW - 3 * DAY, status="failed")
    q, ctx = tap(B, mid)
    assert ctx.bot.sent == [] and declines(world) == []


def test_renter_gets_nothing(world):
    world.broker(B, "Im Với Khách")
    mid = world.lead(B, NOW - 3 * DAY)
    before = _snapshot(world.path)
    tap(B, mid)
    after = _snapshot(world.path)
    assert before == after, [k for k in before if before[k] != after.get(k)]


# ---------------------------------------------------------------- mini app: cùng hàm
def test_web_decline_same_rule(app):
    w = app.world
    w.broker(B, "Mini App")
    w.broker(B2, "Khác")
    mid = w.lead(B, NOW - 3 * DAY)
    st, data, _ = app.call("POST", "/api/propose/%s/decline" % mid, uid=B)
    assert st == 200 and data["text_vi"] == DONE and data["already"] is False, data
    st, data, _ = app.call("POST", "/api/propose/%s/decline" % mid, uid=B)
    assert st == 200 and data["already"] is True
    st, data, _ = app.call("POST", "/api/propose/%s/decline" % mid, uid=B2)
    assert st == 404 and data["error"] == "not_lead"
    assert len(declines(w, mid)) == 1
    assert "missed_lead" not in codes(row_of(w, B))


def test_can_decline_and_is_declined(world):
    from db import lead_decline
    world.broker(B, "Cờ")
    mid = world.lead(B, NOW - 3 * DAY)
    assert lead_decline.can_decline(mid, B) and not lead_decline.can_decline(mid, B2)
    assert not lead_decline.is_declined(mid, B)
    tap(B, mid)
    assert lead_decline.is_declined(mid, B)


def test_reply_uses_chosen_pronoun(world):
    world.broker(B, "Anh Chọn")
    world.sql("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (B,))
    mid = world.lead(B, NOW - 3 * DAY)
    q, ctx = tap(B, mid)
    assert ctx.bot.sent == [(B, DONE.replace("bạn", "anh"))]
