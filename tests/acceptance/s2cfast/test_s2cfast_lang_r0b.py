"""ACCEPTANCE FILE (rule R21): written by the gate (S2CFAST round 0b, Opus).
Do not edit, rename, skip or xfail. Spec: .coord/s2cfast/spec.md section 8
(Khanh 11/11 popup, items 4 and 5).

8.4  The language picker opened from a composed message has a back button:
     it shows the composed message again - no new compose (prepare_send not
     called), language and /s/ page unchanged, answered exactly once.
8.5  Bot and mini app save the client language at ONE common moment: when
     the send is recorded (bot "Đã gửi cho khách", web POST /api/share and
     /api/share/prepare) through the shared
     send_rules.record_sent_to_client(..., lang=<language sent>).
     Composing or previewing alone writes nothing.
"""
import pytest

import db.send_rules as send_rules
from s2c_harness import Harness

A = 83301


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=True)
    harness.broker(A)
    return harness


@pytest.fixture
def g(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path, strict=False)
    harness.broker(A)
    return harness


def _back_button(h, uid, cur):
    btns = h.last_markup_buttons(uid, cur)
    other = [b for b in btns if not b.callback_data.startswith("send2client:lang:")]
    assert len(other) == 1, [(b.text, b.callback_data) for b in btns]
    return other[0]


def _spy_prepare(monkeypatch):
    calls = []
    real = send_rules.prepare_send

    def spy(*a, **k):
        calls.append((a, k))
        return real(*a, **k)
    monkeypatch.setattr(send_rules, "prepare_send", spy)
    return calls


# ------------------------------------------------------------ 8.4 back button
def test_back_from_the_picker_shows_the_same_composed_message(h, monkeypatch):
    lids = h.listings(A, 2)
    cid = h.client(A)                      # no language: setup answers once on main too
    composed = h.compose_any(A, cid, lids)
    assert composed is not None
    pages_before = len(h.pages(A))
    lang_before = h.client_row(cid).get("language")
    cur, _ = h.tap(A, "send2client:lang:pick")
    assert h.picker_shown(A, cur)
    back = _back_button(h, A, cur)
    calls = _spy_prepare(monkeypatch)
    cur, qid = h.tap(A, back.callback_data)
    assert h.errors == [], h.errors
    assert len(h.answers_of(qid)) == 1
    assert calls == [], "back must not compose again"
    again = h.composed(A, cur)
    assert again == composed
    assert len(h.pages(A)) == pages_before
    assert h.client_row(cid).get("language") == lang_before
    datas = [b.callback_data for b in h.last_markup_buttons(A, cur)]
    assert "send2client:sent" in datas and "send2client:lang:pick" in datas, datas


def test_back_after_a_language_change_returns_to_the_latest_message(h):
    lids = h.listings(A, 1)
    cid = h.client(A)
    assert h.compose_any(A, cid, lids) is not None
    h.tap(A, "send2client:lang:pick")
    cur, _ = h.tap(A, "send2client:lang:ko")
    ko_text = h.composed(A, cur)
    assert ko_text is not None and h.page_lang(h.token(ko_text)) == "ko"
    cur, _ = h.tap(A, "send2client:lang:pick")
    back = _back_button(h, A, cur)
    cur, _ = h.tap(A, back.callback_data)
    assert h.composed(A, cur) == ko_text
    assert h.errors == [], h.errors


def test_back_on_an_old_picker_after_sending_is_answered_once(h):
    lids = h.listings(A, 1)
    cid = h.client(A)
    assert h.compose_any(A, cid, lids) is not None
    cur, _ = h.tap(A, "send2client:lang:pick")
    back = _back_button(h, A, cur)
    h.tap(A, "send2client:sent")
    cur, qid = h.tap(A, back.callback_data)
    assert h.errors == [], h.errors
    assert len(h.answers_of(qid)) == 1
    assert h.composed(A, cur) is None


# ------------------------------------------------------------ 8.5 one moment
def test_bot_compose_alone_does_not_write_the_language(g):
    lids = g.listings(A, 1)
    cid = g.client(A)
    assert g.compose_any(A, cid, lids) is not None
    assert g.client_row(cid).get("language") is None


def test_bot_language_change_is_saved_only_when_sent(g):
    lids = g.listings(A, 1)
    cid = g.client(A, language="en")
    g.compose_any(A, cid, lids, picker_lang="en")
    g.tap(A, "send2client:lang:pick")
    g.tap(A, "send2client:lang:ko")
    assert g.client_row(cid).get("language") == "en"
    g.tap(A, "send2client:sent")
    assert g.client_row(cid).get("language") == "ko"


def test_guard_bot_first_send_saves_vietnamese_when_sent(g):
    """Khanh 8.1: a client without language gets 'vi' saved (moment = send)."""
    lids = g.listings(A, 1)
    cid = g.client(A)
    g.compose_any(A, cid, lids)
    g.tap(A, "send2client:sent")
    assert g.client_row(cid).get("language") == "vi"


def test_parity_preview_without_send_writes_nothing_on_either_side(g):
    lids = g.listings(A, 1)
    c_bot, c_web = g.client(A, name="Bot"), g.client(A, name="Web")
    g.compose_any(A, c_bot, lids)
    g.tap(A, "send2client:lang:pick")
    g.tap(A, "send2client:lang:ko")
    status, body = g.web("POST", "/api/send/preview",
                         {"listing_ids": lids, "client_id": c_web, "lang": "ko",
                          "template": "greet"}, A)
    assert status == 200, body
    assert g.client_row(c_web).get("language") is None
    assert g.client_row(c_bot).get("language") == g.client_row(c_web).get("language")


def test_guard_parity_send_in_korean_saves_korean_on_both_sides(g):
    lids = g.listings(A, 1)
    c_bot, c_web = g.client(A, name="Bot"), g.client(A, name="Web")
    g.compose_any(A, c_bot, lids)
    g.tap(A, "send2client:lang:pick")
    g.tap(A, "send2client:lang:ko")
    g.tap(A, "send2client:sent")
    status, body = g.web("POST", "/api/share",
                         {"listing_ids": lids, "client_id": c_web, "lang": "ko",
                          "title": "Căn cho Web"}, A)
    assert status == 200, body
    assert g.client_row(c_bot).get("language") == "ko"
    assert g.client_row(c_web).get("language") == "ko"


def test_both_sides_save_through_the_shared_record_function(g, monkeypatch):
    seen = []
    real = send_rules.record_sent_to_client

    def spy(*a, **k):
        seen.append((k.get("source"), k.get("lang")))
        return real(*a, **k)
    monkeypatch.setattr(send_rules, "record_sent_to_client", spy)
    lids = g.listings(A, 1)
    c_bot, c_web = g.client(A, name="Bot"), g.client(A, name="Web")
    g.compose_any(A, c_bot, lids)
    g.tap(A, "send2client:lang:pick")
    g.tap(A, "send2client:lang:ko")
    g.tap(A, "send2client:sent")
    status, body = g.web("POST", "/api/share",
                         {"listing_ids": lids, "client_id": c_web, "lang": "ko",
                          "title": "Căn cho Web"}, A)
    assert status == 200, body
    assert ("bot", "ko") in seen and ("web", "ko") in seen, seen
