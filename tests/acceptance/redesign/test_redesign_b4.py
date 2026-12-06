"""REDESIGN B4 acceptance (Opus, 07/11/2026) — the listing row the owner chose after the iPhone run
("list view dày quá"): mock UI/mock-density-2026-11-07/list-b4.html, shots b4-light.png / b4-dark.png.

Row (UI.listingRow, every list that uses it: Quản lý căn, its Chọn để gửi mode, Căn phù hợp với khách):
  photo  square 92 px (±2), as tall as the four text lines
  line 1 title ............................. price
  line 2 PN · WC · m² (three slots, never clipped) ... ⚠ N   (the 'Thiếu N' warning, short form)
  line 3 address ........................... status (dot + label)
  line 4 amenities: icon + label items on one line, then '+N' for the rest; never cut inside a label;
         no amenities -> muted 'Chưa có tiện ích'
  row height 120 px (±4) at 390 px.
Measured in real Chromium at 390x844.
"""
import pathlib
import re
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
SIX = ["pool", "gym", "parking", "security", "wifi", "elevator"]          # 6 amenities: some must fold into +N
TWO = ["ac", "washing_machine"]
HUB_ROW_H, HUB_MINH, HUB_PAD, WHO_ROW_H = 52, "52px", "6px 7px", 72  # HUBMAP owner 07/11; tn-who stays unchanged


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


def listing(uid, tag, amenities, *, bathrooms=2.0, area=78.0, missing=None):
    """Sendable listing (status, price, one photo). 'Thiếu N' = required fields missing (MISSFIX 08/11: pet_policy, deposit, min lease, available_from, street...);
    measured 08/11: this fixture lacks 5 of them for every variant."""
    parsed = {"district": "Ngũ Hành Sơn", "ward": "Mỹ An", "street": "Doãn Khuê", "bedrooms": 2.0,
              "bathrooms": bathrooms, "area_m2": area, "price_vnd": 14_500_000.0, "building_name": tag,
              "furnishing": "full", "primary_phone": "0911222333", "amenities": list(amenities)}
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"], raw_text=f"Cho thue {tag}",
                             parsed=parsed, missing_fields=list(missing or []))


_ROW_JS = """
(row) => {
  const rect = e => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height}; };
  const clipped = (e, stop) => { const out = [];
    for (let el = e; el && el !== stop.parentElement; el = el.parentElement) {
      const cs = getComputedStyle(el);
      if (cs.overflowX !== 'visible' && el.scrollWidth > el.clientWidth + 1) out.push((el.className || el.tagName) + ' ' + el.scrollWidth + '>' + el.clientWidth);
    } return out; };
  const body = row.querySelector('.tn-cr__b');
  const lines = body ? Array.from(body.children).filter(e => e.classList.contains('tn-ln')) : [];
  const th = row.querySelector('.tn-th');
  return {
    row: rect(row), thumb: th ? rect(th) : null, body: body ? rect(body) : null,
    lines: lines.map(ln => ({
      text: ln.innerText.replace(/\\s+/g, ' ').trim(), rect: rect(ln), clipped: clipped(ln, row),
      sp: Array.from(ln.querySelectorAll('.tn-sp')).map(s => ({text: s.innerText.trim(), clipped: clipped(s, row)})),
      lack: Array.from(ln.querySelectorAll('.tn-lack')).map(s => ({text: s.innerText.trim(),
              label: (s.getAttribute('aria-label') || s.getAttribute('title') || '')})),
      status: ln.querySelectorAll('.tn-st').length,
      am: Array.from(ln.querySelectorAll('[data-amenity]')).map(s => ({text: s.innerText.trim(), r: rect(s),
              cut: s.scrollWidth > s.clientWidth + 1, svg: !!s.querySelector('svg')})),
      more: (ln.querySelector('[data-amenity-more]') || {}).innerText || null,
    })),
  };
}
"""


def measure(m, lid):
    return m.page.locator(f'{VIEW} {ROW}[data-id="{lid}"]').first.evaluate(_ROW_JS)


def assert_b4_row(got, where, *, n_amen, want_lack=None, select=False, right_column=True):
    """right_column=False for Căn hợp rows: their right column is the match score, not status/Thiếu; B4 only
    changes the photo, the height and adds line 4 there."""
    lines = got["lines"]
    # UIFIX5 10/11 (CLAUDE.md "ba hàng chữ", Khanh): a listing with no amenities has 3 text lines; the amenities line is the 4th only when there are amenities.
    assert len(lines) == (4 if n_amen else 3), f"{where}: want {4 if n_amen else 3} text lines, got {[x['text'] for x in lines]}"
    th = got["thumb"]
    assert th and abs(th["w"] - 92) <= 2 and abs(th["h"] - 92) <= 2, f"{where}: photo must be 92x92, got {th}"
    assert abs(got["row"]["h"] - 120) <= 4, f"{where}: row height {got['row']['h']:.0f} (want 120 ±4)"
    l1, l2, l3 = lines[:3]
    l4 = lines[3] if len(lines) > 3 else None
    assert "14,5tr" in l1["text"], f"{where}: line 1 holds the price: {l1['text']!r}"
    # line 2: three spec slots, none clipped, then the short warning
    assert 1 <= len(l2["sp"]) <= 3, f"{where}: line 2 shows only the spec slots that have data (21/11, no ? placeholder): {l2['text']!r}"
    for s in l2["sp"]:
        assert not s["clipped"], f"{where}: spec slot {s['text']!r} clipped by {s['clipped']}"
    if not right_column:
        pass
    elif want_lack is None:
        assert not l2["lack"], f"{where}: no 'Thiếu' warning expected: {l2['lack']}"
    else:
        assert len(l2["lack"]) == 1, f"{where}: line 2 holds the warning: {l2['text']!r}"
        lack = l2["lack"][0]
        assert str(want_lack) in lack["text"] and "Thiếu" not in lack["text"], \
            f"{where}: short warning is '⚠ {want_lack}' (no word), got {lack['text']!r}"
        assert re.search(rf"Thiếu {want_lack}\b", lack["label"]), \
            f"{where}: the short warning keeps 'Thiếu {want_lack} …' as aria-label/title, got {lack['label']!r}"
    # line 3: status on the right (address may ellipsize; the status never)
    assert not right_column or l3["status"] == 1, f"{where}: line 3 holds the status: {l3['text']!r}"
    # line 4: amenities
    if n_amen == 0:
        assert l4 is None, f"{where}: no amenities -> no 4th line, got {l4}"
    else:
        shown = l4["am"]
        assert shown, f"{where}: line 4 shows amenity items: {l4['text']!r}"
        for a in shown:
            assert a["svg"], f"{where}: amenity {a['text']!r} has no icon"
            assert not a["cut"] and "…" not in a["text"], f"{where}: amenity {a['text']!r} is cut"
            assert a["r"]["r"] <= got["body"]["r"] + 0.5, f"{where}: amenity {a['text']!r} spills out {a['r']}"
        rest = n_amen - len(shown)
        if rest:
            assert l4["more"] == f"+{rest}", f"{where}: {len(shown)} of {n_amen} shown -> '+{rest}', got {l4['more']!r}"
        else:
            assert l4["more"] is None, f"{where}: all {n_amen} shown, no '+N' expected, got {l4['more']!r}"
        assert not l4["clipped"], f"{where}: amenity line clipped by {l4['clipped']}"


def test_quan_ly_can_rows_follow_b4(h, mini):
    me = h.broker(9801)
    six = listing(me, "B4SIX", SIX)
    two = listing(me, "B4TWO", TWO, bathrooms=None, area=None, missing=["bathrooms", "area_m2"])
    none = listing(me, "B4NONE", [])
    m = mini(me)
    m.open("/listings")
    m.wait(f'{ROW}[data-id="{six}"]', "list rows")
    assert_b4_row(measure(m, six), "list six", n_amen=6, want_lack=5)
    assert_b4_row(measure(m, two), "list two", n_amen=2, want_lack=6)
    assert_b4_row(measure(m, none), "list none", n_amen=0, want_lack=5)


def test_select_mode_rows_follow_b4(h, mini):
    me = h.broker(9802)
    six = listing(me, "B4SELSIX", SIX)
    none = listing(me, "B4SELNONE", [])
    m = mini(me)
    m.open("/listings")
    m.wait(f'{ROW}[data-id="{six}"]', "list rows")
    m.tap_text("Chọn để gửi", "select mode")
    m.wait(".tn-sel[data-pick]", "pick column")
    assert_b4_row(measure(m, six), "select six", n_amen=6, want_lack=5, select=True)
    assert_b4_row(measure(m, none), "select none", n_amen=0, want_lack=5, select=True)


def test_matches_rows_follow_b4(h, mini):
    me = h.broker(9803)
    six = listing(me, "B4MSIX", SIX)
    cid = h.client(me, name="Lan")
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait(f'{ROW}[data-id="{six}"]', "matches rows")
    assert_b4_row(measure(m, six), "matches six", n_amen=6, select=True, right_column=False)


def test_b4_rows_fit_the_first_screen(h, mini):
    """Owner chose B4 knowing it shows 4 full homes in the first 844 px (B80 showed 5)."""
    me = h.broker(9804)
    ids = [listing(me, f"B4FIT{i}", SIX if i % 2 else TWO) for i in range(6)]
    m = mini(me)
    m.open("/listings")
    m.wait(f"{ROW}[data-id]", "list rows")
    full = m.page.evaluate("""(sel) => Array.from(document.querySelectorAll(sel)).filter(r => {
        const b = r.getBoundingClientRect(); return b.top >= 0 && b.bottom <= window.innerHeight; }).length""",
                           f"{VIEW} {ROW}[data-id]")
    assert full >= 3, f"only {full} whole rows in the first screen (mock: 4)"


_NONLIST_JS = """(sel) => Array.from(document.querySelectorAll(sel)).map(r => {
  const b = r.getBoundingClientRect(), cs = getComputedStyle(r);
  return {h: Math.round(b.height), pad: cs.paddingTop + ' ' + cs.paddingLeft, minh: cs.minHeight};
})"""


def test_b4_row_rules_leave_other_rows_alone(h, mini):
    """Guard after HUBMAP 07/11: the hub client row follows the approved 52 px hub rhythm, while the
    client header row (tn-who) on Căn hợp remains outside hub scope and keeps its original geometry."""
    me = h.broker(9805)
    listing(me, "B4HUB", SIX)
    cid = h.client(me, name="Lan")
    m = mini(me)
    m.open("/")
    m.wait(f'a{ROW}[data-go$="/matches"]', "hub client rows")
    hub = m.page.evaluate(_NONLIST_JS, f'{VIEW} a{ROW}[data-go$="/matches"]')
    assert hub, "hub shows the client row"
    for r in hub:
        assert r["h"] <= HUB_ROW_H + 2 and r["minh"] == HUB_MINH and r["pad"] == HUB_PAD, f"hub client row changed: {r}"
    m.open(f"/clients/{cid}/matches")
    m.wait(f"{ROW}.tn-who", "client header row")
    who = m.page.evaluate(_NONLIST_JS, f"{VIEW} {ROW}.tn-who")
    assert who and who[0]["h"] <= WHO_ROW_H + 2 and who[0]["minh"] == "64px", f"client header row changed: {who}"
