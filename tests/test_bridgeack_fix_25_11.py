"""BRIDGEACK vòng sửa thêm (điều phối 25/11 tối, từ thử Zalo thật 21:19–21:41 VN).

Viết TRƯỚC code, Codex không sửa tệp này.
Q1 Ca 2 kẹt hàng chờ: thẻ mới vào hàng chờ khi thẻ cũ chưa bấm -> trên Zalo môi giới phải thấy
   câu báo hàng chờ VÀ câu hỏi đang chờ (thẻ cũ, đủ lựa chọn), không cần mở Telegram.
Q2 Ca 3b: cầu dựng update giả với message_id ~1,8e12 (feat_bridge._update_ids); Telegram trả
   BadRequest khi reply_to trỏ vào mã đó -> Zalo không nhận câu hỏi lại. Bot giả ở đây kiểm mã
   tin có thật như Telegram.
Q3 "Căn Căn hộ": câu hỏi trường thiếu không được lặp chữ "Căn".
Q4 Câu hỏi trả lời vào thẻ tóm tắt phải trích bài gốc của thẻ, không trích tin "1" vừa gõ.
"""
import asyncio
import json
import time
from unittest.mock import patch

import pytest
import telegram.error

import bot
import db
from core import config
from db import bridge as bridge_db
from intake import bridge_relay, feat_intake
from telegram.request import RequestData
from telegram.request._requestparameter import RequestParameter
from test_flows import (LinhFlowTest, MockBot, MockChat, MockContext, MockMessage,
                        MockUpdate, MockUser)


class _Delegate:
    read_timeout = 5

    async def initialize(self):
        return None

    async def shutdown(self):
        return None

    async def do_request(self, url, method, request_data=None, **kwargs):
        _Delegate.mid += 1
        return 200, json.dumps({"ok": True, "result": {"message_id": _Delegate.mid}}).encode()


_Delegate.mid = 900_000


class _StrictRelayBot(MockBot):
    """Đi qua RelayRequest thật; từ chối reply_to trỏ vào mã tin không tồn tại như Telegram."""

    def __init__(self, outbox):
        super().__init__(outbox)
        self.request = bridge_relay.RelayRequest(_Delegate())

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None,
                           reply_to_message_id=None, **kwargs):
        if reply_to_message_id is not None and not (
                isinstance(reply_to_message_id, int)
                and (1 <= reply_to_message_id <= MockMessage._mid
                     or 900_000 < reply_to_message_id <= _Delegate.mid)):
            raise telegram.error.BadRequest("Message to be replied not found")
        params = {"chat_id": chat_id, "text": text}
        if reply_markup is not None:
            params["reply_markup"] = reply_markup.to_dict()
        if reply_to_message_id is not None:
            params["reply_to_message_id"] = reply_to_message_id
        data = RequestData([RequestParameter.from_input(k, v) for k, v in params.items()])
        await self.request.do_request(
            "https://api.telegram.org/bot1:x/sendMessage", "POST", request_data=data)
        sent = await super().send_message(
            chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode,
            reply_to_message_id=reply_to_message_id, **kwargs)
        sent.message_id = _Delegate.mid   # mã Telegram trả về cho tin vừa gửi
        return sent


def _fresh_db(tmp_path, monkeypatch, name):
    path = str(tmp_path / name)
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


def _pending_listing(uid, **extra):
    parsed = {"price_vnd": 7_000_000, "primary_phone": "0905123456",
              "district": "Sơn Trà", "bathrooms": 1, "furnishing": "full",
              "available_from": "2026-12-01", "min_lease_months": 1,
              "deposit_months": 1, "pet_policy": "ask"}
    parsed.update(extra)
    return db.create_listing(uid, status="pending_info", photo_file_ids=["photo"], parsed=parsed)


# ------------------------------------------------------------------ Q2
def test_q2_wrong_answer_from_bridge_fake_id_is_still_reasked_on_zalo(tmp_path, monkeypatch):
    uid = 7_250_101
    _fresh_db(tmp_path, monkeypatch, "q2.sqlite")
    db.get_or_create_broker(uid, "bridge_q2", "Bridge Q2")
    db.update_broker(uid, pronoun="anh")
    bridge_db.open_session(uid, "zalo")
    listing_id = _pending_listing(uid, bedrooms=1)
    outbox = []
    ctx = MockContext(outbox)
    ctx.bot = _StrictRelayBot(outbox)
    # CHANNELQ (Khanh 27/11 tách 3 luồng, điều phối chọn Y 27/11): câu trả lời từ cầu là update cầu
    # gắn kênh (feat_bridge.note_update) và bước chờ nằm ở ô của Zalo; tin Telegram thường không
    # còn được chép sang Zalo nên test đi qua đường cầu thật thay vì tin Telegram trần (luật 25/11).
    from core import confirm_channel as cc
    ctx.user_data = cc.ChannelUserData()
    with cc.origin_scope("zalo"):
        ctx.user_data["awaiting"] = {"listing_id": listing_id, "field": "property_type", "remaining": []}
    question = MockMessage(outbox, MockChat(uid), MockUser(0), text="Loại nhà?")
    message = MockMessage(outbox, MockChat(uid), MockUser(uid), text="xyz")
    # Đúng như feat_bridge.handle_bridge_answer: mã tin giả từ _update_ids, trích câu hỏi thật.
    message.message_id = int(time.time()) * 1000
    message.reply_to_message = question

    upd = MockUpdate(message=message)
    upd.update_id = 9_250_101
    cc.note_update(upd.update_id, "zalo")
    asyncio.run(bot.on_text(upd, ctx))

    rows = [r for r in bridge_db.pending_relays("zalo") if r["broker_id"] == uid]
    assert len(rows) == 1, "câu hỏi lại phải tới Zalo: " + repr([r["text"] for r in rows])
    assert rows[0]["text"].startswith("Anh chọn loại nhà hợp lệ giúp em nhé?")
    sends = [m for m in outbox if m["kind"] == "send"]
    assert sends and sends[-1]["reply_to"] in (None, question.message_id)


def test_q2_strict_bot_rejects_fake_ids():
    """Chốt chặn: bot giả phải đỏ đúng như Telegram với mã tin giả của cầu."""
    async def go():
        b = _StrictRelayBot([])
        with pytest.raises(telegram.error.BadRequest):
            await b.send_message(1, "x", reply_to_message_id=int(time.time()) * 1000)
    asyncio.run(go())


# ------------------------------------------------------------------ Q3
@pytest.mark.parametrize("extra", [
    {"property_type": "apartment"},                 # listing_display_name -> "Căn hộ ..."
    {"property_type": "apartment", "bedrooms": 2},  # "2PN ..."
])
def test_q3_missing_field_question_does_not_say_can_twice(tmp_path, monkeypatch, extra):
    uid = 7_250_102
    _fresh_db(tmp_path, monkeypatch, "q3.sqlite")
    db.get_or_create_broker(uid, "bridge_q3", "Bridge Q3")
    db.update_broker(uid, pronoun="anh")
    listing_id = _pending_listing(uid, **extra)
    outbox = []
    ctx = MockContext(outbox)

    async def go():
        async def instant(*a, **k):
            return None
        with patch("asyncio.sleep", instant):
            await feat_intake._ask_missing(uid, uid, listing_id, "district", ctx, [])
    asyncio.run(go())
    sends = [m["text"] for m in outbox if m["kind"] == "send"]
    assert sends, outbox
    assert "Căn Căn" not in sends[-1], sends[-1]
    assert "7tr" in sends[-1].replace(" ", "") or "7.000.000" in sends[-1], sends[-1]


# ------------------------------------------------------------------ Q4
def test_q4_question_quoting_the_card_quotes_the_post_not_the_typed_answer(tmp_path, monkeypatch):
    uid = 7_250_103
    _fresh_db(tmp_path, monkeypatch, "q4.sqlite")
    db.get_or_create_broker(uid, "bridge_q4", "Bridge Q4")
    bridge_db.open_session(uid, "zalo")
    now = time.time()
    # bài đăng gốc vào qua cầu (Telegram mã 100), thẻ tóm tắt (mã 200) trích bài đó
    bridge_db.add_source(uid, "zalo", 100, "REF_POST", now=now - 30)
    bridge_db.add_relay(uid, "zalo", "Thẻ tóm tắt", [{"label": "Lưu", "data": "x"}], 200,
                        quote_ref="REF_POST", now=now - 20)
    # môi giới gõ "1" (mã 300) -> nguồn mới nhất là tin "1"
    bridge_db.add_source(uid, "zalo", 300, "REF_ONE", now=now - 10)

    async def go():
        b = _StrictRelayBot([])
        MockMessage._mid = max(MockMessage._mid, 300)
        with bridge_relay.relay_as("ask_field"):
            await b.send_message(uid, "Căn 2PN 7tr: Quận nào ạ?", reply_to_message_id=200)
    asyncio.run(go())
    rows = [r for r in bridge_db.pending_relays("zalo") if r["broker_id"] == uid
            and r["text"].startswith("Căn 2PN")]
    assert len(rows) == 1, rows
    assert rows[0]["quote_ref"] == "REF_POST", "trích nhầm: " + str(rows[0]["quote_ref"])


# ------------------------------------------------------------------ Q1
class TestQ1QueuedCardOnBridge(LinhFlowTest):
    # CHANNELQ (Khanh 27/11 tách 3 luồng, điều phối chọn Y 27/11): Q1 dựng ca kẹt hàng chờ Zalo
    # bằng tin forward từ kênh Telegram; nay việc Telegram không chép sang Zalo nữa, nên hai bài
    # đi qua cầu Zalo thật (nhãn forward "Zalo") và có thêm test bài Telegram không hiện bên Zalo.
    def _fwd_chat(self, title):
        return {"forward_sender_name": "Zalo"}

    async def test_q1_telegram_post_is_not_mirrored_to_zalo(self):
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        bridge_db.open_session(uid, "zalo")
        self.ctx(uid).bot = _StrictRelayBot(self.outbox)
        await self.photo(uid, "tg-post", caption="Cho thuê 2PN 12tr/tháng An Thượng",
                         forward_from_chat=MockChat(-100123, title="Kênh BĐS"))
        assert [r for r in bridge_db.pending_relays("zalo") if r["broker_id"] == uid] == [],             "bài Telegram không hiện bên Zalo"

    async def test_q1_card_queued_behind_unanswered_card_reaches_zalo(self):
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        bridge_db.open_session(uid, "zalo")
        self.ctx(uid).bot = _StrictRelayBot(self.outbox)

        await self.photo(uid, "fwd-first", caption="Cho thuê 2PN 12tr/tháng An Thượng",
                         **self._fwd_chat("Kênh BĐS"))
        first_rows = [r for r in bridge_db.pending_relays("zalo") if r["broker_id"] == uid]
        cards = [r for r in first_rows if json.loads(r["options_json"] or "[]")]
        assert cards, "thẻ đầu phải tới Zalo: " + repr([r["text"][:40] for r in first_rows])
        first_card = cards[-1]
        first_opts = [o["label"] for o in json.loads(first_card["options_json"])]
        for r in first_rows:                       # cầu đã gửi hết sang Zalo
            bridge_db.mark_relay_sent(r["id"], ext_msg_id=f"z{r['id']}")
        seen = {r["id"] for r in first_rows}

        await self.photo(uid, "fwd-second", caption="Cho thuê 3PN 18tr/tháng Sơn Trà",
                         **self._fwd_chat("Kênh BĐS"))
        from core import confirm_channel as cc   # CHANNELQ phần 1: hàng chờ của Zalo
        self.assertEqual(len(self.ctx(uid).user_data.get(cc.queue_key("zalo")) or []), 1)
        new = [r for r in bridge_db.pending_relays("zalo")
               if r["broker_id"] == uid and r["id"] not in seen]
        texts = "\n".join(r["text"] for r in new)
        self.assertIn("xác nhận tin trước", texts, "câu báo hàng chờ phải tới Zalo")
        again = [r for r in new
                 if [o["label"] for o in json.loads(r["options_json"] or "[]")] == first_opts]
        self.assertTrue(again, "câu hỏi đang chờ (thẻ đầu, đủ lựa chọn) phải hiện lại trên Zalo: "
                        + repr([(r["text"][:40], r["options_json"]) for r in new]))
        self.assertIn("2PN", again[-1]["text"])
