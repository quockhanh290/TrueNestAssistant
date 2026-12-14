"""NAMEBAR 11/12 (viec H, Khanh duyet mau 11/12): dai ten moi gioi tren anh can tai tu man soan bai.

Dac ta: docs/design/namebar-2026-12-11.md. Mau duyet: watermark_mock5.py (h_final = kieu kem, h_clear = kieu trong).
Anh goc tren may chu khong bi doi; ban co dai ten chi ve luc tai.
"""
import base64
import hashlib
import hmac
import io
import json
import os
import time
import urllib.request
from contextlib import closing

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from webapp import og_colors as C
from webapp import og_image as O

WIDTH = 1600            # every size below is for an output 1600 px wide
BAR = 60
STYLES = ("kem", "trong")
NAME_MAX = 420          # px; longer names are cut with «…»
SIZE = 20               # info line
BRAND_SIZE = 18         # «powered by … TrueNest»
SEP = "  ·  "
TTL = 30 * 60
DEFAULT_HOST = "app.truenest.vn"
FALLBACK_NAME = "Môi giới"
FALLBACK_NAME_EN = "Agent"    # ENALL2 12/12: chủ ảnh chọn English (brokers.ui_lang); ngôn ngữ của khách xem ảnh thì không biết
_PREFIX = "/api/namedphoto/"


# ---------------------------------------------------------------- photo in
def open_photo(data):
    """PIL RGB image from bytes, turned the way the camera meant (EXIF)."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def _fit_width(img):
    w, h = img.size
    return img.resize((WIDTH, max(1, round(h * WIDTH / w))), Image.LANCZOS)


# ---------------------------------------------------------------- text line
def _cut(text, family, size, max_w):
    if O.text_width(text, family, size) <= max_w:
        return text
    while text and O.text_width(text + "…", family, size) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def _fallback(info):
    return FALLBACK_NAME_EN if info.get("lang") == "en" else FALLBACK_NAME


def _parts(info):
    """[(text, family, role)] of the info line; role picks the colour."""
    name = _cut((info.get("name") or "").strip() or _fallback(info), "body600", SIZE, NAME_MAX)
    parts = [(name, "body600", "ink")]
    phone = (info.get("phone") or "").strip()
    if phone:
        parts += [(SEP, "body500", "muted"), (phone, "num700", "ink")]
    link = (info.get("link") or "").strip()
    if link:
        parts += [(SEP, "body500", "muted"), (link, "body500", "link")]
    return parts


def _w(text, family, size):
    return O.text_width(text, family, size, tabular=(family == "num700"))


def info_width(info):
    """Width in px of «name · phone · link» (after the name is cut); no avatar, no brand block."""
    return sum(_w(t, f, SIZE) for t, f, _ in _parts(info))


def _put(img, x, baseline, text, family, size, fill):
    O.draw_text(ImageDraw.Draw(img), x, baseline, text, family, size, fill, tabular=(family == "num700"))
    return x + _w(text, family, size)


def _initials(info):
    ini = (info.get("initials") or "").strip()
    if ini:
        return ini[:2].upper()
    words = ((info.get("name") or "").strip() or _fallback(info)).split()
    return (words[0][0] + (words[-1][0] if len(words) > 1 else "")).upper()


def _avatar(img, cx, cy, r, info):
    pic = info.get("avatar")
    if pic is not None:
        n = r * 2 * O.SS
        face = ImageOps.fit(pic.convert("RGB"), (n, n), Image.LANCZOS)
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, n - 1, n - 1), fill=255)
        img.paste(face.resize((r * 2, r * 2), Image.LANCZOS), (round(cx - r), round(cy - r)),
                  mask.resize((r * 2, r * 2), Image.LANCZOS))
        return
    O._circle(img, round(cx), round(cy), r, C.PRIMARY)
    ini = _initials(info)
    s = round(r * 0.78)
    O.draw_text(ImageDraw.Draw(img), cx - O.text_width(ini, "body600", s) / 2, cy + s * 0.36, ini, "body600", s,
                C.ON_PRIMARY)


# ---------------------------------------------------------------- render
def render(img, info):
    """The photo with the name bar. info: name, phone, initials, avatar (PIL|None), link (str|None), brand, style."""
    im = _fit_width(img.convert("RGB"))
    h = im.height
    clear = info.get("style") == "trong"
    if clear:
        top = h - BAR
        band = im.crop((0, top, WIDTH, h)).filter(ImageFilter.GaussianBlur(18))
        band = Image.blend(band, Image.new("RGB", (WIDTH, BAR), C.NAMEBAR_DARK_TINT), 0.45)
        im.paste(band, (0, top))
        can, cy, base, bbase, d0 = im, top + BAR / 2, top + 37, top + 36, top + 18
        cols = {"ink": C.ON_SCRIM, "muted": C.NAMEBAR_GLASS_MUTED, "link": C.NAMEBAR_GLASS_LINK}
        divider, brand_ink = C.NAMEBAR_GLASS_MUTED, C.ON_SCRIM
    else:
        can = Image.new("RGB", (WIDTH, h + BAR), C.SURFACE)
        can.paste(im, (0, 0))
        ImageDraw.Draw(can).rectangle((0, h, WIDTH - 1, h + 1), fill=C.PRIMARY)   # 2 px clay line
        cy, base, bbase, d0 = h + 2 + (BAR - 2) / 2, h + 38, h + 37, h + 19
        cols = {"ink": C.INK, "muted": C.NAMEBAR_MUTED, "link": C.PRIMARY}
        divider, brand_ink = C.NAMEBAR_MUTED, C.INK
    x = 32
    _avatar(can, x + 17, cy, 17, info)
    x += 34 + 12
    for text, family, role in _parts(info):
        x = _put(can, x, base, text, family, SIZE, cols[role])
    if info.get("brand", True):
        x += 22
        ImageDraw.Draw(can).rectangle((round(x), d0, round(x) + 1, d0 + 26), fill=divider)
        x += 20
        x = _put(can, x, bbase, "powered by ", "body500", BRAND_SIZE, cols["muted"]) + 2
        if clear:
            O._circle(can, round(x) + 12, round(d0) + 12, 13, C.ON_SCRIM)
        O._mark(can, round(x), round(d0), 24)
        x += 24 + 7
        _put(can, x, bbase, "TrueNest", "body600", BRAND_SIZE, brand_ink)
    return can


def render_jpeg(img, info):
    buf = io.BytesIO()
    render(img, info).save(buf, "JPEG", quality=90)
    return buf.getvalue()


# ---------------------------------------------------------------- broker data
def format_phone(raw):
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    if len(digits) == 10 and digits.startswith("0"):
        return f"{digits[:4]} {digits[4:7]} {digits[7:]}"
    return str(raw or "").strip()


def _host():
    try:
        from db import send_rules
        base = (send_rules.public_base_url() or "").strip()
    except Exception:
        base = ""
    for scheme in ("https://", "http://"):
        if base.startswith(scheme):
            base = base[len(scheme):]
    return base.rstrip("/") or DEFAULT_HOST


def _local_media(url):
    from media import photos
    if not isinstance(url, str) or not url.startswith("/media/"):
        return None
    name = url[len("/media/"):]
    if not photos.is_safe_local_photo_name(name):
        return None
    path = os.path.join(photos.get_photo_dir(), name)
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def card_info(broker_id):
    """Everything the bar shows for this broker, with the plan rules applied now (spec 1.3)."""
    import db
    from db import broker_page, gate
    from db.core import connect
    with closing(connect()) as conn:
        row = conn.execute("SELECT display_name, name, phone FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
    name = ((row["display_name"] or row["name"] or "") if row else "").strip()
    settings = db.get_post_settings(broker_id)
    style = settings.get("photo_namebar_style") if settings.get("photo_namebar_style") in STYLES else "kem"
    can_hide = gate.feature_refusal(broker_id, "namebar_nobrand") is None
    brand = settings.get("photo_namebar_brand") is not False or not can_hide
    link, avatar = None, None
    page = None
    try:
        if broker_page.page_open(broker_id):
            page = broker_page.get_or_create_page(broker_id)
            link = f"{_host()}/m/{page['slug']}"
        else:
            page = broker_page.get_page(broker_id)
    except Exception:
        page = None
    data = _local_media((page or {}).get("avatar_url") if page else None)
    if data:
        try:
            avatar = open_photo(data)
        except Exception:
            avatar = None
    return {"name": name, "phone": format_phone(row["phone"] if row else ""), "initials": "", "avatar": avatar,
            "link": link, "brand": brand, "style": style, "lang": _lang(broker_id)}


def _lang(broker_id):
    try:
        from core.broker_lang import broker_lang
        return broker_lang(broker_id)
    except Exception:  # noqa: BLE001 - never break a photo over the language
        return "vi"


def settings_extra(broker_id):
    """GET /api/post-settings 'namebar': what the Settings screen needs to lock or show."""
    from db import broker_page, gate
    can_hide = gate.feature_refusal(broker_id, "namebar_nobrand") is None
    link = None
    try:
        if broker_page.page_open(broker_id):
            link = f"{_host()}/m/{broker_page.get_or_create_page(broker_id)['slug']}"
    except Exception:
        link = None
    return {"can_hide_brand": can_hide, "link": link}


# ---------------------------------------------------------------- signed URL
def _key(bot_token):
    return hmac.new(b"TrueNest named photo", bot_token.encode(), hashlib.sha256).digest()


def sign(listing_id, entry_id, broker_id, bot_token, now=None):
    if not bot_token:
        return None
    payload = {"l": listing_id, "e": entry_id, "u": int(broker_id),
               "x": int(time.time() if now is None else now) + TTL}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    body = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    return _PREFIX + body + "." + hmac.new(_key(bot_token), body.encode(), hashlib.sha256).hexdigest()


def verify(value, bot_token, now=None):
    """(payload, None) or (None, reason): signature and expiry are checked before any DB access."""
    if not bot_token or not isinstance(value, str) or "." not in value:
        return None, "malformed"
    if value.startswith(_PREFIX):
        value = value[len(_PREFIX):]
    body, sig = value.rsplit(".", 1)
    expected = hmac.new(_key(bot_token), body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None, "bad_signature"
    try:
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode())
        if not all(payload.get(k) for k in ("l", "e", "u", "x")):
            return None, "malformed"
        payload["u"], payload["x"] = int(payload["u"]), int(payload["x"])
    except (TypeError, ValueError, UnicodeDecodeError):
        return None, "malformed"
    if payload["x"] < int(time.time() if now is None else now):
        return None, "expired"
    return payload, None


# ---------------------------------------------------------------- listing photos
def listing_items(broker_id, listing_id, bot_token, now=None):
    """[{id, url, file_name}] for every photo of an owned listing (the route checks ownership)."""
    import db
    from media import listing_photos
    listing = db.get_listing(listing_id)
    if not listing:
        return []
    out = []
    for n, entry in enumerate(listing_photos.list_entries(listing), 1):
        url = sign(listing_id, entry["id"], broker_id, bot_token, now=now)
        if url:
            out.append({"id": entry["id"], "url": url, "file_name": f"truenest-{listing_id}-{n}.jpg"})
    return out


def photo_for(payload, bot_token):
    """(bytes, file_name) of the signed photo after re-checking owner + entry, or (None, reason)."""
    import db
    from media import listing_photos, photos
    listing = db.get_listing(payload.get("l"))
    if not listing or listing.get("broker_id") != payload.get("u") or listing.get("status") == "deleted":
        return None, "not_found"
    entries = listing_photos.list_entries(listing)
    pos = next((i for i, e in enumerate(entries, 1) if e["id"] == payload.get("e")), None)
    if not pos:
        return None, "not_found"
    entry = entries[pos - 1]
    name = f"truenest-{payload['l']}-{pos}.jpg"
    url = listing_photos.web_url(entry)
    data = None
    try:
        if url and url.startswith("/media/"):
            data = _local_media(url)
        elif url:
            base = photos._r2_public_base()
            if base and url.startswith(base + "/"):
                with urllib.request.urlopen(url, timeout=8) as resp:
                    data = resp.read(photos.MAX_PHOTO_BYTES + 1)
                if len(data) > photos.MAX_PHOTO_BYTES:
                    data = None
        if data is None and entry.get("telegram_file_id") and bot_token:
            path = photos._get_file_path(entry["telegram_file_id"], bot_token)
            data = photos._download_file(path, bot_token) if path else None
            if data and len(data) > 20 * 1024 * 1024:
                data = None
    except Exception:
        data = None
    return (data, name) if data else (None, "photo_unavailable")
