"""NUTBOT 08/12: every inline button tap is answered (spinner stops) and never silent.

Each test is red when its fix is removed:
- bridgejoin: no branch called q.answer().
- vw:cf/cfh/dc/rs (_vw_card_action): no answer.
- vw:/tpl:/deal: unknown codes in bot._dispatch_callback: no else, nothing answered.
- askq:invite: invite (AI translate) ran on the event loop; non-'answered' errors were silent.
"""
import asyncio
import threading
from types import SimpleNamespace

import pytest

import bot
from core import config
import db
from intake import feat_intake
from broker_clients import feat_viewings
from renter import feat_askq

UID = 7_812_001


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    path = str(tmp_path / "nutbot.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    yield


class Query:
    def __init__(self, data):
        self.data = data
        self.from_user = SimpleNamespace(id=UID)
        self.message = SimpleNamespace(message_id=5, chat=SimpleNamespace(id=UID, type="private"),
                                       reply_markup=None)
        self.answers, self.edits = [], []

    async def answer(self, text=None, show_alert=False, **kw):
        self.answers.append(text)

    async def edit_message_text(self, text, **kw):
        self.edits.append(text)

    async def edit_message_reply_markup(self, reply_markup=None, **kw):
        self.edits.append(("markup", reply_markup))


class Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id=None, text=None, **kw):
        self.sent.append((chat_id, text))
        return SimpleNamespace(message_id=1)


def _update(q):
    return SimpleNamespace(callback_query=q, update_id=1,
                           effective_chat=q.message.chat, effective_user=q.from_user)


def _ctx():
    return SimpleNamespace(bot=Bot(), user_data={}, bot_data={}, job_queue=None)


# ---------------------------------------------------------------- 1. bridgejoin
@pytest.mark.parametrize("data", ["bridgejoin:maybe:h1", "editval:bridgejoin:pick:h1:x"])
def test_bridgejoin_malformed_is_answered_with_text(data):
    q = Query(data)
    asyncio.run(feat_intake.bridge_join_callback(_update(q), _ctx()))
    assert q.answers == [feat_intake.BRIDGEJOIN_STALE_TEXT]


def test_bridgejoin_pick_out_of_range_is_answered(monkeypatch):
    monkeypatch.setattr(feat_intake.paste_drafts, "hold_choice", lambda uid, hid: {"targets": []})
    q = Query("editval:bridgejoin:pick:h1:3")
    asyncio.run(feat_intake.bridge_join_callback(_update(q), _ctx()))
    assert q.answers == [feat_intake.BRIDGEJOIN_STALE_TEXT]


def test_bridgejoin_gone_hold_answers_once_then_says_handled(monkeypatch):
    monkeypatch.setattr(feat_intake.paste_drafts, "hold_choice", lambda uid, hid: {})
    monkeypatch.setattr(feat_intake.paste_drafts, "get_photo_hold", lambda uid, hid: None)
    q = Query("bridgejoin:yes:h1")
    asyncio.run(feat_intake.bridge_join_callback(_update(q), _ctx()))
    assert q.answers == [None]
    assert q.edits == ["Mục này đã được xử lý rồi ạ."]


# ---------------------------------------------------------------- 2. vw card actions
def test_vw_decline_is_answered_once(monkeypatch):
    monkeypatch.setattr(feat_viewings.write_core, "decline_viewing",
                        lambda uid, vid, source=None: {"ok": True})
    q = Query("vw:dc:v1")
    asyncio.run(feat_viewings._vw_card_action(q, _ctx(), UID, "dc", "v1"))
    assert q.answers == [None]
    assert q.edits == ["Đã từ chối lịch xem ạ."]


def test_vw_card_action_via_vw_delete_does_not_answer_twice(monkeypatch):
    monkeypatch.setattr(feat_viewings.write_core, "decline_viewing",
                        lambda uid, vid, source=None: {"ok": True})
    q = Query("vw:del:dc:v1")
    asyncio.run(feat_viewings.vw_delete(_update(q), _ctx()))
    assert q.answers == [None]


# ---------------------------------------------------------------- 5. unknown vw:/tpl:/deal: codes
@pytest.mark.parametrize("data", ["vw:zzz:1", "vw:lpick:zzz", "tpl:zzz:1", "deal:zzz"])
def test_unknown_dispatch_code_gets_stale_answer(monkeypatch, data):
    seen = []

    async def stale(update, ctx):
        seen.append(update.callback_query.data)
        await update.callback_query.answer()

    async def no_release(update, ctx, keep_guided):
        return None

    monkeypatch.setattr(bot, "_stale_callback", stale)
    monkeypatch.setattr(bot, "_release_steps", no_release)
    q = Query(data)
    asyncio.run(bot._dispatch_callback(_update(q), _ctx()))
    assert seen == [data]
    assert q.answers == [None]


def test_stale_callback_text_in_private_chat():
    q = Query("tpl:zzz")
    replies = []

    async def reply_text(text, **kw):
        replies.append(text)

    q.message.reply_text = reply_text
    asyncio.run(bot._stale_callback(_update(q), _ctx()))
    assert q.answers == [None] and replies and replies[0].startswith("Nút này đã cũ")


# ---------------------------------------------------------------- 7. askq:invite
def test_askq_invite_runs_off_the_event_loop(monkeypatch):
    threads = []

    def invite(qid, broker_id):
        threads.append(threading.current_thread() is threading.main_thread())
        return {"ok": True}

    monkeypatch.setattr(feat_askq.renter_askq, "invite", invite)
    q = Query("askq:invite:q1")
    ctx = _ctx()
    asyncio.run(feat_askq.callback(_update(q), ctx))
    assert threads == [False], "invite (AI translate) must run in a worker thread"
    assert q.answers == [None]
    assert ctx.bot.sent == [(UID, "✅ Đã chuyển câu trả lời cho khách.")]


@pytest.mark.parametrize("error", ["closed", "not_found", "bad_field"])
def test_askq_invite_error_is_not_silent(monkeypatch, error):
    monkeypatch.setattr(feat_askq.renter_askq, "invite", lambda qid, broker_id: {"error": error})
    q = Query("askq:invite:q1")
    ctx = _ctx()
    asyncio.run(feat_askq.callback(_update(q), ctx))
    assert ctx.bot.sent == [(UID, feat_askq.INVITE_FAILED_TEXT)]
