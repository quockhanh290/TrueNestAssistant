"""REDESIGN FIX4 acceptance (Opus, 07/11/2026) — four defects, owner iPhone run 07/11 evening + coordinator checks.

F1  Edit form tag fields (Tiện ích, Điểm nổi bật): the "Thêm" button sits on its own line under the "Thêm mục…"
    input. Owner 07/11: the button goes on the SAME row as the input, and shows ONLY once the input has text.
F2  Client requirement summary prints "[, ]" for a client with no district/ward: client_area_label() joins
    accepted_areas, which arrives as the JSON text "[]" and is joined character by character. Shared by bot and
    web (db/client_rules.py), seen on the hub "Khách cần căn" row: "2PN [, ] 10tr-15tr apartment".
F3  The listing row lost the "Nháp · thiếu ảnh" label in 569fa92 (API still sends photo_badge, no v2 JS draws it).
    Owner popup 07/11: put it back on the listing row.
F4  Deal form (/deals/new, "Căn đã chốt"): "Không gắn căn" sits 12 px lower than "Chọn căn" on the same row,
    pushed by the global block-spacing rule in app2.css (`:where(...) > .tn-btn + .tn-btn {margin-top}`).

Checks measure the rendered page (390x844, real Chromium) where layout is the claim.
"""
import json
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
from db import client_rules  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    pytest.importorskip("playwright.sync_api")
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def full_listing(uid, tag, photos=True):
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}"] if photos else [],
                             raw_text=f"Cho thue {tag}",
                             parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "street": "12 Hà Bổng",
                                     "bedrooms": 2.0, "bathrooms": 2.0, "area_m2": 61.0, "price_vnd": 9_500_000.0,
                                     "building_name": tag, "furnishing": "full", "primary_phone": "0911222333",
                                     "amenities": ["Wifi"]},
                             missing_fields=[])


# ============================================================ F1
_TAG_ROW_JS = """(name) => {
  const input = document.querySelector('%s [data-tag-input="' + name + '"]');
  if (!input) return null;
  const box = input.parentElement;
  const btn = Array.from(box.querySelectorAll('button')).find(b => /Thêm/.test(b.textContent));
  const vis = el => { if (!el) return false; const s = getComputedStyle(el), r = el.getBoundingClientRect();
                      return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
  const r = input.getBoundingClientRect(), b = btn ? btn.getBoundingClientRect() : null;
  return {input: {top: r.top, bottom: r.bottom, right: r.right, w: r.width},
          btn: b ? {top: b.top, bottom: b.bottom, left: b.left, visible: vis(btn)} : null};
}""" % VIEW


def _tag_fields(m):
    return m.page.evaluate("""() => Array.from(document.querySelectorAll('%s [data-tag-input]'))
      .map(i => i.getAttribute('data-tag-input'))""" % VIEW)


def test_tag_add_button_hidden_until_text_then_on_the_input_row(h, mini):
    me = h.broker(9801)
    lid = full_listing(me, "TAGROW")
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.wait("[data-tag-input]", "edit: tag input")
    names = _tag_fields(m)
    assert len(names) >= 2, f"edit: want the Tiện ích and Điểm nổi bật inputs, got {names}"
    for name in names:
        before = m.page.evaluate(_TAG_ROW_JS, name)
        assert before is not None, f"{name}: input gone"
        assert not (before["btn"] and before["btn"]["visible"]), f"{name}: empty input must not show Thêm, got {before}"
        m.page.fill(f'{VIEW} [data-tag-input="{name}"]', "Ban công rộng")
        m.page.wait_for_timeout(80)
        after = m.page.evaluate(_TAG_ROW_JS, name)
        btn, inp = after["btn"], after["input"]
        assert btn and btn["visible"], f"{name}: typed text, Thêm must show, got {after}"
        overlap = min(btn["bottom"], inp["bottom"]) - max(btn["top"], inp["top"])
        assert overlap >= 0.8 * (btn["bottom"] - btn["top"]), f"{name}: Thêm not on the input row {after}"
        assert btn["left"] >= inp["right"] - 1, f"{name}: Thêm must sit right of the input {after}"
        assert inp["w"] >= 180, f"{name}: input squeezed to {inp['w']:.0f} px at 390 px"
        m.page.fill(f'{VIEW} [data-tag-input="{name}"]', "   ")
        m.page.wait_for_timeout(80)
        blank = m.page.evaluate(_TAG_ROW_JS, name)
        assert not (blank["btn"] and blank["btn"]["visible"]), f"{name}: only spaces must hide Thêm, got {blank}"


def test_tag_add_button_still_adds_the_typed_item(h, mini):
    me = h.broker(9802)
    lid = full_listing(me, "TAGADD")
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.wait("[data-tag-input]", "edit: tag input")
    name = _tag_fields(m)[0]
    m.page.fill(f'{VIEW} [data-tag-input="{name}"]', "Sân phơi riêng")
    m.page.wait_for_timeout(80)
    box = f'{VIEW} [data-tag-input="{name}"]'
    m.page.locator(box).locator("xpath=..").locator("button", has_text="Thêm").click()
    m.page.wait_for_timeout(120)
    text = m.page.evaluate("""(n) => (document.querySelector('%s [data-tag-list="' + n + '"]') || {}).textContent || ''"""
                           % VIEW, name)
    assert "Sân phơi riêng" in text, f"{name}: added item missing from the list: {text[:200]!r}"
    value = m.page.input_value(box)
    assert value == "", f"{name}: input must clear after adding, got {value!r}"
    hidden = m.page.evaluate(_TAG_ROW_JS, name)
    assert not (hidden["btn"] and hidden["btn"]["visible"]), f"{name}: cleared input must hide Thêm again {hidden}"


# ============================================================ F2
@pytest.mark.parametrize("raw", ["[]", [], None, ""])
def test_summary_has_no_bracket_garbage_when_no_area(raw):
    s = client_rules.client_req_summary({"bedrooms": 2.0, "budget_min": 10_000_000, "budget_max": 15_000_000,
                                         "accepted_areas": raw, "property_type": "apartment"})
    assert "[" not in s and "]" not in s and ", ," not in s, f"summary {s!r}"
    assert "2PN" in s, s


@pytest.mark.parametrize("raw", ['["Sơn Trà", "Hải Châu"]', ["Sơn Trà", "Hải Châu"]])
def test_summary_lists_accepted_areas_from_json_text_or_list(raw):
    s = client_rules.client_req_summary({"bedrooms": 2.0, "accepted_areas": raw})
    assert "Sơn Trà, Hải Châu" in s, f"summary {s!r}"
    assert "[" not in s and '"' not in s, s


def test_hub_client_row_has_no_bracket_garbage(h, mini):
    me = h.broker(9803)
    cid = db.create_client(me, name="Kevin Do", phone="0901111222", status="new",
                           requirements_raw="2PN 10-15tr apartment",
                           requirements={"bedrooms": 2.0, "min_price": 10_000_000.0, "max_price": 15_000_000.0,
                                         "property_type": "apartment"})
    stored = db.get_client(cid)
    assert client_rules.client_area_label(stored) in ("", None) or "[" not in client_rules.client_area_label(stored)
    m = mini(me)
    m.open("/")
    m.wait(".tn-cr", "hub: client row")
    rows = m.page.evaluate("""() => Array.from(document.querySelectorAll('%s .tn-cr')).map(r => r.textContent)""" % VIEW)
    kevin = [t for t in rows if "Kevin Do" in t]
    assert kevin, f"hub: no Kevin Do row in {rows}"
    assert "[" not in kevin[0] and "]" not in kevin[0], f"hub row {kevin[0]!r}"


# ============================================================ F3
def test_listing_row_shows_draft_missing_photo_label(h, mini):
    me = h.broker(9804)
    bare = full_listing(me, "NOPHOTO", photos=False)
    ok = full_listing(me, "HASPHOTO", photos=True)
    m = mini(me)
    m.open("/listings")
    m.wait(".tn-cr", "listings: rows")
    texts = m.page.evaluate("""() => Object.fromEntries(Array.from(document.querySelectorAll('%s .tn-cr'))
      .map(r => { const a = r.querySelector('[data-go*="/listings/"]') || r;
                  const go = a.getAttribute('data-go') || a.getAttribute('href') || '';
                  const vis = Array.from(r.querySelectorAll('*')).filter(e => /Nháp · thiếu ảnh/.test(e.textContent) &&
                     !Array.from(e.children).some(c => /Nháp · thiếu ảnh/.test(c.textContent)))
                     .some(e => { const b = e.getBoundingClientRect(), rb = r.getBoundingClientRect();
                                  return b.width > 0 && b.left >= rb.left - 1 && b.right <= rb.right + 1; });
                  return [go, {text: r.textContent, visible: vis}]; }))""" % VIEW)
    bare_row = next((v for k, v in texts.items() if str(bare) in k), None)
    ok_row = next((v for k, v in texts.items() if str(ok) in k), None)
    assert bare_row and ok_row, f"listings: rows not found for both units: {list(texts)}"
    assert bare_row["visible"], f"no-photo row must show a visible 'Nháp · thiếu ảnh': {bare_row['text'][:200]!r}"
    assert "Nháp · thiếu ảnh" not in ok_row["text"], f"row with a photo must not: {ok_row['text'][:200]!r}"


def test_wiring_test_no_longer_pins_the_removed_card_class():
    """tests/test_web_wiring_19_10.py:96 asserted the old card class 'tn-lc__photo-badge' in ui2.js (removed
    569fa92). It must assert the label the listing row draws instead, not the dead class."""
    src = (ROOT / "tests" / "test_web_wiring_19_10.py").read_text(encoding="utf-8")
    assert '"tn-lc__photo-badge" in ui' not in src
    assert "photo_badge" in (ROOT / "webapp" / "static" / "v2" / "ui2.js").read_text(encoding="utf-8")


# ============================================================ F4
def test_deal_form_listing_buttons_share_one_row(h, mini):
    me = h.broker(9805)
    full_listing(me, "DEALROW")
    m = mini(me)
    m.open("/deals/new")
    m.wait("[data-none]", "deal form: Không gắn căn")
    pos = m.page.evaluate("""() => {
      const none = document.querySelector('%s [data-none]');
      const pick = none.parentElement.querySelector('[data-pick]');
      const a = pick.getBoundingClientRect(), b = none.getBoundingClientRect();
      return {pick: a.top, none: b.top, mt: getComputedStyle(none).marginTop, left: b.left, pr: a.right};
    }""" % VIEW)
    assert abs(pos["pick"] - pos["none"]) <= 1, f"deal form: Chọn căn top {pos['pick']:.0f} vs Không gắn căn {pos['none']:.0f}"
    assert pos["left"] >= pos["pr"], f"deal form: buttons must sit side by side {pos}"


def test_global_spacing_rule_still_spaces_stacked_page_blocks():
    """Guard: the fix must be local to the button rows, not a removal of the global block-spacing rule."""
    css = (ROOT / "webapp" / "static" / "v2" / "app2.css").read_text(encoding="utf-8")
    assert ":where(.tn-card, .tn-rows, .tn-tiles, .tn-list, .tn-sb, .tn-chips, .tn-btn, .tn-note)" in css
