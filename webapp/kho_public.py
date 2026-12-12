"""KHO PUBLIC K2 (owner decisions 17/11/2026): the read side of the public stock page /kho.

Public (no Telegram auth, no ownership layer), noindex, framed by nobody. Everything comes from
db.public_stock.public_stock, which already drops phones, streets and internal ids; this module only filters, pages
and rate-limits. The result is cached for CACHE_SECONDS (grouping reads every photo hash once; a visitor refreshing
must not repeat that). Photos: only entries with a public web_url are shown (a Telegram-only photo has no public URL).
"""
import logging
import os
import re
import threading
import time
import unicodedata
from html import escape
from urllib.parse import unquote

from db.rate_limit import PersistentWindow
from db import kho_metrics, kho_review, public_stock
from geo import market
from listings import listing_codes

CACHE_SECONDS = 60
PER_MINUTE = 60          # per visitor IP, GET list and detail together
MAX_LIMIT = 50
DEFAULT_LIMIT = 20
LANGS = ("vi", "en")
LABEL_LANGS = ("vi", "en", "ko", "zh", "ru")   # the code table (type, furnishing, pets, amenities...) speaks all five
LABEL_FIELDS = ("property_type", "furnishing", "pet_policy", "balcony_direction", "amenities")
# Codes the parser/older rows wrote that are not in the catalogue: they show the catalogue label of the code they mean,
# in every language, instead of the raw word. Targets must be catalogue codes (test_kho_rawwords.py keeps that true).
LABEL_ALIASES = {
    "pet_policy": {"no": "not_allowed", "none": "not_allowed", "no_pets": "not_allowed", "yes": "allowed"},
    "furnishing": {"none": "empty"},
    "amenities": {"washer": "washing_machine", "laundry": "laundry_service"},
}
MARKET_CACHE_SECONDS = 300
SEARCH_TYPE_LABELS = {
    "apartment": ("căn hộ", "apartment"),
    "house": ("nhà", "house"),
    "studio": ("studio", "studio"),
    "villa": ("biệt thự", "villa"),
}

DB_PATH = None          # None = the production database; a test points it at a temporary file
_rate = PersistentWindow("kho", PER_MINUTE, 60)    # SIPLIMIT: survives a restart


def _rate_hit(ip, kind="kho"):
    """One visit from ``ip``; the per-minute limit is the admin setting KHO_WEB_PER_MINUTE (default 60).
    OPS2 06/12: over the cap -> bot-ops alert (kind 'kho'), throttled in public_rate."""
    from db import settings
    _rate.limit = int(settings.get("KHO_WEB_PER_MINUTE"))
    ok = _rate.hit(ip or "unknown", time.monotonic())
    if not ok:
        _cap_alert(ip, kind)
    return ok


def rate_hit_plain(ip, kind):
    """The broker page /m/ shares the window but not the settings read (unchanged); same alert as _rate_hit."""
    ok = _rate.hit(ip or "unknown", time.monotonic())
    if not ok:
        _cap_alert(ip, kind)
    return ok


def _cap_alert(ip, kind):
    try:
        import public_rate
        public_rate.note_cap_hit(kind, ip)
    except Exception:
        logging.getLogger(__name__).warning("kho_public: cap alert failed", exc_info=True)
_lock = threading.Lock()
_cache = {}
_renter_bot_missing_logged = False


def _renter_bot_meta():
    """Public request availability; report a missing bot configuration once per process."""
    global _renter_bot_missing_logged
    renter_bot = (os.environ.get("RENTER_BOT_USERNAME") or "").strip().lstrip("@")
    if not renter_bot:
        with _lock:
            should_log = not _renter_bot_missing_logged
            _renter_bot_missing_logged = True
        if should_log:
            logging.getLogger(__name__).error(
                "RENTER_BOT_USERNAME is missing; /kho viewing requests are unavailable")
    return {"renter_bot": renter_bot, "request_unavailable": not bool(renter_bot)}


def forget_stock():
    """Drop the cached stock (after an admin label/publish/unmerge) so /kho shows the change at once."""
    with _lock:
        _cache.clear()


def reset():
    """Test hook: forget the cache and the rate counters."""
    forget_stock()
    _rate.clear()


def _enabled():
    from db import settings
    return bool(settings.get("RENTER_STOCK_ENABLED"))


_CLOSED = {   # KHOINVITE 09/12: vi/en Khanh duyệt 09/12; ko/zh/ru viết tạm, chờ soát chéo
    "vi": "Trang này chưa mở. Mời bạn quay lại sau.",
    "en": "This page is not open yet. Please come back later.",
    "ru": "Эта страница пока не открыта. Загляните позже.",
    "zh": "此页面暂未开放，请稍后再来。",
    "ko": "이 페이지는 아직 열리지 않았습니다. 나중에 다시 오세요.",
}
CLOSED_API = ({"error": "not_open", "error_vi": _CLOSED["vi"]}, 404)


def closed_page(lang):
    lang = _lang(lang)
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><meta name="robots" content="noindex"><title>TrueNest</title></head>'
            '<body style="font-family:sans-serif;padding:40px 20px;text-align:center"><p>%s</p></body></html>'
            % (lang, escape(_CLOSED[lang]))), 200


def _lang(value):
    value = (value or "").strip().lower()[:2]
    return value if value in LANGS else "vi"


def _stock(lang, path=None):
    path = path or DB_PATH
    now = time.monotonic()
    with _lock:
        hit = _cache.get((path, lang))
        if hit and now - hit[0] < CACHE_SECONDS:
            return hit[1]
    entries = public_stock.public_stock(path, lang)
    with _lock:
        _cache[(path, lang)] = (now, entries)
    return entries


def _index(lang, path=None):
    """{copy id: entry id} of the published merges; computed only when an id is not an entry id itself."""
    path = path or DB_PATH
    now = time.monotonic()
    with _lock:
        hit = _cache.get((path, lang, "index"))
        if hit and now - hit[0] < CACHE_SECONDS:
            return hit[1]
    index = public_stock.stock_index_only(path, lang)
    with _lock:
        _cache[(path, lang, "index")] = (now, index)
    return index


def _track(kind, req, client_ip, entry=None, path=None):
    """KHOREVIEW2 L3: one event, written by the server (no cookie, no stored IP). Never raises, never changes the answer."""
    if req is None:
        return
    try:
        kho_metrics.record(kind, client_ip, getattr(req, "user_agent", None), entry=entry,
                           referer=getattr(req, "referer", None), query=getattr(req, "q", None),
                           path=path or DB_PATH)
    except Exception:
        pass


# CUTFIELDS 06/12: internal numbers the page never reads (no JS in static/ uses them); the entry keeps them for the
# bot and the admin, only the public web JSON drops them.
WEB_HIDDEN = ("quality", "other_prices")


def _web_photos(entry):
    return [p for p in entry.get("photos") or () if p.get("web_url")]


def _card(entry):
    photos = _web_photos(entry)
    out = {k: v for k, v in entry.items() if k not in ("photos", "description") + WEB_HIDDEN}
    out["thumb"] = photos[0]["web_url"] if photos else None
    out["photo_count"] = len(photos)
    return out


def _int(value):
    if value in (None, ""):
        return None
    if not re.fullmatch(r"\d{1,12}", str(value)):
        raise ValueError(value)
    return int(value)


def _market_parsed(entry):
    return {key: entry.get(key) for key in ("district", "bedrooms", "property_type", "price_vnd")}


def _norm(text):
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def _search_norm(text):
    text = str(text or "").replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).lower()


def _search_words(query):
    return _search_norm(str(query or "")[:60]).split()


def _search_text(entry):
    kind = entry.get("property_type")
    labels = SEARCH_TYPE_LABELS.get(kind, ("", ""))
    bedrooms = entry.get("bedrooms")
    rooms = "%s pn %s br" % (bedrooms, bedrooms) if bedrooms is not None else ""
    return _search_norm(" ".join((entry.get("ward") or "", entry.get("district") or "", *labels, rooms)))


def list_stock(query, client_ip, path=None, req=None):
    """(json, status) for GET /api/kho."""
    if not _enabled():
        return CLOSED_API
    if not _rate_hit(client_ip):
        return {"error": "rate_limited"}, 429
    try:
        low, high = _int(query.get("min_price")), _int(query.get("max_price"))
        page = max(1, _int(query.get("page")) or 1)
        limit = min(MAX_LIMIT, max(1, _int(query.get("limit")) or DEFAULT_LIMIT))
        beds = [_int(v) for v in str(query.get("bedrooms") or "").split(",") if v.strip() != ""]
    except ValueError:
        return {"error": "bad_query"}, 400
    sort = query.get("sort") or "price_asc"
    if sort not in ("price_asc", "price_desc", "new"):
        return {"error": "bad_query"}, 400
    lang = _lang(query.get("lang"))
    entries = _stock(lang, path)
    district = _norm(query.get("district"))
    ptype = _norm(query.get("property_type"))
    words = _search_words(query.get("q"))
    found = [e for e in entries
             if (low is None or e["price_vnd"] >= low) and (high is None or e["price_vnd"] <= high)
             and (not beds or e.get("bedrooms") in beds)
             and (not district or _norm(e.get("district")) == district)
             and (not ptype or _norm(e.get("property_type")) == ptype)
             and (not words or all(word in _search_text(e) for word in words))]
    if sort == "price_desc":
        found.sort(key=lambda e: (-e["price_vnd"], e["id"]))
    elif sort == "new":
        found.sort(key=lambda e: (-(e.get("updated_at") or 0), e["id"]))
    districts = {}
    for e in entries:
        if e.get("district"):
            districts[e["district"]] = districts.get(e["district"], 0) + 1
    prices = [e["price_vnd"] for e in entries]
    start = (page - 1) * limit
    _track("list", req, client_ip, path=path)
    return {"lang": lang, "total": len(found), "page": page, "limit": limit,
            "items": [_card(e) for e in found[start:start + limit]],
            "facets": {"updated_at": max((e.get("updated_at") or 0 for e in found), default=None),
                       "districts": [{"name": k, "count": v} for k, v in sorted(districts.items())],
                       "bedrooms": sorted({e["bedrooms"] for e in entries if e.get("bedrooms") is not None}),
                       "price_min": min(prices) if prices else None, "price_max": max(prices) if prices else None,
                       "all": len(entries)}}, 200


def get_entry(entry_id, query, client_ip, path=None, req=None):
    """(json, status) for GET /api/kho/<id>: the whole entry with its public photos."""
    if not _enabled():
        return CLOSED_API
    if not _rate_hit(client_ip):
        return {"error": "rate_limited"}, 429
    entry_id = unquote(entry_id)
    lang = _lang(query.get("lang"))
    entries = _stock(lang, path)
    e, moved_from = public_stock.resolve_entry(entries, None, entry_id, path or DB_PATH,
                                               index_fn=lambda: _index(lang, path))
    if e is None:
        return {"error": "not_found"}, 404
    out = {k: v for k, v in e.items() if k not in WEB_HIDDEN}
    out["photos"] = _web_photos(e)
    out["map"] = kho_review.ward_map(e, lang)
    if moved_from:
        out["moved_from"] = moved_from
    out["market"] = market.get_market_insight(_market_parsed(e), exclude_id=e["id"], path=path or DB_PATH, lang=lang)
    out["market"]["min_n"] = market.MIN_COMPARABLES
    out["start_code"] = public_stock.start_code(e["id"])
    _track("detail", req, client_ip, entry=e, path=path)
    return out, 200


def post_event(body, client_ip, req=None, path=None):
    """(json, status) for POST /api/kho/event: the browser reports that a visitor pressed the contact button
    (navigator.sendBeacon). Only kind=contact with the id of a home that is on the kho is written; 204 either way."""
    if not _enabled():
        return CLOSED_API
    if not _rate_hit(client_ip):
        return {"error": "rate_limited"}, 429
    body = body if isinstance(body, dict) else {}
    entry_id = str(body.get("id") or "").strip()
    if body.get("kind") != "contact" or not entry_id:
        return {"error": "bad_request", "error_vi": "Thiếu hoặc sai nội dung gửi lên."}, 400
    e, _moved = public_stock.resolve_entry(_stock("vi", path), None, unquote(entry_id), path or DB_PATH,
                                            index_fn=lambda: _index("vi", path))
    if e is not None:
        _track("contact", req, client_ip, entry=e, path=path)
    return {}, 204


def market_table(query, client_ip, path=None):
    """(json, status) for GET /api/kho/market: the price table by district x bedrooms x type with its n, the minimum n,
    the code labels in the asked language and the client bot name. Same rate limit as the rest; cached 5 minutes."""
    if not _enabled():
        return CLOSED_API
    if not _rate_hit(client_ip):
        return {"error": "rate_limited"}, 429
    lang = (query.get("lang") or "").strip().lower()[:2]
    lang = lang if lang in LABEL_LANGS else "vi"
    path = path or DB_PATH
    now = time.monotonic()
    with _lock:
        hit = _cache.get((path, "market"))
        if hit and now - hit[0] < MARKET_CACHE_SECONDS:
            table = hit[1]
        else:
            table = None
    if table is None:
        table = market.market_table(path)
        with _lock:
            _cache[(path, "market")] = (now, table)
    labels = {f: {code: listing_codes.label(f, code, lang) for code in listing_codes.codes(f)} for f in LABEL_FIELDS}
    for f, extra in LABEL_ALIASES.items():
        for alias, target in extra.items():
            labels[f].setdefault(alias, labels[f][target])
    return {"lang": lang, "min_n": table["min_n"], "cells": table["cells"], "labels": labels,
            **_renter_bot_meta()}, 200


_ASSETS = ("/static/v3/tokens.css", "/static/kho/kho.css", "/static/kho/kho-i18n.js", "/static/kho/kho-data.js",
           "/static/kho/kho-ui.js", "/static/kho/kho-beacon.js")
_STATIC_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


def _versioned(url):
    try:
        stamp = int(os.stat(os.path.join(_STATIC_ROOT, url[len("/static/"):])).st_mtime)
    except OSError:
        stamp = 0
    return "%s?v=%d" % (url, stamp)


_SHELL = """<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex, nofollow"><title>TrueNest</title>
{og}{favicon}{css}</head>
<body><main id="kho" data-id="{ident}" data-lang="{lang}"></main>
<p style="margin:0;padding:16px 16px 28px;text-align:center;font-size:12px;opacity:.7">{terms}</p>
{js}</body></html>"""

# KHOTERMS 06/12 (Khanh approved the wording)
_TERMS = {
    "vi": "Danh mục này chỉ để xem. Không dùng chương trình tự động để sao chép nội dung, ảnh hoặc giá. TrueNest có quyền chặn và truy cứu.",
    "en": "For viewing only. Copying content, photos or prices with automated tools is not allowed. TrueNest may block access and take legal action.",
}


# OGAUDIT 11/12 (Khanh: thẻ sơ sài -> làm đủ thông tin): title = the page title of kho-i18n.js; the rest is a draft
# Khanh approves (docs/design/og-cau-nhap-2026-12-11.md)
_OG_TEXT = {
    "vi": {"title": "Kho TrueNest", "homes": "căn cho thuê", "from": "từ {price} / tháng"},
    "en": {"title": "TrueNest Listings", "homes": "homes for rent", "from": "from {price} / month"},
}
OG_CARD_PHOTOS = 4


def _og(lang, share, user_agent=None):
    """og fields of /kho and /kho/<id>: the drawn several-homes card of /s/ (number of homes big, top 3 areas, the lowest
    price, up to 4 photos); no stock or any error -> the title and the landing image. Never raises."""
    lang = "vi" if lang == "vi" else "en"      # the preview speaks vi or en (like /s/); other page languages -> en
    t = _OG_TEXT[lang]
    og = {"site_name": "TrueNest", "title": t["title"], "image": share.LANDING_OG_IMAGE}
    try:
        import share_text
        from collections import Counter
        from webapp import og_image
        crawler = kho_metrics.is_crawler(user_agent)
        if crawler:
            entries = _stock(lang)
        else:      # a person: never build the stock for the preview; use it only if /api/kho already has it cached
            with _lock:
                hit = _cache.get((DB_PATH, lang))
            entries = hit[1] if hit and time.monotonic() - hit[0] < CACHE_SECONDS else None
        if not entries:
            return og
        areas = [a for a, _n in sorted(Counter(str(e.get("district") or "").strip() for e in entries
                                               if str(e.get("district") or "").strip()).items(),
                                       key=lambda kv: (-kv[1], kv[0]))][:3]
        if lang != "vi":
            areas = [share.fold_place_name(a) for a in areas]
        prices = [e["price_vnd"] for e in entries if e.get("price_vnd")]
        lo, unit = share_text.money(min(prices), lang, "rent") if prices else ("", "")
        price = t["from"].format(price="%s %s" % (lo, unit)) if lo else ""
        og["description"] = " · ".join(x for x in ("%d %s" % (len(entries), t["homes"]), " · ".join(areas), price) if x)
        pics = []
        for e in entries:
            web = _web_photos(e)
            if web and web[0]["web_url"] not in pics:
                pics.append(web[0]["web_url"])
            if len(pics) >= OG_CARD_PHOTOS:
                break
        specs = [["home", " · ".join(areas)]] + ([["tag", price]] if price else [])
        spec = {"lang": lang, "kind": "many", "photos": pics, "price_big": str(len(entries)), "price_small": t["homes"],
                "name": t["title"], "specs": specs, "status": None}
        # Khanh 11/12 «không làm chậm app»: only a link-preview bot draws (and waits for) the card; a person never does
        rendered = (og_image.ensure("kho_" + lang, spec, wait=share.OG_RENDER_WAIT) if crawler
                    else og_image.cached("kho_" + lang, spec))
        if rendered:
            og["rendered"] = rendered
    except Exception:
        logging.getLogger(__name__).warning("kho og failed", exc_info=True)
    return og


def page(entry_id=None, lang=None, req=None):
    """(html, 200): the shell of /kho and /kho/<id>; static/kho/*.js draws the screens. noindex here and in the header."""
    if not _enabled():
        return closed_page(lang)
    if req is not None:
        _track("visit", req, getattr(req, "client_ip", None))
    css = "".join('<link rel="stylesheet" href="%s">' % _versioned(u) for u in _ASSETS if u.endswith(".css"))
    js = "".join('<script src="%s"></script>' % _versioned(u) for u in _ASSETS if u.endswith(".js"))
    import share  # BRAND 06/12: og anh landing (da chot) + favicon (cung kieu import voi broker_page)
    og = share._og_meta(_og(_lang(lang), share, getattr(req, "user_agent", None)))
    return _SHELL.format(lang=_lang(lang), ident=escape(unquote(entry_id or ""), quote=True), css=css, js=js,
                         og=og, favicon=share.FAVICON_LINKS, terms=_TERMS[_lang(lang)]), 200
