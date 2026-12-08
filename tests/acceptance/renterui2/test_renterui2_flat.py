"""RENTERUI2 P7 - flat /s/ and renter screens (Opus round 0, 08/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_renterui2.md section P7. Owner decision 08/11/2026 (images sflat compare-light/compare-dark approved):
  1. no shadow anywhere: no element has a computed box-shadow other than 'none', light and dark; flat cards
     (card surface differs from the page colour); the bottom bar has no shadow, only a thin line on top;
  2. one home on /s/: at most 4 cards (5 with the public map), no card inside a card, order
     (a) photo + price + title, broker card right under the price, (b) every detail in one card, (c) booking + report;
  3. the spec grid on /s/ is exactly bedrooms, bathrooms, area, floor (one row); furnishing and every other fact live
     in the details; spec cells have no frame, fill or shadow of their own.

Meaning, not markup (G10): computed styles and boxes in headless Chromium at 390x844, data attributes of the renterui1
DOM contract (data-gallery, data-q, data-specs, data-broker-card, data-form=book, data-report-open, data-actionbar,
data-page-state) and of the renterui2 contract (data-me-page, data-offers-page, data-home-page). A "card" is any
rendered element with a non-transparent background and rounded corners; the owner's exceptions are photos, avatars,
chips, buttons, inputs and icons, plus the accent price strip [data-q=main] that the approved images keep.

The /s/ worlds use the RENTERUI2 harness (real webapp server, temporary SQLite) because computed styles need a
browser; the static /s/ checks of tests/acceptance/renterui1 stay where they are.
"""
import re

import pytest

from rui2_harness import BAR, L, ME_STATE, RENTER_TG, booked, go, home_detail, page_of, prod
from rui2_harness import app, phone, rw  # noqa: F401  (fixtures)

XFAIL = lambda f: f  # RENTERUI2 landed 09/11: xfail removed
SCHEMES = ("light", "dark")
BROKER_PHONE = "0905111222"
FIRST_FRAME = 844

# ---------------------------------------------------------------- browser probes

SHADOWS_JS = """() => {
  const out = [];
  const name = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
    (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '');
  for (const el of document.querySelectorAll('*')) {
    for (const pseudo of [null, '::before', '::after']) {
      const v = getComputedStyle(el, pseudo).boxShadow;
      // SREDESIGN fbe29e86 (07/12, mau D): the photo strip marks the photo in view with a thin ring drawn as a
      // 0-offset 0-blur spread ("0 0 0 2px"); a ring casts nothing, so it is not a shadow.
      if (v && /^\S+(?:\([^)]*\))?\s+0px 0px 0px [\d.]+px$/.test(v.trim())) continue;
      if (v && v !== 'none') out.push((pseudo ? name(el) + pseudo : name(el)) + ' -> ' + v.slice(0, 80));
    }
  }
  return out;
}"""

# Cards of the one-home /s/ detail. scope = lowest common ancestor of the gallery, the booking form and the report button.
CARDS_JS = """() => {
  const need = ['[data-gallery]', '[data-form="book"]', '[data-report-open]'].map(s => document.querySelector(s));
  if (need.some(e => !e)) return {error: 'detail parts missing: ' + need.map(e => !!e).join(',')};
  let scope = need[0];
  while (scope && !need.every(e => scope.contains(e))) scope = scope.parentElement;
  const clear = c => !c || c === 'transparent' || /^rgba\\(.*,\\s*0\\)$/.test(c);
  const name = el => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\\s+/).join('.') : '');
  const shown = el => { const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
    return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width >= 1 && r.height >= 1; };
  const rounded = cs => Math.max(parseFloat(cs.borderTopLeftRadius) || 0, parseFloat(cs.borderBottomRightRadius) || 0) >= 4;
  const filled = el => { const cs = getComputedStyle(el); return !clear(cs.backgroundColor) && rounded(cs); };
  const exempt = el => {
    const free = 'img, picture, video, button, a, input, select, textarea, label, svg, [data-q="main"], [data-gallery]';
    if (el.matches(free) || el.closest(free)) return true;                              // photo, control, price strip
    const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    if (r.width <= 56 && r.height <= 56) return true;                                   // avatar, icon tile
    if (r.height <= 36 && (parseFloat(cs.borderTopLeftRadius) || 0) >= r.height / 2 - 2) return true;  // chip, pill
    const img = el.querySelector('img, [data-gallery]');                               // a frame around the photo
    if (img) { const q = img.getBoundingClientRect(); if (q.width * q.height >= 0.85 * r.width * r.height) return true; }
    return false;
  };
  const box = el => shown(el) && filled(el) && !exempt(el);
  const all = [scope, ...scope.querySelectorAll('*')].filter(box);
  const cardOf = el => { let p = el.parentElement; while (p) { if (box(p)) return p; p = p.parentElement; } return null; };
  const cards = all.filter(el => !cardOf(el));
  const nested = all.filter(el => cardOf(el) && !el.closest('[data-gallery]')).map(el => name(el) + ' in ' + name(cardOf(el)));
  const has = (c, s) => !!c.querySelector(s) || c.matches(s);
  const pageBg = (() => { let el = scope; while (el) { const c = getComputedStyle(el).backgroundColor;
    if (!clear(c)) return c; el = el.parentElement; } return getComputedStyle(document.body).backgroundColor; })();
  return {
    nested,
    pageBg,
    cards: cards.map(c => ({
      name: name(c), bg: getComputedStyle(c).backgroundColor,
      top: c.getBoundingClientRect().top, text: c.innerText.replace(/\\s+/g, ' ').trim().slice(0, 4000),
      gallery: has(c, '[data-gallery]'), price: has(c, '[data-q="main"]'), broker: has(c, '[data-broker-card]'),
      tel: has(c, 'a[href^="tel:"]'), book: has(c, '[data-form="book"]'), report: has(c, '[data-report-open]'),
      specs: has(c, '[data-specs]'), map: has(c, '[data-map-level]') })),
  };
}"""

# The same probe for the in-app home detail (P7b): scope [data-home-page], price strip [data-price], contact card
# [data-contact]; the gallery may be the head card itself, a gallery inside a card is a photo (allowed).
APP_CARDS_JS = (CARDS_JS
                .replace("""['[data-gallery]', '[data-form="book"]', '[data-report-open]']""", "['[data-home-page]']")
                .replace('[data-q="main"], [data-gallery]', '[data-price]')
                .replace("""price: has(c, '[data-q="main"]')""", "price: has(c, '[data-price]')")
                .replace("broker: has(c, '[data-broker-card]')", "broker: has(c, '[data-contact]')"))
assert APP_CARDS_JS.count("[data-home-page]") == 1 and "[data-contact]" in APP_CARDS_JS

SPECS_JS = """() => {
  const grid = document.querySelector('[data-gallery]') && [...document.querySelectorAll('[data-specs]')]
    .find(g => g.getBoundingClientRect().height > 0);
  if (!grid) return null;
  const clear = c => !c || c === 'transparent' || /^rgba\\(.*,\\s*0\\)$/.test(c);
  const tiles = [...grid.children].filter(el => el.getBoundingClientRect().height > 0);
  return {
    gridTop: grid.getBoundingClientRect().top,
    tiles: tiles.map(t => { const cs = getComputedStyle(t); const r = t.getBoundingClientRect();
      return {text: t.innerText.replace(/\\s+/g, ' ').trim(), svg: t.querySelectorAll('svg').length, top: r.top,
              bg: clear(cs.backgroundColor) ? '' : cs.backgroundColor, shadow: cs.boxShadow,
              border: ['Top', 'Right', 'Bottom', 'Left'].map(s => parseFloat(cs['border' + s + 'Width']) || 0)
                        .reduce((a, b) => Math.max(a, b), 0),
              frame: ['Top', 'Right', 'Bottom'].map(s => parseFloat(cs['border' + s + 'Width']) || 0)
                        .reduce((a, b) => Math.max(a, b), 0)}; }),
  };
}"""


def _shadows(p):
    return p.page.evaluate(SHADOWS_JS)


def _scheme_control(p, scheme):
    got = p.page.evaluate("() => document.documentElement.getAttribute('data-scheme')")
    assert got == scheme, ("control: the page follows the requested scheme", scheme, got)


# ---------------------------------------------------------------- /s/ worlds (real server, temporary DB)

def _homes(rw, n=1):
    rw.named_broker(L, phone=BROKER_PHONE, zalo=BROKER_PHONE)
    ids = []
    for i in range(n):
        lid = rw.home(L, 12_500_000 + i * 1_000_000, bedrooms=2, bathrooms=3, area_m2=68, floor_number=37,
                      building_name=("Monarchy", "Azura")[i % 2], furnishing="full", balcony_direction="southeast",
                      deposit_months=2, pet_policy="allowed", amenities=sorted(prod("listings.listing_codes").codes("amenities"))[:2],
                      description="Căn hộ sáng, gần biển, view sông.")
        rw.db.update_listing(lid, photo_urls=[f"/media/{lid}-{k}.jpg" for k in range(3)])
        ids.append(lid)
    return ids


def _share(rw, n=1):
    ids = _homes(rw, n)
    return rw.db.create_share_page(L, ids, lang="vi"), ids


def _open_s(p, token, scheme="light", selector="[data-gallery]"):
    p.page.emulate_media(color_scheme=scheme)
    p.page.goto(p.base + "/s/" + token, wait_until="load")
    p.wait(selector)
    p.page.wait_for_timeout(150)
    _scheme_control(p, scheme)


def _detail_cards(p):
    got = p.page.evaluate(CARDS_JS)
    assert "error" not in got, got
    return got


def _index(cards, key):
    found = [i for i, c in enumerate(cards) if c[key]]
    return found[0] if found else None


# ---------------------------------------------------------------- P7.1 no shadow anywhere

@XFAIL
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("kind", ["detail", "list", "expired"])
def test_p7_share_pages_have_no_shadow(app, rw, phone, kind, scheme):
    if kind == "detail":
        token, _ = _share(rw, 1)
        selector = "[data-gallery]"
    elif kind == "list":
        token, _ = _share(rw, 2)
        selector = "[data-go^='can-']"      # SREDESIGN fbe29e86: the many-homes page (mau C) has no broker card"
    else:
        token, _ = _share(rw, 1)
        prod("db.share").cancel_share_page(token, L)
        selector = "[data-page-state]"
    p = phone()
    _open_s(p, token, scheme, selector)
    if kind == "expired":
        assert p.page.get_attribute("[data-page-state]", "data-page-state") == "expired", "control: expired screen"
    found = _shadows(p)
    assert found == [], (f"P7.1 ({kind}, {scheme}): no element may cast a shadow", found[:12])


def _renter_screen(app, rw, phone, screen, scheme):
    if screen == "hub":
        booked(app, rw)
        p = phone()
        p.page.add_init_script(f"window.Telegram.WebApp.colorScheme = '{scheme}';")
        go(p, "/v2/me", ME_STATE.format("ready"))
    elif screen == "offers":
        rid, _, _ = rw.scene()
        p = phone()
        p.page.add_init_script(f"window.Telegram.WebApp.colorScheme = '{scheme}';")
        p.open(rid)
        p.wait("[data-view='list']")
    else:
        rid, _, _ = rw.one_home_request(L, building_name="Monarchy", area_m2=68, bedrooms=2, bathrooms=3,
                                        floor_number=37, furnishing="full", pet_policy="allowed", deposit_months=1)
        key = page_of(app, rid)["homes"][0]["key"]
        home_detail(app, rid, key)
        p = phone()
        p.page.add_init_script(f"window.Telegram.WebApp.colorScheme = '{scheme}';")
        p.open(rid, tail="/home/" + key, wait=False)
        p.wait("[data-home-page]")
    p.page.wait_for_timeout(150)
    _scheme_control(p, scheme)
    return p


@XFAIL
@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize("screen", ["hub", "offers", "detail"])
def test_p7_renter_screens_have_no_shadow(app, rw, phone, screen, scheme):
    """renter.css is shared: the hub, Offers and the home detail of the mini app are flat too (owner 08/11)."""
    p = _renter_screen(app, rw, phone, screen, scheme)
    found = _shadows(p)
    assert found == [], (f"P7.1 ({screen}, {scheme}): no element may cast a shadow", found[:12])


def _bar_is_flat_with_a_hairline(p, selector):
    shown = p.visible(selector)
    assert shown, f"control: the bottom bar {selector} is shown"
    style = p.page.locator(selector).nth(shown[0]).evaluate("""el => { const cs = getComputedStyle(el);
        return {shadow: cs.boxShadow, top: parseFloat(cs.borderTopWidth) || 0, topStyle: cs.borderTopStyle,
                topColor: cs.borderTopColor, bottom: parseFloat(cs.borderBottomWidth) || 0}; }""")
    assert style["shadow"] == "none", ("P7.1: the bottom bar casts no shadow", style)
    assert 0.5 <= style["top"] <= 2 and style["topStyle"] != "none", ("P7.1: a thin line on top of the bar", style)
    assert not re.match(r"^rgba\(.*,\s*0\)$", style["topColor"]) and style["topColor"] != "transparent", style


@XFAIL
@pytest.mark.parametrize("scheme", SCHEMES)
def test_p7_renter_detail_bottom_bar_is_flat_with_a_thin_top_line(app, rw, phone, scheme):
    p = _renter_screen(app, rw, phone, "detail", scheme)
    _bar_is_flat_with_a_hairline(p, BAR)


# ---------------------------------------------------------------- P7.2 cards of one home on /s/

@XFAIL
@pytest.mark.parametrize("scheme", SCHEMES)
def test_p7_share_detail_has_at_most_four_flat_cards_in_the_owner_order(app, rw, phone, scheme):
    token, _ = _share(rw, 1)
    p = phone()
    _open_s(p, token, scheme)
    got = _detail_cards(p)
    cards = got["cards"]
    names = [c["name"] for c in cards]
    has_map = any(c["map"] for c in cards)
    assert len(cards) <= (5 if has_map else 4), ("P7.2: at most 4 cards (5 with the public map)", len(cards), names)
    # SREDESIGN fbe29e86 (07/12, mau D): photo, title and price sit on the page itself (no card around them), the 4-cell
    # spec bar is the first surface, the broker box comes right after it.
    head = _index(cards, "gallery")
    first = p.page.evaluate("() => [...document.querySelectorAll('[data-gallery], [data-q=\"main\"]')]"
                            ".map(e => e.getBoundingClientRect().bottom)")
    assert head is None and len(first) >= 2 and max(first) <= cards[0]["top"] + 1, (
        "P7.2 (a): photo + price + title open the page", names, first)
    broker = _index(cards, "broker")
    assert broker is not None and broker <= 1, ("P7.2 (a): the broker card sits right under the price", names)
    assert cards[broker]["tel"] and BROKER_PHONE in re.sub(r"\D", "", cards[broker]["text"]), "full number"
    book = _index(cards, "book")
    assert book == len(cards) - 1, ("P7.2 (c): booking is the last card", names)
    assert cards[book]["report"], ("P7.2 (c): booking and 'report wrong info' share one card", names)
    rest = [c for i, c in enumerate(cards) if i not in (head, broker, book) and not c["map"] and not c["specs"]]
    assert len(rest) <= 1, ("P7.2 (b): every detail sits in one card", [c["name"] for c in rest])
    for c in cards:
        assert c["bg"] != got["pageBg"], ("P7.1: a flat card has a surface of its own on the page colour", c["name"])


@XFAIL
def test_p7_share_detail_has_no_card_inside_a_card(app, rw, phone):
    token, _ = _share(rw, 1)
    p = phone()
    _open_s(p, token)
    got = _detail_cards(p)
    assert got["cards"], "control: the detail has cards"
    assert got["nested"] == [], ("P7.2: no filled rounded block inside a card (except photo, avatar, chip, button, "
                                 "input, icon, price strip)", got["nested"][:12])


# ---------------------------------------------------------------- P7.3 spec grid and the details

def _whole(number, text):
    return re.search(r"(?<![\d.,])" + str(number) + r"(?![\d.,])", text) is not None


@XFAIL
def test_p7_share_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes(app, rw, phone):
    """05/12 (owner, replaces the bedrooms/bathrooms/area/floor rule of 08/11): one row of 4 cells:
    bedrooms, bathrooms, area, furnishing; still no frame/fill/shadow."""
    token, _ = _share(rw, 1)
    p = phone()
    _open_s(p, token)
    got = p.page.evaluate(SPECS_JS)
    assert got, "control: the spec grid [data-specs] is on the detail"
    tiles = got["tiles"]
    texts = [t["text"] for t in tiles]
    assert len(tiles) == 4, ("P7.3: exactly 4 spec cells", texts)
    for value, i in ((2, 0), (3, 1), (68, 2)):                   # bedrooms, bathrooms, area m2
        assert _whole(value, texts[i]), ("P7.3: order bedrooms, bathrooms, area", value, i, texts)
    for label, i in (("Phòng ngủ", 0), ("Phòng tắm", 1), ("Diện tích", 2), ("Nội thất", 3)):
        assert label in texts[i], ("P7.3: label order", label, i, texts)
    assert max(t["top"] for t in tiles) - min(t["top"] for t in tiles) <= 2, ("P7.3: one row", texts)
    for t in tiles:
        assert t["svg"] == 1, ("each cell keeps its icon", t)
        # SREDESIGN fbe29e86 (mau D): the bar is one surface, cells split by a 1px line on their left - no frame per cell.
        assert t["bg"] == "" and t["shadow"] == "none" and t["frame"] == 0 and t["border"] <= 1, ("P7.3: no frame/fill/shadow", t)


@XFAIL
def test_p7_share_furnishing_and_other_facts_stay_in_the_details_card(app, rw, phone):
    token, ids = _share(rw, 1)
    facts = prod("share")._facts(rw.db.get_listing(ids[0]), 1, "vi")
    furnishing = facts["furnishing"]
    assert furnishing, "control: the listing has a furnishing value"
    p = phone()
    _open_s(p, token)
    grid = p.page.evaluate("() => [...document.querySelectorAll('[data-specs]')].map(g => g.innerText).join(' ')")
    assert furnishing in grid, ("05/12: furnishing is a cell of the 4-cell spec grid", furnishing, grid)
    cards = _detail_cards(p)["cards"]
    head, broker, book = _index(cards, "gallery"), _index(cards, "broker"), _index(cards, "book")
    details = [c for i, c in enumerate(cards) if i not in (head, broker, book) and not c["map"]
               and not c["specs"]]                     # SREDESIGN fbe29e86: the spec bar is its own surface
    assert details, ("P7.2 (b): a details card", [c["name"] for c in cards])
    text = " ".join(c["text"] for c in details)
    assert furnishing not in text, ("05/12: furnishing is not repeated in the details", furnishing)
    for key in ("direction", "deposit", "pet", "area_label"):
        if facts.get(key):
            assert facts[key] in text, ("every other fact stays in the details", key, facts[key])
    for amenity in facts.get("amenities") or []:
        assert amenity in text, ("amenities stay in the details", amenity)


# ---------------------------------------------------------------- guard: first frame (green today, keep it)

@pytest.mark.parametrize("scheme", SCHEMES)
def test_p7_guard_share_price_and_broker_number_in_the_first_frame(app, rw, phone, scheme):
    """Guard (not xfail): true today; merging cards must not push price or the number below 390x844 or the bar."""
    token, _ = _share(rw, 1)
    p = phone()
    _open_s(p, token, scheme)
    bars = p.visible("[data-actionbar]")
    limit = (p.page.locator("[data-actionbar]").nth(bars[0]).evaluate("el => el.getBoundingClientRect().top")
             if bars else FIRST_FRAME)
    price = p.page.locator("[data-q='main']").first.evaluate("el => el.getBoundingClientRect().bottom")
    assert 0 < price <= min(limit, FIRST_FRAME), ("price in the first frame, above the bar", price, limit)
    tel = p.page.locator("[data-broker-card] a[href^='tel:']")
    assert tel.count() >= 1, "control: the broker card has the tel: link"
    # SREDESIGN fbe29e86 (mau D): a broker with more than one way shows the written number in the box and the tel: link
    # inside the «Liên hệ» sheet, so the number on screen is the written line.
    number = p.page.locator("[data-broker-card] .broker-b__phone").first.evaluate("el => el.getBoundingClientRect().bottom")
    assert 0 < number <= min(limit, FIRST_FRAME), ("broker number in the first frame, above the bar", number, limit)
    assert BROKER_PHONE in re.sub(r"\D", "", p.text("[data-broker-card]")), "the full number is written"


# ---------------------------------------------------------------- P7b in-app home detail follows the /s/ rules (owner 08/11)

def _app_detail(app, rw, phone, scheme="light"):
    p = _renter_screen(app, rw, phone, "detail", scheme)
    got = p.page.evaluate(APP_CARDS_JS)
    assert "error" not in got, got
    return p, got


@XFAIL
@pytest.mark.parametrize("scheme", SCHEMES)
def test_p7b_app_detail_has_at_most_four_flat_cards_in_the_owner_order(app, rw, phone, scheme):
    p, got = _app_detail(app, rw, phone, scheme)
    cards = got["cards"]
    names = [c["name"] for c in cards]
    assert 1 <= len(cards) <= 4, ("P7b: at most 4 cards on the in-app home detail", len(cards), names)
    assert cards[0]["gallery"] and cards[0]["price"], ("P7b (a): photo + price + title in the first card", names)
    contact = _index(cards, "broker")
    assert contact is not None and contact <= 1, ("P7b (a): the contact card right under the price", names)
    rest = [c for i, c in enumerate(cards) if i not in (0, contact)]
    assert len(rest) <= 1, ("P7b (b): every detail in one card", [c["name"] for c in rest])
    for c in cards:
        assert c["bg"] != got["pageBg"], ("P7.1: flat card on the page colour", c["name"])
    limit = p.page.locator(BAR).first.evaluate("el => el.getBoundingClientRect().top") if p.visible(BAR) else FIRST_FRAME
    for sel in ("[data-home-page] [data-price]", "[data-home-page] [data-contact]"):
        bottom = p.page.locator(sel).first.evaluate("el => el.getBoundingClientRect().bottom")
        assert 0 < bottom <= min(limit, FIRST_FRAME), ("P7b: price and contact in the first 390x844 frame", sel, bottom)


def test_p7b_guard_app_detail_has_no_card_inside_a_card(app, rw, phone):
    """Guard (not xfail): true today (the spec tiles are separate cards, counted by the card test); merging cards in
    P7b must not leave a filled rounded block inside a card. Mutation G10."""
    _, got = _app_detail(app, rw, phone)
    assert got["cards"], "control: the detail has cards"
    assert got["nested"] == [], ("P7b: no filled rounded block inside a card", got["nested"][:12])


@XFAIL
def test_p7b_app_detail_spec_grid_is_bedrooms_bathrooms_area_floor_in_one_row_without_boxes(app, rw, phone):
    p, _ = _app_detail(app, rw, phone)
    got = p.page.evaluate(SPECS_JS)
    assert got, "control: the spec grid [data-specs] is on the detail"
    tiles = got["tiles"]
    texts = [t["text"] for t in tiles]
    assert len(tiles) == 4, ("P7b: exactly 4 spec cells", texts)
    for value, i in ((2, 0), (3, 1), (68, 2), (37, 3)):
        assert _whole(value, texts[i]), ("P7b: order bedrooms, bathrooms, area, floor", value, i, texts)
    assert max(t["top"] for t in tiles) - min(t["top"] for t in tiles) <= 2, ("P7b: one row", texts)
    for t in tiles:
        assert t["svg"] == 1, ("each cell keeps its icon", t)
        assert t["bg"] == "" and t["shadow"] == "none" and t["border"] == 0, ("P7b: no frame/fill/shadow", t)


@XFAIL
def test_p7b_app_detail_furnishing_and_the_old_grid_facts_stay_in_the_details_card(app, rw, phone):
    p, got = _app_detail(app, rw, phone)
    rid = p.page.url.split("/offers/")[1].split("/home/")[0].replace("%3A", ":")
    key = p.page.url.split("/home/")[1].split("?")[0]
    home = home_detail(app, rid, key)
    grid = p.page.evaluate("() => [...document.querySelectorAll('[data-home-page] [data-specs]')].map(g => g.innerText).join(' ')")
    cards = got["cards"]
    contact = _index(cards, "broker")
    details = " ".join(c["text"] for i, c in enumerate(cards) if i not in (0, contact))
    old_grid = ("furnishing_text", "pet_text", "deposit_text", "direction_text")   # the 8-cell grid of round 0
    shown = [f for f in old_grid if home.get(f) and home[f] != "—"]
    assert "furnishing_text" in shown and "pet_text" in shown, ("control: the API sends furnishing and pets", home)
    for field in shown:
        assert home[field] not in grid, ("P7b: only the 4 main cells stay in the grid", field, home[field])
        assert home[field] in details, ("P7b: the fact is shown in the details card", field, home[field])

