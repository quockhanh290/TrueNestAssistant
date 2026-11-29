"""DEMANDHOOK luật chung L1–L8 — hàm thuần trong tệp mới db/demand_counts.py.

ACCEPTANCE FILE (rule R21): written by the gate (Opus). Do not edit, rename, skip or xfail.
Spec: .coord/demandhook-2026-11-29/spec.md, mục "Luật nghiệp vụ chung".

HỢP ĐỒNG GIAO DIỆN — module ``db.demand_counts`` (tệp ``db/demand_counts.py``):
  load_counts(path=None, now=None) -> dict | None
      path None → os.environ["DEMAND_COUNTS_PATH"] (đọc lúc gọi), mặc định
      "/var/lib/radar-export/demand_counts.json". now: datetime có múi giờ, số epoch, hoặc None
      (= giờ hiện tại). Trả dict JSON đã đọc, hoặc None khi tệp thiếu / sai dạng / schema != 1 /
      generated_at thiếu hoặc cũ hơn 3 giờ (L1). Không ghi log mức WARNING trở lên. Không ghi tệp.
  count_people(window, districts) -> int
      window = counts["windows"]["24h" | "7d"]. districts: danh sách tên quận cũ. Rỗng → people_total.
      Không rỗng → tổng people của các ô có danh sách quận GIAO với districts (L2).
  match_stats(window, listings) -> dict với khoá "matched" (M), "top_listing_id", "top_people" (K)
      listings: list dict dạng db.get_listing (khoá id, status, updated_at, parsed{district,
      bedrooms, price_vnd}). Hàm tự lọc trạng thái "đang cho thuê"
      (db.listing_rules.AVAILABLE_LISTING_STATUSES). Không căn nào khớp → matched 0,
      top_listing_id None, top_people 0 (L3, L4).
  missing_group(window, listings, districts) -> dict | None
      Nhóm "số phòng × khoảng giá" nhiều người nhất trong districts mà không ô nào được căn
      khớp (L5). dict có ít nhất khoá "people". None khi nhóm lớn nhất < 3 người hoặc không có.
  broker_districts(broker_id) -> list[str]
      L6 trên DB: tối đa 2 quận có nhiều căn đang cho thuê nhất; chưa có căn → quận của mã khu
      đã lưu; không có cả hai → [] (toàn thành phố).
  area_phrase(districts) -> str
      L8: 1 quận "có tính <quận>", 2 quận "ở <A> hoặc <B>", rỗng "ở Đà Nẵng".

Hand totals of the 24h window of the fixture (cells c1..c9 in file order):
  c1 [NHS] 1PN b10 3 · c2 [NHS,ST] 1PN b10 2 · c3 [ST] 2PN b15 4 · c4 [HC] 0–1 b6 5 ·
  c5 [] 1PN b10 6 · c6 [NHS] phòng null b10 2 · c7 [NHS] 2–3 ngân sách null 1 ·
  c8 [NHS] studio b6 4 · c9 [ST] 1–2 b25 3 · people_total 46.
"""
import datetime as dt
import json
import logging
import os

import pytest

import db
from db import vntime

from dh_harness import (BotHarness, EXPECTED, HC, NHS, ST, demand_counts, need, sample,
                        write_counts)


def W24():
    return sample()["windows"]["24h"]


def L(lid, district, bedrooms, price, status="submitted", updated_at=1000.0):
    parsed = {}
    if district is not None:
        parsed["district"] = district
    if bedrooms is not None:
        parsed["bedrooms"] = float(bedrooms)
    if price is not None:
        parsed["price_vnd"] = float(price)
    return {"id": lid, "broker_id": 1, "status": status, "updated_at": updated_at,
            "created_at": updated_at, "parsed": parsed}


def one_cell(districts=(NHS,), bed_min=1, bed_max=1, budget=10, people=3):
    return {"people_total": people, "people_with_district": people,
            "cells": [{"districts": list(districts), "bed_min": bed_min, "bed_max": bed_max,
                       "budget_bucket_m": budget, "people": people}]}


# ---------------------------------------------------------------- L1 đọc tệp
def test_l1_fresh_file_is_read(monkeypatch, tmp_path):
    dc = demand_counts()
    load = need(dc, "load_counts")
    now = dt.datetime(2026, 11, 29, 8, 30, tzinfo=vntime.VN_TZ)
    path = write_counts(tmp_path, monkeypatch, now=now, age=dt.timedelta(hours=2, minutes=55))
    got = load(str(path), now=now)
    assert got and got["windows"]["24h"]["people_total"] == 46
    # path from the environment, read at call time
    assert load(now=now)["windows"]["7d"]["people_total"] == 230
    # epoch seconds accepted for now
    assert load(str(path), now=vntime.to_ts(now)) is not None


@pytest.mark.parametrize("case", ["missing", "not_json", "schema_2", "no_generated_at",
                                  "stale", "not_a_dict", "no_windows"])
def test_l1_bad_or_old_file_means_no_counts(monkeypatch, tmp_path, caplog, case):
    dc = demand_counts()
    load = need(dc, "load_counts")
    now = dt.datetime(2026, 11, 29, 8, 30, tzinfo=vntime.VN_TZ)
    path = write_counts(tmp_path, monkeypatch, now=now)
    data = sample()
    data["generated_at"] = (now - dt.timedelta(hours=1)).isoformat()
    if case == "missing":
        path = tmp_path / "nope.json"
    elif case == "not_json":
        path.write_text("{not json", encoding="utf-8")
    elif case == "schema_2":
        data["schema"] = 2
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    elif case == "no_generated_at":
        data.pop("generated_at")
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    elif case == "stale":
        data["generated_at"] = (now - dt.timedelta(hours=3, minutes=5)).isoformat()
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    elif case == "not_a_dict":
        path.write_text("[1, 2, 3]", encoding="utf-8")
    elif case == "no_windows":
        data.pop("windows")
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with caplog.at_level(logging.DEBUG):
        assert load(str(path), now=now) is None, case
    loud = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert not loud, [(r.name, r.getMessage()) for r in loud]


def test_l1_never_writes_the_file(monkeypatch, tmp_path):
    dc = demand_counts()
    load = need(dc, "load_counts")
    now = dt.datetime(2026, 11, 29, 8, 30, tzinfo=vntime.VN_TZ)
    path = write_counts(tmp_path, monkeypatch, now=now)
    before = (path.read_bytes(), os.stat(path).st_mtime_ns, sorted(os.listdir(tmp_path)))
    load(str(path), now=now)
    load(str(path), now=now)
    assert (path.read_bytes(), os.stat(path).st_mtime_ns, sorted(os.listdir(tmp_path))) == before


# ---------------------------------------------------------------- L2 đếm theo khu
def test_l2_two_districts_never_summed():
    dc = demand_counts()
    count = need(dc, "count_people")
    w = W24()
    assert count(w, [NHS]) == EXPECTED["24h"][NHS] == 12        # c1 3 + c2 2 + c6 2 + c7 1 + c8 4
    assert count(w, [ST]) == EXPECTED["24h"][ST] == 9           # c2 2 + c3 4 + c9 3
    # c2 holds people who look in both: counted once → 19, not 12 + 9 = 21
    assert count(w, [NHS, ST]) == EXPECTED["24h"][(NHS, ST)] == 19
    assert count(w, [ST, NHS]) == 19


def test_l2_empty_set_is_the_city_total_and_unknown_district_is_zero():
    dc = demand_counts()
    count = need(dc, "count_people")
    w = W24()
    assert count(w, []) == 46                                   # people_total, not the cell sum 30
    assert count(w, ["Cẩm Lệ"]) == 0
    assert count(w, [HC]) == 5
    w7 = sample()["windows"]["7d"]
    assert count(w7, [NHS]) == 117                              # spec example shape
    assert count(w7, [NHS, ST]) == 50 + 30 + 20 + 17 + 40       # 157, not 117 + 70 = 187


# ---------------------------------------------------------------- L3 hợp căn
def test_l3_matched_people_union_not_sum_per_listing():
    dc = demand_counts()
    stats = need(dc, "match_stats")
    listings = [
        L("a1", NHS, 1, 13_200_000),             # c1 3 + c2 2 = 5
        L("a2", ST, 2, 19_000_000),              # c3 4 (16tr×1,2 = 19,2tr) + c9 3 = 7
        L("a7", ST, 1, 12_000_000),              # c2 2 + c9 3 = 5
        L("a3", NHS, 3, 30_000_000),             # c7 has no budget → nothing
    ]
    got = stats(W24(), listings)
    # union of matched cells c1, c2, c3, c9 = 3 + 2 + 4 + 3 = 12 (per-listing sum would be 17)
    assert got["matched"] == 12, got
    assert got["top_listing_id"] == "a2" and got["top_people"] == 7, got


def test_l3_price_boundary_is_budget_upper_bound_times_1_2():
    dc = demand_counts()
    stats = need(dc, "match_stats")
    w = one_cell(budget=10, people=3)             # budget upper bound 11tr → limit 13 200 000
    assert stats(w, [L("x", NHS, 1, 13_200_000)])["matched"] == 3
    assert stats(w, [L("x", NHS, 1, 13_200_001)])["matched"] == 0


def test_l3_bedrooms_must_be_inside_the_range():
    dc = demand_counts()
    stats = need(dc, "match_stats")
    w = one_cell(bed_min=1, bed_max=2, budget=10, people=4)
    assert stats(w, [L("x", NHS, 1, 9_000_000)])["matched"] == 4
    assert stats(w, [L("x", NHS, 2, 9_000_000)])["matched"] == 4
    assert stats(w, [L("x", NHS, 3, 9_000_000)])["matched"] == 0
    assert stats(w, [L("x", NHS, 0, 9_000_000)])["matched"] == 0
    studio = one_cell(bed_min=0, bed_max=0, budget=6, people=2)
    assert stats(studio, [L("s", NHS, 0, 5_000_000)])["matched"] == 2


def test_l3_district_must_be_in_the_cell():
    dc = demand_counts()
    stats = need(dc, "match_stats")
    w = one_cell(districts=(NHS, ST), people=5)
    assert stats(w, [L("x", ST, 1, 9_000_000)])["matched"] == 5
    assert stats(w, [L("x", HC, 1, 9_000_000)])["matched"] == 0


@pytest.mark.parametrize("cell", [
    {"districts": [], "bed_min": 1, "bed_max": 1, "budget_bucket_m": 10},
    {"districts": [NHS], "bed_min": None, "bed_max": None, "budget_bucket_m": 10},
    {"districts": [NHS], "bed_min": 1, "bed_max": 1, "budget_bucket_m": None},
], ids=["no_district", "no_bedrooms", "no_budget"])
def test_l3_incomplete_cells_never_count(cell):
    dc = demand_counts()
    stats = need(dc, "match_stats")
    w = {"people_total": 9, "people_with_district": 9, "cells": [dict(cell, people=9)]}
    got = stats(w, [L("x", NHS, 1, 5_000_000)])
    assert got["matched"] == 0 and got["top_people"] == 0 and got["top_listing_id"] is None, got


@pytest.mark.parametrize("listing", [
    L("x", None, 1, 5_000_000), L("x", NHS, None, 5_000_000), L("x", NHS, 1, None),
], ids=["no_district", "no_bedrooms", "no_price"])
def test_l3_incomplete_listings_never_match(listing):
    dc = demand_counts()
    stats = need(dc, "match_stats")
    assert stats(one_cell(people=3), [listing])["matched"] == 0


@pytest.mark.parametrize("status", ["draft", "pending_info", "rented", "deleted",
                                    "negotiating", "deposited", "expired"])
def test_l3_only_listings_open_for_rent_match(status):
    dc = demand_counts()
    stats = need(dc, "match_stats")
    assert stats(one_cell(people=3), [L("x", NHS, 1, 9_000_000, status=status)])["matched"] == 0
    assert stats(one_cell(people=3), [L("x", NHS, 1, 9_000_000, status="submitted")])["matched"] == 3


# ---------------------------------------------------------------- L4 căn hợp nhiều nhất
def test_l4_tie_goes_to_the_more_recently_updated_listing():
    dc = demand_counts()
    stats = need(dc, "match_stats")
    w = one_cell(people=3)
    older, newer = L("old", NHS, 1, 9_000_000, updated_at=1000.0), L("new", NHS, 1, 9_000_000, updated_at=2000.0)
    for order in ([older, newer], [newer, older]):
        got = stats(w, order)
        assert got["top_listing_id"] == "new" and got["top_people"] == 3 and got["matched"] == 3, got


# ---------------------------------------------------------------- L5 người tìm mà kho chưa có
def test_l5_biggest_unmatched_group_in_the_broker_districts():
    dc = demand_counts()
    gap = need(dc, "missing_group")
    listings = [L("a1", NHS, 1, 13_200_000), L("a2", ST, 2, 19_000_000), L("a7", ST, 1, 12_000_000),
                L("r", NHS, 0, 5_000_000, status="rented")]   # rented studio does not fill the gap
    got = gap(W24(), listings, [NHS, ST])
    # unmatched groups with complete fields in NHS/ST: only c8 (studio, under 7tr) = 4 people.
    # c4 (Hải Châu, 5 people) is bigger but outside the broker's districts.
    assert got is not None and got["people"] == 4, got


def test_l5_under_three_people_prints_nothing():
    dc = demand_counts()
    gap = need(dc, "missing_group")
    data = sample()["windows"]["24h"]
    data["cells"][7]["people"] = 2                             # c8 studio group → 2 people
    listings = [L("a1", NHS, 1, 13_200_000), L("a2", ST, 2, 19_000_000), L("a7", ST, 1, 12_000_000)]
    assert gap(data, listings, [NHS, ST]) is None


# ---------------------------------------------------------------- L6 khu của MG (DB)
def _db_listing(broker, district, bedrooms, price, status):
    parsed = {"bedrooms": bedrooms, "price_vnd": price}
    if district:
        parsed["district"] = district
    created = db.create_listing(broker, raw_text="Cho thuê căn hộ test", parsed=parsed,
                                status="submitted" if status != "draft" else "draft")
    lid = created if isinstance(created, str) else created[0]
    if status not in ("submitted", "draft"):
        db.set_listing_status(lid, status)
    return lid


def test_l6_top_two_districts_by_listings_open_for_rent(monkeypatch, tmp_path):
    dc = demand_counts()
    bd = need(dc, "broker_districts")
    BotHarness(monkeypatch, tmp_path)
    b = 8701
    db.get_or_create_broker(b, "b", "B")
    for args in ((NHS, 1, 9e6, "submitted"), (NHS, 2, 9e6, "submitted"), (NHS, 3, 9e6, "submitted"),
                 (ST, 1, 9e6, "submitted"), (ST, 2, 9e6, "submitted"),
                 ("Thanh Khê", 1, 9e6, "submitted"),
                 (HC, 1, 9e6, "draft"), (HC, 1, 9e6, "rented"), (HC, 1, 9e6, "deleted"),
                 (HC, 2, 9e6, "rented")):
        _db_listing(b, *args)
    # open for rent: NHS 3, ST 2, Thanh Khê 1; Hải Châu has 4 rows but none open for rent
    assert sorted(bd(b)) == sorted([NHS, ST]), bd(b)


def test_l6_no_listing_no_area_code_is_the_city(monkeypatch, tmp_path):
    dc = demand_counts()
    bd = need(dc, "broker_districts")
    BotHarness(monkeypatch, tmp_path)
    db.get_or_create_broker(8702, "b", "B")
    assert list(bd(8702)) == []


# ---------------------------------------------------------------- L8 câu chữ
def test_l8_area_phrase():
    dc = demand_counts()
    phrase = need(dc, "area_phrase")
    assert phrase([NHS]) == "có tính " + NHS
    two = phrase([NHS, ST])
    assert two in ("ở %s hoặc %s" % (NHS, ST), "ở %s hoặc %s" % (ST, NHS)), two
    assert phrase([]) == "ở Đà Nẵng"
    for p in (phrase([NHS]), two, phrase([])):
        assert "facebook" not in p.lower() and "radar" not in p.lower()
