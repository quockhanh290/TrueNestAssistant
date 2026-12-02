"""Thử WA staging 27/11 07:05–07:10 (điều phối): phiên WA còn mở sau "Đã lưu".

(a) mã liên kết, HUY LINK/LUU/BO, /huy xét TRƯỚC nhánh phiên (WA; Zalo đã xét mã trước);
(b) không còn câu nào chờ (tin cuối là "Đã lưu ✅", không câu hỏi mở) -> chữ không bị coi là câu
    trả lời: cầu gom nó như bài mới;
(c) C1 (Khanh 27/11 popup "Mọi câu về kênh đó", thay khung 25/11): mọi câu bot gửi khi làm việc
    của Zalo/WA về đúng kênh đó (kênh theo việc, không theo phiên mở gần nhất); kênh khác không
    nhận gì; việc Telegram không chép.
"""
import importlib
import sys
from pathlib import Path

import pytest

import db
from core import config
from core import confirm_channel as cc
from db import bridge as bridge_db
from test_bridgeack_fix_25_11 import _StrictRelayBot
from test_channelq_27_11 import _Base
from test_flows import MockUpdate, bot

ROOT = Path(__file__).resolve().parents[1]
UID = 7_260_501
POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"


def _rows(channel, uid=UID):
    return [r for r in bridge_db.pending_relays(channel) if r["broker_id"] == uid]


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "cq5.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "cq5", "CQ5")
    db.update_broker(UID, pronoun="anh")
    return UID


# ------------------------------------------------------------------ (b) answer_to_bot
@pytest.mark.parametrize("channel", ["whatsapp", "zalo"])
def test_after_saved_with_nothing_waiting_text_is_not_an_answer(broker, monkeypatch, channel):
    import bridge_save
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge_db.open_session(broker, channel)
    bridge_db.add_relay(broker, channel, "Đã lưu ✅ Căn hộ 2PN · Sơn Trà 12tr", [], 501)
    assert bridge_save.answer_to_bot(broker, "HUY LINK nhầm", channel) == \
        {"ok": False, "error": "nothing_waiting"}
    assert bridge_save.answer_to_bot(broker, POST, channel)["error"] in ("nothing_waiting", "new_post")  # ZALOSESSION 02/12: bài mới ngắn trả new_post, vẫn không phải câu trả lời
    assert queued == [], "không gửi sang bot như câu trả lời"


@pytest.mark.parametrize("channel", ["whatsapp", "zalo"])
def test_a_question_without_buttons_still_takes_the_typed_answer(broker, monkeypatch, channel):
    import bridge_save
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge_db.open_session(broker, channel)
    bridge_db.add_relay(broker, channel, "Đã lưu ✅ Căn cũ", [], 501)
    bridge_db.add_relay(broker, channel, "Căn 2PN: giá thuê bao nhiêu ạ?", [], 502)
    res = bridge_save.answer_to_bot(broker, "12tr", channel)
    assert res["ok"] and [q["text"] for q in queued] == ["12tr"]


@pytest.mark.parametrize("channel", ["whatsapp", "zalo"])
def test_an_open_card_still_takes_the_typed_answer(broker, monkeypatch, channel):
    import bridge_save
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge_db.open_session(broker, channel)
    bridge_db.add_relay(broker, channel, "Đã lưu ✅ Căn cũ", [], 501)
    bridge_db.add_relay(broker, channel, "Thẻ căn mới", [{"label": "Lưu", "data": "cfm:save:9"}], 503)
    assert bridge_save.answer_to_bot(broker, "giá 13tr", channel)["ok"]
    assert [q["text"] for q in queued] == ["giá 13tr"]


# ------------------------------------------------------------------ (a)+(b) cầu WA
@pytest.fixture
def wa(broker, monkeypatch):
    from db import whatsapp as wam
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    graph, forwards = [], []
    monkeypatch.setattr(bridge, "_graph_post", lambda p: graph.append(p) or "wamid.T")
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    monkeypatch.setattr(bridge, "do_forward", lambda *a, **k: forwards.append(a) or True)
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge._engines.clear()
    phone = "84905777888"
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), phone, "Anh WA")
    bridge_db.open_session(broker, "whatsapp")
    bridge_db.add_relay(broker, "whatsapp", "Đã lưu ✅ Căn hộ 2PN · Sơn Trà 12tr", [], 501)
    yield bridge, graph, forwards, queued, phone
    bridge._engines.clear()


def _texts(graph):
    return [((p.get("text") or {}).get("body") or "") for p in graph]


def test_wa_pairing_code_with_session_open_is_handled_by_the_bridge(wa):
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text", body="WA-RWSSFR", msg_id="w1"))
    assert queued == [], "mã liên kết không gửi sang bot"
    assert any(t.startswith("Số này đã liên kết") for t in _texts(graph)), _texts(graph)


def test_wa_pairing_code_while_a_question_waits_is_still_the_bridges(wa, broker):
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    bridge_db.add_relay(broker, "whatsapp", "Căn 2PN: giá thuê bao nhiêu ạ?", [], 502)
    bridge.route_event(phone, Event(sender=phone, kind="text", body="wa-rwssfr", msg_id="w1b"))
    assert queued == [], "mã liên kết không bị coi là câu trả lời"
    assert any(t.startswith("Số này đã liên kết") for t in _texts(graph)), _texts(graph)


@pytest.mark.parametrize("word", ["LUU", "BO", "HUY LINK"])
def test_wa_keywords_with_session_open_never_reach_the_bot(wa, word):
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text", body=word, msg_id="w2"))
    assert queued == [], word


def test_wa_new_post_after_saved_is_batched_not_answered(wa):
    bridge, graph, forwards, queued, phone = wa
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text", body=POST, msg_id="w3"))
    assert queued == [], "không phải câu trả lời"
    assert bridge._engines[phone].batches, "bài mới vào lô gom như khi không có phiên"


# ------------------------------------------------------------------ (c) C1: câu về đúng kênh
class TestEveryMessageOfBridgeWorkGoesBack(_Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.uid = self.broker()
        db.update_broker(self.uid, pronoun="anh")
        self.ctx(self.uid).bot = _StrictRelayBot(self.outbox)

    async def _say(self, channel, text):
        with cc.work_scope(channel):
            await self.ctx(self.uid).bot.send_message(self.uid, text)

    async def test_offtopic_and_held_post_notes_follow_the_works_channel(self):
        notes = ["Em chỉ nhận tin cho thuê nhà 🏠 Gửi bài cho thuê cho em nhé.",
                 "Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này."]
        for channel, other in (("whatsapp", "zalo"), ("zalo", "whatsapp")):
            for note in notes:
                await self._say(channel, note)
            got = [r["text"] for r in _rows(channel, self.uid)]
            assert got[-2:] == notes, (channel, got)
        assert len(_rows("whatsapp", self.uid)) == 2 and len(_rows("zalo", self.uid)) == 2

    async def test_no_session_needed_the_channel_is_the_works(self):
        assert bridge_db.active_channel(self.uid) is None
        await self._say("whatsapp", "Em chỉ nhận tin cho thuê nhà 🏠")
        assert len(_rows("whatsapp", self.uid)) == 1 and _rows("zalo", self.uid) == []

    async def test_telegram_work_and_bare_jobs_are_not_copied(self):
        bridge_db.open_session(self.uid, "zalo")
        await self._say("telegram", "Em chỉ nhận tin cho thuê nhà 🏠")
        await self.ctx(self.uid).bot.send_message(self.uid, "Nhắc việc buổi sáng")  # job trần
        assert _rows("zalo", self.uid) == [] and _rows("whatsapp", self.uid) == []

    async def test_typed_offtopic_from_whatsapp_comes_back_to_whatsapp(self):
        bridge_db.open_session(self.uid, "whatsapp")
        await self.typed(self.uid, "alo alo em ơi hôm nay trời đẹp quá", "whatsapp")
        wa = [r["text"] for r in _rows("whatsapp", self.uid)]
        assert any("chỉ nhận tin cho thuê" in t for t in wa), wa
        assert _rows("zalo", self.uid) == []

    async def test_typed_post_text_from_zalo_gets_its_held_note_on_zalo(self):
        bridge_db.open_session(self.uid, "zalo")
        # bài chữ cầu chuyển sang bot là tin forward mang nhãn Zalo (do_forward)
        upd = MockUpdate(message=self._msg(self.uid, text=POST,
                                           forward_sender_name=cc.source_label("zalo")))
        await self._run(bot.on_text, upd, self.uid)
        with cc.work_scope("zalo"):
            await self.fire_flush(self.uid)
        zl = [r["text"] for r in _rows("zalo", self.uid)]
        assert any(t.startswith("Em đã giữ bài") or "ảnh" in t for t in zl), zl
        assert _rows("whatsapp", self.uid) == []
