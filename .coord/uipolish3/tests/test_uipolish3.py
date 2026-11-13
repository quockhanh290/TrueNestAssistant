"""UIPOLISH3 acceptance, round 0 (written by Claude Sonnet; rule R21: Codex must not edit it).

Spec: .coord/uipolish3/_task_uipolish3.md. Base: main (a4992b1). UI review 30/10, items 5, 6, 16.
Real path: the real single page app in headless Chromium (390 x 844) against the real server,
stub Telegram.WebApp, temp DB (harness of tests/acceptance/multi). Behaviour, geometry and roles only,
never whole sentences (G10).

Only the part that does NOT depend on an open owner question is here (G11):
  1. test_add_*       one "add" control per screen (Can ho and Khach, with items and empty).
  2. test_shortcuts_* the shortcut rows of Can ho collapse to one line, still one tap away.
  3. test_first_card_*  the first listing card starts in the top part of the first screen.
  4. test_no_english_pet_label  no "Pet friendly" in the list screen or its filter sheet.
Owner decisions of 30/10 (questions.md Q1-Q5) are all applied. Part C tests (Q4, Q5):
  5. test_card_missing_*  the "Thieu" strip is a small numbered mark on the photo that opens the edit form.
  6. test_same_building_*  the same-building hint shows only in select mode and says "with another listing".

Guard tests (green on main on purpose): test_shortcuts_reachable_in_one_tap,
test_add_control_still_opens_form, test_pet_filter_still_works.
"""
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish3_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))

import db  # noqa: E402,F401
import api  # noqa: E402  (server payload, used to know how many fields the server calls missing)
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")

FIRST_CARD_TOP_MAX = 330   # px at 390 x 844. Computed from the decided layout (see spec 2.B2): 306 + 24 slack. Main measures 442.
LINE_TOLERANCE = 6         # px: controls whose tops differ by less than this are on one line


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker):
        m = Mini(h, broker)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def load(m, path):
    m.open(path)
    try:
        m.page.wait_for_function(
            "() => !document.querySelector('.view:not([hidden]) [aria-label=\"Đang tải\"]')", timeout=4000)
    except Exception:  # noqa: BLE001
        pass
    m.settle(400)


# Visible interactive controls of the current screen whose text or aria-label contains the needle.
# Leaf-most only: a row that wraps a link is counted once.
CONTROLS_JS = r"""(needle) => {
  const v = document.querySelector('.view:not([hidden])');
  const sel = 'a, button, [role=button], [role=link], [data-go]';
  const all = Array.from(v.querySelectorAll(sel));
  const hit = all.filter((e) => {
    const r = e.getBoundingClientRect();
    if (!r.width || !r.height || getComputedStyle(e).visibility === 'hidden') return false;
    const t = ((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).toLowerCase();
    return t.indexOf(needle.toLowerCase()) >= 0;
  });
  return hit.filter((e) => !hit.some((o) => o !== e && e.contains(o)))
    .map((e) => { const r = e.getBoundingClientRect();
      return {tag: e.tagName, top: Math.round(r.top), bottom: Math.round(r.bottom), text: (e.innerText || '').trim().slice(0, 40)}; });
}"""

BY_TARGET_JS = r"""(suffix) => {
  const v = document.querySelector('.view:not([hidden])');
  return Array.from(v.querySelectorAll('[href], [data-go]')).filter((e) => {
    const t = (e.getAttribute('data-go') || e.getAttribute('href') || '');
    const r = e.getBoundingClientRect();
    return t.replace(/\/+$/, '').endsWith(suffix) && r.width > 0 && r.height > 0;
  }).map((e) => { const r = e.getBoundingClientRect(); return {top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right)}; });
}"""


# ------------------------------------------------------------------ 1. one add control
@pytest.mark.parametrize("state", ["with_items", "empty"])
def test_add_listing_one_control(h, mini, state):
    me = h.broker(7901)
    if state == "with_items":
        h.listings(me, 3)
    m = mini(me)
    load(m, "/listings")
    got = m.page.evaluate(CONTROLS_JS, "Thêm căn")
    assert len(got) == 1, f"Can ho ({state}): expected exactly one add-listing control, found {len(got)}: {got}"


@pytest.mark.parametrize("state", ["with_items", "empty"])
def test_add_client_one_control(h, mini, state):
    me = h.broker(7902)
    if state == "with_items":
        h.client(me, "Lan")
        h.client(me, "Minh")
    m = mini(me)
    load(m, "/clients")
    got = m.page.evaluate(CONTROLS_JS, "Thêm khách")
    assert len(got) == 1, f"Khach ({state}): expected exactly one add-client control, found {len(got)}: {got}"


@pytest.mark.parametrize("path,needle,target", [("/listings", "Thêm căn", "/listings/new"),
                                                  ("/clients", "Thêm khách", "/clients/new")])
def test_add_control_still_opens_form(h, mini, path, needle, target):
    me = h.broker(7903)
    h.listings(me, 2)
    h.client(me, "Lan")
    m = mini(me)
    load(m, path)
    m.tap_text(needle, f"add control on {path}")
    assert m.path().rstrip("/").endswith(target), f"the add control must open {target}, got {m.path()}"


# ------------------------------------------------------------------ 2. shortcuts
def test_shortcuts_reachable_in_one_tap(h, mini):
    """Guard. Navigation rule: hub -> Can ho -> shortcut is 2 taps; collapsing must not add a third."""
    me = h.broker(7904)
    h.listings(me, 3)
    m = mini(me)
    for suffix in ("/shares", "/tools/marketing"):
        load(m, "/listings")
        found = m.page.evaluate(BY_TARGET_JS, suffix)
        assert found, f"no visible control to {suffix} on Can ho (needs one tap, no menu to open first)"
        assert found[0]["bottom"] <= 844, f"the control to {suffix} is below the first screen"
        m.page.locator(f'{VIEW} [href$="{suffix}"], {VIEW} [data-go="{suffix}"]').first.click()
        m.settle(400)
        assert m.path().rstrip("/").endswith(suffix), f"one tap must land on {suffix}, got {m.path()}"


def test_shortcuts_on_one_line(h, mini):
    me = h.broker(7905)
    h.listings(me, 3)
    m = mini(me)
    load(m, "/listings")
    boxes = []
    for suffix in ("/shares", "/tools/marketing"):
        found = m.page.evaluate(BY_TARGET_JS, suffix)
        assert found, f"no visible control to {suffix}; both shortcuts must stay on Can ho"
        boxes.append(found[0])
    tops = [x["top"] for x in boxes]
    assert max(tops) - min(tops) < LINE_TOLERANCE, f"shortcuts sit on different lines (tops {tops}); collapse them into one line"
    # side by side (not stacked on each other) and still comfortable to tap
    first, second = sorted(boxes, key=lambda x: x["left"])
    assert first["right"] <= second["left"] + 1, f"the two shortcuts overlap: {boxes}"
    assert min(x["bottom"] - x["top"] for x in boxes) >= 32, f"a shortcut is too short to tap (< 32 px): {boxes}"


# ------------------------------------------------------------------ 3. first card height
def test_first_card_in_top_part_of_screen(h, mini):
    me = h.broker(7906)
    h.listings(me, 4)
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "first listing card")
    top = m.page.evaluate("() => Math.round(document.querySelector('.view:not([hidden]) .tn-lc').getBoundingClientRect().top)")
    assert top <= FIRST_CARD_TOP_MAX, f"first listing card starts at {top}px of an 844px screen; limit {FIRST_CARD_TOP_MAX}px"


def test_first_card_gain_does_not_hide_the_tools(h, mini):
    """The card must come up by tidying, not by hiding: search, filter, the pet quick chip and the
    select-to-send button all stay visible above the first card (spec B2)."""
    me = h.broker(7915)
    h.listings(me, 4)
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "first listing card")
    got = m.page.evaluate(r"""() => {
      const v = document.querySelector('.view:not([hidden])');
      const card = v.querySelector('.tn-lc').getBoundingClientRect();
      const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
        return (r.width > 0 && r.height > 0) ? {top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)} : null; };
      const sel = Array.from(v.querySelectorAll('button, a, [role=button]')).find((e) => /chọn để gửi/i.test(e.innerText || '') && box(e));
      return {card: Math.round(card.top), search: box(v.querySelector('input[type=search]')),
              filter: box(v.querySelector('[aria-label^="Bộ lọc"]')), pet: box(v.querySelector('[data-q="pet"]')),
              select: box(sel)}; }""")
    for name in ("search", "filter", "pet", "select"):
        assert got[name], f"'{name}' is not visible on Can ho any more: {got}"
        assert got[name]["bottom"] <= got["card"] + 1, f"'{name}' sits below the first card: {got}"
    assert got["pet"]["h"] >= 32 and got["select"]["h"] >= 32, f"chips or the select button shrunk below 32 px: {got}"


def test_first_card_gain_does_not_hide_the_tools(h, mini):
    """The card must come up by tidying, not by hiding: search, filter, the pet quick chip and the
    select-to-send button all stay visible above the first card (spec B2)."""
    me = h.broker(7915)
    h.listings(me, 4)
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "first listing card")
    got = m.page.evaluate(r"""() => {
      const v = document.querySelector('.view:not([hidden])');
      const card = v.querySelector('.tn-lc').getBoundingClientRect();
      const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
        return (r.width > 0 && r.height > 0) ? {top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height)} : null; };
      const sel = Array.from(v.querySelectorAll('button, a, [role=button]')).find((e) => /chọn để gửi/i.test(e.innerText || '') && box(e));
      return {card: Math.round(card.top), search: box(v.querySelector('input[type=search]')),
              filter: box(v.querySelector('[aria-label^="Bộ lọc"]')), pet: box(v.querySelector('[data-q="pet"]')),
              select: box(sel)}; }""")
    for name in ("search", "filter", "pet", "select"):
        assert got[name], f"'{name}' is not visible on Can ho any more: {got}"
        assert got[name]["bottom"] <= got["card"] + 1, f"'{name}' sits below the first card: {got}"
    assert got["pet"]["h"] >= 32 and got["select"]["h"] >= 32, f"chips or the select button shrunk below 32 px: {got}"


# ------------------------------------------------------------------ 4. English pet label
LABELS_JS = r"""() => {
  const out = [document.body.innerText];
  document.querySelectorAll('[aria-label], [title], [placeholder]').forEach((e) => {
    const r = e.getBoundingClientRect();
    if (r.width && r.height) out.push(e.getAttribute('aria-label') || '', e.getAttribute('title') || '');
  });
  return out.join('\n');
}"""
PET_EN = re.compile(r"pet[\s_-]*friendly", re.I)
PET_VI = "thu cung"   # folded form of "thu cung": the owner picked "Nuoi thu cung" (30/10); only the key words are required


def _fold(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().replace("đ", "d")) if unicodedata.category(c) != "Mn")


def _visible_text(m, selector):
    return m.page.evaluate("""(sel) => Array.from(document.querySelectorAll(sel)).filter((e) => {
        const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
        .map((e) => (e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).join(' | ')""", selector)


def test_no_english_pet_label(h, mini):
    me = h.broker(7907)
    h.listings(me, 2)
    m = mini(me)
    load(m, "/listings")
    base = m.page.evaluate(LABELS_JS)
    assert not PET_EN.search(base), "English 'Pet friendly' still shown on the list screen"
    assert PET_VI in _fold(_visible_text(m, f'{VIEW} [data-q="pet"]')), "the pet quick chip must carry the Vietnamese wording (Nuoi thu cung)"
    m.page.locator(f'{VIEW} [aria-label^="Bộ lọc"]').first.click()
    m.settle(500)
    # the filter sheet branch must really be reached: its pet switch is on screen
    assert m.page.locator("#f-pet").count() == 1 and m.page.locator("#f-pet").is_visible(), "filter sheet did not open or has no pet switch"
    sheet = m.page.evaluate(LABELS_JS)
    assert not PET_EN.search(sheet), "English 'Pet friendly' still shown in the filter sheet"
    assert PET_VI in _fold(_visible_text(m, "#f-pet")), "the pet switch in the filter sheet must carry the Vietnamese wording"


def test_no_english_pet_label_on_active_chip(h, mini):
    me = h.broker(7909)
    h.listings(me, 2)
    m = mini(me)
    load(m, "/listings")
    m.wait('[data-q="pet"]', "pet quick chip")
    m.page.locator(f'{VIEW} [data-q="pet"]').first.click()
    m.settle(500)
    assert not PET_EN.search(m.page.evaluate(LABELS_JS)), "English 'Pet friendly' shown after the pet filter is on"
    assert PET_VI in _fold(_visible_text(m, f'{VIEW} [data-k="pet"]')), "the active pet chip must carry the Vietnamese wording"


def test_pet_filter_via_sheet_makes_active_chip(h, mini):
    """The third place of the old label: turn the pet switch on in the filter sheet and apply. Guard: hooks stay."""
    me = h.broker(7916)
    h.listings(me, 2)
    m = mini(me)
    load(m, "/listings")
    m.page.locator(f'{VIEW} [aria-label^="Bộ lọc"]').first.click()
    m.settle(500)
    m.page.locator("#f-pet").click()
    m.page.locator("#f-apply").click()
    m.settle(500)
    assert m.page.locator(f'{VIEW} [data-k="pet"]').count() == 1, "applying the pet switch must give the active pet chip"
    assert not PET_EN.search(m.page.evaluate(LABELS_JS)), "English 'Pet friendly' shown after filtering from the sheet"


def test_pet_filter_still_works(h, mini):
    """Guard: the quick chip and its active chip keep their hooks, only the wording changes."""
    me = h.broker(7908)
    h.listings(me, 2)
    m = mini(me)
    load(m, "/listings")
    m.wait('[data-q="pet"]', "pet quick chip")
    m.page.locator(f'{VIEW} [data-q="pet"]').first.click()
    m.settle(500)
    assert m.page.locator(f'{VIEW} [data-k="pet"]').count() == 1, "an active pet chip must appear after tapping the quick chip"


# ------------------------------------------------------------------ 5. missing mark on the photo (Q4 = B)
# One broker, three cards that differ in what the server calls missing: 0, 1 and several fields.
FULL = {"district": "Sơn Trà", "bedrooms": 2.0, "bathrooms": 2.0, "price_vnd": 9_000_000.0, "area_m2": 60.0,
        "furnishing": "full", "amenities": ["pool", "gym", "parking"], "available_from": "2026-11-01",
        "primary_phone": "0905123456"}


def _make(uid, tag, drop=(), photos=4):
    parsed = {k: v for k, v in FULL.items() if k not in drop}
    parsed["building_name"] = tag
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}-{i}" for i in range(photos)],
                             raw_text=f"Cho thue {tag}", parsed=parsed, missing_fields=[])


def server_missing(lid):
    """What the server tells the page: the only source the number may come from."""
    return [x["field"] for x in api.listing_summary(db.get_listing(lid))["quality_missing"]]


def three_cards(h, mini, uid):
    me = h.broker(uid)
    ids = {"none": _make(me, "FULLTOA"), "one": _make(me, "ONETOA", drop=("amenities",)),
           "many": _make(me, "MANYTOA", drop=("amenities", "bathrooms", "area_m2"))}
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "listing cards")
    return m, ids


CARDS_JS = r"""() => Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).map((c) => {
  const ph = c.querySelector('.tn-ph').getBoundingClientRect();
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const inside = (r) => r.left >= ph.left - 1 && r.right <= ph.right + 1 && r.top >= ph.top - 1 && r.bottom <= ph.bottom + 1;
  const hit = (e) => { const r = e.getBoundingClientRect(); const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    return [[-15, -15], [15, -15], [-15, 15], [15, 15], [0, 0]].every(([dx, dy]) => { const t = document.elementFromPoint(cx + dx, cy + dy); return t && e.contains(t); }); };
  const marks = Array.from(c.querySelectorAll('a, button, [role=button]')).filter((e) => vis(e) && inside(e.getBoundingClientRect()) && /\d/.test(e.innerText || ''))
    .map((e) => { const r = e.getBoundingClientRect(); return {text: (e.innerText || '').trim(), w: Math.round(r.width), h: Math.round(r.height), tap32: hit(e)}; });
  // anything that still opens the edit form for one field, or lists missing labels, outside the photo
  const strays = Array.from(c.querySelectorAll('[data-edit-field], [data-photo-link]')).filter((e) => vis(e) && !inside(e.getBoundingClientRect()))
    .map((e) => (e.innerText || e.getAttribute('data-edit-field') || '').trim());
  const outsideText = Array.from(c.querySelectorAll('*')).filter((e) => vis(e) && !inside(e.getBoundingClientRect()) && !e.children.length)
    .map((e) => e.textContent.trim()).filter((t) => /thiếu|^\+\s*(giá|ảnh|phòng ngủ|WC|diện tích|tiện ích|ngày trống)/i.test(t));
  return {id: c.getAttribute('data-id'), marks, strays, outsideText, phW: Math.round(ph.width)};
})"""


def test_card_missing_is_not_a_strip(h, mini):
    m, ids = three_cards(h, mini, 7910)
    cards = m.page.evaluate(CARDS_JS)
    assert len(cards) == 3, cards
    for c in cards:
        assert not c["outsideText"], f"a 'missing' strip or chips are still drawn outside the photo: {c}"
        assert not c["strays"], f"a field chip that opens the edit form is still outside the photo: {c}"


def test_card_missing_mark_number_equals_server_count(h, mini):
    """The number is the count of fields the server calls missing (same list the chips used), per card;
    a card the server calls complete has no mark at all."""
    m, ids = three_cards(h, mini, 7911)
    counts = {k: len(server_missing(v)) for k, v in ids.items()}
    assert counts["none"] == 0 and counts["one"] == 1 and counts["many"] >= 3, f"fixture drifted from the server rule: {counts}"
    by_id = {c["id"]: c for c in m.page.evaluate(CARDS_JS)}
    for key, lid in ids.items():
        c = by_id[lid]
        if counts[key] == 0:
            assert not c["marks"], f"complete listing must have no missing mark: {c}"
            continue
        assert len(c["marks"]) == 1, f"{key}: expected one numbered mark on the photo, found {c['marks']}"
        mk = c["marks"][0]
        assert [int(x) for x in re.findall(r"\d+", mk["text"])] == [counts[key]], f"{key}: the mark must show {counts[key]}, shows {mk['text']!r}"
        assert "thiếu" in mk["text"].lower(), f"owner chose the mark '3 thiếu': a bare number on a photo reads as a photo count, shows {mk['text']!r}"
        assert mk["w"] < c["phW"] * 0.6, f"the mark is not small: {mk}"
        assert mk["tap32"], f"the mark has less than a 32 px tappable area (or something covers it): {mk}"


def _tap_mark(m, lid):
    mark = m.page.evaluate_handle(r"""(id) => { const c = Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).find((x) => x.getAttribute('data-id') === id);
      const ph = c.querySelector('.tn-ph').getBoundingClientRect();
      return Array.from(c.querySelectorAll('a, button, [role=button]')).find((e) => { const r = e.getBoundingClientRect();
        return r.width > 0 && r.left >= ph.left - 1 && r.right <= ph.right + 1 && r.top >= ph.top - 1 && r.bottom <= ph.bottom + 1 && /\d/.test(e.innerText || ''); }); }""", lid).as_element()
    assert mark is not None, "no numbered mark on the photo"
    mark.click()
    m.settle(600)


def test_card_missing_mark_opens_edit_form_on_first_missing_field(h, mini):
    m, ids = three_cards(h, mini, 7912)
    lid = ids["many"]
    first = server_missing(lid)[0]
    assert first != "photos", "fixture must not start with the photo field (that case goes to the bot link)"
    _tap_mark(m, lid)
    assert "/listings/" in m.path() and "edit" in m.path(), f"tapping the mark must open the edit form, got {m.path()}"
    assert lid in m.path() or lid.replace(":", "%3A") in m.path(), f"edit form of another listing: {m.path()}"
    m.wait(f'[data-row="{first}"]', f"form row of the first missing field {first}")
    focused = m.page.evaluate("(f) => { const r = document.querySelector('.view:not([hidden]) [data-row=\"' + f + '\"]'); return !!r && r.contains(document.activeElement); }", first)
    assert focused, f"the first missing field ({first}) must be focused after the tap"


def test_card_missing_mark_photo_first_keeps_bot_link(h, mini, monkeypatch):
    """Spec C1: when the first missing field is photos, the mark keeps the photo deep link behaviour of today."""
    import config
    monkeypatch.setattr(config, "BOT_USERNAME", "TrueNestTestBot")
    me = h.broker(7917)
    lid = _make(me, "PHOTOTOA", photos=1)
    assert server_missing(lid)[0] == "photos", "fixture must start with the photo field"
    assert api.listing_summary(db.get_listing(lid))["photos_deep_link"], "deep link not built; fixture invalid"
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "listing card")
    before = len(m.tg()["links"])
    _tap_mark(m, lid)
    links = m.tg()["links"][before:]
    assert any("photos_" in u for u in links), f"tapping the mark with photos first must hand the bot photo link to Telegram, got {links}"


# ------------------------------------------------------------------ 6. same building hint (Q5 = A)
def _same_building(h, mini, uid):
    me = h.broker(uid)
    a = h.listing(me, "SAMEBLD", price=9_000_000.0)
    b = h.listing(me, "SAMEBLD", price=10_000_000.0)
    c = h.listing(me, "LONELYBLD", price=11_000_000.0)
    m = mini(me)
    load(m, "/listings")
    m.wait(".tn-lc", "listing card")
    return m, (a, b, c)


HINT_JS = r"""() => Object.fromEntries(Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).map((c) => {
  const t = Array.from(c.querySelectorAll('*')).filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.children.length; })
    .map((e) => e.textContent).join(' | ');
  return [c.getAttribute('data-id'), t]; }))"""


def test_same_building_hidden_outside_select_mode(h, mini):
    m, _ = _same_building(h, mini, 7913)
    text = _fold(m.page.evaluate("() => document.querySelector('.view:not([hidden])').innerText"))
    assert "cung toa" not in text, "the same-building hint is shown on the plain list; it belongs to select mode only"


def test_same_building_in_select_mode_says_other_listing(h, mini):
    m, (a, b, c) = _same_building(h, mini, 7914)
    m.tap_text("Chọn để gửi", "select mode")
    m.settle(600)
    cards = {k: _fold(v) for k, v in m.page.evaluate(HINT_JS).items()}
    for lid in (a, b):
        assert "cung toa" in cards[lid], f"select mode must show the same-building hint on both listings of one building: {cards[lid]}"
        assert "voi can khac" in cards[lid], f"the hint must say 'with another listing' (what it is compared to): {cards[lid]}"
    assert "cung toa" not in cards[c], "a listing alone in its building must not get the hint"


def test_same_building_hint_gone_after_leaving_select_mode(h, mini):
    m, _ = _same_building(h, mini, 7918)
    m.tap_text("Chọn để gửi", "select mode")
    m.settle(600)
    assert "cung toa" in _fold(m.page.evaluate("() => document.querySelector('.view:not([hidden])').innerText")), "hint should show in select mode"
    left = m.page.evaluate(r"""() => { const v = document.querySelector('.view:not([hidden])');
      const b = Array.from(v.querySelectorAll('button, a, [role=button]')).find((e) => /^(hủy|huỷ|thoát|xong|đóng)/i.test((e.innerText || e.getAttribute('aria-label') || '').trim()) && e.getBoundingClientRect().width > 0);
      if (b) { b.click(); return true; } return false; }""")
    assert left, "no visible Cancel control found in select mode (today it is the 'Huy' button); cannot test the way out"
    m.settle(600)
    assert "cung toa" not in _fold(m.page.evaluate("() => document.querySelector('.view:not([hidden])').innerText")), "hint still shown after leaving select mode"
