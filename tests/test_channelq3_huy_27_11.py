"""CHANNELQ (c) — Khanh 27/11 "huy ở bên này thì hiện ở đó chứ".

/huy gõ bên Zalo / WhatsApp:
- không mở phiên hỏi-đáp (chữ ngắn gõ sau đó vẫn không bị hiểu là câu trả lời);
- câu sẵn có của bot ("Đã hủy rồi nhé 😊" / "Hiện không có bước nào đang chờ để hủy ạ.") hiện về
  đúng kênh vừa gõ, một lần, không hiện trên Telegram; kênh khác không nhận gì;
- lô đang gom ở cầu bị huỷ im lặng như BO (chỉ một tin).
"""
import asyncio
import importlib
import sys
from pathlib import Path

import pytest

import db
from core import config
from core import confirm_channel as cc
from db import bridge as bridge_db
from test_flows import LinhFlowTest

ROOT = Path(__file__).resolve().parents[1]
DONE = "Đã hủy rồi nhé 😊"
NOTHING = "Hiện không có bước nào đang chờ để hủy ạ."


def _rows(channel, uid):
    return [r for r in bridge_db.pending_relays(channel) if r["broker_id"] == uid]


# ------------------------------------------------------------------ bridge_save.answer_to_bot
@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "cq3.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    uid = 7_260_301
    db.get_or_create_broker(uid, "cq3", "CQ3")
    return uid


@pytest.mark.parametrize("text", ["/huy", " /HUY ", "/Huy"])
def test_answer_to_bot_huy_without_session_is_sent_and_opens_nothing(broker, monkeypatch, text):
    import bridge_save
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    res = bridge_save.answer_to_bot(broker, text, "zalo")
    assert res == {"ok": True, "kind": "cancel"}, res
    assert queued == [{"broker_id": broker, "channel": "zalo", "kind": "text", "text": "/huy"}]
    assert bridge_db.active_channel(broker) is None, "/huy không mở phiên hỏi-đáp"
    assert bridge_db.active_channel(broker, channel="zalo") is None


def test_answer_to_bot_short_answer_after_huy_is_still_not_an_answer(broker, monkeypatch):
    import bridge_save
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: "x")
    bridge_save.answer_to_bot(broker, "/huy", "whatsapp")
    assert bridge_save.answer_to_bot(broker, "1", "whatsapp") == {"ok": False, "error": "no_session"}


# ------------------------------------------------------------------ bot: câu báo về đúng kênh
class TestHuyNoteGoesBackToItsChannel(LinhFlowTest):
    async def _huy(self, uid, channel):
        # The bridge's "/huy" update is tagged with its channel (feat_bridge.note_update);
        # group -4 then runs the /huy command handler in that channel's scope.
        from listings import feat_listings
        from test_flows import MockUpdate
        upd = MockUpdate(message=self._msg(uid, text="/huy"))
        with cc.work_scope(channel):
            await feat_listings.cmd_cancel_addphoto(upd, self.ctx(uid))
        await self.drain()

    async def test_zalo_huy_note_goes_to_zalo_only(self):
        uid = self.broker()
        n_out = len(self.outbox)
        await self._huy(uid, "zalo")
        rows = _rows("zalo", uid)
        assert [r["text"] for r in rows] == [NOTHING], [r["text"] for r in rows]
        assert _rows("whatsapp", uid) == [], "kênh khác không nhận gì"
        tg = [m for m in self.outbox[n_out:] if m.get("kind") == "send"
              and (DONE in str(m.get("text")) or NOTHING in str(m.get("text")))]
        assert tg == [], "câu báo huỷ không hiện trên Telegram"
        assert bridge_db.active_channel(uid) is None, "không mở phiên hỏi-đáp"

    async def test_whatsapp_huy_with_a_step_waiting_says_done_once(self):
        uid = self.broker()
        with cc.origin_scope("whatsapp"):
            self.ctx(uid).user_data["awaiting"] = {"listing_id": 1, "field": "district",
                                                   "remaining": []}
        await self._huy(uid, "whatsapp")
        rows = _rows("whatsapp", uid)
        assert [r["text"] for r in rows] == [DONE], [r["text"] for r in rows]
        assert _rows("zalo", uid) == []
        assert bridge_db.active_channel(uid) is None

    async def test_telegram_huy_answers_on_telegram_and_relays_nothing(self):
        uid = self.broker()
        bridge_db.open_session(uid, "zalo")
        n_out = len(self.outbox)
        await self._huy(uid, "telegram")
        said = [m for m in self.outbox[n_out:] if NOTHING in str(m.get("text"))]
        assert len(said) == 1, self.outbox[n_out:]
        assert _rows("zalo", uid) == [], "/huy trên Telegram không chép sang Zalo"


# ------------------------------------------------------------------ WhatsApp: lô đang gom
@pytest.fixture
def wa(broker, monkeypatch):
    import itertools
    from db import whatsapp as wam
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    ids = itertools.count(1)
    graph, forwards, answers = [], [], []
    monkeypatch.setattr(bridge, "_graph_post", lambda p: graph.append(p) or f"wamid.T{next(ids)}")
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    monkeypatch.setattr(bridge, "do_forward", lambda *a, **k: forwards.append(a) or True)
    monkeypatch.setattr(bridge.bridge_save, "answer_to_bot",
                        lambda *a, **k: answers.append(a) or {"ok": True, "kind": "cancel"})
    bridge._engines.clear()
    phone = "84905333444"
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), phone, "Anh Huy")
    yield bridge, graph, forwards, answers, phone
    bridge._engines.clear()


def test_wa_huy_mid_batch_cancels_it_silently_and_tells_the_bot(wa):
    bridge, graph, forwards, answers, phone = wa
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text",
                                    body="Cho thuê 2PN Sơn Trà 12tr/tháng", msg_id="wamid.P1"))
    assert bridge._engines[phone].batches, "tiền đề: có lô đang gom"
    n_graph = len(graph)
    bridge.route_event(phone, Event(sender=phone, kind="text", body="/huy", msg_id="wamid.H1"))
    assert [a[1] for a in answers] == ["/huy"], "gửi /huy tới bot"
    assert not bridge._engines[phone].batches, "lô bị huỷ như BO"
    assert forwards == [], "chữ '/huy' không nối vào bài"
    assert graph[n_graph:] == [], "cầu không tự nói gì: câu báo của bot là tin duy nhất"


def test_wa_huy_without_batch_or_session_is_not_the_expired_notice(wa):
    bridge, graph, forwards, answers, phone = wa
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text", body="/huy", msg_id="wamid.H2"))
    assert [a[1] for a in answers] == ["/huy"]
    assert graph == [], "không câu hết hạn, không ack lô"


# ------------------------------------------------------------------ thử WA staging 27/11 07:05
@pytest.fixture
def wa_live(broker, monkeypatch):
    """Như wa nhưng answer_to_bot thật bị chặn để đếm; phiên WhatsApp đang mở."""
    from db import whatsapp as wam
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    graph, answers, unlinked = [], [], []
    monkeypatch.setattr(bridge, "_graph_post", lambda p: graph.append(p) or "wamid.T")
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "do_forward", lambda *a, **k: True)
    monkeypatch.setattr(bridge.bridge_save, "answer_to_bot",
                        lambda *a, **k: answers.append(a) or {"ok": True, "kind": "text"})
    real_unlink = bridge.do_unlink
    monkeypatch.setattr(bridge, "do_unlink",
                        lambda phone, tg: unlinked.append(phone) or real_unlink(phone, tg))
    bridge._engines.clear()
    phone = "84905555666"
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), phone, "Anh Link")
    bridge_db.open_session(broker, "whatsapp")
    yield bridge, answers, unlinked, phone
    bridge._engines.clear()


@pytest.mark.parametrize("body", ["HUY LINK", "huy link"])
def test_wa_huy_link_with_session_open_unlinks_and_sends_nothing_to_the_bot(wa_live, body):
    bridge, answers, unlinked, phone = wa_live
    from batch import Event
    from db import whatsapp as wam
    bridge.route_event(phone, Event(sender=phone, kind="text", body=body, msg_id="wamid.K1"))
    assert answers == [], "từ khoá không được gửi sang bot như câu trả lời"
    assert unlinked == [phone], "HUY LINK huỷ liên kết"
    assert wam.get_telegram_id_by_phone(phone) is None


def test_wa_plain_answer_with_session_still_goes_to_the_bot(wa_live):
    bridge, answers, unlinked, phone = wa_live
    from batch import Event
    bridge.route_event(phone, Event(sender=phone, kind="text", body="Full", msg_id="wamid.K2"))
    assert [a[1] for a in answers] == ["Full"] and unlinked == []


# ------------------------------------------------------------------ câu hỏi lại khớp nhãn nút
def test_furnishing_reask_names_the_button_labels():
    import inspect
    from intake import feat_intake as fi
    labels = [label for _c, label in fi._missing_choices()["furnishing"]]
    assert fi._choice_labels_text("furnishing") == f"{labels[0]}, {labels[1]} hoặc {labels[2]}"
    src = inspect.getsource(fi._handle_answer)
    assert "Full, Cơ bản hoặc Trống" not in src
    assert "_choice_labels_text('furnishing')" in src


@pytest.mark.parametrize("field", ["bedrooms", "furnishing", "property_type", "pet_policy",
                                   "deposit_months", "min_lease_months", "available_from"])
def test_typing_a_button_label_is_that_buttons_answer(field):
    from intake import feat_intake as fi
    for code, label in fi._missing_choices()[field]:
        assert fi._choice_code_for_label(field, f"  {label.upper()} ") == code, (field, label)
    assert fi._choice_code_for_label(field, "gì đó khác") == "gì đó khác"


class TestReaskTextMatchesButtons(LinhFlowTest):
    async def test_wrong_furnishing_answer_reasks_with_the_button_labels(self):
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        lid = db.create_listing(uid, status="pending_info", photo_file_ids=["p"], parsed={
            "price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
            "bedrooms": 1, "property_type": "apartment"})
        self.ctx(uid).user_data["awaiting"] = {"listing_id": lid, "field": "furnishing",
                                               "remaining": []}
        n = len(self.outbox)
        await self.text(uid, "xyz")
        said = " ".join(str(m.get("text")) for m in self.outbox[n:])
        assert "Anh chọn Đầy đủ, Cơ bản hoặc Không giúp em nhé?" in said, said

    async def test_typing_the_label_dau_du_saves_full(self):
        uid = self.broker()
        lid = db.create_listing(uid, status="pending_info", photo_file_ids=["p"], parsed={
            "price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
            "bedrooms": 1, "property_type": "apartment"})
        self.ctx(uid).user_data["awaiting"] = {"listing_id": lid, "field": "furnishing",
                                               "remaining": []}
        await self.text(uid, "Đầy đủ")
        assert db.get_listing(lid)["parsed"].get("furnishing") == "full"
