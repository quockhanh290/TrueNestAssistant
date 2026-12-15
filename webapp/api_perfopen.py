"""OPENPERF 14/12: POST /api/perf/open - the mini app reports how long opening it took on a REAL phone.

One log line per app open, nothing in the database. Only numbers and short strings from an allow-list are accepted
(no personal data beyond the signed-in user id the line is keyed by). The route is signed-in like every broker route
(initData is checked by the server before this runs); here: body size cap, field allow-list, per-user rate limit.
Read the lines with tools/perf_open_report.py.
"""
import json
import logging
import re
import threading
import time

MAX_BODY = 2048                      # bytes of the JSON the app sent (re-serialised); the app's real body is ~250 bytes
RATE_MAX, RATE_WINDOW = 5, 60.0      # per user: at most 5 reports a minute
MS_MAX = 600_000                     # 10 minutes: anything above is a broken clock, refused
COUNT_MAX = 5000

MS_FIELDS = ("html", "tg", "tgd", "js", "api1s", "api1", "hub", "splash")
COUNT_FIELDS = ("res", "cached")
_PLAT = re.compile(r"[a-z0-9_]{1,16}")
_VER = re.compile(r"[0-9.]{0,8}")
_TGSRC = ("cache", "net", "opaque")
ALLOWED = frozenset(MS_FIELDS + COUNT_FIELDS + ("plat", "ver", "tgsrc", "to"))

_log = logging.getLogger("webapp.perf")
_lock = threading.Lock()
_hits = {}


def _bad(code, status=400):
    return {"error": code}, status


def _rate_ok(uid, now=None):
    now = time.time() if now is None else now
    with _lock:
        recent = [t for t in _hits.get(uid, ()) if now - t < RATE_WINDOW]
        if len(recent) >= RATE_MAX:
            _hits[uid] = recent
            return False
        recent.append(now)
        _hits[uid] = recent
        if len(_hits) > 5000:                       # never grows without bound
            for key in [k for k, v in _hits.items() if not v or now - v[-1] >= RATE_WINDOW]:
                _hits.pop(key, None)
        return True


def _num(value, top):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or value < 0 or value > top:   # NaN, negative, too large
        return None
    return int(round(value))


def _reset_rate():
    with _lock:
        _hits.clear()


def post_open_api(broker_id, body):
    body = body if isinstance(body, dict) else {}
    if len(json.dumps(body, separators=(",", ":"))) > MAX_BODY:
        return _bad("too_large", 413)
    extra = set(body) - ALLOWED
    if extra:
        return _bad("unknown_field")
    clean = {}
    for key in MS_FIELDS:
        if key in body:
            clean[key] = _num(body[key], MS_MAX)
            if clean[key] is None:
                return _bad("bad_" + key)
    for key in COUNT_FIELDS:
        if key in body:
            clean[key] = _num(body[key], COUNT_MAX)
            if clean[key] is None:
                return _bad("bad_" + key)
    plat = body.get("plat", "unknown")
    if not isinstance(plat, str) or not _PLAT.fullmatch(plat):
        return _bad("bad_plat")
    ver = body.get("ver", "")
    if not isinstance(ver, str) or not _VER.fullmatch(ver):
        return _bad("bad_ver")
    tgsrc = body.get("tgsrc")
    if tgsrc is not None and tgsrc not in _TGSRC:
        return _bad("bad_tgsrc")
    flag = body.get("to", 0)
    if flag not in (0, 1) or isinstance(flag, bool):
        return _bad("bad_to")
    if "cached" in clean and "res" in clean and clean["cached"] > clean["res"]:
        return _bad("bad_cached")
    if not _rate_ok(int(broker_id)):
        return _bad("rate_limited", 429)

    def v(key):
        return "-" if clean.get(key) is None else str(clean[key])

    _log.info("perf-open uid=%s plat=%s ver=%s html=%s tg=%s(%s) tgd=%s js=%s api1s=%s api1=%s hub=%s splash=%s res=%s cached=%s to=%s",
              int(broker_id), plat, ver or "-", v("html"), v("tg"), tgsrc or "none", v("tgd"), v("js"), v("api1s"), v("api1"),
              v("hub"), v("splash"), v("res"), v("cached"), flag)
    return {"ok": True}, 200
