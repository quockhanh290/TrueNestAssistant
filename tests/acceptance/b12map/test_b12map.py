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
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402
import schema  # noqa: E402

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
    return need("map_geo").resolve_map_target(parsed, catalog=catalog)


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
    g = need("map_geo")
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
    g = need("map_geo")
    t = {"level": "ward", "lat": 16.042, "lon": 108.218, "radius_m": 1000}
    assert g.google_maps_url(t) == "https://www.google.com/maps/search/?api=1&query=16.042,108.218"


def _row_max(rows, field):
    return next((r["max"] for r in rows if r["field"] == field), 0)


def test_a13_hint_asks_the_building_for_apartments_and_the_street_for_houses():
    g = need("map_geo")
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
    g = need("map_geo")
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
    g = need("map_geo")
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
    t = need("map_geo").resolve_map_target({"ward": "Hòa Cường"})
    assert t["level"] == "ward" and ll(t) == (16.042, 108.218)               # data: 16.0416286, 108.2175304


def test_a14_building_from_the_real_catalog():
    t = need("map_geo").resolve_map_target({"building_name": "Adina Hotel"})
    assert t["level"] == "building" and ll(t) == (16.071, 108.237)           # data: 16.0709841, 108.2367545


def test_a14_single_street_from_the_real_catalog():
    t = need("map_geo").resolve_map_target({"street": "45 Nguyễn Văn Thoại", "district": "Sơn Trà"})
    assert t["level"] == "street" and ll(t) == (16.055, 108.242)             # data: 16.0548, 108.242


def test_a14_duplicate_street_name_uses_the_ward_in_the_real_catalog():
    g = need("map_geo")
    t = g.resolve_map_target({"street": "7 Lê Duẩn", "ward": "Hòa Cường"})   # entries 25 km apart
    assert t["level"] == "street" and ll(t) == (16.051, 108.229)
    t2 = g.resolve_map_target({"street": "7 Lê Duẩn", "district": "Hải Châu"})
    assert t2["level"] == "street" and ll(t2) == (16.051, 108.229)
    assert g.resolve_map_target({"street": "7 Lê Duẩn"}) is None


# =============================================================== B. render (fake network)
def _png(color=(200, 220, 200), size=(256, 256)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


class Net:
    def __init__(self):
        self.calls = []
        self.sleeps = []
        self.fail = None
        self.fail_after = 0          # the network works for this many calls, then `fail` applies

    def get(self, url, headers=None, timeout=None):
        self.calls.append({"url": url, "headers": dict(headers or {})})
        if len(self.calls) <= self.fail_after:
            return _png()
        if self.fail == "raise":
            raise OSError("network down")
        if self.fail == "429":
            raise OSError("HTTP 429")
        if self.fail == "garbage":
            return b"not a png"
        return _png()


@pytest.fixture
def net(monkeypatch, tmp_path):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    n = Net()
    mr = need("map_render")
    monkeypatch.setattr(mr, "http_get", n.get)
    monkeypatch.setattr(mr, "_sleep", lambda s: n.sleeps.append(s))
    return n


STREET_T = {"level": "street", "lat": 16.055, "lon": 108.241, "radius_m": 300}


@pytest.mark.parametrize("level,radius,zoom", [("building", 200, "17"), ("street", 300, "16"), ("ward", 1000, "14")])
def test_b1_tiles_come_from_osm_with_our_own_user_agent(net, level, radius, zoom):
    mr = need("map_render")
    assert mr.render_map_image(dict(STREET_T, level=level, radius_m=radius))
    assert net.calls
    for call in net.calls:
        m = re.fullmatch(r"https://tile\.openstreetmap\.org/(\d+)/(\d+)/(\d+)\.png", call["url"])
        assert m, call["url"]
        assert m.group(1) == zoom                       # spec ZOOM per level
        ua = call["headers"].get("User-Agent", "")
        assert "TrueNest" in ua and "python" not in ua.lower() and "urllib" not in ua.lower()
    assert "TrueNest" in mr.USER_AGENT


def test_b2_at_most_nine_tiles_and_a_second_render_hits_the_cache(net):
    mr = need("map_render")
    assert mr.render_map_image(STREET_T)
    first = len(net.calls)
    assert 1 <= first <= 9
    assert mr.render_map_image(STREET_T)
    assert len(net.calls) == first                      # tiles kept on disk (OSM asks for >= 7 days)


def test_b2b_tiles_older_than_seven_days_are_fetched_again(net):
    import time
    import photos
    mr = need("map_render")
    assert mr.render_map_image(STREET_T)
    first = len(net.calls)
    tiles = list((pathlib.Path(photos.get_photo_dir()) / "_tiles").glob("*.png"))
    assert len(tiles) == first >= 1
    young = time.time() - 6 * 86400
    for t in tiles:
        os.utime(t, (young, young))
    assert mr.render_map_image(STREET_T)
    assert len(net.calls) == first                      # 6 days old: still reused
    old = time.time() - 8 * 86400
    for t in tiles:
        os.utime(t, (old, old))
    assert mr.render_map_image(STREET_T)
    assert len(net.calls) == 2 * first                  # 8 days old: refreshed


BASE = (200, 220, 200)                                 # colour of every fake tile (see _png)


@pytest.mark.parametrize("level,radius,zoom", [("building", 200, 17), ("street", 300, 16), ("ward", 1000, 14)])
def test_b3_image_has_ring_of_the_right_size_and_the_osm_credit_drawn_in_it(net, level, radius, zoom):
    import math
    from PIL import Image
    mr = need("map_render")
    assert mr.OSM_ATTRIBUTION == OSM
    t = dict(STREET_T, level=level, radius_m=radius)
    img = Image.open(io.BytesIO(mr.render_map_image(t))).convert("RGB")
    w, h = img.size
    assert (w, h) == (640, 400)
    assert {img.getpixel((x, y)) for x in range(0, 40) for y in range(0, 40)} == {BASE}   # nothing drawn there
    # ring crosses the middle row at radius_m / (metres per pixel) from the center
    mpp = 156543.03392 * math.cos(math.radians(t["lat"])) / 2 ** zoom
    expected = radius / mpp
    left = next((x for x in range(0, w // 2) if img.getpixel((x, h // 2)) != BASE), None)
    assert left is not None
    assert abs((w / 2 - left) - expected) <= 6, (left, expected)
    run = 0
    for x in range(left, w // 2):                       # outline at least 3 px thick
        if img.getpixel((x, h // 2)) == BASE:
            break
        run += 1
    assert run >= 3
    ring = img.getpixel((left + 1, h // 2))
    assert sum(abs(a - b) for a, b in zip(ring, BASE)) >= 120      # colour distinct from the map
    assert any(img.getpixel((x, h // 2)) != BASE for x in range(w // 2 + 1, w))   # right side too
    corner = [img.getpixel((x, y)) for x in range(w - 220, w) for y in range(h - 24, h)]
    assert len(set(corner)) >= 2 and sum(1 for p in corner if p != BASE) > 40      # credit box + text


@pytest.mark.parametrize("mode", ["raise", "429", "garbage"])
def test_b4_a_failed_tile_means_no_map_and_never_an_exception(net, mode):
    mr = need("map_render")
    net.fail = mode
    assert mr.render_map_image(STREET_T) is None
    net.fail = None                                     # a bad answer must not stay cached as a good tile
    assert mr.render_map_image(STREET_T)


def test_b4b_one_missing_tile_in_the_middle_means_no_map(net):
    mr = need("map_render")
    net.fail, net.fail_after = "raise", 3
    assert mr.render_map_image(STREET_T) is None


def test_b5_stored_map_file_is_served_by_the_existing_media_rule(net):
    mr = need("map_render")
    import photos
    png = _png()
    url = mr.store_map_image(png, "street:16.055:108.242:300")
    assert url.startswith("/media/")
    name = url[len("/media/"):]
    assert photos.is_safe_local_photo_name(name)
    import hashlib
    assert name == hashlib.sha256(b"street:16.055:108.242:300").hexdigest()[:32] + ".png"
    assert (pathlib.Path(photos.get_photo_dir()) / name).read_bytes() == png
    assert mr.store_map_image(png, "street:16.055:108.242:300") == url
    assert mr.store_map_image(png, "ward:16.042:108.218:1000") != url
    assert not [n for n in os.listdir(photos.get_photo_dir()) if n.endswith(".thumb.jpg")]   # no thumbnail


def test_b6_tile_requests_are_spaced_not_a_burst(net):
    mr = need("map_render")
    assert mr.render_map_image(dict(STREET_T, lat=16.2, lon=108.3))
    assert len(net.calls) >= 2
    assert len(net.sleeps) == len(net.calls) - 1
    assert all(s >= 0.25 for s in net.sleeps)


# =============================================================== C. service with the database
@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.fixture
def svc(h, net):
    return need("map_service")


def _parsed(lid):
    return db.get_listing(lid)["parsed"]


def _detail(h, lid):
    code, body = h.web("GET", "/api/listing/" + lid)
    assert code == 200, body
    return body


def _media_status(h, url):
    import http.client
    conn = http.client.HTTPConnection("127.0.0.1", h._port(), timeout=30)
    try:
        conn.request("GET", url)
        resp = conn.getresponse()
        return resp.status, resp.read()
    finally:
        conn.close()


def test_c1_drawn_map_reaches_the_mini_app_payload_and_the_media_route(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    res = svc.refresh_listing_map(lid)
    assert res["status"] == "drawn"
    assert 1 <= len(net.calls) <= 9
    stored = _parsed(lid)["map"]
    assert {"url", "level", "lat", "lon", "radius_m", "built_at", "src_key"} <= set(stored)
    m = _detail(h, lid)["map"]
    assert m["level"] == "street" and m["radius_m"] == 300
    assert m["attribution"] == OSM
    assert "gần đúng" in m["label"].lower()
    assert m["maps_url"] == "https://www.google.com/maps/search/?api=1&query=16.055,108.242"
    assert "lat" not in m and "lon" not in m
    code, body = _media_status(h, m["url"])
    assert code == 200 and body[:8] == b"\x89PNG\r\n\x1a\n"


def test_c1b_a_second_refresh_with_the_same_key_does_no_network(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    assert svc.refresh_listing_map(lid)["status"] == "drawn"
    calls = len(net.calls)
    assert svc.refresh_listing_map(lid)["status"] == "unchanged"
    assert len(net.calls) == calls


def test_c1c_map_file_of_the_same_key_is_shared_by_two_listings(h, svc, net):
    a = h.listing(street="45 Nguyễn Văn Thoại")
    b = h.listing(street="9 Nguyễn Văn Thoại")
    svc.refresh_listing_map(a)
    calls = len(net.calls)
    assert svc.refresh_listing_map(b)["status"] == "drawn"
    assert len(net.calls) == calls                       # same key: no new tile request
    assert _parsed(a)["map"]["url"] == _parsed(b)["map"]["url"]


def test_c2_the_map_is_not_a_photo_and_changes_no_score(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    before = _detail(h, lid)
    raw_before = db.get_listing(lid)
    svc.refresh_listing_map(lid)
    after = _detail(h, lid)
    assert after["map"]
    for key in ("photo_count", "quality_score", "photos", "photo_urls", "quality_rows", "quality_missing"):
        assert after[key] == before[key], key
    raw_after = db.get_listing(lid)
    for col in ("photos", "photo_file_ids", "photo_urls"):
        assert raw_after[col] == raw_before[col], col
    assert after["map"]["url"] not in str(after["photos"]) + str(after["photo_urls"])
    assert not [r for r in after["quality_rows"] if "map" in r["field"]]


def test_c3_saving_never_touches_the_network_and_a_failed_draw_leaves_the_listing_fine(h, svc, net):
    net.fail = "raise"
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    db.update_listing_field(lid, "description", "Căn đẹp " + "x" * 60)        # a normal save
    db.update_listing_field(lid, "street", "9 Nguyễn Văn Thoại")
    assert net.calls == []                                # saving is network free (spec section 6)
    res = svc.refresh_listing_map(lid)
    assert res["status"] == "failed"
    row = db.get_listing(lid)
    assert row["status"] == "submitted" and "map" not in row["parsed"]
    assert row["parsed"]["street"] == "9 Nguyễn Văn Thoại"
    assert _detail(h, lid)["map"] is None                 # no map, but the page loads
    net.fail = None
    assert svc.refresh_listing_map(lid)["status"] == "drawn"                   # retried later


def test_c4_after_a_location_edit_the_old_ring_is_never_shown(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    svc.refresh_listing_map(lid)
    old = _detail(h, lid)["map"]
    db.update_listing_field(lid, "street", "9 Châu Thị Vĩnh Tế")
    assert _detail(h, lid)["map"] is None                 # stale key -> hidden until redrawn
    assert svc.refresh_listing_map(lid)["status"] == "drawn"
    new = _detail(h, lid)["map"]
    assert new and new["url"] != old["url"]
    assert new["maps_url"] != old["maps_url"]


def test_c5_guessed_location_is_not_drawn_until_confirmed(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại", guessed_fields=["district"])
    assert svc.refresh_listing_map(lid)["status"] == "skipped"
    assert net.calls == [] and "map" not in _parsed(lid)
    d = _detail(h, lid)
    assert d["map"] is None and d["map_hint"]["kind"] == "confirm_area"
    parsed = dict(_parsed(lid))
    parsed.pop("guessed_fields")
    db.update_listing(lid, parsed=parsed)
    assert svc.refresh_listing_map(lid)["status"] == "drawn"


def test_c6_only_a_district_means_no_map_and_asks_an_apartment_for_the_building(h, svc, net):
    lid = h.listing(district="Hải Châu")                  # same text as a ward, but it is the old district
    assert svc.refresh_listing_map(lid)["status"] == "skipped"
    assert net.calls == []
    d = _detail(h, lid)
    assert d["map"] is None
    hint = d["map_hint"]
    building_max = next(r["max"] for r in d["quality_rows"] if r["field"] == "building_name")
    assert building_max == 7
    assert hint["kind"] == "add_building" and hint["field"] == "building_name" and hint["points"] == building_max
    assert any(w in hint["text"].lower() for w in ("toà", "tòa"))


def test_c6a_for_a_house_the_hint_asks_the_street_and_repeats_its_points(h, svc, net):
    lid = h.listing(district="Hải Châu", property_type="house")
    d = _detail(h, lid)
    street_max = next(r["max"] for r in d["quality_rows"] if r["field"] == "street")
    assert street_max == 10
    assert d["map_hint"]["kind"] == "add_street" and d["map_hint"]["points"] == 10
    assert "đường" in d["map_hint"]["text"].lower()


def test_c6b_no_hint_when_a_map_exists(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    svc.refresh_listing_map(lid)
    assert _detail(h, lid)["map_hint"] is None


def test_c7_a_map_write_does_not_look_like_a_broker_edit(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    before = db.get_listing(lid)
    svc.refresh_listing_map(lid)
    after = db.get_listing(lid)
    assert after["parsed"].get("map")
    for col in ("updated_at", "confirmed_at", "status", "missing_fields"):
        assert after.get(col) == before.get(col), col
    assert {k: v for k, v in after["parsed"].items() if k != "map"} == before["parsed"]


def test_c8_batch_respects_the_cap_and_skips_deleted_listings(h, svc, net):
    wards = ["Hòa Cường", "Hải Châu", "Thanh Khê", "An Hải", "Sơn Trà"]
    ids = [h.listing(district=None, ward=w) for w in wards]
    gone = h.listing(district=None, ward="Hòa Khánh Bắc", status="deleted")
    first = svc.run_map_batch(3)
    assert first["drawn"] == 3
    assert len(net.calls) <= 9 * 3
    second = svc.run_map_batch(3)
    assert second["drawn"] == 2
    third = svc.run_map_batch(3)
    assert third["drawn"] == 0
    assert sum(1 for i in ids if _parsed(i).get("map")) == 5
    assert "map" not in _parsed(gone)
    assert (svc.TICK_LIMIT, svc.NIGHTLY_LIMIT) == (5, 40)             # owner popup 29/10


def test_c8c_every_status_except_deleted_is_drawn_rented_included(h, svc, net):
    rented = h.listing(district=None, ward="Hòa Cường", status="rented")
    unsure = h.listing(district=None, ward="Hải Châu", status="uncertain")
    deleted = h.listing(district=None, ward="An Hải", status="deleted")
    assert svc.run_map_batch(10)["drawn"] == 2
    assert _parsed(rented).get("map") and _parsed(unsure).get("map")
    assert "map" not in _parsed(deleted)


def test_c8d_newest_first_and_skipped_rows_do_not_use_the_limit(h, svc, net):
    old = h.listing(district=None, ward="Hòa Cường")
    mid = h.listing(district=None, ward="Hải Châu")
    new = h.listing(district=None, ward="An Hải")
    skips = [h.listing(district="Sơn Trà") for _ in range(4)]
    h.set_confirmed(old, 30)
    h.set_confirmed(mid, 20)
    h.set_confirmed(new, 10)
    res = svc.run_map_batch(2)
    assert res["drawn"] == 2 and res["skipped"] == 4
    assert _parsed(new).get("map") and _parsed(mid).get("map") and "map" not in _parsed(old)
    assert all("map" not in _parsed(i) for i in skips)
    assert svc.run_map_batch(2)["drawn"] == 1 and _parsed(old).get("map")


def test_c8e_a_failed_draw_is_counted_and_retried_by_the_next_batch(h, svc, net):
    lid = h.listing(district=None, ward="Hòa Cường")
    net.fail = "raise"
    res = svc.run_map_batch(5)
    assert res["failed"] == 1 and res["drawn"] == 0
    net.fail = None
    assert svc.run_map_batch(5)["drawn"] == 1
    assert _parsed(lid).get("map")


def test_c8f_refresh_removes_a_map_that_no_longer_applies_and_never_raises(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    assert svc.refresh_listing_map(lid)["status"] == "drawn"
    parsed = dict(_parsed(lid))                          # the location is now only a guess: the ring must go
    parsed.pop("map")
    parsed["guessed_fields"] = ["district"]
    db.update_listing(lid, parsed=parsed)
    assert svc.refresh_listing_map(lid)["status"] == "skipped"
    assert "map" not in _parsed(lid)
    lid2 = h.listing(street="45 Nguyễn Văn Thoại")       # a failed redraw must not keep the old ring either
    svc.refresh_listing_map(lid2)
    db.update_listing_field(lid2, "street", "9 Châu Thị Vĩnh Tế")
    net.fail = "raise"
    assert svc.refresh_listing_map(lid2)["status"] == "failed"
    assert "map" not in _parsed(lid2)
    assert svc.refresh_listing_map("no-such-listing") == {"status": "missing"}


def test_c8g_a_vanished_file_is_never_shown_and_is_drawn_again(h, svc, net):
    import photos
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    svc.refresh_listing_map(lid)
    name = _parsed(lid)["map"]["url"][len("/media/"):]
    (pathlib.Path(photos.get_photo_dir()) / name).unlink()
    assert _detail(h, lid)["map"] is None
    assert svc.refresh_listing_map(lid)["status"] == "drawn"
    assert _detail(h, lid)["map"]


def test_c8b_batch_redraws_a_listing_whose_location_changed(h, svc, net):
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    svc.run_map_batch(5)
    first = _parsed(lid)["map"]["src_key"]
    db.update_listing_field(lid, "street", "9 Châu Thị Vĩnh Tế")
    assert svc.run_map_batch(5)["drawn"] == 1
    assert _parsed(lid)["map"]["src_key"] != first


def test_c9_bot_registers_a_five_minute_tick_and_a_night_job_after_the_backup(monkeypatch):
    import bot
    fm = need("feat_maps")
    from db import vntime

    class Q:
        def __init__(self):
            self.repeating, self.daily = [], []

        def run_repeating(self, cb, **kw):
            self.repeating.append((cb, kw))

        def run_daily(self, cb, **kw):
            self.daily.append((cb, kw))

    class App:
        job_queue = Q()

    bot.register_jobs(App)
    tick = [x for x in App.job_queue.repeating if x[1].get("name") == "map_tick"]
    night = [x for x in App.job_queue.daily if x[1].get("name") == "map_nightly"]
    assert len(tick) == 1 and tick[0][0] is fm.map_tick_job and tick[0][1]["interval"] == 300
    assert len(night) == 1 and night[0][0] is fm.map_nightly_job
    t = night[0][1]["time"]
    assert t.tzinfo is vntime.VN_TZ or str(t.tzinfo) == str(vntime.VN_TZ)
    assert datetime.time(3, 0) < t.replace(tzinfo=None) <= datetime.time(4, 0)   # after the 03:00 backup


def test_c10_jobs_use_the_shared_batch_and_swallow_every_error(monkeypatch):
    fm = need("feat_maps")
    ms = need("map_service")
    seen = []

    def boom(limit, **kw):
        seen.append(limit)
        raise RuntimeError("tiles down")

    monkeypatch.setattr(ms, "run_map_batch", boom)
    asyncio.run(fm.map_tick_job())
    asyncio.run(fm.map_nightly_job())
    assert seen == [ms.TICK_LIMIT, ms.NIGHTLY_LIMIT]


def test_c11_q7_the_bot_never_sends_a_map_and_maps_stay_on_this_machine():
    own = {"map_geo.py", "map_render.py", "map_service.py", "feat_maps.py"}
    for f in sorted(ROOT.glob("*.py")):
        if f.name in own or f.name.startswith("test"):
            continue
        src = f.read_text(encoding="utf-8", errors="ignore")
        for bad in ("map_render", "map_service", "render_map_image", "store_map_image",
                    "public_map_payload", "broker_map_payload"):
            assert bad not in src, f"{f.name} mentions {bad}: the bot must not use the map (Q7)"
    bot_src = (ROOT / "bot.py").read_text(encoding="utf-8")
    assert "map_geo" not in bot_src                      # bot.py may only register the two jobs of feat_maps
    for line in bot_src.splitlines():
        if re.search(r"send_photo|send_media_group|reply_photo|InputMedia", line):
            assert "map" not in line.lower(), line
    assert "map_" not in (ROOT / "feat_sendclient.py").read_text(encoding="utf-8")
    for name in sorted(own):                             # local only: no R2 / cloud storage (owner popup 29/10)
        p = ROOT / name
        assert p.exists(), f"{name} does not exist on main yet"
        assert not re.search(r"\b(r2|boto3|s3)\b", p.read_text(encoding="utf-8"), re.I), name


def test_c12_map_modules_keep_their_layers():
    geo, svc_p = ROOT / "map_geo.py", ROOT / "map_service.py"
    assert geo.exists() and svc_p.exists(), "map modules do not exist on main yet"
    gsrc, ssrc = geo.read_text(encoding="utf-8"), svc_p.read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(telegram|webapp|map_render|requests|urllib|httpx|PIL)", gsrc, re.M)
    assert not re.search(r"^\s*(import|from)\s+(telegram|requests|urllib|httpx)", ssrc, re.M)
    assert "http_get(" not in ssrc                       # the network door is map_render only


# =============================================================== D. public page /s/
@pytest.fixture
def share(h, net, monkeypatch):
    need("map_service")
    from webapp import share as public_share
    import translate
    monkeypatch.setattr(translate, "schedule_listing_translation", lambda *a, **k: None)
    return public_share


def _web_photos(lid):
    """Three photos with a web url so /s/ renders them (telegram-only photos are not rendered)."""
    entries = [{"id": f"p{i}", "telegram_file_id": None, "web_url": "/media/%032x.jpg" % (i + 1)}
               for i in range(3)]
    db.update_listing(lid, photos=entries)


def _page(share_mod, lid, lang="vi"):
    token = db.create_share_page(OWNER, [lid], lang=lang)
    html, code = share_mod.render_share_page(token)
    assert code == 200
    return html


def test_d1_public_page_shows_the_street_ring_without_coordinates(h, share, net):
    ms = need("map_service")
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    _web_photos(lid)
    ms.refresh_listing_map(lid)
    url = _parsed(lid)["map"]["url"]
    html = _page(share, lid)
    assert url in html
    assert 'data-map-level="street"' in html            # exact level the listing has, not the ward
    assert "OpenStreetMap contributors" in html
    assert "gần đúng" in html.lower()
    # owner popup 29/10: /s/ HAS a Google Maps button on the ROUNDED center, and nothing more precise
    flat = html.replace("&amp;", "&")
    assert "https://www.google.com/maps/search/?api=1&query=16.055,108.242" in flat
    anchor = re.search(r"<a\b[^>]*google\.com/maps[^>]*>", html)
    assert anchor and "noopener" in anchor.group(0)
    assert not re.search(r"1[06]\.\d{4,}", html)         # no coordinate with 4+ decimals anywhere
    assert flat.count("16.055") == 1                     # only inside that link
    assert "Nguyễn Văn Thoại" not in html               # street name stays hidden, as before
    assert html.count('alt="Ảnh') == 3                  # the map is not one of the photos


def test_d2_public_level_follows_the_listing_building_street_ward(h, share, net):
    ms = need("map_service")
    cases = [({"building_name": "Adina Hotel"}, "building"),
             ({"street": "45 Nguyễn Văn Thoại"}, "street"),
             ({"district": None, "ward": "Hòa Cường"}, "ward")]
    for over, level in cases:
        lid = h.listing(**over)
        ms.refresh_listing_map(lid)
        assert f'data-map-level="{level}"' in _page(share, lid), level


def test_d3_listing_without_a_map_shows_no_map_block(h, share, net):
    lid = h.listing(district="Hải Châu")
    _web_photos(lid)
    html = _page(share, lid)
    assert "OpenStreetMap" not in html and "data-map-level" not in html
    assert "google.com/maps" not in html
    assert "map_hint" not in html and "add_building" not in html and "xác nhận" not in html.lower()
    assert html.count('alt="Ảnh') == 3


def test_d4_english_page_has_the_english_label_and_the_credit(h, share, net):
    ms = need("map_service")
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    ms.refresh_listing_map(lid)
    html = _page(share, lid, lang="en")
    assert "Approximate location" in html
    assert "OpenStreetMap contributors" in html
    assert "Google Maps" in html and "Mở Google Maps" not in html and "gần đúng" not in html.lower()


def test_d5_public_payload_has_the_rounded_google_link_but_no_coordinates(h, share, net):
    ms = need("map_service")
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    ms.refresh_listing_map(lid)
    row = db.get_listing(lid)
    p = ms.public_map_payload(row)
    assert set(p) == {"url", "level", "label", "attribution", "maps_url"}
    assert p["attribution"] == OSM and p["level"] == "street"
    assert p["maps_url"] == "https://www.google.com/maps/search/?api=1&query=16.055,108.242"
    assert p["maps_url"] == ms.broker_map_payload(row)["maps_url"]
    assert p["label"] == "Vị trí gần đúng"
    labels = {lang: ms.public_map_payload(row, lang)["label"] for lang in ("vi", "en", "ko", "zh", "ru")}
    assert labels["en"] == "Approximate location"
    assert len(set(labels.values())) == 5 and all(labels.values())
    assert ms.public_map_payload(row, "xx")["label"] == labels["en"]          # unknown language -> en
    assert set(ms.broker_map_payload(row)) == {"url", "level", "label", "attribution", "maps_url", "radius_m"}


def test_d6_a_stale_ring_is_not_shown_on_the_public_page(h, share, net):
    ms = need("map_service")
    lid = h.listing(street="45 Nguyễn Văn Thoại")
    ms.refresh_listing_map(lid)
    old_url = _parsed(lid)["map"]["url"]
    db.update_listing_field(lid, "street", "9 Châu Thị Vĩnh Tế")
    html = _page(share, lid)
    assert old_url not in html and "data-map-level" not in html
    ms.refresh_listing_map(lid)
    html2 = _page(share, lid)
    assert _parsed(lid)["map"]["url"] in html2 and 'data-map-level="street"' in html2


def test_d7_a_guessed_location_has_no_ring_on_the_public_page_and_the_hint_stays_private(h, share, net):
    ms = need("map_service")
    lid = h.listing(street="45 Nguyễn Văn Thoại", guessed_fields=["district"])
    ms.refresh_listing_map(lid)
    html = _page(share, lid)
    assert "data-map-level" not in html and "google.com/maps" not in html
    assert "xác nhận" not in html.lower() and "map_hint" not in html
