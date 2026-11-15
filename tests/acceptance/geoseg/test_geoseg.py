"""GEOSEG acceptance (owner decisions 10/11/2026). Spec: .coord/geoseg/spec.md.

A street can lie in two or more old districts (Hóa Sơn 2: Hải Châu / Hòa Cường Nam and
Ngũ Hành Sơn / Hòa Hải). A static table built once from OSM boundaries (ODbL) gives each
street its segments; at run time the readers only look the table up.
- street only, >= 2 districts -> district left empty, the bot asks with its existing question and
  offers one button per district of the street (Khanh 10/11 Q3), the mini app gets the same list;
- ... unless Nhà Tốt is overwhelming: >= 10 posts and >= 90% in one district -> keep it (Q2);
- a written ward or building picks the segment; a written district still wins;
- a one-district street takes the boundaries' district only with >= 2 measured points (Q1); with one
  point today's tables stay. r3: points are ~50 m samples of the full way geometry, so Mỹ An 7 (6)
  and Mỹ An 5 (3) now read Ngũ Hành Sơn, and a district needs >= 2 samples to be a segment;
- listings (bot), the mini app parse and client requests go through one shared function.

Expected values come from the old OSM boundaries (Overpass, date 2025-05-01), measured on
10/11 by point-in-polygon on ~50 m samples of every named OSM highway way (Overpass, same date;
.coord/geoseg/measure-2026-11-10-r3.txt),
never from the production tables. Tests check meaning (which district, empty or not), not wording.

Red today: the table and the two functions do not exist yet (AttributeError / missing file), and
the street-only readers still fill Hải Châu for Hóa Sơn 2. Tests marked GUARD are green today and
must stay green.
"""
import json
import os
import re
import unicodedata

import pytest

from geo import cities
from ai import listing_ai
from geo import locations
from intake import parser as post_reader

HC, NHS, ST = "Hải Châu", "Ngũ Hành Sơn", "Sơn Trà"

# Measured truth (old OSM boundaries). Multi-district streets: the table may know MORE districts
# (if the builder reads full way geometry) but never fewer. Single-district streets: exactly these.
MULTI_TRUTH = {
    "hoa son 2": {HC: "Hòa Cường Nam", NHS: "Hòa Hải"},
    "hoa son 3": {HC: "Hòa Cường Nam", NHS: "Hòa Hải"},
    "nguyen binh": {HC: "Hòa Cường Nam", "Liên Chiểu": "Hòa Minh"},
    "thanh vinh 2": {ST: "Thọ Quang", "Liên Chiểu": "Hòa Khánh Bắc"},
    "vo chi cong": {NHS: "Hòa Quý", "Cẩm Lệ": "Hòa Xuân"},
}
SINGLE_TRUTH = {
    "hoa son 9": HC,
    "my an 7": NHS,
    "my an 2": NHS,
    "my an 5": NHS,
    "bach dang": HC,     # its Hội An namesake (lat 15.82) is outside the 7 districts and dropped
}

HS2_ONLY = "Cho thuê nhà nguyên căn đường Hóa Sơn 2, 3PN 2WC, giá 9 triệu/tháng, LH 0905123456"
HS2_HCN = ("Cho thuê nhà nguyên căn đường Hóa Sơn 2, phường Hòa Cường Nam, 3PN 2WC, "
           "giá 9 triệu/tháng, LH 0905123456")
HS2_HH = ("Cho thuê nhà nguyên căn đường Hóa Sơn 2, phường Hòa Hải, 3PN 2WC, "
          "giá 9 triệu/tháng, LH 0905123456")
HS2_Q = ("Cho thuê nhà nguyên căn đường Hóa Sơn 2, quận Ngũ Hành Sơn, 3PN 2WC, "
         "giá 9 triệu/tháng, LH 0905123456")
HS9_ONLY = "Cho thuê nhà nguyên căn đường Hóa Sơn 9, 3PN 2WC, giá 9 triệu/tháng, LH 0905123456"
MA7_ONLY = "Cho thuê căn hộ 2PN đường Mỹ An 7, full nội thất, giá 8 triệu/tháng, LH 0905123456"
VCC_ONLY = "Cho thuê căn hộ 2PN đường Võ Chí Công, full nội thất, giá 9 triệu/tháng, LH 0905123456"
VCC_FPT = ("Cho thuê căn hộ 2PN FPT Plaza 1, đường Võ Chí Công, full nội thất, "
           "giá 9 triệu/tháng, LH 0905123456")


def _key(name):
    return locations._strip_road_prefix(locations._norm(name))


def _district(fields):
    value = fields.get("district")
    return value.get("value") if isinstance(value, dict) else value


def _clear_caches():
    getattr(post_reader, "_PARSE_CACHE", {}).clear()
    getattr(listing_ai, "_CACHE", {}).clear()


def _read_bot(monkeypatch, text, ai=None):
    """The bot's intake reader (listing_ai.read_listing) with a fixed AI answer."""
    monkeypatch.setattr(listing_ai, "_call_model", lambda t, **kw: dict(ai or {}))
    _clear_caches()
    return listing_ai.read_listing(text)


def _read_web(monkeypatch, text, ai=None):
    from webapp import api_clients_deals as api2
    monkeypatch.setattr(listing_ai, "_call_model", lambda t, **kw: dict(ai or {}))
    _clear_caches()
    body = api2.parse_text_api("listing", text)
    return body[0] if isinstance(body, tuple) else body


def _segments_by_district(key):
    segs = locations.street_segments(key)
    assert segs, f"{key}: not in the street segment table"
    return {s["district"]: set(s.get("wards") or []) for s in segs}


# --- 1. the table ---------------------------------------------------------------------------

def _table():
    path = cities.catalog_path("street_segments")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def test_table_file_is_registered_and_credits_osm():
    data = _table()
    source = (data.get("source") or "") + " " + (data.get("license") or "")
    assert "OpenStreetMap contributors" in source and "ODbL" in source, source
    assert data.get("generated_at")
    builder = data.get("builder") or ""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    assert builder.startswith("scripts/geo/") and os.path.exists(os.path.join(root, builder)), builder
    assert len(data.get("entries") or {}) > 1000, "table too small to be the whole city"


def test_table_districts_are_old_district_names_only():
    allowed = set(locations.OLD_DISTRICTS)
    for key, entry in _table()["entries"].items():
        for seg in entry["segments"]:
            assert seg["district"] in allowed, (key, seg)


@pytest.mark.parametrize("key", sorted(MULTI_TRUTH))
def test_multi_district_street_has_every_measured_segment(key):
    got = _segments_by_district(key)
    for district, ward in MULTI_TRUTH[key].items():
        assert district in got, (key, district, got)
        assert ward in got[district], (key, district, ward, got)


@pytest.mark.parametrize("key", sorted(SINGLE_TRUTH))
def test_single_district_street_has_exactly_one_district(key):
    got = _segments_by_district(key)
    assert set(got) == {SINGLE_TRUTH[key]}, (key, got)


def test_hoa_son_2_has_no_segment_from_the_averaged_catalogue_point():
    # The catalogue point of Hóa Sơn 2 is the mean of its two ways and falls in Hòa Quý; no way is there.
    got = _segments_by_district("hoa son 2")
    assert "Hòa Quý" not in got.get(NHS, set()), got


def test_generic_numbered_name_is_always_ambiguous():
    hit = locations.street_segment_area("so 3")
    assert hit is not None and hit["district"] is None and hit["status"] == "ambiguous", hit


def test_unknown_street_is_left_to_the_old_rules():
    assert locations.street_segments("duong khong co that 99") is None
    assert locations.street_segment_area("duong khong co that 99") is None


# --- 2. listings: segment choice --------------------------------------------------------------

def test_street_only_multi_district_leaves_district_empty():
    hit = locations.street_segment_area("hoa son 2")
    assert hit["status"] == "ambiguous" and hit["district"] is None, hit
    assert set(hit.get("districts") or []) >= {HC, NHS}, hit
    assert locations.guess_area(HS2_ONLY)["district"] is None
    assert post_reader._stable_area(HS2_ONLY)["district"] is None
    assert post_reader.parse_district(HS2_ONLY)[0] is None


def test_street_only_multi_district_is_asked_with_the_existing_question():
    result = post_reader.parse_listing(HS2_ONLY)
    assert _district(result["fields"]) is None
    assert "district" in result["missing"]
    from intake import feat_intake
    assert feat_intake._question_text("anh").get("district"), "existing district question is gone"


def test_ai_guess_does_not_refill_an_ambiguous_street(monkeypatch):
    result = _read_bot(monkeypatch, HS2_ONLY,
                       {"street": "Hóa Sơn 2", "district": HC, "price_vnd": 9_000_000, "bedrooms": 3})
    assert _district(result["fields"]) is None, result["fields"]
    assert "district" in result["missing"]


def test_ai_without_district_does_not_refill_from_street_tables(monkeypatch):
    # Red today with Hòa Vang: the fill-in step reads "Hóa Sơn" as the old unit Hòa Sơn.
    result = _read_bot(monkeypatch, HS2_ONLY,
                       {"street": "Hóa Sơn 2", "district": None, "price_vnd": 9_000_000, "bedrooms": 3})
    assert _district(result["fields"]) is None, result["fields"]


@pytest.mark.parametrize("text, district", [
    (HS2_HCN, HC),   # GUARD: old ward Hòa Cường Nam is the Hải Châu segment
    (HS2_HH, NHS),   # GUARD: old ward Hòa Hải is the Ngũ Hành Sơn segment
    (HS2_Q, NHS),    # GUARD: a written district wins
])
def test_written_ward_or_district_picks_the_segment(text, district):
    assert locations.guess_area(text)["district"] == district
    assert _district(post_reader.parse_listing(text)["fields"]) == district


@pytest.mark.parametrize("text, district", [(HS2_HCN, HC), (HS2_HH, NHS)])
def test_bot_reader_keeps_the_written_segment_against_a_wrong_ai(monkeypatch, text, district):
    wrong = NHS if district == HC else HC
    result = _read_bot(monkeypatch, text,
                       {"street": "Hóa Sơn 2", "district": wrong, "price_vnd": 9_000_000})
    assert _district(result["fields"]) == district, result["fields"]


def test_building_beats_a_multi_district_street():
    # GUARD today (Võ Chí Công is already contested in the counts); must stay after GEOSEG.
    # FPT Plaza 1 (building catalogue: Ngũ Hành Sơn) on Võ Chí Công (Ngũ Hành Sơn + Cẩm Lệ).
    assert _district(post_reader.parse_listing(VCC_FPT)["fields"]) == NHS
    assert _district(post_reader.parse_listing(VCC_ONLY)["fields"]) is None
    assert "district" in post_reader.parse_listing(VCC_ONLY)["missing"]


def test_one_district_street_keeps_its_district():
    # GUARD for the reader (HOASON2 kept): Hóa Sơn 9 is Hải Châu on the boundaries and in the tables.
    assert locations.guess_area(HS9_ONLY)["district"] == HC
    assert _district(post_reader.parse_listing(HS9_ONLY)["fields"]) == HC
    hit = locations.street_segment_area("hoa son 9")
    assert hit["status"] == "single" and hit["district"] == HC, hit


# --- 3. Mỹ An: boundaries beat the Nhà Tốt counts ---------------------------------------------

def _points(key):
    return {s["district"]: s.get("points") for s in locations.street_segments(key) or []}


def test_named_thresholds_are_the_owner_numbers():
    assert locations.STREET_SEGMENT_KEEP_MIN_LISTINGS == 10
    assert locations.STREET_SEGMENT_KEEP_MIN_SHARE == 0.9
    assert locations.STREET_GEO_MIN_POINTS == 2


def test_segments_record_measured_points():
    # r3 (Khanh 10/11): points = samples every ~50 m along the full OSM way geometry.
    # Measured 10/11 (.coord/geoseg/measure-2026-11-10-r3.txt): Hóa Sơn 9 HC 11, Mỹ An 7 NHS 6,
    # Trần Bạch Đằng ST 7 + NHS 23. Exact counts depend on the sampler, so only the floor is pinned.
    hs9, ma7, tbd = _points("hoa son 9"), _points("my an 7"), _points("tran bach dang")
    assert set(hs9) == {HC} and hs9[HC] >= 5, hs9
    assert set(ma7) == {NHS} and ma7[NHS] >= locations.STREET_GEO_MIN_POINTS, ma7
    assert set(tbd) == {ST, NHS} and min(tbd.values()) >= locations.STREET_GEO_MIN_POINTS, tbd


def test_a_district_touched_by_one_sample_is_not_a_segment():
    # r3: a district counts as a segment only with >= STREET_GEO_MIN_POINTS samples, so a street that
    # just touches a border (one sample, < ~50 m) does not become two-district.
    for key in ("hoa son 9", "bach dang", "my an 2", "my an 5", "my an 7"):
        for seg in locations.street_segments(key) or []:
            assert seg["points"] >= locations.STREET_GEO_MIN_POINTS, (key, seg)


@pytest.mark.parametrize("key", ["my an 7", "my an 5"])
def test_my_an_7_and_5_read_ngu_hanh_son_from_the_boundaries(key):
    # r3: Mỹ An 7 has 6 samples in Ngũ Hành Sơn (Nhà Tốt: Sơn Trà 5 / NHS 3), Mỹ An 5 has 3 -> NHS.
    assert locations.street_table_area(key) == {"district": NHS, "ward": None}
    assert locations.street_segment_area(key)["status"] == "single"


def test_two_points_in_one_district_overrule_the_counts():
    # Âu Dương Lân: 46 samples in Hòa Vang; Nhà Tốt says Cẩm Lệ 6/6 (today Cẩm Lệ).
    assert locations.street_table_area("au duong lan") == {"district": "Hòa Vang", "ward": None}
    assert locations.street_segment_area("au duong lan")["status"] == "single"


@pytest.mark.parametrize("key", ["tran bach dang", "ha huy giap"])
def test_full_geometry_makes_these_two_district_and_thin_counts_leave_them_empty(key, monkeypatch):
    # r2 (one point per way) saw one district; the full geometry sees two:
    # Trần Bạch Đằng ST 7 + NHS 23 (Nhà Tốt 1 post), Hà Huy Giáp HC 7 + Cẩm Lệ 9 (Nhà Tốt HC 6 < 10).
    # Rebase on main (12/11): GEOLITE rebuilt the count table keeping "Đ", so main now counts 51 posts
    # for Trần Bạch Đằng (NHS 46 = 90.2%, which Q2 keeps as dominant).  The thin counts this test is about
    # are pinned here instead of read from the moving table.
    monkeypatch.setattr(locations, "_STREET_EVIDENCE", {locations.cities.DEFAULT_CITY: (
        {"tran bach dang": {NHS: 1}, "ha huy giap": {HC: 6}}, {}, {})})
    hit = locations.street_segment_area(key)
    assert hit["status"] == "ambiguous", hit
    assert locations.street_table_area(key) is None
    assert len(locations.street_district_options(key)) == 2


def test_one_point_disagreement_keeps_todays_table(monkeypatch):
    # No real street has a single sample after r3, so the rule is pinned on a fake table row:
    # Hóa Sơn 9 with 1 sample in Cẩm Lệ against Nhà Tốt Hải Châu 8/8 -> stays Hải Châu.
    original = locations.street_segments

    def fake(street_key, *args, **kwargs):
        if street_key == "hoa son 9":
            return [{"district": "Cẩm Lệ", "wards": ["Khuê Trung"], "points": 1}]
        return original(street_key, *args, **kwargs)

    monkeypatch.setattr(locations, "street_segments", fake)
    locations.reload()
    try:
        _clear_caches()
        assert locations.street_table_area("hoa son 9") == {"district": HC, "ward": None}
        assert locations.street_segment_area("hoa son 9")["status"] == "table"
    finally:
        monkeypatch.setattr(locations, "street_segments", original)
        locations.reload()
        _clear_caches()


# --- 3b. Q2: overwhelming Nhà Tốt data keeps the district of a multi-district street -----------

TTL_ONLY = "Cho thuê căn hộ 1PN đường Trần Thị Lý, view sông, giá 8 triệu/tháng, LH 0905123456"
OIK_ONLY = "Cho thuê nhà 3PN đường Ông Ích Khiêm, giá 12 triệu/tháng, LH 0905123456"


@pytest.mark.parametrize("key, district", [("tran thi ly", NHS), ("ong ich khiem", HC)])
def test_overwhelming_counts_keep_the_district(key, district):
    # Trần Thị Lý: segments Hải Châu + Ngũ Hành Sơn, Nhà Tốt NHS 56/59. Ông Ích Khiêm: HC + TK, HC 39/41.
    hit = locations.street_segment_area(key)
    assert hit["status"] == "dominant" and hit["district"] == district, hit
    assert len(hit["districts"]) >= 2
    assert locations.street_district_options(key) == []


@pytest.mark.parametrize("text, district", [(TTL_ONLY, NHS), (OIK_ONLY, HC)])
def test_overwhelming_street_listing_is_not_asked(text, district):
    result = post_reader.parse_listing(text)
    assert _district(result["fields"]) == district
    assert "district" not in result["missing"]


def test_not_overwhelming_multi_district_street_is_empty():
    # Hóa Sơn 3: Nhà Tốt 5 posts (< 10) -> not overwhelming -> empty.
    assert locations.street_segment_area("hoa son 3")["status"] == "ambiguous"
    assert locations.street_table_area("hoa son 3") is None


# --- 3c. Q3: suggested district buttons, one shared list for bot and web ----------------------

def test_suggestions_are_the_districts_of_the_street():
    assert locations.street_district_options("Đường Hóa Sơn 2") == [HC, NHS]
    assert locations.street_district_options("hoa son 2") == [HC, NHS]
    assert locations.street_district_options("Số 3") == []          # generic: type it
    assert locations.street_district_options("Hóa Sơn 9") == []      # one district: nothing to ask
    from db import listing_rules
    assert listing_rules.district_options({"street": "Hóa Sơn 2"}) == [HC, NHS]
    assert listing_rules.district_options({"street": "Hóa Sơn 2", "district": HC}) == []


def test_web_parse_returns_the_suggestions(monkeypatch):
    web = _read_web(monkeypatch, HS2_ONLY, {"street": "Hóa Sơn 2", "price_vnd": 9_000_000})
    assert "district" in web["missing"]
    assert web.get("district_options") == [HC, NHS], web.get("district_options")
    done = _read_web(monkeypatch, HS2_HH, {"street": "Hóa Sơn 2", "price_vnd": 9_000_000})
    assert not done.get("district_options")


def test_bot_asks_with_one_button_per_district_and_a_tap_saves_it(monkeypatch, tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "groupb"))
    from gb_harness import OWNER, Harness
    import db
    from intake import feat_intake
    from db import listing_rules
    h = Harness(monkeypatch, tmp_path)
    try:
        h.broker(OWNER, "anh", "pro")
        lid = h.listing(OWNER, status="draft", street="Hóa Sơn 2", district=None, ward=None)
        kb = feat_intake._missing_keyboard_for_fields(lid, ["district"])
        assert kb is not None, "no suggestion buttons for a two-district street"
        buttons = [b for row in kb.inline_keyboard for b in row]
        labels = [b.text for b in buttons]
        assert all(any(d in t for t in labels) for d in (HC, NHS)), labels
        parsed = (db.get_listing(lid) or {}).get("parsed") or {}
        assert len(buttons) == len(listing_rules.district_options(parsed)), "bot = shared list"
        hc = next(b for b in buttons if HC in b.text)
        assert hc.callback_data.startswith(f"editval:{lid}:district:")
        h.tap(OWNER, hc.callback_data)
        saved = (db.get_listing(lid) or {}).get("parsed") or {}
        assert saved.get("district") == HC, saved
    finally:
        h.close()


def test_my_an_7_listing_reads_ngu_hanh_son(monkeypatch):
    # GUARD: the street name contains the old ward Mỹ An; that reading stays whatever the table says.
    assert _district(post_reader.parse_listing(MA7_ONLY)["fields"]) == NHS
    result = _read_bot(monkeypatch, MA7_ONLY,
                       {"street": "Mỹ An 7", "district": NHS, "price_vnd": 8_000_000, "bedrooms": 2})
    assert _district(result["fields"]) == NHS


# --- 4. client requests: same rule ------------------------------------------------------------

def test_client_street_only_multi_district_is_empty():
    text = "Tìm nhà nguyên căn đường Hóa Sơn 2 dưới 10 triệu"
    assert locations.guess_client_area(text)["district"] is None
    assert locations.client_street_district(text) is None
    assert locations.street_catalog_area("hoa son 2") is None
    assert locations.street_catalog_area("hoa son 2", 2) is None


def test_client_ward_picks_the_segment():
    assert locations.guess_client_area("Tìm nhà đường Hóa Sơn 2 phường Hòa Hải dưới 10 triệu")["district"] == NHS
    assert locations.guess_client_area("Tìm nhà đường Hóa Sơn 2 phường Hòa Cường Nam dưới 10 triệu")["district"] == HC


def test_client_one_district_street_unchanged():
    # GUARD: HOASON2 / STREETCAT - Hóa Sơn 7 (not in OSM, counts Hải Châu) stays Hải Châu.
    assert locations.client_street_district("đường Hóa Sơn 7") == HC


def test_client_rules_area_follows_the_shared_rule():
    from db import client_rules
    area = client_rules.client_area("Tìm nhà nguyên căn đường Hóa Sơn 2 dưới 10 triệu")
    area = area[0] if isinstance(area, tuple) else area
    assert (area or {}).get("district") is None, area


# --- 5. one shared function: bot = web = client -----------------------------------------------

def test_every_reader_goes_through_street_segments(monkeypatch):
    """Make Hóa Sơn 9 (one district) two-district in the table only: every reader must follow."""
    original = locations.street_segments

    def fake(street_key, *args, **kwargs):
        if street_key == "hoa son 9":
            return [{"district": HC, "wards": ["Hòa Cường Nam"]},
                    {"district": NHS, "wards": ["Hòa Hải"]}]
        return original(street_key, *args, **kwargs)

    monkeypatch.setattr(locations, "street_segments", fake)
    locations.reload()
    try:
        _clear_caches()
        assert locations.guess_area(HS9_ONLY)["district"] is None, "listing reader"
        assert _district(post_reader.parse_listing(HS9_ONLY)["fields"]) is None, "parser"
        assert locations.guess_client_area("Tìm nhà đường Hóa Sơn 9 dưới 10 triệu")["district"] is None, "client"
        assert locations.client_street_district("đường Hóa Sơn 9") is None, "client street"
        bot = _read_bot(monkeypatch, HS9_ONLY, {"street": "Hóa Sơn 9", "price_vnd": 9_000_000})
        assert _district(bot["fields"]) is None, "bot intake"
        web = _read_web(monkeypatch, HS9_ONLY, {"street": "Hóa Sơn 9", "price_vnd": 9_000_000})
        assert _district(web["fields"]) is None, "mini app parse"
    finally:
        monkeypatch.setattr(locations, "street_segments", original)
        locations.reload()
        _clear_caches()


@pytest.mark.parametrize("text, ai", [
    (HS2_ONLY, {"street": "Hóa Sơn 2", "district": HC, "price_vnd": 9_000_000}),
    (HS2_HCN, {"street": "Hóa Sơn 2", "price_vnd": 9_000_000}),
    (HS2_HH, {"street": "Hóa Sơn 2", "price_vnd": 9_000_000}),
    (VCC_ONLY, {"street": "Võ Chí Công", "district": "Cẩm Lệ", "price_vnd": 9_000_000}),
    (MA7_ONLY, {"street": "Mỹ An 7", "price_vnd": 8_000_000}),
])
def test_bot_and_web_read_the_same_district_and_ask_the_same(monkeypatch, text, ai):
    bot = _read_bot(monkeypatch, text, ai)
    web = _read_web(monkeypatch, text, ai)
    assert _district(bot["fields"]) == _district(web["fields"]), (bot["fields"], web["fields"])
    assert ("district" in bot["missing"]) == ("district" in web["missing"])
    from db import listing_rules
    assert listing_rules.district_options(bot["fields"]) == (web.get("district_options") or []), "same buttons"
    if text in (HS2_ONLY, VCC_ONLY):
        assert _district(bot["fields"]) is None and "district" in bot["missing"]


# --- 6. independent check against the raw boundaries (skipped when the download is absent) ----

_BOUNDARIES = os.environ.get("GEOSEG_BOUNDARIES", "C:/tmp/geo/old.json")


def _fold(s):
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _rings(rel):
    ways = [[(p["lon"], p["lat"]) for p in m["geometry"]] for m in rel["members"]
            if m["type"] == "way" and m.get("role") in ("outer", "") and m.get("geometry")]
    ways = [w for w in ways if len(w) > 1]
    out = []
    while ways:
        ring = ways.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, w in enumerate(ways):
                if w[0] == ring[-1]:
                    ring += w[1:]
                elif w[-1] == ring[-1]:
                    ring += w[::-1][1:]
                elif w[-1] == ring[0]:
                    ring = w[:-1] + ring
                elif w[0] == ring[0]:
                    ring = w[::-1][:-1] + ring
                else:
                    continue
                ways.pop(i)
                changed = True
                break
        out.append(ring)
    return out


def _inside(x, y, ring):
    c = False
    for i in range(len(ring) - 1):
        x1, y1 = ring[i]
        x2, y2 = ring[i + 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


_WAYS = os.environ.get("GEOSEG_WAYS", "C:/tmp/geo/ways.json")


def _samples(geometry, step=50.0):
    import math
    out = []
    for a, b in zip(geometry, geometry[1:]):
        dy = (b["lat"] - a["lat"]) * 111320
        dx = (b["lon"] - a["lon"]) * 111320 * math.cos(math.radians(a["lat"]))
        n = max(1, int(math.hypot(dx, dy) // step))
        out += [(a["lon"] + (b["lon"] - a["lon"]) * i / n, a["lat"] + (b["lat"] - a["lat"]) * i / n)
                for i in range(n)]
    return out + [(geometry[-1]["lon"], geometry[-1]["lat"])]


@pytest.mark.skipif(not (os.path.exists(_BOUNDARIES) and os.path.exists(_WAYS)),
                    reason="raw OSM boundaries / way geometry not downloaded")
def test_table_agrees_with_raw_boundaries_on_full_way_geometry():
    """Independent re-measure: districts holding >= 5 samples of a street (well above the 2-sample
    floor, so sampler details cannot flip it) must be segments of that street in the table."""
    elements = json.load(open(_BOUNDARIES, encoding="utf-8"))["elements"]
    quan = {re.sub(r"^(Quận|Huyện)\s+", "", e["tags"]["name"]): _rings(e) for e in elements
            if e["tags"].get("admin_level") == "6"
            and (e["tags"]["name"].startswith("Quận") or e["tags"]["name"] == "Huyện Hòa Vang")}
    assert len(quan) == 7
    by_key = {}
    for w in json.load(open(_WAYS, encoding="utf-8"))["elements"]:
        name, geometry = (w.get("tags") or {}).get("name"), w.get("geometry") or []
        if name and len(geometry) > 1:
            by_key.setdefault(_key(name), []).append(geometry)
    checked = 0
    for key in sorted(by_key)[::25]:
        count = {}
        for geometry in by_key[key]:
            for lon, lat in _samples(geometry):
                q = next((q for q, rings in quan.items() if any(_inside(lon, lat, r) for r in rings)), None)
                if q:
                    count[q] = count.get(q, 0) + 1
        strong = {q for q, n in count.items() if n >= 5}
        if not strong:
            continue
        table = {s["district"] for s in locations.street_segments(key) or []}
        assert strong <= table, (key, count, table)
        checked += 1
    assert checked >= 60, checked


# --- 6. GEOFIX (owner approved 14/11/2026): a stated building beats a bridge; alley keys -------
# A written building / ward that names one district wins over a street name that spans districts, and
# "cầu X" is a landmark, not the address "đường X". Bot (guess_area) and client (guess_client_area)
# must read the same text the same way.

BRIDGE_TEXTS = [
    "An Trung, Da Nang next to Tran Thi Ly Bridge",
    "An Trung, Đà Nẵng gần cầu Trần Thị Lý",
    "An Trung Da Nang gan cau Tran Thi Ly",
    "Cho thuê nhà An Trung, gần cầu Trần Thị Lý, 3PN, giá 9 triệu",
]


def test_an_trung_alone_reads_son_tra():
    # GUARD (green today): the building "An Trung" is the only signal.
    assert locations.guess_area("An Trung, Da Nang")["district"] == ST
    assert locations.guess_client_area("An Trung, Da Nang")["district"] == ST


@pytest.mark.parametrize("text", BRIDGE_TEXTS)
def test_building_beats_bridge_in_bot_and_client(text):
    assert locations.guess_area(text)["district"] == ST, text
    assert locations.guess_client_area(text)["district"] == ST, text


def test_bridge_alone_keeps_todays_reading():
    # CONTROL (value measured 14/11 before the fix): a bridge with no ward/building still reads as
    # today. Listing reader -> Ngũ Hành Sơn (street table: Trần Thị Lý is dominant there); client
    # reader -> empty. Not a decision about those values; the fix must not move them.
    for text in ("gần cầu Trần Thị Lý", "near Tran Thi Ly Bridge, Da Nang"):
        assert locations.guess_area(text)["district"] == NHS, text
        assert locations.guess_client_area(text)["district"] is None, text


def test_street_written_as_street_keeps_its_reading():
    # CONTROL: "đường Trần Thị Lý" is a real address, not a bridge; the one-signal reading is today's.
    assert locations.guess_area("nhà đường Trần Thị Lý")["district"] == NHS


ALLEY_TRUTH = [
    ("138/97/40 Hoàng Văn Thái", "Liên Chiểu"),
    ("202/75/14 Hoàng Văn Thái", "Liên Chiểu"),
    ("K391 Nguyễn Văn Linh", "Thanh Khê"),
    ("Cho thuê nhà kiệt 138/97/40 đường Hoàng Văn Thái, 3PN, giá 7 triệu", "Liên Chiểu"),
    ("138/97/40 Hoang Van Thai, Da Nang", "Liên Chiểu"),
    ("k391 nguyen van linh", "Thanh Khê"),
]


@pytest.mark.parametrize("text,district", ALLEY_TRUTH)
def test_alley_key_of_one_district_beats_the_multi_district_road(text, district):
    # The table has its own key for the alley (one district, many samples); OSM truth, not the road's.
    assert [s["district"] for s in locations.street_segments(
        "138/97/40 duong hoang van thai")] == ["Liên Chiểu"]
    assert locations.guess_area(text)["district"] == district, text
    assert locations.guess_client_area(text)["district"] == district, text


@pytest.mark.parametrize("text", ["Hoàng Văn Thái", "nhà đường Hoàng Văn Thái", "Nguyễn Văn Linh",
                                  "123 Hoàng Văn Thái", "K392 Nguyễn Văn Linh"])
def test_road_alone_or_unknown_alley_stays_empty(text):
    # CONTROL: today's reading (empty: the road lies in several districts / the alley is not in the table).
    assert locations.guess_area(text)["district"] is None, text
    assert locations.guess_client_area(text)["district"] is None, text


@pytest.mark.parametrize("text", ["An Trung, đường Trần Thị Lý", "An Trung, Trần Thị Lý, Đà Nẵng"])
def test_building_beats_dominant_multi_district_street(text):
    # Trần Thị Lý lies in three old districts and is settled only by Nhà Tốt's counts; the written
    # building An Trung (Sơn Trà) is the clearer signal. Bot = client.
    assert locations.guess_area(text)["district"] == ST, text
    assert locations.guess_client_area(text)["district"] == ST, text


@pytest.mark.parametrize("text,street_district", [
    ("An Trung, gần cầu Trần Quý Cáp", "Hải Châu"),
    ("An Trung, next to Phan Thanh Bridge", "Thanh Khê"),
])
def test_bridge_named_like_a_one_district_street_is_not_an_address(text, street_district):
    # Rule test with a street settled to ONE district (not dominant): "cầu X" must not count as the
    # road X beside the building. Alone, the same bridge text keeps today's street reading (control).
    assert locations.guess_area(text)["district"] == ST, text
    assert locations.guess_client_area(text)["district"] == ST, text
    assert locations.guess_area(text.split(", ", 1)[1])["district"] == street_district


def test_street_and_bridge_of_the_same_name_is_still_a_street_mention():
    # CONTROL: written once as a road and once as a bridge, the road mention stays a street address.
    assert locations.guess_area("An Trung, đường Trần Quý Cáp, gần cầu Trần Quý Cáp")["district"] is None


# --- 7. GEOSEG 15/11 (Khanh): 85% band needs the OSM-largest district --------------------------
# >= 10 Nhà Tốt posts and >= 90% in one district keep it (unchanged). New: from 85% up to 90% the
# district is kept too, but only when it is also the district with the most OSM samples of the street.

def _band(monkeypatch, counts, segments):
    monkeypatch.setattr(locations, "street_segments", lambda key, city=None: segments)
    monkeypatch.setattr(locations, "_street_evidence", lambda city=None: ({"fake road": counts}, {}, {}))
    return locations.street_segment_area("fake road")


def test_band_85_to_90_needs_the_osm_largest_district(monkeypatch):
    segs = [{"district": ST, "wards": [], "points": 50}, {"district": NHS, "wards": [], "points": 10}]
    hit = _band(monkeypatch, {ST: 87, NHS: 13}, segs)            # 87%, Sơn Trà is also OSM-largest
    assert hit["status"] == "dominant" and hit["district"] == ST
    hit = _band(monkeypatch, {NHS: 87, ST: 13}, segs)            # 87% but NHS has fewer OSM samples
    assert hit["status"] == "ambiguous" and hit["district"] is None
    hit = _band(monkeypatch, {ST: 84, NHS: 16}, segs)            # below 85%
    assert hit["status"] == "ambiguous"
    hit = _band(monkeypatch, {NHS: 92, ST: 8}, segs)             # >= 90% keeps as before, OSM size irrelevant
    assert hit["status"] == "dominant" and hit["district"] == NHS
    hit = _band(monkeypatch, {ST: 8}, segs)                      # fewer than 10 posts
    assert hit["status"] == "ambiguous"


def test_tran_hung_dao_reads_son_tra():
    # Nhà Tốt 149/167 = 89.2% Sơn Trà, and OSM has more samples in Sơn Trà (192) than Ngũ Hành Sơn (40).
    for text in ("Cho thuê căn hộ 2PN đường Trần Hưng Đạo, giá 9 triệu/tháng", "nhà đường Trần Hưng Đạo"):
        assert locations.guess_area(text)["district"] == ST, text
    assert locations.street_segment_area("tran hung dao")["status"] == "dominant"


def test_client_reader_treats_tran_hung_dao_like_every_other_dominant_street():
    # CONTROL (measured 15/11): guess_client_area reads folded lower-case text, so it never takes a
    # district from a plain street name, dominant or one-district (Ông Ích Khiêm, Lê Đình Dương -> None
    # there while the listing reader says Hải Châu). Not part of this rule; Trần Hưng Đạo follows suit.
    for road in ("Trần Hưng Đạo", "Ông Ích Khiêm", "Lê Đình Dương"):
        assert locations.guess_client_area("Tìm nhà đường " + road)["district"] is None, road


@pytest.mark.parametrize("road", ["Nguyễn Hữu Thọ", "Xô Viết Nghệ Tĩnh", "Hà Bổng"])
def test_roads_below_the_rule_still_ask(road):
    # Nguyễn Hữu Thọ 88.6% but Nhà Tốt's district (Hải Châu) has fewer OSM samples than Cẩm Lệ;
    # Xô Viết Nghệ Tĩnh 84.4%; Hà Bổng 80%.
    text = "Cho thuê nhà đường %s, 3PN, giá 12 triệu/tháng" % road
    assert locations.guess_area(text)["district"] is None, text
    assert locations.guess_client_area(text)["district"] is None, text


def test_roads_kept_at_90_percent_stay_kept():
    # GUARD: Kinh Dương Vương and Nguyễn Xí are >= 90% Liên Chiểu in Nhà Tốt; the 90% rule is unchanged.
    for key in ("kinh duong vuong", "nguyen xi"):
        hit = locations.street_segment_area(key)
        assert hit["status"] == "dominant" and hit["district"] == "Liên Chiểu", key
