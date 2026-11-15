"""MAPFIX1 acceptance (Opus, 08/11/2026; rule R21: Codex must not edit this file).

Owner decision 08/11 (quick fix now, rebuild the data later).  Spec: .coord/mapfix1/spec.md.

Measured bug: data/danang_locations.json keeps ONE point per street name = the mean of its OSM ways.  "Đường An
Dương Vương" mixes two ways in Ngũ Hành Sơn (16.0435,108.2374) with a same-name road in Hội An (15.8932,108.2928):
the mean 15.994,108.256 is 5.9 km from the real street, and the 300 m "street" ring is drawn there.  The Google
Maps link only sends that point, so Google shows a dot in a paddy field instead of the street.

Interface fixed here (the lane must provide exactly these names):
  cities.catalog_path("street_spread")  -> .../data/street_spread.json
  map_geo.STREET_SPREAD_MAX_M            -> metres; a street whose ways lie further apart gets no street ring
  map_geo.load_street_spread()          -> {catalog street name: {"spread_m": float|None, "ways": int, "found": int}}
      cached in map_geo._SPREAD; NOT a key of load_catalog() (multicity1 golden digests that dict).
      resolve_map_target uses catalog["street_spread"] when the passed catalog has that key, else load_street_spread().
  map_geo.maps_search_url(parsed, target, *, city=None) -> str   (the "Mở Google Maps" link)
  map_service payload "maps_url" == maps_search_url(row["parsed"], target, city=parsed city)
  scripts/build_street_spread.py:
      build(streets, *, fetch, sleep=time.sleep, batch_size=50, pause_s=1.0, now=None) -> dict
      nominatim_fetch(ids) -> list[dict]      (ids like "W303448716"; uses urllib.request.urlopen)
      write_spread(result, path)
Meaning, not exact sentences (G10).  No network in any test.
"""
import importlib
import importlib.util
import io
import itertools
import json
import math
import pathlib
import socket
import sys
from urllib.parse import parse_qsl, urlsplit

import pytest


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))

# Owner rule 08/11: "ways further apart than 1 km -> no street ring".  The spec lists this threshold under
# "Cần Khanh quyết" (measured: Hải Phòng 1 977 m, Nguyễn Văn Thoại 1 083 m are single real streets).  If the owner
# picks another value, change ONLY this line; every test below derives its boundary cases from it.
DECIDED_MAX_M = 1000

ADV = "Đường An Dương Vương"
ADV_WRONG_MEAN = (15.994, 108.256)          # catalog mean, 5.9 km from the street
NHS_WARD = (16.011, 108.253)                # ward Ngũ Hành Sơn, data 16.010798, 108.253178
DOAN_KHUE = "Đường Doãn Khuê"               # 4 ways, measured spread 690 m (folds onto "Đoàn Khuê": only used in D)
LE_QUANG_DAO = "Đường Lê Quang Đạo"         # 3 ways, measured spread 610 m
ADV_WAY_POINTS = {                          # Nominatim lookup 08/11
    "way/303448716": (16.04353, 108.23739),
    "way/303448717": (16.04358, 108.23757),
    "way/33263790": (15.89324, 108.29277),
}
KEY = "AIzaTEST-key-not-real"
SECRET = "Z21hcC1hY2NlcHRhbmNlLXNlY3JldC0wMTIzNDU2Nzg5"
GMAPS = "https://www.google.com/maps/search/"


def need(name):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"{name} does not exist on main yet ({exc})")


def script():
    path = ROOT / "scripts" / "build_street_spread.py"
    assert path.exists(), "scripts/build_street_spread.py does not exist yet"
    spec = importlib.util.spec_from_file_location("build_street_spread_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("MAPFIX1 tests must never touch the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_KEY", KEY)
    monkeypatch.setenv("GOOGLE_MAPS_SIGNING_SECRET", SECRET)


def entry(name):
    cat = need("geo.map_geo").load_catalog()
    found = [e for e in cat["streets"] if e.get("name") == name]
    assert len(found) == 1, (name, found)
    return found[0]


def cat_with(spread):
    """Real catalog (streets, wards, buildings) with a small fake spread table instead of the real file."""
    g = need("geo.map_geo")
    cat = dict(g.load_catalog())
    cat["street_spread"] = spread                      # explicit table wins over load_street_spread()
    return cat


FAKE_SPREAD = {
    ADV: {"spread_m": 17729.0, "ways": 3, "found": 3},
    DOAN_KHUE: {"spread_m": 690.0, "ways": 4, "found": 4},
    LE_QUANG_DAO: {"spread_m": 610.0, "ways": 3, "found": 3},
}


def ll(t):
    return (t["lat"], t["lon"])


def query_of(url):
    parts = urlsplit(url)
    q = dict(parse_qsl(parts.query))
    return parts, q


# ============================================================ A. no street ring for a spread-out street name
def test_a0_threshold_constant_is_the_decided_one():
    assert need("geo.map_geo").STREET_SPREAD_MAX_M == DECIDED_MAX_M


def test_a1_spread_street_with_a_ward_falls_back_to_the_ward_ring():
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"}, catalog=cat_with(FAKE_SPREAD))
    assert t is not None
    assert t["level"] == "ward" and t["radius_m"] == 1000, t
    assert ll(t) == NHS_WARD, t
    assert ll(t) != ADV_WRONG_MEAN


def test_a2_spread_street_without_a_ward_gets_no_map_and_a_hint_to_add_the_ward():
    g = need("geo.map_geo")
    cat = cat_with(FAKE_SPREAD)
    parsed = {"street": "45 An Dương Vương", "district": "Ngũ Hành Sơn", "property_type": "house"}
    assert g.resolve_map_target(parsed, catalog=cat) is None
    hint = g.map_hint(parsed, catalog=cat, quality_rows=[{"field": "ward", "max": 3}])
    assert hint is not None, "the broker must be told why there is no map"
    assert hint["kind"] == "add_ward" and hint["field"] == "ward", hint
    assert "phường" in hint["text"].lower(), hint
    assert hint["points"] == 3, hint
    # an apartment still asks for the building first (B12 rule unchanged)
    apt = dict(parsed, property_type="apartment")
    assert g.map_hint(apt, catalog=cat, quality_rows=[])["kind"] == "add_building"


def test_a3_compact_streets_keep_their_street_ring_at_the_catalog_point():
    g = need("geo.map_geo")
    cat = cat_with(FAKE_SPREAD)
    for name, typed in ((LE_QUANG_DAO, "12 Lê Quang Đạo"), (LE_QUANG_DAO, "K5/2 Lê Quang Đạo")):
        e = entry(name)
        for parsed in ({"street": typed}, {"street": typed, "ward": "Ngũ Hành Sơn"}):
            t = g.resolve_map_target(parsed, catalog=cat)
            assert t and t["level"] == "street" and t["radius_m"] == 300, (parsed, t)
            assert ll(t) == g.round_center(e["lat"], e["lon"]), (parsed, t)
        assert g.map_hint({"street": typed, "property_type": "house"}, catalog=cat) is None


def _toy_catalog(spread_m, ids=("way/1", "way/2"), record=True):
    cat = {
        "admin_units": [{"name": "Mỹ An", "type": "ward", "lat": 16.040, "lon": 108.245}],
        "streets": [{"name": "Đường Thử Tản", "aliases": [], "osm_ids": list(ids), "lat": 16.050, "lon": 108.240}],
        "projects_buildings": [{"name": "Tower Thử", "aliases": [], "lat": 16.060, "lon": 108.230}],
        "ward_districts": {"Mỹ An": ["Ngũ Hành Sơn"]},
        "street_spread": {},
    }
    if record:
        cat["street_spread"]["Đường Thử Tản"] = {"spread_m": spread_m, "ways": len(ids),
                                                "found": len(ids) if spread_m is not None else 0}
    return cat


@pytest.mark.parametrize("spread_m,level", [(0.0, "street"), (DECIDED_MAX_M, "street"),
                                            (DECIDED_MAX_M + 1, "ward"), (50000.0, "ward")])
def test_a4_boundary_is_strictly_greater_than_the_threshold(spread_m, level):
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "3 Thử Tản", "ward": "Mỹ An"}, catalog=_toy_catalog(spread_m))
    assert t["level"] == level, (spread_m, t)
    assert ll(t) == ((16.05, 108.24) if level == "street" else (16.04, 108.245))


def test_a5_multi_way_street_never_measured_is_treated_as_spread():
    # DECISION (spec "Cần Khanh quyết" Q2, recommended option): unknown = not safe to draw a 300 m ring.
    g = need("geo.map_geo")
    for cat in (_toy_catalog(None), _toy_catalog(None, record=False)):
        t = g.resolve_map_target({"street": "3 Thử Tản", "ward": "Mỹ An"}, catalog=cat)
        assert t["level"] == "ward", t
        assert g.resolve_map_target({"street": "3 Thử Tản"}, catalog=cat) is None


def test_a6_single_way_street_needs_no_measurement():
    g = need("geo.map_geo")
    for ids in (("way/1",), ()):
        t = g.resolve_map_target({"street": "3 Thử Tản"}, catalog=_toy_catalog(None, ids=ids, record=False))
        assert t and t["level"] == "street", (ids, t)


def test_a7_building_ring_is_untouched_by_street_spread():
    g = need("geo.map_geo")
    t = g.resolve_map_target({"building_name": "Adina Hotel", "street": "45 An Dương Vương",
                              "ward": "Ngũ Hành Sơn"}, catalog=cat_with(FAKE_SPREAD))
    assert t["level"] == "building" and ll(t) == (16.071, 108.237), t


def test_a8_catalog_loads_the_spread_file_through_cities(monkeypatch, tmp_path):
    cities = need("geo.cities")
    g = need("geo.map_geo")
    assert pathlib.Path(cities.catalog_path("street_spread")).name == "street_spread.json"
    fake = tmp_path / "street_spread.json"
    fake.write_text(json.dumps({"generated_at": "2026-11-08T00:00:00Z", "source": "test",
                                "entries": FAKE_SPREAD}, ensure_ascii=False), encoding="utf-8")
    real = cities.catalog_path

    def patched(name, city=cities.DEFAULT_CITY):
        return str(fake) if name == "street_spread" else real(name, city)

    monkeypatch.setattr(cities, "catalog_path", patched)
    monkeypatch.setattr(g, "_CATALOG", None)
    monkeypatch.setattr(g, "_SPREAD", None)
    assert "street_spread" not in g.load_catalog(), "keep load_catalog() unchanged (multicity1 golden digest)"
    assert g.load_street_spread()[ADV]["spread_m"] == 17729.0
    t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"})
    assert t["level"] == "ward" and ll(t) == NHS_WARD
    # the file is really used: a measured compact multi-way street keeps its ring with the default catalog
    assert g.resolve_map_target({"street": "12 Lê Quang Đạo"})["level"] == "street"

    # file missing: no crash; multi-way streets count as unmeasured (spread), single-way keep the street ring
    fake.unlink()
    monkeypatch.setattr(g, "_SPREAD", None)
    assert g.load_street_spread() == {}
    assert g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"})["level"] == "ward"
    monkeypatch.setattr(g, "_SPREAD", None)


# ============================================================ B. the "Mở Google Maps" link searches by name
def _payload(parsed, cat, lang="vi"):
    ms = need("geo.map_service")
    return ms.public_map_payload({"parsed": parsed}, lang, catalog=cat) if lang != "vi" else \
        ms.broker_map_payload({"parsed": parsed}, catalog=cat)


def _assert_search(url, must, must_not=()):
    assert url.startswith(GMAPS), url
    assert url.isascii() and " " not in url, f"not URL-encoded: {url}"
    parts, q = query_of(url)
    assert q.get("api") == "1", url
    text = q.get("query", "")
    for m in must:
        assert m in text, (m, text)
    for m in must_not:
        assert m not in text, (m, text)
    assert not any(ch.isdigit() for ch in text), f"no coordinates or house numbers in the search text: {text}"
    return text


def test_b1_spread_street_link_searches_street_ward_and_city_not_a_point(keys):
    p = _payload({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"}, cat_with(FAKE_SPREAD))
    assert p and p["level"] == "ward"
    _assert_search(p["maps_url"], must=("An Dương Vương", "Ngũ Hành Sơn", "Đà Nẵng"))
    assert "15.99" not in p["maps_url"] and "16.01" not in p["maps_url"]


def test_b2_compact_street_link_is_a_name_search_too(keys):
    p = _payload({"street": "12 Lê Quang Đạo", "district": "Hải Châu"}, cat_with(FAKE_SPREAD))
    assert p and p["level"] == "street"
    _assert_search(p["maps_url"], must=("Lê Quang Đạo", "Hải Châu", "Đà Nẵng"))


def test_b3_house_number_and_alley_never_reach_google():
    g = need("geo.map_geo")
    cat = cat_with(FAKE_SPREAD)
    for typed in ("45 An Dương Vương", "K12/3 An Dương Vương", "12A/5 an duong vuong"):
        parsed = {"street": typed, "ward": "Ngũ Hành Sơn"}
        t = g.resolve_map_target(parsed, catalog=cat)
        url = g.maps_search_url(parsed, t)
        text = _assert_search(url, must=("An Dương Vương", "Đà Nẵng"), must_not=("K12", "12A", "45"))
        assert text.count("An Dương Vương") == 1, text


def test_b4_unaccented_typing_uses_the_catalog_spelling():
    g = need("geo.map_geo")
    parsed = {"street": "12 le quang dao"}
    t = g.resolve_map_target(parsed, catalog=cat_with(FAKE_SPREAD))
    _assert_search(g.maps_search_url(parsed, t), must=("Lê Quang Đạo", "Đà Nẵng"))


def test_b5_building_level_link_searches_the_building_name():
    g = need("geo.map_geo")
    parsed = {"building_name": "Adina Hotel", "street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"}
    t = g.resolve_map_target(parsed, catalog=cat_with(FAKE_SPREAD))
    assert t["level"] == "building"
    _assert_search(g.maps_search_url(parsed, t), must=("Adina Hotel", "Đà Nẵng"), must_not=("An Dương Vương",))


def test_b6_no_street_and_no_building_keeps_the_coordinate_link():
    g = need("geo.map_geo")
    parsed = {"ward": "Hòa Cường"}
    t = g.resolve_map_target(parsed)
    assert t["level"] == "ward"
    assert g.maps_search_url(parsed, t) == g.google_maps_url(t) == \
        "https://www.google.com/maps/search/?api=1&query=16.042,108.218"
    # a building name that is not in the catalog, without a street, is not a search either
    parsed2 = {"ward": "Hòa Cường", "building_name": "Tòa Không Có Thật"}
    t2 = g.resolve_map_target(parsed2)
    assert t2["level"] == "ward" and g.maps_search_url(parsed2, t2) == g.google_maps_url(t2)


def test_b7_city_comes_from_the_listing_and_defaults_to_da_nang(monkeypatch):
    g = need("geo.map_geo")
    cities = need("geo.cities")
    parsed = {"street": "12 Lê Quang Đạo"}
    t = g.resolve_map_target(parsed, catalog=cat_with(FAKE_SPREAD))
    _assert_search(g.maps_search_url(parsed, t), must=("Đà Nẵng",))
    _assert_search(g.maps_search_url(dict(parsed, city="khong-co"), t), must=("Đà Nẵng",))
    monkeypatch.setitem(cities.CITIES, "testcity", dict(cities.CITIES["danang"], code="testcity",
                                                        name_vi="Thành Phố Thử", name_en="Test City"))
    text = _assert_search(g.maps_search_url(parsed, t, city="testcity"), must=("Thành Phố Thử",))
    assert "Đà Nẵng" not in text
    text2 = _assert_search(g.maps_search_url(dict(parsed, city="testcity"), t), must=("Thành Phố Thử",))
    assert "Đà Nẵng" not in text2


def test_b8_same_link_in_every_page_language_and_the_api_uses_it(keys):
    cat = cat_with(FAKE_SPREAD)
    parsed = {"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"}
    urls = {_payload(parsed, cat, lang)["maps_url"] for lang in ("vi", "en", "ko", "zh", "ru")}
    assert len(urls) == 1, urls
    g = need("geo.map_geo")
    assert urls == {g.maps_search_url(parsed, g.resolve_map_target(parsed, catalog=cat))}


# ============================================================ C. scripts/build_street_spread.py (fake HTTP)
def _haversine(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def _fake_fetch(points, calls, fail_batches=()):
    def fetch(ids):
        calls.append(list(ids))
        if len(calls) in fail_batches:
            raise OSError("simulated HTTP failure")
        out = []
        for i in ids:
            kind = {"W": "way", "N": "node", "R": "relation"}[i[0]]
            key = f"{kind}/{i[1:]}"
            if key in points:
                lat, lon = points[key]
                out.append({"osm_type": kind, "osm_id": int(i[1:]), "lat": str(lat), "lon": str(lon)})
        return out
    return fetch


def test_c1_spread_is_the_largest_distance_between_way_points():
    mod = script()
    streets = [{"name": ADV, "osm_ids": list(ADV_WAY_POINTS)},
               {"name": "Đường Một Way", "osm_ids": ["way/9"]}]
    calls, sleeps = [], []
    res = mod.build(streets, fetch=_fake_fetch(ADV_WAY_POINTS, calls), sleep=sleeps.append,
                    now="2026-11-08T10:00:00Z")
    rec = res["entries"][ADV]
    pts = list(ADV_WAY_POINTS.values())
    want = max(_haversine(a, b) for a, b in itertools.combinations(pts, 2))
    assert abs(rec["spread_m"] - want) <= 0.005 * want, (rec, want)
    assert 17000 < rec["spread_m"] < 18500
    assert rec["ways"] == 3 and rec["found"] == 3
    assert "Đường Một Way" not in res["entries"], "single-way streets need no lookup"
    assert all(i.startswith("W") and i[1:].isdigit() for c in calls for i in c), calls
    assert "9" not in {i[1:] for c in calls for i in c}
    assert res["generated_at"] == "2026-11-08T10:00:00Z"


def test_c2_lookups_go_in_batches_with_a_pause_between_them():
    mod = script()
    streets = [{"name": f"Đường Lô {k}", "osm_ids": [f"way/{k * 10 + j}" for j in range(4)]} for k in range(30)]
    points = {f"way/{k * 10 + j}": (16.0 + j * 0.001, 108.2) for k in range(30) for j in range(4)}
    calls, sleeps = [], []
    res = mod.build(streets, fetch=_fake_fetch(points, calls), sleep=sleeps.append)
    assert sum(len(c) for c in calls) == 120 and all(len(c) <= 50 for c in calls), [len(c) for c in calls]
    assert len(calls) == 3
    assert len(sleeps) == len(calls) - 1, "pause between batches, not before the first or after the last"
    assert all(s >= 1.0 for s in sleeps), sleeps                         # Nominatim policy: max 1 request/s
    calls2, sleeps2 = [], []
    mod.build(streets, fetch=_fake_fetch(points, calls2), sleep=sleeps2.append, batch_size=7, pause_s=2.5)
    assert all(len(c) <= 7 for c in calls2) and len(calls2) == math.ceil(120 / 7)
    assert sleeps2 == [2.5] * (len(calls2) - 1)
    rec = res["entries"]["Đường Lô 0"]
    assert rec["found"] == 4 and abs(rec["spread_m"] - _haversine((16.0, 108.2), (16.003, 108.2))) < 5


def test_c3_a_failed_batch_or_missing_way_leaves_the_street_unmeasured_not_compact():
    mod = script()
    streets = [{"name": f"Đường Lô {k}", "osm_ids": [f"way/{k * 10 + j}" for j in range(2)]} for k in range(4)]
    points = {f"way/{k * 10 + j}": (16.0, 108.2 + j * 0.02) for k in range(4) for j in range(2)}
    del points["way/31"]                                       # street 3: only one of its two ways comes back
    calls = []
    res = mod.build(streets, fetch=_fake_fetch(points, calls, fail_batches=(1,)), sleep=lambda s: None,
                    batch_size=4)
    e = res["entries"]
    assert e["Đường Lô 0"]["spread_m"] is None and e["Đường Lô 1"]["spread_m"] is None   # batch 1 failed
    assert e["Đường Lô 2"]["spread_m"] > 2000
    assert e["Đường Lô 3"]["spread_m"] is None and e["Đường Lô 3"]["found"] == 1


def test_c4_rerun_is_identical_and_the_file_round_trips_into_map_geo(tmp_path, monkeypatch):
    mod = script()
    streets = [{"name": ADV, "osm_ids": list(ADV_WAY_POINTS)}]
    a = mod.build(streets, fetch=_fake_fetch(ADV_WAY_POINTS, []), sleep=lambda s: None, now="T")
    b = mod.build(streets, fetch=_fake_fetch(ADV_WAY_POINTS, []), sleep=lambda s: None, now="T")
    assert a == b
    out = tmp_path / "street_spread.json"
    mod.write_spread(a, out)
    mod.write_spread(a, out)                                     # overwrite, not append
    raw = json.loads(out.read_text(encoding="utf-8"))
    assert raw["generated_at"] == "T" and set(raw["entries"]) == {ADV}
    assert "An Dương Vương" in out.read_text(encoding="utf-8"), "keep Vietnamese readable (ensure_ascii=False)"
    cities = need("geo.cities")
    g = need("geo.map_geo")
    real = cities.catalog_path
    monkeypatch.setattr(cities, "catalog_path",
                        lambda name, city=cities.DEFAULT_CITY: str(out) if name == "street_spread" else real(name, city))
    monkeypatch.setattr(g, "_SPREAD", None)
    assert g.load_street_spread()[ADV]["found"] == 3
    # MAPFIX2 08/11: build() now also writes per-way points + clusters, so the ward picks the Đà Nẵng cluster
    # (tests/acceptance/mapfix2 owns that rule); here only "never the Hội An mean" is kept.
    t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"})
    assert t and t["level"] in ("ward", "street") and ll(t) != ADV_WRONG_MEAN, t
    monkeypatch.setattr(g, "_SPREAD", None)


def test_c5_default_fetch_calls_nominatim_lookup_with_a_shared_user_agent(monkeypatch):
    import urllib.request
    mod = script()
    seen = []

    def fake_urlopen(req, timeout=None, **kw):
        seen.append((req, timeout))
        return io.BytesIO(json.dumps([{"osm_type": "way", "osm_id": 303448716,
                                       "lat": "16.04353", "lon": "108.23739"}]).encode())

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    rows = mod.nominatim_fetch(["W303448716", "W303448717"])
    assert rows and rows[0]["osm_id"] == 303448716
    req, timeout = seen[0]
    url = req.full_url
    parts = urlsplit(url)
    assert parts.netloc == "nominatim.openstreetmap.org" and parts.path.rstrip("/") == "/lookup", url
    q = dict(parse_qsl(parts.query))
    assert q.get("format") in ("json", "jsonv2") and q["osm_ids"] == "W303448716,W303448717", q
    ua = req.get_header("User-agent") or ""
    assert "TrueNest" in ua and "@" not in ua, ua
    assert timeout and timeout <= 60


# ============================================================ D. the committed data file (built by the lane)
def test_d1_real_spread_file_exists_and_covers_the_multi_way_streets():
    cities = need("geo.cities")
    path = pathlib.Path(cities.catalog_path("street_spread"))
    assert path.exists(), "the lane must run scripts/build_street_spread.py and commit data/street_spread.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw.get("generated_at") and raw.get("source")
    entries = raw["entries"]
    g = need("geo.map_geo")
    multi = [e for e in g.load_catalog()["streets"] if len(e.get("osm_ids") or []) >= 2]
    measured = [e for e in multi if (entries.get(e["name"]) or {}).get("spread_m") is not None]
    assert len(measured) >= 0.95 * len(multi), (len(measured), len(multi))
    assert entries[ADV]["spread_m"] > 10000
    assert entries[DOAN_KHUE]["spread_m"] <= 1000


def test_d2_real_data_the_reported_listing_no_longer_rings_hoi_an():
    g = need("geo.map_geo")
    # MAPFIX2 08/11: with a ward or district the Đà Nẵng part of the street now gets the street ring
    # (tests/acceptance/mapfix2 test_e2); what stays from MAPFIX1: never the Hội An mean, no area -> no map.
    t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"})
    assert t and ll(t) != ADV_WRONG_MEAN, t
    assert g.resolve_map_target({"street": "45 An Dương Vương"}) is None
    t2 = g.resolve_map_target({"street": "12 Lê Quang Đạo"})                # 3 ways, 610 m: measured compact
    assert t2 and t2["level"] == "street", t2
