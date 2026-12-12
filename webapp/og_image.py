"""OGIMG 07/12: the 1200x630 link-preview image of a /s/ page (phuong an 1 «anh tran, gia de len anh», Khanh 07/12).

Mock: C:/tmp/sdesign-0707/mock/og/og.css + o1-*.html (shots og-1-*.png). Pillow only; colours from og_colors (tokens
of the /s/ page); fonts are the self-hosted OFL subsets in webapp/static/v2/fonts/. Google ships each family as
separate latin / vietnamese / latin-ext files, so every character is drawn with the first file that really has
its glyph (glyph_font) - «Sơn Trà» needs latin for S, n, T, r, à and vietnamese for ơ.

The image is cached on disk as /media/og/<token>-<hash>.jpg (hash of everything drawn). Nothing here may break
link creation or the page: callers get None on any error and keep the old og:image.
"""
import hashlib
import io
import json
import logging
import math
import os
import re
import threading
import time
import unicodedata
import urllib.request

from PIL import Image, ImageDraw, ImageFont, ImageOps

from media import photos
from webapp import og_colors as C

log = logging.getLogger(__name__)

W, H = 1200, 630
VERSION = "o1-1"            # bump when the drawing changes: every cached image is redrawn
JPEG_QUALITY = 82
MAX_BYTES = 200 * 1024
SS = 4                      # supersampling for shapes and icons
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "v2", "fonts")
NAME_RE = re.compile(r"og/[A-Za-z0-9_-]{4,64}-[0-9a-f]{12}\.jpg")

_SUBSETS = ("latin", "vietnamese", "latin-ext")
FAMILIES = {
    "body500": [f"be-vietnam-pro-500-{s}.woff2" for s in _SUBSETS],
    "body600": [f"be-vietnam-pro-600-{s}.woff2" for s in _SUBSETS],
    "num700": [f"space-grotesk-700-{s}.woff2" for s in ("latin", "vietnamese")],
}

# Icon paths copied from the /s/ sprite (mock og/o1-mot-can.html): 24x24 viewBox, stroke 1.8, round caps.
ICONS = {
    "bed": "M3 19v-8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v8M3 15h18M7 9V6h4v3",
    "bath": "M4 12h16v2a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 20l-1 1M17 20l1 1",
    "area": "M4 4h16v16H4zM4 9h5M9 4v5M20 15h-5M15 20v-5",
    "home": "M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6",
    "tag": "M3 12V3h9l9 9-9 9zM7.5 7.5h.01",      # OGAUDIT 11/12: price line of the /m/ and /kho cards
}

_font_cache = {}
_glyph_cache = {}
_lock = threading.Lock()
_inflight = {}


# ---------------------------------------------------------------- fonts
def _font(name, size):
    key = (name, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(os.path.join(FONT_DIR, name), size)
    return _font_cache[key]


def _has_glyph(name, size, ch):
    """True when the font file draws *ch* itself (not its .notdef)."""
    key = (name, ch)
    if key not in _glyph_cache:
        f = _font(name, 40)

        def sig(c):
            m = f.getmask(c)
            return m.size, bytes(m), f.getlength(c)
        _glyph_cache[key] = sig(ch) != sig("\uffff")
    return _glyph_cache[key]


def glyph_font(ch, family, size):
    """The first subset file of *family* that has *ch*, or None (would be tofu)."""
    for name in FAMILIES[family]:
        if _has_glyph(name, size, ch):
            return _font(name, size)
    return None


def missing_glyphs(text, family):
    """Characters of *text* no subset of *family* can draw (for the tofu test)."""
    text = unicodedata.normalize("NFC", text)
    return [ch for ch in text if glyph_font(ch, family, 40) is None]


def _runs(text, family, size):
    """[(font, chunk)] - consecutive characters drawn by the same subset file."""
    out = []
    for ch in unicodedata.normalize("NFC", text):
        f = glyph_font(ch, family, size) or _font(FAMILIES[family][0], size)
        if out and out[-1][0] is f:
            out[-1][1] += ch
        else:
            out.append([f, ch])
    return out


def _adv(f, c, tabular):
    """Advance of one character; tabular=True gives every digit the width of 0 (CSS tabular-nums)."""
    return f.getlength("0") if tabular and c.isdigit() else f.getlength(c)


def text_width(text, family, size, spacing=0, tabular=False):
    if spacing or tabular:
        return sum(_adv(f, c, tabular) + spacing for f, chunk in _runs(text, family, size) for c in chunk)
    return sum(f.getlength(chunk) for f, chunk in _runs(text, family, size))


def draw_text(draw, x, baseline, text, family, size, fill, spacing=0, tabular=False):
    for f, chunk in _runs(text, family, size):
        if spacing or tabular:
            for c in chunk:
                adv = _adv(f, c, tabular)
                draw.text((x + (adv - f.getlength(c)) / 2, baseline), c, font=f, fill=fill, anchor="ls")
                x += adv + spacing
        else:
            draw.text((x, baseline), chunk, font=f, fill=fill, anchor="ls")
            x += f.getlength(chunk)
    return x


def _baseline(top, family, size, line_height):
    """CSS line box: the content area (ascent + descent) is centred in line-height."""
    asc, desc = _font(FAMILIES[family][0], size).getmetrics()
    return top + (line_height - (asc + desc)) / 2 + asc


def _fit(text, family, size, max_w):
    if text_width(text, family, size) <= max_w:
        return text
    while text and text_width(text + "…", family, size) > max_w:
        text = text[:-1]
    return text.rstrip(" ·,") + "…"


# ---------------------------------------------------------------- icons (tiny SVG path rasteriser)
def _path_points(d):
    """Polylines of an SVG path with M/L/H/V/A/Z (absolute + relative), arcs flattened."""
    tokens = re.findall(r"[MmLlHhVvAaZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    i, cmd = 0, None
    x = y = sx = sy = 0.0
    lines, cur = [], []

    def num():
        nonlocal i
        v = float(tokens[i])
        i += 1
        return v
    while i < len(tokens):
        if re.fullmatch(r"[A-Za-z]", tokens[i]):
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                cur.append((sx, sy))
                x, y = sx, sy
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            nx, ny = num(), num()
            x, y = (x + nx, y + ny) if rel else (nx, ny)
            if len(cur) > 1:
                lines.append(cur)
            cur = [(x, y)]
            sx, sy = x, y
            cmd = "l" if rel else "L"
        elif c == "L":
            nx, ny = num(), num()
            x, y = (x + nx, y + ny) if rel else (nx, ny)
            cur.append((x, y))
        elif c == "H":
            nx = num()
            x = x + nx if rel else nx
            cur.append((x, y))
        elif c == "V":
            ny = num()
            y = y + ny if rel else ny
            cur.append((x, y))
        elif c == "A":
            rx, ry, _rot, large, sweep, nx, ny = (num() for _ in range(7))
            ex, ey = (x + nx, y + ny) if rel else (nx, ny)
            cur.extend(_arc(x, y, rx, ry, int(large), int(sweep), ex, ey))
            x, y = ex, ey
    if len(cur) > 1:
        lines.append(cur)
    return lines


def _arc(x1, y1, r, _ry, large, sweep, x2, y2):
    """Circular arc (the sprite only uses circles, no rotation) as points, SVG endpoint parameterisation."""
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    d2 = dx * dx + dy * dy
    r = max(r, math.sqrt(d2)) if d2 else r
    if not d2:
        return [(x2, y2)]
    k = math.sqrt(max(0.0, (r * r - d2) / d2))
    if large == sweep:
        k = -k
    cx = (x1 + x2) / 2 + k * dy
    cy = (y1 + y2) / 2 - k * dx
    a1 = math.atan2(y1 - cy, x1 - cx)
    a2 = math.atan2(y2 - cy, x2 - cx)
    delta = a2 - a1
    if sweep and delta < 0:
        delta += 2 * math.pi
    elif not sweep and delta > 0:
        delta -= 2 * math.pi
    steps = max(4, int(abs(delta) / (math.pi / 16)))
    return [(cx + r * math.cos(a1 + delta * t / steps), cy + r * math.sin(a1 + delta * t / steps))
            for t in range(1, steps + 1)]


def _icon(name, size, color, stroke=1.8):
    """RGBA tile of one sprite icon, *size* px square."""
    big = size * SS
    layer = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(layer)
    scale = big / 24
    width = max(1, round(stroke * scale))
    for line in _path_points(ICONS[name]):
        pts = [(px * scale, py * scale) for px, py in line]
        d.line(pts, fill=255, width=width, joint="curve")
        for px, py in pts:
            d.ellipse((px - width / 2, py - width / 2, px + width / 2, py + width / 2), fill=255)
    mask = layer.resize((size, size), Image.LANCZOS)
    tile = Image.new("RGBA", (size, size), color + (0,))
    tile.putalpha(mask)
    return tile


def _pill(img, box, color):
    """Rounded (fully round) filled box, anti-aliased."""
    x0, y0, x1, y1 = [round(v) for v in box]
    w, h = x1 - x0, y1 - y0
    layer = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(layer).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), radius=h * SS // 2, fill=255)
    mask = layer.resize((w, h), Image.LANCZOS)
    img.paste(Image.new("RGB", (w, h), color), (x0, y0), mask)


def _circle(img, cx, cy, r, color):
    _pill(img, (cx - r, cy - r, cx + r, cy + r), color)


def _mark(img, x, y, size):
    """TrueNest Rc mark (webapp/static/brand/truenest-mark-small.svg, viewBox 64): clay circle + white roof
    and two-and-a-half waves, drawn at SS supersampling with round caps."""
    n = size * SS
    k = n / 64.0
    layer = Image.new("RGB", (n, n), C.PRIMARY)
    mask = Image.new("L", (n, n), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255)

    def tf(px, py):
        return ((32 + (px - 32) * 0.82) * k, (32 + (py - 32) * 0.82) * k)

    def stroke(pts, width, alpha):
        top = Image.new("L", (n, n), 0)
        d = ImageDraw.Draw(top)
        pts = [tf(*q) for q in pts]
        w = width * 0.82 * k
        d.line(pts, fill=alpha, width=round(w), joint="curve")
        for qx, qy in (pts[0], pts[-1]):
            d.ellipse((qx - w / 2, qy - w / 2, qx + w / 2, qy + w / 2), fill=alpha)
        layer.paste(Image.new("RGB", (n, n), (255, 255, 255)), (0, 0), top)

    def wave(x0, y0, cx, cy, x1, y1):
        return [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * cy + t * t * y1)
                for t in [i / 24 for i in range(25)]]

    stroke([(12, 22), (32, 8), (52, 22)], 5.5, 255)
    stroke(wave(14.1, 32.5, 32, 37.5, 49.9, 32.5), 4.5, 255)
    stroke(wave(16.2, 43, 32, 48, 47.8, 43), 4.5, 209)
    stroke(wave(18.3, 53.5, 32, 58.5, 45.7, 53.5), 4.5, 163)
    img.paste(layer.resize((size, size), Image.LANCZOS), (x, y), mask.resize((size, size), Image.LANCZOS))


# ---------------------------------------------------------------- photos
def load_photo(url):
    """PIL image of a listing photo: a local /media/ file, or our own R2 public URL. Raises on anything else."""
    url = str(url or "")
    if url.startswith("/media/"):
        name = url[len("/media/"):]
        if not photos.is_safe_local_photo_name(name):
            raise ValueError("unsafe media name")
        path = os.path.join(photos.get_photo_dir(), name)
        img = Image.open(path)
    else:
        base = photos._r2_public_base()
        if not base or not url.startswith(base + "/"):
            raise ValueError("photo not on our storage")
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = resp.read(photos.MAX_PHOTO_BYTES + 1)
        if len(data) > photos.MAX_PHOTO_BYTES:
            raise ValueError("photo too large")
        img = Image.open(io.BytesIO(data))
    img.draft("RGB", (W, H))
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def _cells(n):
    """Photo boxes of the mock grid (.o1 .grid n2/n3/n4, gap 6px)."""
    g = 6
    if n <= 1:
        return [(0, 0, W, H)]
    if n == 2:
        half = (W - g) // 2
        return [(0, 0, half, H), (half + g, 0, W, H)]
    row = (H - g) // 2
    if n == 3:
        left = round((W - g) * 2 / 3)
        return [(0, 0, left, H), (left + g, 0, W, row), (left + g, row + g, W, H)]
    half = (W - g) // 2
    return [(0, 0, half, row), (half + g, 0, W, row), (0, row + g, half, H), (half + g, row + g, W, H)]


def _scrim(img):
    """.o1 .scrim: bottom 380px, linear-gradient(to top, shade, scrim 45%, transparent)."""
    top = H - 380
    alpha = Image.new("L", (1, 380))
    for yy in range(380):
        t = (380 - yy) / 380          # 0 at the bottom edge, 1 at the top of the scrim
        if t <= 0.45:
            a = C.SHADE_ALPHA + (C.SCRIM_ALPHA - C.SHADE_ALPHA) * t / 0.45
        else:
            a = C.SCRIM_ALPHA * (1 - (t - 0.45) / 0.55)
        alpha.putpixel((0, yy), round(255 * a))
    alpha = alpha.resize((W, 380))
    img.paste(Image.new("RGB", (W, 380), C.SCRIM_RGB), (0, top), alpha)


AVATAR = 64


def _avatar(img, x, cy, url, initial, photo_loader):
    """OGAUDIT 11/12: 64px round avatar at (x, centre cy) with a 3px light ring; the photo when it loads, else the clay
    circle with the initial (like the /m/ header). -> x where the name starts."""
    r = AVATAR // 2
    _circle(img, x + r, cy, r + 3, C.SURFACE)
    face = None
    if url:
        try:
            face = ImageOps.fit(photo_loader(url).convert("RGB"), (AVATAR, AVATAR), Image.LANCZOS)
        except Exception:
            face = None
    if face is not None:
        mask = Image.new("L", (AVATAR * SS, AVATAR * SS), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, AVATAR * SS - 1, AVATAR * SS - 1), fill=255)
        img.paste(face, (round(x), round(cy - r)), mask.resize((AVATAR, AVATAR), Image.LANCZOS))
    else:
        _circle(img, x + r, cy, r, C.PRIMARY)
        ch = (initial or "?")[:1].upper()
        tw = text_width(ch, "body600", 30)
        draw_text(ImageDraw.Draw(img), x + r - tw / 2, _baseline(cy - 15, "body600", 30, 30), ch, "body600", 30,
                  C.ON_PRIMARY)
    return x + AVATAR + 18


# ---------------------------------------------------------------- the card
def render(spec, photo_loader=load_photo):
    """JPEG bytes of the card. spec: lang, kind ('one'|'many'), photos [urls], price_big, price_small, name,
    specs [(icon, text)], status (state, label) | None. Raises when a listed photo cannot be loaded."""
    images = [photo_loader(u) for u in spec.get("photos") or []]
    img = Image.new("RGB", (W, H), C.SURFACE)
    text_color = C.ON_SCRIM
    if images:
        for im, box in zip(images, _cells(len(images))):
            bw, bh = box[2] - box[0], box[3] - box[1]
            img.paste(ImageOps.fit(im, (bw, bh), Image.LANCZOS), box[:2])
        _scrim(img)
    else:
        # .o1.nophoto: clay background, faint house top-right (300px, stroke 1.2, padding 90px 70px 0 0)
        img.paste(C.HERO_BG, (0, 0, W, H))
        house = _icon("home", 300, C.HERO_LINE, stroke=1.2)
        img.paste(house, (W - 70 - 300, 90), house)
        text_color = C.HERO_FG
    draw = ImageDraw.Draw(img)

    # brand pill (.o1 .top): left 40 top 36, padding 10 22 10 10, mark 46 round, gap 14, 600 30px
    bw = text_width("TrueNest", "body600", 30)
    _pill(img, (40, 36, 40 + 10 + 46 + 14 + bw + 22, 36 + 66), C.SURFACE)
    _mark(img, 40 + 10, 36 + 10, 46)
    draw_text(draw, 40 + 10 + 46 + 14, _baseline(36 + 33 - 15, "body600", 30, 30), "TrueNest", "body600", 30, C.INK)

    # status chip (.o1 .chip): right 40 top 40, padding 12 24, 600 28px
    status = spec.get("status")
    if status:
        state, label = status
        bg, fg = C.STATUS.get(state, C.STATUS["open"])
        cw = text_width(label, "body600", 28)
        x1 = W - 40
        x0 = x1 - cw - 48
        _pill(img, (x0, 40, x1, 40 + 52), bg)
        draw_text(draw, x0 + 24, _baseline(40 + 12, "body600", 28, 28), label, "body600", 28, fg)

    # text block (.o1 .txt): left 48, right 48, bottom 44; price 120 (96 for many) / name 46 lh 1.15 / specs 34
    max_w = W - 96
    psize = 120 if spec.get("kind") == "one" else 96
    specs = [(ic, t) for ic, t in spec.get("specs") or [] if t]
    blocks = []
    if spec.get("price_big"):
        blocks.append(("price", psize))
    blocks.append(("name", 46 * 1.15))
    if specs:
        blocks.append(("specs", 38))
    total = sum(h for _, h in blocks) + 18 * (len(blocks) - 1)
    y = H - 44 - total
    for kind, h in blocks:
        if kind == "price":
            x = draw_text(draw, 48, _baseline(y, "num700", psize, psize), spec["price_big"], "num700", psize,
                          text_color, spacing=-2, tabular=True)
            small = spec.get("price_small") or ""
            if small:
                draw_text(draw, x + 10, _baseline(y, "num700", psize, psize), small, "body500", 40, text_color)
        elif kind == "name":
            nx = 48
            if "avatar" in spec:      # OGAUDIT 11/12 (/m/<name> card): round photo or initial before the name
                nx = _avatar(img, 48, y + h / 2, spec.get("avatar"), spec.get("initial") or "", photo_loader)
                draw = ImageDraw.Draw(img)
            name = _fit(spec.get("name") or "", "body600", 46, max_w - (nx - 48))
            draw_text(draw, nx, _baseline(y, "body600", 46, h), name, "body600", 46, text_color)
        else:
            x = 48
            for idx, (ic, label) in enumerate(specs):
                label = _fit(label, "body500", 34, max_w - 50) if len(specs) == 1 else label
                need = 38 + 12 + text_width(label, "body500", 34)
                if idx and x + need > 48 + max_w:
                    break
                tile = _icon(ic, 38, text_color)
                img.paste(tile, (round(x), round(y)), tile)
                end = draw_text(draw, x + 38 + 12, _baseline(y + 2, "body500", 34, 34), label, "body500", 34,
                                text_color)
                x = end + 30
        y += h + 18

    for q in (JPEG_QUALITY, 76, 70, 62, 52, 42, 32):
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
        if buf.tell() < MAX_BYTES:
            break
    return buf.getvalue()


# ---------------------------------------------------------------- cache on disk
def og_dir():
    return os.path.join(photos.get_photo_dir(), "og")


def spec_hash(spec):
    raw = json.dumps([VERSION, spec], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def url_for(token, spec):
    return f"/media/og/{token}-{spec_hash(spec)}.jpg"


def _path_for(token, spec):
    return os.path.join(og_dir(), f"{token}-{spec_hash(spec)}.jpg")


def _write(token, spec):
    """Draw and store the card; drop this token's older cards. Errors are logged, never raised."""
    path = _path_for(token, spec)
    try:
        data = render(spec)
        os.makedirs(og_dir(), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, path)
        keep = os.path.basename(path)
        for old in os.listdir(og_dir()):
            if old.startswith(token + "-") and old.endswith(".jpg") and old != keep:
                try:
                    os.remove(os.path.join(og_dir(), old))
                except OSError:
                    pass
        return True
    except Exception:
        log.warning("og image render failed token=%s", str(token)[:4] + "…", exc_info=True)
        return False
    finally:
        with _lock:
            _inflight.pop(path, None)


def cached(token, spec):
    """OGAUDIT 11/12 (Khanh «không làm chậm app»): URL of the card only when it is already on disk; never draws. For a page
    opened by a person: one stat, no Pillow work in the request process. Never raises."""
    try:
        if not token or not re.fullmatch(r"[A-Za-z0-9_-]{4,64}", str(token)):
            return None
        return url_for(token, spec) if os.path.isfile(_path_for(token, spec)) else None
    except Exception:
        return None


def ensure(token, spec, wait=1.0):
    """URL of the card when it exists or was drawn within *wait* seconds, else None (caller keeps the old image).
    wait=0 starts the drawing in the background and returns at once; wait=None draws in this thread."""
    try:
        if not token or not re.fullmatch(r"[A-Za-z0-9_-]{4,64}", str(token)):
            return None
        path = _path_for(token, spec)
        if os.path.isfile(path):
            return url_for(token, spec)
        if wait is None:
            with _lock:
                _inflight[path] = None
            return url_for(token, spec) if _write(token, spec) else None
        with _lock:
            th = _inflight.get(path)
            if th is None:
                th = threading.Thread(target=_write, args=(token, spec), name="og-image", daemon=True)
                _inflight[path] = th
                th.start()
        if wait:
            th.join(wait)
        return url_for(token, spec) if os.path.isfile(path) else None
    except Exception:
        log.warning("og image ensure failed", exc_info=True)
        return None


def serve_path(name):
    """Local file for a /media/og/... request, or None."""
    if not NAME_RE.fullmatch(name or ""):
        return None
    folder = os.path.realpath(og_dir())
    full = os.path.realpath(os.path.join(folder, name[len("og/"):]))
    if os.path.dirname(full) != folder or not os.path.isfile(full):
        return None
    return full
