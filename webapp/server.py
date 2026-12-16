"""Telegram Web App server for TrueNest broker bot.

Stdlib only — no pip dependencies. Serves the static frontend and a
small JSON API backed by the bot's SQLite database.

Run:
    python webapp/server.py

Env:
    WEBAPP_PORT  — port to listen on (default 8080)
    WEBAPP_HOST  — interface to bind (default 127.0.0.1; cloudflared
                   reaches it via localhost, so the LAN never needs it)
    WEBAPP_URL   — public URL (used by the bot's web_app button)
    SHARE_REDIRECT_BASE — optional HTTPS origin receiving old /s/ links
    BOT_DB_PATH  — SQLite path (default broker_bot.db next to bot.py)
    TELEGRAM_BOT_TOKEN — Telegram bot token, for initData validation
                   (same var as bot.py; BOT_TOKEN accepted as fallback)
    WEBAPP_DEV   — "1" enables ?demo=1&broker_id=X (local testing only)
    INIT_DATA_MAX_AGE — seconds an initData stays valid (default 86400)
    TRUENEST_LOG_DIR — log folder (default <repo>/logs), see db/logsetup.py

Error contract (17/10/2026, for every /api and /s route):
    400 {"error": "bad_json"}              body is not JSON
    400 {"error": "body_must_be_object"}   body is JSON but not an object
    400 {"error": "bad_field", "field": f, "reason": r}
                                           a value cannot be stored (db layer)
    404 {"error": "not_found"}             an id in the path or body belongs to
                                           another broker or does not exist
    500 {"error": "server_error"}          anything else; traceback -> log only
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import hashlib
import hmac
import ipaddress
import json
import os
import re
import sys
import time
from contextlib import closing, nullcontext

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATIC_DIR = os.path.realpath(os.path.join(HERE, "static"))
ROBOTS_TXT = ("User-agent: *\nDisallow: /api/\nDisallow: /media/\nDisallow: /kho/z0-\n\n"
              "# AI use of this site's content is not permitted\nContent-Signal: ai-train=no, ai-input=no\n")
STATIC_MIN_DIR = os.path.realpath(os.path.join(HERE, "static-min"))   # MINIFY 06/12: build output, gitignored

sys.path.insert(0, HERE)
if ROOT not in sys.path:
    sys.path.insert(1, ROOT)

if __name__ == "__main__":
    # first, before the heavier imports: under pythonw a failing import is
    # otherwise invisible
    from db import logsetup as _logsetup
    _logsetup.setup("webapp")

import logging  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402
from urllib.parse import parse_qsl, urlparse  # noqa: E402
from urllib.parse import urlencode, quote  # noqa: E402

from ai import ai_budget  # noqa: E402
from geo import cities  # noqa: E402
from core import config  # noqa: E402
import api  # noqa: E402
import api_clients_deals as api2  # noqa: E402
import api_admin  # noqa: E402
import api_pilot  # noqa: E402
import api_support  # noqa: E402
import api_perfopen  # noqa: E402
import api_templates  # noqa: E402
import api_bridges  # noqa: E402
import api_contacts  # noqa: E402
import api_posts  # noqa: E402
import api_renter  # noqa: E402
import api_canxem  # noqa: E402
import api_market  # noqa: E402
import share  # noqa: E402
import share_track  # noqa: E402  (WEBNOTIFY 12/12: /lich/<code>)
import api_share_questions  # noqa: E402  (SASKQ 08/12: POST /s/<token>/ask + /questions)
import public_rate  # noqa: E402
import public_guard  # noqa: E402  (PUBLICGUARD 06/12)
import read_meter  # noqa: E402
import kho_public  # noqa: E402
import broker_page as bpage  # noqa: E402  (BROKER-KHO: /m/<name> and /api/broker-page*)
import landing_public  # noqa: E402
import premium_page  # noqa: E402  (PAYSAFE: GET /premium, POST /premium/paid)
import db  # noqa: E402
import db.core as _db_core  # noqa: E402
import db.match as _db_match  # noqa: E402
from db import broker_contacts  # noqa: E402
import db.listing_rules as listing_rules  # noqa: E402
from media import photos  # noqa: E402
from media import photo_budget  # noqa: E402
from media import photo_store  # noqa: E402
from renter import renter_offers  # noqa: E402
from renter import renter_rules  # noqa: E402
from renter import renter_text  # noqa: E402
from account import fee_bill  # noqa: E402
from account import help_commands  # noqa: E402

log = logging.getLogger("webapp")


def _parse_share_redirect_base(raw):
    """Return a normalized HTTPS origin, or disable the redirect safely."""
    raw = str(raw or "").strip()
    if not raw:
        return None
    try:
        parsed = urlparse(raw)
        valid = (
            parsed.scheme.lower() == "https"
            and bool(parsed.hostname)
            and parsed.path in ("", "/")
            and not parsed.params
            and not parsed.query
            and not parsed.fragment
            and parsed.username is None
            and parsed.password is None
            and not any(ch.isspace() for ch in raw)
        )
        parsed.port  # also reject malformed ports
    except ValueError:
        valid = False
    if not valid:
        log.warning(
            "SHARE_REDIRECT_BASE bi bo qua: can URL https chi co ten mien, khong co duong dan"
        )
        return None
    return raw.rstrip("/")

PORT = int(os.environ.get("WEBAPP_PORT", "8080"))
HOST = os.environ.get("WEBAPP_HOST", "127.0.0.1")
# start-all.ps1 and bot.py use TELEGRAM_BOT_TOKEN. Reading only BOT_TOKEN
# here left the token empty, so every real initData failed validation.
BOT_TOKEN = (os.environ.get("TELEGRAM_BOT_TOKEN")
             or os.environ.get("BOT_TOKEN", ""))
RENTER_BOT_TOKEN = os.environ.get("RENTER_BOT_TOKEN", "").strip()
OPS_BOT_TOKEN = os.environ.get("OPS_BOT_TOKEN", "").strip()
SHARE_REDIRECT_BASE = _parse_share_redirect_base(os.environ.get("SHARE_REDIRECT_BASE"))


def _on_vps(env=None, here=None):
    """M8 (review 15/11): True when this copy runs from the VPS tree or a VPS
    unit set TRUENEST_ENV. current/<env> is a symlink into
    /opt/truenest/releases/<hash>, so the real path is checked; test copies
    under /opt/truenest/scratch/ keep demo mode."""
    env = os.environ if env is None else env
    if (env.get("TRUENEST_ENV") or "").strip():
        return True
    import posixpath
    here = os.path.realpath(__file__) if here is None else here
    here = posixpath.normpath(here.replace("\\", "/"))
    return here.startswith("/opt/truenest/") and not here.startswith("/opt/truenest/scratch/")


def _dev_mode(raw, on_vps):
    """WEBAPP_DEV=1 turns on ?demo=1 (no login). On the VPS it is ignored with a warning."""
    if raw != "1":
        return False
    if on_vps:
        log.warning("WEBAPP_DEV=1 bi bo qua tren VPS: che do demo khong bao gio bat o day")
        return False
    return True


DEV_MODE = _dev_mode(os.environ.get("WEBAPP_DEV"), _on_vps())
INIT_DATA_MAX_AGE = int(os.environ.get("INIT_DATA_MAX_AGE", "86400"))

# Security review 15/11 H1: no request body above this, whatever the method, and
# a socket that sends nothing for REQUEST_TIMEOUT seconds is dropped.
MAX_BODY_BYTES = 64 * 1024
LINGER_SECONDS = 2.0   # drain an unread body this long after answering (see Handler.finish)
REQUEST_TIMEOUT = float(os.environ.get("WEBAPP_REQUEST_TIMEOUT", "15") or 15)


def _parse_trusted_proxies(raw):
    """'127.0.0.1, ::1, 10.0.0.0/8' -> ip networks; bad entries are skipped."""
    nets = []
    for part in str(raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            nets.append(ipaddress.ip_network(part, strict=False))
        except ValueError:
            logging.getLogger("webapp").warning("WEBAPP_TRUSTED_PROXIES: bo qua muc khong hop le")
    return tuple(nets)


# Security review 15/11 H2: CF-Connecting-IP is believed only from these peers.
# Default = loopback (the Windows cloudflared tunnel, which overwrites the header).
# Behind Caddy the header is only safe because Caddy overwrites it with the IP it
# computed itself (deploy/vps/Caddyfile.example); an empty value ignores it.
TRUSTED_PROXIES = _parse_trusted_proxies(os.environ.get("WEBAPP_TRUSTED_PROXIES", "127.0.0.1,::1"))

MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".txt": "text/plain; charset=utf-8",
    ".ico": "image/x-icon",
}
FONT_CACHE_CONTROL = "public, max-age=31536000, immutable"


def validate_init_data(init_data, bot_token):
    """Validate Telegram WebApp initData. Returns user dict or None.

    https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
    """
    if not init_data or not bot_token:
        return None
    try:
        pairs = parse_qsl(init_data, keep_blank_values=True)
        data = dict(pairs)
        received = data.pop("hash", None)
        if not received:
            return None
        check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
        secret = hmac.new(b"WebAppData", bot_token.encode(),
                          hashlib.sha256).digest()
        calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received):
            return None
        # Reject replayed initData: a leaked string must not work forever.
        auth_date = int(data.get("auth_date", "0"))
        age = time.time() - auth_date
        if not auth_date or age > INIT_DATA_MAX_AGE or age < -INIT_DATA_FUTURE_SKEW:
            return None
        user = json.loads(data.get("user", "{}"))
        return user if user.get("id") else None
    except Exception:
        return None


INIT_DATA_FUTURE_SKEW = 60  # SEC1 4.1: a client clock may run this many seconds fast

# SEC1 3.1: routes a MUTED (not banned) broker may not use; everything else stays open.
_MUTED_BLOCKED = {("POST", "/api/listings"), ("POST", "/api/listings/parse"), ("POST", "/api/photos")}


ACCOUNT_BLOCKED = {"error": "account_blocked",           # HOTRO 07/12: S16 nguyên văn
                   "error_vi": "Tài khoản đang bị khoá hoặc tạm khoá, chưa thao tác này được. "
                               "Gõ /hotro trong chat bot để được hỗ trợ."}


def is_support_route(path):
    """HOTRO Q2/Q4: /api/support* (phiếu của chính người gọi) mở cho người bị khoá và người ngoài nhóm thử;
    trần + quyền sở hữu kiểm trong db.support. /api/admin/support* không thuộc nhóm này."""
    return isinstance(path, str) and (path == "/api/support" or path.startswith("/api/support/"))


def consent_refusal(broker_id, method, path, ops_session=False):
    """The one shared broker-HTTP consent rule, including raw upload routes.

    GROUPGATE (Khanh 05/12) runs first on the same five doors: a broker outside the test group gets 403
    group_required on every broker route (the mini app shows its own screen). An ops-bot session is the admin."""
    if is_support_route(path):
        return None
    if not ops_session:
        from core import group_gate
        if not group_gate.allowed(broker_id):
            return 403, group_gate.app_refusal()
    allowed = {("GET", "/api/terms"), ("POST", "/api/terms/accept"),
               ("GET", "/api/legal"), ("GET", "/api/profile")}
    if ops_session or (method, path) in allowed:
        return None
    from db import consent
    return (403, {"error": "consent_required"}) if consent.state(broker_id) == "required" else None


def broker_write_refusal(broker_id, method, pattern):
    """SEC1 3: None, or (403, payload) for a write by an unregistered, banned or (some routes) muted broker.

    Registered = a brokers row (bot /start); owner accounts are exempt. Banned/muted use the bot's own
    db.is_muted_or_banned, so bot and mini app agree.
    """
    if method not in ("POST", "PUT", "DELETE"):
        return None
    if not db.is_unlimited(broker_id) and not db.get_broker(broker_id):
        return 403, {"error": "not_registered",
                     "error_vi": "Tài khoản chưa đăng ký. Mở bot TrueNest và bấm /start trước nhé."}
    if is_support_route(pattern):
        return None
    blocked, _msg = db.is_muted_or_banned(broker_id)
    if not blocked:
        return None
    if db.get_spam_status(broker_id).get("banned") or (method, pattern) in _MUTED_BLOCKED:
        return 403, dict(ACCOUNT_BLOCKED)
    return None


def banned_read_refusal(broker_id, method, pattern, ops_session=False):
    """06/12: a BANNED broker is refused on every method, GET included (muted is not: reads stay open).

    Exempt: ops-bot session, admin, unlimited (owner) accounts, and GET /api/profile (the app reads it first on open).
    """
    if ops_session or (method == "GET" and pattern == "/api/profile") or is_support_route(pattern):
        return None
    if config.is_admin(broker_id) or db.is_unlimited(broker_id):
        return None
    if db.get_spam_status(broker_id).get("banned"):
        return 403, dict(ACCOUNT_BLOCKED)
    return None


# ---------------------------------------------------------------- errors
class BadRequest(Exception):
    def __init__(self, payload, status=400):
        super().__init__(payload.get("error"))
        self.payload = payload
        self.status = status


def _obj(body, key):
    """body[key] must be a JSON object (or absent -> {})."""
    v = body.get(key)
    if v is None:
        return {}
    if not isinstance(v, dict):
        raise db.FieldError(key, "not_an_object")
    return v


def _expected(body):
    """The optimistic-lock snapshot is optional, but must be an object."""
    v = body.get("expected")
    if v is None:
        return None
    if not isinstance(v, dict):
        raise BadRequest({"error": "bad_expected",
                          "error_vi": "Dữ liệu đối chiếu không hợp lệ, thử lại nhé."})
    return v


# ---------------------------------------------------------------- ownership
# Route parameter kinds that name a broker-owned row (db.owner_of).
OWNED_KINDS = tuple(db.OWNER_TABLES)
# Route parameter kinds that are not owned by the caller (checked by the
# handler itself). A new kind must be added to one of the two lists, or the
# ownership matrix test fails.
# "bid" (ADMINBROKERS): another broker's id on /api/admin/brokers/{bid}; admin-only, the handler checks _is_admin.
# "eid" (OPSLOG): an event id of the admin ops log (a12, e3...); admin-only, the handler checks _is_admin.
# "bug" (PILOTBUG): a bug report id; /api/bugs/mine/{bug} filters by the caller (pilot_bugs.get_mine WHERE broker_id=?,
#   404 otherwise), /api/admin/bugs/{bug} is admin-only (api_pilot checks signed + is_admin) and must reach other brokers'.
# "lid" (LISTINGHIST): any broker's listing id on /api/admin/listings/{lid}/history; admin-only, the handler checks _is_admin.
# "ticket" (HOTRO): a support ticket id; /api/support/{ticket} filters by the caller (support.get_mine/add_message WHERE
#   broker_id=?, 404 otherwise), /api/admin/support/{ticket} is admin-only (api_support checks signed + is_admin).
UNOWNED_PARAMS = ("feature", "request", "entry", "offer", "home", "group", "slug", "bid", "eid", "bug", "lid", "ticket")
# Body keys that carry an owned id. Every authenticated write is checked for
# all of them, whatever the route does with the body.
OWNED_BODY_KEYS = {
    "listing_id": "listing",
    "listing_ids": "listing",
    "client_id": "client",
    "viewing_id": "viewing",
    "deal_id": "deal",
    "share_token": "share",
    "duplicate_of": "listing",
}


def check_owned(broker_id, kind, ident):
    """True when `ident` exists and belongs to broker_id."""
    return db.owner_of(kind, ident) == broker_id


def _ownership_ok(route, broker_id, params, body):
    """False -> 404. Path parameters, then body ids."""
    for kind in route.params:
        if kind in OWNED_KINDS and not check_owned(broker_id, kind,
                                                   params[kind]):
            return False
    for key, kind in OWNED_BODY_KEYS.items():
        v = body.get(key)
        if v is None or v == "" or v == []:
            continue
        if key.endswith("_ids"):
            if not isinstance(v, list):
                raise db.FieldError(key, "not_a_list")
            items = v
        else:
            items = [v]
        for ident in items:
            if not isinstance(ident, str):
                raise db.FieldError(key, "not_an_id")
            if route.own_deleted_listing_ok and kind == "listing":
                row = db.get_listing(ident)
                if row and row.get("broker_id") == broker_id:
                    continue
            if not check_owned(broker_id, kind, ident):
                return False
    return True


# ---------------------------------------------------------------- routes
class Route:
    """METHOD + "/api/listing/{listing}" -> fn(req) returning (data, code).

    public=True: no Telegram auth and no ownership layer (share pages for
    clients, health). Everything else is authenticated and every owned id
    (path parameter or body key) is checked before fn runs.
    """

    def __init__(self, method, pattern, fn, public=False, html=False, idempotent=False, role="broker",
                 own_deleted_listing_ok=False, handler_owned_params=()):
        self.method, self.pattern, self.fn = method, pattern, fn
        self.public, self.html = public, html
        self.idempotent = idempotent
        self.role = role
        # send_rules owns the client-facing refusal for the broker's own deleted listings.
        self.own_deleted_listing_ok = own_deleted_listing_ok
        self.segs = pattern.strip("/").split("/")
        self.handler_owned_params = tuple(handler_owned_params)
        self.params = [s[1:-1] for s in self.segs if s.startswith("{")
                       and s[1:-1] not in self.handler_owned_params]

    def match(self, method, path):
        if method != self.method:
            return None
        parts = path[1:].split("/") if path.startswith("/") else None
        if parts is None or len(parts) != len(self.segs):
            return None
        out = {}
        for seg, part in zip(self.segs, parts):
            if seg.startswith("{"):
                if not part:
                    return None
                out[seg[1:-1]] = part
            elif seg != part:
                return None
        return out

    def __repr__(self):
        return f"<Route {self.method} {self.pattern}>"


class Req:
    def __init__(self, broker, params, query, body, client_ip=None, auth_user=None, accept_language=None,
                 user_agent=None, referer=None, telegram_init_data=None):
        self.broker, self.p, self.q, self.body = broker, params, query, body
        self.client_ip = client_ip
        self.user_agent, self.referer = user_agent, referer      # KHOREVIEW2 L3: only the public /kho routes read them
        self.accept_language = accept_language   # raw Accept-Language header; only the public /s/ page reads it
        self.auth_user = auth_user or {}
        self.telegram_init_data = telegram_init_data or ""


def _verified_renter_telegram_id(init_data):
    """Return the signed renter-bot user id for an optional public-page request."""
    if not RENTER_BOT_TOKEN or RENTER_BOT_TOKEN == BOT_TOKEN:
        return None
    user = validate_init_data(init_data, RENTER_BOT_TOKEN)
    return user.get("id") if user else None


def _get_listings(r):
    q = r.q
    try:
        limit = min(int(q.get("limit", "50")), 100)
        offset = int(q.get("offset", "0"))
    except ValueError:
        limit, offset = 50, 0

    def _f(name):
        try:
            v = q.get(name)
            return float(v) if v else None
        except ValueError:
            return None
    pf = q.get("pet_friendly")
    ids = [i.strip() for i in q.get("ids", "").split(",") if i.strip()][:20] or None
    return api.get_listings(
        r.broker, q=q.get("q"), bedrooms=q.get("bedrooms"),
        status=q.get("status"), limit=limit, offset=offset,
        min_price=_f("min_price"), max_price=_f("max_price"),
        min_score=_f("min_score"), district=q.get("district"),
        furnishing=q.get("furnishing"),
        pet_friendly=(pf == "true" if pf else None),
        min_area=_f("min_area"),
        property_type=q.get("property_type"),
        ids=ids, client_id=q.get("client_id"), photo_token=BOT_TOKEN,
        filter=("missing" if q.get("filter") == "missing" else None),
        group=q.get("group") == "1")


def _limit(query, default):
    try:
        value = int(query.get("limit", default))
    except (TypeError, ValueError):
        raise BadRequest({"error": "bad_request", "field": "limit"}) from None
    return min(value, 100) if value > 0 else default


# SECFIX15b M11 (Khanh 15/11): /api/renter/* at most 120 requests a minute per person (429 past that);
# /api/renter/tgphoto keeps fetched photos in memory and downloads at most 4 at once from Telegram.
from core.rate_window import SlidingWindow  # noqa: E402
import threading as _threading  # noqa: E402
from collections import OrderedDict as _OrderedDict  # noqa: E402
from tgkit import bot_health  # noqa: E402

RENTER_API_PER_MINUTE = 120


class _PhotoCache:
    """file_id -> (bytes, content type); at most MAX_BYTES in all, each entry kept TTL seconds."""
    MAX_BYTES = 64 * 1024 * 1024
    TTL = 3600

    def __init__(self):
        self._items, self._bytes, self._lock = _OrderedDict(), 0, _threading.Lock()

    def get(self, key):
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            if item[0] < time.monotonic():
                self._drop(key)
                return None
            self._items.move_to_end(key)
            return item[1]

    def put(self, key, value):
        size = len(value[0])
        if size > self.MAX_BYTES // 4:
            return
        with self._lock:
            if key in self._items:
                self._drop(key)
            self._items[key] = (time.monotonic() + self.TTL, value)
            self._bytes += size
            while self._bytes > self.MAX_BYTES and self._items:
                self._drop(next(iter(self._items)))

    def _drop(self, key):
        item = self._items.pop(key)
        self._bytes -= len(item[1][0])

    def clear(self):
        with self._lock:
            self._items.clear()
            self._bytes = 0



PUBLIC_PRICING_PATH = "/api/public/pricing"
LANDING_ORIGINS = ("https://truenest.vn", "https://www.truenest.vn")


PUBLIC_CONFIG_PATH = "/api/public/config"
# LANDING4 (Khanh 05/12): one path with every landing number + phase + gate; read by the Pages Function of landing/.
# The two older paths stay until no page reads them.
PUBLIC_LANDING_PATH = "/api/public/landing"
LANDING_PUBLIC_PATHS = (PUBLIC_PRICING_PATH, PUBLIC_CONFIG_PATH, PUBLIC_LANDING_PATH)


def _public_config():
    """GROUPGATE (Khanh 05/12): the landing reads the switch and the invite link; never the group id."""
    from core import group_gate
    return group_gate.public_config()


def _public_landing():
    """LANDING4: numbers (db.landing_public) + the GROUPGATE switch and invite link + this environment's bot link.
    Never the group id, a token or a payment account."""
    from core import config as _config
    from db import landing_public
    out = landing_public.public_numbers()
    out.update(_public_config())
    name = (getattr(_config, "BOT_USERNAME", "") or "").strip().lstrip("@")
    out["bot_url"] = ("https://t.me/" + name) if re.fullmatch(r"[A-Za-z0-9_]{5,64}", name) else ""
    return out


def _public_pricing():
    """LANDINGPRICE: the two numbers the public landing shows; nothing else leaves here."""
    from db import settings
    return {"premium_price_vnd": int(settings.get("PREMIUM_PRICE_VND")),
            "trial_days": int(settings.get("PERSONAL_TRIAL_DAYS"))}


ROUTES = [
    # ---- public
    Route("GET", "/legal/{doc}",
          lambda r: __import__("webapp.legal_public", fromlist=["render"]).render(r.p["doc"], r.q.get("lang")),
          public=True, html=True),
    Route("GET", "/api/health", lambda r: ({"ok": True}, 200), public=True),
    Route("GET", "/api/bot-status", lambda r: (bot_health.status("broker"), 200), public=True),
    Route("GET", "/api/renter/bot-status",
          lambda r: (bot_health.status("renter"), 200), public=True, role="renter"),
    Route("GET", "/api/renter/texts/{feature}",
          lambda r: ({"texts": renter_text.public_miniapp_texts(r.p["feature"])}, 200),
          public=True, role="renter"),
    Route("GET", "/api/renter/schedule-texts/{feature}",
          lambda r: ({"texts": renter_text.public_schedule_texts(r.p["feature"])}, 200),
          public=True, role="renter"),
    Route("GET", "/api/listing-codes", lambda r: api.get_listing_codes()),
    Route("GET", "/api/area-options", lambda r: api.get_client_area_options()),
    Route("GET", "/api/market", lambda r: api_market.get_market_api(r.broker)),
    Route("GET", "/api/market/lookup", lambda r: api_market.get_market_lookup_api(
        r.broker, r.q.get("district"), r.q.get("bed"))),
    Route("POST", "/api/market/open", lambda r: api_market.post_market_open_api(r.broker, r.body)),   # NENLAM9 12/12
    Route("GET", "/api/location-suggest", lambda r: api.location_suggest(
        r.q.get("kind", ""), r.q.get("q", ""))),
    Route("GET", "/api/renter/me", lambda r: api_renter.get_me(
        r.broker, request_id=r.q.get("request"), first_name=r.auth_user.get("first_name"),
        photo_token=BOT_TOKEN), role="renter"),
    Route("GET", "/api/renter/lang", lambda r: api_renter.get_language(r.broker), role="renter"),
    Route("POST", "/api/renter/language", lambda r: api_renter.post_language(r.broker, r.body), role="renter"),
    Route("GET", "/api/renter/profile", lambda r: api_renter.get_profile(
        r.broker, first_name=r.auth_user.get("first_name")), role="renter"),
    Route("POST", "/api/renter/profile/delete",
          lambda r: api_renter.post_profile_delete(r.broker), role="renter"),
    Route("POST", "/api/renter/sponsored", lambda r: api_renter.post_sponsored(r.broker, r.body), role="renter"),
    Route("GET", "/api/renter/history/{request}",
          lambda r: api_renter.get_history(r.broker, r.p["request"]), role="renter"),
    Route("GET", "/api/renter/near/map", lambda r: api_renter.get_near_map(r.broker, r.q.get("lang")), role="renter"),
    Route("GET", "/api/renter/near/mapmode", lambda r: api_renter.get_near_mapmode(), role="renter"),
    Route("GET", "/api/renter/near/tap", lambda r: api_renter.get_near_tap(r.q.get("x"), r.q.get("y")), role="renter"),
    Route("GET", "/api/renter/near/search", lambda r: api_renter.get_near_search(r.q.get("q")), role="renter"),
    Route("POST", "/api/renter/near", lambda r: api_renter.post_near(r.broker, r.body), role="renter"),
    Route("GET", "/api/renter/draft", lambda r: api_renter.get_draft(r.broker), role="renter"),
    Route("POST", "/api/renter/request", lambda r: api_renter.post_create(r.broker, r.body), role="renter"),
    Route("GET", "/api/renter/request/{request}", lambda r: api_renter.get_request(r.broker, r.p["request"], photo_token=BOT_TOKEN), role="renter"),
    Route("PUT", "/api/renter/request/{request}", lambda r: api_renter.put_request(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/request/{request}/close",
          lambda r: api_renter.post_close(r.broker, r.p["request"], r.body), role="renter"),
    Route("GET", "/api/renter/offers/{request}",
          lambda r: api_renter.get_offers(
              r.broker, r.p["request"], photo_token=BOT_TOKEN,
              area=r.q.get("area"), price_max=r.q.get("price_max")), role="renter"),
    Route("POST", "/api/renter/offers/{request}/skip",
          lambda r: api_renter.post_skip(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/offers/{request}/unskip",
          lambda r: api_renter.post_unskip(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/offers/{request}/more",
          lambda r: api_renter.post_more(r.broker, r.p["request"]), role="renter"),
    Route("POST", "/api/renter/offers/{request}/near",
          lambda r: api_renter.post_near(r.broker, r.p["request"]), role="renter",
          handler_owned_params=("request",)),
    Route("GET", "/api/renter/offers/{request}/home/{offer}",
          lambda r: api_renter.get_offer_home(
              r.broker, r.p["request"], r.p["offer"], photo_token=BOT_TOKEN), role="renter"),
    Route("POST", "/api/renter/offers/{request}/home/{offer}/ask",
          lambda r: api_renter.post_offer_ask(
              r.broker, r.p["request"], r.p["offer"], r.body), role="renter",
          handler_owned_params=("request",)),
    Route("GET", "/api/renter/offers/{request}/home/{offer}/ask",
          lambda r: api_renter.get_offer_ask(
              r.broker, r.p["request"], r.p["offer"]), role="renter",
          handler_owned_params=("request",)),
    Route("GET", "/api/renter/stock/{request}",
          lambda r: api_renter.get_stock(r.broker, r.p["request"], photo_token=BOT_TOKEN), role="renter"),
    Route("POST", "/api/renter/stock/{request}/ask",
          lambda r: api_renter.post_stock_ask(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/stock/{request}/skip",
          lambda r: api_renter.post_stock_skip(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/offers/{request}/shortlist",
          lambda r: api_renter.post_shortlist(r.broker, r.p["request"], r.body), role="renter"),
    Route("GET", "/api/renter/schedule/{request}",
          lambda r: api_renter.get_schedule(
              r.broker, r.p["request"], username=r.auth_user.get("username"),
              photo_token=BOT_TOKEN, home=r.q.get("home")), role="renter"),
    Route("GET", "/api/renter/booked/{request}",
          lambda r: api_renter.get_booked(
              r.broker, r.p["request"], photo_token=BOT_TOKEN), role="renter"),
    Route("GET", "/api/renter/contacts/{request}",
          lambda r: api_renter.get_contacts(r.broker, r.p["request"]), role="renter"),
    Route("GET", "/api/renter/kept/{request}",
          lambda r: api_renter.get_kept(r.broker, r.p["request"]), role="renter"),
    Route("POST", "/api/renter/kept/{request}",
          lambda r: api_renter.post_kept(r.broker, r.p["request"], r.body), role="renter"),
    Route("GET", "/api/renter/debrief/{request}",
          lambda r: api_renter.get_debrief(r.broker, r.p["request"]), role="renter"),
    Route("POST", "/api/renter/debrief/{request}",
          lambda r: api_renter.post_debrief(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/debrief/{request}/clear-note",
          lambda r: api_renter.post_debrief_clear_note(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/review/{request}",
          lambda r: api_renter.post_review(r.broker, r.p["request"], r.body), role="renter"),
    Route("GET", "/api/renter/deal-check/{request}/{home}",
          lambda r: api_renter.get_deal_check(r.broker, r.p["request"], r.p["home"]), role="renter"),
    Route("POST", "/api/renter/deal-check/{request}/{home}",
          lambda r: api_renter.post_deal_check(r.broker, r.p["request"], r.p["home"], r.body), role="renter"),
    Route("POST", "/api/renter/followup/{request}",
          lambda r: api_renter.post_followup(r.broker, r.p["request"], r.body), role="renter"),
    Route("POST", "/api/renter/schedule/{request}",
          lambda r: api_renter.post_schedule(
              r.broker, r.p["request"], r.body, username=r.auth_user.get("username")), role="renter"),
    Route("POST", "/api/renter/schedule/{request}/cancel",
          lambda r: api_renter.post_cancel_schedule(r.broker, r.p["request"], r.body), role="renter"),
    Route("GET", "/api/renter-viewing/{request}",
          lambda r: api_renter.get_viewing(r.broker, r.p["request"]), role="broker"),
    Route("POST", "/api/renter-viewing/{request}/confirm",
          lambda r: api_renter.post_confirm(r.broker, r.p["request"], r.body), role="broker",
          own_deleted_listing_ok=True),
    Route("POST", "/api/renter-viewing/{request}/decline",
          lambda r: api_renter.post_decline(r.broker, r.p["request"]), role="broker"),
    Route("GET", "/s/{token}", lambda r: share.render_share_page(
        r.p["token"], r.q.get("lang"), client_ip=r.client_ip, accept_language=r.accept_language,
        user_agent=r.user_agent, own=r.q.get("own") == "1", referer=r.referer, query=r.q),      # H7: preview bots and the broker's own open are not opens
          public=True, html=True),
    Route("POST", "/s/{token}/book",
          lambda r: share.handle_booking(
              r.p["token"], r.body, r.client_ip,
              telegram_user_id=_verified_renter_telegram_id(r.telegram_init_data)), public=True),
    Route("POST", "/s/{token}/booking-status",
          lambda r: share.handle_booking_status(r.p["token"], r.body, r.client_ip), public=True),
    Route("POST", "/s/{token}/booking-cancel",
          lambda r: share.handle_booking_cancel(r.p["token"], r.body, r.client_ip), public=True),
    # WEBNOTIFY 12/12 (Khanh duyet A+B): the private tracking link of a web booking; the booking code IS the access
    Route("GET", "/lich/{code}", lambda r: share_track.render_track_page(r.p["code"]), public=True, html=True),
    Route("POST", "/lich/status", lambda r: share_track.handle_track_status(r.body, r.client_ip), public=True),
    Route("POST", "/lich/cancel", lambda r: share_track.handle_track_cancel(r.body, r.client_ip), public=True),
    Route("POST", "/s/{token}/contact",
          lambda r: share.handle_contact_click(r.p["token"], r.body, r.client_ip, user_agent=r.user_agent), public=True),
    Route("POST", "/s/{token}/seen",      # LISTINGREPORT L1: the visitor opened one home of a several-home link
          lambda r: share.handle_listing_seen(r.p["token"], r.body, r.client_ip, user_agent=r.user_agent), public=True),
    Route("POST", "/s/{token}/report",
          lambda r: share.handle_report(r.p["token"], r.body, r.client_ip), public=True),
    Route("POST", "/s/{token}/ask",
          lambda r: api_share_questions.handle_ask(r.p["token"], r.body, r.client_ip), public=True),
    Route("POST", "/s/{token}/questions",
          lambda r: api_share_questions.handle_questions(r.p["token"], r.body, r.client_ip), public=True),
    # BROKERKHO-DETAIL part 1+2 (Khanh 04/12): booking / report / contact from the /m/ detail, for the page owner.
    *[Route("POST", "/m/{slug}/{listing}/" + action,
            (lambda action: lambda r: bpage.stock_action(
                r.p["slug"], r.p["listing"], action, r.body, r.client_ip,
                telegram_user_id=(_verified_renter_telegram_id(r.telegram_init_data) if action == "book" else None)))(action),
            public=True) for action in bpage.STOCK_ACTIONS],
    # BROKERKHO-SHORTLIST (04/12): homes saved on /m/<name> -> a /start m_<code> link of the renter bot
    Route("POST", "/m/{slug}/shortlist", lambda r: bpage.shortlist_post(r.p["slug"], r.body, r.client_ip), public=True),
    Route("POST", "/m/{slug}/askmany", lambda r: bpage.askmany_post(r.p["slug"], r.body, r.client_ip), public=True),
    # LISTINGREPORT L2 (11/12): beacons of the public page /m/<name>; always {"ok": true} (no reason told), 404 closed page, 429 rate.
    Route("POST", "/m/{slug}/contact",
          lambda r: bpage.beacon_contact(r.p["slug"], r.body, r.client_ip, user_agent=r.user_agent), public=True),
    Route("POST", "/m/{slug}/ev",
          lambda r: bpage.beacon_event(r.p["slug"], r.body, r.client_ip, user_agent=r.user_agent), public=True),
    Route("POST", "/m/{slug}/seen",
          lambda r: bpage.beacon_seen(r.p["slug"], r.body, r.client_ip, user_agent=r.user_agent), public=True),
    Route("GET", "/gioi-thieu", lambda r: landing_public.page(r.q.get("lang"), r.accept_language), public=True, html=True),
    # PAYSAFE (04/12): the public Premium payment page, open whatever the payment safe mode switch says.
    Route("GET", PUBLIC_PRICING_PATH, lambda r: (_public_pricing(), 200), public=True),
    Route("GET", PUBLIC_CONFIG_PATH, lambda r: (_public_config(), 200), public=True),
    Route("GET", PUBLIC_LANDING_PATH, lambda r: (_public_landing(), 200), public=True),
    Route("GET", "/premium", lambda r: premium_page.page(r.q.get("lang"), r.accept_language), public=True, html=True),
    Route("POST", "/premium/paid", lambda r: premium_page.paid(r.body, r.client_ip), public=True),
    # BROKER-KHO (03/12/2026): the broker's own page /m/<name> is served before the route loop (_broker_page);
    # these are its mini app routes and the two public JSON routes (404 like the page when it is not open).
    Route("GET", "/api/broker-page", bpage.get_settings),
    Route("PUT", "/api/broker-page", bpage.put_settings, idempotent=True),
    Route("PUT", "/api/broker-page/hidden", bpage.set_hidden, idempotent=True),
    Route("POST", "/api/broker-page/groups", bpage.create_group, idempotent=True),
    Route("PUT", "/api/broker-page/groups/{group}", bpage.update_group, idempotent=True),
    Route("DELETE", "/api/broker-page/groups/{group}", bpage.delete_group, idempotent=True),
    Route("POST", "/api/broker-page/verify-phone", bpage.verify_phone, idempotent=True),
    # LISTINGREPORT L3 (11/12): the personal-page report (spec 6.2, 6.3); the per-home report is under /api/listing/{listing}/report.
    Route("GET", "/api/broker-page/report", lambda r: api.broker_page_report(r.broker, r.q)),
    Route("GET", "/api/broker-page/report/listings", lambda r: api.broker_page_report_listings(r.broker, r.q)),
    Route("GET", "/api/m/{slug}/listings", lambda r: bpage.api_listings(r.p["slug"], r.q, r.client_ip), public=True),
    Route("GET", "/api/m/{slug}/areas", lambda r: bpage.api_areas(r.p["slug"], r.q, r.client_ip), public=True),
    Route("GET", "/api/m/{slug}/mapmode", lambda r: bpage.api_mapmode(r.p["slug"], r.client_ip), public=True),   # MMAP 10/12
    Route("GET", "/kho", lambda r: kho_public.page(None, r.q.get("lang"), r), public=True, html=True),
    Route("GET", "/kho/{entry}", lambda r: kho_public.page(r.p["entry"], r.q.get("lang"), r), public=True, html=True),
    Route("GET", "/api/kho", lambda r: kho_public.list_stock(r.q, r.client_ip, req=r), public=True),
    Route("GET", "/api/kho/market", lambda r: kho_public.market_table(r.q, r.client_ip), public=True),
    Route("POST", "/api/kho/event", lambda r: kho_public.post_event(r.body, r.client_ip, r), public=True),
    Route("GET", "/api/kho/{entry}", lambda r: kho_public.get_entry(r.p["entry"], r.q, r.client_ip, req=r),
          public=True),
    # ---- listings
    Route("GET", "/api/listings", _get_listings),
    Route("GET", "/api/listings/fresh", lambda r: api.get_fresh_screen(r.broker, photo_token=BOT_TOKEN)),
    Route("POST", "/api/listings/confirm-available", lambda r: api.confirm_available_bulk(r.broker, r.body)),
    Route("GET", "/api/share-mode", lambda r: api.get_share_mode(r.broker, r.q.get("lang"))),
    Route("PUT", "/api/share-mode", lambda r: api.put_share_mode(r.broker, r.body)),
    Route("GET", "/api/secretary/auto", lambda r: api.get_secretary_auto(r.broker)),          # SECEMBER 14/12
    Route("PUT", "/api/secretary/auto", lambda r: api.put_secretary_auto(r.broker, r.body)),
    Route("POST", "/api/listings", lambda r: api.create_listing(r.broker, r.body),
          idempotent=True),
    # Bytes are deliberately handled by Handler._upload_photo rather than the
    # JSON route dispatcher: _body() has a 64 KiB JSON safety limit.
    Route("POST", "/api/listings/parse",
          lambda r: api2.parse_text_api("listing", r.body.get("text"), r.broker)),
    Route("GET", "/api/listing/{listing}",
          lambda r: api.get_listing(r.broker, r.p["listing"],
                                    photo_token=BOT_TOKEN)),
    Route("GET", "/api/listing/{listing}/report",
          lambda r: api.listing_report(r.broker, r.p["listing"], r.q, photo_token=BOT_TOKEN)),
    Route("POST", "/api/listing/{listing}/link",
          lambda r: api.listing_link(r.broker, r.p["listing"], r.body),
          idempotent=True),
    Route("GET", "/api/listing/{listing}/clients",
           lambda r: api.get_listing_clients(r.broker, r.p["listing"],
                                             limit=_limit(r.q, 20))),
    Route("POST", "/api/listing/{listing}/softreq",
          lambda r: api.set_listing_softreq(r.broker, r.p["listing"], r.body)),
    Route("PUT", "/api/listing/{listing}",
          lambda r: api.update_listing(r.broker, r.p["listing"],
                                       _obj(r.body, "fields"),
                                       _expected(r.body),
                                       duplicate_action=r.body.get("duplicate_action", "ask"))),
    Route("POST", "/api/listing/{listing}/description/confirm",
          lambda r: api.confirm_listing_description(
              r.broker, r.p["listing"], r.body), idempotent=True),
    Route("POST", "/api/listing/{listing}/post-share-prepared",   # FBSHARE 11/12: saved post -> Telegram chats
          lambda r: api.prepare_post_share(r.broker, r.p["listing"], (r.body or {}).get("lang") or "vi", BOT_TOKEN),
          idempotent=True),
    Route("GET", "/api/listing/{listing}/named-photos",          # NAMEBAR 11/12: signed URLs of the named photos
          lambda r: api.get_named_photos(r.broker, r.p["listing"], BOT_TOKEN)),
    Route("DELETE", "/api/listing/{listing}/photo/{entry}",
          lambda r: api.delete_listing_photo(r.broker, r.p["listing"],
                                             r.p["entry"])),
    Route("PUT", "/api/listing/{listing}/status",
          lambda r: api.set_status(r.broker, r.p["listing"],
                                   r.body.get("status"))),
    Route("POST", "/api/listing/{listing}/refresh",
          lambda r: api.refresh_listing(r.broker, r.p["listing"],
                                        r.body.get("status"))),
    Route("POST", "/api/listings/bulk_status",   # BULKCONFIRM 16/12
          lambda r: api.bulk_listing_status(r.broker, (r.body or {}).get("ids"), (r.body or {}).get("action"))),
    Route("GET", "/api/post/preview",
          lambda r: api2.post_preview_api(r.broker)),
    Route("GET", "/api/post/{listing}",
          lambda r: api.get_post(r.broker, r.p["listing"],
                                 lang=r.q.get("lang", "vi"))),
    Route("GET", "/api/post/{listing}/description-preview",
          lambda r: api.preview_post_description(r.broker, r.p["listing"],
                                                  lang=r.q.get("lang", "vi"), add=r.q.get("add", ""))),
    Route("GET", "/api/post-settings",
          lambda r: api.get_post_settings(r.broker)),
    Route("PUT", "/api/post-settings",
          lambda r: api.put_post_settings(r.broker, r.body)),
    Route("PUT", "/api/post/{listing}",
          lambda r: api.put_post(r.broker, r.p["listing"],
                                 r.body.get("lang", "vi"),
                                 r.body.get("text", ""))),
    Route("POST", "/api/post/{listing}/generate",
          lambda r: api.generate_post(r.broker, r.p["listing"],
                                      r.body.get("lang", "vi")),
          idempotent=True),
    Route("POST", "/api/post/{listing}/regenerate",
          lambda r: api.regenerate_post(r.broker, r.p["listing"], r.body),
          idempotent=True),
    Route("POST", "/api/post/{listing}/use-as-description",
          lambda r: api.use_post_as_description(r.broker, r.p["listing"], r.body),
          idempotent=True),
    # ---- MULTI send picker and review
    Route("GET", "/api/send/listings", lambda r: api.send_listings(r.broker, r.q.get("client_id"), include_stale=r.q.get("include_stale") == "1")),
    Route("GET", "/api/send/clients", lambda r: api.send_clients(r.broker, r.q.get("ids"))),
    Route("POST", "/api/send/preview", lambda r: api.send_preview(
        r.broker, r.body.get("listing_ids"), r.body.get("client_id"),
        r.body.get("lang"), r.body.get("template", "greet"), photo_token=BOT_TOKEN)),
    # ---- trials, shares, propose
    Route("GET", "/api/trial/{feature}",
          lambda r: api.get_trial(r.broker, r.p["feature"])),
    Route("POST", "/api/trial/{feature}/use",
          lambda r: api.use_trial(r.broker, r.p["feature"])),
    Route("GET", "/api/shares", lambda r: api.list_shares(r.broker, r.q.get("client_id"))),
    Route("GET", "/api/share/{share}",
          lambda r: api.get_share(r.broker, r.p["share"], photo_token=BOT_TOKEN)),
    Route("GET", "/api/share-bookings", lambda r: api.list_share_bookings(r.broker)),
    Route("POST", "/api/share",
          lambda r: api.create_share(r.broker, r.body.get("listing_ids"),
                                     title=r.body.get("title", ""),
                                      client_id=r.body.get("client_id"),
                                      lang=r.body.get("lang"),
                                      session_token=r.body.get("session_token"),
                                      template=r.body.get("template", "greet"),
                                      text=r.body.get("text"),
                                      availability=r.body.get("availability")), idempotent=True,
          own_deleted_listing_ok=True),
    Route("POST", "/api/share/prepare",
          lambda r: api.prepare_share(r.broker, r.body.get("listing_ids"),
                                      title=r.body.get("title", ""),
                                      client_id=r.body.get("client_id"),
                                      lang=r.body.get("lang"),
                                      session_token=r.body.get("session_token"),
                                      availability=r.body.get("availability")), idempotent=True),
    Route("POST", "/api/share/{share}/confirm",
          lambda r: api.confirm_prepared_share(r.broker, r.p["share"]), idempotent=True),
    Route("POST", "/api/share/{share}/cancel",
          lambda r: api.cancel_share(r.broker, r.p["share"]), idempotent=True),
    Route("GET", "/api/admin/reports",
          lambda r: api.admin_list_reports(r.broker)),
    Route("GET", "/api/propose/{request}",
          lambda r: api.get_propose(r.broker, r.p["request"])),
    Route("POST", "/api/propose/{request}",
          lambda r: api.submit_propose(r.broker, r.p["request"],
                                       r.body.get("listing_ids"),
                                       r.body.get("availability")), idempotent=True),
    Route("POST", "/api/propose/{request}/decline",
          lambda r: api.decline_lead(r.broker, r.p["request"])),
    Route("POST", "/api/propose/{request}/release",
          lambda r: api.release_propose_slot(r.broker, r.p["request"])),
    Route("GET", "/api/xbroker", lambda r: api.get_xbroker_requests(r.broker)),
    Route("POST", "/api/clients/{client}/xbroker",
          lambda r: api.post_client_xbroker(r.broker, r.p["client"]), idempotent=True),
    Route("GET", "/api/xbroker/mine", lambda r: api.get_xbroker_mine(r.broker)),
    Route("GET", "/api/xbroker/{request}/board", lambda r: api.get_xbroker_board(r.broker, r.p["request"])),
    Route("POST", "/api/xbroker/{request}/shortlist",
          lambda r: api.post_xbroker_shortlist(r.broker, r.p["request"], r.body), idempotent=True),
    Route("POST", "/api/xbroker/{request}/skip",
          lambda r: api.post_xbroker_skip(r.broker, r.p["request"], r.body), idempotent=True),
    Route("POST", "/api/xbroker/{request}/confirm",
          lambda r: api.post_xbroker_confirm(r.broker, r.p["request"], r.body), idempotent=True),
    Route("POST", "/api/xbroker/{request}/close",
          lambda r: api.post_xbroker_close(r.broker, r.p["request"]), idempotent=True),
    Route("POST", "/api/xbroker/{request}/hold",
          lambda r: api.hold_xbroker_slot(r.broker, r.p["request"]), idempotent=True),
    Route("GET", "/api/pay", lambda r: api.get_pay(r.broker)),
    Route("GET", "/api/terms", lambda r: api.get_terms(r.broker)),
    Route("POST", "/api/terms/accept", lambda r: api.post_terms_accept(r.broker, r.body)),
    Route("GET", "/api/legal", lambda r: api.get_legal(r.q.get("doc"), r.q.get("lang", "vi"))),
    Route("GET", "/api/today", lambda r: api.get_today(
        r.broker, first_name=r.auth_user.get("first_name"), seen=r.q.get("seen"))),      # H7: ?seen=dashboard|brief
    Route("GET", "/api/pilot/me", lambda r: api_pilot.get_pilot_me_api(r.broker)),
    Route("POST", "/api/perf/open", lambda r: api_perfopen.post_open_api(r.broker, r.body)),   # OPENPERF 14/12
    Route("GET", "/api/support/meta", lambda r: api_support.get_meta_api(r.broker)),          # HOTRO 07/12
    Route("GET", "/api/support", lambda r: api_support.list_mine_api(r.broker)),
    Route("POST", "/api/support", lambda r: api_support.post_ticket_api(r.broker, r.body), idempotent=True),
    Route("GET", "/api/support/{ticket}", lambda r: api_support.get_mine_api(r.broker, r.p["ticket"])),
    Route("POST", "/api/support/{ticket}/messages", lambda r: api_support.post_message_api(
          r.broker, r.p["ticket"], r.body), idempotent=True),
    Route("GET", "/api/bugs/meta", lambda r: api_pilot.get_bug_meta_api(r.broker)),
    Route("POST", "/api/bugs", lambda r: api_pilot.post_bug_api(r.broker, r.body), idempotent=True),
    Route("GET", "/api/bugs/mine", lambda r: api_pilot.get_my_bugs_api(r.broker)),
    Route("GET", "/api/bugs/mine/{bug}", lambda r: api_pilot.get_my_bug_api(r.broker, r.p["bug"])),
    # ---- clients, viewings, deals, profile
    Route("GET", "/api/clients",
          lambda r: api2.list_clients_api(r.broker, status=r.q.get("status"), q=r.q.get("q"))),
    Route("POST", "/api/clients",
          lambda r: api2.create_client_api(r.broker, r.body), idempotent=True),
    Route("POST", "/api/clients/parse",
          lambda r: api2.parse_text_api("client", r.body.get("text"), r.broker)),
    Route("GET", "/api/client/{client}/matches",
          lambda r: api.get_client_matches(r.broker, r.p["client"],
                                           include_stale=r.q.get("include_stale") == "1",
                                            limit=_limit(r.q, 30),
                                           **({"like": r.q["like"]} if r.q.get("like") else {}))),
    Route("GET", "/api/client/{client}/viewing-listings",
          lambda r: api.get_client_viewing_listings(r.broker, r.p["client"])),
    Route("GET", "/api/client/{client}",
          lambda r: api2.get_client_api(r.broker, r.p["client"])),
    Route("PUT", "/api/client/{client}",
          lambda r: api2.update_client_api(r.broker, r.p["client"],
                                           _obj(r.body, "fields"))),
    Route("POST", "/api/client/{client}/notes",
          lambda r: api2.add_client_note_api(r.broker, r.p["client"],
                                             r.body.get("note")), idempotent=True),
    # Web "delete" of a client: closes it as cancelled and keeps the row.
    Route("POST", "/api/client/{client}/cancel",
          lambda r: api2.cancel_client_api(r.broker, r.p["client"]), idempotent=True),
    Route("POST", "/api/client/{client}/reopen",
          lambda r: api2.reopen_client_api(r.broker, r.p["client"]), idempotent=True),
    Route("GET", "/api/viewings", lambda r: api2.list_viewings_api(
          r.broker, scope=r.q.get("scope", "upcoming"), photo_token=BOT_TOKEN)),
    Route("POST", "/api/viewings",
          lambda r: api2.create_viewing_api(r.broker, r.body), idempotent=True),
    # RV: a viewing row is never deleted; these close or move it through
    # write_core (cancel takes {"no_show": true} for "Khách không đến").
    Route("POST", "/api/viewing/{viewing}/cancel",
          lambda r: api2.close_viewing_api(
              r.broker, r.p["viewing"],
              "no_show" if r.body.get("no_show") is True else "cancelled"), idempotent=True),
    Route("POST", "/api/viewing/{viewing}/done",
          lambda r: api2.close_viewing_api(r.broker, r.p["viewing"], "done", r.body), idempotent=True),
    Route("GET", "/api/viewing/{viewing}/outcome",
          lambda r: api2.viewing_outcome_info_api(r.broker, r.p["viewing"])),
    Route("POST", "/api/viewing/{viewing}/outcome",
          lambda r: api2.viewing_outcome_api(r.broker, r.p["viewing"], r.body), idempotent=True),
    Route("POST", "/api/listing/{listing}/rented-by",
          lambda r: api2.rented_by_api(r.broker, r.p["listing"], r.body), idempotent=True),
    Route("POST", "/api/listing/{listing}/reopen",
          lambda r: api2.reopen_listing_api(r.broker, r.p["listing"], r.body), idempotent=True),
    Route("POST", "/api/viewing/{viewing}/confirm",
          lambda r: api2.confirm_viewing_api(r.broker, r.p["viewing"], r.body), idempotent=True),
    Route("POST", "/api/viewing/{viewing}/listing/{listing}/answer",      # BOOKALL 08/12
          lambda r: api2.answer_viewing_listing_api(r.broker, r.p["viewing"], r.p["listing"], r.body), idempotent=True),
    Route("POST", "/api/viewing/{viewing}/reschedule",
          lambda r: api2.reschedule_viewing_api(r.broker, r.p["viewing"], r.body), idempotent=True),
    Route("POST", "/api/viewing/{viewing}/decline",
          lambda r: api2.decline_viewing_api(r.broker, r.p["viewing"]), idempotent=True),
    Route("GET", "/api/deals",
          lambda r: api2.list_deals_api(r.broker, month=r.q.get("month"),
                                        months=r.q.get("months"))),
    Route("POST", "/api/deals", lambda r: api2.create_deal_api(
          r.broker, r.body, require_client=True, route_status=201), idempotent=True),
    Route("GET", "/api/deal/{deal}",
          lambda r: api2.get_deal_api(r.broker, r.p["deal"])),
    Route("PUT", "/api/deal/{deal}",
          lambda r: api2.update_deal_api(r.broker, r.p["deal"], r.body), idempotent=True),
    Route("POST", "/api/deal/{deal}/cancel",
          lambda r: api2.cancel_deal_api(r.broker, r.p["deal"]), idempotent=True),
    Route("GET", "/api/profile", lambda r: api2.get_profile_api(
        r.broker, first_name=r.auth_user.get("first_name"))),
    Route("GET", "/api/credit", lambda r: api.get_credit_api(r.broker)),
    Route("GET", "/api/sponsor/pick/{request}", lambda r: api.get_sponsor_pick(r.broker, r.p["request"])),
    Route("POST", "/api/sponsor/send/{request}",
          lambda r: api.post_sponsor_send(r.broker, r.p["request"], r.body)),
    Route("PUT", "/api/admin/test-tier", lambda r: api2.set_test_tier_api(
          r.broker, r.body.get("tier"))),
    Route("GET", "/api/admin/reviews", lambda r: api_admin.get_reviews_api(
          r.broker, r.q.get("days"), bool(r.auth_user))),
    Route("GET", "/api/admin/reviews/{entry}", lambda r: api_admin.get_review_detail_api(
          r.broker, r.p["entry"], r.q.get("days"), bool(r.auth_user))),
    Route("GET", "/api/admin/timeline", lambda r: api_admin.get_timeline_api(
          r.broker, r.q, bool(r.auth_user))),
    Route("GET", "/api/admin/listings/{lid}/history", lambda r: api_admin.get_listing_history_api(
          r.broker, r.p["lid"], bool(r.auth_user))),
    Route("GET", "/api/admin/timeline/pairs", lambda r: api_admin.get_timeline_pairs_api(
          r.broker, r.q, bool(r.auth_user))),
    Route("GET", "/api/admin/renewal-mismatches", lambda r: api_admin.get_renewal_mismatches_api(
          r.broker, bool(r.auth_user))),
    Route("POST", "/api/admin/timeline/nudge", lambda r: api_admin.post_timeline_nudge_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("GET", "/api/admin/zalo/qr", lambda r: api_admin.get_zalo_qr_api(
          r.broker, bool(r.auth_user), BOT_TOKEN)),
    Route("POST", "/api/admin/zalo/pair", lambda r: api_admin.post_zalo_pair_api(
          r.broker, bool(r.auth_user), BOT_TOKEN)),
    Route("GET", "/api/admin/khoreview", lambda r: api_admin.get_khoreview_api(
          r.broker, BOT_TOKEN, bool(r.auth_user))),
    Route("GET", "/api/admin/khoreview/pair", lambda r: api_admin.get_khoreview_pair_api(
          r.broker, r.q, BOT_TOKEN, bool(r.auth_user))),
    Route("GET", "/api/admin/khoreview/labeled", lambda r: api_admin.get_khoreview_labeled_api(
          r.broker, r.q, bool(r.auth_user))),
    Route("POST", "/api/admin/khoreview/label", lambda r: api_admin.post_khoreview_label_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("POST", "/api/admin/khoreview/preview", lambda r: api_admin.post_khoreview_preview_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("POST", "/api/admin/khoreview/publish", lambda r: api_admin.post_khoreview_publish_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("POST", "/api/admin/khoreview/unmerge", lambda r: api_admin.post_khoreview_unmerge_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("GET", "/api/admin/khostock", lambda r: api_admin.get_khostock_api(r.broker, bool(r.auth_user))),
    Route("GET", "/api/admin/khosources", lambda r: api_admin.get_khosources_api(
          r.broker, r.q, bool(r.auth_user))),
    Route("GET", "/api/admin/khoage", lambda r: api_admin.get_khoage_api(r.broker, bool(r.auth_user))),
    Route("POST", "/api/admin/khoage/hold", lambda r: api_admin.post_khoage_hold_api(
          r.broker, r.body, bool(r.auth_user))),
    Route("GET", "/api/admin/khometrics", lambda r: api_admin.get_khometrics_api(
          r.broker, r.q.get("days"), bool(r.auth_user))),
    Route("GET", "/api/admin/brokers", lambda r: api_admin.get_brokers_api(
          r.broker, r.q, bool(r.auth_user))),
    Route("GET", "/api/admin/brokers/{bid}", lambda r: api_admin.get_broker_detail_api(
          r.broker, r.p["bid"], bool(r.auth_user))),
    Route("GET", "/api/admin/brokers/{bid}/chart", lambda r: api_admin.get_broker_chart_api(
          r.broker, r.p["bid"], bool(r.auth_user))),
    Route("GET", "/api/admin/pilot", lambda r: api_admin.get_pilot_api(r.broker, bool(r.auth_user))),   # PILOTTRACK
    Route("GET", "/api/admin/pilot/{bid}", lambda r: api_admin.get_pilot_detail_api(
          r.broker, r.p["bid"], bool(r.auth_user))),
    Route("GET", "/api/admin/support", lambda r: api_support.admin_list_api(                   # HOTRO 07/12
          r.broker, bool(r.auth_user), r.q.get("status"))),
    Route("GET", "/api/admin/support/{ticket}", lambda r: api_support.admin_get_api(
          r.broker, bool(r.auth_user), r.p["ticket"])),
    Route("POST", "/api/admin/support/{ticket}", lambda r: api_support.admin_post_api(
          r.broker, bool(r.auth_user), r.p["ticket"], r.body), idempotent=True),
    Route("GET", "/api/admin/bugs", lambda r: api_pilot.admin_list_api(
          r.broker, bool(r.auth_user), r.q.get("status"))),
    Route("GET", "/api/admin/bugs/{bug}", lambda r: api_pilot.admin_get_api(
          r.broker, bool(r.auth_user), r.p["bug"])),
    Route("PUT", "/api/admin/bugs/{bug}", lambda r: api_pilot.admin_put_api(
          r.broker, bool(r.auth_user), r.p["bug"], r.body), idempotent=True),
    Route("GET", "/api/admin/ops", lambda r: api_admin.get_opslog_api(r.broker, r.q, bool(r.auth_user))),   # OPSLOG
    Route("GET", "/api/admin/ops/{eid}", lambda r: api_admin.get_opslog_detail_api(
          r.broker, r.p["eid"], bool(r.auth_user))),
    Route("GET", "/api/admin/settings", lambda r: api_admin.get_settings_api(r.broker, bool(r.auth_user))),
    Route("PUT", "/api/admin/settings", lambda r: api_admin.put_setting_api(r.broker, r.body, bool(r.auth_user))),
    Route("GET", "/api/premium/status", lambda r: api2.premium_status_api(r.broker)),
    Route("GET", "/api/templates", lambda r: api_templates.list_templates_api(
          r.broker, r.q.get("client_id"), r.q.get("listing_id"), r.q.get("lang"))),
    Route("POST", "/api/templates", lambda r: api_templates.create_template_api(
          r.broker, r.body), idempotent=True),
    Route("PUT", "/api/template/{template}", lambda r: api_templates.update_template_api(
          r.broker, r.p["template"], r.body)),
    Route("POST", "/api/template/{template}/delete", lambda r: api_templates.delete_template_api(
          r.broker, r.p["template"])),
    Route("GET", "/api/posts", lambda r: api_posts.list_posts_api(r.broker)),
    Route("PUT", "/api/profile",
          lambda r: api2.update_profile_api(r.broker, _obj(r.body, "fields"))),
    Route("GET", "/api/listing-defaults",
          lambda r: api2.get_listing_defaults_api(r.broker)),
    Route("PUT", "/api/listing-defaults",
          lambda r: api2.put_listing_defaults_api(r.broker, r.body)),
    Route("GET", "/api/notify/prefs",
          lambda r: api2.get_notify_prefs_api(r.broker)),
    Route("PUT", "/api/notify/prefs",
          lambda r: api2.set_notify_pref_api(r.broker, r.body.get("pref"),
                                             r.body.get("enabled"))),
    Route("GET", "/api/referral", lambda r: api2.get_referral_api(r.broker)),
    Route("POST", "/api/premium/request",
          lambda r: api2.request_premium_api(r.broker, r.body.get("tier"))),
    Route("POST", "/api/premium/trial",
          lambda r: api2.start_personal_trial_api(r.broker), idempotent=True),
    # Cài đặt › Nối Zalo / WhatsApp (Khanh 27/11): same db.bridge_links functions as
    # /linkzalo, /linkwhatsapp, /unlinkzalo, /unlinkwhatsapp; scoped to the signed user.
    Route("PUT", "/api/profile/contacts", lambda r: api_contacts.put_contacts_api(r.broker, r.body), idempotent=True),
    # The QR upload is raw bytes, so Handler._upload_zalo_qr serves POST /api/profile/contacts/zalo-qr (like /api/photos).
    Route("DELETE", "/api/profile/contacts/zalo-qr", lambda r: api_contacts.delete_zalo_qr_api(r.broker)),
    Route("GET", "/api/bridges", lambda r: api_bridges.get_bridges_api(r.broker)),
    Route("POST", "/api/bridges/code", lambda r: api_bridges.post_code_api(r.broker, r.body)),
    Route("POST", "/api/bridges/send", lambda r: api_bridges.post_send_api(r.broker, r.body)),
    Route("POST", "/api/bridges/unlink", lambda r: api_bridges.post_unlink_api(r.broker, r.body)),
    # Hướng dẫn (HELPPAGE 28/11, tên cũ «Trợ giúp»): every broker-bot command, from the table behind the bot menu.
    Route("GET", "/api/help", lambda r: (help_commands.help_payload(), 200)),
]

# CANXEM 08/11: the "Cần xem" screen. The item id rides in the existing {entry} slot so the
# ownership matrix keeps its two lists; review_queue checks the owner itself.
ROUTES.append(Route("GET", "/api/canxem", lambda r: api_canxem.list_api(
        r.broker, photo_token=BOT_TOKEN)))
for _kind, _actions in api_canxem.ACTIONS.items():
    ROUTES.append(Route(
        "GET", f"/api/canxem/{_kind}/{{entry}}",
        lambda r, _k=_kind: api_canxem.get_api(
            r.broker, _k, r.p["entry"], photo_token=BOT_TOKEN)))
    for _action in _actions:
        ROUTES.append(Route(
            "POST", f"/api/canxem/{_kind}/{{entry}}/{_action}",
            lambda r, _k=_kind, _a=_action: api_canxem.act_api(
                r.broker, _k, r.p["entry"], _a, r.body)))


def v2_city_meta(city=cities.DEFAULT_CITY):
    """<meta> with the city's district list; pages-forms.js reads it as the area fallback."""
    import html as _html
    content = _html.escape(json.dumps(list(cities.districts(city)), ensure_ascii=False), quote=True)
    return '<meta name="tn-districts" content="%s">' % content


def v2_bot_meta():
    """K3: <meta> naming this environment's bot (BOT_USERNAME); platform.js reads it for the session-expired text."""
    import html as _html
    from core import config as _config
    name = (getattr(_config, "BOT_USERNAME", "") or "").strip().lstrip("@")
    return '<meta name="tn-bot" content="%s">' % _html.escape(name, quote=True)


# DEBTGATE: POST /api/pay/bill refusals and the cap on the broker's "Đây đúng là bill, gửi admin xem" (manual=1).
_ALREADY_SENT = {"error": "already_sent", "state": "pending",
                 "error_vi": "Bill đã gửi, đang chờ duyệt. Duyệt xong em nhắn trong bot."}
_MANUAL_BILL_LIMIT = 3
_MANUAL_BILL_WINDOW_S = 3600
_manual_bill_sends = {}
_manual_bill_lock = _threading.Lock()


def _manual_bill_allowed(broker_id, now=None):
    """At most 3 manual sends per broker per hour (in memory, like the other per-process rate windows)."""
    now = time.time() if now is None else now
    with _manual_bill_lock:
        recent = [t for t in _manual_bill_sends.get(broker_id, []) if now - t < _MANUAL_BILL_WINDOW_S]
        allowed = len(recent) < _MANUAL_BILL_LIMIT
        if allowed:
            recent.append(now)
        _manual_bill_sends[broker_id] = recent
        return allowed


def _bill_waiting(debt):
    """True when every overdue fee already has a bill waiting for review (a rejection clears bill_sent_at)."""
    rows = [db.get_deal(i) for i in debt.get("deal_ids") or []]
    return bool(rows) and all(r and r.get("bill_sent_at") is not None for r in rows)


SHARE_WIDTH, SHARE_QUALITY = 1280, 80


def share_jpeg(im):
    """FBSHARE 11/12 (Khanh: anh nhe de tai nhanh): the named photo scaled to 1280 px wide (bar and text scale with it,
    same proportion as the 1600 px download), JPEG q80 progressive. Facebook/Zalo recompress anyway."""
    from PIL import Image
    import io as _io
    if im.width > SHARE_WIDTH:
        im = im.resize((SHARE_WIDTH, max(1, round(im.height * SHARE_WIDTH / im.width))), Image.LANCZOS)
    buf = _io.BytesIO()
    im.save(buf, "JPEG", quality=SHARE_QUALITY, optimize=True, progressive=True)
    return buf.getvalue()


class Handler(BaseHTTPRequestHandler):
    server_version = "TrueNest"
    sys_version = ""      # PUBLICRATE: the Server header must not name the project or the Python version
    def version_string(self):
        return self.server_version   # no trailing space from the empty sys_version

    # H1 (review 15/11): socket timeout for every read, including headers and body.
    timeout = REQUEST_TIMEOUT

    # -- helpers ------------------------------------------------------
    def _body_pending(self):
        """True while the request declared a body that has not been read."""
        if getattr(self, "_body_read", False):
            return False
        value = (self.headers.get("Content-Length") or "").strip() if self.headers else ""
        return bool(value) and value != "0"

    def finish(self):
        """Lingering close (H1): when the answer left a body unread, closing at
        once makes the OS reset the socket, and the client can lose the answer
        (an expired session would read as a network error, not 401). Stop
        sending, then drain briefly; bounded by LINGER_SECONDS and 1 MB."""
        try:
            pending = self._body_pending() if hasattr(self, "headers") else False
        except Exception:
            pending = False
        super().finish()
        if not pending:
            return
        import socket as _socket
        sock = self.connection
        try:
            sock.shutdown(_socket.SHUT_WR)
            sock.settimeout(0.5)
            deadline, total = time.monotonic() + LINGER_SECONDS, 0
            while time.monotonic() < deadline and total < (1 << 20):
                chunk = sock.recv(65536)
                if not chunk:
                    break
                total += len(chunk)
        except OSError:
            pass

    def _send(self, status, body, ctype="application/json; charset=utf-8",
              headers=None):
        if status == 204:
            body = b""                              # no content: the answer to a beacon (POST /api/kho/event)
        elif isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        try:
            public_guard.note_response(self.command, urlparse(self.path or "").path, status, self._client_ip())   # L4
        except Exception:
            pass
        try:
            body = public_guard.decorate(self, status, body, ctype)   # PUBLICGUARD: hidden link in /kho and /m pages
        except Exception:
            pass
        self._headers_sent = True
        self._pilot_record(status, body)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        _ck = public_guard.set_cookie_header(self, status, ctype)   # PUBLICGUARD L2
        if _ck:
            self.send_header("Set-Cookie", _ck)
        # Telegram WebApp origins
        if urlparse(self.path or "").path in LANDING_PUBLIC_PATHS:
            # LANDINGPRICE + GROUPGATE: the static landing reads the price and the gate switch; only the landing
            # origins get CORS, nothing else.
            origin = (self.headers.get("Origin") or "") if self.headers else ""
            if origin in LANDING_ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Vary", "Origin")
            if status == 200:
                # LANDING4: the landing path is read once a minute at most by the Pages Function cache
                self.send_header("Cache-Control", "public, max-age=%d" % (
                    60 if urlparse(self.path or "").path == PUBLIC_LANDING_PATH else 300))
        elif (_cors := public_guard.cors_for(urlparse(self.path or "").path,
                                             (self.headers.get("Origin") if self.headers else None),
                                             (self.headers.get("Host") if self.headers else None))) is not None:
            for _k, _v in _cors.items():        # PUBLICGUARD L5: public kho/broker-page API, own origins only
                self.send_header(_k, _v)
        else:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods",
                             "GET, PUT, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Telegram-Init-Data, Idempotency-Key")
        # M1 (review 15/11): no MIME sniffing; never send a path (/s/<token>) to
        # another site; the public share pages cannot be framed. /v2 is not
        # framed-denied: web.telegram.org shows mini apps in an iframe.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin")
        _path = urlparse(self.path or "").path
        if _path.startswith(("/s/", "/m/", "/api/m/")) or _path == "/kho" or _path.startswith(("/kho/", "/api/kho")):
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        if _path == "/kho" or _path.startswith(("/kho/", "/api/kho")):
            # KHO PUBLIC (17/11): the stock page stays out of search engines for now
            self.send_header("X-Robots-Tag", "noindex, nofollow")
        if self._body_pending():
            # H1: the declared body was not read; its bytes must never be parsed
            # as a next keep-alive request. send_header sets close_connection.
            self.send_header("Connection", "close")
        _own = {str(k).lower() for k in (headers or {})}
        for name, value in public_guard.cache_headers(self, status, ctype).items():   # PUBLICCACHE 06/12
            if name.lower() not in _own:
                self.send_header(name, value)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _renter_api_hit(self, broker_id):
        """One renter API call; the per-minute limit is the admin setting RENTER_API_PER_MINUTE (default 120)."""
        from db import settings
        self.server.renter_api_rate.limit = int(settings.get("RENTER_API_PER_MINUTE"))
        return self.server.renter_api_rate.hit(broker_id, time.monotonic())

    def _pilot_record(self, status, body):
        """PILOTLOG: the one answer point (_send) writes a pilot_errors row when db.pilot_log.webapp_should_record."""
        self._renter_page_record(status)
        try:
            from db import pilot_log
            broker = getattr(self, "_pilot_broker", None)
            if not pilot_log.webapp_should_record(status, broker):
                return
            detail = getattr(self, "_pilot_detail", "") or ""
            if not detail and isinstance(body, (bytes, bytearray)) and body[:1] == b"{":
                try:
                    err = json.loads(body.decode("utf-8"))
                except ValueError:
                    err = None
                if isinstance(err, dict):
                    detail = str(err.get("error") or "") + ((" · " + str(err["field"])) if err.get("field") else "")
            pilot_log.record_error("webapp", broker_id=broker,
                                   step="%s %s" % (self.command, urlparse(self.path or "").path),
                                   kind=str(status), detail=detail)
        except Exception:  # noqa: BLE001 - recording never changes the answer
            log.debug("pilot log write failed", exc_info=True)

    def _renter_page_record(self, status):
        """OPSLOG: an error answer of the public renter page /s/ goes to ops_events with no identity: the path (share
        token cut to its first 6 characters), the method and the status; no IP, no header, no body."""
        try:
            from db import ops_events
            line = ops_events.renter_page_line(self.command, urlparse(self.path or "").path, status)
            if line:
                ops_events.record(line[0], "renter_page", str(int(status)), line[1])
        except Exception:  # noqa: BLE001 - recording never changes the answer
            log.debug("renter page log write failed", exc_info=True)

    def _json(self, status, obj, headers=None):
        self._send(status, obj, headers=headers)

    def _unauthorized(self):
        body = {"error": "unauthorized"}
        if DEV_MODE:
            body["dev"] = True
        return self._json(401, body)

    def _body(self):
        """The request body as a dict. Empty body -> {}. Not JSON, or JSON
        that is not an object -> BadRequest (400). Before 17/10 a bad body
        became {} silently and an array crashed the handler."""
        # H1 (review 15/11): a negative or non-number length is 400 (rfile.read(-1)
        # used to wait until the client closed); the size cap holds for every
        # method; a body that stops arriving ends in 408 by the socket timeout.
        declared = (self.headers.get("Content-Length") or "").strip()
        if not declared:
            self._body_read = True
            return {}
        try:
            n = int(declared)
        except ValueError:
            raise BadRequest({"error": "bad_content_length"}) from None
        if n < 0:
            raise BadRequest({"error": "bad_content_length"})
        if n == 0:
            self._body_read = True
            return {}
        if n > MAX_BODY_BYTES:
            raise BadRequest({"error": "too_large"}, status=413)
        raw = self.rfile.read(n)
        self._body_read = True
        if len(raw) != n:
            raise BadRequest({"error": "incomplete_body"})
        try:
            data = json.loads(raw.decode() or "{}")
        except (ValueError, UnicodeDecodeError):
            raise BadRequest({"error": "bad_json"}) from None
        if not isinstance(data, dict):
            payload = {"error": "body_must_be_object"}
            if not urlparse(self.path or "").path.startswith("/api/renter"):   # ERR400LANG: renter screens carry codes, not Vietnamese
                payload["error_vi"] = "Nội dung gửi lên phải là một đối tượng."
            raise BadRequest(payload)
        return data

    def _upload_photo(self, query):
        """Accept exactly one image, authenticated like every other write.

        Uploads are intentionally detached from a listing.  This lets the
        create form upload before a listing id exists; the later create/PUT
        still applies the broker-owned URLs and the shared photo rules.
        """
        broker_id = self._auth(query)
        if not broker_id:
            return self._unauthorized()
        # HOTRO Q4: ảnh của phiếu hỗ trợ (?purpose=support) theo luật /api/support*: người bị khoá / ngoài nhóm gửi được.
        door = "/api/support/photos" if (query or {}).get("purpose") in ("support", ["support"]) else "/api/photos"
        refusal = consent_refusal(broker_id, "POST", door, getattr(self, "_ops_session", False))
        if refusal:
            return self._json(*refusal)
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].lower()
        if ctype not in ("image/jpeg", "image/png", "image/webp"):
            raise BadRequest({"error": "unsupported_media_type"}, status=415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest({"error": "bad_content_length"}) from None
        if length < 1:
            raise BadRequest({"error": "empty_photo"})
        # Check the declared length before rfile.read: this protects memory
        # and, importantly, rejects an 11 MB request without consuming it.
        if length > photos.MAX_PHOTO_BYTES:
            raise BadRequest({"error": "too_large"}, status=413)
        refusal = broker_write_refusal(broker_id, "POST", door)
        if refusal:
            return self._json(*refusal)
        if not photo_budget.take(broker_id, "web"):
            return self._json(429, {"error": "photo_daily_cap",
                                    "error_vi": photo_budget.notice_text("vi")})
        raw = self.rfile.read(length)
        self._body_read = True
        if len(raw) != length:
            raise BadRequest({"error": "incomplete_body"})
        stored = photos.store_photo_bytes(raw, ctype)
        if not stored:
            raise BadRequest({"error": "invalid_image"})
        url, dhash, phash = stored
        if not url:
            raise BadRequest({"error": "photo_store_failed"}, status=503)
        # DUPUPDATE2-L2: hashes come from the bytes just received, never from the query/body.
        db.save_web_photo_hash(url, broker_id, dhash, phash)
        return self._json(201, {"url": url, "thumbnail_url": photos.thumb_url(url),
                                "dhash": dhash, "phash": phash})

    def _upload_zalo_qr(self, query):
        """CONTACTSET 30/11: one Zalo QR image for the signed broker. The declared size (2 MB) is checked before any read."""
        broker_id = self._auth(query)
        if not broker_id:
            return self._unauthorized()
        refusal = consent_refusal(broker_id, "POST", "/api/profile/contacts/zalo-qr", getattr(self, "_ops_session", False))
        if refusal:
            return self._json(*refusal)
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].lower()
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest({"error": "bad_content_length"}) from None
        if length < 1:
            raise BadRequest({"error": "empty_photo"})
        reason = broker_contacts.check_qr_upload(ctype, length)
        if reason:
            raise BadRequest({"error": "bad_field", "field": "zalo", "reason": reason,
                              "error_vi": broker_contacts.refusal_text("zalo", reason)},
                             status=415 if reason == "qr_type" else 413)
        refusal = broker_write_refusal(broker_id, "POST", "/api/profile/contacts/zalo-qr")
        if refusal:
            return self._json(*refusal)
        raw = self.rfile.read(length)
        self._body_read = True
        if len(raw) != length:
            raise BadRequest({"error": "incomplete_body"})
        try:
            contacts = broker_contacts.set_zalo_qr(broker_id, raw, ctype)
        except db.FieldError as exc:
            raise BadRequest({"error": "bad_field", "field": exc.field, "reason": exc.reason,
                              "error_vi": broker_contacts.refusal_text(exc.field, exc.reason)}) from None
        return self._json(201, {"ok": True, "contacts": contacts})

    def _upload_fee_bill(self, query, deal_id, path):
        """Accept one raw bill image and send it to the configured admin."""
        broker_id = self._auth(query)
        if not broker_id:
            return self._unauthorized()
        refusal = consent_refusal(broker_id, "POST", path, getattr(self, "_ops_session", False))
        if refusal:
            return self._json(*refusal)
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].lower()
        if ctype not in ("image/jpeg", "image/png", "image/webp"):
            raise BadRequest({"error": "unsupported_media_type",
                              "error_vi": "Chỉ nhận ảnh bill (JPG, PNG, WEBP)."}, status=415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest({"error": "bad_content_length",
                              "error_vi": "Kích thước ảnh bill không hợp lệ."}) from None
        if length < 1:
            raise BadRequest({"error": "empty_photo",
                              "error_vi": "Ảnh bill đang trống."})
        if length > photos.MAX_PHOTO_BYTES:
            raise BadRequest({"error": "too_large",
                              "error_vi": "Ảnh quá lớn (tối đa 10 MB)."}, status=413)
        refusal = broker_write_refusal(broker_id, "POST", path)
        if refusal:
            return self._json(*refusal)
        deal = db.get_deal(deal_id)
        if not deal or deal.get("broker_id") != broker_id:
            return self._json(404, {"error": "not_found"})
        shared_refusal = fee_bill.bill_refusal(deal)
        if shared_refusal == "deal_paid":
            return self._json(409, {"error": "deal_paid",
                                    "error_vi": "Deal này đã xác nhận nộp phí rồi."})
        if shared_refusal == "no_fee_due":
            return self._json(409, {"error": "no_fee_due",
                                    "error_vi": "Giao dịch này không có phí giới thiệu phải trả."})

        with self.server.fee_bill_lock(deal_id):
            deal = db.get_deal(deal_id)
            if not deal or deal.get("broker_id") != broker_id:
                return self._json(404, {"error": "not_found"})
            shared_refusal = fee_bill.bill_refusal(deal)
            if shared_refusal == "deal_paid":
                return self._json(409, {"error": "deal_paid",
                                        "error_vi": "Deal này đã xác nhận nộp phí rồi."})
            if shared_refusal == "no_fee_due":
                return self._json(409, {"error": "no_fee_due",
                                        "error_vi": "Giao dịch này không có phí giới thiệu phải trả."})
            if shared_refusal == "already_sent":
                body, status = api2.get_deal_api(broker_id, deal_id)
                body["already_sent"] = True
                return self._json(status, body)
            raw = self.rfile.read(length)
            self._body_read = True
            if len(raw) != length:
                raise BadRequest({"error": "incomplete_body",
                                  "error_vi": "Ảnh bill tải lên chưa đủ."})
            try:
                from io import BytesIO
                from PIL import Image
                with Image.open(BytesIO(raw)) as image:
                    image.verify()
            except Exception:
                raise BadRequest({"error": "invalid_image",
                                  "error_vi": "Ảnh bill không đọc được, chụp lại giúp em."}) from None
            sent = fee_bill.send_bill_bytes(broker_id, deal, raw)
            if sent == "admin_not_configured":
                return self._json(503, {"error": sent,
                                        "error_vi": "Chưa cấu hình admin nhận bill."})
            if sent != "sent":
                return self._json(502, {"error": "bill_send_failed",
                                        "error_vi": "Chưa gửi được bill cho admin. Thử lại sau ít phút."})
            body, status = api2.get_deal_api(broker_id, deal_id)
            body["already_sent"] = False
            return self._json(status, body)

    def _pay_bill(self, query, path):
        """DEBTGATE: POST /api/pay/bill, one raw bill image that pays EVERY unpaid fee of the broker.

        BILLNOAI (Khanh 04/12, legal Q1 "bill không qua AI"): the photo goes straight to the manual review in the ops
        bot, no AI look. ?manual=1 (sent by older pages after an AI refusal) is accepted and treated the same."""
        broker_id = self._auth(query)
        if not broker_id:
            return self._unauthorized()
        refusal = consent_refusal(broker_id, "POST", path, getattr(self, "_ops_session", False))
        if refusal:
            return self._json(*refusal)
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].lower()
        if ctype not in ("image/jpeg", "image/png", "image/webp"):
            raise BadRequest({"error": "unsupported_media_type",
                              "error_vi": "Chỉ nhận ảnh bill (JPG, PNG, WEBP)."}, status=415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest({"error": "bad_content_length",
                              "error_vi": "Kích thước ảnh bill không hợp lệ."}) from None
        if length < 1:
            raise BadRequest({"error": "empty_photo", "error_vi": "Ảnh bill đang trống."})
        if length > photos.MAX_PHOTO_BYTES:
            raise BadRequest({"error": "too_large", "error_vi": "Ảnh quá lớn (tối đa 10 MB)."}, status=413)
        refusal = broker_write_refusal(broker_id, "POST", path)
        if refusal:
            return self._json(*refusal)
        no_fee = {"error": "no_fee_due", "error_vi": "Không có phí quá hạn nào cần thanh toán."}
        first = db.payable_fees(broker_id)   # PRIVACYBILL 04/12: every unpaid fee, overdue or not
        if not first["count"]:
            return self._json(409, no_fee)
        if _bill_waiting(first):
            return self._json(409, dict(_ALREADY_SENT))
        # a 409 (nothing due / already sent) never spends a manual try: the cap is counted after those checks
        manual = query.get("manual") == "1"
        if manual and not _manual_bill_allowed(broker_id):
            return self._json(429, {"error": "rate_limited",
                                    "error_vi": "Đã gửi admin xem tay 3 lần trong 1 giờ. Thử lại sau ít phút."})
        raw = self.rfile.read(length)
        self._body_read = True
        if len(raw) != length:
            raise BadRequest({"error": "incomplete_body", "error_vi": "Ảnh bill tải lên chưa đủ."})
        try:
            from io import BytesIO
            from PIL import Image
            with Image.open(BytesIO(raw)) as image:
                image.verify()
        except Exception:
            raise BadRequest({"error": "invalid_image",
                              "error_vi": "Ảnh bill không đọc được, chụp lại giúp em."}) from None
        with self.server.fee_bill_lock("pay:%s" % broker_id):
            debt = db.payable_fees(broker_id)
            if not debt["count"]:
                return self._json(409, no_fee)
            if _bill_waiting(debt):
                return self._json(409, dict(_ALREADY_SENT))
            deals = [d for d in (db.get_deal(i) for i in debt["deal_ids"]) if d]
            sent = fee_bill.send_overdue_bill(broker_id, deals, raw, "")   # BILLNOAI: no AI line
            if sent == "admin_not_configured":
                return self._json(503, {"error": sent, "error_vi": "Chưa cấu hình admin nhận bill."})
            if sent != "sent":
                return self._json(502, {"error": "bill_send_failed",
                                        "error_vi": "Chưa gửi được bill cho admin. Thử lại sau ít phút."})
            return self._json(200, {"ok": True, "state": "pending", "count": debt["count"],
                                    "total_vnd": debt["total_vnd"]})

    def _credit_topup(self, query, path):
        """POST one raw transfer image for manual sponsored-credit review; never sends it to AI."""
        broker_id = self._auth(query)
        if not broker_id:
            return self._unauthorized()
        if not db.gate.sponsor_topup_open():
            return self._json(403, {"error": "sponsor_closed"})
        try:
            amount = int(query.get("amount", ""))
        except (TypeError, ValueError):
            amount = -1
        options = db.gate.sponsor_topup_options()
        option = next((row for row in options if row["amount_vnd"] == amount), None)
        if not option:
            return self._json(400, {"error": "bad_amount"})
        if db.sponsor_credit.pending_topup(broker_id):
            return self._json(409, {"error": "topup_pending"})
        refusal = consent_refusal(broker_id, "POST", path, getattr(self, "_ops_session", False))
        if refusal:
            return self._json(*refusal)
        ctype = self.headers.get("Content-Type", "").split(";", 1)[0].lower()
        if ctype not in ("image/jpeg", "image/png", "image/webp"):
            raise BadRequest({"error": "unsupported_media_type",
                              "error_vi": "Chỉ nhận ảnh bill (JPG, PNG, WEBP)."}, status=415)
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            raise BadRequest({"error": "bad_content_length",
                              "error_vi": "Kích thước ảnh bill không hợp lệ."}) from None
        if length < 1:
            raise BadRequest({"error": "empty_photo", "error_vi": "Ảnh bill đang trống."})
        if length > photos.MAX_PHOTO_BYTES:
            raise BadRequest({"error": "too_large", "error_vi": "Ảnh quá lớn (tối đa 10 MB)."}, status=413)
        refusal = broker_write_refusal(broker_id, "POST", path)
        if refusal:
            return self._json(*refusal)
        raw = self.rfile.read(length)
        self._body_read = True
        if len(raw) != length:
            raise BadRequest({"error": "incomplete_body", "error_vi": "Ảnh bill tải lên chưa đủ."})
        try:
            from io import BytesIO
            from PIL import Image
            with Image.open(BytesIO(raw)) as image:
                image.verify()
        except Exception:
            raise BadRequest({"error": "invalid_image",
                              "error_vi": "Ảnh bill không đọc được, chụp lại giúp em."}) from None
        from account import admin_billing, sponsor_topup
        with self.server.fee_bill_lock("credit:%s" % broker_id):
            if db.sponsor_credit.pending_topup(broker_id):
                return self._json(409, {"error": "topup_pending"})
            sent_at = admin_billing.bill_sent_now()
            topup_id = db.sponsor_credit.create_topup(
                broker_id, amount, option["credits"], db.gate.sponsor_price_vnd(), sent_at)
            if topup_id is None:
                return self._json(409, {"error": "topup_pending"})
            topup = db.sponsor_credit.get_topup(topup_id)
            sent = sponsor_topup.send_topup_bill(broker_id, topup, raw)
            if sent != "sent":
                db.sponsor_credit.decide_topup(
                    topup_id, "reject", expected_sent_at=sent_at, actor="send_failed")
                status = 503 if sent == "admin_not_configured" else 502
                if status == 503:
                    return self._json(503, {"error": sent, "error_vi": "Chưa cấu hình admin nhận bill."})
                return self._json(502, {"error": "bill_send_failed",
                                        "error_vi": "Chưa gửi được bill cho admin. Thử lại sau ít phút."})
            return self._json(200, {"ok": True, "state": "pending", "amount_vnd": amount,
                                    "credits": option["credits"]})

    def _renter_tgphoto(self, value):
        """Serve one signed, still-authorized renter offer photo. SECFIX15b M11: the bytes come from a small
        in-memory cache once fetched (the token and the offer are still checked on every request), and at most
        4 downloads from Telegram run at once (Server.tgphoto_slots)."""
        payload, reason = renter_offers.verify_photo_token(value, BOT_TOKEN, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404,
                              {"error": reason})
        file_id, reason = renter_offers.renter_photo_file(payload, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404,
                              {"error": reason})
        cache, slots = self.server.tgphoto_cache, self.server.tgphoto_slots
        cached = cache.get(file_id)
        if cached is None:
            if not slots.acquire(timeout=20):
                return self._json(503, {"error": "busy"})
            try:
                cached = cache.get(file_id)      # filled while this request waited
                if cached is None:
                    file_path = photos._get_file_path(file_id, BOT_TOKEN)
                    if not file_path:
                        return self._json(404, {"error": "not_found"})
                    data = photos._download_file(file_path, BOT_TOKEN)
                    if not data:
                        return self._json(502, {"error": "telegram_unavailable"})
                    if len(data) > 20 * 1024 * 1024:
                        return self._json(502, {"error": "too_large"})
                    ext = os.path.splitext(file_path)[1].lower()
                    cached = (data, MIME.get(ext, "image/jpeg"))
                    cache.put(file_id, cached)
            finally:
                slots.release()
        data, ctype = cached
        return self._send(200, data, ctype, {"Cache-Control": "private, max-age=3600"})

    def _broker_tgphoto(self, value):
        """Serve a signed Telegram photo after re-checking listing ownership."""
        payload, reason = photo_store.verify_broker_photo_token(
            value, BOT_TOKEN, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404,
                              {"error": reason})
        if "k" in payload:
            file_id = photo_store.held_photo_file(payload, time.time())
        else:
            file_id = photo_store.broker_photo_file(payload)
        if not file_id:
            return self._json(404, {"error": "not_found"})
        file_path = photos._get_file_path(file_id, BOT_TOKEN)
        if not file_path:
            return self._json(404, {"error": "not_found"})
        data = photos._download_file(file_path, BOT_TOKEN)
        if not data:
            return self._json(502, {"error": "telegram_unavailable"})
        if len(data) > 20 * 1024 * 1024:
            return self._json(502, {"error": "too_large"})
        ext = os.path.splitext(file_path)[1].lower()
        return self._send(200, data, MIME.get(ext, "image/jpeg"),
                          {"Cache-Control": "private, max-age=3600"})

    def _named_photo(self, value):
        """NAMEBAR 11/12: a listing photo with the broker's name bar. Signed URL (no header: Telegram downloadFile and
        browsers cannot send one); signature + expiry first, then owner and entry again, then the broker's current
        settings. Each 200 is counted per plan."""
        from webapp import photo_namebar
        from db import gate, namebar
        payload, reason = photo_namebar.verify(value, BOT_TOKEN, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404, {"error": reason})
        data, name = photo_namebar.photo_for(payload, BOT_TOKEN)
        if data is None:
            return self._json(502 if name == "photo_unavailable" else 404, {"error": name})
        try:
            info = photo_namebar.card_info(payload["u"])
            jpeg = photo_namebar.render_jpeg(photo_namebar.open_photo(data), info)
        except Exception:
            log.exception("named photo render failed")
            return self._json(502, {"error": "photo_unavailable"})
        try:
            namebar.record_download(payload["u"], gate.effective_tier(payload["u"]), info["style"], info["brand"])
        except Exception:
            pass
        return self._send(200, jpeg, "image/jpeg", {"Cache-Control": "private, max-age=1800",
                                                    "Content-Disposition": f'attachment; filename="{name}"'})

    def _share_photo(self, value):
        """FBSHARE 11/12: the same signed named photo for the share sheet / Telegram prepared message, NOT counted as a
        download (namebar_downloads stays the broker's own taps). Same signature, same checks as _named_photo."""
        from webapp import photo_namebar
        payload, reason = photo_namebar.verify(value, BOT_TOKEN, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404, {"error": reason})
        data, name = photo_namebar.photo_for(payload, BOT_TOKEN)
        if data is None:
            return self._json(502 if name == "photo_unavailable" else 404, {"error": name})
        try:
            jpeg = share_jpeg(photo_namebar.render(photo_namebar.open_photo(data), photo_namebar.card_info(payload["u"])))
        except Exception:
            log.exception("share photo render failed")
            return self._json(502, {"error": "photo_unavailable"})
        return self._send(200, jpeg, "image/jpeg", {"Cache-Control": "private, max-age=1800",
                                                    "Content-Disposition": f'inline; filename="{name}"'})

    def _kho_tgphoto(self, value):
        """Serve one Telegram-only photo on the admin kho review pages (short-lived signed token, KHOREVIEW2)."""
        from db import kho_review
        payload, reason = kho_review.verify_photo_token(value, BOT_TOKEN, time.time())
        if reason:
            return self._json(410 if reason == "expired" else 404, {"error": reason})
        file_id = kho_review.photo_file(payload)
        if not file_id:
            return self._json(404, {"error": "not_found"})
        file_path = photos._get_file_path(file_id, BOT_TOKEN)
        if not file_path:
            return self._json(404, {"error": "not_found"})
        data = photos._download_file(file_path, BOT_TOKEN)
        if not data:
            return self._json(502, {"error": "telegram_unavailable"})
        if len(data) > 20 * 1024 * 1024:
            return self._json(502, {"error": "too_large"})
        ext = os.path.splitext(file_path)[1].lower()
        return self._send(200, data, MIME.get(ext, "image/jpeg"), {"Cache-Control": "private, max-age=3600"})

    def _client_ip(self):
        """Visitor IP. CF-Connecting-IP counts only when the peer is a configured
        trusted proxy (TRUSTED_PROXIES) and the value is exactly one IP address
        (review 15/11 H2: anyone can type the header)."""
        peer = self.client_address[0]
        try:
            peer_ip = ipaddress.ip_address(peer)
        except ValueError:
            return peer
        if not any(net.version == peer_ip.version and peer_ip in net for net in TRUSTED_PROXIES):
            return peer
        claimed = str(self.headers.get("CF-Connecting-IP") or "").strip()
        try:
            return str(ipaddress.ip_address(claimed))
        except ValueError:
            return peer

    def _auth(self, query, role="broker", method=None, pattern=None):
        """Return broker_id or None. Demo mode (WEBAPP_DEV=1 only) bypasses
        Telegram auth; otherwise a valid signed initData is required."""
        if role == "renter":
            token = RENTER_BOT_TOKEN
            if not token or not BOT_TOKEN or token == BOT_TOKEN:
                return "renter_auth_not_configured"
            user = validate_init_data(self.headers.get("X-Telegram-Init-Data", ""), token)
            self._auth_user = user
            return user["id"] if user else None
        if DEV_MODE and query.get("demo") == "1":
            try:
                broker_id = int(query.get("broker_id", "0")) or None
                self._pilot_broker = broker_id
                if broker_id:
                    db.gate.note_bot_use(broker_id)
                return broker_id
            except ValueError:
                return None
        init_data = self.headers.get("X-Telegram-Init-Data", "")
        user = validate_init_data(init_data, BOT_TOKEN)
        if user:
            self._auth_user = user
            self._pilot_broker = user["id"]   # PILOTLOG: a signed-in broker (never a renter)
            try:
                db.gate.note_bot_use(user["id"])
            except Exception:
                logging.getLogger("webapp.auth").warning(
                    "pilot usage marker failed", exc_info=True)
            db.brokers.touch_last_seen(user["id"])     # ADMINBROKERS: never raises (logs and returns False)
            return user["id"]
        ops_allowed = (str(pattern or "").startswith("/api/admin/")
                       or (method == "GET" and pattern == "/api/profile"))
        if (ops_allowed and OPS_BOT_TOKEN and OPS_BOT_TOKEN != BOT_TOKEN):
            user = validate_init_data(init_data, OPS_BOT_TOKEN)
            if user and config.is_admin(user.get("id")):
                self._auth_user = user
                self._ops_session = True
                self._pilot_broker = user["id"]
                db.brokers.touch_last_seen(user["id"])
                return user["id"]
        return None

    # -- routing ------------------------------------------------------
    def do_OPTIONS(self):
        if self._maybe_share_redirect("OPTIONS"):
            return
        self._send(200, b"")

    def do_GET(self):
        self._guarded("GET")

    def do_HEAD(self):
        if self._maybe_share_redirect("HEAD"):
            return
        self.send_error(501, "Unsupported method ('HEAD')")

    def do_PUT(self):
        self._guarded("PUT")

    def do_POST(self):
        self._guarded("POST")

    def do_DELETE(self):
        self._guarded("DELETE")

    def _guarded(self, method):
        """Every request goes through here: one place turns an exception
        into JSON 500 (traceback to the log, never to the client)."""
        self._t0 = time.perf_counter()
        self._headers_sent = False
        self._body_read = False
        self._pilot_broker = None    # PILOTLOG: set by _auth for a signed-in broker
        self._pilot_detail = ""
        renter_rules.set_app_language(self.headers.get("X-App-Lang"))   # renter picked a language in the mini app
        ai_budget.set_actor(None)   # SEC3a: never inherit the previous request's caller (keep-alive / reused thread)
        try:
            if self._maybe_share_redirect(method):
                return
            # RANUT 07/12: one request reuses this thread's SQLite connections (the bot's pool since 10/11). Measured on
            # the staging VPS: a fresh connection re-reads the whole schema, GET /api/today opened ~100 of them
            # (1,496 ms); reused, the same call took 64 ms. The block closes them again when the request ends.
            # RANUT 08/12 buoc 4: a GET does not run the expiry sweep (it waited on the bot's write lock); the bot's
            # 30 s housekeeping job does it.
            with _db_core.reuse_connections(), (_db_match.no_sweep() if method == "GET" else nullcontext()):
                self._handle(method)
        except BadRequest as e:
            self._json(e.status, e.payload)
        except TimeoutError:
            # H1: the client stopped sending the body it declared. socket.timeout
            # is TimeoutError since 3.10. The connection is unusable: close it.
            self.close_connection = True
            if not self._headers_sent:
                try:
                    self._json(408, {"error": "request_timeout"})
                except OSError:
                    pass
        except db.DealConflictError as e:
            self._json(409, {"error": e.code})
        except db.FieldError as e:
            body = {"error": "bad_field", "field": e.field,
                    "reason": e.reason,
                    "fields": e.fields,
                    "error_vi": listing_rules.listing_error_text(
                        e.field, e.reason, e.suggested_value)}
            if e.suggested_value is not None:
                body["suggested_value"] = e.suggested_value
            self._json(400, body)
        except Exception as exc:
            log.exception("%s %s failed", method, urlparse(self.path).path)
            self._pilot_detail = "%s: %s" % (type(exc).__name__, exc)   # PILOTLOG: kept with the 500 row
            if not self._headers_sent:
                try:
                    self._json(500, {"error": "server_error"})
                except Exception:
                    pass

    def _maybe_share_redirect(self, method):
        """Redirect only a non-empty /s/<token> path to the configured origin."""
        if not SHARE_REDIRECT_BASE:
            return False
        parsed = urlparse(self.path or "")
        if re.fullmatch(r"/s/[^/]+(?:/.*)?", parsed.path) is None:
            return False
        target = SHARE_REDIRECT_BASE + parsed.path
        if parsed.query:
            target += "?" + parsed.query
        self._send(301 if method in ("GET", "HEAD") else 308, b"",
                   "text/plain; charset=utf-8", {"Location": target})
        return True

    def _handle(self, method):
        self._auth_user = None
        self._ops_session = False
        parsed = urlparse(self.path)
        query = dict(parse_qsl(parsed.query))
        path = parsed.path

        guard = public_guard.pre(method, path, self._client_ip(), self.headers)   # PUBLICGUARD: fail-open
        if guard:
            return self._json(*guard)
        rate_kind = public_rate.kind_for(method, path)
        if rate_kind and not public_rate.allowed(rate_kind, self._client_ip()):
            log.warning("public_rate_hit kind=%s", rate_kind)
            public_rate.note_cap_hit(rate_kind, self._client_ip())   # SCRAPEALERT 06/12: bot ops, throttled
            return self._json(429, {"error": "rate_limited"})
        if path.startswith("/media/") and not public_rate.referer_ok(self.headers.get("Referer"), self.headers.get("Host")):
            return self._json(403, {"error": "hotlink"})   # HOTLINK 06/12: an image embedded on another site
        if method == "GET" and path == "/robots.txt":
            # ROBOTS 06/12 (Khanh approved): keep crawlers off the API and the photos; say no to AI training/input.
            return self._send(200, ROBOTS_TXT.encode("utf-8"), "text/plain; charset=utf-8", {"Cache-Control": "public, max-age=3600"})

        if method == "POST" and path == "/api/photos":
            return self._upload_photo(query)
        if method == "POST" and path == "/api/profile/contacts/zalo-qr":
            return self._upload_zalo_qr(query)
        if method == "POST" and path == "/api/pay/bill":
            return self._pay_bill(query, path)
        if method == "POST" and path == "/api/credit/topup":
            return self._credit_topup(query, path)
        if method == "POST":
            match = re.fullmatch(r"/api/deal/([^/]+)/fee-bill", path)
            if match:
                return self._upload_fee_bill(query, match.group(1), path)

        if method == "GET":
            prefix = "/api/tgphoto/"
            if path.startswith(prefix):
                return self._broker_tgphoto(path[len(prefix):])
            prefix = "/api/namedphoto/"
            if path.startswith(prefix):
                return self._named_photo(path[len(prefix):])
            prefix = "/api/sharephoto/"
            if path.startswith(prefix):
                return self._share_photo(path[len(prefix):])
            prefix = "/api/admin/khophoto/"
            if path.startswith(prefix):
                return self._kho_tgphoto(path[len(prefix):])
            prefix = "/api/renter/tgphoto/"
            if path.startswith(prefix):
                return self._renter_tgphoto(path[len(prefix):])
            if path == "/":
                return self._legacy_v1_redirect(query)
            if path.startswith("/media/"):
                return self._media(path[len("/media/"):])
            if path.startswith("/static/"):
                return self._static(path[len("/static/"):])
            # V2 Stitch UI (Khanh 2026-10-16) — new design system
            # Every /v2/... path serves the SPA entry page (client-side
            # router), unless it names a real file under static/v2/.
            if path == "/v2" or path.startswith("/v2/"):
                return self._v2(path[len("/v2"):])
            # V3 route (23/11/2026): same SPA shell, v3 entry page + files under static/v3/.
            if path == "/v3" or path.startswith("/v3/"):
                return self._v3(path[len("/v3"):])
            if path.startswith("/m/"):
                return self._broker_page(path[len("/m/"):], parsed.query, query)

        for route in ROUTES:
            params = route.match(method, path)
            if params is None:
                continue
            # H1 (review 15/11): a signed-in route checks who is calling BEFORE
            # reading the body, so a stranger cannot make the server wait on it.
            if route.public:
                body = self._body() if method in ("PUT", "POST", "DELETE") else {}
                broker_id = None
            else:
                broker_id = self._auth(query, route.role, method, route.pattern)
                if broker_id == "renter_auth_not_configured":
                    return self._json(503, {"error": "renter_auth_not_configured"})
                if not broker_id:
                    return self._unauthorized()
                # Signed caller: read the body now, so a malformed body still
                # answers 400 before the registration check (old order).
                body = self._body() if method in ("PUT", "POST", "DELETE") else {}
                ai_budget.set_actor(broker_id, route.role)   # SEC3a: AI calls in this request count for this user
                if route.role == "renter" and not self._renter_api_hit(broker_id):
                    return self._json(429, {"error": "rate_limited"})   # SECFIX15b M11
                if route.role == "renter":
                    from core import renter_gate   # RENTERGATE 05/12: renter side not open to this renter yet
                    if not renter_gate.allowed(broker_id):
                        return self._json(403, renter_gate.app_refusal())
                    from core import renter_consent_gate
                    consent_exempt = route.pattern in ("/api/renter/language", "/api/renter/profile/delete")
                    if method in ("POST", "PUT") and not consent_exempt and not renter_consent_gate.write_allowed(broker_id):
                        return self._json(403, renter_consent_gate.app_refusal())
                if route.role == "broker":
                    refusal = (banned_read_refusal(broker_id, method, route.pattern, getattr(self, "_ops_session", False))
                               or broker_write_refusal(broker_id, method, route.pattern))
                    if refusal:
                        return self._json(*refusal)
                    consent_stop = consent_refusal(broker_id, method, route.pattern, getattr(self, "_ops_session", False))
                    if consent_stop:
                        return self._json(*consent_stop)
                    if method == "GET" and str(route.pattern).startswith("/api/"):
                        # READMETER 06/12: count the read; over the (default OFF) soft limit it is slowed, never refused
                        ops = getattr(self, "_ops_session", False)
                        n_reads = read_meter.note_read(broker_id)
                        read_meter.apply_soft_limit(broker_id, n_reads,
                                                    exempt=bool(ops or config.is_admin(broker_id) or db.is_unlimited(broker_id)))
                # A successful idempotent delete has removed its owned row,
                # so replay lookup must precede the normal ownership gate.
                # The key is broker-scoped and the stored route/body digest
                # still has to match before any response can be replayed.
                if route.idempotent:
                    key = self.headers.get("Idempotency-Key", "")
                    if key:
                        digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                        with closing(db.connect()) as conn:
                            row = conn.execute("SELECT route, body_hash, status_code, response FROM write_keys WHERE broker_id = ? AND key = ?", (broker_id, key)).fetchone()
                        if row and row["route"] == route.pattern and row["body_hash"] == digest and row["status_code"] is not None:
                            return self._json(row["status_code"], json.loads(row["response"]),
                                              {"Idempotent-Replay": "true"})
                if not _ownership_ok(route, broker_id, params, body):
                    return self._json(404, {"error": "not_found"})
            claimed_key = False
            if route.idempotent:
                key = self.headers.get("Idempotency-Key", "")
                if not key:
                    return self._json(400, {"error": "idempotency_key_required"})
                digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                # INSERT OR IGNORE is the claim: never SELECT then INSERT,
                # since simultaneous requests would turn that race into 500.
                while True:
                    now = time.time()
                    with closing(db.connect()) as conn:
                        conn.execute("DELETE FROM write_keys WHERE created_at < ?", (now - 86400,))
                        cur = conn.execute(
                            "INSERT OR IGNORE INTO write_keys (broker_id,key,route,body_hash,created_at) VALUES (?,?,?,?,?)",
                            (broker_id, key, route.pattern, digest, now))
                        conn.commit()
                        if cur.rowcount:
                            claimed_key = True
                            break
                        row = conn.execute("SELECT route, body_hash, status_code, response, created_at FROM write_keys WHERE broker_id = ? AND key = ?", (broker_id, key)).fetchone()
                        if row["route"] != route.pattern or row["body_hash"] != digest:
                            return self._json(422, {"error": "key_reused"})
                        if row["status_code"] is not None:
                            return self._json(row["status_code"], json.loads(row["response"]),
                                              {"Idempotent-Replay": "true"})
                        if row["created_at"] >= now - 120:
                            return self._json(409, {"error": "in_progress"})
                        # A crashed request left this claim behind. Delete only
                        # that stale, still-unfinished row, then race to claim.
                        conn.execute("DELETE FROM write_keys WHERE broker_id = ? AND key = ? AND status_code IS NULL AND created_at < ?", (broker_id, key, now - 120))
                        conn.commit()
            try:
                data, code = route.fn(Req(broker_id, params, query, body,
                                          self._client_ip(), self._auth_user,
                                          self.headers.get("Accept-Language"),
                                          self.headers.get("User-Agent"), self.headers.get("Referer"),
                                          self.headers.get("X-Telegram-Init-Data")))
                if method == "GET" and route.pattern == "/api/profile" and isinstance(data, dict):
                    data = dict(data, ops_session=bool(self._ops_session))
            except Exception:
                if claimed_key:
                    with closing(db.connect()) as conn:
                        conn.execute("DELETE FROM write_keys WHERE broker_id = ? AND key = ? AND status_code IS NULL", (broker_id, key))
                        conn.commit()
                raise
            if code >= 400 and ai_budget.muted_hit():
                # SECFIX15b M4: the AI refused a muted/banned broker (any route, GET included): say so plainly.
                data, code = dict(ACCOUNT_BLOCKED), 403
            if claimed_key and code >= 400:
                with closing(db.connect()) as conn:
                    conn.execute("DELETE FROM write_keys WHERE broker_id = ? AND key = ? AND status_code IS NULL", (broker_id, key))
                    conn.commit()
            elif claimed_key:
                with closing(db.connect()) as conn:
                    conn.execute("UPDATE write_keys SET status_code = ?, response = ? WHERE broker_id = ? AND key = ?", (code, json.dumps(data, ensure_ascii=False), broker_id, key))
                    conn.commit()
            if route.html:
                return self._send(code, data, "text/html; charset=utf-8")
            return self._json(code, data)

        if path.startswith("/api/"):
            # unknown API path: auth first, as before (401 beats 404)
            if not self._auth(query):
                return self._unauthorized()
        return self._json(404, {"error": "not_found"})

    def _broker_page(self, rest, raw_query, query):
        """BROKER-KHO: GET /m/<name> and /m/<name>/<listing>. The page or detail, a 301 to the new name, or the shared 404."""
        status, body, headers = bpage.page_for(rest, raw_query, query, self._client_ip(), self.headers.get("User-Agent"),
                                            self.headers.get("Referer"))
        return self._send(status, body, "text/html; charset=utf-8", headers)

    def _legacy_v1_redirect(self, query):
        """Keep already-sent v1 Mini App URLs usable after v1 removal."""
        ui = "/" + config.WEBAPP_UI  # /v2 or /v3
        view = query.get("view")
        ident = query.get("id") or query.get("request_id")
        if view == "listing" and query.get("tab") == "post" and ident:
            target = ui + "/listings/" + quote(ident, safe=":") + "/post"
        elif view == "listing" and ident:
            target = ui + "/listings/" + quote(ident, safe=":")
        elif view in ("propose", "xbroker") and ident:
            target = ui + "/xbroker/" + quote(ident, safe=":")
        elif view == "xbroker":
            target = ui + "/xbroker"
        elif view == "shares":
            target = ui + "/shares"
        elif view == "batch":
            target = ui + "/listings"
        elif view == "intake":
            target = ui + "/listings/new"
        else:
            target = ui + "/"
        rest = [(k, v) for k, v in query.items() if k != "view"]
        if rest:
            target += "?" + urlencode(rest)
        return self._send(302, b"", "text/plain; charset=utf-8", {"Location": target})

    # -- static -------------------------------------------------------
    @staticmethod
    def _resolve(name):
        """(full_path, inside_static). Resolve AFTER joining: normpath on the
        bare name kept a leading "..", and the joined "static/../.." string
        still passed the prefix check, serving token.txt and broker_bot.db."""
        full = os.path.realpath(os.path.join(STATIC_DIR, name.lstrip("/\\")))
        try:
            inside = os.path.commonpath([full, STATIC_DIR]) == STATIC_DIR
        except ValueError:  # another drive, e.g. "C:/..."
            inside = False
        if inside and full.endswith(".js") and os.environ.get("WEBAPP_MIN", "1") != "0":
            # MINIFY 06/12: serve the build-time minified copy (tools/build/build_static.mjs) when it exists;
            # the readable source stays in webapp/static. Same relative path, so the join/realpath check above held.
            mini = os.path.join(STATIC_MIN_DIR, os.path.relpath(full, STATIC_DIR))
            if os.path.isfile(mini):
                return mini, True
        return full, inside

    def _v2(self, rest):
        full, inside = self._resolve("v2/" + rest.lstrip("/"))
        if not inside:
            return self._json(404, {"error": "not_found"})
        if os.path.isfile(full) and os.path.basename(full) != "index.html":
            return self._static("v2/" + rest.lstrip("/"))
        index, inside = self._resolve("v2/index.html")
        if not inside or not os.path.isfile(index):
            return self._json(404, {"error": "not_found"})
        with open(index, "r", encoding="utf-8") as f:
            page = f.read()

        import re

        def version(match):
            url = match.group("url")
            asset, asset_inside = self._resolve(url[len("/static/"):])
            if not asset_inside or not os.path.isfile(asset):
                return match.group(0)
            return match.group("prefix") + url + "?v=" + self._file_version(asset)[:12] + match.group("quote")

        page = re.sub(
            r'(?P<prefix>\b(?:src|href)=["\'])(?P<url>/static/(?:v2|shared)/[^"\'?]+)(?P<quote>["\'])',
            version, page)
        page = page.replace("</head>", v2_city_meta() + v2_bot_meta() + "</head>", 1)
        return self._send(200, page.encode("utf-8"), MIME[".html"],
                          {"Cache-Control": "no-cache"})

    def _v3(self, rest):
        full, inside = self._resolve("v3/" + rest.lstrip("/"))
        if not inside:
            return self._json(404, {"error": "not_found"})
        if os.path.isfile(full) and os.path.basename(full) != "index.html":
            return self._static("v3/" + rest.lstrip("/"))
        index, inside = self._resolve("v3/index.html")
        if not inside or not os.path.isfile(index):
            return self._json(404, {"error": "not_found"})
        with open(index, "r", encoding="utf-8") as f:
            page = f.read()

        import re

        def version(match):
            url = match.group("url")
            asset, asset_inside = self._resolve(url[len("/static/"):])
            if not asset_inside or not os.path.isfile(asset):
                return match.group(0)
            return match.group("prefix") + url + "?v=" + self._file_version(asset)[:12] + match.group("quote")

        # RENTSPEED 09/12: phong khong them ?v= (preload phai trung url trong @font-face; phong co Cache-Control dai rieng)
        page = re.sub(
            r'(?P<prefix>\b(?:src|href)=["\'])(?P<url>/static/(?:v[23]|shared)/(?!fonts/)[^"\'?]+)(?P<quote>["\'])',
            version, page)
        page = page.replace("</head>", v2_city_meta() + v2_bot_meta() + self._v3_lazy_meta() + "</head>", 1)
        return self._send(200, page.encode("utf-8"), MIME[".html"],
                          {"Cache-Control": "no-cache"})

    # RENTMAP-FIX2 09/12: scripts a page loads on demand (not in index.html) get the same ?v=<digest> as the rest.
    # Without it Cloudflare hands the iPhone the file with max-age=14400, so a fix (gestureHandling) waits up to 4 hours.
    # LAZYMARKET 11/12: ban tin thi truong chi tai khi mo /market (pages-hub.js doc meta tn-lazy-*).
    V3_LAZY_SCRIPTS = ("v3/gmap-near.js", "v3/market3.css", "v3/market-copy.js", "v3/pages-market.js")

    def _v3_lazy_meta(self):
        out = []
        for rel in self.V3_LAZY_SCRIPTS:
            asset, inside = self._resolve(rel)
            if not inside or not os.path.isfile(asset):
                continue
            name = os.path.splitext(os.path.basename(rel))[0]
            out.append('<meta name="tn-lazy-%s" content="/static/%s?v=%s">' % (name, rel, self._file_version(asset)[:12]))
        return "".join(out)

    @staticmethod
    def _file_version(full):
        """Return a content digest, reading again only after mtime changes."""
        cache = getattr(Handler._file_version, "_cache", None)
        if cache is None:
            cache = {}
            Handler._file_version._cache = cache
        mtime = os.stat(full).st_mtime_ns
        cached = cache.get(full)
        if cached and cached[0] == mtime:
            return cached[1]
        with open(full, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        cache[full] = (mtime, digest)
        return digest

    def _static(self, name):
        full, inside = self._resolve(name)
        if not inside or not os.path.isfile(full):
            return self._json(404, {"error": "not_found"})
        ext = os.path.splitext(full)[1].lower()
        headers = None
        if name.replace("\\", "/").startswith("v2/fonts/") and ext == ".woff2":
            headers = {"Cache-Control": FONT_CACHE_CONTROL}
        elif ext in (".js", ".css"):
            versioned = any(key == "v" for key, _ in
                            parse_qsl(urlparse(self.path).query,
                                      keep_blank_values=True))
            if versioned:
                headers = {"Cache-Control": "public, max-age=31536000, immutable"}
            else:
                etag = '"' + self._file_version(full) + '"'
                headers = {"Cache-Control": "no-cache", "ETag": etag}
                if self.headers.get("If-None-Match") == etag:
                    return self._send(304, b"", MIME.get(ext, "application/octet-stream"), headers)
        elif ext == ".html":
            headers = {"Cache-Control": "no-cache"}
        with open(full, "rb") as f:
            data = f.read()
        if ext in (".js", ".css", ".html") and len(data) > 1024 and                 "gzip" in self.headers.get("Accept-Encoding", "").lower():
            data = _gzip_cached(full, data)
            headers = dict(headers or {})
            headers["Content-Encoding"] = "gzip"
            headers["Vary"] = "Accept-Encoding"
        return self._send(200, data, MIME.get(ext, "application/octet-stream"), headers)

    def _media(self, name):
        """Serve a generated local photo without allowing path traversal."""
        if name.startswith("og/"):      # OGIMG 07/12: the drawn link-preview card of a /s/ page
            from webapp import og_image
            full = og_image.serve_path(name)
            if not full:
                return self._json(404, {"error": "not_found"})
            with open(full, "rb") as f:
                return self._send(200, f.read(), "image/jpeg", {"Cache-Control": "public, max-age=604800"})
        source_name = (name[:-len(".thumb.jpg")]
                       if name.endswith(".thumb.jpg") else name)
        if not photos.is_safe_local_photo_name(source_name):
            return self._json(404, {"error": "not_found"})
        folder = os.path.realpath(photos.get_photo_dir())
        full = os.path.realpath(os.path.join(folder, name))
        if os.path.dirname(full) != folder or not os.path.isfile(full):
            return self._json(404, {"error": "not_found"})
        ext = os.path.splitext(name)[1].lower()
        with open(full, "rb") as f:
            return self._send(
                200, f.read(), MIME.get(ext, "application/octet-stream"),
                {"Cache-Control": "public, max-age=604800"})

    # -- access log: path only. The query string can carry initData.
    def log_request(self, code="-", size="-"):
        logging.getLogger("webapp.access").info(
            "%s %s %s %dms", self.command, urlparse(self.path).path, code,
            round((time.perf_counter() - getattr(self, "_t0", time.perf_counter())) * 1000))
        path = urlparse(self.path).path
        if str(code) in ("401", "403") and path.startswith("/api/"):
            self._log_security(code, path)

    def _log_security(self, code, path):
        """OPSACT S10/S11: a 401/403 on the API, with the caller's id and the visitor IP with its last group masked
        (the full IP is never written). Path only, like the access log: the query string can carry initData."""
        try:
            user = getattr(self, "_auth_user", None)
            tg = user.get("id") if isinstance(user, dict) else None
            ip = str(self._client_ip())
            if ":" in ip:
                groups = [g for g in ip.split(":") if g][:2]
                masked = ":".join(groups) + "::x" if groups else "?"
            else:
                parts = ip.split(".")
                masked = ".".join(parts[:3]) + ".x" if len(parts) == 4 else "?"
            logging.getLogger("webapp.security").warning(
                "sec %s ip=%s tg=%s %s", code, masked, tg if tg else "-", path)
        except Exception:
            pass

    def log_message(self, fmt, *args):
        logging.getLogger("webapp.access").warning(
            "%s - %s", self.address_string(), fmt % args)


_GZ_CACHE = {}


def _gzip_cached(path, data):
    """Nen gzip tep tinh; nho theo (duong dan, mtime, kich thuoc) de khong nen lai moi request."""
    import gzip
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)
    except OSError:
        return gzip.compress(data, 6)
    hit = _GZ_CACHE.get(path)
    if hit and hit[0] == key:
        return hit[1]
    out = gzip.compress(data, 6)
    _GZ_CACHE[path] = (key, out)
    return out


class Server(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets a second process bind the same port, which
    # is how two webapp copies ended up sharing 8080. Without it the second
    # copy fails to bind, so only one instance can run.
    allow_reuse_address = os.name != "nt"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # SECFIX15b M11: limits and photo cache live with the server (one per process in production)
        self.renter_api_rate = SlidingWindow(RENTER_API_PER_MINUTE, 60)
        self.tgphoto_slots = _threading.BoundedSemaphore(4)
        self.tgphoto_cache = _PhotoCache()
        self._fee_bill_locks = {}
        self._fee_bill_locks_guard = _threading.Lock()

    def fee_bill_lock(self, deal_id):
        with self._fee_bill_locks_guard:
            return self._fee_bill_locks.setdefault(deal_id, _threading.Lock())

    def handle_error(self, request, client_address):
        # socketserver would print to sys.stderr (None under pythonw)
        log.exception("request from %s failed outside the handler",
                      client_address[0])


# OPENFAST 14/12: the first app open after a (re)start paid for loading the address catalogs (building list with
# ~1,070 compiled name patterns, streets/wards JSON) and the lazily imported modules of the hub routes. Measured on a
# copy of the staging DB (Windows): first GET /api/today 386-529 ms vs 35-78 ms once warm; on staging 1,017 ms (first
# /api requests since the 13:42 restart). These are process-wide read-only caches filled by the same loaders a
# request calls, so loading them at start changes no answer, only when the cost is paid.
WARM_MODULES = ("db.consent", "db.fresh_ui", "db.funnel", "db.ops_act", "db.pending_asks", "db.terms_sync",
                "db.today_all", "intake.pending_ask")


def _warm_loaders():
    from geo import buildings, locations
    return (locations._load, buildings.load_catalog)


def warm_caches():
    """Fill the start-up caches of the broker home screen. Never raises; returns the time taken in ms."""
    import importlib
    t0 = time.perf_counter()
    for name in WARM_MODULES:
        try:
            importlib.import_module(name)
        except Exception:
            log.warning("warm-up: import %s failed", name, exc_info=True)
    try:
        loaders = _warm_loaders()
    except Exception:
        log.warning("warm-up: catalogs not importable", exc_info=True)
        loaders = ()
    for load in loaders:
        try:
            load()
        except Exception:
            log.warning("warm-up: %s failed", getattr(load, "__qualname__", load), exc_info=True)
    ms = int((time.perf_counter() - t0) * 1000)
    log.info("warm-up done in %d ms", ms)
    return ms


def start_warm_up():
    """Background thread: the port is already bound, so a request never waits on the warm-up to be accepted."""
    t = _threading.Thread(target=warm_caches, name="warm-up", daemon=True)
    t.start()
    return t


def main():
    if not BOT_TOKEN and not DEV_MODE:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN (or WEBAPP_DEV=1 for local "
                         "demo) — without it no Telegram login can validate.")
    srv = Server((HOST, PORT), Handler)
    log.info("TrueNest webapp on http://localhost:%s%s", PORT,
             "  (dev: demo mode on)" if DEV_MODE else "")
    start_warm_up()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        _logsetup.log_system_exit("webapp", e)
        raise
