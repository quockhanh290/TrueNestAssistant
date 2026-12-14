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
    """availability() reads today in Vietnam; the score today does not flip with the date, but the cache must not
    carry an answer across midnight in case a rule ever does."""
    listing_rules._QUALITY_CACHE.clear()
    d = vntime.today()
    calls = []
    real = schema.quality_score
    monkeypatch.setattr(schema, "quality_score", lambda *a, **k: calls.append(1) or real(*a, **k))
    r = _row(available_from=(d + datetime.timedelta(days=1)).isoformat())
    listing_rules.listing_quality(r); listing_rules.listing_quality(r)
    assert len(calls) == 1
    monkeypatch.setattr(vntime, "today", lambda: d + datetime.timedelta(days=2))
    p = dict(r["parsed"]); p.setdefault("status", r["status"])
    assert listing_rules.listing_quality(r) == real(p, 0)[0]
    assert len(calls) == 2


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


# ------------------------------------------------------------------ (2) Hôm nay
def test_area_levels_same_as_uncached_and_caller_dict_is_private():
    from geo import locations
    pairs = [("Hải Châu", None), ("hai chau", "Hòa Cường"), ("Quận Sơn Trà, Đà Nẵng", None), (None, "Phước Mỹ"),
             ("Hòa Vang", "Hòa Sơn"), ("Không có", "Không có"), (None, None), ("", "")]
    for d, w in pairs:
        want = locations._levels_from_names(d, w)
        assert locations.area_levels(d, w) == want
        got = locations.area_levels(d, w)               # from cache
        assert got == want
        got["district"] = "MUTATED"                       # a caller changing its copy must not poison the cache
        assert locations.area_levels(d, w) == want


def test_area_levels_computed_once_per_pair_and_dropped_on_reload(monkeypatch):
    from geo import locations
    locations._AREA_LEVELS_CACHE.clear()
    calls = []
    real = locations._levels_from_names
    monkeypatch.setattr(locations, "_levels_from_names", lambda *a, **k: calls.append(a) or real(*a, **k))
    for _ in range(5):
        locations.area_levels("Hải Châu", "Hòa Cường")
    assert len(calls) == 1
    locations.reload()                                    # a new catalog object -> entries of the old one are gone
    locations.area_levels("Hải Châu", "Hòa Cường")
    assert len(calls) == 2


def test_area_levels_cache_bounded(monkeypatch):
    from geo import locations
    locations._AREA_LEVELS_CACHE.clear()
    monkeypatch.setattr(locations, "_AREA_LEVELS_CACHE_MAX", 15)
    for i in range(60):
        locations.area_levels("Hải Châu", "Phường %d" % i)
    assert len(locations._AREA_LEVELS_CACHE) <= 15


def test_areas_match_unchanged():
    from geo import locations
    assert locations.areas_match({"district": "Hải Châu"}, {"district": "Hải Châu"}) is True
    assert locations.areas_match({"district": "Sơn Trà"}, {"district": "Hải Châu"}) is False
    assert locations.areas_match({"district": "Sơn Trà"}, {}) is True


def _today_fixture(monkeypatch):
    _make_db(monkeypatch)
    for i in range(12):
        db.create_listing(B, raw_text="Cho thuê căn %d" % i, status="submitted", lenient=True,
                          parsed={"bedrooms": 1 + i % 3, "price_vnd": 8_000_000 + i * 300_000,
                                  "district": ("Hải Châu", "Sơn Trà")[i % 2]})
    cids = []
    for i, (d, lo, hi) in enumerate([("Hải Châu", 6e6, 12e6), ("Sơn Trà", 5e6, 15e6), (None, 7e6, 9e6)]):
        res = db.create_client(B, name="K%d" % i, requirements={"district": d, "budget_min": lo, "budget_max": hi}
                               if d else {"budget_min": lo, "budget_max": hi})
        cids.append(res[0] if isinstance(res, tuple) else res)
    import sqlite3
    with sqlite3.connect(config.DB_PATH) as conn:
        conn.execute("UPDATE clients SET last_contact_at = ? WHERE broker_id = ?", (1.0, B))


def test_today_counts_each_client_once_per_request(monkeypatch):
    from webapp import api
    from db import matching
    _today_fixture(monkeypatch)
    calls = []
    real = matching.client_match_count
    monkeypatch.setattr(matching, "client_match_count", lambda b, c, **k: calls.append(c["id"]) or real(b, c, **k))
    body = api.get_today(B)
    body = body[0] if isinstance(body, tuple) else body
    ids = [c["id"] for c in (body.get("followups") or []) + (body.get("open_clients") or [])]
    assert ids and len(calls) == len(set(calls)) == len(set(ids))      # a client in both lists is counted once
    assert all(isinstance(c["match_count"], int) for c in (body.get("followups") or []) + (body.get("open_clients") or []))


def test_today_reads_published_homes_once_for_both_builds(monkeypatch):
    from webapp import api
    import db.today as T
    _today_fixture(monkeypatch)
    calls = []
    real = T._incomplete_listings_for
    monkeypatch.setattr(T, "_incomplete_listings_for", lambda b: calls.append(b) or real(b))
    api.get_today(B)
    assert len(calls) == 1                                # was 2 (capped list + full hub list)
    api.get_today(B)
    assert len(calls) == 2                                # nothing leaks to the next request


def test_incomplete_memo_follows_edits_between_requests(monkeypatch):
    import db.today as T
    _today_fixture(monkeypatch)
    before = [row["id"] for row, _m in T.incomplete_listings_for(B)]
    with T.request_memo():
        a = T.incomplete_listings_for(B)
        a.append("junk")
        assert "junk" not in T.incomplete_listings_for(B)     # each caller owns its copy
    row = db.list_broker_listings(B, limit=1)[0]
    db.update_listing(row["id"], status="deleted")
    after = [r["id"] for r, _m in T.incomplete_listings_for(B)]
    assert row["id"] not in after and len(after) <= len(before)


def test_get_today_result_independent_of_memo(monkeypatch):
    """The body a request returns is the body of the same code run with no memo at all."""
    from webapp import api
    import db.today as T
    _today_fixture(monkeypatch)
    plain = api._get_today(B)
    memo = api.get_today(B)
    strip = lambda x: __import__("json").dumps(x, sort_keys=True, default=str)
    assert strip(plain) == strip(memo)


def test_decode_cache_same_rows_and_bounded(monkeypatch):
    import sqlite3
    from db import listings as L
    _today_fixture(monkeypatch)
    conn = sqlite3.connect(config.DB_PATH); conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM tg_listings WHERE broker_id = ?", (B,)).fetchall()
    L._DECODE_CACHE.clear()
    first = [L._listing_dict(r) for r in rows]
    again = [L._listing_dict(r) for r in rows]
    assert first == again == [L._decode_listing_row(r) for r in rows]
    again[0]["parsed"]["bedrooms"] = 99                  # private copy
    assert L._listing_dict(rows[0])["parsed"].get("bedrooms") != 99
    monkeypatch.setattr(L, "_DECODE_CACHE_MAX", 5)
    L._DECODE_CACHE.clear()
    for r in rows:
        L._listing_dict(r)
    assert len(L._DECODE_CACHE) <= 5


def test_decode_cache_follows_edits(monkeypatch):
    from db import listings as L
    _today_fixture(monkeypatch)
    row0 = db.list_broker_listings(B, limit=1)[0]
    assert L._listing_dict(_raw(row0["id"]))["parsed"].get("price_vnd") == row0["parsed"].get("price_vnd")
    db.update_listing(row0["id"], parsed={**row0["parsed"], "price_vnd": 1_234_567})
    assert db.get_listing(row0["id"])["parsed"]["price_vnd"] == 1_234_567


def _raw(lid):
    import sqlite3
    conn = sqlite3.connect(config.DB_PATH); conn.row_factory = sqlite3.Row
    return conn.execute("SELECT * FROM tg_listings WHERE id = ?", (lid,)).fetchone()


def test_fold_unchanged():
    from db import matching
    assert matching._fold("Đà Nẵng ") == "da nang" and matching._fold(None) == "" and matching._fold(12) == "12"


# ------------------------------------------------------------------ (3) kiểm trùng: giải mã mỗi căn một lần
TEXT3 = ("Cho thuê căn hộ 2PN tại Monarchy, view sông Hàn, full nội thất, giá 12 triệu/tháng. "
         "Địa chỉ 38 An Thượng 4, Ngũ Hành Sơn, Đà Nẵng. LH 0905 000 000")


def _dup_fixture(monkeypatch, n=8):
    _make_db(monkeypatch)
    ids = []
    for i in range(n):
        res = db.create_listing(B, raw_text=TEXT3.replace("38", str(40 + i)), status="submitted", lenient=True,
                                parsed={"bedrooms": 2 + (i % 3), "price_vnd": 12_000_000 + i * 700_000,
                                        "building_name": "Monarchy" if i % 2 == 0 else "Fpt City"})
        ids.append(res[0] if isinstance(res, tuple) else res)
    twin = db.create_listing(B, raw_text=TEXT3.replace("38", "40"), status="draft", lenient=True,
                             parsed={"bedrooms": 2, "price_vnd": 12_000_000, "building_name": "Monarchy"})
    return ids, (twin[0] if isinstance(twin, tuple) else twin)


def _digest(found):
    return None if not found else [found.get("id"), found.get("match_by"),
                                   [c.get("id") for c in found.get("candidates") or []]]


def test_dup_check_result_matches_the_old_two_query_rule(monkeypatch):
    """Reference = the pre-PERF5 context rebuilt here: two SELECTs, every row decoded twice."""
    import sqlite3
    from db import listings as L
    ids, twin = _dup_fixture(monkeypatch)
    conn = sqlite3.connect(config.DB_PATH); conn.row_factory = sqlite3.Row
    for lid in ids + [twin]:
        row = db.get_listing(lid)
        got = db.find_duplicate_listing(B, parsed=row["parsed"], raw_text=row["raw_text"], exclude_id=lid)
        old_rows = conn.execute("SELECT * FROM tg_listings WHERE broker_id = ? AND status != 'deleted'"
                                " AND (duplicate_of IS NULL OR duplicate_of = '') ORDER BY created_at DESC",
                                (B,)).fetchall()
        ref_ids = [r["id"] for r in old_rows if r["id"] != lid]
        # the candidate list the context builds must be exactly the old query's rows, in the old order
        ctx = L._DupContext(B, photo_hashes=(), exclude_id=lid)
        assert [c["id"] for c in ctx.candidates] == ref_ids
        again = db.find_duplicate_listing(B, parsed=row["parsed"], raw_text=row["raw_text"], exclude_id=lid)
        assert _digest(got) == _digest(again)
    twin_row = db.get_listing(twin)
    hit = db.find_duplicate_listing(B, parsed=twin_row["parsed"], raw_text=twin_row["raw_text"], exclude_id=twin)
    assert hit and hit["id"] == ids[0]            # the draft duplicates the first published home


def test_dup_check_decodes_each_home_once_and_reads_once(monkeypatch):
    from db import listings as L
    ids, twin = _dup_fixture(monkeypatch)
    row = db.get_listing(twin)
    n_homes = len(ids) + 1
    seen = []
    real = L._listing_dict
    monkeypatch.setattr(L, "_listing_dict", lambda r: seen.append(r["id"]) or real(r))
    reads = []
    real_connect = L.connect
    def counting(path=None):
        conn = real_connect(path)
        conn.set_trace_callback(lambda s: reads.append(1) if "FROM tg_listings WHERE broker_id" in s and "SELECT" in s else None)
        return conn
    monkeypatch.setattr(L, "connect", counting)
    db.find_duplicate_listing(B, parsed=row["parsed"], raw_text=row["raw_text"], exclude_id=twin)
    assert len(seen) == n_homes and len(set(seen)) == n_homes        # was 2 * n_homes
    assert len(reads) == 1                                           # was 2 SELECT * of the whole list


def test_dup_candidates_skip_marked_duplicates_and_deleted(monkeypatch):
    from db import listings as L
    ids, twin = _dup_fixture(monkeypatch, n=4)
    db.update_listing(ids[1], status="deleted")
    import sqlite3
    with sqlite3.connect(config.DB_PATH) as conn:
        conn.execute("UPDATE tg_listings SET duplicate_of = ? WHERE id = ?", (ids[0], ids[2]))
    ctx = L._DupContext(B, photo_hashes=(), exclude_id=None, skip_statuses=("draft",))
    got = {c["id"] for c in ctx.candidates}
    assert got == {ids[0], ids[3]}
    assert ids[1] not in ctx._rows_by_id and ids[2] in ctx._rows_by_id   # photo-code table keeps marked duplicates


# ------------------------------------------------------------------ (4) chi tiết căn: điểm bản đồ
def test_entry_keys_same_as_uncached_and_recomputed_on_edit(monkeypatch):
    from geo import map_geo, locations
    entry = {"name": "Chung cư Monarchy", "aliases": ["Monarchy Plaza", ""], "lat": 16.0, "lon": 108.2}
    street = {"name": "Đường Lê Duẩn", "aliases": ["Le Duan"], "lat": 16.07, "lon": 108.21}
    want_plain = {locations._norm(v) for v in ["Chung cư Monarchy", "Monarchy Plaza", ""] if locations._norm(v)}
    want_street = {map_geo._street_key(v) for v in ["Đường Lê Duẩn", "Le Duan"] if map_geo._street_key(v)}
    assert map_geo._entry_keys(entry) == want_plain and map_geo._entry_keys(entry) == want_plain
    assert map_geo._entry_keys(street, street=True) == want_street
    entry["aliases"].append("Monarchy Tower")                       # edited in place -> not served from the cache
    assert locations._norm("Monarchy Tower") in map_geo._entry_keys(entry)
    entry["name"] = "Chung cư Khác"
    assert locations._norm("Chung cư Khác") in map_geo._entry_keys(entry)
    assert locations._norm("Chung cư Monarchy") not in map_geo._entry_keys(entry)


def test_entry_keys_folded_once_per_entry(monkeypatch):
    from geo import map_geo, locations
    entries = [{"name": "Tòa %d" % i, "aliases": ["Alias %d" % i]} for i in range(30)]
    calls = []
    real = locations._norm
    monkeypatch.setattr(locations, "_norm", lambda v: calls.append(v) or real(v))
    for _ in range(4):
        for e in entries:
            map_geo._entry_keys(e)
    assert len(calls) == 4 * 30                       # name + alias, each folded twice by the set expression, first pass only (was 4 passes)


def test_entry_keys_cache_bounded(monkeypatch):
    from geo import map_geo
    monkeypatch.setattr(map_geo, "_KEYS_CACHE_MAX", 25)
    map_geo._KEYS_CACHE.clear()
    for i in range(100):
        map_geo._entry_keys({"name": "Tòa số %d" % i})
    assert len(map_geo._KEYS_CACHE) <= 25


MAP_CASES = [
    {"building_name": "Monarchy", "district": "Sơn Trà"},
    {"street": "Lê Duẩn", "district": "Hải Châu", "ward": "Hải Châu"},
    {"street": "An Thượng 4", "district": "Ngũ Hành Sơn"},
    {"street": "Nguyễn Văn Linh"},
    {"ward": "Mỹ An", "district": "Ngũ Hành Sơn"},
    {"district": "Hải Châu", "guessed_fields": ["district"]},
    {"street": "Đường không có thật", "ward": "Phước Mỹ"},
    {},
]


def test_resolve_map_target_same_as_uncached():
    from geo import map_geo
    map_geo._TARGET_CACHE.clear()
    for parsed in MAP_CASES:
        want = map_geo._resolve_map_target(parsed, catalog=map_geo.load_catalog())
        assert map_geo.resolve_map_target(parsed) == want
        assert map_geo.resolve_map_target(parsed) == want            # from cache
        assert map_geo.resolve_map_target(parsed, catalog=map_geo.load_catalog()) == want
        got = map_geo.resolve_map_target(parsed)
        if got:
            got["lat"] = -1                                           # caller edits its copy
            assert map_geo.resolve_map_target(parsed) == want


def test_resolve_map_target_resolved_once_per_distinct_input_and_bounded(monkeypatch):
    from geo import map_geo
    map_geo._TARGET_CACHE.clear()
    calls = []
    real = map_geo._resolve_map_target
    monkeypatch.setattr(map_geo, "_resolve_map_target", lambda *a, **k: calls.append(1) or real(*a, **k))
    for _ in range(5):
        map_geo.resolve_map_target({"street": "Lê Duẩn", "district": "Hải Châu"})
    assert len(calls) == 1
    map_geo.resolve_map_target({"street": "Lê Duẩn", "district": "Sơn Trà"})    # another district -> a fresh answer
    assert len(calls) == 2
    monkeypatch.setattr(map_geo, "_TARGET_CACHE_MAX", 10)
    for i in range(40):
        map_geo.resolve_map_target({"street": "Phố %d" % i})
    assert len(map_geo._TARGET_CACHE) <= 10


def test_resolve_map_target_does_not_remember_caller_catalogs():
    from geo import map_geo
    map_geo._TARGET_CACHE.clear()
    cat = {"admin_units": [], "streets": [{"name": "Phố Thử", "lat": 16.0, "lon": 108.0, "osm_ids": [1]}],
           "projects_buildings": [], "ward_districts": {}, "street_spread": {}}
    first = map_geo.resolve_map_target({"street": "Phố Thử"}, catalog=cat)
    cat["streets"][0]["lat"] = 16.5                                   # fixture edited in place
    second = map_geo.resolve_map_target({"street": "Phố Thử"}, catalog=cat)
    assert first and second and first != second and not map_geo._TARGET_CACHE


def test_listing_detail_resolves_the_map_point_once(monkeypatch):
    from geo import map_geo
    from webapp import api
    _make_db(monkeypatch)
    res = db.create_listing(B, raw_text="Cho thuê nhà", status="submitted", lenient=True,
                            parsed={"bedrooms": 2, "price_vnd": 9_000_000, "street": "Lê Duẩn",
                                    "district": "Hải Châu", "property_type": "house"})
    lid = res[0] if isinstance(res, tuple) else res
    map_geo._TARGET_CACHE.clear()
    calls = []
    real = map_geo._resolve_map_target
    monkeypatch.setattr(map_geo, "_resolve_map_target", lambda *a, **k: calls.append(1) or real(*a, **k))
    body, code = api.get_listing(B, lid)
    assert code == 200 and len(calls) == 1                           # the map block and the hint share one lookup


# ------------------------------------------------------------------ (5) trang khách /s/
def _share_fixture(monkeypatch, n=5):
    _make_db(monkeypatch)
    ids = []
    for i in range(n):
        res = db.create_listing(B, raw_text="Cho thuê căn %d" % i, status="submitted", lenient=True,
                                parsed={"bedrooms": 1 + i % 3, "price_vnd": 8_000_000 + i * 500_000,
                                        "district": "Hải Châu", "property_type": "apartment",
                                        "building_name": "Monarchy" if i % 2 else "Fpt City"})
        ids.append(res[0] if isinstance(res, tuple) else res)
    return db.create_share_page(B, ids, title="PERF5")


def test_share_page_reads_the_market_once_and_renders_the_same(monkeypatch):
    from geo import market
    from webapp import share
    token = _share_fixture(monkeypatch, n=5)
    bases = []
    real = market._market_base
    monkeypatch.setattr(market, "_market_base", lambda path=None: bases.append(1) or real(path))
    scoped, st1 = share.render_share_page(token, own=True)
    n_scoped = len(bases)
    bases.clear()
    plain, st2 = share._render_share_page(token, own=True)
    assert st1 == st2 == 200 and scoped == plain                      # same bytes with and without the scope
    assert n_scoped == 1 and len(bases) >= 5                          # one read vs one per home
