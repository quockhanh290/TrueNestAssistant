"""Pure signed Google Maps Static URL construction."""
import base64
import hashlib
import hmac
import math
import functools
import os
import re
import urllib.parse
from pathlib import Path


_BASE_URL = "https://maps.googleapis.com/maps/api/staticmap"
_ZOOM = {"building": 17, "street": 16, "ward": 14}
_ICON_STYLES = (
    "feature:poi.business|visibility:off",
    "feature:transit|element:labels.icon|visibility:off",
)
_DARK_STYLES = (
    "feature:all|element:geometry|color:0x242f3e",
    "feature:all|element:labels.text.fill|color:0xd8dde5",
    "feature:all|element:labels.text.stroke|color:0x17212b",
    "feature:water|element:geometry|color:0x17212b",
    "feature:road|element:geometry|color:0x536475",
)


_TOKENS = Path(__file__).resolve().parent.parent / "webapp" / "static" / "v3" / "tokens.css"
DEFAULT_PALETTE = "cl"


@functools.lru_cache(maxsize=None)
def accent_hex(palette=DEFAULT_PALETTE, dark=False):
    """GMAPPIN 10/12: --b-primary of a v3 palette (cl, clm, clo, clb), light or dark, read from tokens.css (the only
    owner of colours) as "rrggbb". The static map is signed on the server and cannot read CSS."""
    palette = palette if palette in ("cl", "clm", "clo", "clb") else DEFAULT_PALETTE
    css = _TOKENS.read_text(encoding="utf-8")
    at = css.index('[data-palette="%s"]%s{' % (palette, '[data-scheme="dark"]' if dark else ""))
    return re.compile(r"--b-primary:\s*#([0-9a-fA-F]{6})").search(css, at).group(1).lower()


def _encode_value(value):
    value = int(round(value * 100000))
    value = ~(value << 1) if value < 0 else value << 1
    chars = []
    while value >= 0x20:
        chars.append(chr((0x20 | (value & 0x1f)) + 63))
        value >>= 5
    chars.append(chr(value + 63))
    return "".join(chars)


def _circle_polyline(target, points=48):
    lat = math.radians(float(target["lat"]))
    lon = math.radians(float(target["lon"]))
    angular = float(target["radius_m"]) / 6371000.0
    circle = []
    for index in range(points):
        bearing = 2 * math.pi * index / points
        point_lat = math.asin(
            math.sin(lat) * math.cos(angular)
            + math.cos(lat) * math.sin(angular) * math.cos(bearing)
        )
        point_lon = lon + math.atan2(
            math.sin(bearing) * math.sin(angular) * math.cos(lat),
            math.cos(angular) - math.sin(lat) * math.sin(point_lat),
        )
        circle.append((math.degrees(point_lat), math.degrees(point_lon)))
    circle.append(circle[0])

    encoded = []
    previous_lat = previous_lon = 0
    for point_lat, point_lon in circle:
        next_lat = int(round(point_lat * 100000))
        next_lon = int(round(point_lon * 100000))
        encoded.append(_encode_value((next_lat - previous_lat) / 100000))
        encoded.append(_encode_value((next_lon - previous_lon) / 100000))
        previous_lat, previous_lon = next_lat, next_lon
    return "".join(encoded)


def static_url(target, *, lang="vi", dark=False, palette=DEFAULT_PALETTE):
    """Return a signed Static Maps URL, or None when credentials are absent/invalid."""
    key = os.environ.get("GOOGLE_MAPS_KEY", "").strip()
    secret = os.environ.get("GOOGLE_MAPS_SIGNING_SECRET", "").strip()
    if not key or not secret:
        return None

    language = "zh-CN" if lang == "zh" else lang
    center = f'{target["lat"]},{target["lon"]}'
    path = (
        "fillcolor:0x" + accent_hex(palette, dark) + "24|color:0x" + accent_hex(palette, dark) + "ff|weight:2|enc:"
        + _circle_polyline(target)
    )
    params = [
        ("center", center),
        ("zoom", str(_ZOOM[target["level"]])),
        ("size", "640x320"),
        ("scale", "2"),
        ("region", "VN"),
        ("language", language),
        ("key", key),
        ("path", path),
    ]
    params.extend(("style", style) for style in _ICON_STYLES)
    if dark:
        params.extend(("style", style) for style in _DARK_STYLES)
    query = urllib.parse.urlencode(params)
    resource = "/maps/api/staticmap?" + query
    try:
        padded_secret = secret + "=" * (-len(secret) % 4)
        signing_key = base64.urlsafe_b64decode(padded_secret)
    except (ValueError, TypeError):
        return None
    signature = base64.urlsafe_b64encode(
        hmac.new(signing_key, resource.encode("utf-8"), hashlib.sha1).digest()
    ).decode("ascii")
    url = _BASE_URL + "?" + query + "&signature=" + signature
    if len(url) > 8192:
        return None
    _count_signed_url()
    return url


def _fit_zoom(points, width=640, height=480, margin=0.78, lo=9, hi=15):
    """Largest zoom at which every point sits inside the middle `margin` of a width x height frame."""
    def px(lat, lon, z):
        scale = 256 * (2 ** z)
        siny = math.sin(math.radians(lat))
        return ((lon + 180.0) / 360.0 * scale, (0.5 - math.log((1 + siny) / (1 - siny)) / (4 * math.pi)) * scale)
    clat = sum(p[0] for p in points) / len(points)
    clon = sum(p[1] for p in points) / len(points)
    for z in range(hi, lo - 1, -1):
        cx, cy = px(clat, clon, z)
        if all(abs(px(a, b, z)[0] - cx) <= width * margin / 2 and abs(px(a, b, z)[1] - cy) <= height * margin / 2 for a, b in points):
            return clat, clon, z, px
    return clat, clon, lo, px


def area_map(points, *, lang="vi"):
    """Signed Static Maps URLs (light, dark) for a map by area plus each point's (left%, top%) in the frame.
    No marker and no path in the URL: the page overlays one circle per area. None when keys are absent."""
    if not points:
        return None
    clat, clon, zoom, px = _fit_zoom(points)
    key = os.environ.get("GOOGLE_MAPS_KEY", "").strip()
    secret = os.environ.get("GOOGLE_MAPS_SIGNING_SECRET", "").strip()
    if not key or not secret:
        return None
    try:
        signing_key = base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4))
    except (ValueError, TypeError):
        return None

    def build(dark):
        params = [("center", "%.5f,%.5f" % (clat, clon)), ("zoom", str(zoom)), ("size", "640x480"), ("scale", "2"),
                  ("region", "VN"), ("language", "zh-CN" if lang == "zh" else lang), ("key", key)]
        params.extend(("style", st) for st in _ICON_STYLES)
        if dark:
            params.extend(("style", st) for st in _DARK_STYLES)
        query = urllib.parse.urlencode(params)
        sig = base64.urlsafe_b64encode(hmac.new(signing_key, ("/maps/api/staticmap?" + query).encode("utf-8"), hashlib.sha1).digest()).decode("ascii")
        _count_signed_url()
        return _BASE_URL + "?" + query + "&signature=" + sig
    cx, cy = px(clat, clon, zoom)
    spots = []
    for a, b in points:
        x, y = px(a, b, zoom)
        spots.append((round(50 + (x - cx) / 640 * 100, 1), round(50 + (y - cy) / 480 * 100, 1)))
    return {"url": build(False), "url_dark": build(True), "spots": spots}


def _count_signed_url():
    """OPSACT S25: one more signed URL today. Never raises: a locked or missing DB must not break a map."""
    try:
        from db import ops_act
        ops_act.bump_counter("maps_url")
    except Exception:
        pass


def fixed_map(*, lang="vi"):
    """RENTMAP 08/12: the one fixed Static Maps frame the renter pins on (same centre/zoom for everyone, so the
    page converts a tap into a point itself). Signed URLs (light, dark); None when the keys are absent."""
    from geo import near
    key = os.environ.get("GOOGLE_MAPS_KEY", "").strip()
    secret = os.environ.get("GOOGLE_MAPS_SIGNING_SECRET", "").strip()
    if not key or not secret:
        return None
    try:
        signing_key = base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4))
    except (ValueError, TypeError):
        return None

    def build(dark):
        params = [("center", "%.5f,%.5f" % near.MAP_CENTER), ("zoom", str(near.MAP_ZOOM)), ("size", "640x640"),
                  ("scale", "2"), ("region", "VN"), ("language", "zh-CN" if lang == "zh" else lang), ("key", key)]
        params.extend(("style", st) for st in _ICON_STYLES)
        if dark:
            params.extend(("style", st) for st in _DARK_STYLES)
        query = urllib.parse.urlencode(params)
        sig = base64.urlsafe_b64encode(hmac.new(signing_key, ("/maps/api/staticmap?" + query).encode("utf-8"),
                                                 hashlib.sha1).digest()).decode("ascii")
        _count_signed_url()
        return _BASE_URL + "?" + query + "&signature=" + sig
    return {"url": build(False), "url_dark": build(True), "center": list(near.MAP_CENTER), "zoom": near.MAP_ZOOM,
            "m_per_pct": near.metres_per_frame_pct()}
