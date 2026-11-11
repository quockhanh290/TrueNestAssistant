"""RUIFIX7 E - small items left by RENTERUI6 (spec section E; .coord/HANDOFF-2026-11-10-renterui-code-2.md).

E1 (UNOWNED_PARAMS "home") is in tests/test_backend_hardening.py (TestOwnershipMatrix).
E2 deal_check 404 has its own words, 5 real translations.
E3 an answered deal_check shows the chosen answer and changes it with one tap.
E4 one "deposited / signed" wording for T1 and deal_check, bot = web (new key, old lines untouched).
E5 loading of the debrief and deal screens is a skeleton of >= 3 blocks (photo card + rows), like POL1 P3.
Worlds: RENTERUI6 harness (real server, fake bots, Phone 390x844).  Meaning only (G10).
"""
import json

import pytest

from rf7_harness import LANGS, written_in
from rui6_harness import (DEAL_API, DEBRIEF_API, L, RENTER_TG, at_ask, booked_one, first_home_key, open_debrief,
                          post, text_of, texts, watch_posts)
from rui6_harness import app, phone, rw  # noqa: F401


def _deal(app, rw):
    s = booked_one(app, rw)
    at_ask(s, L)
    return s, first_home_key(app, s.rid)


def _open_deal(p, rid, key, states=("ready",)):
    p.go("/v2/deal/%s/%s" % (rid, key), "[data-deal-page]")
    sel = ", ".join('[data-deal-state="%s"]' % s for s in states)
    p.wait(sel)


# ---- E2 -------------------------------------------------------------------------------------------------------------

def test_e2_deal_empty_texts_exist_translated_and_differ_from_debrief(app):
    seen_t, seen_b = set(), set()
    for lang in LANGS:
        t = texts(app, lang)
        title, body = t.get("deal_check_empty_title"), t.get("deal_check_empty_body")
        assert title and body, (lang, "keys reach the screen through the debrief text bundle")
        assert title != t.get("debrief_empty") and body != t.get("debrief_empty_body"), lang
        assert written_in(lang, title) and written_in(lang, body), (lang, title, body)
        seen_t.add(title)
        seen_b.add(body)
    assert len(seen_t) == 5 and len(seen_b) == 5, "five different translations"


def test_e2_deal_404_screen_uses_its_own_words(app, rw, phone):
    s, key = _deal(app, rw)

    def hook(route):
        if DEAL_API in route.request.url and route.request.method == "GET":
            route.fulfill(status=404, content_type="application/json", body=json.dumps({"error": "x"}))
            return True
        return False
    p = phone(hook=hook)
    p.go("/v2/deal/%s/%s" % (s.rid, key), "[data-deal-page]")
    p.wait('[data-deal-state="empty"]')
    shown = text_of(p, "[data-deal-page]")
    titles = {texts(app, lang).get("deal_check_empty_title") for lang in LANGS} - {None}
    assert any(t in shown for t in titles), shown
    assert not any(texts(app, lang)["debrief_empty"] in shown for lang in LANGS), shown


# ---- E3 -------------------------------------------------------------------------------------------------------------

def test_e3_answered_deal_shows_the_choice_and_changes_it_in_one_tap(app, rw, phone):
    s, key = _deal(app, rw)
    assert app.call("POST", DEAL_API + s.rid + "/" + key, uid=RENTER_TG, body={"answer": "negotiating"})[0] == 200
    p = phone()
    _open_deal(p, s.rid, key, states=("ready", "answered"))
    assert p.count("[data-deal-answer]") == 3, "the three answers stay on screen"
    pressed = p.page.eval_on_selector_all("[data-deal-answer]", "els => els.map(e => [e.getAttribute('data-deal-answer'),"
                                          " e.getAttribute('aria-pressed')])")
    assert dict(pressed).get("negotiating") == "true", pressed
    assert [a for a, v in pressed if v == "true"] == ["negotiating"], pressed
    look = p.page.eval_on_selector_all("[data-deal-answer]", "els => els.map(e => { const c = getComputedStyle(e);"
                                       " return [e.getAttribute('data-deal-answer'), c.backgroundColor + '|' + c.borderColor"
                                       " + '|' + c.boxShadow]; })")
    look = dict(look)
    assert look["negotiating"] != look["deposited"], ("the chosen answer looks different", look)
    sent = watch_posts(p)
    p.tap('[data-deal-answer="deposited"]')
    p.wait('[data-deal-state="done"]')
    assert len([u for u in sent if DEAL_API in u]) == 1, "one tap = one save"
    assert [r["answer"] for r in rw.q("SELECT answer FROM renter_deal_checks WHERE request_id=?", s.rid)] == ["deposited"]


def test_e3_unanswered_deal_has_nothing_pressed(app, rw, phone):
    s, key = _deal(app, rw)
    p = phone()
    _open_deal(p, s.rid, key)
    pressed = p.page.eval_on_selector_all("[data-deal-answer]", "els => els.map(e => e.getAttribute('aria-pressed'))")
    assert "true" not in pressed, pressed


# ---- E4 -------------------------------------------------------------------------------------------------------------

# E4 bot side: test_rf7_e4_bot.py (world-free, keeps the bot event loop away from Playwright).


def test_e4_web_t1_and_deal_screen_say_deposited_the_same_way(app, rw, phone):
    s, p = open_debrief(app, rw, phone, booked_one)
    p.tap('[data-verdict="may_close"]')
    p.wait('[data-followup="t1"]')
    t1 = text_of(p, '[data-followup="t1"] [data-answer="deposited"]').strip()
    key = first_home_key(app, s.rid)
    _open_deal(p, s.rid, key)            # same Phone: one Playwright per test
    dc = text_of(p, '[data-deal-answer="deposited"]').strip()
    assert t1 and t1 == dc, (t1, dc)


# ---- E5 -------------------------------------------------------------------------------------------------------------

def _hold(api):
    return lambda r: api in r.request.url and r.request.method == "GET"


def _skeleton(p, state_sel):
    p.wait(state_sel)
    blocks = p.page.eval_on_selector_all(state_sel + " [data-skeleton]",
                                         "els => els.map(e => { const r = e.getBoundingClientRect(); return [r.top, r.height, r.width]; })")
    stray = p.page.evaluate("""(sel) => { const main = document.querySelector(sel);
        const w = document.createTreeWalker(main, 4); const out = [];
        while (w.nextNode()) { const n = w.currentNode; if (!n.textContent.trim()) continue; const e = n.parentElement;
          const r = e.getBoundingClientRect(); if (r.width > 4 && r.height > 4) out.push(n.textContent.trim()); }
        return out; }""", state_sel)
    return blocks, stray


def _check(blocks, stray):
    assert len(blocks) >= 3, ("P3: >= 3 skeleton blocks", blocks)
    assert max(h for _t, h, _w in blocks) >= 100, ("one block is the photo card", blocks)
    assert sum(1 for _t, h, _w in blocks if 0 < h < 100) >= 2, ("and at least two rows", blocks)
    assert stray == [], ("no visible bare text beside the skeleton", stray)


def test_e5_debrief_loading_is_a_skeleton(app, rw, phone):
    s = booked_one(app, rw)
    at_ask(s, L)
    p = phone(hook=_hold(DEBRIEF_API))
    p.page.goto(p.base + "/v2/debrief/" + s.rid, wait_until="domcontentloaded")
    _check(*_skeleton(p, "[data-debrief-state='loading']"))


def test_e5_deal_loading_is_a_skeleton(app, rw, phone):
    s, key = _deal(app, rw)
    p = phone(hook=_hold(DEAL_API))
    p.page.goto(p.base + "/v2/deal/%s/%s" % (s.rid, key), wait_until="domcontentloaded")
    _check(*_skeleton(p, "[data-deal-state='loading']"))
