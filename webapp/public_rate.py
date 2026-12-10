"""PUBLICRATE 06/12: per-IP limits for the public routes that had none (share page, media, booking status/cancel).

Wide on purpose: Telegram link previews and several clients behind one NAT must not be blocked.
Override each limit with the env var named in LIMITS. In-process counters (a restart resets them).
"""
import ipaddress
import logging
import os
import re
import time

from core.rate_window import SlidingWindow

WINDOW_SECONDS = 60.0
# kind -> (env var, default per minute per IP)
LIMITS = {
    "share_get": ("PUBLIC_RATE_SHARE_GET", 240),
    "media": ("PUBLIC_RATE_MEDIA", 600),
    "booking": ("PUBLIC_RATE_BOOKING", 30),
    "mapmode": ("PUBLIC_RATE_MAPMODE", 30),    # MMAP 10/12: map loads asked by the /m/ page, per HOUR (see WINDOWS)
}
WINDOWS = {"mapmode": 3600.0}                  # kinds whose limit is not per minute
_windows = {k: SlidingWindow(d, WINDOWS.get(k, WINDOW_SECONDS)) for k, (_e, d) in LIMITS.items()}

_SHARE_GET = re.compile(r"/s/[^/]+")
_BOOKING = re.compile(r"/s/[^/]+/booking-(status|cancel)")
_MAPMODE = re.compile(r"/api/m/[^/]+/mapmode")


def kind_for(method, path):
    """Which public limit a request falls under, or None."""
    if method == "GET" and path.startswith("/media/"):
        return "media"
    if method == "GET" and _SHARE_GET.fullmatch(path):
        return "share_get"
    if method == "POST" and _BOOKING.fullmatch(path):
        return "booking"
    if method == "GET" and _MAPMODE.fullmatch(path):
        return "mapmode"
    return None


_warned_local = False


def _is_local(ip):
    try:
        return ipaddress.ip_address(str(ip)).is_loopback
    except ValueError:
        return False


def allowed(kind, ip, now=None):
    """True = under the limit (hit counted); False = over. Limit read from the env on each call."""
    if _is_local(ip):
        # No visitor IP came through (a proxy that did not send CF-Connecting-IP): every visitor would share one
        # bucket and be blocked together. Fail open, say so once.
        global _warned_local
        if not _warned_local:
            _warned_local = True
            logging.getLogger(__name__).warning("public_rate: loopback client IP, limits skipped (proxy header missing?)")
        return True
    env, default = LIMITS[kind]
    try:
        limit = int(os.environ.get(env) or default)
    except ValueError:
        limit = default
    win = _windows[kind]
    win.limit = limit
    return win.hit(str(ip or "unknown"), time.monotonic() if now is None else now)


def clear():
    for w in _windows.values():
        w.clear()
    _hits.clear()
    _last_alert.clear()
    _alert_times.clear()


# ---- SCRAPEALERT 06/12: tell bot ops when an IP keeps hitting the cap. RAM only; the full IP is never stored
# or logged (counters key on a hash, the message carries only the last 4 characters).
HIT_WINDOW = 600.0          # n = cap hits of this IP+kind in the last 10 minutes
ALERT_PER_IP = 3600.0       # one message per IP per hour (all kinds together)
ALERT_GLOBAL_MAX = 20       # and at most 20 messages per hour overall
_hits = {}                  # (digest, kind) -> [monotonic times]
_last_alert = {}            # digest -> monotonic time of last message
_alert_times = []           # monotonic times of messages sent in the last hour


def _digest(ip):
    import hashlib
    return hashlib.sha256(str(ip or "unknown").encode()).hexdigest()[:16]


def ip_tail(ip):
    """4 last characters: IPv4 = last 4 digits without dots, IPv6 = last 4 hex digits."""
    try:
        addr = ipaddress.ip_address(str(ip))
    except ValueError:
        return "????"
    if addr.version == 4:
        return str(addr).replace(".", "")[-4:]
    return addr.exploded.replace(":", "")[-4:]


def alert_text(ip, kind, n):
    return f"Cảnh báo cào: IP đuôi …{ip_tail(ip)} chạm giới hạn {kind} {n} lần trong 10 phút."


def _send(text):
    """Bot ops (Telegram only, like every ops message), off the request thread."""
    import threading

    def run():
        try:
            from tgkit import admin_notify
            admin_notify.send_sync(text, via="ops", topic="public_health")
        except Exception:
            logging.getLogger(__name__).warning("public_rate: ops alert failed")
    threading.Thread(target=run, daemon=True).start()


def record_hit(kind, ip, now=None, n=None):
    """Call when allowed() said no. Returns the text sent to bot ops, or None when throttled.
    n overrides the count shown (PUBLICGUARD: the guard keeps its own counters)."""
    now = time.monotonic() if now is None else now
    d = _digest(ip)
    hits = [t for t in _hits.get((d, kind), []) if now - t < HIT_WINDOW]
    hits.append(now)
    _hits[(d, kind)] = hits
    if now - _last_alert.get(d, -1e18) < ALERT_PER_IP:
        return None
    _alert_times[:] = [t for t in _alert_times if now - t < 3600.0]
    if len(_alert_times) >= ALERT_GLOBAL_MAX:
        return None
    _last_alert[d] = now
    _alert_times.append(now)
    text = alert_text(ip, kind, n if n is not None else len(hits))
    _send(text)
    return text


# ---- OPS2 06/12: probing by account (admin commands, wrong deep-link codes). Same bot-ops channel and caps; the
# account id is hashed with the kind, only its last 4 digits are in the text.
PROBE_ADMIN_MIN = 3          # a non-admin typing admin commands: report from the 3rd time in 10 minutes
PROBE_CODE_MIN = 10          # wrong m_/k_/mb_ codes: from the 10th in 10 minutes
_PROBE_TEXT = {
    "admin": "Cảnh báo dò lệnh: tài khoản …{tail} gõ lệnh quản trị {n} lần trong 10 phút (không phải admin).",
    "code": "Cảnh báo dò mã: …{tail} đoán sai mã liên kết {n} lần trong 10 phút.",
}


def id_tail(uid):
    digits = "".join(c for c in str(uid) if c.isdigit())
    return digits[-4:] if digits else "????"


def record_probe(kind, uid, threshold, now=None):
    """Count one event of `kind` for this account; from `threshold` events in 10 minutes send one bot-ops message
    (max one per account+kind per hour, 20 per hour overall). Returns the text sent, or None. Never raises."""
    try:
        now = time.monotonic() if now is None else now
        d = _digest("%s:%s" % (kind, uid))
        hits = [t for t in _hits.get((d, kind), []) if now - t < HIT_WINDOW]
        hits.append(now)
        _hits[(d, kind)] = hits
        if len(hits) < threshold or now - _last_alert.get(d, -1e18) < ALERT_PER_IP:
            return None
        _alert_times[:] = [t for t in _alert_times if now - t < 3600.0]
        if len(_alert_times) >= ALERT_GLOBAL_MAX:
            return None
        _last_alert[d] = now
        _alert_times.append(now)
        text = _PROBE_TEXT[kind].format(tail=id_tail(uid), n=len(hits))
        _send(text)
        return text
    except Exception:
        logging.getLogger(__name__).warning("public_rate: probe count failed", exc_info=True)
        return None


def note_nonadmin_command(uid):
    return record_probe("admin", uid, PROBE_ADMIN_MIN)


def note_bad_link_code(uid):
    return record_probe("code", uid, PROBE_CODE_MIN)


def note_cap_hit(kind, ip):
    """record_hit that can never break the 429 it sits next to."""
    try:
        return record_hit(kind, ip)
    except Exception:
        logging.getLogger(__name__).warning("public_rate: cap alert failed", exc_info=True)
        return None


# ---- hotlink guard for /media (HOTLINK 06/12)
_OWN_SUFFIXES = ("truenest.vn", "telegram.org", "t.me")


def referer_ok(referer, host):
    """False only when a Referer names ANOTHER site (an <img> embedded elsewhere). An empty Referer (Telegram
    clients, previews, address bar, privacy settings) always passes. PUBLIC_HOTLINK=0 turns the guard off;
    PUBLIC_MEDIA_REFERER_ALLOW adds comma-separated host suffixes."""
    if (os.environ.get("PUBLIC_HOTLINK") or "1") == "0" or not referer:
        return True
    from urllib.parse import urlparse
    try:
        ref_host = (urlparse(referer).hostname or "").lower()
    except ValueError:
        return True
    if not ref_host:
        return True
    own = {str(host or "").split(":")[0].lower(), *_OWN_SUFFIXES,
           *[x.strip().lower() for x in (os.environ.get("PUBLIC_MEDIA_REFERER_ALLOW") or "").split(",") if x.strip()]}
    return any(ref_host == o or ref_host.endswith("." + o) for o in own if o)
