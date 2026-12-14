"""Pure approximate-location rules for listing maps."""
import json
import math
import os
import re
import collections
import functools
import unicodedata
from urllib.parse import quote, urlencode

from geo import locations
from geo import cities


LEVEL_RADIUS_M = {"building": 200, "street": 300, "ward": 1000}
COORD_DECIMALS = 3
# MAPFIX1 (owner 08/11): ways of one street name further apart than this get no street ring.
STREET_SPREAD_MAX_M = 1000
# MAPFIX2 (owner 08/11): nearest street cluster must lie within this of the ward/district point.
CLUSTER_PICK_MAX_M = 6000
_CATALOG = None
_SPREAD = None


def load_street_spread():
    """Measured spread per multi-way street name (data/street_spread.json); {} if the file is missing."""
    global _SPREAD
    if _SPREAD is not None:
        return _SPREAD
    try:
        with open(cities.catalog_path("street_spread"), encoding="utf-8") as f:
            _SPREAD = (json.load(f) or {}).get("entries") or {}
    except (OSError, ValueError):
        _SPREAD = {}
    return _SPREAD


def _is_spread(entry, spread):
    if len(entry.get("osm_ids") or []) < 2:
        return False
    rec = (spread or {}).get(entry.get("name"))
    value = rec.get("spread_m") if isinstance(rec, dict) else None
    return value is None or value > STREET_SPREAD_MAX_M


def load_catalog():
    global _CATALOG
    if _CATALOG is not None:
        return _CATALOG
    with open(cities.catalog_path("locations"), encoding="utf-8") as f:
        raw = json.load(f)
    with open(cities.catalog_path("ward_map"), encoding="utf-8") as f:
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
    return _street_key_cached(str(value or ""))


# RANUT 07/12: the street catalog (~7,400 names) was re-keyed on every listing detail (~1 s of CPU under the profiler,
# ~170 ms plain). Both keys are pure functions of the string, so they are remembered per string.
@functools.lru_cache(maxsize=65536)
def _street_key_cached(value):
    tokens = value.strip().split()
    while tokens and any(ch.isdigit() for ch in tokens[0]):
        tokens.pop(0)
    return locations._strip_road_prefix(locations._norm(" ".join(tokens))).strip()


# PERF5 13/12: the keys of a catalog entry (~1,750 buildings, ~3,700 streets) were folded again on every map
# lookup, twice per detail page. They are a pure function of the entry's name and aliases, so they are kept per
# entry object; the (name, aliases) tag is compared on every read, so an entry edited in place is recomputed.
# Size-bounded; the value is a frozenset (callers only test membership).
_KEYS_CACHE = {}
_KEYS_CACHE_MAX = 40000


def _cached_keys(kind, entry, compute):
    tag = (entry.get("name"), tuple(entry.get("aliases") or ()))
    slot = (id(entry), kind)
    hit = _KEYS_CACHE.get(slot)
    if hit is not None and hit[0] is entry and hit[1] == tag:
        return hit[2]
    keys = frozenset(compute(entry))
    if len(_KEYS_CACHE) >= _KEYS_CACHE_MAX:
        _KEYS_CACHE.clear()
    _KEYS_CACHE[slot] = (entry, tag, keys)
    return keys


def _entry_keys(entry, street=False):
    clean = _street_key if street else locations._norm

    def compute(e):
        return {clean(v) for v in [e.get("name")] + list(e.get("aliases") or []) if clean(v)}
    return _cached_keys("street" if street else "plain", entry, compute)


def _accent_key(value):
    return _accent_key_cached(str(value or ""))


@functools.lru_cache(maxsize=65536)
def _accent_key_cached(value):
    return locations.accent_key(value)


def _has_accents(value):
    return any(ord(ch) > 127 for ch in unicodedata.normalize("NFC", str(value or "")))


def _entry_accent_keys(entry):
    def compute(e):
        return {k for k in (_accent_key(v) for v in [e.get("name")] + list(e.get("aliases") or [])) if k}
    return _cached_keys("accent", entry, compute)


def _area_refs(parsed, catalog):
    """Reference points of the listing ward, or of every ward of its district; [] when unknown."""
    ward_key = locations._norm(parsed.get("ward"))
    if ward_key:
        return [_point(u) for u in catalog.get("admin_units", [])
                if u.get("type") == "ward" and locations._norm(u.get("name")) == ward_key and _point(u)]
    if parsed.get("district"):
        district_key = locations._norm(parsed.get("district"))
        ward_names = [name for name, districts in catalog.get("ward_districts", {}).items()
                      if any(locations._norm(d) == district_key for d in districts)]
        ward_keys = {locations._norm(n) for n in ward_names}
        return [_point(u) for u in catalog.get("admin_units", [])
                if u.get("type") == "ward" and locations._norm(u.get("name")) in ward_keys and _point(u)]
    return []


def _street_match(parsed, catalog):
    """(chosen entry or None, ambiguous). Ambiguous = differently accented streets share the typed name."""
    street_key = _street_key(parsed.get("street"))
    if not street_key:
        return None, False
    candidates = []
    typed = _accent_key(parsed.get("street"))
    if _has_accents(typed):
        candidates = [e for e in catalog.get("streets", []) if _point(e) and typed in _entry_accent_keys(e)]
    if not candidates:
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
    if len(candidates) == 1:
        return candidates[0], False
    if not candidates:
        return None, False
    refs = _area_refs(parsed, catalog)
    if refs:
        ranked = sorted((min(_distance(_point(e), r) for r in refs), i, e) for i, e in enumerate(candidates))
        return (ranked[0][2], False) if ranked[0][0] <= 6000 else (None, False)
    accent_names = {_accent_key(e.get("name")) for e in candidates}
    if len(accent_names) > 1:
        return None, True
    if all(_distance(_point(candidates[0]), _point(e)) <= 3000 for e in candidates[1:]):
        return candidates[0], False
    return None, False


def _pick_street(parsed, catalog):
    return _street_match(parsed, catalog)[0]


def _cluster_target(parsed, catalog, chosen, spread):
    """MAPFIX2: ring the street cluster (or its way) nearest the listing ward/district; None = MAPFIX1 rule."""
    rec = (spread or {}).get(chosen.get("name"))
    if not isinstance(rec, dict) or not rec.get("clusters"):
        return None
    if (rec.get("found") or 0) < (rec.get("ways") or 0):
        return None
    refs = _area_refs(parsed, catalog)
    if not refs:
        return None
    way_points = rec.get("points") or {}
    best = None
    for cluster in rec["clusters"]:
        pts = []
        for osm_id in cluster.get("osm_ids") or []:
            raw = way_points.get(osm_id)
            if raw and len(raw) == 2:
                pts.append((float(raw[0]), float(raw[1])))
        if not pts:
            pts = [(float(cluster["lat"]), float(cluster["lon"]))]
        dist, near_way = min((_distance(p, r), p) for p in pts for r in refs)
        if best is None or dist < best[0]:
            best = (dist, cluster, near_way)
    if best is None or best[0] > CLUSTER_PICK_MAX_M:
        return None
    _, cluster, near_way = best
    if float(cluster.get("span_m") or 0) <= STREET_SPREAD_MAX_M:
        return _target("street", (float(cluster["lat"]), float(cluster["lon"])))
    return _target("street", near_way)


# PERF5 13/12: one detail page asked for the same map point twice (the map block and the "add the missing piece"
# hint) and the broker / share pages once per home. The answer is a pure function of six parsed fields and the
# loaded catalog, so it is remembered for the shared catalog only (a catalog passed in by a caller, e.g. a test
# fixture, is never remembered). Size-bounded; each caller gets its own copy of the target dict.
_TARGET_CACHE = collections.OrderedDict()
_TARGET_CACHE_MAX = 4096
_NO_TARGET = object()


def resolve_map_target(parsed, *, catalog=None):
    parsed = parsed or {}
    shared = catalog is None or catalog is _CATALOG
    if not shared:
        return _resolve_map_target(parsed, catalog=catalog)
    catalog = load_catalog()
    spread = load_street_spread()
    try:
        key = (id(catalog), id(spread), json.dumps(
            [sorted(parsed.get("guessed_fields") or []) if isinstance(parsed.get("guessed_fields") or [], (list, tuple, set))
             else repr(parsed.get("guessed_fields")),
             parsed.get("building_name"), parsed.get("street"), parsed.get("ward"), parsed.get("district")],
            ensure_ascii=False, default=str))
    except (TypeError, ValueError):
        return _resolve_map_target(parsed, catalog=catalog)
    hit = _TARGET_CACHE.get(key)
    if hit is not None and hit[0] is catalog and hit[1] is spread:
        _TARGET_CACHE.move_to_end(key)
        return None if hit[2] is _NO_TARGET else dict(hit[2])
    target = _resolve_map_target(parsed, catalog=catalog)
    _TARGET_CACHE[key] = (catalog, spread, _NO_TARGET if target is None else dict(target))
    while len(_TARGET_CACHE) > _TARGET_CACHE_MAX:
        _TARGET_CACHE.popitem(last=False)
    return target


def _resolve_map_target(parsed, *, catalog=None):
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

    chosen = _pick_street(parsed, catalog)
    if chosen:
        spread = catalog["street_spread"] if "street_spread" in catalog else load_street_spread()
        if not _is_spread(chosen, spread):
            return _target("street", _point(chosen))
        target = _cluster_target(parsed, catalog, chosen, spread)
        if target:
            return target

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
    return f'v2:{target["level"]}:{lat}:{lon}:{target["radius_m"]}'


def google_maps_url(target):
    lat, lon = round_center(target["lat"], target["lon"])
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"


def _city_name(parsed, city):
    info = cities.city_info(cities.clean_city(city or (parsed or {}).get("city")))
    return info["name_vi"]


def maps_search_url(parsed, target, *, city=None):
    """Google Maps search by name (never house number / alley); coordinates only when no name exists."""
    parsed = parsed or {}
    city_name = _city_name(parsed, city)
    parts = []
    if target.get("level") == "building" and str(parsed.get("building_name") or "").strip():
        parts = [str(parsed["building_name"]).strip()]
    else:
        chosen = _pick_street(parsed, load_catalog()) if _street_key(parsed.get("street")) else None
        name = chosen.get("name") if chosen else _street_key(parsed.get("street"))
        if name:
            parts = [name] + [str(parsed.get(k) or "").strip() for k in ("ward", "district")]
    if not parts:
        return google_maps_url(target)
    seen, out = set(), []
    for part in parts + [city_name]:
        if part and part.lower() not in seen:
            seen.add(part.lower())
            out.append(part)
    return "https://www.google.com/maps/search/?" + urlencode({"api": 1, "query": ", ".join(out)}, quote_via=quote)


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
        catalog = catalog or load_catalog()
        chosen, ambiguous = _street_match(parsed, catalog)
        if not locations._norm(parsed.get("ward")) and (ambiguous or (chosen and _is_spread(
                chosen, catalog["street_spread"] if "street_spread" in catalog else load_street_spread()))):
            points = max([r.get("max", 0) for r in (quality_rows or []) if r.get("field") == "ward"] or [0])
            text = "Thêm phường để có vị trí gần đúng"
            if points:
                text += f" và hoàn thiện mục này ({points} điểm)"
            return {"kind": "add_ward", "field": "ward", "points": points, "text": text + "."}
        return None
    points = max([r.get("max", 0) for r in (quality_rows or []) if r.get("field") == field] or [0])
    text = f"Thêm tên {noun} để có vị trí gần đúng"
    if points:
        text += f" và hoàn thiện mục này ({points} điểm)"
    return {"kind": kind, "field": field, "points": points, "text": text + "."}
