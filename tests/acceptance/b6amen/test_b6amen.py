"""B6AMEN acceptance (owner decisions 29/10).

1. Amenities: only values from the amenity code list (code, or its Vietnamese/English label)
   earn points. Typed free text is still stored and shown, it just scores 0.
2. Highlights that only repeat a field the listing already has (bedrooms, price, district/ward,
   furnishing, available now, pets, area, deposit) still save, earn 0 points, and the broker
   gets one reminder sentence from one shared function (bot and mini app).
3. "Khu vực" and "Phường" become one score row "Khu vực" worth 9: district OR ward is enough.
   The total stays 100.

Measured 29/10: three typed words scored 1.5 > ...; "2PN, giá 8tr, Sơn Trà" as highlights +1.5;
district 6 + ward 3 as two rows.
"""
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import schema  # noqa: E402

BASE = {"property_type": "apartment", "price_vnd": 9_500_000, "bedrooms": 2,
        "district": "Sơn Trà", "furnishing": "full", "area_m2": 70}


def _row(parsed, field):
    rows = {r["field"]: r for r in schema.quality_rows(parsed, photo_count=5)}
    return rows.get(field)


def _score(parsed):
    return schema.quality_score(parsed, photo_count=5)[0]


# --- 1. amenities ---------------------------------------------------------------------

def test_typed_amenities_score_nothing():
    typed = dict(BASE, amenities=["abc", "xyz", "gần chợ"])
    assert _row(typed, "amenities")["earned"] == 0


def test_coded_amenities_score_half_point_each():
    coded = dict(BASE, amenities=["pool", "gym"])
    assert _row(coded, "amenities")["earned"] == 1.0


def test_mixed_amenities_count_only_codes_but_keep_typed():
    mixed = dict(BASE, amenities=["pool", "abc", "gym", "xyz", "gần chợ"])
    assert _row(mixed, "amenities")["earned"] == 1.0
    assert _score(mixed) == _score(dict(BASE, amenities=["pool", "gym"]))


def test_amenity_label_counts_like_its_code():
    """A broker who types the list label ("Hồ bơi") gets the same point as the code."""
    from listings import listing_codes
    vi = listing_codes.label("amenities", "pool", "vi")
    assert vi and vi != "pool"
    assert _row(dict(BASE, amenities=[vi]), "amenities")["earned"] == 0.5
    assert _row(dict(BASE, amenities=[vi, "pool"]), "amenities")["earned"] == 0.5
    en = listing_codes.label("amenities", "pool", "en")
    assert _row(dict(BASE, amenities=[f"  {vi.upper()} "]), "amenities")["earned"] == 0.5
    assert _row(dict(BASE, amenities=[en]), "amenities")["earned"] == 0.5
    assert _row(dict(BASE, amenities=[en, "pool", vi]), "amenities")["earned"] == 0.5
    assert _row(dict(BASE, amenities=["laundry"]), "amenities")["earned"] == 0.5
    assert _row(dict(BASE, amenities=None), "amenities")["earned"] == 0


def test_amenity_reason_says_typed_items_do_not_count():
    reason = _row(dict(BASE, amenities=["abc"]), "amenities")["reason"].lower()
    assert "danh sách" in reason, reason


# --- 2. highlights repeating fields ---------------------------------------------------

REPEATS = ["2PN", "giá 8tr", "Sơn Trà", "full nội thất", "trống ngay", "cho nuôi thú cưng", "70m2"]
FRESH = ["Gần biển", "View sông Hàn", "Yên tĩnh", "Cách biển 5 phút", "Chủ nhà dễ tính",
         "Gần cầu Rồng", "View biển Mỹ Khê", "Giá tốt"]


@pytest.mark.parametrize("text", REPEATS)
def test_repeat_detector_flags_field_repeats(text):
    from db import listing_rules
    assert listing_rules.highlight_repeats_field(text), text


@pytest.mark.parametrize("text", FRESH)
def test_repeat_detector_keeps_real_selling_points(text):
    from db import listing_rules
    assert not listing_rules.highlight_repeats_field(text), text


def test_repeating_highlights_score_nothing():
    rep = dict(BASE, highlights=["2PN", "giá 8tr", "Sơn Trà"])
    assert _row(rep, "highlights")["earned"] == 0
    mixed = dict(BASE, highlights=["2PN", "Gần biển", "Yên tĩnh", "Sơn Trà"])
    assert _row(mixed, "highlights")["earned"] == 1.0


def test_repeat_reason_shown_even_when_row_is_full():
    full = dict(BASE, highlights=["Gần biển", "Yên tĩnh", "View sông Hàn", "Gần cầu Rồng",
                                  "Giá tốt", "Chủ nhà dễ tính", "2PN"])
    row = _row(full, "highlights")
    assert row["earned"] == 3 and "2PN" in row["reason"], row


def test_repeat_counts_even_if_listing_lacks_that_field():
    no_area = {k: v for k, v in BASE.items() if k != "district"}
    assert _row(dict(no_area, highlights=["Sơn Trà"]), "highlights")["earned"] == 0


def test_repeating_highlights_are_still_kept():
    from db import listing_rules
    items = listing_rules.clean_listing_text_list("highlights", ["2PN", "Gần biển"])
    assert items == ["2PN", "Gần biển"]


def test_notice_names_the_repeats_once():
    from db import listing_rules
    note = listing_rules.highlight_repeat_notice(["2PN", "Gần biển", "Sơn Trà"])
    assert note and "2PN" in note and "Sơn Trà" in note and "Gần biển" not in note
    assert note.count("\n") <= 1
    assert listing_rules.highlight_repeat_notice(["Gần biển"]) == ""
    assert listing_rules.highlight_repeat_notice([]) == ""


# --- 3. one area row ------------------------------------------------------------------

def test_one_area_row_worth_nine():
    rows = schema.quality_rows(dict(BASE), photo_count=5)
    fields = [r["field"] for r in rows]
    assert "ward" not in fields
    area = _row(dict(BASE), "district")
    assert area["max"] == 9 and area["earned"] == 9 and area["label"] == "Khu vực"


def test_ward_alone_fills_area_row():
    only_ward = {k: v for k, v in BASE.items() if k != "district"}
    only_ward["ward"] = "An Hải"
    assert _row(only_ward, "district")["earned"] == 9
    assert "Khu vực" not in schema.quality_score(only_ward, photo_count=5)[1]
    assert "Phường" not in schema.quality_score(only_ward, photo_count=5)[1]


def test_no_area_misses_nine():
    none = {k: v for k, v in BASE.items() if k != "district"}
    assert _row(none, "district")["earned"] == 0
    missing = schema.quality_score(none, photo_count=5)[1]
    assert "Khu vực" in missing and "Phường" not in missing


@pytest.mark.parametrize("district,ward,earned", [
    ("", "An Hải", 9), ("Xyz", "An Hải", 9), ("Xyz", "Không có", 0)])
def test_area_row_edges(district, ward, earned):
    parsed = dict(BASE, district=district, ward=ward)
    assert _row(parsed, "district")["earned"] == earned


@pytest.mark.parametrize("ptype", ["apartment", "house", "room"])
def test_total_still_100(ptype):
    rows = schema.quality_rows({"property_type": ptype}, photo_count=0)
    common = sum(r["max"] for r in rows if r["field"] in schema.COMMON_SCHEMA or r["field"] == "pet_policy")
    assert common == 75, rows


# --- bot = mini app -------------------------------------------------------------------

@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_web_detail_score_matches_shared_and_explains_repeats(h):
    lid = h.listing(available_from="2099-01-01", amenities=["pool", "abc"],
                    highlights=["2PN", "Gần biển"])
    status, body = h.web("GET", f"/api/listing/{lid}")
    assert status == 200, body
    import db
    parsed = db.get_listing(lid)["parsed"]
    photos = body["photo_count"]
    assert body["quality_score"] == schema.quality_score(parsed, photos)[0]
    rows = {r["field"]: r for r in body["quality_rows"]}
    assert rows["amenities"]["earned"] == 0.5
    assert rows["highlights"]["earned"] == 0.5
    assert "2PN" in rows["highlights"]["reason"], rows["highlights"]


def test_web_save_returns_the_shared_notice(h):
    from db import listing_rules
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}",
                         {"fields": {"highlights": ["2PN", "Gần biển"]}})
    assert status == 200, body
    assert body.get("notice") == listing_rules.highlight_repeat_notice(["2PN", "Gần biển"]), body
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"highlights": ["Gần biển"]}})
    assert status == 200, body
    assert not body.get("notice"), body
