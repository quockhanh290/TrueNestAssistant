"""RENTERUI2 gate round 1 checks (Opus gate, 09/11/2026). R21: Codex must not edit this file.

Found by the closing-gate pictures (390px), missed by the round-0 tests:
  (a) the button inside the Offers / home-detail state screens (network, 401) stretched to ~330px tall
      (app2.css .btn{flex:1} inside the column-flex .renter-state);
  (b) the 401 button on Offers / home detail had no words (hub-only text key not loaded on the offers page);
  (c) the in-app spec grid showed "2 PN . 3 WC" in the bedrooms cell and the same label "PN . WC" on two cells.
Plus a guard for mutation A13: on the in-app detail the price comes before the spec grid (the old test only checked
that the price sits in the first frame).
Meaning, not markup: rendered boxes and texts in headless Chromium at 390x844, values compared with the fixture.
"""
import re

import pytest

from rui2_harness import BROKER_TOKEN, L, home_detail, page_of
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)

XFAIL = lambda f: f  # RENTERUI2 landed 09/11: xfail removed
LANGS = ("en", "vi", "ru", "zh", "ko")
BEDS, BATHS = 2, 3
MAX_BUTTON_H = 56

STATE_BUTTONS_JS = """() => [...document.querySelectorAll('[data-state-block] button, [data-state-block] a')]
  .filter(b => b.getBoundingClientRect().height > 0)
  .map(b => ({h: b.getBoundingClientRect().height, text: (b.innerText || '').trim()}))"""

SPEC_CELLS_JS = """() => [...document.querySelectorAll('[data-home-page] [data-specs] [data-spec]')]
  .filter(c => c.getBoundingClientRect().height > 0)
  .map(c => ({value: (c.querySelector('strong') || c).innerText.trim(),
              label: ((c.querySelector('small') || {}).innerText || '').trim()}))"""


def _state_screen(app, rw, phone, screen, state, lang="vi", rid=None):
    if rid is None:
        rid, _, _ = rw.scene()
    tail = ""
    if screen == "detail":
        tail = "/home/" + page_of(app, rid)["homes"][0]["key"]
    if screen == "detail":
        match = lambda u: "/home/" in u and "/api/" in u  # noqa: E731
    else:
        match = lambda u: "/api/renter/offers/" in u and "/home/" not in u  # noqa: E731
    kw = {"lang": lang}
    if state == "network":
        kw["hook"] = lambda r: match(r.request.url) and (r.abort() or True)
    if state == "session":
        kw["token"] = BROKER_TOKEN
    p = phone(**kw)
    p.open(rid, tail=tail, wait=False)
    p.wait(f"[data-offers-state='{state}'] [data-state-block]")
    p.page.wait_for_timeout(150)
    return p


def _detail(app, rw, phone):
    rid, _, _ = rw.one_home_request(L, building_name="Monarchy", area_m2=68, bedrooms=BEDS, bathrooms=BATHS,
                                    floor_number=37, furnishing="full", pet_policy="allowed", deposit_months=1)
    key = page_of(app, rid)["homes"][0]["key"]
    home_detail(app, rid, key)
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    p.page.wait_for_timeout(150)
    return p


@XFAIL
@pytest.mark.parametrize("screen", ["offers", "detail"])
@pytest.mark.parametrize("state", ["network", "session"])
def test_r1_state_screen_buttons_keep_a_normal_height(app, rw, phone, screen, state):
    p = _state_screen(app, rw, phone, screen, state)
    buttons = p.page.evaluate(STATE_BUTTONS_JS)
    assert buttons, ("control: the state screen has its button", screen, state)
    tall = [b for b in buttons if b["h"] > MAX_BUTTON_H]
    assert tall == [], ("gate r1 (a): a state-screen button is a normal button, not a stretched block", screen,
                        state, tall)


@XFAIL
@pytest.mark.parametrize("screen", ["offers", "detail"])
def test_r1_session_button_has_words_in_five_languages(app, rw, phone, screen):
    empty = {}
    rid, _, _ = rw.scene()
    for lang in LANGS:
        p = _state_screen(app, rw, phone, screen, "session", lang, rid)
        buttons = p.page.evaluate(STATE_BUTTONS_JS)
        assert buttons, ("control: the 401 screen has its button", screen, lang)
        blank = [b for b in buttons if not b["text"]]
        if blank:
            empty[lang] = len(blank)
        p.close()
    assert empty == {}, ("gate r1 (b): every 401 button says what it does, in every language", screen, empty)


@XFAIL
def test_r1_app_spec_cells_bedrooms_then_bathrooms_each_with_its_own_label(app, rw, phone):
    p = _detail(app, rw, phone)
    cells = p.page.evaluate(SPEC_CELLS_JS)
    assert len(cells) >= 2, ("control: the spec grid is drawn", cells)
    first, second = cells[0], cells[1]
    assert re.findall(r"\d+", first["value"]) == [str(BEDS)], (
        "gate r1 (c): cell 1 holds the bedroom count only (not beds and baths together)", cells)
    assert re.findall(r"\d+", second["value"]) == [str(BATHS)], ("gate r1 (c): cell 2 holds the bathroom count", cells)
    assert first["label"] and second["label"], ("gate r1 (c): every cell has a label", cells)
    assert first["label"] != second["label"], ("gate r1 (c): bedrooms and bathrooms have their own labels", cells)


def test_r1_guard_app_detail_price_comes_before_the_spec_grid(app, rw, phone):
    """Guard for mutation A13 (green today)."""
    p = _detail(app, rw, phone)
    got = p.page.evaluate("""() => {
      const price = document.querySelector('[data-home-page] [data-price]');
      const specs = document.querySelector('[data-home-page] [data-specs]');
      if (!price || !specs) return null;
      return {before: !!(price.compareDocumentPosition(specs) & Node.DOCUMENT_POSITION_FOLLOWING),
              priceTop: price.getBoundingClientRect().top, specsTop: specs.getBoundingClientRect().top};
    }""")
    assert got, "control: price and spec grid are on the detail"
    assert got["before"] and got["priceTop"] < got["specsTop"], ("A13: the price comes before the spec grid", got)
