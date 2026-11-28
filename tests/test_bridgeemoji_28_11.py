"""BRIDGEEMOJI (Khanh 28/11): numbered choices on the Zalo / WhatsApp bridge are written with keycap
emoji (1-9), the ten keycap for 10 and plain "11." from 11 on; a broker can still type "1", "1.",
the keycap or the ten keycap, on both channels."""
import json
from contextlib import closing

import pytest

import bridge_save
import db
from bridge_numbers import format_choice, format_number, parse_number, strip_number_prefix
from core import config
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb
from intake import bridge_relay

UID = 7_280_411
KEY = "\ufe0f\u20e3"
TEN = "\U0001F51F"


def test_format_one_to_ten_keycap_eleven_plain():
    assert [format_number(i) for i in range(1, 10)] == [f"{i}{KEY}" for i in range(1, 10)]
    assert format_number(10) == TEN
    assert format_number(11) == "11." and format_number(12) == "12."
    assert format_choice(3, "Hủy bài này") == f"3{KEY} Hủy bài này"


@pytest.mark.parametrize("typed,expected", [
    ("1", 1), ("1.", 1), (" 1. ", 1), (f"1{KEY}", 1), ("1\u20e3", 1), (f"9{KEY}", 9),
    (TEN, 10), ("10", 10), ("11.", 11), (f" {TEN} ", 10),
    ("1 đồng ý", None), ("", None), (None, None), ("1️⃣2️⃣", None), (f"10{KEY}", None),
])
def test_parse_number_accepts_every_spelling(typed, expected):
    assert parse_number(typed) == expected


def test_strip_prefix_drops_old_and_keycap_markers_only_at_the_start():
    assert strip_number_prefix("1. Lưu tin") == "Lưu tin"
    assert strip_number_prefix(f"2{KEY} Lưu tin") == "Lưu tin"
    assert strip_number_prefix(f"{TEN} Lưu tin") == "Lưu tin"
    assert strip_number_prefix("Căn 2PN 1. tầng") == "Căn 2PN 1. tầng"


def _opts(k):
    return [{"n": i, "label": f"Lựa chọn {i}", "data": f"t:{i}"} for i in range(1, k + 1)]


def test_bridge_text_writes_keycaps_ten_and_plain_eleven():
    text, styles = bridge_relay.build_bridge_text("<b>Hỏi</b>\nChọn đi", _opts(11))
    block = text.split("Gõ số để chọn:\n", 1)[1].split("\n")
    assert block[:9] == [f"{i}{KEY} Lựa chọn {i}" for i in range(1, 10)]
    assert block[9] == f"{TEN} Lựa chọn 10"
    assert block[10] == "11. Lựa chọn 11"
    assert not any(line.startswith(("1. ", "2. ", "10. ")) for line in block)


def test_relay_content_strips_a_keycap_the_bot_put_in_a_label():
    data = {"text": "Hỏi", "reply_markup": {"inline_keyboard": [[
        {"text": f"1{KEY} Lưu tin", "callback_data": "cfm:save:tg:1"}]]}}
    _, options = bridge_relay.relay_content(data)
    assert [o["label"] for o in options] == ["Lưu tin"]


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "emoji.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_emoji", "Anh Emoji")
    return UID


def _queued():
    with closing(db.core.connect()) as c:
        rows = c.execute("SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer'"
                         " ORDER BY id").fetchall()
    return [json.loads(r[0]) for r in rows]


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
@pytest.mark.parametrize("typed,n", [
    ("1", 1), ("1.", 1), (f"1{KEY}", 1), (f"3{KEY}", 3), (TEN, 10), ("10", 10), ("11.", 11)])
def test_typed_number_picks_the_same_option_on_both_channels(broker, channel, typed, n):
    B.open_session(UID, channel)
    assert B.add_relay(UID, channel, "Hỏi", _opts(11), 501)
    res = bridge_save.answer_to_bot(UID, typed, channel)
    assert res["ok"] and res["kind"] == "callback", res
    (payload,) = _queued()
    assert payload["kind"] == "callback" and payload["data"] == f"t:{n}"
    assert payload["channel"] == channel and payload["broker_id"] == UID


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
def test_wrong_number_reminder_lists_choices_with_keycaps(broker, channel):
    B.open_session(UID, channel)
    assert B.add_relay(UID, channel, "Hỏi", _opts(2), 502)
    res = bridge_save.answer_to_bot(UID, f"7{KEY}", channel)
    assert res["kind"] == "remind"
    sent = [r["text"] for r in B.pending_relays(channel)]
    reminder = next(t for t in sent if "Số 7 không thuộc" in t)
    assert f"1{KEY} Lựa chọn 1" in reminder and f"2{KEY} Lựa chọn 2" in reminder
    assert "1. Lựa chọn" not in reminder
