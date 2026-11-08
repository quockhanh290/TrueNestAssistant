"""OSM tile rendering and local storage for approximate listing maps."""
import hashlib
import io
import logging
import math
import os
import time
import urllib.parse
import urllib.request

from PIL import Image

import photos

logger = logging.getLogger(__name__)


OSM_ATTRIBUTION = "© OpenStreetMap contributors"
USER_AGENT = "TrueNestAssistant/1.0 (listing map; contact via the TrueNest bot)"
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# Primary first, then the fallback (same OSM data and z/x/y scheme; same attribution).
TILE_URLS = (TILE_URL, "https://tile.openstreetmap.de/{z}/{x}/{y}.png")
ZOOM = {"building": 17, "street": 16, "ward": 14}
IMAGE_SIZE = (1280, 640)
TILE_DELAY_S = 0.3
TILE_MAX_AGE_S = 7 * 86400


def http_get(url, headers, timeout):
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        return response.read()


def _sleep(seconds):
    time.sleep(seconds)


def fetch_tile(z, x, y):
    folder = os.path.join(photos.get_photo_dir(), "_tiles")
    path = os.path.join(folder, f"{z}_{x}_{y}.png")
    try:
        if os.path.getmtime(path) >= time.time() - TILE_MAX_AGE_S:
            return open(path, "rb").read()
    except OSError:
        pass
    for template in TILE_URLS:
        url = template.format(z=z, x=x, y=y)
        try:
            data = http_get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
            Image.open(io.BytesIO(data)).verify()
        except Exception as exc:
            logger.warning("map tile %s/%s/%s from %s failed: %s: %s", z, x, y,
                           urllib.parse.urlsplit(url).hostname, type(exc).__name__, exc)
            continue
        try:
            os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
        except OSError as exc:
            logger.warning("map tile %s/%s/%s cache write failed: %s", z, x, y, exc)
        return data
    try:
        os.unlink(path)
    except OSError:
        pass
    return None


def _world_pixel(lat, lon, zoom):
    scale = 256 * (2 ** zoom)
    x = (float(lon) + 180.0) / 360.0 * scale
    sine = math.sin(math.radians(float(lat)))
    y = (0.5 - math.log((1 + sine) / (1 - sine)) / (4 * math.pi)) * scale
    return x, y


def render_map_image(target):
    try:
        zoom = ZOOM[target["level"]] + 1
        gx, gy = _world_pixel(target["lat"], target["lon"], zoom)
        left = int(round(gx - IMAGE_SIZE[0] / 2))
        top = int(round(gy - IMAGE_SIZE[1] / 2))
        right, bottom = left + IMAGE_SIZE[0], top + IMAGE_SIZE[1]
        tile_left, tile_top = left // 256, top // 256
        tile_right, tile_bottom = (right - 1) // 256, (bottom - 1) // 256
        cols = tile_right - tile_left + 1
        rows = tile_bottom - tile_top + 1
        canvas = Image.new("RGB", (cols * 256, rows * 256))
        requested = 0
        for row, y in enumerate(range(tile_top, tile_bottom + 1)):
            for col, x in enumerate(range(tile_left, tile_right + 1)):
                if requested:
                    _sleep(TILE_DELAY_S)
                data = fetch_tile(zoom, x % (2 ** zoom), y)
                requested += 1
                if data is None:
                    return None
                tile = Image.open(io.BytesIO(data)).convert("RGB")
                if tile.size != (256, 256):
                    tile = tile.resize((256, 256))
                canvas.paste(tile, (col * 256, row * 256))
        crop_left = left - tile_left * 256
        crop_top = top - tile_top * 256
        image = canvas.crop((crop_left, crop_top,
                             crop_left + IMAGE_SIZE[0], crop_top + IMAGE_SIZE[1]))
        out = io.BytesIO()
        image.save(out, format="PNG")
        return out.getvalue()
    except Exception:
        return None


def store_map_image(png_bytes, src_key):
    name = hashlib.sha256(src_key.encode("utf-8")).hexdigest()[:32] + ".png"
    folder = photos.get_photo_dir()
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        with open(path, "wb") as f:
            f.write(png_bytes)
    return "/media/" + name
