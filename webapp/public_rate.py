"""PUBLICRATE 06/12: per-IP limits for the public routes that had none (share page, media, booking status/cancel).

Wide on purpose: Telegram link previews and several clients behind one NAT must not be blocked.
Override each limit with the env var named in LIMITS. In-process counters (a restart resets them).
"""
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


def allowed(kind, ip, now=None):
    """True = under the limit (hit counted); False = over. Limit read from the env on each call."""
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
