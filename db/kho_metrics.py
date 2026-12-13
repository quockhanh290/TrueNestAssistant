"""KHOREVIEW2 L3 (21/11/2026): numbers of the public stock (kho). Spec .coord/khoreview/spec.md section 10 (R24).

The server writes the events itself (open /kho, list, detail, press contact). A visitor is sha256(daily salt | ip |
user agent)[:16]: no IP, no user agent, no cookie is stored; the salt changes every Vietnam day, so the same person
on two days is two visitors ("lượt khách theo ngày"). Crawlers and empty user agents are not counted.
report() builds the 7-step funnel and the splits for the admin page.
"""
import datetime as dt
import hashlib
import logging
import re
import secrets
import sqlite3
import time
from contextlib import closing
from urllib.parse import urlparse

from core import config
from db.core import connect

log = logging.getLogger(__name__)

DAY = 86400.0
KEEP_DAYS = 90
BOT_UA = re.compile(r"(?i)bot|crawl|spider|preview|facebookexternalhit|whatsapp")
KINDS = ("visit", "list", "detail", "contact")
SOURCE_LABELS = {"facebook": "Facebook", "zalo": "Zalo", "google": "Google", "direct": "Link trực tiếp", "other": "Khác"}
FUNNEL = (("view", "Xem danh mục"),   # KHOCAN2 06/12: «kho» -> «danh mục» (test đổi khi đó, nhãn này sót)
          ("detail", "Xem chi tiết căn"), ("contact", "Bấm liên hệ"),
          ("request", "Tạo yêu cầu"), ("accepted", "Môi giới nhận"), ("viewing", "Đặt lịch xem"),
          ("deal", "Chốt thuê"))
PRICE_BANDS = (("<7tr", None, 7_000_000), ("7–10tr", 7_000_000, 10_000_000), ("10–15tr", 10_000_000, 15_000_000),
               ("15–20tr", 15_000_000, 20_000_000), (">=20tr", 20_000_000, None))
NO_CONTACT_MIN = 30
_UTM = {"fb": "facebook", "facebook": "facebook", "zalo": "zalo", "google": "google"}
_FB = ("facebook.com", "fb.com", "fb.me")
_ZALO = ("zalo.me", "zaloapp.com")


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, visitor TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('visit','list','detail','contact')),
        entry_id TEXT, district TEXT, price_vnd INTEGER, source TEXT, created_at REAL NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_kho_events_day ON kho_events(day, kind)")
    conn.execute("CREATE TABLE IF NOT EXISTS kho_salts (day TEXT PRIMARY KEY, salt TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS kho_request_links (
        request_id TEXT PRIMARY KEY, entry_id TEXT NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('new','attach')), created_at REAL NOT NULL)""")


def _now(now):
    return time.time() if now is None else now


def vn_day(ts):
    return (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=ts + 7 * 3600)).strftime("%Y-%m-%d")


def _day_shift(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def is_crawler(user_agent):
    ua = str(user_agent or "").strip()
    return not ua or bool(BOT_UA.search(ua))


# ---- source of a visit --------------------------------------------------------------------------------------------

def _host(url):
    try:
        return (urlparse(str(url or "")).hostname or "").lower()
    except ValueError:
        return ""


def _host_in(host, names):
    return any(host == n or host.endswith("." + n) for n in names)


def classify_source(referer=None, query=None):
    """facebook | zalo | google | direct | other. utm_source wins over the referrer; our own host is ignored."""
    utm = str((query or {}).get("utm_source") or "").strip().lower()
    if utm:
        return _UTM.get(utm, "other")
    host = _host(referer)
    if not host or host == _host(getattr(config, "WEBAPP_URL", "")):
        return "direct"
    if _host_in(host, _FB):
        return "facebook"
    if _host_in(host, _ZALO):
        return "zalo"
    if re.search(r"(^|\.)google\.[a-z.]+$", host):
        return "google"
    return "other"


# LISTINGREPORT L1 (11/12/2026): where an open of /s/ or /m/ came from. Spec docs/spec/listingreport-2026-12-11.md 3.2.
# classify_source above stays as it is (the public /kho page reads it); this one adds Telegram / WhatsApp and the link's own origin.
VISIT_SOURCES = ("zalo", "facebook", "telegram", "whatsapp", "google", "m", "direct", "truenest", "unknown")
_ORIGIN_SRC = {"tg_send": "telegram", "inline": "telegram", "m_stock": "m", "m_ask": "m"}   # copy / guest / client: no hint
_SRC_CODE = {"tg": "telegram", "fb": "facebook", "zl": "zalo", "wa": "whatsapp", "direct": "direct"}   # ?src= on /m/ links
_UTM_VISIT = {"fb": "facebook", "facebook": "facebook", "zalo": "zalo", "google": "google", "tg": "telegram",
              "telegram": "telegram", "wa": "whatsapp", "whatsapp": "whatsapp"}
_IN_APP_FB = re.compile(r"FBAN|FBAV|FB_IAB|Instagram", re.I)
_IN_APP_ZALO = re.compile(r"zalo", re.I)
_TG = ("t.me", "telegram.org", "telegram.me")
_WA = ("wa.me", "whatsapp.com")


def preview_app(user_agent):
    """The app behind a link-preview bot (facebookexternalhit, TelegramBot, WhatsApp, Zalo's), else None."""
    ua = str(user_agent or "")
    if re.search(r"(?i)facebookexternalhit|facebot", ua):
        return "facebook"
    if re.search(r"(?i)telegrambot", ua):
        return "telegram"
    if re.search(r"(?i)whatsapp", ua):
        return "whatsapp"
    if re.search(r"(?i)zalo", ua):
        return "zalo"
    return None


def classify_visit(user_agent=None, referer=None, query=None, origin=None):
    """One of VISIT_SOURCES for a real visit (a preview bot is not a visit: see preview_app).

    Order of trust: the code put on the link when it was made (share_pages.origin, or ?src= on a /m/ link), then the
    in-app browser (UA) and the referrer, then utm_source; the broker-neutral rest is 'unknown'. 'direct' only when the
    visitor came from a TrueNest page or the link says src=direct (Khanh Q3 11/12); no trace at all is 'unknown'."""
    query = query or {}
    hint = _ORIGIN_SRC.get(str(origin or ""))
    if hint:
        return hint
    code = _SRC_CODE.get(str(query.get("src") or "").strip().lower())
    if code:
        return code
    ua = str(user_agent or "")
    host = _host(referer)
    if _IN_APP_FB.search(ua) or _host_in(host, _FB):
        return "facebook"
    if _IN_APP_ZALO.search(ua) or _host_in(host, _ZALO):
        return "zalo"
    utm = _UTM_VISIT.get(str(query.get("utm_source") or "").strip().lower())
    if utm:
        return utm
    if re.search(r"(^|\.)google\.[a-z.]+$", host):
        return "google"
    if _host_in(host, _TG):
        return "telegram"
    if _host_in(host, _WA):
        return "whatsapp"
    own = _host(getattr(config, "WEBAPP_URL", ""))
    if host and own and host == own:
        return "direct"
    return "unknown"


# ---- write --------------------------------------------------------------------------------------------------------

def _salt(conn, day):
    row = conn.execute("SELECT salt FROM kho_salts WHERE day=?", (day,)).fetchone()
    if row:
        return row[0]
    conn.execute("INSERT OR IGNORE INTO kho_salts(day, salt) VALUES (?,?)", (day, secrets.token_hex(16)))
    conn.execute("DELETE FROM kho_salts WHERE day<>?", (day,))
    conn.execute("DELETE FROM kho_events WHERE day<?", (_day_shift(day, -KEEP_DAYS),))
    return conn.execute("SELECT salt FROM kho_salts WHERE day=?", (day,)).fetchone()[0]


def record(kind, ip, user_agent, entry=None, referer=None, query=None, path=None, now=None):
    """Write one event; False when it is not counted (crawler, empty agent) or the write failed (logged, never raised)."""
    if kind not in KINDS or is_crawler(user_agent):
        return False
    now = _now(now)
    day = vn_day(now)
    entry = entry or {}
    try:
        price = int(entry["price_vnd"]) if entry.get("price_vnd") is not None else None
    except (TypeError, ValueError):
        price = None
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            salt = _salt(conn, day)
            visitor = hashlib.sha256(("%s|%s|%s" % (salt, ip or "", user_agent)).encode("utf-8")).hexdigest()[:16]
            source = classify_source(referer, query) if kind == "visit" else None
            conn.execute(
                "INSERT INTO kho_events(day, visitor, kind, entry_id, district, price_vnd, source, created_at)"
                " VALUES (?,?,?,?,?,?,?,?)",
                (day, visitor, kind, entry.get("id"), entry.get("district"), price, source, now))
            conn.commit()
        return True
    except Exception:
        log.exception("kho_metrics.record failed")
        return False


def link_request(request_id, entry_id, kind, path=None, now=None):
    """A renter request that came from a kho home (new from /start k_..., or a home attached to an open one)."""
    if kind not in ("new", "attach") or not request_id or not entry_id:
        return False
    try:
        from db import renter
        renter.migrate(path)                                  # renter_drafts.kho_entry (spec 10.4 a)
        with closing(connect(path)) as conn:
            migrate(conn)
            conn.execute("INSERT OR IGNORE INTO kho_request_links(request_id, entry_id, kind, created_at)"
                         " VALUES (?,?,?,?)", (str(request_id), str(entry_id), kind, _now(now)))
            conn.commit()
        return True
    except Exception:
        log.exception("kho_metrics.link_request failed")
        return False


# ---- read ---------------------------------------------------------------------------------------------------------

def _rate(part, whole):
    return round(part / whole * 100, 1) if whole else None


def _band(price):
    if price is None:
        return None
    for name, low, high in PRICE_BANDS:
        if (low is None or price >= low) and (high is None or price < high):
            return name
    return None


def _line(entry_id, district, price):
    from core.utils import fmt_price
    parts = []
    if price:
        parts.append(fmt_price(int(price)))
    if district:
        parts.append(district)
    return " · ".join(parts) or str(entry_id)


def _request_steps(conn, since_day):
    """(requests, accepted, viewing, deal) counts of the requests that came from the kho inside the window."""
    try:
        ids = [r[0] for r in conn.execute("SELECT request_id FROM kho_request_links WHERE created_at>=?",
                                          (_day_start(since_day),))]
    except sqlite3.OperationalError:
        return 0, 0, 0, 0
    if not ids:
        return 0, 0, 0, 0
    marks = ",".join("?" * len(ids))

    def count(sql):
        try:
            return conn.execute(sql % marks, ids).fetchone()[0]
        except sqlite3.OperationalError:
            return 0
    accepted = count("SELECT COUNT(DISTINCT request_id) FROM renter_contact_intents"
                     " WHERE contact_released_at IS NOT NULL AND request_id IN (%s)")
    viewing = count("SELECT COUNT(DISTINCT i.request_id) FROM renter_contact_intents i JOIN viewings v ON v.id=i.viewing_id"
                    " WHERE i.request_id IN (%s) AND COALESCE(v.status,'') NOT IN ('cancelled','canceled')")
    deal = count("SELECT COUNT(DISTINCT renter_request_id) FROM deals WHERE renter_request_id IN (%s)")
    return len(ids), accepted, viewing, deal


def _day_start(day):
    return (dt.datetime.fromisoformat(day) - dt.datetime(1970, 1, 1)).total_seconds() - 7 * 3600


def report(days, path=None, now=None):
    """The funnel and the splits (spec 10.5). days is 7 or 30 (the caller validates)."""
    now = _now(now)
    today = vn_day(now)
    first = _day_shift(today, -(int(days) - 1))
    with closing(connect(path)) as conn:
        migrate(conn)
        events = [dict(r) for r in conn.execute(
            "SELECT day, visitor, kind, entry_id, district, price_vnd, source, created_at FROM kho_events"
            " WHERE day>=? AND day<=? ORDER BY id", (first, today))]
        requests, accepted, viewing, deal = _request_steps(conn, first)
    pairs = {kind: set() for kind in KINDS}
    for e in events:
        pairs[e["kind"]].add((e["day"], e["visitor"]))
    view = pairs["visit"] | pairs["list"] | pairs["detail"]
    counts = [len(view), len(pairs["detail"]), len(pairs["contact"]), requests, accepted, viewing, deal]
    funnel = [{"key": key, "label_vi": label, "count": n,
               "rate_prev": _rate(n, counts[i - 1]) if i and counts[i - 1] else None}
              for i, ((key, label), n) in enumerate(zip(FUNNEL, counts))]
    daily_days = [_day_shift(today, -(13 - i)) for i in range(14)]
    seen = {d: set() for d in daily_days}
    for e in events:
        if e["day"] in seen:
            seen[e["day"]].add(e["visitor"])
    if days < 14:       # the daily line is always 14 days: read what the window did not load
        with closing(connect(path)) as conn:
            for day, visitor in conn.execute("SELECT DISTINCT day, visitor FROM kho_events WHERE day>=? AND day<?",
                                             (daily_days[0], first)):
                if day in seen:
                    seen[day].add(visitor)
    daily = [{"day": d, "visitors": len(seen[d])} for d in daily_days]
    return {"days": int(days), "funnel": funnel, "daily": daily,
            "by_entry": _by_entry(events), "by_district": _by_group(events, "district"),
            "by_price": _by_price(events), "by_source": _by_source(events, pairs["contact"])}


def _tally(events, key_of):
    """{key: {"detail": set(pairs), "contact": set(pairs)}} over detail and contact events."""
    out = {}
    for e in events:
        if e["kind"] not in ("detail", "contact"):
            continue
        key = key_of(e)
        if key is None:
            continue
        out.setdefault(key, {"detail": set(), "contact": set()})[e["kind"]].add((e["day"], e["visitor"]))
    return out


def _by_entry(events):
    tally = _tally(events, lambda e: e["entry_id"])
    last = {}
    for e in events:
        if e["entry_id"]:
            last[e["entry_id"]] = e
    rows = []
    for entry_id, t in tally.items():
        d, c = len(t["detail"]), len(t["contact"])
        rows.append({"entry_id": entry_id, "line": _line(entry_id, last[entry_id]["district"],
                                                          last[entry_id]["price_vnd"]),
                     "detail": d, "contact": c, "rate": _rate(c, d), "no_contact": d >= NO_CONTACT_MIN and c == 0})
    rows.sort(key=lambda r: (-r["detail"], r["entry_id"]))
    return rows


def _by_group(events, field):
    rows = [{"name": name, "detail": len(t["detail"]), "contact": len(t["contact"]),
             "rate": _rate(len(t["contact"]), len(t["detail"]))}
            for name, t in _tally(events, lambda e: e[field] or None).items()]
    rows.sort(key=lambda r: (-r["detail"], r["name"]))
    return rows


def _by_price(events):
    tally = _tally(events, lambda e: _band(e["price_vnd"]))
    rows = []
    for name, _, _ in PRICE_BANDS:
        t = tally.get(name, {"detail": set(), "contact": set()})
        rows.append({"band": name, "detail": len(t["detail"]), "contact": len(t["contact"]),
                     "rate": _rate(len(t["contact"]), len(t["detail"]))})
    return rows


def _by_source(events, contact_pairs):
    """A visitor-day belongs to the source of its first visit of the day (no visit: direct)."""
    source = {}
    for e in events:
        if e["kind"] == "visit":
            source.setdefault((e["day"], e["visitor"]), e["source"] or "direct")
    everyone = {(e["day"], e["visitor"]) for e in events}
    visitors, contacts = {}, {}
    for pair in everyone:
        name = source.get(pair, "direct")
        visitors[name] = visitors.get(name, 0) + 1
        if pair in contact_pairs:
            contacts[name] = contacts.get(name, 0) + 1
    rows = [{"source": name, "label_vi": SOURCE_LABELS.get(name, name), "visitors": n,
             "contact": contacts.get(name, 0), "rate": _rate(contacts.get(name, 0), n)}
            for name, n in visitors.items()]
    rows.sort(key=lambda r: (-r["visitors"], r["source"]))
    return rows
