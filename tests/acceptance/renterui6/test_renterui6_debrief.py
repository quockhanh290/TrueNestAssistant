"""RENTERUI6 lane 1a: the debrief screen in the approved B frame (spec section 1a). Meaning only (G10)."""
import json
import re

import pytest

from rui6_harness import (BAD, GOOD, GUTTER, HEX, NEW_KEYS, V2, FILES, back_visible, bar_count, booked_one, booked_two,
                          framed, open_debrief, page_ok, rect, text_of, texts, watch_posts, at_ask, L)
from rui6_harness import app, phone, rw  # noqa: F401


# ---- texts and API contract ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", ("en", "vi", "ru", "zh", "ko"))
def test_new_debrief_texts_exist_in_every_language(app, lang):
    got = texts(app, lang)
    for key in NEW_KEYS:
        assert got.get(key), (lang, key)
    assert "{n}" in got["debrief_count"] and "{total}" in got["debrief_count"]
    assert "{at}" in got["debrief_viewed_at"] and "{broker}" in got["debrief_viewed_at"]


def test_new_texts_are_really_translated(app):
    en = texts(app, "en")
    for lang, script in (("ru", r"[Ѐ-ӿ]"), ("zh", r"[一-鿿]"), ("ko", r"[가-힯]")):
        got = texts(app, lang)
        for key in NEW_KEYS:
            assert got[key] != en[key] and re.search(script, got[key]), (lang, key, got[key])
    vi = texts(app, "vi")
    assert vi["debrief_hint_autoclose"] != en["debrief_hint_autoclose"]
    assert "2" in vi["debrief_hint_autoclose"] and "2" in en["debrief_hint_autoclose"], "the 2 minutes of S9ONE are said"


def test_page_carries_the_tag_groups_the_app_draws(app, rw):
    s = booked_two(app, rw)
    at_ask(s, L)
    got = page_ok(app, s.rid)["texts"]
    assert got["tag_groups"]["good"] == list(GOOD) and got["tag_groups"]["bad"] == list(BAD)
    assert set(got["tags"]) == set(GOOD) | set(BAD)


# ---- ask step ------------------------------------------------------------------------------------------------------

def test_ask_step_is_the_b_card_and_answers_the_question_on_the_first_screen(app, rw, phone):
    s, p = open_debrief(app, rw, phone)
    count = text_of(p, "[data-debrief-count]")
    assert "1" in count and "2" in count, "Home 1 of 2"
    framed(p, "[data-debrief-hero]")
    hero = rect(p, "[data-debrief-hero]")
    assert p.count("[data-debrief-hero] img, [data-debrief-hero] .debrief-thumb") >= 1
    assert re.search(r"\d", text_of(p, "[data-debrief-hero]")), "the price is on the card"
    assert p.count("[data-verdict]") == 4
    for code in ("liked", "disliked", "may_close", "not_viewed"):
        btn = p.page.locator('[data-verdict="%s"]' % code)
        assert btn.locator("svg").count() >= 1, (code, "icon tile")
    last = rect(p, '[data-verdict="not_viewed"]')
    assert hero["top"] < last["bottom"] <= 844, "the main question is answerable without scrolling"
    assert bar_count(p) == 0, "no bottom button on the ask step"
    assert back_visible(p)
    box = rect(p, '[data-verdict="liked"]')
    assert box["bottom"] - box["top"] >= 44


def test_one_tap_is_one_post_with_nothing_else(app, rw, phone):
    s, p = open_debrief(app, rw, phone)
    sent = watch_posts(p)
    p.tap('[data-verdict="liked"]')
    p.wait("[data-tag]")
    assert len([u for u in sent if "/api/renter/debrief/" in u]) == 1
    row = rw.q("SELECT verdict, tags, note FROM renter_debrief WHERE request_id=?", s.rid)
    assert len(row) == 1 and row[0]["verdict"] == "liked"
    assert row[0]["tags"] in (None, "", "[]") and not row[0]["note"]


def test_optional_step_groups_the_tags_and_says_the_note_stays_private(app, rw, phone):
    s, p = open_debrief(app, rw, phone, booked_one)
    p.tap('[data-verdict="liked"]')
    p.wait("[data-tag]")
    assert p.count("[data-debrief-recorded]") == 1
    for group, codes in (("good", GOOD), ("bad", BAD)):
        loc = p.page.locator('[data-tag-group="%s"] [data-tag]' % group)
        assert [loc.nth(i).get_attribute("data-tag") for i in range(loc.count())] == list(codes)
    body = text_of(p)
    t = texts(app, "vi")
    assert t["debrief_group_good"] in body and t["debrief_group_bad"] in body
    assert t["debrief_hint_autoclose"] in body
    assert p.count("[data-note]") == 1
    assert bar_count(p) == 1, "one bottom button (Xong: the only home)"
    p.tap('[data-tag="quiet"]')
    assert p.page.locator('[data-tag="quiet"]').evaluate("el => el.classList.contains('is-on')")


def test_missed_step_lists_the_four_reasons_as_rows(app, rw, phone):
    s, p = open_debrief(app, rw, phone)
    p.tap('[data-verdict="not_viewed"]')
    p.wait("[data-reason]")
    assert p.count("[data-reason]") == 4
    box = rect(p, "[data-reason]")
    assert box["left"] >= GUTTER - 1 and box["right"] <= 390 - GUTTER + 1 and box["bottom"] - box["top"] >= 44
    assert bar_count(p) == 0


# ---- states --------------------------------------------------------------------------------------------------------

def _answer_with(status, body):
    def hook(route):
        if "/api/renter/debrief/" in route.request.url and route.request.method == "GET":
            route.fulfill(status=status, content_type="application/json", body=json.dumps(body))
            return True
        return False
    return hook


def test_state_empty_without_viewings(app, rw, phone):
    s = booked_two(app, rw)
    p = phone()
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")      # clock before the ask time: nothing to ask yet
    p.wait('[data-debrief-state="empty"]')
    assert p.count("[data-verdict]") == 0 and bar_count(p) == 0


def test_state_error_has_a_retry(app, rw, phone):
    s = booked_two(app, rw)
    at_ask(s, L)
    p = phone(hook=_answer_with(500, {"error": "boom"}))
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="error"]')
    assert p.count("[data-retry]") == 1


def test_state_session_has_no_retry(app, rw, phone):
    s = booked_two(app, rw)
    at_ask(s, L)
    p = phone(hook=_answer_with(401, {"error": "auth"}))
    p.go("/v2/debrief/" + s.rid, "[data-debrief-page]")
    p.wait('[data-debrief-state="session"]')
    assert p.count("[data-retry]") == 0


def test_state_loading_shows_a_skeleton_before_the_answer(app, rw, phone):
    s = booked_two(app, rw)
    at_ask(s, L)
    p = phone()
    seen = {"n": 0}

    def slow(route):
        if route.request.method == "GET" and seen["n"] == 0:
            seen["n"] = 1
            p.page.wait_for_timeout(700)
        route.continue_()
    p.page.route("**/api/renter/debrief/*", slow)
    p.page.goto(p.base + "/v2/debrief/" + s.rid, wait_until="domcontentloaded")
    p.wait('[data-debrief-state="loading"]')


# ---- layers and colour ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", FILES)
def test_no_hex_colour_and_no_platform_reach_in_the_screen_files(name):
    path = V2 / name
    assert path.exists(), name + " does not exist yet"
    text = path.read_text(encoding="utf-8")
    assert not HEX.search(text), "colour only through tokens"
    if name.endswith(".js"):
        for bad in ("window.Telegram", "location.search", "fetch(", "XMLHttpRequest"):
            assert bad not in text, (name, bad)
