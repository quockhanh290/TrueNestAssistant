"""WASESSION part 2 (02/12), WhatsApp bridge faults measured on the staging yard (round 1):

A a locked DB while saving the gatherer snapshot -> the broker was told "gửi lại" yet the batch still
  went to the bot (a duplicate post when obeyed); now persist retries, never raises, tick saves it later
C a text with no listing sign and no photo (English / Korean chat, a status line) was forwarded as an
  empty batch -> "no text or photo" reply; now the text itself goes to the bot (it answers by language)
D two messages to the same chat < 1 s apart (rule: 1 message per second per chat)
"""
from __future__ import annotations

import importlib
import sys
import time
from pathlib import Path

import db
import pytest
from core import config
from db import whatsapp as wam

ROOT = Path(__file__).resolve().parents[1]
UID = 7_021_301
PHONE = "84905021301"
POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"
TROUBLE = "Em gặp trục trặc, chị gửi lại giúp em."


@pytest.fixture
def wa(tmp_path, monkeypatch):
    path = str(tmp_path / "wasession2.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "wasession2", "Chị W2")
    db.update_broker(UID, pronoun="chị")
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Chị W2")
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    sent = []
    monkeypatch.setattr(bridge, "wa_send_text",
                        lambda recipient, text, quote_msg_id="", **kw: sent.append(text) or True)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "download_media", lambda _mid: None)
    monkeypatch.setattr(bridge, "PERSIST_RETRY_DELAY", 0)
    bridge._engines.clear()
    bridge._acked.clear()
    bridge._rate.clear()
    bridge._persist_dirty.clear()
    yield bridge, sent
    bridge._engines.clear()
    bridge._persist_dirty.clear()


def _text(bridge, body, mid):
    return bridge.Event(sender=PHONE, kind="text", body=body, msg_id=mid)


# ---------------------------------------------------------------- A
def test_locked_snapshot_save_does_not_raise_or_tell_the_broker_to_resend(wa, monkeypatch):
    bridge, sent = wa
    real = bridge.st.save_snapshot
    calls = []

    def locked(*a, **k):
        calls.append(1)
        raise RuntimeError("database is locked")

    monkeypatch.setattr(bridge.st, "save_snapshot", locked)
    bridge.route_event(PHONE, _text(bridge, POST, "wamid.A1"))      # must not raise
    assert len(calls) == bridge.PERSIST_TRIES
    assert PHONE in bridge._persist_dirty
    assert TROUBLE not in sent
    assert bridge._engines[PHONE].batches[PHONE].texts == [POST], "the message is held, not lost"
    # the lock clears: the tick saves the snapshot
    monkeypatch.setattr(bridge.st, "save_snapshot", real)
    bridge._tick_once()
    assert PHONE not in bridge._persist_dirty
    assert bridge.st.load_snapshot(PHONE)["batches"]


def test_a_failing_event_before_the_message_is_taken_still_reports_trouble(wa, monkeypatch):
    bridge, sent = wa

    def boom(*a, **k):
        raise RuntimeError("boom")

    monkeypatch.setattr(bridge, "get_engine", boom)
    with pytest.raises(RuntimeError):
        bridge.route_event(PHONE, _text(bridge, POST, "wamid.A2"))


# ---------------------------------------------------------------- C
@pytest.mark.parametrize("chat", [
    "Hello, could you please tell me a good joke about cats and dogs today?",
    "안녕하세요 오늘 날씨가 정말 좋네요 같이 점심 먹으러 갈까요 어디가 좋을까요",
])
def test_offtopic_text_without_session_reaches_the_bot_as_text(wa, monkeypatch, chat):
    bridge, sent = wa
    forwarded = []
    monkeypatch.setattr(bridge.bridge_save, "forward_to_bot",
                        lambda tg, text, photos, channel, src_ref=None:
                        forwarded.append(text) or {"ok": True, "photos_failed": 0})
    bridge.route_event(PHONE, _text(bridge, chat, "wamid.C1"))
    eng = bridge._engines[PHONE]
    acts = eng._flush(PHONE, "silence", time.time())
    bridge.handle_actions(PHONE, UID, acts)
    assert forwarded == [chat]
    assert not [s for s in sent if "không có chữ hay ảnh" in s]


def test_a_batch_with_photos_still_forwards_only_its_listing_text(wa, monkeypatch):
    bridge, sent = wa
    forwarded = []
    monkeypatch.setattr(bridge.bridge_save, "forward_to_bot",
                        lambda tg, text, photos, channel, src_ref=None:
                        forwarded.append(text) or {"ok": True, "photos_failed": 0})
    bridge.route_event(PHONE, bridge.Event(sender=PHONE, kind="image", photo_id="p", msg_id="wamid.C2"))
    bridge.route_event(PHONE, _text(bridge, "ok em gửi ảnh trước nhé anh", "wamid.C3"))
    eng = bridge._engines[PHONE]
    bridge.handle_actions(PHONE, UID, eng._flush(PHONE, "silence", time.time()))
    assert forwarded == [""]


# ---------------------------------------------------------------- D
def test_two_messages_to_the_same_chat_are_a_second_apart_other_chats_are_not_held(monkeypatch):
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    stamps = []

    class _Resp:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"messages":[{"id":"wamid.x"}]}'

    def fake_urlopen(req, timeout=0):
        import json
        stamps.append((json.loads(req.data)["to"], time.time()))
        return _Resp()

    monkeypatch.setattr(bridge, "ACCESS_TOKEN", "t")
    monkeypatch.setattr(bridge, "PHONE_NUMBER_ID", "1")
    monkeypatch.setattr(bridge, "SEND_GAP", 0.3)
    bridge._pace_next.clear()
    monkeypatch.setattr(bridge.urllib.request, "urlopen", fake_urlopen)
    bridge.wa_send_text("111", "a")
    bridge.wa_send_text("111", "b")
    bridge.wa_send_text("111", "c")
    bridge.wa_send_text("222", "d")
    same = [t for to, t in stamps if to == "111"]
    other = [t for to, t in stamps if to == "222"][0]
    assert same[1] - same[0] >= 0.29 and same[2] - same[1] >= 0.29
    assert other - same[2] < 0.29, "another chat is not held back by the first one's queue"
