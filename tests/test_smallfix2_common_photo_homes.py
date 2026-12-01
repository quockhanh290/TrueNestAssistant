"""SMALLFIX2 (Khanh): the "photo on >= 3 other homes is not evidence" count (DUPFIX L3, COMMON_HOMES = 3) counts
DISTINCT real homes: drafts, rows marked duplicate_of and reposts of one home do not add up.

Run: python -m pytest tests/test_smallfix2_common_photo_homes.py -q --timeout=120
"""
import pytest

import db
from core import config
from db import same_home

UID = 5001
RAW = "Cho thuê căn 2PN Monarchy Sơn Trà {p}tr/tháng full nội thất LH 0905123456 {n}"
H = [("a1b2c3d4e5f60718", "0f1e2d3c4b5a6978"), ("1111222233334444", "5555666677778888")]


@pytest.fixture
def world(tmp_path, monkeypatch):
    path = str(tmp_path / "sf2dup.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "b", "B")
    return path


def home(bedrooms=2, price=12_000_000, raw=None, status="submitted", building="Monarchy", hashes=H):
    parsed = {"price_vnd": price, "bedrooms": bedrooms, "district": "Sơn Trà", "building_name": building}
    row = db.create_listing(UID, status=status, parsed=parsed,
                            raw_text=raw or RAW.format(p=price // 1_000_000, n=bedrooms),
                            photo_file_ids=["f1", "f2"])
    lid = row["id"] if isinstance(row, dict) else row
    for i, (d, p) in enumerate(hashes):
        db.add_photo_hash(lid, f"u{lid}{i}", d, p)
    return lid


def incoming(price=11_500_000, bedrooms=2, raw=None):
    parsed = {"price_vnd": price, "bedrooms": bedrooms, "district": "Sơn Trà", "building_name": "Monarchy"}
    return db.find_duplicate_listing(
        UID, parsed=parsed, raw_text=raw or (RAW.format(p=11.5, n=bedrooms) + " them mot cau"),
        photo_hashes=list(H))


def test_a_home_reposted_five_times_is_still_caught_by_photo(world):
    first = home()
    for k in range(4):                                   # 4 reposts of the same home, price/text changed
        home(price=12_000_000 - 100_000 * (k + 1), raw=RAW.format(p=11.9 - k / 10, n="rep%d" % k))
    found = incoming()
    assert found is not None and found["match_by"] == "photo", found     # old code: None (5 rows = "common")
    assert found["id"] in {r["id"] for r in db.list_broker_listings(UID, limit=20)}
    assert first


def test_b_same_photos_on_three_different_homes_is_not_evidence(world):
    for bedrooms, building in ((1, "Alpha"), (3, "Beta"), (4, "Gamma")):
        home(bedrooms=bedrooms, building=building, price=9_000_000 + bedrooms * 1_000_000)
    home(bedrooms=2)                                     # the 4th row shares the photos too
    assert incoming() is None


def test_c_drafts_and_duplicate_copies_do_not_count(world):
    old = home()
    for bedrooms, building in ((1, "Alpha"), (3, "Beta"), (4, "Gamma")):
        home(bedrooms=bedrooms, building=building, status="draft")      # 3 drafts: not real homes
    copy = home(bedrooms=5, building="Delta")
    db.update_listing(copy, duplicate_of=old)                           # already marked as a duplicate
    found = incoming()
    assert found is not None and found["match_by"] == "photo" and found["id"] == old, found


def test_default_counter_is_unchanged_without_a_same_home_function():
    code = "a1b2c3d4e5f60718"
    v = int(code, 16)
    flat = [("a", v), ("b", v), ("c", v)]
    assert same_home.is_common_same_broker(code, "z", flat) is True    # old behaviour kept
    assert same_home.is_common_same_broker(
        code, "z", flat, same_home=lambda x, y: True) is False          # all rows = one home
