"""UX-FIX2 muc 1 (Khanh 24/11/2026): the /s/ page shows the state of a booking the browser made.

POST /s/<token>/book returns a random `booking_code`; the browser keeps it (localStorage, platform wrapper);
POST /s/<token>/booking-status {code, lang} returns only the state of THAT booking: pending / confirmed (with
the hour) / declined / expired, a sentence in the renter's language and a "call the broker after X hours"
hint. Nothing else: no renter number, no other booking; wrong/missing token or code = the same 404.

Spec: docs/specs/ux-fix2-2026-11-24.md section 1. Rule R21: Codex must not edit this file.
"""
import json
import re

import pytest

from fix2_harness import (BROKER, FORBIDDEN_KEYS, LANGS, SCRIPT, STATES, booked, keys_deep, leaks, listing,
                          page_scripts, post_book, prod_attr, share_page, state_of, status_of, vn_ts, world)

CODE_RE = re.compile(r"^[A-Za-z0-9_-]{22,64}$")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)          # Tue 10/11 08:00 VN; DAY = Wed 11/11, afternoon


def _assert_private(out, b):
    dumped = json.dumps(out, ensure_ascii=False)
    assert not leaks(out), "the status answer shows the renter's number"
    bad = keys_deep(out) & FORBIDDEN_KEYS
    assert not bad, f"the status answer has fields it must not have: {sorted(bad)}"
    for secret in (b["booking_id"], b["viewing_id"]):
        assert secret and secret not in dumped, "the status answer shows an internal id"


# ---------------------------------------------------------------- the code
def test_booking_returns_a_random_code_that_is_not_an_id_or_the_number(h):
    a = booked(h)
    b = booked(h, lid=listing("UXFIX2 Toa B"))
    for x in (a, b):
        code = x["code"]
        assert isinstance(code, str) and CODE_RE.match(code), f"booking_code missing or too short: {code!r}"
        assert x["booking_id"] not in code and code not in x["booking_id"]
        assert not leaks(code)
    assert a["code"] != b["code"]


def test_double_tap_within_a_minute_returns_the_same_code(h):
    lid = listing("UXFIX2 Toa A")
    token = share_page([lid])
    s1, first = post_book(token, lid)
    s2, second = post_book(token, lid)
    assert s1 == 200 and s2 == 200 and second.get("duplicate"), (first, second)
    assert first.get("booking_code") and second.get("booking_code") == first.get("booking_code"), \
        "the second tap must hand back the code of the booking that was kept, or the browser loses it"


# ---------------------------------------------------------------- the four states
def test_state_is_pending_right_after_booking_and_shows_nothing_private(h):
    b = booked(h)
    out = state_of(b)
    assert out.get("state") == "pending", out
    assert out.get("scheduled_at") in (None, ""), "a pending booking has no fixed hour yet"
    assert (out.get("text") or "").strip() and (out.get("call_hint") or "").strip(), out
    _assert_private(out, b)


def test_state_is_confirmed_with_the_hour_after_the_broker_picks_it(h):
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    out = state_of(b)
    assert out.get("state") == "confirmed", out
    assert out.get("scheduled_at") == vn_ts(2026, 11, 11, 14), out
    text = out.get("text") or ""
    assert "14:00" in text and re.search(r"11/11|thứ 4|thứ tư", text, re.I), text
    _assert_private(out, b)


def test_state_follows_a_reschedule_to_the_new_hour(h):
    from listings import write_core
    b = booked(h)
    res = write_core.reschedule_viewing(BROKER, b["viewing_id"], vn_ts(2026, 11, 11, 15), source="web")
    assert res.get("ok"), res
    out = state_of(b)
    assert out.get("state") == "confirmed" and out.get("scheduled_at") == vn_ts(2026, 11, 11, 15), out
    assert "15:00" in (out.get("text") or "")


def test_state_is_declined_after_the_broker_turns_it_down(h):
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    out = state_of(b)
    assert out.get("state") == "declined", out
    assert out.get("scheduled_at") in (None, ""), out
    _assert_private(out, b)


def test_call_hint_names_the_hours_from_the_one_setting(h):
    hours = prod_attr("db.share", "STATUS_CALL_AFTER_HOURS")
    assert isinstance(hours, int) and hours > 0
    b = booked(h)
    for lang in LANGS:
        out = state_of(b, lang)
        assert str(hours) in (out.get("call_hint") or ""), (lang, out.get("call_hint"))


# ---------------------------------------------------------------- language
def test_text_follows_the_language_the_page_asks_for(h):
    """Same code, the renter switches language: same state, the sentence in the new language."""
    b = booked(h)
    texts = {}
    for lang in LANGS:
        out = state_of(b, lang)
        assert out.get("state") == "pending", (lang, out)
        texts[lang] = (out.get("text") or "") + " " + (out.get("call_hint") or "")
    for lang, pattern in SCRIPT.items():
        assert pattern.search(texts[lang]), f"{lang}: the sentence is not in {lang}: {texts[lang]!r}"
    assert texts["en"].isascii() and texts["en"].strip(), texts["en"]
    assert len(set(texts.values())) == len(LANGS)


def test_every_state_has_a_sentence_in_all_five_languages(h):
    import share_text
    keys = prod_attr("db.share", "STATUS_TEXT_KEYS")       # {state: share_text key}, spec 1.4
    assert set(keys) >= set(STATES), keys
    for state in STATES:
        for lang in LANGS:
            assert share_text.TEXT[lang].get(keys[state]), (state, lang)
    texts = {s: share_text.TEXT["en"][keys[s]] for s in STATES}
    assert len(set(texts.values())) == len(STATES), "two states read the same"


# ---------------------------------------------------------------- what may not be read
def test_wrong_or_missing_token_or_code_all_answer_the_same_404(h):
    a = booked(h)
    other_lid = listing("UXFIX2 Toa B")
    other = booked(h, lid=other_lid, token=share_page([other_lid]))
    ok_status, _ok = status_of(a["token"], a["code"])
    assert ok_status == 200, "control: the right token + code must answer 200 (the route exists)"
    cases = {
        "wrong code": (a["token"], {"code": "A" * 32, "lang": "vi"}),
        "no code": (a["token"], {"lang": "vi"}),
        "code is a number": (a["token"], {"code": 12345, "lang": "vi"}),
        "code is a list": (a["token"], {"code": [a["code"]], "lang": "vi"}),
        "booking id as code": (a["token"], {"code": a["booking_id"], "lang": "vi"}),
        "viewing id as code": (a["token"], {"code": a["viewing_id"], "lang": "vi"}),
        "code of another page": (a["token"], {"code": other["code"], "lang": "vi"}),
        "unknown token": ("tok_does_not_exist_000", {"code": a["code"], "lang": "vi"}),
    }
    answers = {}
    for name, (token, body) in cases.items():
        status, out = status_of(token, None, body=body)
        answers[name] = (status, json.dumps(out, sort_keys=True, ensure_ascii=False))
    assert all(s == 404 for s, _ in answers.values()), answers
    assert len({body for _, body in answers.values()}) == 1, f"the 404 bodies differ: {answers}"
    assert not leaks(list(answers.values()))


def test_two_bookings_in_one_browser_each_code_reads_only_its_own(h):
    lid_a, lid_b = listing("UXFIX2 Toa A"), listing("UXFIX2 Toa B")
    token = share_page([lid_a, lid_b])
    a = booked(h, lid=lid_a, token=token)
    b = booked(h, lid=lid_b, token=token, date="2026-11-12")
    h.tap(BROKER, f"vw:cfh:14:{a['viewing_id']}")
    out_a, out_b = state_of(a), state_of(b)
    assert out_a.get("state") == "confirmed" and out_b.get("state") == "pending", (out_a, out_b)
    assert out_a.get("listing_id") == lid_a and out_b.get("listing_id") == lid_b
    assert lid_b not in json.dumps(out_a) and lid_a not in json.dumps(out_b)


def test_status_never_shows_the_number_even_after_it_is_released_to_the_broker(h):
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    for lang in ("vi", "en"):
        _assert_private(state_of(b, lang), b)


# ---------------------------------------------------------------- the page
def test_page_remembers_codes_in_browser_storage_and_asks_the_status_route(h):
    lid = listing("UXFIX2 Toa A")
    js = page_scripts(share_page([lid]))
    assert "booking-status" in js, "the page never asks /s/<token>/booking-status"
    assert "localStorage" in js, "the page does not keep the booking code in the browser"
    assert "booking_code" in js, "the page does not read booking_code from the /book answer"
    for m in re.finditer(r"localStorage\s*\.\s*setItem\s*\(", js):
        stmt = js[m.start(): js.find(";", m.end()) + 1 or m.end() + 300]
        assert "phone" not in stmt.lower(), f"the number is kept in the browser: {stmt[:160]}"
