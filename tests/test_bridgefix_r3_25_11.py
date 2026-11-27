"""BRIDGEFIX vòng 3: câu trả lời sai phải hỏi lại qua cầu (Q)."""
import asyncio
import json
from types import SimpleNamespace

import bot
import db
from core import config
from db import bridge as bridge_db
from intake import bridge_relay
from telegram.request import RequestData
from telegram.request._requestparameter import RequestParameter
from test_flows import MockBot, MockChat, MockContext, MockMessage, MockUpdate, MockUser


UID = 7_250_031


class _Delegate:
    read_timeout = 5

    async def initialize(self):
        return None

    async def shutdown(self):
        return None

    async def do_request(self, url, method, request_data=None, **kwargs):
        return 200, b'{"ok":true,"result":{"message_id":731}}'


class _RelayBot(MockBot):
    def __init__(self, outbox):
        super().__init__(outbox)
        self.request = bridge_relay.RelayRequest(_Delegate())

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        params = {"chat_id": chat_id, "text": text}
        if reply_markup is not None:
            params["reply_markup"] = reply_markup.to_dict()
        data = RequestData([
            RequestParameter.from_input(key, value) for key, value in params.items()
        ])
        await self.request.do_request(
            "https://api.telegram.org/bot1:x/sendMessage", "POST",
            request_data=data)
        return await super().send_message(
            chat_id, text, reply_markup=reply_markup, **kwargs)


def test_invalid_missing_property_type_is_reasked_on_bridge(tmp_path, monkeypatch):
    path = str(tmp_path / "bridgefix-r3.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "bridge_q", "Bridge Q")
    db.update_broker(UID, pronoun="anh")
    bridge_db.open_session(UID, "zalo")
    listing_id = db.create_listing(
        UID, status="pending_info", photo_file_ids=["photo"], parsed={
            "price_vnd": 12_000_000, "primary_phone": "0905123456",
            "district": "Sơn Trà", "bedrooms": 1, "bathrooms": 1,
            "furnishing": "full", "available_from": "2026-12-01",
            "min_lease_months": 1, "deposit_months": 1,
            "pet_policy": "ask",
        })
    outbox = []
    ctx = MockContext(outbox)
    ctx.bot = _RelayBot(outbox)
    # CHANNELQ (Khanh 27/11 tách 3 luồng, điều phối chọn Y 27/11): câu trả lời đi qua cầu thật
    # (update gắn kênh Zalo, bước chờ ở ô Zalo); tin Telegram trần không còn chép sang Zalo.
    from core import confirm_channel as cc
    ctx.user_data = cc.ChannelUserData()
    with cc.origin_scope("zalo"):
        ctx.user_data["awaiting"] = {
            "listing_id": listing_id, "field": "property_type", "remaining": []}
    message = MockMessage(outbox, MockChat(UID), MockUser(UID), text="xyz")

    # Real Telegram text entry point; feat_intake.py retry_missing marks ask_field.
    upd = MockUpdate(message=message)
    upd.update_id = 9_250_301
    cc.note_update(upd.update_id, "zalo")
    asyncio.run(bot.on_text(upd, ctx))

    rows = bridge_db.pending_relays("zalo")
    assert len(rows) == 1
    assert rows[0]["broker_id"] == UID
    assert rows[0]["text"].startswith("Anh chọn loại nhà hợp lệ giúp em nhé?")
    options = json.loads(rows[0]["options_json"] or "[]")
    # _missing_keyboard_for_fields emits the real property-type choices.
    assert [item["n"] for item in options] == list(range(1, len(options) + 1))
    assert options and all(item["data"].startswith("editval:") for item in options)
