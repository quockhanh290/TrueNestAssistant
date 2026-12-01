"""SILENCE (Khanh 01/12): every interaction with a broker shows the bot is alive.
Waiting -> says waiting, working -> says working, failing -> says failing, never nothing.

A1 edited message, A2 reading notice before the model call, A3 text joining a basket / album,
A4+A5 WhatsApp bridge answer failure and rate limit, B1 group posts dropped, B2 photo after a refused text,
B3 duplicate text, B4 model failed -> card says so.  Zalo (A4/A5/A6) is in zalo_bridge/test_silence_01_12.js.

Run: python -m pytest tests/test_silence_01_12.py --timeout=120 -q
"""
import asyncio
import time
from types import SimpleNamespace

import pytest
from telegram import Update
from telegram.ext import ApplicationHandlerStop

import bot
import db
from core import config
from core import group_intake
from core.utils import _buffers
from intake import feat_intake
from test_channelq5_wa_27_11 import broker, wa  # noqa: F401  (fixtures: broker DB + WhatsApp bridge)
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser

POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"


def _setup(tmp_path, monkeypatch, name, uid, pronoun="anh"):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun=pronoun)
    outbox = []
    return MockContext(outbox), outbox


def _texts(outbox):
    return [o.get("text") or "" for o in outbox]


# ---------------------------------------------------------------- A1
def _edited_update(chat_type="private", uid=990001):
    return Update.de_json({
        "update_id": 7,
        "edited_message": {"message_id": 5, "date": 1700000000, "edit_date": 1700000100,
                           "chat": {"id": uid, "type": chat_type},
                           "from": {"id": uid, "is_bot": False, "first_name": "x"}, "text": "đã sửa"}}, None)


def test_a1_edited_private_message_gets_one_line_and_stops(tmp_path, monkeypatch):
    ctx, outbox = _setup(tmp_path, monkeypatch, "a1", 990001, pronoun="chị")
    upd = _edited_update()
    assert upd.message is None                       # the cause of the old crash
    assert bot.EDITED_PRIVATE_FILTER.check_update(upd)
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(bot.reject_edited_private_message(upd, ctx))
    assert _texts(outbox) == ["Em chưa đọc được tin đã sửa, chị gửi tin mới giúp em nhé."]


def test_a1_edited_message_in_a_group_is_not_matched_and_not_answered(tmp_path, monkeypatch):
    ctx, outbox = _setup(tmp_path, monkeypatch, "a1g", 990002)
    upd = _edited_update(chat_type="supergroup", uid=-1001)
    assert not bot.EDITED_PRIVATE_FILTER.check_update(upd)
    asyncio.run(bot.reject_edited_private_message(upd, ctx))      # no raise, no message
    assert outbox == []


def test_a1_at_most_one_line_a_minute_and_live_location_edits_are_ignored(tmp_path, monkeypatch):
    ctx, outbox = _setup(tmp_path, monkeypatch, "a1r", 990003)
    bot._edited_notice_at.clear()
    for _ in range(3):
        with pytest.raises(ApplicationHandlerStop):
            asyncio.run(bot.reject_edited_private_message(_edited_update(uid=990003), ctx))
    assert len(outbox) == 1                       # the 2nd and 3rd edit within a minute stay quiet
    bot._edited_notice_at[990003] = time.time() - 61
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(bot.reject_edited_private_message(_edited_update(uid=990003), ctx))
    assert len(outbox) == 2
    live = Update.de_json({
        "update_id": 8,
        "edited_message": {"message_id": 6, "date": 1700000000, "edit_date": 1700000100,
                           "chat": {"id": 990004, "type": "private"},
                           "from": {"id": 990004, "is_bot": False, "first_name": "x"},
                           "location": {"latitude": 16.0, "longitude": 108.2, "live_period": 3600}}}, None)
    n = len(outbox)
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(bot.reject_edited_private_message(live, ctx))
    assert len(outbox) == n                       # live location ping: nothing said


# ---------------------------------------------------------------- A2
def test_a2_reading_notice_goes_out_before_the_model_call(tmp_path, monkeypatch):
    uid = 990010
    ctx, outbox = _setup(tmp_path, monkeypatch, "a2", uid)
    real = feat_intake.listing_parser.parse_listing

    def marked(*a, **k):
        outbox.append({"kind": "AI", "text": "<<read>>"})
        return real(*a, **k)

    monkeypatch.setattr(feat_intake.listing_parser, "parse_listing", marked)
    buf = {"texts": [POST], "photos": ["ph1"], "chat_id": uid, "forward_source": "Kênh ABC"}
    asyncio.run(feat_intake._process_buffer(uid, buf, ctx))
    texts = _texts(outbox)
    read_at = texts.index("<<read>>")
    notice = [i for i, t in enumerate(texts) if "Em đang đọc" in t]
    assert notice and notice[0] < read_at, texts
    assert "chuyển tiếp từ Kênh ABC" in texts[notice[0]] and "của anh" in texts[notice[0]]


def test_a2_no_second_notice_when_a_receipt_was_already_sent(tmp_path, monkeypatch):
    uid = 990011
    ctx, outbox = _setup(tmp_path, monkeypatch, "a2b", uid)
    buf = {"texts": [POST], "photos": ["ph1"], "chat_id": uid, "receipt_message_id": 5}
    asyncio.run(feat_intake._process_buffer(uid, buf, ctx))
    assert not [t for t in _texts(outbox) if "Em đang đọc" in t]


# ---------------------------------------------------------------- A3
def test_a3_text_joining_an_open_basket_says_so(tmp_path, monkeypatch):
    uid = 990020
    ctx, outbox = _setup(tmp_path, monkeypatch, "a3", uid)
    _buffers.pop(uid, None)

    async def go():
        # an open basket that so far holds only photos (the post text has not come yet)
        _buffers[uid] = {"texts": [], "photos": ["p1"], "deadline": time.time() + 300, "chat_id": uid}
        msg2 = MockMessage(outbox, MockChat(uid), MockUser(uid), text=POST)
        await bot.on_text(MockUpdate(message=msg2), ctx)

    try:
        asyncio.run(go())
        assert "Em ghép chữ này vào bài đang gom 📎" in _texts(outbox), _texts(outbox)
    finally:
        buf = _buffers.pop(uid, None)
        if buf and buf.get("timer"):
            buf["timer"].cancel()


def test_a3_no_joined_line_when_the_unit_already_told_or_comes_from_the_bridge(tmp_path, monkeypatch):
    ctx, outbox = _setup(tmp_path, monkeypatch, "a3b", 990021)
    for state, fwd in [({"photo_wait_sent": True}, None), ({"photo_ack_sent": True}, None),
                       ({}, "Zalo"), ({"forward_source": "WhatsApp"}, None)]:
        asyncio.run(feat_intake.tell_text_joined(ctx, 990021, state, fwd))
    assert outbox == []
    asyncio.run(feat_intake.tell_text_joined(ctx, 990021, {}, "Telegram"))
    assert _texts(outbox) == ["Em ghép chữ này vào bài đang gom 📎"]


# ---------------------------------------------------------------- B2
def test_b2_photo_after_a_refused_text_is_told(tmp_path, monkeypatch):
    uid = 990030
    ctx, outbox = _setup(tmp_path, monkeypatch, "b2", uid)
    feat_intake._refused_photo_notice_at.clear()
    feat_intake._intake_refused_at[uid] = time.time()
    try:
        msg = MockMessage(outbox, MockChat(uid), MockUser(uid), photo_ids=["ph1"])
        asyncio.run(feat_intake.on_photo(MockUpdate(message=msg), ctx))
        assert "Em bỏ ảnh này vì tin trước chưa đăng được." in _texts(outbox), _texts(outbox)
        outbox.clear()                                   # a second photo of the burst: no second line
        msg = MockMessage(outbox, MockChat(uid), MockUser(uid), photo_ids=["ph2"])
        asyncio.run(feat_intake.on_photo(MockUpdate(message=msg), ctx))
        assert "Em bỏ ảnh này vì tin trước chưa đăng được." not in _texts(outbox)
    finally:
        feat_intake._intake_refused_at.pop(uid, None)


# ---------------------------------------------------------------- B3
def test_b3_duplicate_text_is_told_once_a_minute(tmp_path, monkeypatch):
    uid = 990040
    ctx, outbox = _setup(tmp_path, monkeypatch, "b3", uid)
    bot._duplicate_notice_at.clear()
    _buffers.pop(uid, None)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=POST)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        outbox.clear()
        await bot.on_text(MockUpdate(message=msg), ctx)
        first = _texts(outbox)
        outbox.clear()
        await bot.on_text(MockUpdate(message=msg), ctx)
        return first, _texts(outbox)

    try:
        first, third = asyncio.run(go())
        assert "Tin này em nhận rồi ạ." in first, first
        assert "Tin này em nhận rồi ạ." not in third, third
    finally:
        buf = _buffers.pop(uid, None)
        if buf and buf.get("timer"):
            buf["timer"].cancel()


# ---------------------------------------------------------------- B4
def test_b4_model_failure_marks_the_result_and_the_card_says_so(tmp_path, monkeypatch):
    from ai import listing_ai
    from db import settings
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(listing_ai, "_model_answer", lambda text: None)
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, *a, **k: True if key == "LISTING_AI" else real_get(key, *a, **k))
    assert listing_ai.read_listing(POST).get("ai_degraded") == "error"
    monkeypatch.setattr(settings, "get", lambda key, *a, **k: False if key == "LISTING_AI" else real_get(key, *a, **k))
    assert "ai_degraded" not in listing_ai.read_listing(POST)      # switched off on purpose: not a failure


def _force_listing_ai(monkeypatch):
    from db import settings
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, *a, **k: True if key == "LISTING_AI" else real_get(key, *a, **k))


def test_b4_budget_refusal_is_told_apart_from_a_model_failure(tmp_path, monkeypatch):
    from ai import listing_ai, ai_budget
    _force_listing_ai(monkeypatch)
    listing_ai._CACHE.clear()
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: None)          # daily AI budget spent
    assert listing_ai.read_listing(POST + " budget").get("ai_degraded") == "budget"
    # a real failure afterwards (budget granted, the call raises) is "error", the marker does not leak
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: object())
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    monkeypatch.setattr(listing_ai.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    assert listing_ai.read_listing(POST + " failure").get("ai_degraded") == "error"


@pytest.mark.parametrize("reason,line", [
    ("budget", "Hôm nay em đọc bài bằng cách đơn giản hơn, anh kiểm lại thông tin giúp em nhé."),
    ("error", "Em đang đọc chậm hơn bình thường, anh kiểm lại thông tin giúp em nhé."),
])
def test_b4_card_line_follows_the_reason(tmp_path, monkeypatch, reason, line):
    uid = 990051
    ctx, outbox = _setup(tmp_path, monkeypatch, "b4r" + reason, uid)
    real = feat_intake.listing_parser.parse_listing

    def degraded(*a, **k):
        out = real(*a, **k)
        out["ai_degraded"] = reason
        return out

    monkeypatch.setattr(feat_intake.listing_parser, "parse_listing", degraded)
    buf = {"texts": [POST], "photos": ["ph1"], "chat_id": uid, "receipt_message_id": 5}
    asyncio.run(feat_intake._process_buffer(uid, buf, ctx))
    other = "Em đang đọc chậm hơn" if reason == "budget" else "Hôm nay em đọc bài bằng cách đơn giản"
    assert any("⏳ " + line in t for t in _texts(outbox)), _texts(outbox)
    assert not any(other in t for t in _texts(outbox))


def test_b4_card_carries_the_slow_reading_line(tmp_path, monkeypatch):
    uid = 990050
    ctx, outbox = _setup(tmp_path, monkeypatch, "b4", uid)
    real = feat_intake.listing_parser.parse_listing

    def degraded(*a, **k):
        out = real(*a, **k)
        out["ai_degraded"] = "error"
        return out

    monkeypatch.setattr(feat_intake.listing_parser, "parse_listing", degraded)
    buf = {"texts": [POST], "photos": ["ph1"], "chat_id": uid, "receipt_message_id": 5}
    asyncio.run(feat_intake._process_buffer(uid, buf, ctx))
    assert any("Em đang đọc chậm hơn bình thường, anh kiểm lại thông tin giúp em nhé." in t for t in _texts(outbox)), _texts(outbox)


# ---------------------------------------------------------------- A4 / A5 (WhatsApp)
def _wa_texts(graph):
    return [((p.get("text") or {}).get("body") or "") for p in graph]


def test_a4_wa_failed_answer_is_told(wa, monkeypatch):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    monkeypatch.setattr(bridge.bridge_save, "answer_to_bot", lambda *a, **k: {"ok": False, "error": "unknown"})
    bridge.route_event(phone, Event(sender=phone, kind="text", body="12tr nhé", msg_id="s1"))
    assert any(t.startswith("Em chưa nhận được câu trả lời, anh gửi lại hoặc mở Telegram giúp em")
               for t in _wa_texts(graph)), _wa_texts(graph)


def test_a5_wa_over_rate_limit_is_told_once_a_minute(wa):  # noqa: F811
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    bridge._rate.clear()
    bridge._rate_notice_at.clear()
    for i in range(30):
        bridge.route_event(phone, Event(sender=phone, kind="text", body="xin chào", msg_id=f"r{i}"))
    told = [t for t in _wa_texts(graph) if "gửi nhanh quá" in t]
    bridge._rate.clear()                 # leave no flood state for the next test that shares the bridge module
    bridge._rate_notice_at.clear()
    assert len(told) == 1, _wa_texts(graph)


# ---------------------------------------------------------------- B1 (group)
class _GroupBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))


def _group_update(uid, *, text=None, caption=None, photo=False, chat_id=-100_777_901):
    chat = MockChat(chat_id)
    chat.type = "supergroup"
    chat.title = "Nhóm thử"
    msg = MockMessage([], chat, MockUser(uid), text=text, caption=caption, photo_ids=["g1"] if photo else None)
    msg.sender_chat = None
    msg.reply_to_message = None
    msg.migrate_to_chat_id = None
    msg.migrate_from_chat_id = None
    return SimpleNamespace(message=msg, update_id=1)


def _relay(uid, update, gbot):
    async def on(*a, **k):
        return group_intake.SENT if hasattr(group_intake, "SENT") else None

    ctx = SimpleNamespace(bot=gbot, user_data={})
    return asyncio.run(group_intake.relay(update, ctx, on_text=on, on_photo=on))


@pytest.fixture
def grp(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "grp.sqlite"))
    db.init_db()
    group_intake._held_photos.clear()
    group_intake._recent_post.clear()
    group_intake._albums.clear()
    yield
    group_intake._held_photos.clear()


def test_b1_unregistered_post_is_told_privately_once_a_day(grp):
    gbot = _GroupBot()
    _relay(990060, _group_update(990060, text=POST), gbot)
    _relay(990060, _group_update(990060, text=POST), gbot)
    assert len(gbot.sent) == 1 and gbot.sent[0][0] == 990060, gbot.sent       # private chat of the sender, once
    assert "chưa có tài khoản" in gbot.sent[0][1]


def test_b1_plain_chat_in_the_group_is_not_told(grp):
    gbot = _GroupBot()
    _relay(990061, _group_update(990061, text="Mai mọi người đi ăn trưa ở đâu nhỉ"), gbot)
    assert gbot.sent == []


def test_b1_registered_non_post_with_price_is_told(grp):
    db.get_or_create_broker(990062, "b1", "Anh B1")
    db.update_broker(990062, pronoun="anh")
    gbot = _GroupBot()
    _relay(990062, _group_update(990062, text="Bán nhà 3 tầng Hải Châu giá 4 tỷ 5 liên hệ 0905123456"), gbot)
    assert len(gbot.sent) == 1 and "chưa giống bài cho thuê" in gbot.sent[0][1], gbot.sent


def test_b1_lone_photo_without_text_is_silent_but_a_gathered_post_is_told(grp):
    db.get_or_create_broker(990063, "b1p", "Anh B1P")
    db.update_broker(990063, pronoun="chị")
    gbot = _GroupBot()
    _relay(990063, _group_update(990063, photo=True), gbot)
    assert gbot.sent == [], gbot.sent                       # a meme / lone photo: nothing
    _relay(990063, _group_update(990063, photo=True), gbot)  # second photo in a row = a post being gathered
    assert len(gbot.sent) == 1 and "đang giữ ảnh chị gửi trong nhóm" in gbot.sent[0][1], gbot.sent


def test_b1_unregistered_lone_photo_is_silent(grp):
    gbot = _GroupBot()
    _relay(990064, _group_update(990064, photo=True), gbot)
    assert gbot.sent == []


def test_b1_once_a_day_survives_a_restart_and_follows_the_vietnam_day(grp, monkeypatch):
    from db import group_notice, vntime
    gbot = _GroupBot()
    _relay(990065, _group_update(990065, text=POST), gbot)
    assert len(gbot.sent) == 1
    # "restart": every in-memory structure is gone, only the DB remains
    group_intake._held_photos.clear(); group_intake._recent_post.clear(); group_intake._albums.clear()
    _relay(990065, _group_update(990065, text=POST), gbot)
    assert len(gbot.sent) == 1, gbot.sent
    assert group_notice.claim(990065, "not_registered", "2099-01-01") is True     # a later Vietnam day tells again
    assert group_notice.claim(990065, "not_registered", "2099-01-01") is False


# ---------------------------------------------------------------- audit: evening checklist button that no longer parses
def test_evening_go_button_that_does_not_parse_says_so(tmp_path, monkeypatch):
    from reminders import feat_evening
    ctx, outbox = _setup(tmp_path, monkeypatch, "eve", 990070)
    edits = []

    class Q:
        data = "eve:go"
        from_user = SimpleNamespace(id=990070)

        async def answer(self, *a, **k):
            pass

        async def edit_message_text(self, text, **k):
            edits.append(text)

    asyncio.run(feat_evening.eve_go(SimpleNamespace(callback_query=Q()), ctx))
    assert edits == ["Nút này đã cũ rồi ạ, mở lại tin nhắc việc giúp em nhé."]


def test_group_notice_table_is_created_by_init_db(tmp_path, monkeypatch):
    from contextlib import closing
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "gn.sqlite"))
    db.init_db()
    with closing(db.connect()) as conn:
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='group_notice_sent'").fetchone()
