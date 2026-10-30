"""Pure approximate-location rules for listing maps."""
import json
import math
import os
import re

import locations


LEVEL_RADIUS_M = {"building": 200, "street": 300, "ward": 1000}
COORD_DECIMALS = 3
_CATALOG = None


def load_catalog():
    global _CATALOG
    if _CATALOG is not None:
        return _CATALOG
    root = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(root, "data", "danang_locations.json"), encoding="utf-8") as f:
        raw = json.load(f)
    with open(os.path.join(root, "data", "danang_ward_map.json"), encoding="utf-8") as f:
        ward_map = json.load(f)
    _CATALOG = {
        "admin_units": raw.get("admin_units", []),
        "streets": raw.get("streets", []),
        "projects_buildings": raw.get("projects_buildings", []),
        "ward_districts": {
            entry.get("new_unit"): list(dict.fromkeys(
                entry.get("old_districts", []) +
                [u.get("old_district") for u in entry.get("old_units", [])
                 if u.get("old_district")]))
            for entry in ward_map if entry.get("new_unit")
        },
    }
    return _CATALOG


def round_center(lat, lon):
    return round(float(lat), COORD_DECIMALS), round(float(lon), COORD_DECIMALS)


def _distance(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    x = (lon2 - lon1) * math.cos((lat1 + lat2) / 2)
    y = lat2 - lat1
    return 6371000 * math.hypot(x, y)


def _point(entry):
    try:
        return float(entry["lat"]), float(entry["lon"])
    except (KeyError, TypeError, ValueError):
        return None


def _target(level, point):
    lat, lon = round_center(*point)
    return {"level": level, "lat": lat, "lon": lon,
            "radius_m": LEVEL_RADIUS_M[level]}


def _street_key(value):
    tokens = str(value or "").strip().split()
    while tokens and any(ch.isdigit() for ch in tokens[0]):
        tokens.pop(0)
    return locations._strip_road_prefix(locations._norm(" ".join(tokens))).strip()


def _entry_keys(entry, street=False):
    clean = _street_key if street else locations._norm
    return {clean(v) for v in [entry.get("name")] + list(entry.get("aliases") or []) if clean(v)}


def resolve_map_target(parsed, *, catalog=None):
    parsed = parsed or {}
    guessed = set(parsed.get("guessed_fields") or [])
    if guessed & {"district", "ward"}:
        return None
    catalog = catalog or load_catalog()

    building_key = locations._norm(parsed.get("building_name"))
    if building_key:
        candidates = [e for e in catalog.get("projects_buildings", [])
                      if _point(e) and not locations._is_junk_name(e.get("name"))
                      and building_key in _entry_keys(e)]
        if len(candidates) == 1 or (candidates and all(
                _distance(_point(candidates[0]), _point(e)) <= 300 for e in candidates[1:])):
            return _target("building", _point(candidates[0]))

    street_key = _street_key(parsed.get("street"))
    if street_key:
        candidates = [e for e in catalog.get("streets", [])
                      if _point(e) and street_key in _entry_keys(e, street=True)]
        # A canonical road-name match outranks alley aliases which happen to
        # contain that road after their leading K-number is stripped.
        canonical = [e for e in candidates if _street_key(e.get("name")) == street_key]
        if canonical:
            candidates = canonical
        non_alley = [e for e in candidates
                     if not any(ch.isdigit() for ch in str(e.get("name") or "").split()[0])]
        if non_alley:
            candidates = non_alley
        chosen = None
        if len(candidates) == 1:
            chosen = candidates[0]
        elif candidates:
            refs = []
            ward_key = locations._norm(parsed.get("ward"))
            if ward_key:
                refs = [_point(u) for u in catalog.get("admin_units", [])
                        if u.get("type") == "ward" and locations._norm(u.get("name")) == ward_key and _point(u)]
            elif parsed.get("district"):
                district_key = locations._norm(parsed.get("district"))
                ward_names = [name for name, districts in catalog.get("ward_districts", {}).items()
                              if any(locations._norm(d) == district_key for d in districts)]
                ward_keys = {locations._norm(n) for n in ward_names}
                refs = [_point(u) for u in catalog.get("admin_units", [])
                        if u.get("type") == "ward" and locations._norm(u.get("name")) in ward_keys and _point(u)]
            if refs:
                ranked = sorted((min(_distance(_point(e), r) for r in refs), e) for e in candidates)
                if ranked[0][0] <= 6000:
                    chosen = ranked[0][1]
            elif all(_distance(_point(candidates[0]), _point(e)) <= 3000 for e in candidates[1:]):
                chosen = candidates[0]
        if chosen:
            return _target("street", _point(chosen))

    ward_key = locations._norm(parsed.get("ward"))
    if ward_key:
        for unit in catalog.get("admin_units", []):
            if unit.get("type") == "ward" and locations._norm(unit.get("name")) == ward_key and _point(unit):
                return _target("ward", _point(unit))
    return None


def map_src_key(target):
    if not target:
        return None
    lat, lon = round_center(target["lat"], target["lon"])
    return f'{target["level"]}:{lat}:{lon}:{target["radius_m"]}'


def google_maps_url(target):
    lat, lon = round_center(target["lat"], target["lon"])
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"


def map_hint(parsed, *, catalog=None, quality_rows=None):
    parsed = parsed or {}
    if resolve_map_target(parsed, catalog=catalog) is not None:
        return None
    if set(parsed.get("guessed_fields") or []) & {"district", "ward"}:
        return {"kind": "confirm_area", "text": "Vui lòng xác nhận khu vực để hiển thị vị trí gần đúng."}
    apartment = parsed.get("property_type") in ("apartment", "studio")
    field = "building_name" if apartment else "street"
    if apartment:
        empty = not str(parsed.get(field) or "").strip()
        kind, noun = "add_building", "tòa nhà"
    else:
        empty = not _street_key(parsed.get(field))
        kind, noun = "add_street", "đường"
    if not empty:
        return None
    points = max([r.get("max", 0) for r in (quality_rows or []) if r.get("field") == field] or [0])
    text = f"Thêm tên {noun} để có vị trí gần đúng"
    if points:
        text += f" và hoàn thiện mục này ({points} điểm)"
    return {"kind": kind, "field": field, "points": points, "text": text + "."}
