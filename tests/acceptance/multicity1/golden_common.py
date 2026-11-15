"""Shared by build_golden.py (run once on main dcc232c) and test_multicity1.py.

Computes the digests of everything MULTICITY1 touches but must not change: the
free-text area readers, the area rule used for matching, and every catalogue a
loader reads. Inputs are frozen in golden_multicity1.json, so the anchor does not
follow the catalogue. Post text is never stored: only ids, a hash of the text and a
hash of the outputs.
"""
import hashlib
import json
import os
import sqlite3

RID_DB = os.environ.get("RID_DB_PATH") or "D:/RentInDanang/rental-leads/rental.db"   # read-only, last written 11/10


def digest(value):
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, default=_plain)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _plain(value):
    if isinstance(value, (set, frozenset)):
        return sorted(value, key=str)
    if isinstance(value, tuple):
        return list(value)
    return repr(value)


def text_outputs(locations, text):
    """All text readers for one input."""
    return {"guess_area": locations.guess_area(text),
            "guess_client_area": locations.guess_client_area(text),
            "find_street": locations.find_street_in_text(text),
            "find_ward": locations.find_ward(text)}


def pair_outputs(locations, payloads):
    """areas_match over every ordered pair, as one string of 0 and 1."""
    return "".join("1" if locations.areas_match(a, b) else "0"
                   for a in payloads for b in payloads)


def level_outputs(locations, payloads):
    return [locations.area_levels(p.get("district"), p.get("ward")) for p in payloads]


def catalogue_digests():
    """One digest per loader the lane reroutes."""
    from geo import buildings
    from broker_clients import client_request
    from ai import listing_ai
    from geo import locations
    from geo import map_geo
    from intake import normalize
    from db import validate
    listing_ai._load_learned_streets()
    out = {
        "locations.client_area_options": digest(locations.client_area_options()),
        "locations.stats": digest(locations.stats()),
        "locations.catalog_buildings": digest(locations.catalog_buildings()),
        "locations.get_wards": digest(locations.get_wards()),
        "locations.get_communes": digest(locations.get_communes()),
        "locations.OLD_DISTRICTS": digest(list(locations.OLD_DISTRICTS)),
        "locations.street_districts": digest(locations._load()["street_districts"]),
        "locations.building_districts": digest(locations._load()["building_districts"]),
        "map_geo.load_catalog": digest(map_geo.load_catalog()),
        "client_request.LANDMARK_AREAS": digest(client_request.LANDMARK_AREAS),
        "client_request.building_areas": digest(client_request._load_building_areas()),
        "normalize.buildings": digest(normalize._load_buildings()),
        "listing_ai.street_district": digest(listing_ai._LEARNED_STREET_DISTRICTS),
        "listing_ai.street_ward": digest(listing_ai._LEARNED_STREET_WARDS),
        "listing_ai.street_counts": digest(listing_ai._STREET_DISTRICT_COUNTS),
        "buildings.load_catalog": digest(buildings.load_catalog()),
        "buildings.search": digest(buildings.search_buildings("monarchy")),
        "validate.catalog_location": digest(
            [_checked(validate, name) for name in
             ("Hải Châu", "Hội An", "An Hải", "Hòa Khánh", "Quận 1", "Bến Nghé", "")]),
    }
    return out


def _checked(validate, name):
    try:
        return validate.catalog_location(name, "district")
    except validate.FieldError:
        return "rejected"


def rid_rows():
    """[(id, text)] of every RentInDanang post with text, read-only."""
    conn = sqlite3.connect(f"file:{RID_DB}?mode=ro", uri=True)
    try:
        return [(row[0], row[1]) for row in conn.execute(
            "SELECT id, full_text FROM listings WHERE COALESCE(full_text,'')<>'' ORDER BY id")]
    finally:
        conn.close()


def text_key(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:10]
