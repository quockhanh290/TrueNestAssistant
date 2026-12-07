"""UIPOLISH4 acceptance, public client page /s/<token> (UI review 30/10, item 7).

Written by Claude (rule R21: Codex must not edit it). Base: main a4992b1.
Real path: share.render_share_page on a temp DB, then the returned HTML is opened
in headless Chromium at 390 px and measured (layout, computed style, DOM).
No source grep, no whole-sentence checks (G10). Pages are rendered in vi and en.

Cases that depend on open questions (see questions.md) are NOT here (G11).
Items covered, all independent of the questions:
  1. test_langbar_*      language bar has side margin like the cards, lists all 5 languages
                         with exactly one marked current (aria-current), links keep ?lang=
  2. test_meta_*         the card's sub line is never cut with an ellipsis
  3. test_rented_*       a rented card has no filled grey block; status still readable
  4. test_photo_count_*  the broker-side photo count is not on the client card

Guard tests (green on main on purpose): test_langbar_links_switch_language,
test_rented_status_still_shown, test_detail_gallery_counter_kept, test_card_still_shows_first_photo,
test_meta_keeps_availability_info.
"""
import mimetypes
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish4_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    for parent in pathlib.Path(__file__).resolve().parents:
        if (parent / "bot.py").exists() and (parent / "geo/locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))
sys.path.insert(0, str(ROOT / "tests"))

from core import config  # noqa: E402
import db  # noqa: E402
import share  # noqa: E402
import share_text  # noqa: E402
import share_html_helpers as H  # noqa: E402

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

BROKER = 994401
CARD_GUTTER = 12  # cards use 16 px; anything >= 12 counts as "has a side margin"


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    db.init_db()
    share._rate_hits.clear()
    db.get_or_create_broker(BROKER, "broker", "Broker UP4")
    db.update_broker(BROKER, display_name="Tran Nam", phone="0905123456", zalo="0905123456")
    return None


def listing(name, *, status="submitted", photos=2, **extra):
    parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 72, "district": "Sơn Trà",
              "building_name": name, "price_vnd": 15_500_000,
              "property_type": "apartment", "floor_number": 12, "furnishing": "full",
              "description": "Căn góc tầng cao, nội thất mới."}
    parsed.update(extra)
    lid = db.create_listing(BROKER, raw_text=name, status=status, parsed=parsed)
    if photos:
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{i}.jpg" for i in range(photos)])
    return lid


def render(ids, lang=None):
    token = db.create_share_page(BROKER, ids)
    html, status = share.render_share_page(token, lang)
    assert status == 200
    return token, html


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        yield b
        b.close()


def open_page(browser, html, scheme="light"):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme)
    page = ctx.new_page()
    base = "http://share.test/"

    def handle(route):
        url = route.request.url
        if url == base:
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            return
        path = url[len("http://share.test"):] if url.startswith("http://share.test/") else ""
        path = path.split("?", 1)[0].split("#", 1)[0]
        if path.startswith("/static/"):
            f = (ROOT / "webapp" / path.lstrip("/")).resolve()
            if f.is_file() and (ROOT / "webapp" / "static").resolve() in f.parents:
                route.fulfill(status=200, body=f.read_bytes(),
                              content_type=mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                return
        route.abort()  # no other network, fonts fall back

    page.route("**/*", handle)
    page.goto(base)
    return ctx, page


def two_listings(**extra_second):
    return [listing("Azura", photos=3), listing("Monarchy", **extra_second)]


# ---------------------------------------------------------------- 1. language bar

# The bar is found by what it shows (the five native names), not by a class or a tag, so a rebuilt bar
# (links, buttons, a span for the current one) is measured the same way. Items are the outermost element
# whose whole text is one native name, interactive elements first.
LANG_BOX = """(names) => {
  // MOCKB 15/11: the chips now read EN/VI/RU/ZH/KO; the native name is the chip's aria-label/title, so items are
  // found by that label (text fallback kept for old markup). The current one is told apart by a filled background.
  const all = Array.from(document.body.querySelectorAll('*'));
  const norm = (e) => (e.textContent || '').replace(/\\s+/g, ' ').trim();
  const lab = (e) => e.getAttribute('aria-label') || e.getAttribute('title') || norm(e);
  const holders = all.filter((e) => names.filter((n) => Array.from(e.querySelectorAll('*')).some((c) => lab(c) === n)).length >= 3);
  const nav = holders.find((e) => !Array.from(e.children).some((c) => holders.includes(c)));
  if (!nav) return null;
  const items = names.map((n) => {
    const hit = Array.from(nav.querySelectorAll('*')).filter((e) => lab(e) === n);
    if (!hit.length) return null;
    const interactive = hit.find((e) => ['A', 'BUTTON'].includes(e.tagName) || /^(tab|option|button|link)$/.test(e.getAttribute('role') || ''));
    return interactive || hit[0];
  });
  if (items.some((e) => !e)) return {missing: names.filter((n, i) => !items[i]), links: []};
  const weightOf = (e) => { let leaf = e; while (leaf.firstElementChild && norm(leaf.firstElementChild) === norm(e)) leaf = leaf.firstElementChild; return parseInt(getComputedStyle(leaf).fontWeight); };
  const underlined = (e) => { for (let x = e; x && x !== document.body; x = x.parentElement) { if ((getComputedStyle(x).textDecorationLine || '').includes('underline')) return true; if (x === nav) break; }
    return Array.from(e.querySelectorAll('*')).some((d) => (getComputedStyle(d).textDecorationLine || '').includes('underline')); };
  const curOf = (e) => { for (let x = e; x; x = x.parentElement) { const v = x.getAttribute('aria-current') || x.getAttribute('aria-selected') || ''; if (v) return v; if (x === nav) break; }
    const d = e.querySelector('[aria-current],[aria-selected]'); return d ? (d.getAttribute('aria-current') || d.getAttribute('aria-selected')) : ''; };
  const r = nav.getBoundingClientRect();
  return {x: r.x, right: r.right, top: r.top, links: items.map((e, i) => { const b = e.getBoundingClientRect();
    return {text: names[i], tag: e.tagName, href: e.getAttribute('href') || '', current: curOf(e), x: b.x, right: b.right, top: b.top, h: b.height,
            weight: weightOf(e), underline: underlined(e), bg: getComputedStyle(e).backgroundColor}; })};
}"""
# MOCKB 15/11: mau B fixes the chip order as EN VI RU ZH KO (was the NATIVE dict order); NAMES keeps the dict order
# for lookups, ORDER_B is the left-to-right order on screen.
NAMES = list(share_text.NATIVE.values())
ORDER_B = [share_text.NATIVE[c] for c in ("en", "vi", "ru", "zh", "ko")]
IS_CURRENT = ("true", "page")


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_langbar_has_side_margin(env, browser, lang):
    """Review: the bar sticks to the top-left corner. Its first item must start
    at least a card gutter from the left edge, and nothing may run past the right edge."""
    _, html = render(two_listings(), lang)
    ctx, page = open_page(browser, html)
    try:
        box = page.evaluate(LANG_BOX, NAMES)
        assert box and box["links"], "language bar missing"
        assert not box.get("missing"), box
        assert min(l["x"] for l in box["links"]) >= CARD_GUTTER, box
        assert max(l["right"] for l in box["links"]) <= 390 - CARD_GUTTER + 1, box
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["vi", "en", "ko"])
def test_langbar_lists_all_languages_one_current(env, browser, lang):
    """Review: no Tieng Viet in the bar. All five languages are offered in the fixed order; exactly one is
    marked current (by role, not by colour only) and it is the page language; the other four lead to
    the same page in their language."""
    token, html = render(two_listings(), lang)
    ctx, page = open_page(browser, html)
    try:
        box = page.evaluate(LANG_BOX, NAMES)
        assert box and not box.get("missing"), box
        links = box["links"]
        # SREDESIGN 07/12: the five languages are the menu of one language button (a column), so read them top to bottom
        assert [l["text"] for l in sorted(links, key=lambda l: (round(l["top"]), l["x"]))] == ORDER_B, f"order or set of languages is wrong: {box}"
        current = [l for l in links if l["current"] in IS_CURRENT]
        assert len(current) == 1, box
        assert current[0]["text"] == share_text.NATIVE[lang]
        for code, name in share_text.NATIVE.items():
            if code == lang:
                continue
            item = next(l for l in links if l["text"] == name)
            assert item["tag"] == "A" and f"lang={code}" in item["href"] and token in item["href"], f"{name} must link to this page in {code}: {item}"
    finally:
        ctx.close()


def test_langbar_links_switch_language(env):
    """Guard: every non-current language links to the same page with ?lang=<code>."""
    token, html = render(two_listings(), "en")
    for code in share_text.LANGS:
        if code != "en":
            assert re.search(r'<a\b[^>]*href="/s/' + re.escape(token) + "[?]lang=" + code + '"', html)


def test_langbar_present_on_single_listing_page(env, browser):
    """The bar also shows on a one-listing (detail) page, with the same margin and all five languages."""
    _, html = render([listing("Azura")], "vi")
    ctx, page = open_page(browser, html)
    try:
        box = page.evaluate(LANG_BOX, NAMES)
        assert box and not box.get("missing"), box
        assert min(l["x"] for l in box["links"]) >= CARD_GUTTER, box
        assert max(l["right"] for l in box["links"]) <= 390 - CARD_GUTTER + 1, box
    finally:
        ctx.close()


# ---------------------------------------------------------------- 2. sub line cut

# Reads what the user sees: is any of the text hidden (horizontally or vertically), is there an ellipsis
# or a line clamp, and how many lines does it take (distinct line tops of the text itself).

SUB_JS = """(c) => {
  const has = (e) => /72\\s*m/.test(e.textContent) && /\\d\\s*(PN|BR|bed)/i.test(e.textContent);
  const hits = [...c.querySelectorAll('*')].filter(e => has(e) && ![...e.children].some(has));
  return hits[0] || null;
}"""
# MOCKB 15/11: the first home is now the big feature card (spec tiles, no sub line); the sub line lives on the list
# rows, so the "first sub line" is the first row that has one.
FIRST_SUB = "() => (" + SUB_JS + """)([...document.querySelectorAll('#v-list a.lrow')].find(c => (""" + SUB_JS + """)(c))).textContent"""
META_CUT = """() => [...document.querySelectorAll('#v-list a[href^="#can-"]')].map(c => {
  const m = (""" + SUB_JS + """)(c);
  if (!m) return {none: true};
  const cs = getComputedStyle(m);
  const rng = document.createRange(); rng.selectNodeContents(m);
  const tops = []; [...rng.getClientRects()].forEach(r => { if (r.width > 0 && !tops.some(t => Math.abs(t - r.top) < 3)) tops.push(r.top); });
  const clip = m.scrollWidth > m.clientWidth + 1 || m.scrollHeight > m.clientHeight + 1;
  const clamp = cs.webkitLineClamp && cs.webkitLineClamp !== 'none';
  return {text: m.textContent.trim(), lines: tops.length, clipped: clip && cs.overflow !== 'visible',
          ellipsis: cs.textOverflow === 'ellipsis', clamp: !!clamp, nowrapOver: cs.whiteSpace === 'nowrap' && m.scrollWidth > m.clientWidth + 1};
})"""


def meta_rows(page):
    rows = page.evaluate(META_CUT)
    assert len(rows) >= 2, "expected two listing cards"
    real = [r for r in rows if not r.get("none")]
    assert real, "no sub line found in any card (the card must still have its sub line element)"
    return real


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_meta_line_not_cut(env, browser, lang):
    """Review: the sub line shows 'Trong ng...'. With a long area name the line must wrap or
    shrink, never hide text: no ellipsis, no clamp, nothing clipped sideways or at the bottom."""
    ids = [listing("Azura", ward="Hòa Hải", district="Ngũ Hành Sơn", bedrooms=3,
                   available_from="2027-01-15", photos=3),
           listing("Monarchy", ward="An Hải Bắc", district="Sơn Trà", bedrooms=3,
                   available_from="2027-01-15")]
    _, html = render(ids, lang)
    ctx, page = open_page(browser, html)
    try:
        bad = [r for r in meta_rows(page) if r["ellipsis"] or r["clamp"] or r["clipped"] or r["nowrapOver"]]
        assert not bad, bad
    finally:
        ctx.close()


def test_meta_keeps_availability_info(env, browser):
    """Guard: the fix must not drop data: bedrooms, area and the availability word stay."""
    # MOCKB 15/11: the first home is the feature card, so the sub line is read from the first list row (2nd home).
    _, html = render(two_listings(), "vi")
    ctx, page = open_page(browser, html)
    try:
        # SREDESIGN 07/12: the availability word rides on the row's status chip (the sub line keeps rooms, area, district)
        txt = page.evaluate("() => document.querySelector('#v-list a.lrow').textContent")
        assert "72" in txt and "Sơn Trà" in txt
        assert re.search(r"2\s*PN", txt)
        assert re.search(r"(?i)tr[oố]ng", txt)
    finally:
        ctx.close()


# ---------------------------------------------------------------- 3. rented block

RENTED = """() => {
  const c = document.querySelector('#v-list a[data-rented="1"]');
  if (!c) return null;
  const filled = [];
  c.querySelectorAll('*').forEach(e => {
    // the thumbnail (anything holding an image, or an empty box without text) and the small status pill (the element that is
    // exactly the rented-status word) may carry a fill
    if (e.tagName === 'IMG' || e.querySelector('img') || e.closest('picture') || !e.textContent.trim()) return;
    if (e.children.length === 0 && /^(Đã cho thuê|Rented|임대 완료|已出租|Сдано)/i.test(e.textContent.trim())) return;
    const bg = getComputedStyle(e).backgroundColor;
    const m = bg.match(/rgba?\\(([^)]+)\\)/);
    if (!m) return;
    const p = m[1].split(',').map(Number);
    const a = p.length > 3 ? p[3] : 1;
    if (a > 0.05) filled.push({tag: e.tagName, cls: String(e.getAttribute('class')), bg});
    else if (getComputedStyle(e).backgroundImage !== 'none') filled.push({tag: e.tagName, cls: String(e.getAttribute('class')), bg: getComputedStyle(e).backgroundImage});
  });
  return {filled, text: c.textContent};
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_rented_has_no_filled_grey_block(env, browser, scheme):
    """Review: 'Đã cho thuê...' sits in a grey (light) / black (dark) filled block.
    Inside a rented card nothing but the thumbnail and the small status pill may carry a fill."""
    ids = [listing("Azura"), listing("Monarchy", status="rented")]
    _, html = render(ids, "vi")
    ctx, page = open_page(browser, html, scheme)
    try:
        info = page.evaluate(RENTED)
        assert info is not None, "rented card missing"
        assert not info["filled"], info["filled"]
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["vi", "en", "ru"])
def test_rented_status_still_shown(env, browser, lang):
    """Guard: the rented fact stays readable in the page language."""
    ids = [listing("Azura"), listing("Monarchy", status="rented")]
    _, html = render(ids, lang)
    ctx, page = open_page(browser, html)
    try:
        info = page.evaluate(RENTED)
        assert share_text.text(lang, "rented_status") in info["text"]
    finally:
        ctx.close()


# ---------------------------------------------------------------- 4. photo count

@pytest.mark.parametrize("lang", ["vi", "en"])
def test_photo_count_not_on_client_card(env, browser, lang):
    """Review: '1 anh' is a broker thing. A client card with 3 photos must not print the
    count next to the home number (in any language)."""
    _, html = render([listing("Azura", photos=3), listing("Monarchy", photos=1)], lang)
    ctx, page = open_page(browser, html)
    try:
        heads = page.evaluate(CARD_TEXTS)
        assert len(heads) == 2
        for h in heads:
            assert not re.search(r"\d+\s*(ảnh|photo|image|사진|照片|图|фото)", h, re.I), h
    finally:
        ctx.close()


# MOCKB 15/11: the feature card's photo counter "1/N" (bare numbers, like the detail gallery's swipe counter) is not a photo
# count wording; it is dropped from the compared text, any "N photos" wording would still differ.
CARD_TEXTS = """() => [...document.querySelectorAll('#v-list a[href^="#can-"]')].map(c => {
  const t = c.cloneNode(true); t.querySelectorAll('img, picture, .hero__count, .cnt').forEach(e => e.remove());
  return t.textContent.replace(/\\s+/g, ' ').trim(); })"""


@pytest.mark.parametrize("lang", list(share_text.LANGS))
def test_photo_count_does_not_change_card_text(env, browser, lang):
    """Language-independent check: the same two homes with 3 and 1 photos, then 1 and 3 photos, must read
    exactly the same on the cards (thumbnail aside). Any wording of a photo count, anywhere on the card,
    in any of the five languages, would show up as a difference."""
    texts = []
    for first, second in ((3, 1), (1, 3)):
        _, html = render([listing("Azura", photos=first), listing("Monarchy", photos=second)], lang)
        ctx, page = open_page(browser, html)
        try:
            texts.append(page.evaluate(CARD_TEXTS))
        finally:
            ctx.close()
    assert len(texts[0]) == len(texts[1]) == 2, texts
    assert texts[0] == texts[1], f"photo count leaks into the card text: {texts}"


def test_card_still_shows_first_photo(env, browser):
    """Guard: dropping the count must keep the thumbnail itself (the first photo of each home is in the page)."""
    ids = [listing("Azura", photos=3), listing("Monarchy", photos=2)]
    _, html = render(ids, "vi")
    for lid in ids:
        assert re.search(r"<img[^>]+" + re.escape(f"{lid}-0.jpg"), html), f"first photo of {lid} is not in the page"


def test_detail_gallery_counter_kept(env):
    """SREDESIGN 07/12 (Khanh): the «1/N» counter is gone; one small photo per image (aria-label «Ảnh i/N») replaces it,
    the one in view is marked aria-current."""
    _, html = render([listing("Azura", photos=3)], "vi")
    view = H.frame(html, "v-can-1")
    assert "1/3" not in H.frame_text(html, "v-can-1")
    assert len(re.findall(r'<button type="button" class="gal-t"', view)) == 3
    strip = re.search(r'<div class="gal-strip".*?</div>', view, re.S).group(0)
    assert strip.count('aria-current="true"') == 1 and 'aria-label="Ảnh 3/3"' in strip


# ---------------------------------------------------------------- owner answers (30/10): Q1 A, Q2 A, Q3 A

@pytest.mark.parametrize("lang", ["vi", "en"])
def test_meta_wraps_to_at_most_two_lines_without_ellipsis(env, browser, lang):
    """Q3 A: a long sub line takes at most two lines and is never cut (a fix that makes it fit on one line is fine too)."""
    # MOCKB 15/11: the long-area home goes second, because the first home is the feature card (no sub line).
    ids = [listing("Monarchy"), listing("Azura", ward="Hòa Hải", district="Ngũ Hành Sơn", bedrooms=3,
                                        available_from="2027-01-15", photos=3)]
    _, html = render(ids, lang)
    ctx, page = open_page(browser, html)
    try:
        r = meta_rows(page)[0]
        assert not (r["ellipsis"] or r["clamp"] or r["clipped"] or r["nowrapOver"]), r
        assert 1 <= r["lines"] <= 2, r
        assert "15/01/2027" in html   # SREDESIGN 07/12: the availability date is still there, on the row's status chip
    finally:
        ctx.close()


def test_meta_short_line_stays_one_line(env, browser):
    _, html = render(two_listings(), "vi")
    ctx, page = open_page(browser, html)
    try:
        r = meta_rows(page)[0]
        assert r["lines"] == 1, r
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_rented_keeps_contact_hint_transparent_and_card_dimmed(env, browser, scheme):
    """Q1 A: the hint about another home stays as text, with a transparent background; the card is slightly dim."""
    ids = [listing("Azura"), listing("Monarchy", status="rented")]
    _, html = render(ids, "en")
    ctx, page = open_page(browser, html, scheme)
    try:
        r = page.evaluate("""(hint) => { const c = document.querySelector('#v-list a[data-rented="1"]');
          const norm = (e) => e.textContent.replace(/\\s+/g, ' ');
          const hits = [...c.querySelectorAll('*')].filter(e => norm(e).includes(hint) && ![...e.children].some(ch => norm(ch).includes(hint)));
          const note = hits[0] || null;
          return {hasNote: !!note, text: note ? note.textContent : '', bg: note ? getComputedStyle(note).backgroundColor : '',
                  op: parseFloat(getComputedStyle(c).opacity)}; }""", share_text.text("en", "rented_contact"))
        assert r["hasNote"]
        assert r["bg"] in ("rgba(0, 0, 0, 0)", "transparent"), r
        assert "another" in r["text"].lower() or share_text.text("en", "rented_contact") in r["text"], r
        assert 0.3 < r["op"] < 1, r
    finally:
        ctx.close()


@pytest.mark.parametrize("lang", ["vi", "en", "zh"])
def test_langbar_current_is_bold_underlined_and_tappable(env, browser, lang):
    """Q2 A, SREDESIGN 07/12: the five languages are the menu of the language button in the page head (open it to
    see them); the current one is the only one marked; every entry is a tap target."""
    _, html = render(two_listings(), lang)
    ctx, page = open_page(browser, html)
    try:
        page.click("#v-list summary")
        box = page.evaluate(LANG_BOX, NAMES)
        # MOCKB 15/11: the B list page has no separate TrueNest header line; the chips sit in the page header row, above the h1.
        head_bottom = page.evaluate("() => document.querySelector('#v-list h1').getBoundingClientRect().top")
        assert box and not box.get("missing"), box
        links = box["links"]
        cur = [l for l in links if l["current"] in IS_CURRENT]
        assert len(cur) == 1, box
        # MOCKB 15/11: mau B marks the current chip with bold + its own filled background (no underline) and
        # the chips are 26 px high; intent kept: only the current one is marked, every chip is a tap target.
        assert cur[0]["weight"] >= 600, box
        others_bg = {l["bg"] for l in links if l is not cur[0]}
        assert cur[0]["bg"] not in others_bg, f"the current chip must have its own fill: {box}"
        styled = [l["text"] for l in links if l["weight"] >= 600 and l["bg"] not in others_bg]
        assert styled == [cur[0]["text"]], f"only the current language may be marked: {styled}"
        assert min(l["h"] for l in links) >= 26, box
        assert max(l["right"] for l in links) <= 390, f"the menu runs past the right edge: {box}"
        btn_top = page.evaluate("() => document.querySelector('#v-list summary').getBoundingClientRect().top")
        assert btn_top + 20 <= head_bottom, f"the language button must sit above the page title: {btn_top} vs {head_bottom}"
    finally:
        ctx.close()
