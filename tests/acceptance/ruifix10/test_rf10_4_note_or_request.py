"""RUIFIX10 item 4 (Khanh popup 11/11) - while the renter bot waits for a note, a message that reads like a new rental
request is not saved as the note at once: the bot asks with two buttons "Lưu làm ghi chú" / "Tạo yêu cầu mới".
Spec _spec_ruifix10.md section 4:
  - the rule is one shared pure function renter_debrief.looks_like_new_request(text, now): the rule reader the request
    flow uses (renter_rules.read_request(...)["parsed"]) finds a price (max_price or min_price) AND an area (district /
    areas) or a room count (bedrooms, 0 = studio, / accepted_bedrooms).  No AI call, no new reader.
  - "save as note" -> stored through renter_debrief.record as before; "new request" -> the same text goes the normal
    request way (feat_renter._consume_text), exactly as if typed outside the note wait; nothing is stored as a note.
  - an ordinary note with an amount but no area / room count ("giá hơi cao so với 12tr") is still saved at once.
  - texts: renter_text kinds debrief_note_or_request_ask / _save / _new in en, vi, ru, zh, ko.
Meaning only (G10): notes are read from renter_debrief; buttons are found by their renter_text label."""
import datetime as dt

import pytest

import rf10_harness  # noqa: F401
from rf10_harness import NOTE, REQUEST_LIKE, Waiting, buttons, texts
from rui6_harness import RENTER_TG, L, booked_two  # noqa: F401
from rui6_harness import app, rw  # noqa: F401

NOW = dt.datetime(2026, 11, 11, 9, 0).timestamp()
PRICE_ONLY = "giá hơi cao so với 12tr"
KINDS = ("debrief_note_or_request_ask", "debrief_note_or_request_save", "debrief_note_or_request_new")


def _label(kind):
    from renter import renter_text
    return renter_text.get(kind, "vi")


@pytest.fixture(autouse=True)
def _no_ai(monkeypatch):
    """The request flow reads with rules only (no API key), as in every renter-bot acceptance world."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


# ---- the shared rule ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    (REQUEST_LIKE, True),                                   # price + area + rooms
    ("Need 2 bedrooms in Son Tra under 15m", True),         # English
    ("studio Hải Châu 8tr", True),                          # studio = 0 bedrooms counts as a room count
    ("Sơn Trà dưới 15tr", True),                            # price + area
    ("2 phòng ngủ dưới 15tr", True),                        # price + rooms
    (PRICE_ONLY, False),                                    # an amount alone is a note
    ("giá 12tr hơi cao, bếp nhỏ", False),
    ("khu Sơn Trà yên tĩnh", False),                        # area alone
    ("căn này 2 phòng ngủ rộng", False),                    # rooms alone
    (NOTE, False),
    ("", False),
])
def test_4a_shared_rule(text, expected):
    from renter import renter_debrief
    assert renter_debrief.looks_like_new_request(text, NOW) is expected, (text, expected)


def test_4a_rule_uses_the_request_reader(monkeypatch):
    """Same reader as the request flow: change what renter_rules.read_request finds and the verdict follows."""
    from renter import renter_debrief
    from renter import renter_rules
    monkeypatch.setattr(renter_rules, "read_request",
                        lambda text, now: {"parsed": {"max_price": 9e6, "district": "Hải Châu"}, "clean_text": text})
    assert renter_debrief.looks_like_new_request(NOTE, NOW) is True


# ---- the bot ----------------------------------------------------------------------------------------------------------

def test_4b_request_like_text_asks_first(app, rw):
    w = Waiting(app, rw)
    out = w.r.say(REQUEST_LIKE)
    assert w.notes(rw) == [], ("a request-like text was saved as the note without asking", w.notes(rw))
    found = buttons(out)
    assert _label(KINDS[1]) in found and _label(KINDS[2]) in found, ("two buttons: save as note / new request",
                                                                      sorted(found))


def test_4c_save_as_note_stores_that_text(app, rw):
    w = Waiting(app, rw)
    found = buttons(w.r.say(REQUEST_LIKE))
    assert _label(KINDS[1]) in found, sorted(found)
    w.r.tap(found[_label(KINDS[1])].callback_data)
    assert w.notes(rw) == [REQUEST_LIKE], w.notes(rw)


def test_4d_new_request_goes_the_request_way(app, rw):
    w = Waiting(app, rw)
    found = buttons(w.r.say(REQUEST_LIKE))
    assert _label(KINDS[2]) in found, sorted(found)
    via_button = texts(w.r.tap(found[_label(KINDS[2])].callback_data))
    assert w.notes(rw) == [], ("'new request' stored a note", w.notes(rw))
    typed = texts(w.r.say(REQUEST_LIKE))                     # the wait is over: the same text typed plainly
    assert via_button and via_button == typed, ("'new request' must answer exactly like the request flow",
                                                via_button, typed)
    assert w.notes(rw) == [], w.notes(rw)


def test_4e_no_ai_call_to_decide(app, rw, monkeypatch):
    from ai import demand_ai
    calls = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(demand_ai, "read_demand", lambda *a, **k: calls.append(a) or {})
    w = Waiting(app, rw)
    found = buttons(w.r.say(REQUEST_LIKE))
    assert _label(KINDS[2]) in found, sorted(found)
    assert calls == [], ("the note/request question must not call the AI", calls)


def test_4f_texts_in_five_languages():
    from renter import renter_text
    for kind in KINDS:
        en = renter_text.get(kind, "en")
        assert en.strip(), kind
        for lang in ("vi", "ru", "zh", "ko"):
            got = renter_text.get(kind, lang)
            assert got.strip() and got != en, ("translated text missing", kind, lang)


# ---- guards (green today, must stay green) -------------------------------------------------------------------------

def test_4_guard_amount_only_note_saved_at_once(app, rw):
    w = Waiting(app, rw)
    w.r.say(PRICE_ONLY)
    assert w.notes(rw) == [PRICE_ONLY], ("an amount alone is a note, saved without asking", w.notes(rw))


def test_4_guard_plain_note_saved_at_once(app, rw):
    w = Waiting(app, rw)
    w.r.say(NOTE)
    assert w.notes(rw) == [NOTE], w.notes(rw)
