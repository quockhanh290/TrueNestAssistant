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
}
_windows = {k: SlidingWindow(d, WINDOW_SECONDS) for k, (_e, d) in LIMITS.items()}

_SHARE_GET = re.compile(r"/s/[^/]+")
_BOOKING = re.compile(r"/s/[^/]+/booking-(status|cancel)")


def kind_for(method, path):
    """Which public limit a request falls under, or None."""
    if method == "GET" and path.startswith("/media/"):
        return "media"
    if method == "GET" and _SHARE_GET.fullmatch(path):
        return "share_get"
    if method == "POST" and _BOOKING.fullmatch(path):
        return "booking"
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
