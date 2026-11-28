"""BWFIX2 E + F (broker-walk 28/11).

E: /templates "chọn mẫu để điền thông tin và copy": chọn khách thì em điền [số phòng] [khu vực] từ căn đã
   gửi / đã xem; có nút Sao chép gửi riêng đoạn tin (chữ thường, không HTML).
F: /commission tháng 0 giao dịch chỉ cách ghi + nút Ghi giao dịch; câu gửi môi giới nói "giao dịch", không "deal".
"""
import asyncio
import re

import pytest

from core import config
import db
from broker_clients import feat_deals
from listings import feat_templates
from parity_helpers import bot_call

BROKER = 90863


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bwfix2_tpl.db"))
    db.init_db()
    db.get_or_create_broker(BROKER, "bwfix2", "Kevin")
    yield


def _buttons(markup):
    return [(b.text, getattr(b, "callback_data", None)) for row in markup.inline_keyboard for b in row]


def _lan_with_sent_home():
    lid = db.create_listing(BROKER, status="submitted",
                            parsed={"district": "Sơn Trà", "bedrooms": 2, "price_vnd": 16_000_000})
    lan = db.create_client(BROKER, name="Lan")
    db.record_sent_listings(lan, [lid], broker_id=BROKER)
    return lan, lid


def test_template_without_client_offers_fill_for_client_and_copy():
    lan, _ = _lan_with_sent_home()
    out = asyncio.run(bot_call(feat_templates.tpl_use, BROKER, callback="tpl:use:sauxem@-"))
    text, buttons = out[-1]["text"], _buttons(out[-1]["markup"])
    assert "[số phòng]" in text                       # nothing to fill from yet
    assert ("👤 Điền cho Lan", "tpl:use:sauxem@" + lan + "~vi") in buttons
    assert any(t.startswith("📋 Sao chép") for t, _ in buttons)


def test_fill_for_client_uses_the_home_sent_to_him():
    lan, _ = _lan_with_sent_home()
    out = asyncio.run(bot_call(feat_templates.tpl_use, BROKER, callback=f"tpl:use:sauxem@{lan}~vi"))
    text = out[-1]["text"]
    assert "Lan thấy căn 2PN ở Sơn Trà" in text
    assert "[số phòng]" not in text and "[khu vực]" not in text


def test_copy_button_sends_the_plain_filled_text():
    lan, _ = _lan_with_sent_home()
    out = asyncio.run(bot_call(feat_templates.tpl_use, BROKER, callback=f"tpl:use:sauxem@{lan}~vi!c"))
    sent = [m for m in out if m["kind"] == "send"]
    assert len(sent) == 1 and sent[0]["chat_id"] == BROKER
    assert sent[0]["text"].startswith("Dạ Lan thấy căn 2PN ở Sơn Trà")
    assert "<" not in sent[0]["text"] and "👆" not in sent[0]["text"]
    assert not [m for m in out if m["kind"] == "edit"]   # the template card stays as it was


def test_empty_month_explains_how_to_record_and_offers_the_button():
    out = asyncio.run(feat_deals._send_commission(_Reply(), BROKER, "202611", edit=False))
    text, buttons = _Reply.last
    assert "chưa có giao dịch nào" in text and "gõ số hoa hồng" in text
    assert ("📝 Ghi giao dịch", "deal:new") in buttons
    assert not re.search(r"\bdeal\b", text, re.I)


class _Reply:
    last = None

    async def reply_text(self, text, parse_mode=None, reply_markup=None):
        _Reply.last = (text, _buttons(reply_markup))


def test_broker_deal_texts_say_giao_dich():
    """No broker-facing deal step says "deal" any more (the command names stay)."""
    lan, lid = _lan_with_sent_home()
    texts = []
    for handler, data in ((feat_deals.deal_new, "deal:new"),
                          (feat_deals.deal_pick_client, f"deal:mc:{lan}")):
        out = asyncio.run(bot_call(handler, BROKER, callback=data))
        texts += [m["text"] for m in out] + [t for m in out if m.get("markup")
                                              for t, _ in _buttons(m["markup"])]
    assert texts
    assert not [t for t in texts if re.search(r"\bdeal\b", t, re.I)], texts
