"""MISSFIX acceptance (owner decision 08/11, "Hai mức tách tên").

Measured 08/11 on a DB copy (23 listings): the list card counted empty *quality* rows
(price, photos, PN, WC, area, amenities, available-from) while the detail counted the 12
*required* fields, so 22/23 listings showed two different "Thiếu N".  The edit form read the
old stored column tg_listings.missing_fields (empty on 16/16 published rows) and marked no
field at all.

Owner rules tested here (spec: .coord/missfix/spec.md):
  1. "Thiếu N" counts ONLY db.listing_rules.REQUIRED_LISTING_FIELDS, recomputed from the row on
     every read (never the stored missing_fields column), and the list API, the detail API, the
     edit form and the bot detail all show the same N and the same fields.
  2. The edit form marks every missing row; tapping "Thiếu N" on the detail or on the list card
     opens the form at the first missing field.
  3. Quality-only gaps (photos 1-2, amenities, area) are "Nên thêm": never counted in N, never
     called "Thiếu", shown only on the detail quality sheet.

Fresh temporary SQLite per test (mt_harness.Harness); never broker_bot.db.
Written by Opus before the code.  All tests must be red on main f0bb714 for a missing feature.
"""
import os
import pathlib
import re
import sys
import tempfile
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="missfix_"), "t.db"))
import pytest  # noqa: E402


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
from db import listing_rules  # noqa: E402

ROW = ".tn-cr"
REQUIRED = list(listing_rules.REQUIRED_LISTING_FIELDS)

# Every required field filled; area and amenities deliberately absent (quality-only gaps).
COMPLETE = {
    "price_vnd": 12_000_000.0, "primary_phone": "0911222333", "district": "Sơn Trà",
    "street": "Ngô Quyền", "building_name": "MISS", "bedrooms": 2.0, "bathrooms": 1.0,
    "property_type": "apartment", "furnishing": "full", "available_from": "2026-11-15",
    "min_lease_months": 12, "deposit_months": 1, "pet_policy": "allowed",
}
THREE = ["ph-a", "ph-b", "ph-c"]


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


def make_listing(uid, tag, *, drop=(), photos=THREE, extra=None, stored_missing=()):
    """A published row.  `stored_missing` is the legacy column value (default empty, as on 16/16
    published rows in the 08/11 measurement)."""
    parsed = {k: v for k, v in COMPLETE.items() if k not in drop}
    parsed["building_name"] = tag
    parsed.update(extra or {})
    return db.create_listing(uid, status="submitted", photo_file_ids=list(photos),
                             raw_text=f"Cho thue {tag}", parsed=parsed,
                             missing_fields=list(stored_missing))


def list_item(uid, lid):
    import api
    body = api.get_listings(uid)
    body = body[0] if isinstance(body, tuple) else body
    items = {it["id"]: it for it in body["items"]}
    assert lid in items, f"listing {lid} not in /api/listings"
    return items[lid]


def detail(uid, lid):
    import api
    body, code = api.get_listing(uid, lid)
    assert code == 200, body
    return body


def fields_of(items):
    return [it["field"] if isinstance(it, dict) else it for it in (items or [])]


def required_missing_expected(drop, photos):
    want = [f for f in REQUIRED if f in drop]
    if not photos and "photos" not in want:
        want.append("photos")
    return [f for f in REQUIRED if f in want]


# =================================================================== rule 1: one number, server side

@pytest.mark.parametrize("drop,photos", [
    (("deposit_months",), THREE),
    (("deposit_months", "pet_policy", "available_from"), THREE),
    ((), []),
    ((), THREE),
])
def test_list_item_and_detail_carry_the_same_required_missing(h, drop, photos):
    """The list item exposes missing_required (same shape as detail) and both equal the required
    fields really empty on the row, in REQUIRED_LISTING_FIELDS order."""
    me = h.broker(9801)
    lid = make_listing(me, "MSA", drop=drop, photos=photos)
    want = required_missing_expected(drop, photos)
    card, det = list_item(me, lid), detail(me, lid)
    assert "missing_required" in card, "list item has no missing_required (card still counts quality rows)"
    assert fields_of(card["missing_required"]) == want, card["missing_required"]
    assert fields_of(det["missing_required"]) == want, det["missing_required"]
    assert card["missing_required"] == det["missing_required"], "list and detail labels differ"
    assert all(isinstance(it, dict) and it.get("label") for it in card["missing_required"])


def test_list_item_no_longer_counts_quality_rows(h):
    """A listing with every required field but no area/amenities and 1 photo: N = 0 on the card.
    On main the card counts area + amenities (+ photos<3) -> red."""
    me = h.broker(9802)
    lid = make_listing(me, "MSB", photos=["ph-only"])
    card = list_item(me, lid)
    assert fields_of(card.get("missing_required")) == []
    old = fields_of(card.get("quality_missing"))
    assert not old, f"card still exposes quality gaps as missing: {old}"


def test_stored_column_is_ignored_both_ways(h):
    """Published row, stored missing_fields empty, deposit absent -> still Thiếu 1 (cọc).
    Second row: stored column says deposit missing but the row has it -> Thiếu 0."""
    me = h.broker(9803)
    a = make_listing(me, "MSC1", drop=("deposit_months",), stored_missing=())
    b = make_listing(me, "MSC2", stored_missing=("deposit_months", "area_m2"))
    assert db.get_listing(a).get("missing_fields") in (None, [], "[]", "")
    assert fields_of(list_item(me, a).get("missing_required")) == ["deposit_months"]
    assert fields_of(detail(me, a)["missing_required"]) == ["deposit_months"]
    assert fields_of(list_item(me, b).get("missing_required")) == []
    assert fields_of(detail(me, b)["missing_required"]) == []
    # The edit form must not be fed the stale column either.
    assert detail(me, b).get("missing_fields") in (None, []) or \
        fields_of(detail(me, b).get("missing_fields")) == fields_of(detail(me, b)["missing_required"]), \
        "detail still serves the stale stored missing_fields column to the edit form"


def test_empty_amenities_and_area_never_raise_n(h):
    me = h.broker(9804)
    with_all = make_listing(me, "MSD1", drop=("deposit_months",),
                            extra={"area_m2": 70.0, "amenities": ["elevator", "pool", "gym"]})
    bare = make_listing(me, "MSD2", drop=("deposit_months",))
    for lid in (with_all, bare):
        assert len(list_item(me, lid).get("missing_required") or []) == 1, lid
        assert len(detail(me, lid)["missing_required"]) == 1, lid
    assert "amenities" not in fields_of(list_item(me, bare).get("missing_required"))
    assert "area_m2" not in fields_of(list_item(me, bare).get("missing_required"))


def test_detail_recommended_holds_quality_only_gaps(h):
    """Nên thêm: quality rows short of full score whose field is NOT a missing required field.
    1 photo -> photos is recommended (not missing); area + amenities recommended."""
    me = h.broker(9805)
    lid = make_listing(me, "MSE", photos=["ph-only"])
    det = detail(me, lid)
    assert "recommended" in det, "detail has no 'recommended' (Nên thêm) list"
    rec = fields_of(det["recommended"])
    for f in ("photos", "area_m2", "amenities"):
        assert f in rec, (f, rec)
    assert not set(rec) & set(fields_of(det["missing_required"]))
    assert all(isinstance(it, dict) and it.get("label") for it in det["recommended"])
    full = make_listing(me, "MSE2", extra={"area_m2": 70.0})
    assert "area_m2" not in fields_of(detail(me, full)["recommended"])
    zero = make_listing(me, "MSE3", photos=[])
    d0 = detail(me, zero)
    assert "photos" in fields_of(d0["missing_required"]) and "photos" not in fields_of(d0["recommended"])


def test_bot_detail_names_the_same_fields(h):
    """bot = web: the bot listing detail 'Thiếu thông tin' line lists exactly the API fields."""
    from listings import feat_listings
    me = h.broker(9806)
    lid = make_listing(me, "MSF", drop=("deposit_months", "pet_policy"))
    text, _kb = feat_listings._detail_content(db.get_listing(lid), 0, None)
    labels = [it["label"] for it in detail(me, lid)["missing_required"]]
    line = next((ln for ln in text.splitlines() if ln.startswith("Thiếu thông tin")), "")
    assert line, text
    assert [x.strip() for x in line.split(":", 1)[1].split(",")] == labels, (line, labels)
    # Quality-only gaps in the bot are never worded "Thiếu".
    assert not re.search(r"Thiếu[^\n]*(tiện ích|diện tích)", text, re.I), text


# =================================================================== rule 1 + 2: rendered surfaces

def _lack_n(text):
    m = re.search(r"Thiếu\s*(\d+)", text or "")
    return int(m.group(1)) if m else 0


def test_card_detail_and_form_show_the_same_n(h, mini):
    me = h.broker(9811)
    lid = make_listing(me, "MSG", drop=("deposit_months",))   # no area, no amenities: old card says 2
    n = 1
    m = mini(me)
    m.open("/listings")
    m.wait(f'{ROW}[data-id="{lid}"]', "list row")
    el = m.page.locator(f'{VIEW} {ROW}[data-id="{lid}"] .tn-lack').first
    card_label = (el.get_attribute("aria-label") or "") + " " + (el.get_attribute("title") or "") + " " + el.inner_text()
    assert _lack_n(card_label) == n, f"card says {card_label!r}, required missing = {n}"

    m.open(f"/listings/{lid}")
    m.wait(f'[data-go="/listings/{lid}/edit"] .tn-lack', "detail: Thiếu N mục")
    det_text = m.page.locator(f'{VIEW} [data-go="/listings/{lid}/edit"] .tn-lack').first.inner_text()
    assert _lack_n(det_text) == n, det_text

    m.open(f"/listings/{lid}/edit")
    m.wait('[data-row="price_vnd"]', "edit form")
    m.page.wait_for_timeout(300)
    assert _lack_n(m.text()) == n, "edit form does not say 'Thiếu %d'" % n
    assert m.count(".tn-fr.is-missing") == n


def test_form_marks_each_missing_row_and_only_those(h, mini):
    me = h.broker(9812)
    drop = ("deposit_months", "pet_policy", "available_from")
    lid = make_listing(me, "MSH", drop=drop)
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.wait('[data-row="price_vnd"]', "edit form")
    m.page.wait_for_timeout(300)
    marked = m.page.eval_on_selector_all(VIEW + " .tn-fr.is-missing[data-row]",
                                         "els => els.map(e => e.getAttribute('data-row'))")
    assert sorted(marked) == sorted(drop), marked
    for f in ("area_m2", "amenities"):
        assert m.count(f'.tn-fr.is-missing[data-row="{f}"]') == 0, f"{f} is Nên thêm, not missing"


def test_form_ignores_stale_stored_column(h, mini):
    """Stored column claims deposit missing, row has it: no mark, no 'Còn thiếu'/'Thiếu'."""
    me = h.broker(9813)
    lid = make_listing(me, "MSI", stored_missing=("deposit_months",))
    m = mini(me)
    m.open(f"/listings/{lid}/edit")
    m.wait('[data-row="price_vnd"]', "edit form")
    m.page.wait_for_timeout(300)
    assert m.count(".tn-fr.is-missing") == 0
    assert not re.search(r"(Còn thiếu|Thiếu \d)", m.text()), m.text()[:400]


def _query(m):
    return {k: v[0] for k, v in parse_qs(urlparse(m.page.url).query).items()}


def _focused_row(m):
    return m.page.evaluate("""() => { const a = document.activeElement;
      const r = a && a.closest && a.closest('[data-row]'); return r ? r.getAttribute('data-row') : null; }""")


def test_detail_lack_opens_form_at_first_missing_and_focuses_it(h, mini):
    me = h.broker(9814)
    lid = make_listing(me, "MSJ", drop=("pet_policy", "deposit_months"))
    first = [f for f in REQUIRED if f in ("pet_policy", "deposit_months")][0]    # deposit_months
    m = mini(me)
    m.open(f"/listings/{lid}")
    lack = f'[data-go="/listings/{lid}/edit"] .tn-lack[data-edit-field="{first}"]'
    m.tap(lack, "detail: tap Thiếu N mục")
    assert m.path() == f"/v2/listings/{lid}/edit", m.path()
    assert _query(m).get("field") == first
    m.wait(f'[data-row="{first}"]', "form row")
    m.page.wait_for_timeout(600)
    assert _focused_row(m) == first, _focused_row(m)
    assert m.count(f'.tn-fr.is-missing[data-row="{first}"]') == 1


def test_card_lack_opens_form_at_first_missing(h, mini):
    """Owner 08/11: the card's Thiếu chip also opens the form at the first missing field
    (the rest of the row still opens the detail)."""
    me = h.broker(9815)
    lid = make_listing(me, "MSK", drop=("deposit_months",))
    m = mini(me)
    m.open("/listings")
    chip = f'{ROW}[data-id="{lid}"] .tn-lack[data-edit-field="deposit_months"]'
    m.tap(chip, "card: tap Thiếu chip")
    assert m.path() == f"/v2/listings/{lid}/edit", m.path()
    assert _query(m).get("field") == "deposit_months"


def test_complete_listing_card_and_detail_have_no_lack(h, mini):
    """Every required field present, area/amenities empty, 1 photo: no 'Thiếu' anywhere on card
    or detail main body; the quality sheet lists them under 'Nên thêm'."""
    me = h.broker(9816)
    lid = make_listing(me, "MSL", photos=["ph-only"])
    m = mini(me)
    m.open("/listings")
    m.wait(f'{ROW}[data-id="{lid}"]', "list row")
    assert m.count(f'{ROW}[data-id="{lid}"] .tn-lack') == 0
    m.open(f"/listings/{lid}")
    m.wait(".tn-facts", "detail")
    assert m.count(".tn-lack") == 0
    assert not re.search(r"Thiếu\s*\d", m.text()), "detail shows Thiếu N for quality-only gaps"
    m.tap('[data-act="quality"]', "detail: quality pill")
    m.page.wait_for_selector(".sheet__body", timeout=4000)
    sheet = m.page.locator(".sheet__body").last.inner_text()
    assert "Nên thêm" in sheet, sheet
    assert "Thiếu" not in sheet, sheet
    for label in ("Tiện ích", "Diện tích"):
        assert label.lower() in sheet.lower(), (label, sheet)
