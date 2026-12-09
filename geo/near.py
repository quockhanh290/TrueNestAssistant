"""RENTMAP 08/12: a renter pins a point and a radius ("near here, 2 km").

Pure geometry and wording, no Telegram and no database:
* the renter point is rounded to ~110 m (map_geo.COORD_DECIMALS) the moment it is accepted and is used only to match;
* ``describe`` turns point + radius into one sentence for the same AI reader that reads a typed need;
* ``listing_fit`` says how a listing stands against the pin (in / approx / out / None = no coordinates).
"""
import json
import math
import re

from geo import locations, map_geo

RADIUS_MIN_KM = 0.5
RADIUS_MAX_KM = 10.0
RADIUS_STEP_KM = 0.5
QUICK_RADII_KM = (1, 2, 3)
EARTH_M = 6_371_000.0
_CACHE_MAX = 4096
_point_cache = {}


def haversine_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_M * math.asin(min(1.0, math.sqrt(a)))


def parse_radius_km(value):
    """Radius in km from what a renter typed ("3", "1.5 km", "1,5km"), or None when it is not a number.
    Raises ValueError("out_of_range") outside 0.5-10 km or off the 0.5 step."""
    raw = str(value if value is not None else "").strip().lower()
    match = re.fullmatch(r"(\d{1,3}(?:[.,]\d{1,2})?)\s*(km|kilomet(?:er|re)?s?|k)?", raw)
    if not match:
        return None
    km = float(match.group(1).replace(",", "."))
    if not RADIUS_MIN_KM <= km <= RADIUS_MAX_KM or abs(km * 2 - round(km * 2)) > 1e-9:
        raise ValueError("out_of_range")
    return km


def round_point(lat, lon):
    return map_geo.round_center(lat, lon)


def valid_point(lat, lon):
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return False
    return -90 <= lat <= 90 and -180 <= lon <= 180


SERVICE_RADIUS_M = 60_000     # a pin farther than this from every known ward centre is not in Da Nang


def in_service_area(lat, lon, catalog=None):
    catalog = catalog or map_geo.load_catalog()
    return any(haversine_m(float(lat), float(lon), *p) <= SERVICE_RADIUS_M
               for _e, p in _points(catalog, "admin_units"))


def make_near(lat, lon, radius_km):
    """The stored form: rounded point + radius in metres. Nothing more precise than ~110 m is ever kept."""
    rlat, rlon = round_point(lat, lon)
    return {"lat": rlat, "lon": rlon, "radius_m": int(round(float(radius_km) * 1000))}


def client_near(client):
    """The pin of a client row / request fields, or None. A request keeps it in its fields JSON (requirements_raw)."""
    if not isinstance(client, dict):
        return None
    near = client.get("near")
    if not near:
        raw = client.get("requirements_raw")
        if isinstance(raw, str) and raw.lstrip().startswith("{"):
            try:
                near = (json.loads(raw) or {}).get("near")
            except ValueError:
                near = None
    if isinstance(near, dict):
        try:
            if valid_point(near["lat"], near["lon"]) and float(near["radius_m"]) > 0:
                return near
        except (KeyError, TypeError, ValueError):
            return None
    return None


def _listing_point(parsed):
    """(lat, lon, level) of a listing from the catalog, or None when it has no usable coordinates
    (the address is a guess, or the street/building/ward has no point)."""
    keys = ("building_name", "street", "street_name", "address", "ward", "district", "guessed_fields", "alley")
    key = json.dumps([parsed.get(k) for k in keys], ensure_ascii=False, default=str)
    if key in _point_cache:
        return _point_cache[key]
    target = map_geo.resolve_map_target(parsed)
    value = (target["lat"], target["lon"], target["level"]) if target else None
    if len(_point_cache) >= _CACHE_MAX:
        _point_cache.clear()
    _point_cache[key] = value
    return value


def listing_fit(parsed, near):
    """How a listing stands against a pin: {"state": "in"|"approx"|"out"|None, "m": distance or None}.
    in = building/street coordinates inside the radius; approx = only the ward centre is known and it is inside;
    out = known coordinates beyond the radius; None = no coordinates (the caller falls back to district rules)."""
    point = _listing_point(parsed or {})
    if point is None:
        return {"state": None, "m": None}
    lat, lon, level = point
    distance = haversine_m(float(near["lat"]), float(near["lon"]), lat, lon)
    if distance > float(near["radius_m"]):
        return {"state": "out", "m": round(distance)}
    return {"state": "approx" if level == "ward" else "in", "m": round(distance)}


def _points(catalog, kind):
    return [(e, p) for e in catalog.get(kind, []) if (p := map_geo._point(e)) and not locations._is_junk_name(e.get("name"))]


def describe_point(lat, lon, radius_m, catalog=None):
    """Nearest landmark (street or building), the wards whose centre is within the radius, and their old districts."""
    catalog = catalog or map_geo.load_catalog()
    best = None
    for kind in ("projects_buildings", "streets"):
        for entry, point in _points(catalog, kind):
            d = haversine_m(lat, lon, *point)
            if best is None or d < best[0]:
                best = (d, entry["name"])
    wards = sorted(((haversine_m(lat, lon, *p), e["name"]) for e, p in _points(catalog, "admin_units")
                    if e.get("type") == "ward"))
    inside = [name for d, name in wards if d <= radius_m]
    if not inside and wards:
        inside = [wards[0][1]]          # the pin is always in some ward: name the nearest known centre
    districts = []
    for ward in inside:
        for district in catalog.get("ward_districts", {}).get(ward, []):
            if district in locations.OLD_DISTRICTS and district not in districts:
                districts.append(district)
    return {"landmark": best[1] if best and best[0] <= 3000 else None, "wards": inside, "districts": districts}


PIN_DISTRICT_BUFFER_M = 1000   # PINGEO 09/12 (Khanh): ward centres are 3-6 km apart, so a ward counts when its centre is within radius + 1 km


def pin_districts(lat, lon, radius_m, catalog=None):
    """The districts a pin reaches: wards whose centre is within radius + PIN_DISTRICT_BUFFER_M (else the nearest ward)."""
    return describe_point(lat, lon, radius_m + PIN_DISTRICT_BUFFER_M, catalog)["districts"]


def _km_label(radius_m):
    km = radius_m / 1000
    return str(int(km)) if km == int(km) else f"{km:.1f}"


def describe(near, lang="vi", catalog=None, info=None):
    """The one sentence about a pin (shown to the renter). Vietnamese wording follows the owner's 08/12 example.
    `info` is an already computed describe_point result (saves a second pass)."""
    if info is None:
        info = describe_point(float(near["lat"]), float(near["lon"]), float(near["radius_m"]), catalog)
    radius = _km_label(float(near["radius_m"]))
    vi = lang == "vi"
    parts = []
    if info["landmark"]:
        parts.append(("gần " if vi else "near ") + info["landmark"])
    else:
        parts.append("gần điểm đã ghim" if vi else "near the pinned point")
    parts.append(f"bán kính {radius} km" if vi else f"within {radius} km")
    area = ", ".join(info["districts"] + [w for w in info["wards"] if w not in info["districts"]][:4])
    if area:
        parts.append(("thuộc " if vi else "in ") + area)
    return ("Cần thuê chỗ ở " if vi else "Need a place to rent ") + ", ".join(parts)


# ------------------------------------------------------------------ the fixed static map of the app (mock 06/07)
MAP_CENTER = (16.04435, 108.20265)   # middle of the six districts (ui/mock-rentmap-2026-12-08/spots.json)
MAP_ZOOM = 13
MAP_PX = 640                         # the frame is 640 CSS px (the image is requested at scale 2)


def _world_px(lat, lon, zoom=MAP_ZOOM):
    scale = 256 * (2 ** zoom)
    siny = math.sin(math.radians(lat))
    return ((lon + 180.0) / 360.0 * scale,
            (0.5 - math.log((1 + siny) / (1 - siny)) / (4 * math.pi)) * scale)


def point_from_frame(x_pct, y_pct):
    """(lat, lon) under a tap at (x%, y%) of the fixed map frame, rounded like every renter point."""
    cx, cy = _world_px(*MAP_CENTER)
    x = cx + (float(x_pct) - 50) / 100 * MAP_PX
    y = cy + (float(y_pct) - 50) / 100 * MAP_PX
    scale = 256 * (2 ** MAP_ZOOM)
    lon = x / scale * 360.0 - 180.0
    n = math.pi - 2 * math.pi * y / scale
    lat = math.degrees(math.atan(math.sinh(n)))
    return round_point(lat, lon)


def frame_from_point(lat, lon):
    """(x%, y%) of a point in the fixed map frame (may fall outside 0-100)."""
    cx, cy = _world_px(*MAP_CENTER)
    x, y = _world_px(float(lat), float(lon))
    return (round(50 + (x - cx) / MAP_PX * 100, 2), round(50 + (y - cy) / MAP_PX * 100, 2))


def metres_per_frame_pct():
    """Metres across 1% of the frame at the map centre (to draw the radius circle)."""
    return 156543.03 * math.cos(math.radians(MAP_CENTER[0])) / 2 ** MAP_ZOOM * MAP_PX / 100


def search_places(query, limit=6, catalog=None):
    """Places (ward centres, buildings, streets) whose name contains the query, for the 'search a place' box."""
    key = locations._norm(query or "")
    if len(key) < 2:
        return []
    catalog = catalog or map_geo.load_catalog()
    found = []
    for kind in ("admin_units", "projects_buildings", "streets"):
        for entry, point in _points(catalog, kind):
            names = [entry.get("name")] + list(entry.get("aliases") or [])
            if any(key in locations._norm(n or "") for n in names):
                rlat, rlon = round_point(*point)
                found.append({"name": entry["name"], "lat": rlat, "lon": rlon})
    seen, out = set(), []
    for item in sorted(found, key=lambda i: (len(i["name"]), i["name"])):
        if item["name"] in seen:
            continue
        seen.add(item["name"])
        out.append(item)
        if len(out) >= limit:
            break
    return out
