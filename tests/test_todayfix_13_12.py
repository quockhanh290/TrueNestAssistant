"""TODAYFIX 13/12: GET /api/today cham (2-4,5 s) khi moi gioi co 18 can + 1 can nhap.

Goc: moi lan dem «Can xem» chay kiem trung can nhap, kiem trung goi parse_listing (khong dem) -> find_home_building
duyet ~870 toa va chuan hoa lai ten OSM moi lan. Sua: (a) co «ten chung chung» tinh mot lan o _prep_entry;
(b) moi luot /api/today dem «Can xem» mot lan; (d) kiem trung cua can nhap nho trong bo nho tien trinh.
"""
import _layout  # noqa: F401
import os
import re
import tempfile
import time
import unicodedata

import pytest

import db
import db.today as today
from core import config
from geo import buildings
from intake import review_queue as rq
from parity_helpers import web_call

B = 930001
TEXT = ("Cho thuê căn hộ 2PN tại Monarchy, view sông Hàn, full nội thất, giá 12 triệu/tháng. "
        "Địa chỉ 38 An Thượng 4, Ngũ Hành Sơn, Đà Nẵng. LH 0905 000 000")


def _make_db(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_todayfix_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "todayfix.db"))
    db.init_db()
    db.get_or_create_broker(B, "todayfix", "Today Fix")
    rq._MATCH_CACHE.clear()


def _fixture(monkeypatch):
    """18 published homes (no stored street, so the old code re-parses their text) + 1 draft like one of them."""
    _make_db(monkeypatch)
    for i in range(18):
        db.create_listing(B, raw_text=TEXT.replace("38", str(40 + i)), status="submitted", lenient=True,
                          parsed={"bedrooms": 2 + (i % 3), "price_vnd": 12_000_000 + i * 700_000,
                                  "building_name": "Monarchy" if i % 2 == 0 else "Fpt City"})
    draft = db.create_listing(B, raw_text=TEXT, status="draft", lenient=True,
                              parsed={"bedrooms": 2, "price_vnd": 12_000_000, "building_name": "Monarchy"})
    return draft[0] if isinstance(draft, tuple) else draft


# ---- (1) toc do
def _ms(fn):
    t = time.perf_counter()
    fn()
    return (time.perf_counter() - t) * 1000


def test_get_today_fast_with_one_draft(monkeypatch):
    """Do tren fixture (may Windows, sqlite khong gop ket noi): khong nhap ~350 ms nen, co nhap truoc sua 2-4 s.
    Nguong: co nhap khong cham hon khong-nhap qua 150 ms, va tuyet doi < 1000 ms (truoc sua > 2000 ms)."""
    from webapp import api
    from intake import parser
    draft_id = _fixture(monkeypatch)
    parses = []
    real_parse = parser.parse_listing
    monkeypatch.setattr(parser, "parse_listing", lambda *a, **k: parses.append(1) or real_parse(*a, **k))
    # DUPROOT 13/12: the duplicate rule reads a stored post with the street rule only; count that too
    real_street = parser.street_from_text
    monkeypatch.setattr(parser, "street_from_text", lambda *a, **k: parses.append(1) or real_street(*a, **k))
    api.get_today(B)                                             # warm: building catalog, imports
    with_draft = min(_ms(lambda: api.get_today(B)) for _ in range(3))
    cold_parses = len(parses)
    rq._MATCH_CACHE.clear()
    parses.clear()
    cold = _ms(lambda: api.get_today(B))
    db.update_listing(draft_id, status="deleted")
    no_draft = min(_ms(lambda: api.get_today(B)) for _ in range(3))
    print("get_today ms: with draft warm", round(with_draft), "cold match cache", round(cold),
          "no draft", round(no_draft), "parse calls cold", len(parses))
    assert with_draft < no_draft + 150 and with_draft < 1000 and cold < 1500
    assert 0 < len(parses) < 60          # cold: the duplicate rule ran once (before: about twice that, never cached)


# ---- (2) dem «Can xem» mot lan
def test_held_count_runs_once_per_api_today(monkeypatch):
    _fixture(monkeypatch)
    calls = []
    real = today._held_count
    monkeypatch.setattr(today, "_held_count", lambda bid: calls.append(bid) or real(bid))
    status, body = web_call("GET", "/api/today", None, B)
    assert status == 200 and len(calls) == 1
    assert body["today_items"] == today.today_items(B)          # bot / old callers unchanged
    assert body["today_total"] == len(body["today_all"])


# ---- (3) co «ten chung chung» y het ham goc
def _ref_generic(name, generic_words):
    def norm(s):
        s = "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")
        return s.replace("đ", "d").replace("Đ", "D").lower()
    n = str(name or "")
    f = norm(n)
    words = f.split()
    if not words:
        return True
    if n == n.lower() or len(words) == 1:
        return True
    if re.fullmatch(r"nha \S{1,2}", f):
        return True
    for g in generic_words:
        gw = g.split()
        for i in range(len(words) - len(gw) + 1):
            if words[i:i + len(gw)] == gw:
                return True
    return False


def test_generic_flag_equals_original_for_whole_catalog():
    cat = buildings.load_catalog()
    assert len(cat) > 800
    bad = [b["name"] for b in cat
           if b["_generic_osm"] != _ref_generic(b["name"], buildings._GENERIC_WORDS)
           or buildings._is_generic_osm(b["name"]) != b["_generic_osm"]]
    assert bad == []
    assert any(b["_generic_osm"] for b in cat) and not all(b["_generic_osm"] for b in cat)


def test_find_home_building_does_not_renormalise_names(monkeypatch):
    buildings.load_catalog()
    calls = []
    real = buildings._is_generic_osm
    monkeypatch.setattr(buildings, "_is_generic_osm", lambda n: calls.append(n) or real(n))
    for _ in range(3):
        buildings.find_home_building("Cho thuê căn hộ 2PN tại Monarchy giá 12 triệu")
    assert calls == []


# ---- (4) kiem trung tinh lai khi can nhap / danh muc doi
def _spy(monkeypatch):
    calls = []
    real = rq._find_match
    monkeypatch.setattr(rq, "_find_match", lambda b, r: calls.append(r["id"]) or real(b, r))
    return calls


def test_draft_match_cached_and_recomputed_on_change(monkeypatch):
    draft_id = _fixture(monkeypatch)
    calls = _spy(monkeypatch)
    first = rq.draft_match(B, db.get_listing(draft_id))
    assert first and first["old_ids"], first
    assert rq.draft_match(B, db.get_listing(draft_id)) == first and len(calls) == 1      # served from memory
    # same answer as the uncached rule
    assert first == real_find(B, db.get_listing(draft_id))

    db.update_listing(draft_id, parsed={"bedrooms": 4, "price_vnd": 30_000_000, "building_name": "Zzz"})
    after_edit = rq.draft_match(B, db.get_listing(draft_id))
    assert len(calls) == 3                        # 1 first + 1 uncached compare above + 1 recompute after the edit
    assert after_edit == real_find(B, db.get_listing(draft_id))
    assert after_edit != first

    n = len(calls)
    db.update_listing(draft_id, parsed={"bedrooms": 2, "price_vnd": 12_000_000, "building_name": "Monarchy"})
    back = rq.draft_match(B, db.get_listing(draft_id))
    assert len(calls) == n + 1 and back == real_find(B, db.get_listing(draft_id))

    n = len(calls)
    rq.draft_match(B, db.get_listing(draft_id))
    assert len(calls) == n                       # stable again
    db.create_listing(B, raw_text="x", status="submitted", lenient=True,
                      parsed={"bedrooms": 2, "price_vnd": 12_000_000, "building_name": "Monarchy"})
    again = rq.draft_match(B, db.get_listing(draft_id))
    assert len(calls) == n + 1                   # a new home = recompute
    assert again == real_find(B, db.get_listing(draft_id))


def real_find(b, row):
    return rq._find_match(b, row)


def test_match_cache_is_bounded(monkeypatch):
    draft_id = _fixture(monkeypatch)
    monkeypatch.setattr(rq, "_MATCH_CACHE_MAX", 3)
    row = db.get_listing(draft_id)
    for i in range(10):
        rq._find_match_cached(B, dict(row, id=f"{draft_id}-{i}"))
    assert len(rq._MATCH_CACHE) <= 3
