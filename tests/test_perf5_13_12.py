"""PERF5 13/12: five slow places that recompute heavy work on every open.

Mỗi mục: kết quả y hệt cũ, đệm tính lại khi dữ liệu đổi, đệm có giới hạn, đếm số lần gọi hàm nặng.
(1) danh sách căn: điểm đầy đủ tin nhớ theo nội dung, chỉ dựng thẻ cho trang trả về.
"""
import _layout  # noqa: F401
import copy
import datetime
import os
import tempfile

import pytest

import db
from core import config, schema
from db import listing_rules, vntime

B = 940001


def _make_db(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_perf5_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "perf5.db"))
    db.init_db()
    db.get_or_create_broker(B, "perf5", "Perf Five")


def _row(**parsed):
    base = {"bedrooms": 2, "price_vnd": 9_000_000, "district": "Hải Châu", "property_type": "apartment",
            "street": "Lê Duẩn", "house_number": "12", "description": "x" * 60,
            "amenities": ["wifi", "pool"], "highlights": ["gần biển", "view sông", "2 phòng ngủ"]}
    base.update(parsed)
    return {"id": "L1", "status": "submitted", "parsed": base, "photos": []}


# ------------------------------------------------------------------ (1) điểm đầy đủ tin
def test_quality_same_as_uncached():
    rows = [_row(), _row(bedrooms=None), _row(highlights=["a", "b"], amenities=[]),
            _row(available_from="2999-01-01"), _row(property_type="house", land_area_m2=80),
            {"id": "L2", "status": "rented", "parsed": {}, "photos": []}]
    for r in rows:
        p = dict(r["parsed"]); p.setdefault("status", r.get("status"))
        want = schema.quality_score(p, listing_rules.listing_photo_count(r))
        assert listing_rules.listing_quality(r) == want[0]
        assert listing_rules.listing_quality(r) == want[0]          # second call = from cache
        assert listing_rules.listing_quality_missing(r) == want[1]


def test_quality_computed_once_and_recomputed_when_data_changes(monkeypatch):
    listing_rules._QUALITY_CACHE.clear()
    calls = []
    real = schema.quality_score
    monkeypatch.setattr(schema, "quality_score", lambda *a, **k: calls.append(1) or real(*a, **k))
    r = _row()
    s1 = listing_rules.listing_quality(r)
    listing_rules.listing_quality(r); listing_rules.listing_quality_missing(r); listing_rules.listing_quality(copy.deepcopy(r))
    assert len(calls) == 1                                            # 4 reads, one computation
    r2 = _row(description="")                                         # edit -> new content -> recomputed
    s2 = listing_rules.listing_quality(r2)
    assert len(calls) == 2 and s2 < s1
    r3 = copy.deepcopy(r); r3["status"] = "rented"                    # status is part of the key
    listing_rules.listing_quality(r3)
    assert len(calls) == 3
    r4 = copy.deepcopy(r); r4["parsed"]["amenities"] = []             # list content too
    assert listing_rules.listing_quality(r4) <= s1 and len(calls) == 4


def test_quality_recomputed_on_a_new_vietnam_day(monkeypatch):
    """available_from is judged against today in Vietnam: tomorrow's score must not come from today's cache."""
    listing_rules._QUALITY_CACHE.clear()
    d = vntime.today()
    r = _row(available_from=(d + datetime.timedelta(days=1)).isoformat())
    before = listing_rules.listing_quality(r)
    monkeypatch.setattr(vntime, "today", lambda: d + datetime.timedelta(days=2))
    p = dict(r["parsed"]); p.setdefault("status", r["status"])
    assert listing_rules.listing_quality(r) == schema.quality_score(p, 0)[0]
    assert isinstance(before, (int, float))


def test_quality_cache_bounded(monkeypatch):
    listing_rules._QUALITY_CACHE.clear()
    monkeypatch.setattr(listing_rules, "_QUALITY_CACHE_MAX", 20)
    for i in range(80):
        listing_rules.listing_quality(_row(price_vnd=5_000_000 + i))
    assert len(listing_rules._QUALITY_CACHE) <= 20


def test_quality_missing_list_is_a_copy():
    r = _row(description="")
    a = listing_rules.listing_quality_missing(r)
    a.append("junk")
    assert "junk" not in listing_rules.listing_quality_missing(r)


# ------------------------------------------------------------------ (1b) danh sách: chỉ dựng thẻ của trang
def test_listings_page_builds_only_the_returned_cards(monkeypatch):
    from webapp import api
    _make_db(monkeypatch)
    for i in range(30):
        db.create_listing(B, raw_text="Cho thuê căn %d" % i, status="submitted", lenient=True,
                          parsed={"bedrooms": 1 + i % 3, "price_vnd": 8_000_000 + i * 100_000})
    built = []
    real = api.listing_summary
    monkeypatch.setattr(api, "listing_summary", lambda row, **k: built.append(row["id"]) or real(row, **k))
    body, code = api.get_listings(B, limit=10, offset=10)
    assert code == 200 and body["total"] == 30 and len(body["items"]) == 10
    assert len(built) == 10 and set(built) == {i["id"] for i in body["items"]}
    built.clear()
    body, _ = api.get_listings(B, limit=50, offset=0, bedrooms="2")
    assert body["total"] == len(body["items"]) == 10 and len(built) == 10
