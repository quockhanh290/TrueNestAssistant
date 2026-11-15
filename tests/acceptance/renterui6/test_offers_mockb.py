"""RENTERUI6 (15/11/2026): Offers list + Compare view brought to mock B (b/s7-offers-B.html, c/s8-compare-B.html).

Behaviour tests in Chromium against the real threaded server (fixtures app/rw/phone from the rui2 harness).
Rules covered: heading, real-looking filter chips, solid price band with availability, amenity chips, bordered Skip +
green Shortlisted, two bottom buttons (Compare | Book viewing, rule A3), compare view heading + availability badge,
no stats-pill row. Each rule has a mutation in MUTATIONS.md (run by hand: break the code, watch this file go red).
"""
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_R2 = str(_HERE.parent / "renterui2")
if _R2 not in sys.path:
    sys.path.insert(0, _R2)

from rui2_harness import app, phone, rw  # noqa: E402,F401  (fixtures)

BTN = ".actionbar[data-chrome] .actionbar__btn"


def _ready(p, rid):
    p.open(rid)
    p.wait("[data-view='list'] [data-offer-card]")


def _style(p, selector, prop, index=0):
    return p.page.locator(selector).nth(index).evaluate("(el, prop) => getComputedStyle(el)[prop]", prop)


def _token(p, name, prop="backgroundColor"):
    """The colour a token resolves to, read through a throw-away element (no hex in the test either)."""
    return p.page.evaluate(
        """([name, prop]) => { const d = document.createElement('i'); d.style[prop === 'color' ? 'color' : 'backgroundColor'] =
        'var(' + name + ')'; document.body.appendChild(d); const v = getComputedStyle(d)[prop]; d.remove(); return v; }""",
        [name, prop])


def test_list_has_heading_and_no_stats_pill_row(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    assert p.count("[data-offers-head] h1") == 1 and p.text("[data-offers-head] h1").strip()
    assert "/" in p.text("[data-offers-head] p"), "sub line carries the n/total counter"
    assert p.count(".offers-summary") == 0, "the Agents/Homes/Selected stats row is gone (not in mock B)"
    assert p.count("[data-view-switch]") == 2, "the Brokers | Compare switch stays (31/10 decision); Compare is also on the bar"


def test_filter_chips_look_like_buttons_with_icons(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    chips = p.page.locator("[data-offers-fbar] [data-filter-open]")
    assert chips.count() >= 1
    for i in range(chips.count()):
        chip = chips.nth(i)
        assert chip.locator("svg").count() == 1, "icon in every chip"
        box = chip.bounding_box()
        assert box["height"] >= 36
        assert chip.evaluate("el => parseFloat(getComputedStyle(el).borderTopWidth)") >= 1, "visible outline"
        assert chip.evaluate("el => parseFloat(getComputedStyle(el).borderTopLeftRadius)") >= 18, "pill shape"


def test_price_band_is_solid_primary_with_availability(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    assert _style(p, ".offer-card__price", "backgroundColor") == _token(p, "--c-primary")
    assert _style(p, ".offer-card__price", "color") == _token(p, "--c-on-primary", "color")
    assert p.page.locator(".offer-card__price small svg").count() >= 1, "clock icon next to the availability text"
    assert p.text(".offer-card__price small").strip(), "availability text on the band"
    assert p.text("[data-offer-rank]").startswith("#1")


def test_skip_has_an_outline_and_shortlisted_turns_green(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    skip = p.page.locator("[data-skip-home]").first
    assert skip.evaluate("el => parseFloat(getComputedStyle(el).borderTopWidth)") >= 1
    assert skip.evaluate("el => getComputedStyle(el).backgroundColor") == _token(p, "--c-surface")
    pick = p.page.locator("[data-select-home]").first
    assert pick.evaluate("el => getComputedStyle(el).backgroundColor") == _token(p, "--c-primary")
    pick.click()
    assert pick.get_attribute("aria-pressed") == "true"
    assert pick.evaluate("el => getComputedStyle(el).backgroundColor") == _token(p, "--acc-green")
    assert pick.locator("svg").count() == 1 and skip.locator("svg").count() == 1


def test_cards_show_amenity_chips_only_when_the_data_has_them(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()

    def blank_first(route):
        resp = route.fetch()
        body = resp.json()
        body["homes"][0]["pet_text"] = "—"
        body["homes"][0]["furnishing_text"] = "—"
        route.fulfill(response=resp, body=json.dumps(body))
    p.page.route("**/api/renter/offers/*", blank_first)
    _ready(p, rid)
    cards = p.page.locator("[data-offer-card]")
    assert cards.count() >= 2
    assert cards.nth(0).locator("[data-offer-chips]").count() == 0, "nothing to say, no empty chip row"
    assert cards.nth(1).locator("[data-offer-chips] .offers-chip svg").count() >= 1, "icon chips from pets/furnishing"


def test_bottom_bar_has_compare_and_book_buttons_two_at_most(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    shown = p.visible(BTN)
    assert len(shown) == 1, "nothing chosen yet: only Compare"
    assert p.page.locator(BTN).first.get_attribute("class").count("actionbar__btn--secondary") == 1
    first = p.page.locator("[data-select-home]").first
    first.click()
    p.page.wait_for_timeout(150)
    buttons = p.page.locator(BTN)
    assert buttons.count() == 2, "Compare + Book viewing, never more (rule A3)"
    assert "secondary" in buttons.nth(0).get_attribute("class") and "main" in buttons.nth(1).get_attribute("class")
    assert buttons.nth(0).inner_text().strip().endswith(str(p.count("[data-offer-card]")))
    assert buttons.nth(0).evaluate("el => parseFloat(getComputedStyle(el).borderTopWidth)") >= 1, "secondary has an outline"


def test_compare_button_opens_compare_with_heading_and_badges(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    p.page.locator(BTN).first.click()
    p.wait("[data-view='compare'] [data-compare-col]")
    assert p.count("[data-offers-head] h1") == 1
    assert p.count("[data-view-switch]") == 2, "compare view keeps the Homes | Compare switch (mock s8)"
    cols = p.count("[data-compare-col]")
    assert cols >= 2 and p.count("[data-compare-badge]") == cols, "availability badge on every photo"
    assert _style(p, ".offer-compare__price", "backgroundColor") == _token(p, "--c-primary")
    assert p.count(BTN + "--secondary") == 0, "compare view: only the Book viewing button"
    p.tap("[data-view-switch='brokers']")
    p.wait("[data-view='list']")


def test_bottom_bar_hides_while_the_filter_sheet_is_open(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    assert p.visible(BTN)
    p.tap("[data-filter-open='price']")
    p.wait("[data-filter-sheet]")
    assert not p.visible(BTN), "the bar would cover the sheet's Apply button"
    p.tap("[data-filter-apply]")
    p.page.wait_for_timeout(200)
    assert p.visible(BTN), "bar is back once the sheet closes"


def test_single_home_has_no_compare_button(app, rw, phone):
    rid, _, _ = rw.one_home_request()
    p = phone()
    _ready(p, rid)
    assert p.count(BTN + "--secondary") == 0, "one home: nothing to compare"


def test_heading_uses_the_exact_mock_b_words(app, rw, phone):
    rid, _, _ = rw.scene()
    p = phone()
    _ready(p, rid)
    assert p.text("[data-offers-head] h1").strip().startswith("Căn dành cho"), p.text("[data-offers-head] h1")
    sub = p.text("[data-offers-head] p").strip()
    assert sub.endswith(" môi giới chọn · 5/5") and "{" not in sub and "—" not in sub, sub   # MOCKB2 15/11: names the broker now


def test_heading_keys_exist_in_five_languages_with_english_source():
    from renter import renter_text
    for lang, title in (("en", "Homes for you"), ("vi", "Căn dành cho"), ("ru", "Подборка для вас"),
                        ("zh", "为您精选的房源"), ("ko", "회원님을 위한 매물")):
        got = renter_text.get("offer_head_title", lang)
        assert got.startswith(title), (lang, got)
        sub = renter_text.get("offer_head_sub", lang, n="2", total="5")
        assert "2" in sub and "5" in sub, (lang, sub)
    assert renter_text.get("offer_head_sub", "en", n="2", total="5") == "Picked by agents · 2 of 5"
