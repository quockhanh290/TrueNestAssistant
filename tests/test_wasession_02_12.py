"""WASESSION (02/12): a text typed while the WhatsApp Q&A session is open is not always an answer.

Measured on the staging yard: with the session open (<= 30 min after a bot question) every text <= 300
chars went to bridge_save.answer_to_bot, skipping the gatherer.  "Căn ... đã cho thuê" and a short NEW post
(photo first, text after) were read as answers to the open question.  Telegram lets the bot decide
(RENTGATE: a rented notice is not swallowed; a priced full post is a new post), so the bridge hands such
texts to the gatherer/bot and keeps only real answers (a number, a quote of a bridge message, a short
field answer) on the answer path.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import db
import pytest
from core import config
from db import bridge as bridge_db
from db import whatsapp as wam

ROOT = Path(__file__).resolve().parents[1]
UID = 7_021_201
PHONE = "84905021201"
STATUS = "Căn A12 Mỹ Khê đã cho thuê rồi nhé"
SHORT_POST = ("Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456")
MONTHS_Q = "Căn 2PN Sơn Trà: thuê tối thiểu bao nhiêu tháng ạ? Gõ số để chọn:"


def _rid_short():
    data = json.loads((ROOT / "scripts" / "e2e" / "fixtures" / "rid_texts.json").read_text(encoding="utf-8"))
    return [it["text"] for it in data["items"] if len(it["text"].strip()) <= 300 and it.get("price")]


@pytest.fixture
def wa(tmp_path, monkeypatch):
    path = str(tmp_path / "wasession.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "wasession", "Chị WASESSION")
    db.update_broker(UID, pronoun="chị")
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), PHONE, "Chị WASESSION")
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
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge._engines.clear()
    bridge._acked.clear()
    bridge._rate.clear()
    bridge_db.open_session(UID, "whatsapp")
    bridge_db.add_relay(UID, "whatsapp", MONTHS_Q,
                        [{"n": 1, "label": "6 tháng", "data": "term:6"},
                         {"n": 2, "label": "12 tháng", "data": "term:12"}], 501)
    yield bridge, queued
    bridge._engines.clear()
    bridge._acked.clear()


def _text(bridge, body, mid):
    return bridge.Event(sender=PHONE, kind="text", body=body, msg_id=mid)


def _batch_texts(bridge):
    eng = bridge._engines.get(PHONE)
    b = eng.batches.get(PHONE) if eng else None
    return (list(b.texts) + list(b.notes)) if b else []     # no-marker text is kept as a note


def test_rented_notice_in_open_session_is_not_an_answer(wa):
    bridge, queued = wa
    bridge.route_event(PHONE, _text(bridge, STATUS, "wamid.s1"))
    assert queued == []
    assert any("đã cho thuê" in t for t in _batch_texts(bridge)), "goes to the gatherer, bot decides"


def test_priced_post_in_open_session_is_a_new_post(wa):
    bridge, queued = wa
    bridge.route_event(PHONE, _text(bridge, SHORT_POST, "wamid.p1"))
    assert queued == []
    assert _batch_texts(bridge) == [SHORT_POST]


def test_every_short_rid_post_in_open_session_is_a_new_post(wa):
    bridge, queued = wa
    posts = _rid_short()
    assert len(posts) >= 10, "fixture sanity: the short priced RID posts exist"
    wrong = []
    for i, text in enumerate(posts):
        bridge._rate.clear()
        bridge.get_engine(PHONE).batches.clear()
        before = len(queued)
        bridge.route_event(PHONE, _text(bridge, text, f"wamid.r{i}"))
        if len(queued) != before or text.strip() not in [t.strip() for t in _batch_texts(bridge)]:
            wrong.append(i)
    assert wrong == []


def test_photo_then_new_post_text_stay_together_not_in_the_old_post(wa):
    bridge, queued = wa
    bridge.route_event(PHONE, bridge.Event(sender=PHONE, kind="image", photo_id="ph1", msg_id="wamid.i1"))
    bridge.route_event(PHONE, _text(bridge, SHORT_POST, "wamid.p2"))
    assert queued == []
    b = bridge._engines[PHONE].batches[PHONE]
    assert b.photos == ["ph1"] and b.texts == [SHORT_POST]


def test_number_answer_to_the_open_question_is_still_an_answer(wa):
    bridge, queued = wa
    bridge.route_event(PHONE, _text(bridge, "1", "wamid.n1"))
    assert [(q["kind"], q.get("data")) for q in queued] == [("callback", "term:6")]
    assert _batch_texts(bridge) == []


@pytest.mark.parametrize("answer", ["12tr", "giá 13tr", "Hải Châu", "tầng 5"])
def test_short_field_answers_still_go_to_the_bot_as_answers(wa, answer):
    bridge, queued = wa
    bridge.route_event(PHONE, _text(bridge, answer, "wamid.a1"))
    assert [q["text"] for q in queued if q["kind"] == "text"] == [answer]
    assert _batch_texts(bridge) == []


def test_quoted_text_is_still_an_answer_even_if_it_looks_like_a_post(wa):
    bridge, queued = wa
    ev = bridge.Event(sender=PHONE, kind="text", body=SHORT_POST, msg_id="wamid.q1", meta={"quote_id": "x"})
    bridge.route_event(PHONE, ev)
    assert len(queued) == 1 and _batch_texts(bridge) == []
