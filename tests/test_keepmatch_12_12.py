"""KEEPMATCH 12/12: «Gửi cho <khách>» under a match notice sends a NEW message; the notice is never edited."""
import asyncio

import pytest
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core import config
import db
from broker_clients import feat_clients
from parity_helpers import bot_call

BROKER = 90872


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "keepmatch.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    db.init_db()
    db.get_or_create_broker(BROKER, "keepmatch", "Kevin")
    yield


def _home():
    return db.create_listing(BROKER, status="submitted",
                             parsed={"district": "Sơn Trà", "bedrooms": 2, "price_vnd": 16_000_000},
                             photo_file_ids=["photo"])


NOTICE_MARKUP = InlineKeyboardMarkup([
    [InlineKeyboardButton("1. Gửi cho Lan", callback_data="client:send:x:y")],
    [InlineKeyboardButton("Tắt thông báo này", callback_data="notify:off:notify_match")]])


def _run(cid, lid, markup):
    async def routed(update, ctx):
        ctx.user_data = {}
        update.callback_query.message.reply_markup = markup
        await feat_clients.client_send_listing(update, ctx)
        routed.state = ctx.user_data
    out = asyncio.run(bot_call(routed, BROKER, callback=f"client:send:{cid}:{lid}"))
    return out, routed.state


def test_send_from_match_notice_replies_and_never_edits_the_notice():
    lan, lid = db.create_client(BROKER, name="Lan"), _home()
    out, state = _run(lan, lid, NOTICE_MARKUP)
    assert [m["kind"] for m in out] == ["reply"]            # new message, no edit of the notice
    cbs = [b.callback_data for row in out[0]["markup"].inline_keyboard for b in row]
    assert "send2client:copy" in cbs and "/s/" in out[0]["text"]
    assert state["send2client"]["selected"] == [lid]


def test_send_from_client_menu_still_edits_in_place():
    lan, lid = db.create_client(BROKER, name="Lan"), _home()
    out, _ = _run(lan, lid, InlineKeyboardMarkup([[InlineKeyboardButton("x", callback_data="client:1")]]))
    assert [m["kind"] for m in out] == ["edit"]


def test_next_step_after_notice_edits_the_new_message():
    lan, lid = db.create_client(BROKER, name="Lan"), _home()
    _, state = _run(lan, lid, NOTICE_MARKUP)
    from broker_clients import feat_sendclient

    async def step(update, ctx):
        ctx.user_data = state
        await feat_sendclient.s2c_tplmenu(update, ctx)
    out = asyncio.run(bot_call(step, BROKER, callback="send2client:tplmenu"))
    assert [m["kind"] for m in out] == ["edit"]
