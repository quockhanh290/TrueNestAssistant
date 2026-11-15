"""RENTERUI2 acceptance (Opus round 0, 08/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_renterui2.md. Three renter mini app screens move to the approved mock B (UI/mock-renter-2026-11-08/b/):
hub /v2/me (s6-hub-B), Offers /v2/offers/<rid> list view (s7-offers-B), home detail /v2/offers/<rid>/home/<key>
(s7b-home). Owner decisions P1-P6 (08/11/2026) are cited per test. Meaning, not sentences (G10): data attributes of
the spec section 5 DOM contract, counts, order, tap targets, computed colours compared with computed tokens, boxes
at 390x844. Every test runs the real JS in headless Chromium against the real webapp server.

The answered questions Q1-Q5 (08/11: detail bottom button, broker name, hub greeting, hub offers card, renter.css
scope) are tested in test_renterui2_decisions.py.
"""
import re

import pytest

from rui2_harness import (BAR, BAR_BTN, FIT, ME_STATE, MOCK_ONLY, ROW_ORDER, V2, HEX, FUNC, accent_backgrounds,
                          back_visible, bar_top, booked, css, go, home_detail, me_ok, page_bg, page_of, rect, text_of)
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)
from rui2_harness import MAIN, RENTER_TG

pytestmark = []  # RENTERUI2 landed 09/11: xfail removed
GUTTER = 16


def _radius(p, selector, index=0):
    value = css(p, selector, "border-top-left-radius", index)
    return float(value.replace("px", "") or 0)


def _framed(p, selector, index=0):
    """P1 frame: a rounded card inset 16 px from both edges of the 390 px screen, on a page colour of its own."""
    box = rect(p, selector, index)
    assert abs(box["left"] - GUTTER) <= 1 and abs(box["right"] - (390 - GUTTER)) <= 1, (selector, box)
    assert _radius(p, selector, index) >= 14, (selector, "B cards are rounded (mock b/group.css: 20px)")
    card = css(p, selector, "background-color", index)
    assert card not in ("", "rgba(0, 0, 0, 0)"), (selector, "the card has its own surface")
    assert page_bg(p) not in ("", card), "P1: light grey page behind the cards, not the card colour"


def _no_mock_data(p, scope, fit_texts):
    body = text_of(p, scope)
    for word in MOCK_ONLY:
        assert word not in body, f"P5: mock-only data {word!r} on the screen"
    for hit in FIT.findall(body):
        assert any(hit.replace(" ", "") in t.replace(" ", "") for t in fit_texts), f"P5: score {hit!r} not from the API"


# ---------------------------------------------------------------- hub /v2/me (P1, P2)

def test_p2_hub_rows_are_the_api_rows_in_one_b_card_and_open_their_page(app, rw, phone):
    s = booked(app, rw)
    api = me_ok(app)
    kinds = [r["kind"] for r in api["rows"]]
    assert kinds == [k for k in ROW_ORDER if k in kinds], kinds          # API order (renter_hub.py:177-189)
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    nav = "[data-me-nav]"
    shown = p.page.eval_on_selector_all(nav + " [data-me-row]", "els => els.map(e => [e.getAttribute('data-me-row'), e.getAttribute('data-go')])")
    assert [k for k, _ in shown] == kinds, ("P2: the hub rows are exactly the API rows, in order", shown)
    assert [g for _, g in shown] == [r["path"] for r in api["rows"]]
    assert p.count("[data-me-row]") == len(kinds), "P2: no other row on the hub (Who has your number lives in Privacy)"
    for kind in kinds:
        assert p.count(f"{nav} [data-me-row='{kind}'] [data-row-icon] svg") == 1, f"{kind}: B row icon"
    _framed(p, nav)
    icon_bg = css(p, f"{nav} [data-row-icon]", "background-color")
    assert icon_bg in accent_backgrounds(p), ("P1: icon tile uses an accent token", icon_bg)
    p.tap(f"{nav} [data-me-row='offers']")                                 # 1 tap from the hub
    p.wait("[data-offers-page]")
    assert "/offers/" + s.rid in p.page.url.replace("%3A", ":")


def test_p2_hub_today_is_the_main_question_with_no_bar_and_no_back(app, rw, phone):
    booked(app, rw)
    api = me_ok(app)
    assert 1 <= len(api["today"]) <= 3, api["today"]                      # control: Today has rows
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    today = "[data-today]"
    assert p.count(f"{today} [data-today-row]") == len(api["today"]) == p.count("[data-today-row]")
    assert p.page.get_attribute(today, "data-q") == "main", "Today answers the hub question (screens.json s6)"
    assert rect(p, today)["bottom"] <= 844, "P2: Today fits the first 390x844 frame"
    _framed(p, today)
    assert back_visible(p) is False, "CLAUDE.md A3: Back is hidden on the hub"
    assert p.count(BAR) == 0, "CLAUDE.md A3: the hub has no bottom bar"


@pytest.mark.parametrize("state", ["loading", "empty", "error", "expired"])
def test_b13_hub_four_states_in_b_frame(app, rw, phone, state):
    hooks = {"loading": lambda r: "/api/renter/me" in r.request.url,               # held: never answered
             "error": lambda r: ("/api/renter/me" in r.request.url and (r.abort() or True))}
    kw = {}
    if state in ("loading", "error", "expired"):
        rw.scene()
    if state in hooks:
        kw["hook"] = hooks[state]
    if state == "expired":
        kw["token"] = "000000:not-the-renter-bot"
    p = phone(**kw)
    go(p, "/v2/me", ME_STATE.format(state))
    page = ME_STATE.format(state)
    if state == "loading":
        assert p.count(page + " [data-skeleton]") >= 2, "mock s6 loading: skeleton blocks"
        return
    block = page + " [data-state-block]"
    assert p.count(block) == 1
    assert p.count(block + " svg") >= 1, "mock B state: icon tile"
    assert p.text(block + " h2").strip(), "mock B state: a title"
    assert p.count(block + " [data-q='main']") + p.count(block + "[data-q='main']") == 1
    want = {"empty": "[data-open-bot]", "error": "[data-retry]", "expired": "[data-open-bot]"}[state]
    assert p.visible(block + " " + want), want
    if state == "empty":                       # RUIFIX12 M3 (Khanh popup 11/11): no My request row, Privacy stays
        kinds = p.page.eval_on_selector_all("[data-me-row]", "els => els.map(e => e.getAttribute('data-me-row'))")
        assert kinds == ["privacy"], ("B13 empty: only Privacy; the block's own button opens the bot", kinds)
    assert p.count(BAR) == 0


@pytest.mark.parametrize("with_today", [True, False])
def test_p2_hub_has_exactly_one_main_answer_with_and_without_today(app, rw, phone, with_today):
    """Spec section 5: data-q="main" on [data-today] when Today has rows, otherwise on [data-me-nav]; never two."""
    from compare_harness import SON_TRA
    if with_today:
        booked(app, rw)
    else:
        rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    api = me_ok(app)
    assert bool(api["today"]) is with_today, ("control: Today rows", api["today"])
    p = phone()
    go(p, "/v2/me", ME_STATE.format("ready"))
    assert p.count("[data-me-page] [data-q='main']") == 1, "one main answer on the hub"
    owner = "[data-today][data-q='main']" if with_today else "[data-me-nav][data-q='main']"
    assert p.count(owner) == 1, ("spec section 5: the main answer sits on", owner)


# ---------------------------------------------------------------- Offers /v2/offers/<rid> (P1, P3, P5)

def test_p3_offer_cards_follow_b_and_keep_every_home(app, rw, phone):
    rid, _, _ = rw.scene()
    page = page_of(app, rid)
    homes = [h for h in page["homes"] if not h["skipped"]]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    order = p.page.eval_on_selector_all("[data-view='list'] [data-offer-card]", "els => els.map(e => e.getAttribute('data-offer-card'))")
    assert order == [h["key"] for h in homes], "P3: one card per home, server order kept (best fit first)"
    accents = accent_backgrounds(p)
    for i, home in enumerate(homes):
        card = f"[data-offer-card='{home['key']}']"
        assert p.count(f"{card} [data-home='{home['key']}']") == 1, "the card still opens the home"
        assert p.count(f"{card} img, {card} [data-photo-empty]") >= 1, "P1: photo inside the card"
        photo = rect(p, f"{card} img, {card} [data-photo-empty]")
        box = rect(p, card)
        assert box["left"] <= photo["left"] and photo["right"] <= box["right"], "P1: the photo sits inside the card"
        assert home["price_text"] in p.text(f"{card} [data-price]"), "price strip shows the API price"
        if not home["gone"]:                   # spec section 4: a gone card may use the muted surface
            assert css(p, f"{card} [data-price]", "background-color") in accents, "P1: price strip in an accent colour"
        assert "Space Grotesk" in css(p, f"{card} [data-price]", "font-family"), "A15: prices in Space Grotesk"
        if home["selectable"]:
            row = f"{card} [data-offer-actions]"
            assert p.count(f"{row} [data-select-home='{home['key']}']") == 1, "P3: Shortlist under the home (06/11)"
            assert p.count(f"{row} [data-skip-home='{home['key']}']") == 1, "P3: Skip under the home (06/11)"
        _framed(p, card)
    _no_mock_data(p, "[data-offers-page]", [h["fit_text"] for h in page["homes"]])


def test_p3_first_card_answers_the_main_question_in_the_first_frame(app, rw, phone):
    rid, _, _ = rw.scene()
    first = page_of(app, rid)["homes"][0]["key"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    main = "[data-offers-page] [data-q='main']"
    assert p.count(main) == 1
    assert p.page.get_attribute(main, "data-offer-card") == first, "the best home is the main answer"
    limit = bar_top(p)
    assert rect(p, f"{main} [data-price]")["bottom"] <= limit
    assert rect(p, f"{main} [data-offer-actions]")["bottom"] <= limit, "price and Shortlist/Skip without scrolling"
    p.tap(f"{main} [data-select-home='{first}']")
    p.wait(MAIN)
    assert len(p.visible(BAR)) == 1 and len(p.visible(BAR_BTN)) <= 2, "A3: one bar, at most 2 buttons"


def test_p3_shortlist_and_skip_in_the_card_row_keep_main_behaviour(app, rw, phone):
    rid, _, _ = rw.scene()
    homes = page_of(app, rid)["homes"]
    keep, drop = homes[0]["key"], homes[-1]["key"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tap(f"[data-offer-card='{keep}'] [data-offer-actions] [data-select-home='{keep}']")
    p.wait(f"[data-offer-card='{keep}'] [data-select-home='{keep}'][aria-pressed='true']")
    want = page_of(app, rid)["texts"]["btn_schedule_n"].replace("{n}", "1")
    assert p.text(MAIN).strip() == want, ("pages-offers.js:345 btn_schedule_n with n = 1", p.text(MAIN), want)
    p.tap(f"[data-offer-card='{drop}'] [data-offer-actions] [data-skip-home='{drop}']")
    p.wait(f"[data-offer-card='{drop}']", state="detached")
    assert [h for h in page_of(app, rid)["homes"] if h["key"] == drop][0]["skipped"] is True, "saved on the server"
    p.wait("[data-undo]")


@pytest.mark.parametrize("state", ["loading", "network", "session", "empty", "missing"])
def test_b13_offers_states_in_b_frame(app, rw, phone, state):
    from rui2_harness import BROKER_TOKEN
    if state == "empty":
        rid = rw.request({"areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}], "district": "Sơn Trà"})
    elif state == "missing":
        rw.scene()
        rid = "rq_not_a_request_404"
        assert app.call("GET", "/api/renter/offers/" + rid, uid=RENTER_TG)[0] == 404, "control: unknown request = 404"
    else:
        rid, _, _ = rw.scene()
    kw = {}
    if state == "loading":                     # held: the offers answer never comes
        kw["hook"] = lambda r: "/api/renter/offers/" in r.request.url and "/home/" not in r.request.url
    if state == "network":
        kw["hook"] = lambda r: "/api/renter/offers/" in r.request.url and (r.abort() or True)
    if state == "session":
        kw["token"] = BROKER_TOKEN
    p = phone(**kw)
    p.open(rid, wait=False)
    if state == "loading":
        p.wait("[data-offers-state='loading']", state="attached")
        assert p.count("[data-offers-state='loading'] [data-skeleton]") >= 2, "B13 loading: skeleton blocks"
        assert p.visible(BAR_BTN) == [], "no bottom button while loading"
        return
    # spec section 6: a 404 request is drawn as the empty state (state name missing or empty, no retry)
    names = ("missing", "empty") if state == "missing" else (state,)
    block = ", ".join(f"[data-offers-state='{n}'] [data-state-block]" for n in names)
    p.wait(block)
    if state in ("empty", "missing"):
        assert p.count("[data-retry]") == 0, "spec section 6: empty and 404 have no retry"
    assert p.count(block + " svg") >= 1 and p.text(block + " h2").strip(), "mock B state: icon + title"
    if state == "network":
        assert p.visible(block + " [data-retry]")
    if state == "session":
        assert p.count("[data-retry]") == 0 and p.visible(block + " [data-open-bot]"), "mock s7 expired: Open the bot"
    assert p.main_button() is None


# ---------------------------------------------------------------- detail /v2/offers/<rid>/home/<key> (P1, P4, P5)

def _detail(app, rw, phone, **extra):
    from rui2_harness import L, prod
    code = sorted(prod("listings.listing_codes").codes("amenities"))[0]
    rid, _, lid = rw.one_home_request(L, building_name="Monarchy", amenities=[code], area_m2=68, bedrooms=2,
                                      bathrooms=3, floor_number=37, furnishing="full", pet_policy="allowed",
                                      deposit_months=1, **extra)
    key = page_of(app, rid)["homes"][0]["key"]
    home = home_detail(app, rid, key)
    p = phone()
    p.open(rid, tail="/home/" + key, wait=False)
    p.wait("[data-home-page]")
    return p, home


def test_p4_detail_price_is_the_main_answer_in_the_first_frame(app, rw, phone):
    p, home = _detail(app, rw, phone)
    assert len(home["photos"]) >= 1 and home["price_text"], "control: the server sends photos and a price"
    main = "[data-home-page] [data-q='main']"
    assert p.count(main) == 1
    assert p.count(f"{main} [data-gallery] img") == len(home["photos"]) >= 1, "every photo in the gallery card"
    _framed(p, f"{main} [data-gallery]")
    assert home["price_text"] in p.text(f"{main} [data-price]")
    assert "Space Grotesk" in css(p, f"{main} [data-price]", "font-family")
    assert css(p, f"{main} [data-price]", "background-color") in accent_backgrounds(p), "P1 price strip"
    assert rect(p, f"{main} [data-price]")["bottom"] <= bar_top(p), "P4: price above the bottom bar, no scroll"
    assert len(p.visible(BAR)) <= 1 and len(p.visible(BAR_BTN)) <= 2, "A3: at most one bar of 2 buttons"
    assert back_visible(p) is True


def test_p4_detail_spec_grid_chips_and_every_main_fact(app, rw, phone):
    p, home = _detail(app, rw, phone)
    assert home["amenities"] and home["floor_text"] == "37", "control: amenity and floor reach the API"
    specs = "[data-home-page] [data-specs] [data-spec]"
    # P7b (owner 08/11, replaces the 8-cell grid of mock s7b): exactly 4 main cells bedrooms, bathrooms, area, floor;
    # every other fact (furnishing, pets, deposit, direction...) stays on the page in the details, checked below.
    assert p.count(specs) == 4, "P7b: the spec grid holds the 4 main cells only"
    for i in range(p.count(specs)):
        assert p.page.locator(specs).nth(i).locator("svg").count() == 1, "each spec has its icon"
    tiles = p.page.eval_on_selector_all(specs, "els => els.map(e => e.innerText.replace(/\\s+/g, ' ').trim())")

    def in_tile(number):                       # a whole number inside one tile (37 is not 3 + 7, 3 is not 13)
        return any(re.search(r"(?<![\d.,])" + str(number) + r"(?![\d.,])", t) for t in tiles)
    assert any(home["floor_text"] in t for t in tiles), ("floor 37 sits in a spec tile", tiles)
    assert in_tile(68), ("area 68 m2 sits in a spec tile", home["area_text"], tiles)
    # P7b order: bedrooms (2), bathrooms (3), area (68), floor (37), one value per cell
    for number, i in ((2, 0), (3, 1), (68, 2), (37, 3)):
        assert re.search(r"(?<![\d.,])" + str(number) + r"(?![\d.,])", tiles[i]), ("P7b cell order", number, i, tiles)
    grid = " ".join(tiles)
    for field in ("furnishing_text", "pet_text", "deposit_text", "direction_text"):
        value = home.get(field)
        if value and value != "—":
            assert value not in grid, ("P7b: left the grid for the details", field, value)
    chips = p.page.eval_on_selector_all("[data-home-page] [data-chip]", "els => els.map(e => e.innerText.trim())")
    for label in home["amenities"]:
        assert label in chips, ("amenity as a chip", label, chips)
    body = text_of(p, "[data-home-page]")
    # pages-offers.js:372-383 (main): every fact the server sends stays on the page.
    for field in ("title", "price_text", "area_label", "deposit_text", "furnishing_text",
                  "pet_text", "available_text", "fit_text", "direction_text", "fee_text",
                  "electric_text", "water_text", "fit_reason_text"):
        value = home.get(field)
        if value and value != "—":
            assert str(value) in body, (field, value)
    _no_mock_data(p, "[data-home-page]", [home["fit_text"]])


def test_p4_detail_contact_card_says_contact_is_hidden_and_has_no_link(app, rw, phone):
    p, home = _detail(app, rw, phone)
    card = "[data-home-page] [data-contact]"
    assert p.count(card) == 1
    assert home["contact_note"] in p.text(card), "renter_offers.py:691 offer_contact_hidden"
    assert p.count(card + " svg, " + card + " [data-avatar]") >= 1, "mock s7b contact card has an avatar or icon"
    assert p.count("a[href^='tel:'], a[href*='zalo'], a[href*='t.me']") == 0, "no contact before CB3 releases it"


@pytest.mark.parametrize("state", ["loading", "network", "session", "missing"])
def test_b13_detail_states_in_b_frame(app, rw, phone, state):
    from rui2_harness import BROKER_TOKEN
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][0]["key"]
    kw = {}
    if state == "loading":                     # held: the home answer never comes
        kw["hook"] = lambda r: "/home/" in r.request.url and "/api/" in r.request.url
    if state == "network":
        kw["hook"] = lambda r: "/home/" in r.request.url and "/api/" in r.request.url and (r.abort() or True)
    if state == "session":
        kw["token"] = BROKER_TOKEN
    p = phone(**kw)
    p.open(rid, tail="/home/" + (key if state != "missing" else "hx_not_a_home"), wait=False)
    if state == "loading":
        p.wait("[data-offers-state='loading']", state="attached")
        assert p.count("[data-offers-state='loading'] [data-skeleton]") >= 2, "B13 loading: skeleton blocks"
        assert p.visible(BAR_BTN) == [], "no bottom button while loading"
        return
    block = f"[data-offers-state='{state}'] [data-state-block]"
    p.wait(block)
    assert p.count(block + " svg") >= 1 and p.text(block + " h2").strip(), "mock s7b state: icon + title"
    if state == "network":
        assert p.visible(block + " [data-retry]")
    if state == "session":
        assert p.count("[data-retry]") == 0 and p.visible(block + " [data-open-bot]")
    assert p.visible(BAR_BTN) == [], "spec item 8: no Choose button on a state screen"


# ---------------------------------------------------------------- files (P1, A1, A15)

def test_p1_index_links_shared_renter_css_after_tokens_and_no_hex_in_lane_files():
    index = (V2 / "index.html").read_text(encoding="utf-8")
    tokens, renter = index.find("/static/v2/tokens.css"), index.find("/static/v2/renter.css")
    assert tokens >= 0 and renter > tokens, "renter.css (RENTERUI1 shared frame) is linked after tokens.css"
    for name in ("renter.css", "me.css", "offers.css", "pages-me.js", "pages-offers.js"):
        text = (V2 / name).read_text(encoding="utf-8")
        assert HEX.findall(text) == [] and FUNC.findall(text) == [], (name, "colours only via tokens.css")
