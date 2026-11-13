"""RENTERUI3 - the renter Compare view on mock B (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_renterui3.md. Mock: UI/mock-renter-2026-11-08/c/s8-compare-B.html (owner chose direction B 08/11), made
flat by P7 (_spec_renterui2.md 8c: no shadow, flat cards, no card inside a card). Owner 09/11: the view keeps ONE
bottom button "Book viewings for N homes" (main's btn_schedule_n) - mock's Shortlist/Contact pair is not built.

Meaning, not markup (G10): the DOM contract of spec section 5 (data-compare-col=<key>, data-row=<kind>,
data-row-label, data-row-value, data-best, data-price, data-glance), the API answer (GET /api/renter/offers/<rid>)
as the only source of values, computed styles and boxes in headless Chromium at 390x844.
Every test here is red today (strict xfail "RENTERUI3") with an AssertionError; guards live in test_renterui3_guards.py.
"""
import re

import pytest

from rui3_harness import (BAR, BAR_BTN, BEST_OF, COMPARE, LABEL_KEY, MOCK_ONLY, ROWS, accent_backgrounds, active,
                          cols, fill, open_compare, page_bg, page_of, prod, row_value, text_of, token)
from rui3_harness import app, phone, rw  # noqa: F401  (fixtures)

XFAIL = pytest.mark.xfail(strict=True, reason="RENTERUI3")
SCHEMES = ("light", "dark")
FRAME = 844


def _say(key, lang):
    """renter_text.get, a missing key is a red assertion (G1), not a KeyError."""
    try:
        return prod("renter.renter_text").get(key, lang)
    except KeyError:
        raise AssertionError(f"renter_text has no {key} ({lang})") from None


def _by_key(page):
    return {h["key"]: h for h in page["homes"]}


def _expected_rows(page):
    return list(ROWS) + (["negotiate"] if page["texts"].get("offer_row_negotiate") else [])


# ---------------------------------------------------------------- C1 one flat column card per home

@pytest.mark.parametrize("scheme", SCHEMES)
def test_c1_each_home_is_one_column_card_with_photo_price_strip_title_broker_and_area(app, rw, phone, scheme):
    """Mock B .b-card: photo inside the card, accent price strip, title, broker name, area - in API order."""
    rid, page, p = open_compare(app, rw, phone, scheme)
    homes = active(page)
    got = cols(p)
    assert [c["key"] for c in got] == [h["key"] for h in homes], "one column per active home, keyed, in API order"
    surface, bg = token(p, "--c-surface"), page_bg(p)
    accents = accent_backgrounds(p)
    for col, home in zip(got, homes):
        assert col["bg"] == surface and col["bg"] != bg, ("a flat card: surface colour on the page colour", col["bg"], bg)
        assert col["radius"] >= 8, ("rounded card", col["radius"])
        assert col["photo"] and col["photo"]["height"] >= 80, ("photo (or no-photo block) inside the card", col["photo"])
        assert col["price"], "price strip [data-price] in the card"
        assert home["price_text"] in col["price"]["text"], (col["price"]["text"], home["price_text"])
        assert col["price"]["bg"] in accents, ("price strip in an accent / primary token colour", col["price"]["bg"])
        assert "Space Grotesk" in col["price"]["font"], col["price"]["font"]
        assert col["photo"]["bottom"] <= col["price"]["box"]["top"] + 1, "the price strip sits under the photo"
        for part in (home["title"], home["broker_name"], home["area_label"]):
            assert part in col["text"], ("title, broker and area are in the card head", part)


def test_c1_columns_scroll_sideways_in_their_own_box_and_the_next_one_peeks(app, rw, phone):
    """Mock B .b-scroll: 16 px gutter, cards side by side on one line, the second card cut by the screen edge."""
    rid, page, p = open_compare(app, rw, phone)
    got = cols(p)
    assert len(got) == 5
    assert len({round(c["box"]["top"]) for c in got}) == 1, "every card on one line"
    assert 12 <= got[0]["box"]["left"] <= 20, ("first card starts at the 16 px gutter", got[0]["box"])
    assert all(150 <= c["box"]["width"] <= 200 for c in got), [c["box"]["width"] for c in got]
    assert got[1]["box"]["left"] < 390 < got[1]["box"]["right"], "the second card peeks: the renter sees there is more"
    scroll = p.page.locator("[data-compare-scroll]").first
    assert scroll.evaluate("el => el.scrollWidth > el.clientWidth"), "the cards scroll inside their own box"
    assert "x" in scroll.evaluate("el => getComputedStyle(el).scrollSnapType"), "cards snap like the mock"
    assert p.page_width() <= 390, "the page itself never scrolls sideways"


# ---------------------------------------------------------------- C2 rows inside every card

def test_c2_every_card_has_the_rows_in_order_each_with_its_own_label_and_the_api_value(app, rw, phone):
    """B shows a label on every value (no pinned label column); broker and area moved to the card head."""
    rid, page, p = open_compare(app, rw, phone)
    texts, homes = page["texts"], _by_key(page)
    kinds = _expected_rows(page)
    for col in cols(p):
        assert col["key"] in homes, ("each column is keyed by its home (data-compare-col=<key>)", col["key"])
        home = homes[col["key"]]
        assert [r["kind"] for r in col["rows"]] == kinds, ("rows and their order", col["key"], [r["kind"] for r in col["rows"]])
        for r in col["rows"]:
            assert r["label"] == texts[LABEL_KEY[r["kind"]]], ("label from the API texts", r)
            want = row_value(home, r["kind"])
            for part in want.split(" · ") if r["kind"] == "fit" else [want]:
                assert r["value"] and part in r["value"], ("value from the API", r["kind"], part, r["value"])
            assert r["svg"] >= 1, ("each row has its icon (mock .b-ic)", r)


def test_c2_the_negotiate_row_shows_only_when_the_api_sends_it(app, rw, phone):
    """Main keeps the cheaper row out when no home has cheaper_by_vnd (renter_offers._page_texts); B does the same."""
    rid, page, p = open_compare(app, rw, phone)
    assert not page["texts"].get("offer_row_negotiate"), "control: sample D has no cheaper home"
    got = cols(p)
    assert got and all(r["kind"] != "negotiate" for c in got for r in c["rows"])
    assert all(len(c["rows"]) == len(ROWS) for c in got), "every card carries the same rows"


# ---------------------------------------------------------------- C3 best marks only where the server said

@pytest.mark.parametrize("scheme", SCHEMES)
def test_c3_best_rows_follow_the_api_and_are_tinted_with_a_tick(app, rw, phone, scheme):
    rid, page, p = open_compare(app, rw, phone, scheme)
    best = page["best"]
    assert best["price"] and best["fit"] and best["area"], ("control: sample D has a best price, fit and size", best)
    good = token(p, "--st-open-bg")
    marked = 0
    for col in cols(p):
        for r in col["rows"]:
            should = r["kind"] in BEST_OF and col["key"] in best[BEST_OF[r["kind"]]]
            assert r["best"] == should, ("[data-best] on the row exactly where the API said (owner Q-A open)", col["key"], r["kind"])
            assert r["inner_best"] == 0, "the mark sits on the row itself"
            if should:
                marked += 1
                assert r["bg"] == good, ("best row tinted with the 'open' status colour", r["bg"], good)
                assert r["svg"] >= 2, "row icon plus the tick"
            else:
                assert r["bg"] != good, "only best rows are tinted"
    assert marked == sum(len(v) for v in best.values())
    assert p.count(f"{COMPARE} [data-glance] [data-best]") == 0, "the glance tiles are not best marks"


# ---------------------------------------------------------------- C4 the main question in the first frame

def test_c4_glance_says_the_cheapest_and_the_best_fit_from_the_api(app, rw, phone):
    """Mock B .glance: 'Cheapest' and 'Best fit' tiles; values = the first key of API best.price / best.fit."""
    rid, page, p = open_compare(app, rw, phone)
    homes, texts = _by_key(page), page["texts"]
    mains = p.page.locator(f"{COMPARE} [data-q='main']")
    assert mains.count() == 1, "exactly one main answer in the compare view"
    assert mains.first.evaluate("el => el.matches('[data-glance]')"), "the glance block is the main answer"
    assert texts.get("offer_glance_cheapest") and texts.get("offer_glance_best_fit"), "glance labels come with the API texts"
    cheap, fit = homes[page["best"]["price"][0]], homes[page["best"]["fit"][0]]
    tile = text_of(p, f"{COMPARE} [data-glance-item='price']")
    assert texts["offer_glance_cheapest"] in tile and cheap["price_text"] in tile and cheap["title"] in tile, tile
    tile = text_of(p, f"{COMPARE} [data-glance-item='fit']")
    assert texts["offer_glance_best_fit"] in tile and fit["fit_text"] in tile and fit["title"] in tile, tile


def test_c4_on_a_price_tie_the_cheapest_tile_names_the_first_home_of_the_api_list(app, rw, phone):
    """Spec 3.4: the 'Cheapest' tile = price_text and title of the FIRST key of best.price. Home e is set to the price
    of b (10.5M), so the API lists two cheapest homes with different titles; the tile names the first one only."""
    def tie(w, ids):
        w.set_parsed(ids["e"], price_vnd=10_500_000)
    rid, page, p = open_compare(app, rw, phone, before=tie)
    homes = _by_key(page)
    cheapest = page["best"]["price"]
    assert len(cheapest) == 2, ("control: the API lists both homes at the lowest price", cheapest)
    first, other = homes[cheapest[0]], homes[cheapest[-1]]
    assert first["title"] != other["title"] and first["title"] not in other["title"] and \
        other["title"] not in first["title"], ("control: the two titles tell the homes apart", first["title"], other["title"])
    tile = text_of(p, f"{COMPARE} [data-glance-item='price']")
    assert first["price_text"] in tile and first["title"] in tile, ("the tile names the first cheapest home", tile)
    assert other["title"] not in tile, ("the tile does not name the second cheapest home", other["title"], tile)


def test_c4_glance_and_the_first_price_are_in_the_first_frame_above_the_bar(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone)
    first = active(page)[0]["key"]
    p.tap(f"[data-compare-col='{first}'] [data-select-home='{first}']")
    assert p.visible(BAR), "control: one ticked home shows the bottom bar"
    bar = p.page.locator(BAR).first.evaluate("el => el.getBoundingClientRect().top")
    glance = p.page.locator(f"{COMPARE} [data-glance]").first.evaluate("el => el.getBoundingClientRect().bottom")
    price = p.page.locator(f"[data-compare-col='{first}'] [data-price]").first.evaluate("el => el.getBoundingClientRect().bottom")
    assert glance <= min(bar, FRAME), ("glance inside the first frame above the bar", glance, bar)
    assert price <= min(bar, FRAME), ("the first card's price inside the first frame above the bar", price, bar)


def test_c4_glance_labels_exist_in_five_languages():
    rt = prod("renter.renter_text")
    assert _say("offer_glance_cheapest", "en") == "Cheapest" and _say("offer_glance_best_fit", "en") == "Best fit"
    assert _say("offer_glance_cheapest", "vi") == "Rẻ nhất" and _say("offer_glance_best_fit", "vi") == "Hợp nhất"
    for key in ("offer_glance_cheapest", "offer_glance_best_fit"):
        values = {lang: _say(key, lang) for lang in ("en", "vi", "ru", "zh", "ko")}
        assert all(v and v != key for v in values.values()), values
        assert len(set(values.values())) == 5, ("each language has its own words", values)
        assert key in rt.OFFER_KINDS, "sent to the page with the other offer texts"


def test_c4_a_russian_compare_shows_russian_labels_and_no_vietnamese(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone, lang="ru")
    body = text_of(p, COMPARE)
    assert _say("offer_glance_cheapest", "ru") in body and _say("offer_row_price", "ru") in body
    for key in ("offer_glance_cheapest", "offer_glance_best_fit", "offer_row_price", "offer_row_deposit"):
        assert _say(key, "vi") not in body, key


# ---------------------------------------------------------------- C5 pick on the photo, one bottom button

def test_c5_the_pick_sits_on_the_photo_and_ticks_into_book_n(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone)
    texts = page["texts"]
    got = cols(p)
    for col in got:
        pk, ph = col["pick"], col["photo"]
        assert pk and pk["key"] == col["key"], ("every selectable home has its pick", col["key"])
        assert ph["left"] <= pk["box"]["left"] and pk["box"]["right"] <= ph["right"] + 0.5 and \
            ph["top"] <= pk["box"]["top"] and pk["box"]["bottom"] <= ph["bottom"] + 0.5, ("pick on the photo", pk, ph)
        assert pk["box"]["width"] >= 28 and pk["box"]["height"] >= 28, ("tap target", pk["box"])
    a, b = got[0]["key"], got[2]["key"]
    for n, key in enumerate((a, b), start=1):
        p.tap(f"[data-compare-col='{key}'] [data-select-home='{key}']")
        assert p.page.locator(f"[data-compare-col='{key}'] [data-select-home]").get_attribute("aria-pressed") == "true"
        shown = p.visible(BAR_BTN)
        assert len(shown) == 1, "one bottom button"
        assert p.page.locator(BAR_BTN).nth(shown[0]).inner_text().strip() == fill(texts["btn_schedule_n"], n=n)


def test_c5_a_gone_home_keeps_its_card_with_its_status_and_no_pick(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone, before=lambda w, ids: w.set_status(ids["e"], "rented"))
    gone = [h for h in active(page) if h["gone"]]
    assert len(gone) == 1, "control: one home was rented after it was offered"
    col = [c for c in cols(p) if c["key"] == gone[0]["key"]]
    assert col, "the gone home keeps its card (31/10: shown faded with its label)"
    assert col[0]["status"] and gone[0]["status_text"].strip() in col[0]["status"], col[0]["status"]
    assert col[0]["pick"] is None, "a gone home cannot be picked"
    assert not any(r["best"] for r in col[0]["rows"])


def test_c5_tapping_a_card_head_opens_the_home_sheet(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone)
    home = active(page)[1]
    p.tap(f"[data-compare-col='{home['key']}'] [data-home='{home['key']}']")
    p.wait("[data-home-sheet]")
    assert home["price_text"] in text_of(p, "[data-home-sheet]")
    assert p.page.locator(f"[data-compare-col='{home['key']}'] [data-select-home]").get_attribute("aria-pressed") == "false", \
        "opening the sheet does not tick the home"


def test_c5_tapping_the_pick_only_ticks_the_home_and_opens_no_sheet(app, rw, phone):
    """Spec 2: the tap target [data-home] is the photo/title area, NOT the pick. One [data-home] per card; the pick
    ticks the home and leaves the sheet closed. Control at the end: the card head does open the sheet."""
    rid, page, p = open_compare(app, rw, phone)
    home = active(page)[1]
    col = f"[data-compare-col='{home['key']}']"
    assert p.count(f"{col} [data-home]") == 1, "one sheet tap target per card"
    assert p.count(f"{col} [data-select-home][data-home]") == 0, "the pick is not a sheet tap target"
    p.tap(f"{col} [data-select-home='{home['key']}']")
    assert p.page.locator(f"{col} [data-select-home]").get_attribute("aria-pressed") == "true", "the pick ticks the home"
    p.page.wait_for_timeout(400)
    assert p.count("[data-home-sheet]") == 0, "tapping the pick opens no home sheet"
    p.tap(f"{col} [data-home='{home['key']}']")
    p.wait("[data-home-sheet]")
    assert home["price_text"] in text_of(p, "[data-home-sheet]"), "control: the card head opens the sheet"


# ---------------------------------------------------------------- C6 flat (P7)

NEST_JS = """() => {
  const view = document.querySelector("[data-view='compare']");
  const clear = c => !c || c === 'transparent' || /^rgba\\(.*,\\s*0\\)$/.test(c);
  const name = el => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '');
  const shown = el => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 1 && r.height >= 1; };
  const filled = el => { const cs = getComputedStyle(el);
    return !clear(cs.backgroundColor) && Math.max(parseFloat(cs.borderTopLeftRadius) || 0, parseFloat(cs.borderBottomRightRadius) || 0) >= 4; };
  const free = 'img, picture, button, a, input, label, svg, [data-price], [data-best], [data-photo-empty]';
  const exempt = el => { if (el.matches(free) || el.closest(free)) return true;
    const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    if (r.width <= 56 && r.height <= 56) return true;
    if (r.height <= 36 && (parseFloat(cs.borderTopLeftRadius) || 0) >= r.height / 2 - 2) return true;
    return false; };
  const box = el => shown(el) && filled(el) && !exempt(el);
  const all = [...view.querySelectorAll('*')].filter(box);
  const cardOf = el => { let q = el.parentElement; while (q && q !== view) { if (box(q)) return q; q = q.parentElement; } return null; };
  return {nested: all.filter(cardOf).map(el => name(el) + ' in ' + name(cardOf(el))),
          cols: [...view.querySelectorAll('[data-compare-col]')].filter(box).length};
}"""


@pytest.mark.parametrize("scheme", SCHEMES)
def test_c6_compare_is_flat_cards_without_shadow_or_card_in_card(app, rw, phone, scheme):
    rid, page, p = open_compare(app, rw, phone, scheme)
    shadows = p.page.evaluate("""() => [...document.querySelectorAll('*')].flatMap(el => [null, '::before', '::after']
        .map(ps => getComputedStyle(el, ps).boxShadow).filter(v => v && v !== 'none'))""")
    assert shadows == [], ("P7.1: nothing casts a shadow", shadows[:6])
    got = p.page.evaluate(NEST_JS)
    assert got["cols"] == len(active(page)), ("each column is a card of its own", got)
    assert got["nested"] == [], ("P7.2: no card inside a card (price strip, best rows, photo, pick are allowed)", got["nested"][:8])


# ---------------------------------------------------------------- C7 no mock-only words, no pinned label column

def test_c7_no_scroll_hint_line_and_the_legend_under_the_cards(app, rw, phone):
    """Spec 4: the peeking card replaces main's 'swipe sideways' line; the best legend stays, under the cards."""
    rid, page, p = open_compare(app, rw, phone)
    body = text_of(p, COMPARE)
    assert page["texts"]["offer_scroll_hint"] not in body
    legend = p.page.get_by_text(page["texts"]["offer_legend_best"], exact=False)
    assert legend.count() >= 1, "the best legend stays"
    top = legend.first.evaluate("el => el.getBoundingClientRect().top")
    last = cols(p)[-1]["box"]["bottom"]
    assert top >= last - 1, ("legend under the cards", top, last)
    for word in MOCK_ONLY:
        assert word not in body, word


# ---------------------------------------------------------------- Q-B fewer than 2 homes (owner 09/11)

def _compare_texts(page):
    keys = ("offer_compare_empty_title", "offer_compare_empty_body", "offer_compare_back")
    missing = [k for k in keys if not page["texts"].get(k)]
    assert not missing, ("the Q-B texts come with the API texts", missing)
    return [page["texts"][k] for k in keys]


def _two_homes(rw):
    from compare_harness import L, SON_TRA
    ids = [rw.home(L, 11_000_000 + i * 500_000, building_name="Monarchy") for i in range(2)]
    rid = rw.request({"areas": SON_TRA, "district": "Sơn Trà"})
    rw.offer(L, rw.mr_of(rid), ids)
    return rid


def _empty_compare(p):
    view = p.page.locator(COMPARE)
    assert view.count() == 1, "the compare view is shown"
    block = p.page.locator(f"{COMPARE} [data-compare-empty]")
    assert block.count() == 1 and block.first.is_visible(), "the 'needs at least 2 homes' state"
    assert block.first.evaluate("el => el.matches('[data-q=\"main\"]') && !!el.querySelector('svg')"), \
        "the state block is the main answer, with its icon"
    assert p.count(f"{COMPARE} [data-compare-col]") == 0 and p.count(f"{COMPARE} [data-compare-table]") == 0, "no table"
    assert p.count(f"{COMPARE} [data-glance]") == 0, "no glance"
    assert p.visible(BAR_BTN) == [], "no bottom button 'Book viewings for 1 home' (owner Q-B)"
    return block.first.inner_text()


def test_qb_one_home_compare_says_it_needs_two_and_goes_back_to_the_list(app, rw, phone):
    rid, _, _ = rw.one_home_request(building_name="Monarchy")
    page = page_of(app, rid)
    title, body, back = _compare_texts(page)
    key = page["homes"][0]["key"]
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.tick(key)
    assert len(p.visible(BAR_BTN)) == 1, "control: in the list one pick shows Book 1"
    p.to_view("compare")
    p.wait(COMPARE)
    shown = _empty_compare(p)
    assert title in shown and body in shown and back in shown, shown
    p.tap(f"{COMPARE} [data-compare-back]")
    p.wait("[data-view='list']")
    assert p.page.locator(f"[data-view='list'] [data-select-home='{key}']").get_attribute("aria-pressed") == "true", \
        "going back keeps the pick"
    assert len(p.visible(BAR_BTN)) == 1, "the list's Book 1 is back"


def test_qb_skipping_down_to_one_home_shows_the_state_two_homes_show_the_cards(app, rw, phone):
    from rui3_harness import skip
    rid = _two_homes(rw)
    page = page_of(app, rid)
    _compare_texts(page)
    p = phone()
    p.open(rid)
    p.wait("[data-view='list']")
    p.to_view("compare")
    p.wait(COMPARE)
    assert len(cols(p)) == 2 and p.count(f"{COMPARE} [data-compare-empty]") == 0, "two homes: the cards"
    skip(app, rid, page["homes"][1]["key"])
    assert page_of(app, rid)["summary"]["shown"] == 1, "control: one home left after Skip"
    p.page.reload(wait_until="domcontentloaded")
    p.wait("[data-view='list']")
    p.to_view("compare")
    p.wait(COMPARE)
    _empty_compare(p)


def test_qb_texts_exist_in_five_languages():
    assert _say("offer_compare_empty_title", "en") == "Nothing to compare yet"
    assert _say("offer_compare_empty_title", "vi") == "Chưa có gì để so sánh"
    rt = prod("renter.renter_text")
    for key in ("offer_compare_empty_title", "offer_compare_empty_body", "offer_compare_back"):
        values = {lang: _say(key, lang) for lang in ("en", "vi", "ru", "zh", "ko")}
        assert all(v and v != key for v in values.values()), values
        assert len(set(values.values())) == 5, ("each language has its own words", values)
        assert key in rt.OFFER_KINDS, "sent to the page with the other offer texts"
    for lang in ("en", "vi", "ru", "zh", "ko"):
        assert "2" in _say("offer_compare_empty_body", lang), ("the body says at least 2 homes", lang)
