"""Thử WhatsApp thật trên staging 27/11 09:54–09:56 (main f47cb707, điều phối báo).

1. Câu "đang có 5 bài chờ ảnh… bỏ bài cũ nhất?" có 2 nút (paste:capyes / paste:capno) tới WA KHÔNG
   kèm "Gõ số để chọn": cầu chỉ chép nút cfm:save: / editval:. Nay nút của bài đang giữ (paste:)
   cũng thành lựa chọn đánh số, như nút "Hủy bài này" trong câu giữ bài.
2. Gõ "2" ngay sau câu đó: bot nhắc dồn 2 câu cũ từ sáng — vì câu mới không có lựa chọn nên không
   là câu mở. Có lựa chọn rồi thì BRIDGEOPEN 26/11 luật 3 (sẵn có, không đổi) cho "2" trả lời câu
   MỚI NHẤT hỏi trong 10 phút. Số không thuộc câu mới nhất vẫn nhắc như luật 3 (test chấp nhận
   test_bridgeopen_26_11 ghim; không đổi ở đây).
3. Chính tả 17/11: "Đã hủy liên kết" (không "huỷ") ở câu WA và TG — xem test_display_xoa_spelling.
"""
import json
import time

import pytest

import bridge_save
import db
from core import config
from core import confirm_channel as cc
from db import bridge as bridge_db
from test_bridgeack_fix_25_11 import _StrictRelayBot
from test_channelq_27_11 import _Base

UID = 7_260_601


def _rows(channel, uid):
    rows = [dict(r) for r in bridge_db.pending_relays(channel) if r["broker_id"] == uid]
    for r in rows:
        r["options"] = json.loads(r.get("options_json") or "[]")
    return rows


# ------------------------------------------------------------------ 1. nút của bài đang giữ
class TestKeptPostButtonsReachTheBridge(_Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.uid = self.broker()
        db.update_broker(self.uid, pronoun="anh")
        self.ctx(self.uid).bot = _StrictRelayBot(self.outbox)

    async def _send(self, channel, text, markup):
        with cc.work_scope(channel):
            await self.ctx(self.uid).bot.send_message(self.uid, text, reply_markup=markup)

    async def test_cap_question_comes_with_numbered_choices_on_whatsapp_and_zalo(self):
        from intake import feat_intake
        row = {"id": "pd-cap-1"}
        for channel, other in (("whatsapp", "zalo"), ("zalo", "whatsapp")):
            await self._send(channel, "Anh đang có 5 bài chờ ảnh rồi. Em bỏ bài cũ nhất để giữ bài mới nhé?",
                             feat_intake._cap_markup(row))
            got = _rows(channel, self.uid)[-1]
            labels = [o["label"] for o in got["options"]]
            assert labels == ["Bỏ bài cũ, giữ bài mới", "Giữ như cũ, không lưu bài mới"], (channel, got)
            assert [o["data"] for o in got["options"]] == ["paste:capyes:pd-cap-1", "paste:capno:pd-cap-1"]
            # BRIDGEEMOJI (28/11): numbered choices are written 1️⃣ 2️⃣ on the bridges.
            assert "Gõ số để chọn:\n1️⃣ Bỏ bài cũ, giữ bài mới\n2️⃣ Giữ như cũ, không lưu bài mới" in got["text"]
        assert len(_rows("whatsapp", self.uid)) == 1 and len(_rows("zalo", self.uid)) == 1

    async def test_held_note_cancel_button_is_a_numbered_choice(self):
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        markup = InlineKeyboardMarkup([[InlineKeyboardButton("Hủy bài này", callback_data="paste:cancel:pd-9")]])
        await self._send("whatsapp", "Em đã giữ bài của anh rồi 📝 Nếu không đăng nữa anh bấm Hủy bài này nhé.",
                         markup)
        got = _rows("whatsapp", self.uid)[-1]
        assert [o["data"] for o in got["options"]] == ["paste:cancel:pd-9"], got
        assert got["text"].endswith("Gõ số để chọn:\n1️⃣ Hủy bài này"), got["text"]

    async def test_telegram_work_still_not_copied(self):
        from intake import feat_intake
        bridge_db.open_session(self.uid, "whatsapp")
        await self._send("telegram", "Anh đang có 5 bài chờ ảnh rồi.", feat_intake._cap_markup({"id": "x"}))
        assert _rows("whatsapp", self.uid) == []


# ------------------------------------------------------------------ 2. số trả lời câu mới nhất
@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "cq6.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "cq6", "CQ6")
    db.update_broker(UID, pronoun="anh")
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    return queued


def _opts(*pairs):
    return [{"n": i, "label": label, "data": data} for i, (label, data) in enumerate(pairs, 1)]


def _morning_and_cap(channel):
    old = time.time() - 3 * 3600          # hai câu từ lượt thử sáng, chưa trả lời
    bridge_db.open_session(UID, channel)
    bridge_db.add_relay(UID, channel, "Em tóm tắt lại tin này nhé: 2PN Mỹ Khê", _opts(
        ("Lưu", "cfm:save:tg:aa"), ("Sửa", "editval:tg:aa:price")), 801, now=old)
    bridge_db.add_relay(UID, channel, "Ghép 3 ảnh này vào bài «2PN · Ngũ Hành Sơn · 13tr»?", _opts(
        ("Ghép", "bridgejoin:yes:1"), ("Không", "bridgejoin:no:1")), 802, now=old + 60)
    bridge_db.add_relay(UID, channel, "Anh đang có 5 bài chờ ảnh rồi. Em bỏ bài cũ nhất?", _opts(
        ("Bỏ bài cũ, giữ bài mới", "paste:capyes:pd-1"),
        ("Giữ như cũ, không lưu bài mới", "paste:capno:pd-1")), 803)


@pytest.mark.parametrize("channel", ["whatsapp", "zalo"])
def test_number_answers_the_newest_question_not_the_morning_ones(broker, channel):
    _morning_and_cap(channel)
    before = len(_rows(channel, UID))
    res = bridge_save.answer_to_bot(UID, "2", channel)
    assert res["ok"] and res["kind"] == "callback", res
    assert [(q["kind"], q.get("data"), q.get("tg_message_id")) for q in broker] == \
        [("callback", "paste:capno:pd-1", 803)]
    assert len(_rows(channel, UID)) == before, "không nhắc câu cũ nào"
