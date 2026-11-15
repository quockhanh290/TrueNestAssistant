"""REDESIGN R2FIX acceptance (Opus, 07/11/2026) — two defects seen in the 390px shots (.coord/redesign/r2shots):

L1  Chọn để gửi (Quản lý căn select mode): the pick column narrows the row and the area slot is cut to '…',
    so the row shows 2 of the 3 spec slots. Owner 06/11: a listing row ALWAYS shows bedrooms, WC, area.
L2  Chọn để gửi: the bottom button 'Tiếp (0)' shows (greyed) before anything is picked. CLAUDE.md (owner
    05/11, P2): on the pick-to-send screens the bottom button shows only once at least one item is picked.

The checks measure the rendered page (390x844, real Chromium), not the markup: a slot counts as visible when
its whole box sits inside the row text column and nothing between it and the row clips it.
"""
import pathlib
import sys

import pytest


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import Harness, Mini, VIEW  # noqa: E402
import db  # noqa: E402

pytest.importorskip("playwright.sync_api")

ROW = ".tn-cr"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def full_listing(uid, tag, price=9_500_000.0):
    """Sendable (status, price, one photo) with all three specs: 2 PN, 3 WC, 61 m²."""
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"], raw_text=f"Cho thue {tag}",
                             parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "street": "12 Hà Bổng",
                                     "bedrooms": 2.0, "bathrooms": 3.0, "area_m2": 61.0, "price_vnd": price,
                                     "building_name": tag, "furnishing": "full", "primary_phone": "0911222333"},
                             missing_fields=[])


# For one row: the three .tn-sp slots, each with its text, whether its box lies inside the row text column
# (.tn-cr__b), and every ancestor up to the row that clips (scrollWidth > clientWidth with overflow hidden).
_SLOTS_JS = """
(row) => {
  const body = row.querySelector('.tn-cr__b') || row;
  const b = body.getBoundingClientRect();
  return Array.from(row.querySelectorAll('.tn-sp')).map(sp => {
    const r = sp.getBoundingClientRect();
    const clips = [];
    for (let el = sp.parentElement; el && el !== row.parentElement; el = el.parentElement) {
      const cs = getComputedStyle(el);
      if (cs.overflowX !== 'visible' && el.scrollWidth > el.clientWidth + 1)
        clips.push((el.className || el.tagName) + ' ' + el.scrollWidth + '>' + el.clientWidth);
    }
    return {text: sp.innerText.replace(/\\s+/g, ' ').trim(), left: r.left, right: r.right, width: r.width,
            bodyLeft: b.left, bodyRight: b.right, clips: clips};
  });
}
"""


def assert_rows_show_three_slots(m, ids, where):
    for lid in ids:
        row = m.page.locator(f'{VIEW} {ROW}[data-id="{lid}"]').first
        slots = row.evaluate(_SLOTS_JS)
        texts = [s["text"] for s in slots]
        assert len(slots) == 3, f"{where} row {lid}: want 3 spec slots, got {texts}"
        for s in slots:
            assert s["width"] > 0, f"{where} row {lid}: slot {s['text']!r} has no width"
            assert s["left"] >= s["bodyLeft"] - 0.5 and s["right"] <= s["bodyRight"] + 0.5, \
                f"{where} row {lid}: slot {s['text']!r} spills out of the text column {s}"
            assert not s["clips"], f"{where} row {lid}: slot {s['text']!r} is clipped by {s['clips']}"
        assert "2" in texts[0] and "3" in texts[1] and "61" in texts[2], f"{where} row {lid}: {texts}"


def _enter_select(m):
    m.open("/listings")
    m.wait(ROW + "[data-id]", "list rows")
    m.tap_text("Chọn để gửi", "list: select button")
    m.wait(".tn-sel[data-pick]", "select mode: pick column")


# ============================================================ L1
def test_select_mode_rows_keep_all_three_spec_slots_visible(h, mini):
    me = h.broker(9701)
    ids = [full_listing(me, f"Sun Riverside {i}") for i in range(3)]
    m = mini(me)
    _enter_select(m)
    assert_rows_show_three_slots(m, ids, "select mode, nothing picked")
    for lid in ids[:2]:
        m.tap(f'.tn-sel[data-pick="{lid}"]', f"pick {lid}")
    assert_rows_show_three_slots(m, ids, "select mode, 2 picked")


def test_plain_list_rows_keep_three_spec_slots_visible(h, mini):
    """Measured on 68fa4bf: with all three specs present ('2PN 3WC 61m²') the plain list row clips too
    (163 px of text in 160 px), so L1 is not only the select mode."""
    me = h.broker(9702)
    ids = [full_listing(me, f"Sun Riverside {i}") for i in range(3)]
    m = mini(me)
    m.open("/listings")
    m.wait(ROW + "[data-id]", "list rows")
    assert_rows_show_three_slots(m, ids, "plain list")


def test_matches_rows_keep_three_spec_slots_visible(h, mini):
    """Căn hợp với khách uses the same row with a pick column."""
    me = h.broker(9704)
    ids = [full_listing(me, f"Sun Riverside {i}") for i in range(3)]
    cid = h.client(me, name="Lan")
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(ROW + "[data-id]", "matches rows")
    shown = [lid for lid in ids if m.count(f'{ROW}[data-id="{lid}"]')]
    assert shown, "matches: none of the full listings is listed for this client (fixture problem)"
    assert_rows_show_three_slots(m, shown, "matches")


# ============================================================ L2
def test_select_mode_bottom_button_only_after_first_pick(h, mini):
    me = h.broker(9703)
    a, b = full_listing(me, "PICKA"), full_listing(me, "PICKB")
    m = mini(me)
    _enter_select(m)
    assert m.main_button() is None, f"nothing picked: no bottom button, got {m.main_button()}"
    m.tap(f'.tn-sel[data-pick="{a}"]', "pick a")
    btn = m.main_button()
    assert btn and not btn["disabled"] and "1" in btn["text"], f"one picked: enabled 'Tiếp (1)', got {btn}"
    m.tap(f'.tn-sel[data-pick="{b}"]', "pick b")
    assert "2" in (m.main_button() or {}).get("text", ""), m.main_button()
    m.tap(f'.tn-sel[data-pick="{a}"]', "unpick a")
    m.tap(f'.tn-sel[data-pick="{b}"]', "unpick b")
    assert m.main_button() is None, f"all unpicked: the button hides again, got {m.main_button()}"
    # Kept behaviour: Huỷ leaves select mode; still no bottom button on the plain list.
    m.tap("[data-select-cancel]", "cancel select")
    assert m.main_button() is None, m.main_button()


# ============================================================ L3, L4 (owner, iPhone, 07/11 22:11)
def test_detail_has_no_blank_band_before_hoat_dong(h, mini):
    """L3: on the broker detail page a ~144 px blank band sat between the Khách hợp / Sửa / Bài đăng group and
    'Hoạt động' (app2.css: .tn-detail .tn-sec--gap{padding-top:144px} overrides the 40 px rule; no mock asks
    for it). The heading must start within 48 px of that group, like the other section gaps."""
    me = h.broker(9705)
    lid = full_listing(me, "GAPDETAIL")
    m = mini(me)
    m.open(f"/listings/{lid}")
    m.wait(".tn-detail-work", "detail: work group")
    gap = m.page.evaluate("""() => {
      const v = document.querySelector('%s');
      const work = v.querySelector('.tn-detail-work');
      // ACTHEAD 08/11: 'Hoạt động' hides when the listing has no activity; measure to the first VISIBLE heading after the group.
      const vis = e => { const r = e.getBoundingClientRect(); return !e.closest('[hidden]') && r.height > 2 && getComputedStyle(e).display !== 'none'; };
      const head = Array.from(v.querySelectorAll('.tn-sec')).find(e => vis(e) && (work.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING));
      if (!work || !head) return null;
      const text = head.querySelector('h2, h3, b, span') || head;
      return text.getBoundingClientRect().top - work.getBoundingClientRect().bottom;
    }""" % VIEW)
    assert gap is not None, "detail: no work group or no visible heading after it"
    assert 0 <= gap <= 48, f"detail: {gap:.0f} px between the work group and the next heading (want <= 48)"


def test_edit_suggestion_chips_line_up(h, mini):
    """L4: in the edit form the amenity suggestions ('Gợi ý: Ban công, Bếp đầy đủ, …') sit on uneven rows: the
    first chip is higher than the rest of its row and rows are far apart. Every suggestion chip has the same
    height, chips on one row share the same top (±1 px), and the space between rows is at most 12 px."""
    me = h.broker(9706)
    lid = full_listing(me, "CHIPEDIT")
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.wait('[data-tag-list] .tn-fr__hint [data-tag-value]', "edit: suggestion chips")
    lists = m.page.evaluate("""() => Array.from(document.querySelectorAll('%s [data-tag-list]')).map(list => {
      const hint = list.querySelector('.tn-fr__hint');
      if (!hint) return null;
      return {field: list.getAttribute('data-tag-list'),
              chips: Array.from(hint.querySelectorAll('[data-tag-value]')).map(b => {
                const r = b.getBoundingClientRect(); return {t: b.textContent.trim(), top: r.top, bottom: r.bottom, h: r.height};
              })};
    }).filter(Boolean)""" % VIEW)
    assert lists, "edit: no tag list with suggestions"
    for lst in lists:
        chips = lst["chips"]
        assert len(chips) >= 2, f"{lst['field']}: want >= 2 suggestions to compare, got {chips}"
        heights = {round(c["h"]) for c in chips}
        assert max(heights) - min(heights) <= 1, f"{lst['field']}: chip heights differ {sorted(heights)}"
        rows = []
        for c in sorted(chips, key=lambda c: c["top"]):
            if rows and abs(c["top"] - rows[-1][0]["top"]) <= 1:
                rows[-1].append(c)
            elif rows and c["top"] < rows[-1][0]["bottom"]:
                raise AssertionError(f"{lst['field']}: chip {c['t']!r} top {c['top']:.0f} is off its row "
                                     f"{[x['t'] for x in rows[-1]]} top {rows[-1][0]['top']:.0f}")
            else:
                rows.append([c])
        for a, b in zip(rows, rows[1:]):
            space = b[0]["top"] - max(x["bottom"] for x in a)
            assert space <= 12, f"{lst['field']}: {space:.0f} px between suggestion rows {[x['t'] for x in a]} " \
                                f"and {[x['t'] for x in b]} (want <= 12)"


# ============================================================ L5, L6 (owner, iPhone, 07/11 22:15)
def _jpg(color, w=1200, hgt=900):
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, hgt), color).save(buf, "JPEG", quality=80)
    return buf.getvalue()


def photo_listing(uid, tag, n=3):
    """A sendable listing with n real landscape JPEGs stored the way the bot stores them."""
    from media import photos
    from media import listing_photos
    entries = []
    for i in range(n):
        stored = photos.store_photo_bytes(_jpg(((60 * i) % 255, 120, 180)), "image/jpeg")
        assert stored, "store_photo_bytes failed"
        entries = listing_photos.add_entry(entries, web_url=stored[0])
    return db.create_listing(uid, status="submitted", photos=entries, raw_text=f"Cho thue {tag}",
                             parsed={"district": "Sơn Trà", "bedrooms": 2.0, "bathrooms": 2.0, "area_m2": 60.0,
                                     "price_vnd": 12_500_000.0, "building_name": tag, "furnishing": "full",
                                     "primary_phone": "0911222333"}, missing_fields=[])


def test_photo_viewer_counter_is_a_pill_and_no_next_photo_peeks(h, mini):
    """L5: tapping the detail photo opens .tn-viewer; the '1/N' counter became a full-height dark bar because
    .tn-gallery__count has both top:10px (base) and bottom:10px (R1), and only '.tn-detail .tn-gallery__count'
    resets top — the viewer is appended to body, outside .tn-detail. The counter must stay a small pill, and the
    first photo box must fill the viewport width with the second photo fully off screen."""
    me = h.broker(9707)
    lid = photo_listing(me, "VIEWER")
    m = mini(me)
    m.open(f"/listings/{lid}")
    m.wait("[data-gallery] img", "detail: gallery photo")
    m.tap("[data-gallery]", "detail: open the photo viewer")
    m.page.wait_for_selector(".tn-viewer .tn-gallery__track img", timeout=4000)
    got = m.page.evaluate("""() => {
      const v = document.querySelector('.tn-viewer');
      const c = v.querySelector('.tn-gallery__count');
      const imgs = Array.from(v.querySelectorAll('.tn-gallery__track img')).map(i => i.getBoundingClientRect());
      return {vw: window.innerWidth, count: c ? c.getBoundingClientRect().height : null,
              countText: c ? c.textContent.trim() : null,
              first: imgs[0] ? {l: imgs[0].left, w: imgs[0].width} : null,
              second: imgs[1] ? {l: imgs[1].left} : null};
    }""")
    assert got["countText"] == "1/3", got
    assert got["count"] is not None and got["count"] <= 32, f"viewer counter is {got['count']:.0f} px tall (want a pill <= 32)"
    assert got["first"] and abs(got["first"]["l"]) <= 1 and abs(got["first"]["w"] - got["vw"]) <= 1, \
        f"viewer: first photo box {got['first']} must span the {got['vw']} px viewport"
    assert got["second"] and got["second"]["l"] >= got["vw"] - 1, f"viewer: second photo peeks in at {got['second']}"


def _font_of(m, selector):
    return m.page.evaluate("(s) => { const e = document.querySelector(s); return e ? getComputedStyle(e).fontFamily : null; }",
                           f"{VIEW} {selector}")


def test_row_prices_use_the_number_font(h, mini):
    """L6: CLAUDE.md — Space Grotesk for prices and numbers. The row price .tn-pr uses var(--f-body)
    (Be Vietnam Pro) in the Quản lý căn and Căn hợp rows; the detail price (.tn-dp > .tn-num) is already right."""
    me = h.broker(9708)
    lid = full_listing(me, "FONTROW")
    cid = h.client(me, name="Lan")
    m = mini(me)
    m.open("/listings")
    m.wait(f'{ROW}[data-id="{lid}"] .tn-pr', "list: row price")
    fam = _font_of(m, f'{ROW}[data-id="{lid}"] .tn-pr')
    assert fam and fam.lstrip().strip('"\'').startswith("Space Grotesk"), f"list row price font: {fam}"
    m.open(f"/clients/{cid}/matches")
    m.wait(f"{ROW} .tn-pr", "matches: row price")
    fam = _font_of(m, f"{ROW} .tn-pr")
    assert fam and fam.lstrip().strip('"\'').startswith("Space Grotesk"), f"matches row price font: {fam}"
    m.open(f"/listings/{lid}")
    m.wait(".tn-dp .tn-num", "detail price")
    fam = _font_of(m, ".tn-dp .tn-num")
    assert fam and fam.lstrip().strip('"\'').startswith("Space Grotesk"), f"detail price font (guard): {fam}"
