"""GEOLITE item 6 (Khanh 10/11, round 0b): the street tables built by scripts/build_street_district.py lost every
"đ" of a street name ("Đặng Huy Tá" -> key "ang huy ta", "Trần Hưng Đạo" -> "tran hung ao"), because the source column
address_norm of nhatot-evidence.db already drops it (measured: 'ang huy ta phuong thanh khe tay ... a nang').
Rebuild data/street_district_counts.json (and the two sibling tables of the same script) with the street key taken
from normalized_json.address folded with đ -> d. Spec section 6.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here, nor lost_d_keys.json.
"Lost-đ key" (definition): a key listed in lost_d_keys.json, i.e. a key of the table on main ca4141a whose
rebuilt key differs only by restoring "d" at the start of one or more words (271 keys, 1769 listings).
These tests read the committed data files only; they never open the source databases.
"""
import json
from pathlib import Path

import pytest

from geo import locations

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
FIX = json.loads((Path(__file__).with_name("lost_d_keys.json")).read_text(encoding="utf-8"))
LOST = FIX["keys"]


def _table(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_gl6_no_lost_d_key_left_in_counts():
    # blocks: building the key from address_norm (scripts/build_street_district.py:129, _nhatot_street_key).
    counts = _table("street_district_counts.json")
    left = sorted(k for k in LOST if k in counts)
    assert left == [], (len(left), left[:20])


@pytest.mark.parametrize("name", ["street_district_learned.json", "street_ward_learned.json"])
def test_gl6_no_lost_d_key_left_in_sibling_tables(name):
    # blocks: rebuilding only the counts table; the same script writes these two from the same key.
    table = _table(name)
    left = sorted(k for k in LOST if k in table)
    assert left == [], (name, len(left), left[:20])


def test_gl6_every_listing_of_a_lost_key_is_kept_under_its_fixed_key():
    # blocks: dropping rows while re-keying. Per district the fixed key holds at least the old count.
    counts = _table("street_district_counts.json")
    short = []
    for old, row in LOST.items():
        new = counts.get(row["fixed"]) or {}
        for district, n in row["counts"].items():
            if new.get(district, 0) < n:
                short.append((old, row["fixed"], district, n, new.get(district, 0)))
    assert short == [], (len(short), short[:20])


def test_gl6_total_listings_not_lower():
    # Khanh 10/11: no listing lost by the rebuild. Measured on the prototype: 8045 -> 8053
    # (+9 "Đầm Phương" rows that had no key, -1 row whose old key was a whole address); see spec 6.
    counts = _table("street_district_counts.json")
    total = sum(v for row in counts.values() for v in row.values() if isinstance(v, int))
    assert total >= FIX["total_rows_before"], (total, FIX["total_rows_before"])


def test_gl6_dang_huy_ta_reads_its_district():
    # blocks: the lookup still missing the street. Source rows say Phường Thanh Khê Tây, Quận Thanh Khê.
    counts, _conflicts, _wards = locations._street_evidence()
    key = locations._strip_road_prefix(locations._norm("Đường Đặng Huy Tá"))
    assert key == "dang huy ta"
    assert (counts.get(key) or {}).get("Thanh Khê", 0) >= 1, counts.get(key)


def test_gl6_tran_hung_dao_is_one_key():
    # edge: a "đ" inside the name, not only at the start (167 listings on main under "tran hung ao").
    counts = _table("street_district_counts.json")
    assert "tran hung ao" not in counts
    assert sum((counts.get("tran hung dao") or {}).values()) >= 167, counts.get("tran hung dao")


def test_gl6_streets_without_d_unchanged():
    # must-stay (green on main): a street with no "đ" keeps its row (Nguyễn Tất Thành, Ngô Quyền).
    counts = _table("street_district_counts.json")
    assert counts.get("nguyen tat thanh") == {"Hải Châu": 23, "Liên Chiểu": 5, "Thanh Khê": 29}
    assert counts.get("ngo quyen") == {"Ngũ Hành Sơn": 3, "Sơn Trà": 91}
