"""B12MAP acceptance (round 0, written by the gate; rule R21: Codex must not edit it).

Spec: _task_b12map.md next to this file. Owner decisions: memory project-map-decisions-19-10
(19/10, "Bo sung 29/10" Q1-Q8, popup 29/10 lan 2).  Meaning, not whole sentences (G10).
Round 0b (G12): tightened against the spec; owner decisions of 29/10 applied (spec section 12).

Never touches the network: every test replaces map_render.http_get (the only network call)
and map_render._sleep.  Every DB test runs on a temporary SQLite file and a temporary PHOTO_DIR
(Harness of tests/acceptance/groupb).  Copy this file to tests/acceptance/b12map/ before round 1.
"""
import asyncio
import datetime
import importlib
import io
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
from contextlib import closing

# config reads BOT_DB_PATH once, so point it away from the real database before any import.
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="b12map_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "geo/locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402
from core import schema  # noqa: E402

OSM = "© OpenStreetMap contributors"


def need(name):
    """Import a module the lane must add; a missing module is a red AssertionError, not an ImportError."""
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"{name} does not exist on main yet ({exc})")


# --------------------------------------------------------------------------- catalog
def _unit(name, lat=None, lon=None, kind="ward"):
    d = {"name": name, "type": kind}
    if lat is not None:
        d["lat"], d["lon"] = lat, lon
    return d


CAT = {
    "admin_units": [
        _unit("Mỹ An", 16.040, 108.245),
        _unit("An Hải", 16.070, 108.236),
        _unit("Hải Châu", 16.0589, 108.2195),
        _unit("Hòa Bắc", kind="commune"),                       # no coordinates
    ],
    "streets": [
        {"name": "Đường Trần Test", "aliases": [], "lat": 16.040, "lon": 108.250},   # near Mỹ An
        {"name": "Trần Test", "aliases": [], "lat": 16.070, "lon": 108.230},         # near An Hải
        {"name": "Đường Duy Nhất", "aliases": [], "lat": 16.0551, "lon": 108.2411},
        {"name": "Đường Gần Nhau", "aliases": [], "lat": 16.0553, "lon": 108.2412},
        {"name": "Đường Xa", "aliases": [], "lat": 16.000, "lon": 108.200},
        {"name": "Xa", "aliases": [], "lat": 16.200, "lon": 108.200},
        {"name": "Đường Song Sinh", "aliases": [], "lat": 16.0600, "lon": 108.2300},   # twin entries ~110 m apart
        {"name": "Song Sinh", "aliases": [], "lat": 16.0610, "lon": 108.2300},
    ],
    "projects_buildings": [
        {"name": "Fiori Tower", "aliases": [], "lat": 16.0612, "lon": 108.2399},
        {"name": "Nobuilding Tower", "aliases": [], "lat": None, "lon": None},
        {"name": "Twin Tower", "aliases": [], "lat": 16.000, "lon": 108.200},
        {"name": "Twin Tower", "aliases": [], "lat": 16.050, "lon": 108.250},         # 5+ km apart
        {"name": "Same Tower", "aliases": [], "lat": 16.0700, "lon": 108.2300},
        {"name": "Same Tower", "aliases": [], "lat": 16.0701, "lon": 108.2301},       # ~15 m apart
    ],
    "ward_districts": {"Mỹ An": ["Ngũ Hành Sơn"], "An Hải": ["Sơn Trà"], "Hải Châu": ["Hải Châu"]},
}
for _b in CAT["projects_buildings"]:
    if _b["lat"] is None:
        del _b["lat"], _b["lon"]


def target(parsed, catalog=CAT):
    return need("geo.map_geo").resolve_map_target(parsed, catalog=catalog)


def ll(t):
    return (t["lat"], t["lon"])


# =============================================================== A. level rule (pure)
def test_a1_building_exact_gives_200m_rounded_center():
    t = target({"building_name": "Fiori Tower", "street": "45 Đường Duy Nhất", "ward": "Mỹ An"})
    assert t["level"] == "building" and t["radius_m"] == 200
    assert ll(t) == (16.061, 108.24)


def test_a1b_building_match_ignores_case_and_accents():
    t = target({"building_name": "fiori  tower".replace("  ", " ")})
    assert t and t["level"] == "building"
    t2 = target({"building_name": "FIORI TOWER"})
    assert t2 and t2["level"] == "building"


def test_a2_building_only_exact_never_substring():
    base = {"street": "45 Đường Duy Nhất"}
    for name in ("Fiori", "Fiori Tower Block B", "Tower"):
        t = target(dict(base, building_name=name))
        assert t["level"] == "street", name          # fell to the street, did not guess a building
        assert ll(t) == (16.055, 108.241)


def test_a3_building_without_coordinates_is_ignored():
    t = target({"building_name": "Nobuilding Tower", "street": "45 Đường Duy Nhất"})
    assert t["level"] == "street"


def test_a4_building_name_in_two_far_places_is_ambiguous_but_close_duplicates_are_one():
    t = target({"building_name": "Twin Tower", "street": "45 Đường Duy Nhất"})
    assert t["level"] == "street"                     # ambiguous -> next level, no guess
    t2 = target({"building_name": "Same Tower"})
    assert t2["level"] == "building" and ll(t2) == (16.07, 108.23)


def test_a5_street_gives_300m_and_strips_house_number_and_prefix():
    for text in ("12A Đường Duy Nhất", "Duy Nhất", "K12/3 duy nhat", "5/7 Đường Duy Nhất"):
        t = target({"street": text})
        assert t["level"] == "street" and t["radius_m"] == 300, text
        assert ll(t) == (16.055, 108.241), text


def test_a6_duplicate_street_name_is_chosen_by_ward_or_district():
    assert ll(target({"street": "3 Trần Test", "ward": "Mỹ An"})) == (16.04, 108.25)
    assert ll(target({"street": "3 Trần Test", "ward": "An Hải"})) == (16.07, 108.23)
    # only the old district is known: its wards give the reference points
    assert ll(target({"street": "3 Trần Test", "district": "Sơn Trà"})) == (16.07, 108.23)
    assert ll(target({"street": "3 Trần Test", "district": "Ngũ Hành Sơn"})) == (16.04, 108.25)


def test_a7_ambiguous_street_never_guesses_and_falls_to_ward_or_nothing():
    assert target({"street": "3 Trần Test"}) is None                      # 4 km apart, no reference
    far = target({"street": "3 Đường Xa", "ward": "Mỹ An"})                # candidates > 6 km away
    assert far["level"] == "ward" and far["radius_m"] == 1000
    assert target({"street": "3 Đường Xa"}) is None
    near = target({"street": "3 Đường Song Sinh"})          # two entries ~110 m apart, no reference: the first
    assert near["level"] == "street" and ll(near) == (16.06, 108.23)
    assert ll(target({"street": "3 Song Sinh", "ward": "Mỹ An"})) == (16.06, 108.23)   # nearest to the ward point


def test_a8_ward_only_gives_1000m_and_ward_without_coordinates_gives_nothing():
    t = target({"ward": "An Hải"})
    assert t["level"] == "ward" and t["radius_m"] == 1000 and ll(t) == (16.07, 108.236)
    assert target({"ward": "Hòa Bắc"}) is None
    assert target({"ward": "Phường Không Có"}) is None                      # not in the catalog
    t2 = target({"street": "45", "ward": "An Hải"})                         # a house number alone is no street name
    assert t2["level"] == "ward" and t2["radius_m"] == 1000


def test_a9_only_the_old_district_gives_no_map_even_when_it_shares_a_ward_name():
    assert target({"district": "Hải Châu"}) is None
    assert target({"district": "Hải Châu", "ward": None}) is None
    assert target({"district": "Sơn Trà"}) is None
    assert target({}) is None


def test_a10_location_the_bot_only_guessed_waits_for_the_broker():
    full = {"building_name": "Fiori Tower", "street": "45 Đường Duy Nhất", "ward": "Mỹ An", "district": "Ngũ Hành Sơn"}
    assert target(dict(full, guessed_fields=["district"])) is None
    assert target(dict(full, guessed_fields=["ward"])) is None
    assert target(dict(full, guessed_fields=["district", "ward"])) is None
    assert target(dict(full, guessed_fields=[]))["level"] == "building"      # confirmed -> drawn
    assert target(full)["level"] == "building"


def test_a11_center_is_rounded_to_3_decimals_and_key_follows_it():
    g = need("geo.map_geo")
    a = target({"street": "1 Đường Duy Nhất"})
    b = target({"street": "1 Đường Gần Nhau"})                              # 0.0002 deg apart
    for t in (a, b):
        assert round(t["lat"], 3) == t["lat"] and round(t["lon"], 3) == t["lon"]
    assert g.map_src_key(a) == g.map_src_key(b)
    assert g.map_src_key(a) != g.map_src_key(target({"building_name": "Fiori Tower"}))
    assert g.map_src_key(a) != g.map_src_key(dict(a, level="ward", radius_m=1000))
    assert g.map_src_key(None) is None
    assert g.round_center(16.04162, 108.21753) == (16.042, 108.218)
    assert g.LEVEL_RADIUS_M == {"building": 200, "street": 300, "ward": 1000}


def test_a12_google_maps_url_uses_the_rounded_center():
    g = need("geo.map_geo")
    t = {"level": "ward", "lat": 16.042, "lon": 108.218, "radius_m": 1000}
    assert g.google_maps_url(t) == "https://www.google.com/maps/search/?api=1&query=16.042,108.218"


def _row_max(rows, field):
    return next((r["max"] for r in rows if r["field"] == field), 0)


def test_a13_hint_asks_the_building_for_apartments_and_the_street_for_houses():
    g = need("geo.map_geo")
    # Owner popup 29/10: apartment asks the BUILDING NAME, house/villa asks the STREET.
    # Points are the existing quality_rows values (measured on 52859c8: building_name 7 for
    # apartment/studio, street 10 for house/villa); nothing is invented.
    cases = (("apartment", "add_building", "building_name", 7, ("toà", "tòa")),
             ("studio", "add_building", "building_name", 7, ("toà", "tòa")),
             ("house", "add_street", "street", 10, ("đường",)),
             ("villa", "add_street", "street", 10, ("đường",)))
    for ptype, kind, field, expected, words in cases:
        parsed = {"district": "Sơn Trà", "bedrooms": 2, "property_type": ptype}
        rows = schema.quality_rows(dict(parsed, status="submitted"), 0)
        assert _row_max(rows, field) == expected           # guards the premise of this test
        hint = g.map_hint(parsed, catalog=CAT, quality_rows=rows)
        assert hint["kind"] == kind and hint["field"] == field, ptype
        assert hint["points"] == expected, ptype
        assert any(w in hint["text"].lower() for w in words), ptype
        assert not [r for r in rows if "map" in r["field"]]          # no new quality row
    # points come from the rows it is given, not from a constant
    assert g.map_hint({"district": "Sơn Trà", "property_type": "apartment"}, catalog=CAT,
                      quality_rows=[{"field": "building_name", "max": 3}])["points"] == 3
    assert g.map_hint({"district": "Sơn Trà", "property_type": "house"}, catalog=CAT,
                      quality_rows=[])["points"] == 0


def test_a13a_hint_only_when_the_asked_field_is_empty_and_no_ring_exists():
    g = need("geo.map_geo")
    rows_a = schema.quality_rows({"property_type": "apartment", "status": "submitted"}, 0)
    rows_h = schema.quality_rows({"property_type": "house", "status": "submitted"}, 0)
    # a ring exists -> no hint
    assert g.map_hint({"ward": "An Hải", "property_type": "apartment"}, catalog=CAT, quality_rows=rows_a) is None
    assert g.map_hint({"street": "5 Đường Duy Nhất", "property_type": "house"}, catalog=CAT, quality_rows=rows_h) is None
    # typed but not in the catalog -> nothing more to ask
    assert g.map_hint({"district": "Sơn Trà", "street": "9 Đường Lạ", "property_type": "house"},
                      catalog=CAT, quality_rows=rows_h) is None
    assert g.map_hint({"district": "Sơn Trà", "building_name": "Tòa Lạ", "property_type": "apartment"},
                      catalog=CAT, quality_rows=rows_a) is None
    # apartment with a street the catalog lacks but no building: still asks the building
    h1 = g.map_hint({"district": "Sơn Trà", "street": "9 Đường Lạ", "property_type": "apartment"},
                    catalog=CAT, quality_rows=rows_a)
    assert h1["kind"] == "add_building"
    # house with a building typed but no street: asks the street
    h2 = g.map_hint({"district": "Sơn Trà", "building_name": "Tòa Lạ", "property_type": "house"},
                    catalog=CAT, quality_rows=rows_h)
    assert h2["kind"] == "add_street"
    # a house number alone is not a street name
    h3 = g.map_hint({"district": "Sơn Trà", "street": "45", "property_type": "house"},
                    catalog=CAT, quality_rows=rows_h)
    assert h3["kind"] == "add_street"


def test_a13b_guessed_area_hint_asks_to_confirm_not_to_type_a_street():
    g = need("geo.map_geo")
    hint = g.map_hint({"district": "Sơn Trà", "street": "45 Đường Duy Nhất", "guessed_fields": ["district"]},
                      catalog=CAT, quality_rows=[])
    assert hint["kind"] == "confirm_area" and "xác nhận" in hint["text"].lower()
    for ptype in ("apartment", "house"):
        for gf in (["ward"], ["district", "ward"]):
            hh = g.map_hint({"ward": "An Hải", "building_name": "Fiori Tower", "property_type": ptype,
                             "guessed_fields": gf}, catalog=CAT, quality_rows=[])
            assert hh["kind"] == "confirm_area", (ptype, gf)


# --------------------------------------------------------------- A14. real catalog smoke
def test_a14_ward_with_coordinates_from_the_real_catalog():
    t = need("geo.map_geo").resolve_map_target({"ward": "Hòa Cường"})
    assert t["level"] == "ward" and ll(t) == (16.042, 108.218)               # data: 16.0416286, 108.2175304


def test_a14_building_from_the_real_catalog():
    t = need("geo.map_geo").resolve_map_target({"building_name": "Adina Hotel"})
    assert t["level"] == "building" and ll(t) == (16.071, 108.237)           # data: 16.0709841, 108.2367545


def test_a14_single_street_from_the_real_catalog():
    # MAPFIX1 08/11: Nguyễn Văn Thoại (ways 1 083 m apart) lost its street ring; Lê Quang Đạo (610 m) keeps one
    t = need("geo.map_geo").resolve_map_target({"street": "45 Lê Quang Đạo", "district": "Ngũ Hành Sơn"})
    assert t["level"] == "street" and ll(t) == (16.049, 108.246)             # data: 16.0494679, 108.2457452


def test_a14_duplicate_street_name_uses_the_ward_in_the_real_catalog():
    g = need("geo.map_geo")
    # MAPFIX1 08/11: the Lê Duẩn ways lie 62 km apart (same name in other towns).  MAPFIX2 08/11 picks the
    # Đà Nẵng part near the ward/district (exact point: tests/acceptance/mapfix2 test_e5); no area -> no map.
    for area in ({"ward": "Hòa Cường"}, {"district": "Hải Châu"}):
        t = g.resolve_map_target({"street": "7 Lê Duẩn", **area})
        assert t and t["level"] in ("street", "ward") and 16.03 < t["lat"] < 16.09 and 108.18 < t["lon"] < 108.24, t
    assert g.resolve_map_target({"street": "7 Lê Duẩn"}) is None


# B (tile render), C (stored map service, jobs) and D (/s/ OSM credit) were removed by GMAP 08/11/2026:
# the map is now a signed Google Maps Static URL built per view (tests/acceptance/gmap/test_gmap.py).
# Section A (location level rules + hints) is unchanged and stays here.
