"""PUBLICGUARD 06/12: hardening of the public scrape surface (/kho, /api/kho*, /m/, /api/m/, /s/, /media) without
hurting real visitors. Every layer has an env switch (default ON, "0" = off) and env thresholds; every entry point is
fail-open (an internal error never breaks a page). RAM only (a restart resets). The full IP is never stored or logged:
counters key on a sha256 digest. Loopback (no visitor IP came through) is never limited.

Layer 1  honeypot link + 24 h suspect list   PUBLIC_TRAP        PUBLIC_TRAP_TTL (86400 s)
Layer 2  tn_v cookie, tight bucket without    PUBLIC_COOKIE_TIER  PUBLIC_TIGHT_PER_MIN (20)
Layer 3  distinct ids per hour per IP         PUBLIC_DISTINCT     PUBLIC_MEDIA_DISTINCT (1500), PUBLIC_LISTING_DISTINCT (300)
Layer 4  wrong guesses (404) per IP           PUBLIC_GUESS        PUBLIC_GUESS_MAX (30 per 10 min), PUBLIC_GUESS_BLOCK_SECONDS (600)
Layer 5  CORS only for own origins            PUBLIC_CORS_STRICT  PUBLIC_CORS_ALLOW (extra origin hosts, comma list)
Layer 6  automated User-Agent -> 403          PUBLIC_UA_BLOCK
Bot-ops alerts (approved wording of public_rate.alert_text): layers 1, 3, 4 only. Layers 2 and 6 only log.
"""
import hashlib
import hmac
import ipaddress
import logging
import os
import re
import threading
import time

from core.rate_window import SlidingWindow

log = logging.getLogger("webapp.public_guard")
_lock = threading.Lock()

TRAP_PREFIX = "z0-"
TRAP_PATH_PREFIX = "/kho/" + TRAP_PREFIX          # robots.txt Disallow


def _on(name):
    return (os.environ.get(name) or "1").strip() != "0"


def _int(name, default):
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def _secret():
    return (os.environ.get("PUBLIC_GUARD_KEY") or os.environ.get("TELEGRAM_BOT_TOKEN")
            or os.environ.get("BOT_TOKEN") or "truenest-public-guard").encode()


def _mac(msg, n=16):
    return hmac.new(_secret(), msg.encode(), hashlib.sha256).hexdigest()[:n]


def _digest(ip):
    return hashlib.sha256(str(ip or "unknown").encode()).hexdigest()[:16]


def _is_local(ip):
    try:
        return ipaddress.ip_address(str(ip)).is_loopback
    except ValueError:
        return False


def is_scrape_surface(path):
    """The routes layers 1-4 protect: /kho, /api/kho*, /m/, /api/m/, /media/."""
    return (path == "/kho" or path.startswith(("/kho/", "/api/kho", "/m/", "/api/m/", "/media/")))


def clear():
    with _lock:
        _suspects.clear()
        _trap_hits.clear()
    _tight.clear()
    with _lock:
        _distinct.clear()
        _guesses.clear()
        _blocked.clear()


# ---- Layer 1: honeypot -------------------------------------------------------------------------------------------
_suspects = {}     # digest -> monotonic expiry
_trap_hits = {}    # digest -> count


def trap_href():
    return "/kho/" + TRAP_PREFIX + _mac("z0")[:10]


def trap_anchor():
    return ('<a href="%s" rel="nofollow" tabindex="-1" aria-hidden="true" style="position:absolute;left:-9999px;'
            'width:1px;height:1px;overflow:hidden">.</a>' % trap_href())


def is_trap_path(path):
    return path.startswith(TRAP_PATH_PREFIX) or path.startswith("/api/kho/" + TRAP_PREFIX)


def note_trap(ip, now=None):
    """An IP followed the hidden link: suspect for 24 h, bot-ops alert (first time, then throttled per hour)."""
    if _is_local(ip):
        return
    now = time.monotonic() if now is None else now
    d = _digest(ip)
    with _lock:
        _suspects[d] = now + _int("PUBLIC_TRAP_TTL", 86400)
        _trap_hits[d] = _trap_hits.get(d, 0) + 1
        n = _trap_hits[d]
    log.warning("public_guard trap ip=%s hits=%d", d[:8], n)
    _alert("bẫy", ip, n, now)


def is_suspect(ip, now=None):
    now = time.monotonic() if now is None else now
    d = _digest(ip)
    with _lock:
        until = _suspects.get(d)
        if until is None:
            return False
        if until <= now:
            _suspects.pop(d, None)
            return False
        return True


def _alert(kind, ip, n, now=None):
    try:
        import public_rate
        public_rate.record_hit(kind, ip, now=now, n=n)
    except Exception:
        log.warning("public_guard: alert failed", exc_info=True)


def inject(html):
    """Add the hidden link before </body> of a /kho or /m/ page."""
    if not _on("PUBLIC_TRAP"):
        return html
    anchor = trap_anchor()
    i = html.rfind("</body>")
    return html[:i] + anchor + html[i:] if i >= 0 else html + anchor


def pre(method, path, ip, headers):
    """Called before routing. -> (status, json body) to answer with, or None. Never raises."""
    try:
        if is_trap_path(path) and _on("PUBLIC_TRAP"):
            note_trap(ip)
            return 404, {"error": "not_found"}
        if path.startswith(("/api/kho", "/api/m/")) and _on("PUBLIC_UA_BLOCK") and bot_ua(headers.get("User-Agent")):
            log.warning("public_guard bot UA blocked ip=%s", _digest(ip)[:8])    # log only, no ops message
            return 403, {"error": "bot_blocked"}
        if _is_local(ip):
            return None
        if method == "GET" and _SHARE.fullmatch(path) and _on("PUBLIC_GUESS") and is_guess_blocked(ip):
            return 429, {"error": "rate_limited"}
        if not is_scrape_surface(path):
            return None
        if _on("PUBLIC_TRAP") and is_suspect(ip):
            return 429, {"error": "rate_limited"}
        if _on("PUBLIC_GUESS") and is_guess_blocked(ip):
            return 429, {"error": "rate_limited"}
        if method == "GET" and _on("PUBLIC_DISTINCT"):
            kind, ident = distinct_key(path)
            if kind and not distinct_allow(kind, ident, ip):
                return 429, {"error": "rate_limited"}
        if _on("PUBLIC_COOKIE_TIER") and path.startswith(("/api/kho", "/api/m/")) and not cookie_ok(headers):
            if not _tight_hit(ip):
                log.warning("public_guard no-cookie tight limit ip=%s", _digest(ip)[:8])   # log only, no ops message
                return 429, {"error": "rate_limited"}
        return None
    except Exception:
        log.warning("public_guard.pre failed", exc_info=True)
        return None


def _is_page(handler, status, ctype):
    if status != 200 or not str(ctype).startswith("text/html"):
        return False
    if getattr(handler, "command", "GET") != "GET":
        return False
    from urllib.parse import urlparse
    path = urlparse(handler.path or "").path
    return path == "/kho" or (path.startswith("/kho/") and not is_trap_path(path)) or path.startswith("/m/")


def cache_headers(handler, status, ctype):
    """06/12 PUBLICCACHE: headers that keep a shared cache (Cloudflare, proxies) from storing a per-visitor page.

    GET text/html of /kho, /kho/<id>, /m/<slug>, /m/<slug>/<listing> (any status: the page carries a per-visitor tn_v
    cookie and a per-IP/per-moment hidden link) and of /s/<token> (language follows Accept-Language) get
    Cache-Control: private, no-store; Vary says what the body depends on. {} for everything else (media, static,
    /api/public/*). Never raises."""
    try:
        if getattr(handler, "command", "GET") != "GET" or not str(ctype).startswith("text/html"):
            return {}
        from urllib.parse import urlparse
        path = urlparse(handler.path or "").path
        if path == "/kho" or path.startswith(("/kho/", "/m/")):
            return {"Cache-Control": "private, no-store", "Vary": "Cookie"}
        if path.startswith("/s/"):
            return {"Cache-Control": "private, no-store", "Vary": "Accept-Language"}
    except Exception:
        pass
    return {}


def decorate(handler, status, body, ctype):
    """Called by Handler._send before the headers: adds the hidden link to the HTML of /kho and /m/ pages.
    Returns the body (bytes). Never raises."""
    try:
        if isinstance(body, (bytes, bytearray)) and _is_page(handler, status, ctype):
            return inject(bytes(body).decode("utf-8")).encode("utf-8")
    except Exception:
        log.warning("public_guard.decorate failed", exc_info=True)
    return body


# ---- Layer 2: functional cookie tn_v ---------------------------------------------------------------------------
COOKIE = "tn_v"
COOKIE_MAX_AGE = 12 * 3600
_tight = SlidingWindow(20, 60.0)


def _cookie_value(ts):
    return "%d.%s" % (ts, _mac("tn_v:%d" % ts, 20))


def cookie_ok(headers, now=None):
    """True when the request carries a valid, unexpired tn_v cookie."""
    try:
        raw = headers.get("Cookie") or ""
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE:
                ts_s, _, mac = v.partition(".")
                ts = int(ts_s)
                now = time.time() if now is None else now
                return hmac.compare_digest(mac, _mac("tn_v:%d" % ts, 20)) and 0 <= now - ts <= COOKIE_MAX_AGE
    except Exception:
        return True          # fail-open
    return False


def _tight_hit(ip):
    _tight.limit = _int("PUBLIC_TIGHT_PER_MIN", 20)
    return _tight.hit(_digest(ip), time.monotonic())


def set_cookie_header(handler, status, ctype):
    """Value of a Set-Cookie header for /kho and /m page responses, or None. Never raises."""
    try:
        if not _on("PUBLIC_COOKIE_TIER") or not _is_page(handler, status, ctype):
            return None
        h = handler.headers
        secure = ("https" in str(h.get("X-Forwarded-Proto") or "").lower()
                  or "https" in str(h.get("CF-Visitor") or "").lower())
        return "%s=%s; Path=/; Max-Age=%d; SameSite=Lax; HttpOnly%s" % (
            COOKIE, _cookie_value(int(time.time())), COOKIE_MAX_AGE, "; Secure" if secure else "")
    except Exception:
        return None


# ---- Layer 3: distinct ids per IP per hour ----------------------------------------------------------------------
DISTINCT_WINDOW = 3600.0
_distinct = {}      # (digest, kind) -> {id: monotonic time last seen}
_DISTINCT_LIMITS = {"ảnh khác nhau": ("PUBLIC_MEDIA_DISTINCT", 1500), "căn khác nhau": ("PUBLIC_LISTING_DISTINCT", 300)}
_NOT_LISTING = {"market", "event"}


def distinct_key(path):
    """(label, id) for the paths layer 3 counts, else (None, None). Label doubles as the alert kind."""
    if path.startswith("/media/"):
        name = path[len("/media/"):]
        if name.endswith(".thumb.jpg"):
            name = name[:-len(".thumb.jpg")]
        return ("ảnh khác nhau", name) if name else (None, None)
    if path.startswith("/api/kho/"):
        ident = path[len("/api/kho/"):].strip("/")
        if ident and ident not in _NOT_LISTING and "/" not in ident and not ident.startswith(TRAP_PREFIX):
            return "căn khác nhau", ident
    if path.startswith("/m/"):
        parts = [x for x in path[3:].split("/") if x]
        if len(parts) >= 2:
            return "căn khác nhau", parts[0] + "/" + parts[1]
    return None, None


def distinct_allow(kind, ident, ip, now=None):
    """True = this id may be served (new id under the cap, or an id already seen this hour). Over the cap: bot-ops alert."""
    try:
        if _is_local(ip):
            return True
        now = time.monotonic() if now is None else now
        env, default = _DISTINCT_LIMITS[kind]
        limit = _int(env, default)
        key = (_digest(ip), kind)
        with _lock:
            seen = _distinct.setdefault(key, {})
            for k in [k for k, t in seen.items() if now - t >= DISTINCT_WINDOW]:
                del seen[k]
            if ident in seen or len(seen) < limit:
                seen[ident] = now
                if len(_distinct) > 20000:
                    for k in [k for k, v in _distinct.items() if not v]:
                        _distinct.pop(k, None)
                return True
        log.warning("public_guard distinct over cap kind=%s ip=%s", kind, key[0][:8])
        _alert(kind, ip, None, now)
        return False
    except Exception:
        log.warning("public_guard.distinct failed", exc_info=True)
        return True


# ---- Layer 4: wrong guesses (404) ---------------------------------------------------------------------------------
GUESS_WINDOW = 600.0
_guesses = {}       # digest -> [monotonic times]
_blocked = {}       # digest -> monotonic until
_SHARE = re.compile(r"/s/[^/]+")


def _is_guess_path(method, path):
    if method != "GET" or is_trap_path(path):
        return False
    if _SHARE.fullmatch(path) or path.startswith(("/m/", "/api/m/")):
        return True
    if path.startswith("/api/kho/"):
        ident = path[len("/api/kho/"):].strip("/")
        return bool(ident) and ident not in _NOT_LISTING
    return False


def is_guess_blocked(ip, now=None):
    now = time.monotonic() if now is None else now
    d = _digest(ip)
    with _lock:
        until = _blocked.get(d)
        if until is None:
            return False
        if until <= now:
            _blocked.pop(d, None)
            return False
        return True


def note_response(method, path, status, ip, now=None):
    """Called by Handler._send with the final status: counts 404s on guessable paths. Never raises."""
    try:
        if status != 404 or not _on("PUBLIC_GUESS") or _is_local(ip) or not _is_guess_path(method, path):
            return
        now = time.monotonic() if now is None else now
        d = _digest(ip)
        limit = _int("PUBLIC_GUESS_MAX", 30)
        with _lock:
            hits = [t for t in _guesses.get(d, ()) if now - t < GUESS_WINDOW]
            hits.append(now)
            if len(hits) < limit:
                _guesses[d] = hits
                if len(_guesses) > 20000:
                    for k in [k for k, v in _guesses.items() if not v or now - v[-1] >= GUESS_WINDOW]:
                        _guesses.pop(k, None)
                return
            _guesses.pop(d, None)
            _blocked[d] = now + _int("PUBLIC_GUESS_BLOCK_SECONDS", 600)
            n = len(hits)
        log.warning("public_guard guessing ip=%s n=%d", d[:8], n)
        _alert("đoán sai", ip, n, now)
    except Exception:
        log.warning("public_guard.note_response failed", exc_info=True)


# ---- Layer 5: CORS only for our own origins on /api/kho* and /api/m/* ----------------------------------------------
_OWN_HOSTS = ("truenest.vn", "web.telegram.org")


def _origin_ok(origin, host):
    from urllib.parse import urlparse
    u = urlparse(origin)
    h = (u.hostname or "").lower()
    if not h:
        return False
    extra = [x.strip().lower() for x in (os.environ.get("PUBLIC_CORS_ALLOW") or "").split(",") if x.strip()]
    if any(h == o or h.endswith("." + o) for o in (*_OWN_HOSTS, *extra)):
        return True
    return bool(host) and (u.netloc or "").lower() == str(host).lower()      # the request's own host


def cors_for(path, origin, host):
    """None = leave the legacy headers (other routes, or the layer is off). Else a dict of the CORS headers to send
    on /api/kho* and /api/m/*: the Origin reflected when it is ours (plus Vary), nothing when there is no Origin
    (same-origin) or a foreign one. Never raises (falls back to None = legacy)."""
    try:
        if not _on("PUBLIC_CORS_STRICT") or not path.startswith(("/api/kho", "/api/m/")):
            return None
        out = {"Vary": "Origin"}
        if origin and _origin_ok(origin, host):
            out["Access-Control-Allow-Origin"] = origin
            out["Access-Control-Allow-Methods"] = "GET, PUT, POST, OPTIONS"
            out["Access-Control-Allow-Headers"] = "Content-Type, X-Telegram-Init-Data, Idempotency-Key"
        return out
    except Exception:
        return None


# ---- Layer 6: automated User-Agent on the JSON API --------------------------------------------------------------
BOT_UA_MARKERS = ("python-requests", "python-urllib", "aiohttp", "httpx", "scrapy", "curl/", "wget/", "go-http-client",
                  "libwww-perl", "okhttp", "java/", "apache-httpclient", "node-fetch", "axios")


def bot_ua(ua):
    """True for an empty User-Agent or one naming a scripting HTTP client. Only used on /api/kho* and /api/m/*
    (called from browser JS); never on /kho, /m/, /s/ pages (link previews) or /media."""
    ua = str(ua or "").strip().lower()
    return not ua or any(m in ua for m in BOT_UA_MARKERS)
