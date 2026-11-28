"""WAGREET (Khanh 28/11): linked bridge greetings are guidance, not posts."""
from __future__ import annotations

import importlib
import json
import sys
import time
from contextlib import closing
from pathlib import Path

import db
import pytest
from core import config
from db import whatsapp as wam


ROOT = Path(__file__).resolve().parents[1]
UID = 7_281_101
PHONE = "84905111101"
META_GREETING = "Hello! I am interested in learning more about your business."
POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"


@pytest.fixture
def wa(tmp_path, monkeypatch):
    path = str(tmp_path / "wagreet.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "wagreet", "Chị WAGREET")
    db.update_broker(UID, pronoun="chị")
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Chị WAGREET")

    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    sent = []
    monkeypatch.setattr(
        bridge, "wa_send_text",
        lambda recipient, text, quote_msg_id="", **kwargs:
        sent.append((recipient, text, quote_msg_id)) or True)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *args, **kwargs: True)
    monkeypatch.setattr(bridge, "download_media", lambda _mid: None)
    bridge._engines.clear()
    bridge._acked.clear()
    yield bridge, sent
    bridge._engines.clear()
    bridge._acked.clear()


def _event(bridge, body, msg_id):
    return bridge.Event(sender=PHONE, kind="text", body=body, msg_id=msg_id)


def _flush(bridge):
    eng = bridge._engines[PHONE]
    eng._now = lambda: time.time() + eng.silence + 1
    bridge.handle_actions(PHONE, UID, eng.tick())


def _forward_payloads():
    with closing(db.core.connect()) as conn:
        rows = conn.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype='bridge_forward' ORDER BY id"
        ).fetchall()
    return [json.loads(row[0]) for row in rows]


def test_linked_meta_greeting_gets_only_short_forward_guidance(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, META_GREETING, "wamid.greeting"))

    # WAGREET 28/11: public template and recipient are exact.
    assert sent == [(PHONE,
                     "Chào chị 👋 Chị chuyển tiếp tin căn (chữ + ảnh) vào đây nhé.",
                     "wamid.greeting")]
    assert PHONE not in bridge._engines, "lời chào không mở lô nên không thể phát ACK"
    assert all("đang đọc tin" not in text and "không có chữ hay ảnh" not in text
               for _, text, _ in sent)
    assert _forward_payloads() == []


def test_real_listing_still_opens_and_forwards_the_same_text(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, POST, "wamid.post"))
    _flush(bridge)

    # whatsapp_bridge/bridge.py ACK_TEXT is the existing opened-batch template.
    assert sent[0] == (PHONE, bridge.ACK_TEXT, "wamid.post")
    rows = _forward_payloads()
    assert len(rows) == 1
    assert rows[0]["broker_id"] == UID and rows[0]["source"] == "whatsapp"
    assert rows[0]["text"] == POST and rows[0]["photos"] == []


def test_real_empty_batch_from_failed_image_keeps_the_old_error(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, bridge.Event(
        sender=PHONE, kind="image", photo_id="broken-media", msg_id="wamid.broken"))
    _flush(bridge)

    # whatsapp_bridge/bridge.py:428-430 remains the true empty-batch template.
    assert sent == [
        (PHONE, bridge.ACK_TEXT, "wamid.broken"),
        (PHONE,
         "⚠️ Đợt này không có chữ hay ảnh nào chuyển được ạ. Chị gửi lại giúp em nhé.",
         "wamid.broken"),
    ]


def test_unlinked_meta_greeting_keeps_the_existing_link_guide(tmp_path, monkeypatch):
    bridge, sent = None, []
    path = str(tmp_path / "unlinked.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    monkeypatch.setattr(
        bridge, "wa_send_text",
        lambda recipient, text, quote_msg_id="", **kwargs:
        sent.append((recipient, text, quote_msg_id)) or True)
    bridge._guide_sent.clear()
    bridge.route_event("84905222202", bridge.Event(
        sender="84905222202", kind="text", body=META_GREETING, msg_id="wamid.unlinked"))

    # whatsapp_bridge/bridge.py:_send_guide is unchanged for an unlinked sender.
    assert len(sent) == 1 and sent[0][0] == "84905222202"
    assert sent[0][1] == ("Chào anh/chị 👋 Em là Daisy, trợ lý TrueNest."
                           " Để chuyển tiếp tin vào kho qua WhatsApp, anh/chị"
                           " liên kết 1 lần trong bot Telegram: mở bot →"
                           " /linkwhatsapp → gửi mã WA-XXXXXX vào đây ạ.")


def _batch():
    """Import whatsapp_bridge/batch.py without relying on another test's sys.path."""
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("batch")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


@pytest.mark.parametrize("text", [META_GREETING, "Xin chào!", "Alo alo", "Thank you."])
def test_social_greeting_classifier_reads_only_greetings(text):
    assert _batch().is_social_greeting(text) is True


@pytest.mark.parametrize("text", [POST, "Hello, căn 2PN giá 12tr", "Căn mới ở Mỹ Khê", ""])
def test_social_greeting_classifier_keeps_possible_posts_out(text):
    assert _batch().is_social_greeting(text) is False


def test_greeting_variants_and_short_listings():
    """'hello!' / 'hi!' co dau cau la loi chao; tin can ngan khong bi nuot."""
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        batch = importlib.import_module("batch")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    for g in ("hello!", "Hi!", "Hello!!", "Xin chào!", "hey.", META_GREETING):
        assert batch.is_social_greeting(g), g
    for p in ("Cho thuê 1PN 5tr", "1PN 5tr", "Cho thuê studio Mỹ Khê 7tr", "Hello cho thuê 1PN 5tr"):
        assert not batch.is_social_greeting(p), p
