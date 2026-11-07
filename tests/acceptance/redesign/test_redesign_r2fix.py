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
        if (p / "bot.py").exists() and (p / "locations.py").exists():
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
