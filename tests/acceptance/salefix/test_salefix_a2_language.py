"""A2 — renter screens follow the language of the request, not the phone; broker screens stay Vietnamese.

Rule (04/11, restated by Khanh 29/11 in LANGFIX): while the renter has not picked a language in the app, the screens
tied to a request read in the request/bot language, never the Telegram language; a language the renter picked wins.
The phones below never pick one, so the request language must show. words() waits out the one adopt-and-reload."""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import (  # noqa: F401
    BROKER_TOKEN, L, RENTER_TG, app, booked, env, has_vi, lang_ok, page_get, phone, plain, rw, stage, words)

LANGS = ("en", "ru", "ko")


@pytest.mark.parametrize("lang", LANGS)
def test_page_answers_carry_the_request_language(app, rw, lang):
    s = booked(app, rw, lang=lang)
    for kind in ("offers", "schedule", "contacts", "debrief", "request"):
        body = page_get(app, kind, s.rid)
        assert body.get("lang") == lang, f"/api/renter/{kind} says lang={body.get('lang')!r}, request is {lang}"


@pytest.mark.parametrize("path,selector", [
    ("/v2/offers/", "[data-offers-page]"),
    ("/v2/schedule/", "[data-schedule-page]"),
    ("/v2/contacts/", "[data-contacts-page]"),
])
def test_english_request_on_a_vietnamese_phone_reads_english(app, rw, phone, path, selector):
    s = booked(app, rw, lang="en")
    p = phone(lang="vi")                              # Telegram says the phone is Vietnamese
    p.go(path + s.rid, selector)
    text = plain(words(p, selector))
    assert lang_ok(text, "en"), f"{path}: Vietnamese words on an English request: {text[:300]!r}"


def test_vietnamese_request_on_an_english_phone_reads_vietnamese(app, rw, phone):
    s = booked(app, rw, lang="vi")
    p = phone(lang="en")
    p.go("/v2/schedule/" + s.rid, "[data-schedule-page]")
    assert has_vi(plain(words(p, "[data-schedule-page]"))), "a Vietnamese request must show Vietnamese words"


def test_broker_pick_page_is_always_vietnamese(app, rw, phone):
    s = stage(app, rw, lang="en")
    p = phone(tg=L, token=BROKER_TOKEN, lang="en")
    p.go("/v2/pick/" + s.rid, "[data-pick-page]")
    assert has_vi(plain(words(p, "[data-pick-page]"))), "the broker screen must stay Vietnamese"


@pytest.mark.parametrize("command", ["cancel", "photo"])
def test_bot_without_draft_uses_the_latest_request_language(env, command):
    from cb_harness import FULL_EN
    uid = 88000301
    env.post(uid, FULL_EN, code="en")
    out = env.cmd(uid, "cancel", code="vi") if command == "cancel" else env.media(uid, "photo", code="vi")
    texts = [e.get("text") or "" for e in out if isinstance(e, dict)] or [str(e) for e in out]
    assert texts, "the bot said nothing"
    assert all(lang_ok(t, "en") for t in texts if t.strip()), f"reply not in English: {texts}"


def test_bot_with_no_request_still_follows_the_phone(env):
    out = env.cmd(88000302, "cancel", code="vi")
    texts = [e.get("text") or "" for e in out if isinstance(e, dict)] or [str(e) for e in out]
    assert texts and all(lang_ok(t, "vi") for t in texts if t.strip()), texts
