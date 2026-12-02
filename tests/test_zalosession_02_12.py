"""ZALOSESSION (02/12): a text typed while the Zalo Q&A session is open is not always an answer.

Same lesson as WASESSION: a short full post or a rented / deposited notice must not be read as the answer
to the open question.  bridge_save.answer_to_bot asks the bot's own functions (rented_notice.read_notice,
paste_drafts.intake_route) and returns "not an answer" codes so zalo_bridge/core.js falls to the gatherer.
Real answers (number, quote, short field text) stay answers.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import bridge_save
import db
from core import config
from db import bridge as bridge_db
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parents[1]
UID = 7_021_301
STATUS = "Căn A12 Mỹ Khê đã cho thuê rồi nhé"
SHORT_POST = "Cho thuê căn hộ 2PN Sơn Trà 12tr/tháng, full nội thất, liên hệ 0905123456"
MONTHS_Q = "Căn 2PN Sơn Trà: thuê tối thiểu bao nhiêu tháng ạ? Gõ số để chọn:"


def _rid_short():
    data = json.loads((ROOT / "scripts" / "e2e" / "fixtures" / "rid_texts.json").read_text(encoding="utf-8"))
    return [it["text"] for it in data["items"] if len(it["text"].strip()) <= 300 and it.get("price")]


@pytest.fixture
def sess(tmp_path, monkeypatch):
    path = str(tmp_path / "zalosession.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "zalosession", "Chị ZALOSESSION")
    queued = []
    monkeypatch.setattr(bridge_db, "queue_answer", lambda p, **k: queued.append(p) or "x")
    bridge_db.open_session(UID, "zalo")
    bridge_db.add_relay(UID, "zalo", MONTHS_Q,
                        [{"n": 1, "label": "6 tháng", "data": "term:6"},
                         {"n": 2, "label": "12 tháng", "data": "term:12"}], 501)
    return queued


def _ask(text, **kw):
    return bridge_save.answer_to_bot(UID, text, "zalo", **kw)


def test_rented_notice_in_open_session_is_not_an_answer(sess):
    res = _ask(STATUS)
    assert res["ok"] is False and res["error"] == "status_notice"
    assert sess == []


def test_short_priced_post_in_open_session_is_a_new_post(sess):
    res = _ask(SHORT_POST)
    assert res["ok"] is False and res["error"] == "new_post"
    assert sess == []


def test_every_short_rid_post_in_open_session_is_not_an_answer(sess):
    posts = _rid_short()
    assert len(posts) >= 10
    wrong = []
    for i, t in enumerate(posts):
        res = _ask(t)
        if res.get("ok") or res.get("error") not in ("new_post", "status_notice"):
            wrong.append(i)
    assert wrong == [] and sess == []


def test_number_is_still_an_answer(sess):
    res = _ask("1")
    assert res["ok"] is True and res["kind"] == "callback"
    assert [q.get("data") for q in sess] == ["term:6"]


@pytest.mark.parametrize("answer", ["12tr", "giá 13tr", "Hải Châu", "tầng 5"])
def test_short_field_answers_are_still_answers(sess, answer):
    res = _ask(answer)
    assert res["ok"] is True
    assert [q["text"] for q in sess if q["kind"] == "text"] == [answer]


def test_quoted_post_text_is_still_an_answer(sess):
    res = _ask(SHORT_POST, quote_ids=["x"])
    assert res["ok"] is True and len(sess) == 1
