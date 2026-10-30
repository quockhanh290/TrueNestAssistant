"""OSM tile rendering and local storage for approximate listing maps."""
import hashlib
import io
import math
import os
import time
import urllib.request

from PIL import Image, ImageDraw, ImageFont

import photos


OSM_ATTRIBUTION = "© OpenStreetMap contributors"
USER_AGENT = "TrueNestAssistant/1.0 (listing map; contact via the TrueNest bot)"
TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
ZOOM = {"building": 17, "street": 16, "ward": 14}
IMAGE_SIZE = (640, 400)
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
    try:
        data = http_get(TILE_URL.format(z=z, x=x, y=y),
                        headers={"User-Agent": USER_AGENT}, timeout=15)
        Image.open(io.BytesIO(data)).verify()
        os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return data
    except Exception:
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
        zoom = ZOOM[target["level"]]
        gx, gy = _world_pixel(target["lat"], target["lon"], zoom)
        tx, ty = int(gx // 256), int(gy // 256)
        canvas = Image.new("RGB", (768, 768))
        requested = 0
        for row, y in enumerate(range(ty - 1, ty + 2)):
            for col, x in enumerate(range(tx - 1, tx + 2)):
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
        cx = 256 + (gx - tx * 256)
        cy = 256 + (gy - ty * 256)
        left, top = int(round(cx - IMAGE_SIZE[0] / 2)), int(round(cy - IMAGE_SIZE[1] / 2))
        right, bottom = left + IMAGE_SIZE[0], top + IMAGE_SIZE[1]
        image = Image.new("RGB", IMAGE_SIZE, canvas.getpixel((0, 0)))
        source = (max(0, left), max(0, top), min(768, right), min(768, bottom))
        piece = canvas.crop(source)
        image.paste(piece, (source[0] - left, source[1] - top))

        draw = ImageDraw.Draw(image)
        mpp = 156543.03392 * math.cos(math.radians(float(target["lat"]))) / (2 ** zoom)
        radius = float(target["radius_m"]) / mpp
        center = (IMAGE_SIZE[0] / 2, IMAGE_SIZE[1] / 2)
        box = (center[0] - radius, center[1] - radius,
               center[0] + radius, center[1] + radius)
        draw.ellipse(box, outline=(220, 40, 55), width=4)
        font = ImageFont.load_default()
        text_box = draw.textbbox((0, 0), OSM_ATTRIBUTION, font=font)
        tw, th = text_box[2] - text_box[0], text_box[3] - text_box[1]
        x, y = IMAGE_SIZE[0] - tw - 8, IMAGE_SIZE[1] - th - 6
        draw.rectangle((x - 4, y - 3, IMAGE_SIZE[0], IMAGE_SIZE[1]), fill=(255, 255, 255))
        draw.text((x, y), OSM_ATTRIBUTION, fill=(30, 30, 30), font=font)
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
