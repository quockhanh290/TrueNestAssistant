"""WAUX (Khanh 27/11/2026): cầu WhatsApp có trải nghiệm giống Telegram/Zalo.

- Lựa chọn của bot luôn bấm được: ≤3 nút ngắn -> nút trả lời; 4–10 hoặc nhãn dài -> danh sách WhatsApp
  (một chạm như bàn phím nút của Telegram), nhãn dài giữ đủ chữ ở dòng mô tả. Chọn trong danh sách trả lời
  bot đúng như bấm nút.
- Tin đầu của mỗi đợt nhận câu "⏳ Em đã nhận, đang đọc tin…" trích tin đó, đúng một lần mỗi đợt (như Zalo).
- Câu cầu gửi môi giới đã liên kết xưng theo cách gọi môi giới chọn (anh / chị / bạn), như bot Telegram.
"""
import itertools
import json
import sys
from pathlib import Path

import pytest

import db
from core import config
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
UID = 7_270_031
PHONE = "84905222555"


def _bridge():
    import importlib
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


@pytest.fixture
def wa(tmp_path, monkeypatch):
    path = str(tmp_path / "waux.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_waux", "Chi Thu")
    bridge = _bridge()
    ids = itertools.count(1)
    graph = []

    def fake_post(payload):
        graph.append(payload)
        return f"wamid.T{next(ids)}"
    monkeypatch.setattr(bridge, "_graph_post", fake_post)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    monkeypatch.setattr(bridge, "_rate_ok", lambda s: True)
    bridge._engines.clear()
    bridge._acked.clear()
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Chi Thu")
    B.open_session(UID, "whatsapp")
    graph.clear()
    yield bridge, graph
    bridge._engines.clear()
    bridge._acked.clear()


def _opts(labels):
    return [{"n": i, "label": x, "data": f"d:{i}"} for i, x in enumerate(labels, 1)]


def _relay(text, labels, mid):
    assert B.add_relay(UID, "whatsapp", text, _opts(labels), mid)


# ------------------------------------------------------------------ lựa chọn bấm được
def test_three_short_choices_stay_reply_buttons(wa):
    bridge, graph = wa
    _relay("Thẻ 2PN", ["Lưu", "Sửa", "Bỏ"], 11)
    bridge._tick_once()
    inter = graph[-1]["interactive"]
    assert inter["type"] == "button"
    assert [b["reply"]["id"] for b in inter["action"]["buttons"]] == ["n:1", "n:2", "n:3"]


def test_four_to_ten_choices_become_one_tap_list(wa):
    bridge, graph = wa
    labels = [f"Phường {i}" for i in range(1, 8)]
    _relay("Căn ở phường nào?", labels, 12)
    bridge._tick_once()
    inter = graph[-1]["interactive"]
    assert inter["type"] == "list"
    rows = inter["action"]["sections"][0]["rows"]
    assert [r["id"] for r in rows] == [f"n:{i}" for i in range(1, 8)]
    assert [r["title"] for r in rows] == labels
    assert inter["action"]["button"] and len(inter["action"]["button"]) <= 20
    assert inter["body"]["text"].startswith("Căn ở phường nào?")


def test_long_label_keeps_full_words_in_description(wa):
    bridge, graph = wa
    long = "Cập nhật căn cũ tg:abc (2PN Hải Châu)"
    _relay("Tin này giống căn cũ", ["Lưu", long], 13)
    bridge._tick_once()
    inter = graph[-1]["interactive"]
    assert inter["type"] == "list", "nhãn > 20 ký tự không vừa nút trả lời"
    row = inter["action"]["sections"][0]["rows"][1]
    assert len(row["title"]) <= 24 and row["description"] == long


def test_more_than_ten_choices_fall_back_to_numbered_text(wa):
    bridge, graph = wa
    _relay("Chọn quận", [f"Q{i}" for i in range(1, 12)], 14)
    bridge._tick_once()
    assert graph[-1]["type"] == "text"


def test_list_reply_answers_the_bot_like_a_button(wa, monkeypatch):
    bridge, graph = wa
    seen = []
    monkeypatch.setattr(bridge.bridge_save, "answer_to_bot",
                        lambda tg, text, ch, **k: seen.append((tg, text, ch)) or {"ok": True})
    msg = {"from": PHONE, "id": "in1", "type": "interactive",
           "interactive": {"type": "list_reply", "list_reply": {"id": "n:5", "title": "Phường 5"}}}
    assert bridge.parse_button_reply(msg) == "n:5"
    events, buttons = bridge._extract({"entry": [{"changes": [{"value": {"messages": [msg]}}]}]})
    assert events == [] and buttons == [(PHONE, "n:5", "", "in1")]
    bridge.handle_button(PHONE, "n:5")
    assert seen == [(UID, "5", "whatsapp")]


# ------------------------------------------------------------------ báo đã nhận như Zalo
def _text(bridge, mid, body):
    bridge.route_event(PHONE, bridge.Event(sender=PHONE, kind="text", body=body, msg_id=mid))


def _photo(bridge, mid):
    bridge.route_event(PHONE, bridge.Event(sender=PHONE, kind="image", photo_id="m" + mid, msg_id=mid))


def test_first_message_of_a_batch_gets_one_ack_quoting_it(wa):
    bridge, graph = wa
    post = "Cho thuê căn hộ 2PN Hải Châu, giá 8 triệu/tháng, đủ nội thất, ban công rộng, gần chợ Hàn, " * 4
    _text(bridge, "wamid.IN1", post)
    _photo(bridge, "wamid.IN2")
    _photo(bridge, "wamid.IN3")
    acks = [p for p in graph if p.get("type") == "text" and p["text"]["body"] == bridge.ACK_TEXT]
    assert len(acks) == 1
    assert acks[0]["context"] == {"message_id": "wamid.IN1"}


def test_unlinked_sender_gets_no_ack(wa):
    bridge, graph = wa
    bridge.route_event("84900000001", bridge.Event(sender="84900000001", kind="image",
                                                   photo_id="mx", msg_id="wamid.X"))
    assert not any(p.get("type") == "text" and p["text"]["body"] == bridge.ACK_TEXT for p in graph)


# ------------------------------------------------------------------ xưng hô
def test_messages_use_the_broker_pronoun(wa, monkeypatch):
    bridge, graph = wa
    with db.core.connect() as c:
        c.execute("UPDATE brokers SET pronoun='chị' WHERE user_id=?", (UID,))
        c.commit()
    bridge.do_pairing(PHONE, "WA-ZZZZZZ")       # số đã liên kết
    body = graph[-1]["text"]["body"]
    assert "Chị cứ chuyển tiếp tin vào đây nhé" in body and "Anh/chị" not in body


# ------------------------------------------------------------------ mã liên kết (WATEST 27/11)
def test_replaced_code_says_so_and_latest_code_still_links(wa):
    bridge, graph = wa
    other = "84905333666"
    old = wam.create_wa_pairing_code(UID)
    new = wam.create_wa_pairing_code(UID)
    assert wam.redeem_wa_pairing_code(old, other)["error"] == "replaced"
    assert wam.redeem_wa_pairing_code("WA-NOPE22", other)["error"] == "not_found"
    bridge.do_pairing(other, old)
    assert "đã được thay" in graph[-1]["text"]["body"]
    assert wam.redeem_wa_pairing_code(new, other)["ok"]


def test_link_command_refuses_on_a_bot_without_whatsapp_bridge(monkeypatch, tmp_path):
    import asyncio
    from types import SimpleNamespace
    from intake import feat_whatsapp
    path = str(tmp_path / "link.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "cau_link", "Chi Thu")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    replies = []

    async def reply_text(text, **kw):
        replies.append(text)
    upd = SimpleNamespace(effective_user=SimpleNamespace(id=UID),
                          message=SimpleNamespace(reply_text=reply_text))

    monkeypatch.delenv("WA_PHONE_NUMBER_ID", raising=False)
    asyncio.run(feat_whatsapp.cmd_linkwhatsapp(upd, None))
    assert "kết nối WhatsApp chưa được bật" in replies[-1] and "WA-" not in replies[-1]

    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
    asyncio.run(feat_whatsapp.cmd_linkwhatsapp(upd, None))
    assert "WA-" in replies[-1]


# ------------------------------------------------------------------ soát UX trên câu thật của staging (27/11)
def test_tappable_choices_drop_the_typed_number_block_like_telegram(wa):
    bridge, graph = wa
    from intake.bridge_relay import build_bridge_text
    labels = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]
    text, _ = build_bridge_text("Căn này ở quận/khu vực nào ạ?", _opts(labels))
    assert "Gõ số để chọn:" in text
    _relay(text, labels, 21)
    bridge._tick_once()
    inter = graph[-1]["interactive"]
    assert inter["body"]["text"] == "Căn này ở quận/khu vực nào ạ?"
    assert [r["title"] for r in inter["action"]["sections"][0]["rows"]] == labels


def test_numbered_labels_lose_the_number_in_buttons_and_rows(wa):
    bridge, graph = wa
    _relay("Ghép ảnh này vào bài nào?", ["1. 2PN · Mỹ Khê 8 · 14tr", "Căn mới"], 22)
    bridge._tick_once()
    rows = graph[-1]["interactive"]["action"]["sections"][0]["rows"]
    assert rows[0]["title"] == "2PN · Mỹ Khê 8 · 14tr" and "description" not in rows[0]


def test_body_that_is_only_the_number_block_still_has_a_body(wa):
    bridge, graph = wa
    _relay("Gõ số để chọn:\n1. Có\n2. Không", ["Có", "Không"], 23)
    bridge._tick_once()
    assert graph[-1]["interactive"]["body"]["text"] == "Chọn một mục:"
