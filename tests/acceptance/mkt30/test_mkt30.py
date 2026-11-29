"""MKT30 acceptance tests (02/11/2026). Spec: .coord/clientbot/spec-mkt30.md (rules M1-M15).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.
Tests check intent, not exact wording. Every expected number is a literal worked out by hand in
mkt30_harness.py (FB_BASE / NT_BASE) or in the test that uses it.
"""
import datetime as dt
import hashlib
import json
import pathlib
import re
import sqlite3
from contextlib import closing

from mkt30_harness import (  # noqa: F401
    FB_ASOF, FB_BASE, FB_BASE_NUMBERS, FB_PHONE, FB_URL, FIELDS_HC2, NT_ASOF, NT_BASE, NT_BASE_NUMBERS,
    NT_PHONE, NT_URL, REAL_NT, REAL_RID, RENTER_TG, RID_DDL, NT_DDL, TR, answer, base_sources, build, need,
    nt_ms, numbers, pair_rows, prod, rows, shifted, src, out, w,
)

PRICE_TEXT = re.compile(r"\d+(?:,\d+)?\s*tr")
ALLOWED_KEYS = {"source", "label", "enough", "n", "median", "p25", "p75", "as_of", "window_days",
                "within_budget", "text_vi"}


def no_numbers(row):
    return row["median"] is None and row["p25"] is None and row["p75"] is None


# ------------------------------------------------------------------ M1 two lines
def test_two_rows_two_sources_in_fixed_order(src, out):
    """M1."""
    build(src, out)
    res = answer(out, FIELDS_HC2)
    assert len(res["pairs"]) == 1
    pair = res["pairs"][0]
    assert pair["district"] == "Hải Châu" and pair["bedrooms"] == 2
    assert [r["source"] for r in pair["rows"]] == ["facebook", "nhatot"]
    assert [r["label"] for r in pair["rows"]] == ["Facebook", "Nhà Tốt"]
    for banned in ("median", "p25", "p75", "n", "rows"):
        assert banned not in res, "no combined number at the top level (%s)" % banned


def test_facebook_and_nhatot_are_not_deduplicated_against_each_other(src, out):
    """M1/M5/M6: the same flat posted in both stores counts in both lines."""
    src.fb(9_900_000, k=1)
    src.nt_row(9_900_000, k=1)
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    # sorted FB: 6 7 8 9.2 9.9 10 11 12 13.2 14 16 -> n=11, middle = 10
    assert numbers(fb)["n"] == 11 and fb["median"] == 10_000_000
    # sorted NT: 7 8 9 9.9 10.2 11 12 13 14.2 15 17 -> n=11, middle = 11
    assert numbers(nt)["n"] == 11 and nt["median"] == 11_000_000


# ------------------------------------------------------------------ M2 row content
def test_each_row_counts_and_percentiles_match_the_hand_numbers(src, out):
    """M2."""
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    assert numbers(fb) == FB_BASE_NUMBERS
    assert numbers(nt) == NT_BASE_NUMBERS
    assert fb["enough"] is True and nt["enough"] is True
    assert fb["window_days"] == 30 and nt["window_days"] == 30
    for row in (fb, nt):
        for key in ("median", "p25", "p75", "n"):
            assert isinstance(row[key], int), "%s must be a whole number of VND / listings" % key


def test_each_row_has_its_own_as_of(src, out):
    """M2/M3: two stores, two different newest days."""
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    assert fb["as_of"] == FB_ASOF
    assert nt["as_of"] == NT_ASOF
    assert fb["as_of"] != nt["as_of"]


def test_as_of_is_the_newest_day_of_the_source_table(src, out):
    """M2: measured over ALL rows of the source, before any filter (an off-band newest row still moves it)."""
    src.fb(500_000, k=-1)          # one day after FB_ASOF, price out of band
    build(src, out)
    fb, _nt = rows(answer(out, FIELDS_HC2))
    assert fb["as_of"] == "2026-06-16"
    assert numbers(fb) == FB_BASE_NUMBERS      # the bad row is not counted; base rows are 1..10 days back


# ------------------------------------------------------------------ M3 window per source
def test_window_runs_to_each_sources_own_newest_day_not_to_today(src, out):
    """M3: both fake stores end months before today; a window counted from today would see nothing. A row 25
    days before a store's own newest day is in, although it is 40+ days before the other store's newest day."""
    assert dt.date.today() - dt.date.fromisoformat(FB_ASOF) > dt.timedelta(days=60)
    src.nt_row(20 * TR, k=25)
    src.fb(20 * TR, k=25)
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    assert fb["n"] == 11 and nt["n"] == 11


def test_window_edges_29_days_in_31_days_out_facebook(src, out):
    """M3."""
    src.fb(20 * TR, k=29)
    src.fb(5 * TR, k=31)
    src.fb(5 * TR, k=60)
    build(src, out)
    fb, _nt = rows(answer(out, FIELDS_HC2))
    # sorted: 6 7 8 9.2 10 11 12 13.2 14 16 20 -> n=11, middle 11, p25 8+0.5*1.2, p75 13.2+0.5*0.8
    assert numbers(fb) == {"n": 11, "median": 11_000_000, "p25": 8_600_000, "p75": 13_600_000}


def test_window_edges_29_days_in_31_days_out_nhatot(src, out):
    """M3: 29 days before the Nhà Tốt newest day (2026-06-01) is in, 31 days is out."""
    src.nt_row(20 * TR, k=29)
    src.nt_row(5 * TR, k=31)
    src.nt_row(5 * TR, k=60)
    build(src, out)
    _fb, nt = rows(answer(out, FIELDS_HC2))
    # sorted: 7 8 9 10.2 11 12 13 14.2 15 17 20 -> n=11, middle 12, p25 9+0.5*1.2, p75 14.2+0.5*0.8
    assert numbers(nt) == {"n": 11, "median": 12_000_000, "p25": 9_600_000, "p75": 14_600_000}


# ------------------------------------------------------------------ M4 missing data
def test_nine_listings_is_missing_ten_is_enough(src, out, tmp_path):
    """M4: nine of each source is missing, ten is enough."""
    src.rid.pop()
    src.nt.pop()
    build(src, out)
    fb9, nt9 = rows(answer(out, FIELDS_HC2))
    assert fb9["n"] == 9 and not fb9["enough"]
    assert nt9["n"] == 9 and not nt9["enough"]
    folder = tmp_path / "ten"
    folder.mkdir()
    out10 = tmp_path / "ten.db"
    build(base_sources(folder), out10)
    fb10, nt10 = rows(answer(out10, FIELDS_HC2))
    assert fb10["n"] == 10 and fb10["enough"]
    assert nt10["n"] == 10 and nt10["enough"]


def test_missing_row_has_no_numbers_and_says_so(src, out):
    """M4: a missing row shows n, no median/p25/p75, and its text names no price."""
    src.rid.pop()
    build(src, out)
    fb, nt = rows(answer(out, dict(FIELDS_HC2, budget_max=11_000_000)))
    assert fb["n"] == 9 and fb["enough"] is False
    assert no_numbers(fb)
    assert fb["within_budget"] is None
    assert "chưa đủ dữ liệu" in fb["text_vi"].lower()
    assert "9" in fb["text_vi"]
    assert not PRICE_TEXT.search(fb["text_vi"]), "a missing row must not print a price: %r" % fb["text_vi"]
    assert nt["enough"] is True and numbers(nt) == NT_BASE_NUMBERS       # the other source is not blocked by it


def test_missing_cell_does_not_borrow_from_another_cell(src, out):
    """M4: neighbouring cells are rich, the asked cell has 9 -> still missing."""
    src.rid.pop()                                           # Hải Châu 2PN: 9
    for i in range(30):
        src.fb(10 * TR + i * 100_000, k=i % 20, district="Son Tra")
        src.fb(10 * TR + i * 100_000, k=i % 20, bedrooms=3.0)
    build(src, out)
    fb, _nt = rows(answer(out, FIELDS_HC2))
    assert fb["n"] == 9 and not fb["enough"] and no_numbers(fb)


# ------------------------------------------------------------------ M5 Nhà Tốt rows
def test_nhatot_deleted_ads_are_counted(src, out):
    """M5: the base already holds 3 deleted of 10; with all 10 deleted nothing changes."""
    for r in src.nt:
        r["payload"]["listing_status"] = "deleted"
    build(src, out)
    _fb, nt = rows(answer(out, FIELDS_HC2))
    assert numbers(nt) == NT_BASE_NUMBERS and nt["enough"]


def test_nhatot_confirmed_cluster_counts_once_with_the_newest_row(src, out):
    """M5: two rows of one confirmed cluster -> one point, the newer observation (20 tr, not 5 tr)."""
    src.nt_row(5 * TR, k=4, cluster="nhatot:dup1", cluster_status="confirmed")
    src.nt_row(20 * TR, k=2, cluster="nhatot:dup1", cluster_status="confirmed")
    build(src, out)
    _fb, nt = rows(answer(out, FIELDS_HC2))
    # sorted: 7 8 9 10.2 11 12 13 14.2 15 17 20 -> n=11 (not 12), middle 12, p25 9.6, p75 14.6
    assert numbers(nt) == {"n": 11, "median": 12_000_000, "p25": 9_600_000, "p75": 14_600_000}


def test_nhatot_date_comes_from_observed_at_in_vietnam_time(src, out):
    """M5: 01:00 on 2026-06-02 in Vietnam is still 2026-06-01 in UTC; the date is the Vietnam one."""
    src.nt_row(20 * TR, k=-1, hour=1)
    build(src, out)
    _fb, nt = rows(answer(out, FIELDS_HC2))
    assert nt["as_of"] == "2026-06-02"
    assert nt["n"] == 11


# ------------------------------------------------------------------ M6 Facebook rows
def test_facebook_duplicates_are_not_counted(src, out):
    """M6."""
    src.fb(3 * TR, k=1, dup_of="fb00001")
    src.fb(30 * TR, k=1, dup_of="fb00002")
    build(src, out)
    fb, _nt = rows(answer(out, FIELDS_HC2))
    assert numbers(fb) == FB_BASE_NUMBERS


def test_facebook_district_comes_from_the_standard_column(src, out):
    """M6: a row whose raw district is junk but district_std is Hai Chau counts; the reverse does not."""
    src.fb(20 * TR, k=1)
    src.rid[-1]["district"] = "Son Tra; My Khe"
    src.fb(3 * TR, k=1, district="Son Tra")
    src.rid[-1]["district"] = "Hai Chau"
    build(src, out)
    fb, _nt = rows(answer(out, FIELDS_HC2))
    assert fb["n"] == 11, "district_std decides, not the raw district column"


# ------------------------------------------------------------------ M7 studio
def _studio_sources(src):
    src.rid.clear()
    src.nt.clear()
    prices = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
    # Facebook (Khanh 3/11): 6 typed studio (the type wins even with a bedroom number), 4 with an empty or 0
    # bedroom number and the word in the excerpt
    for i, p in enumerate(prices[:6]):
        src.fb(p * TR, k=i, ptype="studio", bedrooms=1.0 if i == 0 else None)
    for i, (p, text) in enumerate(zip(prices[6:], ["Studio full nội thất", "STUDIO gần biển",
                                                   "studio mới", "căn hộ Studio"])):
        src.fb(p * TR, k=i, bedrooms=0.0 if i == 0 else None, excerpt=text)
    src.fb(5 * TR, k=1, bedrooms=None, excerpt="can ho gan bien")         # not a studio, no bedrooms: nowhere
    src.fb(5 * TR, k=1, bedrooms=1.0, excerpt="can ho 1 phong ngu")       # a 1-bedroom: not cell 0
    # Nhà Tốt (Khanh 3/11): empty or 0 bedroom number and the word in the title or the subtype
    for i, p in enumerate(prices[:5]):
        src.nt_row(p * TR, k=i, bedrooms=0.0 if i == 0 else None, title="STUDIO cho thuê")
    for i, p in enumerate(prices[5:]):
        src.nt_row(p * TR, k=i, bedrooms=None, subtype="Studio")
    src.nt_row(5 * TR, k=1, bedrooms=None)
    src.nt_row(5 * TR, k=1, bedrooms=1.0)


def test_studio_by_type_or_by_word_goes_to_cell_zero(src, out):
    """M7 (Khanh 3/11): sorted 3..12 tr, n=10, median 7.5, p25 5+0.25 = 5.25, p75 9+0.75 = 9.75; both request shapes."""
    _studio_sources(src)
    build(src, out)
    expect = {"n": 10, "median": 7_500_000, "p25": 5_250_000, "p75": 9_750_000}
    for fields in ({"areas": ["Hải Châu"], "accepted_bedrooms": ["studio"]},
                   {"areas": ["Hải Châu"], "bedrooms": 0}):
        fb, nt = rows(answer(out, fields))
        assert numbers(fb) == expect, fields
        assert numbers(nt) == expect, fields


def test_listing_with_a_bedroom_number_keeps_its_cell_even_with_the_word_studio(src, out):
    """M7 (Khanh 3/11): bedrooms >= 1 written -> stays in that bedroom cell, never in the studio cell, in both
    sources, whatever the word studio says (excerpt / title / description / subtype)."""
    src.rid.clear()
    src.nt.clear()
    for i, price in enumerate(FB_BASE):
        src.fb(price, k=i, bedrooms=1.0, excerpt="căn hộ kiểu studio 1 phòng ngủ")
    for i, price in enumerate(NT_BASE):
        src.nt_row(price, k=i, bedrooms=1.0, title="Studio 1PN", description="studio", subtype="Studio")
    build(src, out)
    fb, nt = rows(answer(out, {"areas": ["Hải Châu"], "bedrooms": 1}))
    assert numbers(fb) == FB_BASE_NUMBERS and numbers(nt) == NT_BASE_NUMBERS
    sfb, snt = rows(answer(out, {"areas": ["Hải Châu"], "accepted_bedrooms": ["studio"]}))
    assert sfb["n"] == 0 and snt["n"] == 0, "1-bedroom listings leaked into the studio cell"


def test_studio_word_only_in_a_long_text_does_not_make_a_studio(src, out):
    """M7 (Khanh 3/11): empty bedroom number + the word only in the Nhà Tốt description (or the Facebook
    full_text) is not a studio; the studio cell keeps its hand numbers."""
    _studio_sources(src)
    for i in range(3):
        src.nt_row(20 * TR, k=1, bedrooms=None, description="căn hộ studio view sông, 1 phòng ngủ")
        src.fb(20 * TR, k=1, bedrooms=None, excerpt="can ho gan bien")
        src.rid[-1]["full_text"] = "cho thue studio gan bien"
    build(src, out)
    expect = {"n": 10, "median": 7_500_000, "p25": 5_250_000, "p75": 9_750_000}
    fb, nt = rows(answer(out, {"areas": ["Hải Châu"], "accepted_bedrooms": ["studio"]}))
    assert numbers(fb) == expect and numbers(nt) == expect


def test_unknown_bedrooms_without_studio_word_is_in_no_bedroom_cell(src, out):
    """M7: rows with no bedroom number and no studio word never land in a 2-bedroom cell."""
    src.fb(20 * TR, k=1, bedrooms=None)
    src.nt_row(20 * TR, k=1, bedrooms=None)
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    assert numbers(fb) == FB_BASE_NUMBERS and numbers(nt) == NT_BASE_NUMBERS


# ------------------------------------------------------------------ M8 price band
def test_price_band_edges(src, out):
    """M8: 999,999 and 100,000,000 out; 1,000,000 and 99,999,999 in; no price out."""
    for price in (999_999, 1_000_000, 99_999_999, 100_000_000, 0, None):
        src.fb(price, k=1)
        src.nt_row(price, k=1)
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    # FB sorted: 1 6 7 8 9.2 10 11 12 13.2 14 16 99.999999 -> n=12, median 10.5, p25 7.75, p75 13.4
    assert numbers(fb) == {"n": 12, "median": 10_500_000, "p25": 7_750_000, "p75": 13_400_000}
    # NT sorted: 1 7 8 9 10.2 11 12 13 14.2 15 17 99.999999 -> n=12, median 11.5, p25 8.75, p75 14.4
    assert numbers(nt) == {"n": 12, "median": 11_500_000, "p25": 8_750_000, "p75": 14_400_000}


# ------------------------------------------------------------------ M9 district
def test_listing_without_district_is_in_no_district_cell(src, out):
    """M9: no district, or a district outside the 7 old ones."""
    src.fb(20 * TR, k=1, district=None)
    src.fb(20 * TR, k=1, district="Hoi An")
    src.nt_row(20 * TR, k=1, district=None)
    src.nt_row(20 * TR, k=1, district="thanh pho hoi an")
    build(src, out)
    fb, nt = rows(answer(out, FIELDS_HC2))
    assert numbers(fb) == FB_BASE_NUMBERS and numbers(nt) == NT_BASE_NUMBERS


def test_district_spellings_are_one_key(src, out):
    """M9/M10: store spells 'Hai Chau' / 'quan hai chau'; the request may spell it any usual way."""
    build(src, out)
    for areas in (["Hải Châu"], ["Quận Hải Châu"], ["hai chau"], ["QUAN HAI CHAU"],
                  [{"district": "Hải Châu"}], [{"district": "Quận Hải Châu", "ward": "Hòa Cường Nam"}]):
        fb, nt = rows(answer(out, {"areas": areas, "bedrooms": 2}))
        assert numbers(fb) == FB_BASE_NUMBERS, areas
        assert numbers(nt) == NT_BASE_NUMBERS, areas


# ------------------------------------------------------------------ M10 request to cell
def test_request_without_known_district_or_bedrooms_is_incomplete(src, out):
    """M10."""
    build(src, out)
    for fields in ({"bedrooms": 2}, {"areas": []}, {"areas": ["Hội An"], "bedrooms": 2},
                   {"areas": ["Hải Châu"]}, {}):
        res = answer(out, fields)
        assert res["pairs"] == [], fields
        assert res["reason"] == "request_incomplete", fields


def _combo_sources(src):
    """Ten Facebook and ten Nhà Tốt listings in each of four cells: (Hải Châu|Thanh Khê) x (2|3 bedrooms).
    Prices of a cell = the base prices + offset, so each cell's numbers are the base numbers + offset."""
    offsets = {("Hai Chau", 2.0): 0, ("Hai Chau", 3.0): 10 * TR, ("Thanh Khe", 2.0): 20 * TR,
               ("Thanh Khe", 3.0): 30 * TR}
    src.rid.clear()
    src.nt.clear()
    for (dist, bed), off in offsets.items():
        for i, p in enumerate(FB_BASE):
            src.fb(p + off, k=i, district=dist, bedrooms=bed)
        for i, p in enumerate(NT_BASE):
            src.nt_row(p + off, k=i, district="quan " + dist.lower(), bedrooms=bed)


def test_two_districts_by_two_bedroom_counts_give_four_pairs_in_request_order(src, out):
    """M10/Q1 (owner 2/11): 2 districts x 2 bedroom counts = 4 pairs = 8 rows, no union, request order kept."""
    _combo_sources(src)
    build(src, out)
    res = answer(out, {"areas": ["Thanh Khê", "Hải Châu"], "accepted_bedrooms": [3, 2]})
    got = [(p["district"], p["bedrooms"]) for p in res["pairs"]]
    assert got == [("Thanh Khê", 3), ("Thanh Khê", 2), ("Hải Châu", 3), ("Hải Châu", 2)]
    assert sum(len(p["rows"]) for p in res["pairs"]) == 8
    for pair, off in zip(res["pairs"], (30 * TR, 20 * TR, 10 * TR, 0)):
        fb, nt = pair_rows(pair)
        assert numbers(fb) == shifted(FB_BASE_NUMBERS, off), pair["district"]
        assert numbers(nt) == shifted(NT_BASE_NUMBERS, off), pair["district"]
    again = answer(out, {"areas": ["Hải Châu", "Thanh Khê"], "accepted_bedrooms": [2, 3]})
    assert [(p["district"], p["bedrooms"]) for p in again["pairs"]] == [
        ("Hải Châu", 2), ("Hải Châu", 3), ("Thanh Khê", 2), ("Thanh Khê", 3)]


def test_several_districts_give_one_pair_each_not_a_union(src, out):
    """M10/Q1: five listings in each of two districts: two pairs of n=5 (missing), not one pair of n=10."""
    for i, r in enumerate(src.rid):
        r["district"] = r["district_std"] = "Hai Chau" if i < 5 else "Thanh Khe"
    for i, r in enumerate(src.nt):
        r["district"] = "quan hai chau" if i < 5 else "quan thanh khe"
    build(src, out)
    res = answer(out, {"areas": ["Hải Châu", "Thanh Khê"], "bedrooms": 2})
    assert len(res["pairs"]) == 2
    for pair in res["pairs"]:
        fb, nt = pair_rows(pair)
        assert fb["n"] == 5 and not fb["enough"] and no_numbers(fb)
        assert nt["n"] == 5 and not nt["enough"] and no_numbers(nt)


def test_several_bedroom_counts_give_one_pair_each_not_a_union(src, out):
    """M10/Q1: five 2-bedroom and five 3-bedroom listings: pairs for 2 and 3, each n=5 (missing)."""
    for i, r in enumerate(src.rid):
        r["bedrooms"] = 2.0 if i < 5 else 3.0
    for i, r in enumerate(src.nt):
        r["bedrooms"] = 2.0 if i < 5 else 3.0
    build(src, out)
    res = answer(out, {"areas": ["Hải Châu"], "accepted_bedrooms": [2, 3]})
    assert [p["bedrooms"] for p in res["pairs"]] == [2, 3]
    for pair in res["pairs"]:
        assert [r["n"] for r in pair["rows"]] == [5, 5]


def test_four_plus_is_its_own_cell_three_is_exactly_three(src, out):
    """M10/Q4 (owner 2/11): 3PN = exactly 3 rooms; 4PN+ = 4 or more. A 3PN listing is not in 4+, a 5PN is."""
    src.rid.clear()
    src.nt.clear()
    for i, p in enumerate(FB_BASE):
        src.fb(p + 50 * TR, k=i, bedrooms=3.0)                       # ten 3-bedroom listings, +50 tr
        src.fb(p, k=i, bedrooms=4.0 if i < 5 else 5.0)               # five 4PN + five 5PN, base prices
    for i, p in enumerate(NT_BASE):
        src.nt_row(p + 50 * TR, k=i, bedrooms=3.0)
        src.nt_row(p, k=i, bedrooms=4.0 if i < 5 else 5.0)
    build(src, out)
    res = answer(out, {"areas": ["Hải Châu"], "accepted_bedrooms": [3, "4+"]})
    assert [p["bedrooms"] for p in res["pairs"]] == [3, "4+"]
    three, four = res["pairs"]
    assert numbers(pair_rows(three)[0]) == shifted(FB_BASE_NUMBERS, 50 * TR)       # no 4/5 rooms in it
    assert numbers(pair_rows(three)[1]) == shifted(NT_BASE_NUMBERS, 50 * TR)
    assert numbers(pair_rows(four)[0]) == FB_BASE_NUMBERS                          # 4 and 5 in, 3 out
    assert numbers(pair_rows(four)[1]) == NT_BASE_NUMBERS


def test_property_type_filters_facebook_by_its_map(src, out):
    """M10: house / apartment (penthouse counts as apartment) / no filter."""
    src.rid.clear()
    for i, price in enumerate(FB_BASE):
        src.fb(price, k=i, ptype="house")
    for i in range(5):
        src.fb(30 * TR, k=i, ptype="apartment")
    for i in range(5):
        src.fb(30 * TR, k=i, ptype="penthouse")
    for i in range(3):
        src.fb(30 * TR, k=i, ptype="unknown")
    build(src, out)
    base = {"areas": ["Hải Châu"], "bedrooms": 2}
    assert numbers(rows(answer(out, dict(base, property_type="house")))[0]) == FB_BASE_NUMBERS
    apt = rows(answer(out, dict(base, property_type="apartment")))[0]
    assert numbers(apt) == {"n": 10, "median": 30_000_000, "p25": 30_000_000, "p75": 30_000_000}
    assert rows(answer(out, dict(base, property_type="villa")))[0]["n"] == 0
    assert rows(answer(out, base))[0]["n"] == 23, "no property type asked = no type filter ('unknown' included)"


def test_property_type_filters_nhatot_by_its_map(src, out):
    """M10: 'nha o' = house, subtype Biệt thự = villa, no room/commercial in this store -> n=0."""
    src.nt.clear()
    for i, price in enumerate(NT_BASE):
        src.nt_row(price, k=i, ptype="nha o", subtype="Nhà mặt phố, mặt tiền")
        src.nt_row(price + 10 * TR, k=i, ptype="nha o", subtype="Nhà biệt thự")
    build(src, out)
    base = {"areas": ["Hải Châu"], "bedrooms": 2}
    house = rows(answer(out, dict(base, property_type="house")))[1]
    assert numbers(house) == NT_BASE_NUMBERS
    villa = rows(answer(out, dict(base, property_type="villa")))[1]
    assert numbers(villa) == {"n": 10, "median": 21_500_000, "p25": 19_300_000, "p75": 23_900_000}
    for ptype in ("room", "commercial", "apartment"):
        got = rows(answer(out, dict(base, property_type=ptype)))[1]
        assert got["n"] == 0 and not got["enough"] and no_numbers(got), ptype


def test_budget_counts_listings_at_or_under_the_limit(src, out):
    """M10/Q3: FB prices <= 11 tr: 6 7 8 9.2 10 11 -> 6; Nhà Tốt: 7 8 9 10.2 11 -> 5. Without budget: None."""
    build(src, out)
    fb, nt = rows(answer(out, dict(FIELDS_HC2, budget_max=11_000_000)))
    assert fb["within_budget"] == {"limit": 11_000_000, "n": 6}
    assert nt["within_budget"] == {"limit": 11_000_000, "n": 5}
    fb2, nt2 = rows(answer(out, FIELDS_HC2))
    assert fb2["within_budget"] is None and nt2["within_budget"] is None


# ------------------------------------------------------------------ M11 nothing private
def test_store_and_answer_contain_no_link_phone_image_or_id(src, out):
    """M11: no scraped text, link, phone, image, id or seller in the store file or in the answer."""
    build(src, out)
    res = answer(out, dict(FIELDS_HC2, budget_max=11_000_000))
    blob = pathlib.Path(out).read_bytes().lower() + json.dumps(res, ensure_ascii=False).lower().encode("utf-8")
    ext = src.nt[0]["ext"].encode()
    for banned in (b"facebook.com", b"nhatot.com", b"chotot", FB_PHONE.encode(), b"796646636", b"scontent",
                   b"chu nha", b"full text", b"cho thue can ho", ext, b"fb00001", b"http"):
        assert banned not in blob, banned
    with closing(sqlite3.connect(str(out))) as c:
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        assert tables, "the store has no table"
        for table in tables:
            for col in (r[1].lower() for r in c.execute("PRAGMA table_info(%s)" % table)):
                for bad in ("title", "text", "url", "link", "phone", "image", "photo", "external", "seller",
                            "owner", "contact", "excerpt", "description", "post"):
                    assert bad not in col, "%s.%s looks like scraped content" % (table, col)


# ------------------------------------------------------------------ M12 build once, read a table
def test_build_does_not_write_the_sources_and_basis_matches(src, out):
    """M12: source files byte-identical after the build; basis counts are literal."""
    src.fb(3 * TR, k=1, dup_of="fb00001")           # duplicate
    src.fb(5 * TR, k=31)                            # outside the window
    src.fb(500_000, k=2)                            # price out of band
    src.nt_row(5 * TR, k=31)                        # outside the window
    src.nt_row(500_000, k=2)                        # price out of band
    src.write()
    digest = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()  # noqa: E731
    before = (digest(src.rid_path), digest(src.nt_path))
    basis = need("geo.market_cells", "build_cells")(src.rid_path, src.nt_path, str(out))
    assert (digest(src.rid_path), digest(src.nt_path)) == before, "a source database was written"
    assert basis["facebook"] == {"as_of": FB_ASOF, "rows_read": 13, "rows_used": 10}
    assert basis["nhatot"] == {"as_of": NT_ASOF, "rows_read": 12, "rows_used": 10}
    assert isinstance(basis["built_at"], float) and basis["built_at"] > 0


def test_runtime_reads_only_the_store(src, out):
    """M12: after the build the two source databases are deleted; the answer is the same."""
    build(src, out)
    before = answer(out, FIELDS_HC2)
    pathlib.Path(src.rid_path).unlink()
    pathlib.Path(src.nt_path).unlink()
    after = answer(out, FIELDS_HC2)
    fb, nt = rows(after)
    assert numbers(fb) == FB_BASE_NUMBERS and numbers(nt) == NT_BASE_NUMBERS
    assert after["pairs"] == before["pairs"]


def test_missing_store_is_a_safe_default(tmp_path):
    """M12/R14: no file, or an empty file -> no rows, a reason, no exception."""
    func = need("geo.market_cells", "market_for_request")
    empty = tmp_path / "empty.db"
    empty.write_bytes(b"")
    for path in (tmp_path / "does-not-exist.db", empty):
        res = func(FIELDS_HC2, path=str(path))
        assert res["pairs"] == [] and res["reason"] == "no_data", path


def test_constant_for_the_minimum_is_one_named_value():
    """M4: MIN_N lives in market_cells (the behaviour at 9 and 10 is tested above)."""
    assert need("geo.market_cells", "MIN_N") == 10


# ------------------------------------------------------------------ harness guard
def test_fake_schema_matches_the_real_schema_when_reachable():
    """Harness guard: the fake tables have the real column names (skipped when a real store cannot be opened)."""
    import pytest
    real = {}
    try:
        with closing(sqlite3.connect("file:%s?mode=ro" % REAL_NT, uri=True, timeout=3)) as c:
            for t in ("source_payloads", "normalized_observations", "dedup_clusters"):
                real[t] = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
        with closing(sqlite3.connect("file://%s?mode=ro&immutable=1" % REAL_RID, uri=True, timeout=3)) as c:
            real["listings"] = [r[1] for r in c.execute("PRAGMA table_info(listings)")]
    except sqlite3.Error as exc:
        pytest.skip("real store not reachable: %s" % exc)
    with closing(sqlite3.connect(":memory:")) as c:
        c.execute(RID_DDL)
        for ddl in NT_DDL:
            c.execute(ddl)
        for t, cols in real.items():
            fake = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
            assert fake == cols, t


# ------------------------------------------------------------------ M13 request API and bot sentence
def _api_request(w, monkeypatch, out, fields):
    monkeypatch.setenv("MARKET_CELLS_PATH", str(out))
    rid = w.request_with(fields)
    api_renter = prod("webapp.api_renter")
    body, code = api_renter.get_request(RENTER_TG, rid)
    assert code == 200
    return rid, body


def test_request_api_carries_market_with_hand_numbers(w, monkeypatch, src, out):
    """M13."""
    build(src, out)
    _rid, body = _api_request(w, monkeypatch, out, dict(FIELDS_HC2, budget_max=11_000_000))
    assert "market" in body, "GET /api/renter/request/{id} has no market field"
    fb, nt = rows(body["market"])
    assert numbers(fb) == FB_BASE_NUMBERS and numbers(nt) == NT_BASE_NUMBERS
    assert fb["as_of"] == FB_ASOF and nt["as_of"] == NT_ASOF
    assert fb["within_budget"] == {"limit": 11_000_000, "n": 6}


def test_api_row_has_exactly_the_allowed_keys(w, monkeypatch, src, out):
    """M11/M15: exact key set (no fee/commission/link key), also for a missing row."""
    src.rid.pop()
    build(src, out)
    _rid, body = _api_request(w, monkeypatch, out, FIELDS_HC2)
    assert body["market"]["pairs"], "no market pairs"
    for pair in body["market"]["pairs"]:
        assert set(pair) == {"district", "bedrooms", "rows"}, set(pair)
        for row in pair["rows"]:
            assert set(row) == ALLOWED_KEYS, set(row) ^ ALLOWED_KEYS
    text = json.dumps(body["market"], ensure_ascii=False).lower()
    for banned in ("http", "facebook.com", FB_PHONE, "commission", "fee"):
        assert banned not in text, banned


def test_bot_sentence_and_web_field_are_the_same_function(w, monkeypatch, src, out):
    """M13: the web field equals what the bot function builds from the stored request fields."""
    build(src, out)
    rid, body = _api_request(w, monkeypatch, out, dict(FIELDS_HC2, budget_max=11_000_000))
    stored = w.renter.get_request(rid)["parsed_fields"]
    direct = answer(out, stored)
    text = need("geo.market_cells", "market_text_vi")(direct)
    assert isinstance(text, str) and text
    assert body["market"]["pairs"] == direct["pairs"]
    assert body["market"]["text_vi"] == text == direct["text_vi"]


def test_text_vi_shows_both_dates_and_says_asking_price(src, out):
    """M13: the block shows both sources, both dates, and that Nhà Tốt is an asking price."""
    build(src, out)
    res = answer(out, FIELDS_HC2)
    text = need("geo.market_cells", "market_text_vi")(res)
    assert "15/06/2026" in text and "01/06/2026" in text
    assert "Facebook" in text and "Nhà Tốt" in text
    assert "giá chào" in text.lower()
    assert all(r["text_vi"] and r["text_vi"] in text for p in res["pairs"] for r in p["rows"])
    assert "Hải Châu" in text


# ------------------------------------------------------------------ M14 /s/ unchanged (guard, green today)
def test_share_page_numbers_do_not_change(w, monkeypatch, tmp_path):
    """M14: the share page keeps the numbers of TrueNest's own listings, with or without market cells."""
    from webapp import share
    w.broker(8001, listing=False)
    ids = [w.listing_for_share(8001, p * TR) for p in (8, 9, 10, 11, 12, 13)]
    lst = w.db.get_listing(ids[2])                      # the 10 tr one; the other five are the comparables
    expect = {"median": 11_000_000.0, "p25": 9_000_000.0, "p75": 12_000_000.0, "count": 5,
              "vs_median_pct": -9.1, "label": "Tốt",
              "min": 8_000_000.0, "max": 13_000_000.0, "level": "low"}   # min/max/level added by c808974a
    assert share._facts(lst, 1)["insight"] == expect
    try:                                                # once the cells exist they must not leak into /s/
        folder = tmp_path / "s"
        folder.mkdir()
        store = tmp_path / "cells.db"
        build(base_sources(folder), store)
        monkeypatch.setenv("MARKET_CELLS_PATH", str(store))
    except AssertionError:
        pass
    assert share._facts(lst, 1)["insight"] == expect
