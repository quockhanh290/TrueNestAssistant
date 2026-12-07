"""BRIDGEOFFTOPIC (Khanh 28/11): a non-rental text on the WhatsApp / Zalo bridge gets one fixed sentence.

Short text (<= 40 chars, no listing sign, no open batch) is answered by the bridge itself; a long off-topic
forward goes to the bot, whose refusal comes back through the relay (measured in the last test).
"""
from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import db
import pytest
from core import config
from db import whatsapp as wam

ROOT = Path(__file__).resolve().parents[1]
UID = 7_281_201
PHONE = "84905111201"
SHORT_CHAT = "Hôm nay trời đẹp quá bạn ơi"           # 28 chars, no rental word
LONG_CHAT = ("Hôm nay trời đẹp quá, mình đang nghĩ không biết cuối tuần nên đi biển hay lên Bà Nà chơi, "
             "bạn có gợi ý gì không nhé")
POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"
# whatsapp_bridge/offtopic.py _TEXTS["vi"], pronoun "chị" capitalised
VI_SENTENCE = ("Em chỉ xử lý tin nhắn liên quan đến công việc thuê nhà thôi ạ 🏠 Chị chuyển tiếp tin căn "
               "(chữ + ảnh) hoặc nhu cầu của khách thuê vào đây giúp em nhé.")
EN_SENTENCE = ("I only handle messages about rental work 🏠 Please forward a listing (text + photos) "
               "or a renter's request here.")
# FIX3 (28/11): one plain line under the sentence opens the mini app's Help page.
BOT = "truenest_fix3_bot"
HELP_URL = f"https://t.me/{BOT}?startapp=help"
VI_ANSWER = VI_SENTENCE + "\nHướng dẫn: " + HELP_URL
EN_ANSWER = EN_SENTENCE + "\nGuide: " + HELP_URL


@pytest.fixture
def wa(tmp_path, monkeypatch):
    path = str(tmp_path / "offtopic.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    db.init_db()
    db.get_or_create_broker(UID, "offtopic", "Chị OFFTOPIC")
    db.update_broker(UID, pronoun="chị")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Chị OFFTOPIC")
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
    bridge.wa_offtopic._last_at.clear()
    bridge._engines.clear()
    bridge._acked.clear()
    yield bridge, sent
    bridge.wa_offtopic._last_at.clear()
    bridge._engines.clear()
    bridge._acked.clear()


def _event(bridge, body, msg_id):
    return bridge.Event(sender=PHONE, kind="text", body=body, msg_id=msg_id)


def test_short_offtopic_text_gets_the_fixed_sentence_quoting_it(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, SHORT_CHAT, "wamid.chat1"))
    # whatsapp_bridge/offtopic.py _TEXTS["vi"]
    assert sent == [(PHONE, VI_ANSWER, "wamid.chat1")]
    assert PHONE not in bridge._engines or not bridge._engines[PHONE].batches, "không mở lô, không ACK"


def test_english_text_gets_the_english_sentence(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, "Hello, please tell me a joke", "wamid.en1"))
    assert sent == [(PHONE, EN_ANSWER, "wamid.en1")]


def test_second_offtopic_within_ten_minutes_is_silent_then_answers_again(wa, monkeypatch):
    bridge, sent = wa
    clock = [1_000_000.0]
    monkeypatch.setattr(bridge.wa_offtopic.time, "time", lambda: clock[0])
    bridge.route_event(PHONE, _event(bridge, SHORT_CHAT, "wamid.a"))
    clock[0] += 599
    bridge.route_event(PHONE, _event(bridge, "Bạn ăn cơm chưa", "wamid.b"))
    assert [s[2] for s in sent] == ["wamid.a"]
    clock[0] += 2                      # 601 s after the first answer
    bridge.route_event(PHONE, _event(bridge, "Bạn ăn cơm chưa", "wamid.c"))
    assert [s[2] for s in sent] == ["wamid.a", "wamid.c"]


def test_fix3_offtopic_answer_has_help_link_once_per_ten_minutes(wa, monkeypatch):
    bridge, sent = wa
    clock = [2_000_000.0]
    monkeypatch.setattr(bridge.wa_offtopic.time, "time", lambda: clock[0])
    bridge.route_event(PHONE, _event(bridge, "hôm nay trời đẹp quá", "wamid.f1"))
    assert len(sent) == 1
    text = sent[0][1]
    assert text.startswith(VI_SENTENCE) and text.splitlines()[-1] == "Hướng dẫn: " + HELP_URL
    assert "Gõ số" not in text and "?" not in text.replace(HELP_URL, "")
    assert "<b>" not in text and "*" not in text
    clock[0] += 300
    bridge.route_event(PHONE, _event(bridge, "hôm nay trời đẹp quá", "wamid.f2"))
    assert len(sent) == 1


def test_fix3_no_bot_username_keeps_the_sentence_alone(wa, monkeypatch):
    bridge, sent = wa
    monkeypatch.setattr(config, "BOT_USERNAME", "")
    bridge.route_event(PHONE, _event(bridge, SHORT_CHAT, "wamid.nobot"))
    assert sent == [(PHONE, VI_SENTENCE, "wamid.nobot")]


def test_fix3_router_knows_the_help_code():
    src = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    assert "help: '/help'" in src


def test_other_phone_is_not_limited_by_this_phone(wa):
    bridge, _sent = wa
    assert bridge.wa_offtopic.may_answer("84900000001", 100.0)
    assert not bridge.wa_offtopic.may_answer("84900000001", 150.0)
    assert bridge.wa_offtopic.may_answer("84900000002", 150.0)


def test_greeting_keeps_its_own_answer(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, "Xin chào!", "wamid.hi"))
    assert sent == [(PHONE, "Chào chị 👋 Chị chuyển tiếp tin căn (chữ + ảnh) vào đây nhé.", "wamid.hi")]


@pytest.mark.parametrize("text", ["ok bạn", "Dạ em cảm ơn", "👍", "12345", "Khách cần phòng gần biển",
                                  "2PN Sơn Trà 12tr", "Cho thuê 1PN"])
def test_ack_emoji_number_and_short_rental_texts_stay_silent(wa, text):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, text, "wamid.quiet"))
    assert [s for s in sent if "chỉ xử lý" in s[1]] == []


def test_keyword_bo_without_batch_stays_silent(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, "BO", "wamid.bo"))
    assert sent == []


def test_short_text_inside_an_open_batch_is_a_note_not_off_topic(wa):
    bridge, sent = wa
    bridge.route_event(PHONE, _event(bridge, POST, "wamid.post"))
    bridge.route_event(PHONE, _event(bridge, SHORT_CHAT, "wamid.note"))
    assert [s for s in sent if "chỉ xử lý" in s[1]] == []
    assert sent[0][1] == bridge.ACK_TEXT


def test_offtopic_predicate_only_flags_short_chat(wa):
    from batch import is_offtopic_chat
    assert is_offtopic_chat(SHORT_CHAT)
    assert not is_offtopic_chat("ok bạn")
    assert not is_offtopic_chat("Cần phòng 2PN")
    assert not is_offtopic_chat("")


def test_zalo_node_offtopic_suite_passes():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    out = subprocess.run([node, str(ROOT / "zalo_bridge" / "test_offtopic.js")], capture_output=True,
                         text=True, encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    assert "FAIL" not in out.stdout


def test_long_offtopic_forward_gets_the_bot_refusal_relayed_back(tmp_path):
    """Measured 28/11: a text longer than 40 chars opens a batch (ACK), goes to the bot as a forward, and the bot's
    refusal (intake_refuse, 'chưa đủ dấu hiệu bất động sản') is queued on the bridge relay: never silent."""
    path = str(tmp_path / "long.sqlite")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=path)
    prep = ("import db; from db import whatsapp as w, zalo as z; db.init_db(); z.init_zalo_tables(); "
            "w.init_whatsapp_tables(); db.get_or_create_broker(7250011,'cau_fix3','Anh Cau Fix'); "
            "db.update_broker(7250011,pronoun='anh',phone='0905123456',display_name='Anh Fix'); "
            "db.set_tier(7250011,'premium',days=0)")
    subprocess.run([sys.executable, "-c", prep], cwd=str(ROOT), env=env, check=True)
    spec = {"broker": 7250011, "photos": [], "channel": "whatsapp",
            "story": [{"forward": {"text": LONG_CHAT, "photos": [], "src_ref": "m1"}}, {"quiet": 3}]}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240, env=env)
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, out.stderr[-2000:]
    res = json.loads(line[-1][len("BRJSON "):])
    texts = [r["text"] for r in res["relay"]]
    # intake/feat_intake.py refusal_text for GENERIC reason, relayed by intake/bridge_relay.py
    assert texts == ["Tin này em thấy chưa đủ dấu hiệu bất động sản, nên chưa thể nhận 😅\n"
                     "Anh gửi bài cho thuê giúp em nhé!"], texts


def test_fix3_zalo_db_cli_builds_the_help_link(monkeypatch):
    env = {**os.environ, "BOT_USERNAME": BOT, "PYTHONIOENCODING": "utf-8"}
    out = subprocess.run([sys.executable, str(ROOT / "zalo_bridge" / "db_cli.py"), "help_link", "help"],
                         capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
    assert json.loads(out.stdout.strip().splitlines()[-1]) == {"ok": True, "url": HELP_URL}
