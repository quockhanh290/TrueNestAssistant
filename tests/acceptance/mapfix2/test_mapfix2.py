"""MAPFIX2 acceptance (Opus, 08/11/2026; rule R21: the lane must not edit this file).

Spec: .coord/mapfix2/spec.md.  Lượt 2 of the owner's "quick fix now, rebuild the data later" (MAPFIX1 = lượt 1).

Measured on main 16dfdec:
  * data/danang_locations.json keeps ONE point per street name (mean of all OSM ways of that name).  1 239 of
    3 682 names have >= 2 ways.  "Đường An Dương Vương": 2 ways in Đà Nẵng (16.0435,108.2374) + 1 way in Hội An
    (15.8932,108.2928); MAPFIX1 therefore draws no street ring for it at all.
  * Accent folding makes 14 pairs of different catalog names share one key, e.g. "Đường Doãn Khuê" (4 ways,
    16.0358,108.2286) and "Đường Đoàn Khuê" (1 way, 16.0264,108.2443), 1.98 km apart.  Typing "Đoàn Khuê"
    today can draw the ring on Doãn Khuê.

Interface fixed here (names the lane must provide):
  scripts/build_street_spread.py
      CLUSTER_LINK_M = 1000            two ways belong to one cluster when a chain of way points <= this links them
      build(...) entries keep spread_m / ways / found (MAPFIX1) and ADD
          "points":   {"way/<id>": [lat, lon]}                    every way Nominatim returned
          "clusters": [{"lat", "lon", "span_m", "osm_ids"}]       single-linkage groups of those points;
                                                                   lat/lon = mean of the members, span_m = largest
                                                                   distance between two members (0 for one way)
  map_geo
      CLUSTER_PICK_MAX_M = 6000        nearest cluster must lie within this of the listing's ward/district point
      load_catalog() unchanged (multicity1 golden digest); clusters come through load_street_spread()
      resolve_map_target / maps_search_url / map_hint: rules in the spec, tested below by meaning.
Meaning, not exact sentences (G10).  No network in any test; small catalogs are built inside the tests.
"""
import importlib
import importlib.util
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

# Defaults the spec lists under "Cần Khanh quyết".  If the owner picks another value change ONLY these lines.
DECIDED_LINK_M = 1000          # Q1: cluster link distance
DECIDED_PICK_MAX_M = 6000      # Q2: nearest cluster must be within this of a ward point
LONG_CLUSTER_GETS_RING = True   # Q3 (B): nearest cluster longer than 1 km -> ring on its way nearest the area
SPREAD_MAX_M = 1000            # MAPFIX1 decided: a cluster longer than this is not one point
PLAIN_AMBIGUOUS_GETS_RING = False  # Q4 (A): "Doan Khue" typed without accents and without ward -> no street ring

ADV = "Đường An Dương Vương"
ADV_DN = (16.04356, 108.23748)                  # mean of the two Đà Nẵng ways (Nominatim 08/11)
ADV_HA = (15.89324, 108.29277)                  # the Hội An way
ADV_WAY_POINTS = {
    "way/303448716": (16.04353, 108.23739),
    "way/303448717": (16.04358, 108.23757),
    "way/33263790": (15.89324, 108.29277),
}
ADV_WRONG_MEAN = (15.994, 108.256)
DOAN_KHUE_TILDE = "Đường Doãn Khuê"             # 4 ways, spread 690 m: compact, ring at its catalog point
DOAN_KHUE_GRAVE = "Đường Đoàn Khuê"             # 1 way
NHS_WARD = (16.011, 108.253)


def need(name):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"{name} does not exist on main yet ({exc})")


def script():
    path = ROOT / "scripts" / "build_street_spread.py"
    assert path.exists(), "scripts/build_street_spread.py does not exist"
    spec = importlib.util.spec_from_file_location("build_street_spread_mapfix2", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("MAPFIX2 tests must never touch the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


def ll(t):
    return (t["lat"], t["lon"])


def dist(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def near(t, point, metres=150):
    return t is not None and dist(ll(t), point) <= metres


# ------------------------------------------------------------------ toy catalog (built here, no real files)
# Street "Đường Thử Hai Nơi": cluster N (north, 2 ways) and cluster S (south, 1 way) 17 km apart, like ADV.
N_PT, S_PT = (16.0436, 108.2375), (15.8932, 108.2928)
MEAN_PT = (15.9935, 108.2559)
WARDS = {
    "Phường Bắc": (16.0700, 108.2364),          # 2.9 km from N
    "Phường Giữa": (16.0108, 108.2532),         # 4.0 km from N, 13 km from S
    "Phường Nam": (15.8974, 108.3109),          # 2.0 km from S
    "Phường Xa": (16.2500, 108.1000),           # > 20 km from both
}
DISTRICTS = {"Phường Bắc": ["Quận Bắc"], "Phường Giữa": ["Quận Giữa"], "Phường Nam": ["Quận Nam"],
             "Phường Xa": ["Quận Xa"]}


def _cluster(pt, ids, span):
    return {"lat": pt[0], "lon": pt[1], "span_m": span, "osm_ids": list(ids)}


def toy(clusters=None, *, ways=3, found=3, spread_m=17729.0, extra_streets=(), extra_spread=None):
    rec = {"spread_m": spread_m, "ways": ways, "found": found}
    if clusters is not None:
        rec["clusters"] = clusters
        rec["points"] = {i: [c["lat"], c["lon"]] for c in clusters for i in c["osm_ids"]}
    cat = {
        "admin_units": [{"name": n, "type": "ward", "lat": p[0], "lon": p[1]} for n, p in WARDS.items()],
        "streets": [{"name": "Đường Thử Hai Nơi", "aliases": [], "lat": MEAN_PT[0], "lon": MEAN_PT[1],
                     "osm_ids": [f"way/{k}" for k in range(1, ways + 1)]}] + list(extra_streets),
        "projects_buildings": [],
        "ward_districts": dict(DISTRICTS),
        "street_spread": {"Đường Thử Hai Nơi": rec, **(extra_spread or {})},
    }
    return cat


TWO_PLACES = [_cluster(N_PT, ["way/1", "way/2"], 18.0), _cluster(S_PT, ["way/3"], 0.0)]


# ============================================================ A. pick the cluster nearest the listing's area
@pytest.mark.parametrize("ward,expect", [("Phường Bắc", N_PT), ("Phường Giữa", N_PT), ("Phường Nam", S_PT)])
def test_a1_ward_picks_the_nearest_cluster_and_rings_the_street_there(ward, expect):
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": ward}, catalog=toy(TWO_PLACES))
    assert t is not None and t["level"] == "street" and t["radius_m"] == 300, (ward, t)
    assert near(t, expect), (ward, t, expect)
    assert not near(t, MEAN_PT, 2000), "never the mean of both places"


@pytest.mark.parametrize("district,expect", [("Quận Bắc", N_PT), ("Quận Nam", S_PT)])
def test_a2_district_alone_uses_the_ward_points_of_that_district(district, expect):
    g = need("geo.map_geo")
    parsed = {"street": "45 Thử Hai Nơi", "district": district, "property_type": "house"}
    cat = toy(TWO_PLACES)
    t = g.resolve_map_target(parsed, catalog=cat)
    assert t is not None and t["level"] == "street" and near(t, expect), (district, t)
    assert g.map_hint(parsed, catalog=cat, quality_rows=[{"field": "ward", "max": 3}]) is None, \
        "a map is shown, so no 'add the ward' hint"


def test_a3_no_ward_and_no_district_keeps_the_mapfix1_rule():
    g = need("geo.map_geo")
    cat = toy(TWO_PLACES)
    parsed = {"street": "45 Thử Hai Nơi", "property_type": "house"}
    assert g.resolve_map_target(parsed, catalog=cat) is None
    hint = g.map_hint(parsed, catalog=cat, quality_rows=[{"field": "ward", "max": 3}])
    assert hint and hint["kind"] == "add_ward" and hint["field"] == "ward", hint


def test_a4_nearest_cluster_too_far_from_the_area_falls_back_like_mapfix1():
    g = need("geo.map_geo")
    cat = toy(TWO_PLACES)
    t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": "Phường Xa"}, catalog=cat)
    assert t and t["level"] == "ward" and near(t, WARDS["Phường Xa"]), t
    assert g.resolve_map_target({"street": "45 Thử Hai Nơi", "district": "Quận Xa"}, catalog=cat) is None


def test_a5_pick_distance_boundary():
    g = need("geo.map_geo")
    assert g.CLUSTER_PICK_MAX_M == DECIDED_PICK_MAX_M
    ward = WARDS["Phường Giữa"]
    deg = 1 / 111195.0                               # metres -> degrees of latitude
    inside = (ward[0] + (DECIDED_PICK_MAX_M - 100) * deg, ward[1])
    outside = (ward[0] + (DECIDED_PICK_MAX_M + 100) * deg, ward[1])
    for pt, level in ((inside, "street"), (outside, "ward")):
        far = (pt[0] + 0.3, pt[1])                   # the other cluster is 33 km further away
        cat = toy([_cluster(pt, ["way/1", "way/2"], 10.0), _cluster(far, ["way/3"], 0.0)])
        t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": "Phường Giữa"}, catalog=cat)
        assert t and t["level"] == level, (pt, t)


@pytest.mark.parametrize("span,compact", [(0.0, True), (SPREAD_MAX_M, True), (SPREAD_MAX_M + 1, False)])
def test_a6_compact_cluster_rings_its_mean(span, compact):
    g = need("geo.map_geo")
    cat = toy([_cluster(N_PT, ["way/1", "way/2"], span), _cluster(S_PT, ["way/3"], 0.0)])
    t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": "Phường Bắc"}, catalog=cat)
    assert t and t["level"] == "street", t
    if compact:
        assert ll(t) == g.round_center(*N_PT), t                  # the cluster mean, not one way
    assert not near(t, S_PT, 5000), "must not jump to the farther cluster"


# A long cluster: way/1 at the north end, way/2 1.7 km further south (one real road, 1.7 km of centroids).
W1, W2 = N_PT, (N_PT[0] - 0.0153, N_PT[1])


def long_cat():
    cat = toy([{"lat": (W1[0] + W2[0]) / 2, "lon": W1[1], "span_m": round(dist(W1, W2), 1),
                "osm_ids": ["way/1", "way/2"]}, _cluster(S_PT, ["way/3"], 0.0)])
    cat["street_spread"]["Đường Thử Hai Nơi"]["points"] = {"way/1": list(W1), "way/2": list(W2),
                                                          "way/3": list(S_PT)}
    return cat


@pytest.mark.parametrize("ward,way", [("Phường Bắc", W1), ("Phường Giữa", W2)])
def test_a6b_long_nearest_cluster_rings_the_way_nearest_the_area(ward, way):
    # Q3 default (B), the owner's brief "chọn đoạn gần phường/quận của căn nhất": inside a cluster longer than
    # STREET_SPREAD_MAX_M the ring sits on the WAY point nearest the ward point, never on the cluster mean.
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": ward}, catalog=long_cat())
    if LONG_CLUSTER_GETS_RING:
        assert t and t["level"] == "street" and t["radius_m"] == 300 and ll(t) == g.round_center(*way), (ward, t)
    else:
        assert t and t["level"] == "ward" and near(t, WARDS[ward]), (ward, t)


def test_a7_streets_with_unlocated_ways_or_no_cluster_data_keep_the_mapfix1_rule():
    g = need("geo.map_geo")
    partial = toy([_cluster(N_PT, ["way/1", "way/2"], 18.0)], ways=3, found=2, spread_m=None)
    old_table = toy(None)                            # MAPFIX1-shaped record: no "clusters"
    for cat in (partial, old_table):
        t = g.resolve_map_target({"street": "45 Thử Hai Nơi", "ward": "Phường Bắc"}, catalog=cat)
        assert t and t["level"] == "ward" and near(t, WARDS["Phường Bắc"]), t


def test_a8_compact_street_keeps_its_catalog_point_even_with_cluster_data():
    g = need("geo.map_geo")
    cat = toy([_cluster((16.0440, 108.2380), ["way/1", "way/2", "way/3"], 400.0)], spread_m=400.0)
    for parsed in ({"street": "45 Thử Hai Nơi"}, {"street": "45 Thử Hai Nơi", "ward": "Phường Bắc"}):
        t = g.resolve_map_target(parsed, catalog=cat)
        assert t and t["level"] == "street" and ll(t) == g.round_center(*MEAN_PT), (parsed, t)


def test_a9_guessed_area_still_gives_no_map():
    g = need("geo.map_geo")
    parsed = {"street": "45 Thử Hai Nơi", "ward": "Phường Bắc", "guessed_fields": ["ward"]}
    assert g.resolve_map_target(parsed, catalog=toy(TWO_PLACES)) is None


# ============================================================ B. names that differ only by accents
DK_T, DK_G = (16.0358, 108.2286), (16.0264, 108.2443)     # Doãn Khuê / Đoàn Khuê (real points, 1.98 km apart)


def accent_cat(**more):
    streets = [
        {"name": "Đường Doãn Khuê", "aliases": ["Đường Doãn Khuê"], "osm_ids": ["way/11"],
         "lat": DK_T[0], "lon": DK_T[1]},
        {"name": "Đường Đoàn Khuê", "aliases": ["Đường Đoàn Khuê"], "osm_ids": ["way/12"],
         "lat": DK_G[0], "lon": DK_G[1]},
        {"name": "Đường Nguyễn Nho Túy", "aliases": [], "osm_ids": ["way/13"], "lat": 16.07, "lon": 108.15},
        {"name": "Huyen Tran Cong Chua", "aliases": [], "osm_ids": ["way/14"], "lat": 16.00, "lon": 108.26},
        {"name": "Đường Huyền Trân Công Chúa", "aliases": [], "osm_ids": ["way/15"], "lat": 16.02, "lon": 108.26},
    ]
    return {
        "admin_units": [{"name": "Mỹ An", "type": "ward", "lat": DK_G[0] + 0.001, "lon": DK_G[1]},
                        {"name": "Hòa Hải", "type": "ward", "lat": DK_T[0] + 0.001, "lon": DK_T[1]}],
        "streets": streets, "projects_buildings": [],
        "ward_districts": {"Mỹ An": ["Ngũ Hành Sơn"], "Hòa Hải": ["Ngũ Hành Sơn"]},
        "street_spread": {}, **more,
    }


@pytest.mark.parametrize("typed,expect", [("45 Doãn Khuê", DK_T), ("45 Đoàn Khuê", DK_G),
                                          ("K12/3 Đường Đoàn Khuê", DK_G), ("45 đoàn khuê", DK_G)])
def test_b1_accented_typing_rings_the_street_with_those_accents(typed, expect):
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": typed}, catalog=accent_cat())
    assert t and t["level"] == "street" and near(t, expect), (typed, t)


def test_b2_the_ward_does_not_override_an_exact_accent_match():
    g = need("geo.map_geo")
    # Hòa Hải lies next to Doãn Khuê, but the broker wrote Đoàn Khuê: the name wins.
    t = g.resolve_map_target({"street": "45 Đoàn Khuê", "ward": "Hòa Hải"}, catalog=accent_cat())
    assert t and t["level"] == "street" and near(t, DK_G), t


def test_b3_tone_mark_position_is_not_a_different_name():
    g = need("geo.map_geo")
    for typed in ("7 Nguyễn Nho Tuý", "7 Nguyễn Nho Túy"):            # old vs new tone placement
        t = g.resolve_map_target({"street": typed}, catalog=accent_cat())
        assert t and t["level"] == "street" and near(t, (16.07, 108.15)), (typed, t)


def test_b4_plain_typing_of_an_ambiguous_name_needs_the_area():
    g = need("geo.map_geo")
    cat = accent_cat()
    t = g.resolve_map_target({"street": "45 Doan Khue", "ward": "Mỹ An"}, catalog=cat)
    assert t and t["level"] == "street" and near(t, DK_G), "ward picks the nearer of the two"
    t2 = g.resolve_map_target({"street": "45 Doan Khue", "ward": "Hòa Hải"}, catalog=cat)
    assert t2 and t2["level"] == "street" and near(t2, DK_T), t2
    bare = g.resolve_map_target({"street": "45 Doan Khue"}, catalog=cat)
    if PLAIN_AMBIGUOUS_GETS_RING:
        assert bare and bare["level"] == "street"
    else:
        assert bare is None, f"two different streets fold to 'doan khue'; guessing one draws a wrong ring: {bare}"
        hint = g.map_hint({"street": "45 Doan Khue", "property_type": "house"}, catalog=cat,
                          quality_rows=[{"field": "ward", "max": 2}])
        assert hint and hint["kind"] == "add_ward", hint


def test_b5_a_typo_in_the_accents_falls_back_to_folded_matching():
    g = need("geo.map_geo")
    # "Doàn" matches neither spelling exactly: behave like plain typing (ward decides), never crash.
    t = g.resolve_map_target({"street": "45 Doàn Khuê", "ward": "Mỹ An"}, catalog=accent_cat())
    assert t and t["level"] == "street" and near(t, DK_G), t


def test_b6_accentless_catalog_entry_does_not_steal_an_accented_match():
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "9 Huyền Trân Công Chúa"}, catalog=accent_cat())
    assert t and t["level"] == "street" and near(t, (16.02, 108.26)), t


def test_b7_maps_link_names_the_street_with_the_typed_accents(monkeypatch):
    g = need("geo.map_geo")
    cat = accent_cat()
    monkeypatch.setattr(g, "load_catalog", lambda: cat)
    for typed, want, other in (("45 Đoàn Khuê", "Đoàn Khuê", "Doãn Khuê"), ("45 Doãn Khuê", "Doãn Khuê", "Đoàn Khuê")):
        parsed = {"street": typed, "ward": "Mỹ An"}
        t = g.resolve_map_target(parsed, catalog=cat)
        url = g.maps_search_url(parsed, t)
        text = dict(parse_qsl(urlsplit(url).query)).get("query", "")
        assert want in text and other not in text, (typed, text)
        assert "45" not in text


# ============================================================ C. the build script stores points and clusters
def _fake_fetch(points, calls, fail_batches=()):
    state = {"n": 0}

    def fetch(ids):
        n = state["n"]
        state["n"] += 1
        calls.append(list(ids))
        if n in fail_batches:
            raise OSError("batch failed")
        out = []
        for i in ids:
            key = "way/" + i[1:]
            if key in points:
                lat, lon = points[key]
                out.append({"osm_type": "way", "osm_id": int(i[1:]), "lat": str(lat), "lon": str(lon)})
        return out
    return fetch


def _clusters_by_ids(rec):
    return {frozenset(c["osm_ids"]): c for c in rec["clusters"]}


def test_c1_adv_gets_two_clusters_with_mean_points_and_spans():
    mod = script()
    res = mod.build([{"name": ADV, "osm_ids": list(ADV_WAY_POINTS)}], fetch=_fake_fetch(ADV_WAY_POINTS, []),
                    sleep=lambda s: None, now="T")
    rec = res["entries"][ADV]
    assert rec["ways"] == 3 and rec["found"] == 3 and rec["spread_m"] > 17000, "MAPFIX1 fields stay"
    assert {k: tuple(v) for k, v in rec["points"].items()} == ADV_WAY_POINTS
    by = _clusters_by_ids(rec)
    assert set(by) == {frozenset(["way/303448716", "way/303448717"]), frozenset(["way/33263790"])}, by
    dn = by[frozenset(["way/303448716", "way/303448717"])]
    assert dist((dn["lat"], dn["lon"]), ADV_DN) < 5
    assert abs(dn["span_m"] - dist(ADV_WAY_POINTS["way/303448716"], ADV_WAY_POINTS["way/303448717"])) < 2
    ha = by[frozenset(["way/33263790"])]
    assert dist((ha["lat"], ha["lon"]), ADV_HA) < 5 and ha["span_m"] == 0


def test_c2_clusters_chain_by_link_distance():
    mod = script()
    assert mod.CLUSTER_LINK_M == DECIDED_LINK_M
    deg = 1 / 111195.0
    base = (16.0, 108.2)
    pts = {"way/1": base,
           "way/2": (base[0] + 800 * deg, base[1]),            # 800 m from 1
           "way/3": (base[0] + 1600 * deg, base[1]),           # 800 m from 2, 1 600 m from 1: same chain
           "way/4": (base[0] + (1600 + DECIDED_LINK_M + 20) * deg, base[1]),   # just beyond the link
           "way/5": (base[0] + (1600 + DECIDED_LINK_M + 20 + DECIDED_LINK_M - 20) * deg, base[1])}  # just inside
    res = mod.build([{"name": "Đường Chuỗi", "osm_ids": list(pts)}], fetch=_fake_fetch(pts, []),
                    sleep=lambda s: None)
    by = _clusters_by_ids(res["entries"]["Đường Chuỗi"])
    assert set(by) == {frozenset(["way/1", "way/2", "way/3"]), frozenset(["way/4", "way/5"])}, set(by)
    assert abs(by[frozenset(["way/1", "way/2", "way/3"])]["span_m"] - 1600) < 5


def test_c3_missing_ways_and_failed_batches_leave_only_what_was_found():
    mod = script()
    streets = [{"name": f"Đường Lô {k}", "osm_ids": [f"way/{k * 10 + j}" for j in range(2)]} for k in range(4)]
    points = {f"way/{k * 10 + j}": (16.0, 108.2 + j * 0.02) for k in range(4) for j in range(2)}
    del points["way/31"]
    res = mod.build(streets, fetch=_fake_fetch(points, [], fail_batches=(0,)), sleep=lambda s: None, batch_size=4)
    e = res["entries"]
    for name in ("Đường Lô 0", "Đường Lô 1"):                        # batch failed: nothing located
        assert not e[name].get("points") and not e[name].get("clusters"), e[name]
    assert set(e["Đường Lô 3"]["points"]) == {"way/30"} and e["Đường Lô 3"]["found"] == 1
    assert len(e["Đường Lô 2"]["clusters"]) == 2                    # 2.1 km apart


def test_c4_rerun_identical_and_file_round_trips_into_map_geo(tmp_path, monkeypatch):
    mod = script()
    streets = [{"name": ADV, "osm_ids": list(ADV_WAY_POINTS)}]
    a = mod.build(streets, fetch=_fake_fetch(ADV_WAY_POINTS, []), sleep=lambda s: None, now="T")
    b = mod.build(streets, fetch=_fake_fetch(ADV_WAY_POINTS, []), sleep=lambda s: None, now="T")
    assert a == b
    out = tmp_path / "street_spread.json"
    mod.write_spread(a, out)
    cities = need("geo.cities")
    g = need("geo.map_geo")
    real = cities.catalog_path
    monkeypatch.setattr(cities, "catalog_path",
                        lambda name, city=cities.DEFAULT_CITY: str(out) if name == "street_spread" else real(name, city))
    monkeypatch.setattr(g, "_SPREAD", None)
    try:
        t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Ngũ Hành Sơn"})
        assert t and t["level"] == "street" and near(t, ADV_DN), t
        assert g.resolve_map_target({"street": "45 An Dương Vương"}) is None
    finally:
        monkeypatch.setattr(g, "_SPREAD", None)


# ============================================================ D. contract with multicity1
def test_d1_load_catalog_is_unchanged():
    g = need("geo.map_geo")
    cat = g.load_catalog()
    assert set(cat) == {"admin_units", "streets", "projects_buildings", "ward_districts"}, set(cat)
    sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multicity1"))
    import golden_common as gc
    golden = json.loads((ROOT / "tests" / "acceptance" / "multicity1" / "golden_multicity1.json")
                        .read_text(encoding="utf-8"))
    assert gc.digest(cat) == golden["catalogues"]["map_geo.load_catalog"]


# ============================================================ E. the committed data file (the lane rebuilds it)
def _real_entries():
    cities = need("geo.cities")
    raw = json.loads(pathlib.Path(cities.catalog_path("street_spread")).read_text(encoding="utf-8"))
    return raw["entries"]


def test_e1_real_file_has_points_and_clusters_for_the_multi_way_streets():
    entries = _real_entries()
    g = need("geo.map_geo")
    multi = [e for e in g.load_catalog()["streets"] if len(e.get("osm_ids") or []) >= 2]
    ok = [e for e in multi if (entries.get(e["name"]) or {}).get("clusters")
          and len((entries[e["name"]].get("points") or {})) == entries[e["name"]]["found"]]
    assert len(ok) >= 0.95 * len(multi), (len(ok), len(multi))
    adv = _clusters_by_ids(entries[ADV])
    assert frozenset(["way/303448716", "way/303448717"]) in adv and frozenset(["way/33263790"]) in adv


@pytest.mark.parametrize("area", [{"district": "Sơn Trà"}, {"ward": "Ngũ Hành Sơn"}, {"district": "Ngũ Hành Sơn"},
                                  {"ward": "An Hải"}])
def test_e2_real_adv_in_da_nang_rings_the_da_nang_part(area):
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 An Dương Vương", **area})
    assert t and t["level"] == "street", (area, t)
    assert near(t, ADV_DN, 300), (area, t)
    assert not near(t, ADV_WRONG_MEAN, 3000)


def test_e3_real_adv_in_hoi_an_rings_the_hoi_an_part_and_no_area_gives_no_ring():
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 An Dương Vương", "ward": "Hội An Tây"})
    assert t and t["level"] == "street" and near(t, ADV_HA, 300), t
    assert g.resolve_map_target({"street": "45 An Dương Vương"}) is None


def test_e4_real_doan_khue_pair_is_told_apart():
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "45 Đoàn Khuê"})
    assert t and t["level"] == "street" and near(t, DK_G, 300), t
    t2 = g.resolve_map_target({"street": "45 Doãn Khuê"})
    assert t2 and t2["level"] == "street" and near(t2, DK_T, 300), t2


LE_DUAN_NEAR_HOA_CUONG = (16.066317, 108.2068443)   # way/624451501, nearest Lê Duẩn way to ward Hòa Cường (2.97 km)


def test_e5_real_long_road_gets_a_street_ring_on_the_way_nearest_the_ward():
    # Lê Duẩn: Đà Nẵng cluster 1 953 m long + same-name roads elsewhere (62 km). MAPFIX1 gave only the ward ring.
    g = need("geo.map_geo")
    t = g.resolve_map_target({"street": "7 Lê Duẩn", "ward": "Hòa Cường"})
    if LONG_CLUSTER_GETS_RING:
        assert t and t["level"] == "street" and near(t, LE_DUAN_NEAR_HOA_CUONG, 300), t
    else:
        assert t and t["level"] == "ward", t
    assert g.resolve_map_target({"street": "7 Lê Duẩn"}) is None
