"""H7 07/12/2026 (Khanh): the broker's own funnel — link opens, contact taps, viewing requests, «xem nhiều, chưa ai đặt lịch».

Spec: review-06-12/h7-pheu-mg-dac-ta-07-12.md (sections 2, 3, 4, 8).

Storage (counts only, created idempotently on first use):
- funnel_opens: one row per (Vietnam day, link token, listing, source 's'|'m') with a counter and the time of the last
  counted open. No IP, no User-Agent, no visitor identity.
- funnel_recent: the 30-minute "same visitor, same link" guard. It keeps sha256(visitor key) for at most 30 minutes;
  the server's visitor key is itself sha256(daily salt | ip | user agent) with a salt that changes every Vietnam day
  (like db/kho_metrics.py), so nothing kept can be turned back into an IP or a browser.
- funnel_salts: the salt of the current Vietnam day (older days are deleted).
- funnel_seen: one row each time a broker opens the Dashboard or taps «Xem phễu» in the morning brief (gate count).

Contact taps come from share_contact_clicks (db/broker_contacts.py), bookings from share_bookings, the broker's own
viewings from viewings. Client rows (Khanh 8.1) only for a link that names a client of the link's own broker who did not
come from TrueNest (clients.source != 'renter_bot'); every other open/tap only adds to the totals.
"""
import datetime as dt
import hashlib
import json
import logging
import secrets
import sqlite3
import time
from contextlib import closing

from .core import connect

log = logging.getLogger(__name__)

DAY = 86400.0
REPEAT_WINDOW = 30 * 60          # same visitor + same link inside 30 minutes = one open (spec 2.1)
HOT_MIN_OPENS = 5                # «xem nhiều»: >= 5 opens in 7 days (Khanh 8.2)
HOT_DAYS = 7
PRICE_OVER_PCT = 10              # hint «Giá cao hơn thị trường» from +10 % (spec 2.3)
PRICE_MIN_COMPARABLES = 5
FEW_PHOTOS = 5                   # hint «Mới có N ảnh» under 5 photos
LIVE_STATUSES = ("submitted", "uncertain", "active")
CHANNELS = ("phone", "zalo", "whatsapp", "telegram")
SOURCES = ("s", "m")
SEEN_WHERE = ("dashboard", "brief")
KEEP_DAYS = 400                  # LISTINGREPORT Q8 (Khanh 11/12): every table added for the report keeps 400 days, then is deleted
PREVIEW_KINDS = ("s", "m")
_SRC_SET = frozenset(("zalo", "facebook", "telegram", "whatsapp", "google", "m", "direct", "truenest", "unknown"))   # = kho_metrics.VISIT_SOURCES
LIST_LIMIT = 3


def _now(now):
    return time.time() if now is None else float(now)


def vn_day(ts):
    """'YYYY-MM-DD' of the Vietnam day holding ts (UTC+7, no daylight saving; the host clock does not matter)."""
    return (dt.datetime(1970, 1, 1) + dt.timedelta(seconds=float(ts) + 7 * 3600)).strftime("%Y-%m-%d")


# LISTINGREPORT PERF: every table/index migrate() makes. A page request must not re-run ~20 CREATE ... IF NOT EXISTS, so migrate()
# first asks THIS connection's database (one sqlite_master query, ~10 us) whether all of them exist. It is keyed on the database
# the connection really points at, not on a path, so a test that deletes and recreates the same file still gets its tables.
#
# LISTINGREPORT PERF2: the list is DERIVED from _migrate_full itself (run once at import on a throwaway in-memory database), so it
# can never drift from the code that creates the tables and indexes (a hand-kept list once missed two L3 indexes).
def _derive_schema_names():
    probe = sqlite3.connect(":memory:")
    try:
        _migrate_full(probe)
        rows = probe.execute("SELECT name FROM sqlite_master WHERE type IN ('table','index') AND name NOT LIKE 'sqlite_%' "
                             "ORDER BY rowid").fetchall()
    finally:
        probe.close()
    return tuple(r[0] for r in rows)


def _schema_complete(conn):
    marks = ",".join("?" * len(_SCHEMA_NAMES))
    row = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name IN (%s)" % marks, _SCHEMA_NAMES).fetchone()
    return row[0] == len(_SCHEMA_NAMES)


def migrate(conn):
    if _schema_complete(conn):
        return
    _migrate_full(conn)


def _migrate_full(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS funnel_opens (
        day TEXT NOT NULL, token TEXT NOT NULL, broker_id INTEGER NOT NULL, listing_id TEXT NOT NULL DEFAULT '',
        source TEXT NOT NULL CHECK (source IN ('s','m')), opens INTEGER NOT NULL DEFAULT 0, last_at REAL NOT NULL,
        PRIMARY KEY (day, token, listing_id, source))""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_funnel_opens_broker ON funnel_opens(broker_id, day)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_funnel_opens_listing ON funnel_opens(broker_id, listing_id, day)")   # LISTINGREPORT L3
    conn.execute("""CREATE TABLE IF NOT EXISTS funnel_recent (
        token TEXT NOT NULL, visitor TEXT NOT NULL, at REAL NOT NULL, PRIMARY KEY (token, visitor))""")
    conn.execute("CREATE TABLE IF NOT EXISTS funnel_salts (day TEXT PRIMARY KEY, salt TEXT NOT NULL)")
    conn.execute("""CREATE TABLE IF NOT EXISTS funnel_seen (
        id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL,
        place TEXT NOT NULL CHECK (place IN ('dashboard','brief')), day TEXT NOT NULL, at REAL NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_funnel_seen_broker ON funnel_seen(broker_id, at)")
    # LISTINGREPORT L1 11/12: per-home opens inside a several-home link, source of each counted open, link-preview bots.
    conn.execute("""CREATE TABLE IF NOT EXISTS funnel_listing_opens (
        day TEXT NOT NULL, token TEXT NOT NULL, broker_id INTEGER NOT NULL, listing_id TEXT NOT NULL,
        opens INTEGER NOT NULL DEFAULT 0, last_at REAL NOT NULL, PRIMARY KEY (day, token, listing_id))""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_funnel_listing_opens_broker ON funnel_listing_opens(broker_id, listing_id, day)")
    conn.execute("""CREATE TABLE IF NOT EXISTS funnel_open_src (
        day TEXT NOT NULL, token TEXT NOT NULL, listing_id TEXT NOT NULL DEFAULT '', src TEXT NOT NULL,
        opens INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, token, listing_id, src))""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_funnel_open_src_listing ON funnel_open_src(listing_id, day)")   # LISTINGREPORT L3
    conn.execute("""CREATE TABLE IF NOT EXISTS link_previews (
        day TEXT NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('s','m')), token TEXT NOT NULL, src TEXT NOT NULL,
        n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, kind, token, src))""")
    # LISTINGREPORT L2 11/12: the broker's public page /m/<name> (opens, behaviour, cards seen, visitors by a random code).
    conn.execute("""CREATE TABLE IF NOT EXISTS mpage_opens (
        day TEXT NOT NULL, broker_id INTEGER NOT NULL, src TEXT NOT NULL, opens INTEGER NOT NULL DEFAULT 0,
        last_at REAL NOT NULL, PRIMARY KEY (day, broker_id, src))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS mpage_events (
        day TEXT NOT NULL, broker_id INTEGER NOT NULL,
        kind TEXT NOT NULL CHECK (kind IN ('map','filter','compare','save','share')),
        n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, broker_id, kind))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS mpage_impressions (
        day TEXT NOT NULL, broker_id INTEGER NOT NULL, listing_id TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, broker_id, listing_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS mpage_visitors (
        day TEXT NOT NULL, broker_id INTEGER NOT NULL, vkey TEXT NOT NULL, PRIMARY KEY (day, broker_id, vkey))""")
    conn.execute("CREATE TABLE IF NOT EXISTS mpage_vsalt (broker_id INTEGER PRIMARY KEY, salt TEXT NOT NULL)")


_SCHEMA_NAMES = _derive_schema_names()


def _ensure_clicks(conn):
    from . import broker_contacts
    broker_contacts._ensure_clicks(conn)


# ---- write ---------------------------------------------------------------------------------------------------------

def visitor_key(ip, user_agent, now=None, path=None):
    """sha256(daily salt | ip | user agent)[:16]; the salt changes every Vietnam day and old salts are deleted."""
    day = vn_day(_now(now))
    with closing(connect(path)) as conn:
        migrate(conn)
        row = conn.execute("SELECT salt FROM funnel_salts WHERE day=?", (day,)).fetchone()
        if row:
            salt = row[0]
        else:
            conn.execute("INSERT OR IGNORE INTO funnel_salts(day, salt) VALUES (?,?)", (day, secrets.token_hex(16)))
            conn.execute("DELETE FROM funnel_salts WHERE day<>?", (day,))
            prune_report_tables(conn, day)       # once a day, when the day's salt is made
            conn.commit()
            salt = conn.execute("SELECT salt FROM funnel_salts WHERE day=?", (day,)).fetchone()[0]
    return hashlib.sha256(("%s|%s|%s" % (salt, ip or "", user_agent or "")).encode("utf-8")).hexdigest()[:16]


def _day_shift(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def prune_report_tables(conn, today):
    """LISTINGREPORT Q8: delete rows older than KEEP_DAYS from the tables added for the report (caller commits)."""
    cut = _day_shift(today, -KEEP_DAYS)
    for table in ("funnel_listing_opens", "funnel_open_src", "link_previews", "mpage_opens", "mpage_events",
                  "mpage_impressions", "mpage_visitors"):
        conn.execute("DELETE FROM %s WHERE day < ?" % table, (cut,))


def _write_src(conn, day, token, listing_id, src):
    conn.execute("INSERT INTO funnel_open_src(day, token, listing_id, src, opens) VALUES (?,?,?,?,1)"
                 " ON CONFLICT(day, token, listing_id, src) DO UPDATE SET opens = opens + 1",
                 (day, token, listing_id, src if src in _SRC_SET else "unknown"))


def _same_visitor_recently(conn, key, visitor_key, now):
    """True when this visitor already counted `key` in the last 30 minutes; else records the visit (caller commits)."""
    who = hashlib.sha256(("%s|%s" % (key, visitor_key)).encode("utf-8")).hexdigest()[:24]
    conn.execute("DELETE FROM funnel_recent WHERE at < ?", (now - REPEAT_WINDOW,))
    row = conn.execute("SELECT at FROM funnel_recent WHERE token=? AND visitor=?", (key, who)).fetchone()
    if row and now - float(row[0]) < REPEAT_WINDOW:
        return True
    conn.execute("INSERT OR REPLACE INTO funnel_recent(token, visitor, at) VALUES (?,?,?)", (key, who, now))
    return False


def record_preview(kind, token, src, now=None, path=None):
    """A link-preview bot (Facebook, Telegram, WhatsApp, Zalo) fetched the link: one «lượt dán», not an open."""
    if kind not in PREVIEW_KINDS or not token or src not in _SRC_SET or src == "unknown":
        return False
    now = _now(now)
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            conn.execute("INSERT INTO link_previews(day, kind, token, src, n) VALUES (?,?,?,?,1)"
                         " ON CONFLICT(day, kind, token, src) DO UPDATE SET n = n + 1",
                         (vn_day(now), kind, str(token)[:120], src))
            conn.commit()
        return True
    except Exception:
        log.exception("funnel.record_preview failed")
        return False


def attribute_src(token, src, kind="s", path=None):
    """An 'unknown' open of a link whose previews all came from ONE app is that app's; two apps or none stay 'unknown'."""
    if src != "unknown" or not token:
        return src
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            apps = [r[0] for r in conn.execute("SELECT DISTINCT src FROM link_previews WHERE kind=? AND token=?",
                                               (kind, str(token)[:120])).fetchall()]
        return apps[0] if len(apps) == 1 else "unknown"
    except Exception:
        log.exception("funnel.attribute_src failed")
        return src


def record_listing_open(token, broker_id, listing_id, visitor_key=None, src="unknown", now=None, path=None):
    """One open of ONE home inside a several-home link (the visitor opened that home's screen). Its own table, never
    funnel_opens, so the Dashboard's «khách xem căn» keeps its meaning. Same visitor + same home inside 30 minutes = one.
    True when counted; never raises."""
    if not token or broker_id is None or not listing_id:
        return False
    now = _now(now)
    token = str(token)[:120]
    listing_id = str(listing_id)[:80]
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            if visitor_key and _same_visitor_recently(conn, token + "#" + listing_id, visitor_key, now):
                conn.commit()
                return False
            day = vn_day(now)
            conn.execute(
                "INSERT INTO funnel_listing_opens(day, token, broker_id, listing_id, opens, last_at) VALUES (?,?,?,?,1,?)"
                " ON CONFLICT(day, token, listing_id) DO UPDATE SET opens = opens + 1,"
                " last_at = MAX(last_at, excluded.last_at)", (day, token, int(broker_id), listing_id, now))
            _write_src(conn, day, token, listing_id, src)
            conn.commit()
        return True
    except Exception:
        log.exception("funnel.record_listing_open failed")
        return False


def record_open(token, broker_id, listing_id=None, source="s", visitor_key=None, now=None, path=None, src="unknown"):
    """Count one open of a link (/s/<token>) or of a home on the broker's page (/m/, source 'm').

    True when counted; False when the same visitor opened the same link less than 30 minutes ago, or on a bad
    argument / failed write (logged, never raised: a counter never breaks a page)."""
    if not token or broker_id is None or source not in SOURCES:
        return False
    now = _now(now)
    token = str(token)[:120]
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            if visitor_key:
                who = hashlib.sha256(("%s|%s" % (token, visitor_key)).encode("utf-8")).hexdigest()[:24]
                conn.execute("DELETE FROM funnel_recent WHERE at < ?", (now - REPEAT_WINDOW,))
                row = conn.execute("SELECT at FROM funnel_recent WHERE token=? AND visitor=?", (token, who)).fetchone()
                if row and now - float(row[0]) < REPEAT_WINDOW:
                    conn.commit()
                    return False
                conn.execute("INSERT OR REPLACE INTO funnel_recent(token, visitor, at) VALUES (?,?,?)", (token, who, now))
            conn.execute(
                "INSERT INTO funnel_opens(day, token, broker_id, listing_id, source, opens, last_at) VALUES (?,?,?,?,?,1,?)"
                " ON CONFLICT(day, token, listing_id, source) DO UPDATE SET opens = opens + 1,"
                " last_at = MAX(last_at, excluded.last_at)",
                (vn_day(now), token, int(broker_id), "" if listing_id is None else str(listing_id), source, now))
            _write_src(conn, vn_day(now), token, "" if listing_id is None else str(listing_id), src)
            conn.commit()
        return True
    except Exception:
        log.exception("funnel.record_open failed")
        return False


def log_seen(broker_id, where, now=None, path=None):
    """One look at the funnel: the Dashboard opened ('dashboard') or «Xem phễu» tapped in the brief ('brief')."""
    if where not in SEEN_WHERE or broker_id is None:
        return False
    now = _now(now)
    try:
        with closing(connect(path)) as conn:
            migrate(conn)
            conn.execute("INSERT INTO funnel_seen(broker_id, place, day, at) VALUES (?,?,?,?)",
                         (int(broker_id), where, vn_day(now), now))
            conn.commit()
        return True
    except Exception:
        log.exception("funnel.log_seen failed")
        return False


def seen_counts(broker_id, start_ts, end_ts, path=None):
    out = {w: 0 for w in SEEN_WHERE}
    with closing(connect(path)) as conn:
        migrate(conn)
        for row in conn.execute("SELECT place, COUNT(*) FROM funnel_seen WHERE broker_id=? AND at>=? AND at<?"
                                " GROUP BY place", (broker_id, start_ts, end_ts)).fetchall():
            out[row[0]] = int(row[1])
    return out


# ---- read ----------------------------------------------------------------------------------------------------------

def _day_span(start_ts, end_ts):
    """Vietnam days [first, last] covered by [start_ts, end_ts)."""
    end = float(end_ts)
    return vn_day(start_ts), vn_day(max(float(start_ts), end - 1))


def _photo_count(row):
    for key in ("photos", "photo_file_ids"):
        try:
            items = json.loads(row.get(key) or "[]")
        except (TypeError, ValueError):
            items = []
        if isinstance(items, list) and items:
            return len(items)
    return 0


def _parsed(row):
    try:
        parsed = json.loads(row.get("parsed") or "{}")
    except (TypeError, ValueError):
        parsed = {}
    return parsed if isinstance(parsed, dict) else {}


def listing_title(parsed):
    try:
        from . import listing_rules
        name = listing_rules.listing_display_name(parsed)
    except Exception:
        name = ""
    return str(name or parsed.get("building_name") or parsed.get("street") or "").strip()


def market_median(listing, path=None):
    """(median price, number of comparables) of the same district / bedrooms / type, or None when unknown.
    Looked up as a module global by hot_listings (tests replace it)."""
    try:
        from geo import market
        parsed = listing.get("parsed") if isinstance(listing.get("parsed"), dict) else _parsed(listing)
        got = market.get_market_insight(parsed, exclude_id=listing.get("id"), path=path)
    except Exception:
        log.exception("funnel.market_median failed")
        return None
    if not got or got.get("insufficient_data") or not got.get("median"):
        return None
    return float(got["median"]), int(got.get("count") or 0)


def _hint(row, parsed, path):
    try:
        price = int(float(parsed.get("price_vnd") or 0))
    except (TypeError, ValueError):
        price = 0
    got = market_median(dict(row, parsed=parsed), path=path) if price > 0 else None
    if got:
        median, n = got
        if n >= PRICE_MIN_COMPARABLES and median and price * 100 >= median * (100 + PRICE_OVER_PCT):
            return {"kind": "price", "pct": int(round((price - median) * 100.0 / median))}
    photos = _photo_count(row)
    if photos < FEW_PHOTOS:
        return {"kind": "photos", "count": photos}
    return {"kind": "send"}


def hot_listings(broker_id, now=None, limit=LIST_LIMIT, path=None):
    """«Xem nhiều, chưa ai đặt lịch»: live homes of the broker with >= 5 opens in the last 7 Vietnam days (today
    included) and, in the same days, no viewing request from /s/ /m/ and no viewing the broker logged naming them.
    Most opened first; each row carries one hint (price > photos > send)."""
    now = _now(now)
    first_day = vn_day(now - (HOT_DAYS - 1) * DAY)
    since = _day_start(first_day)
    with closing(connect(path)) as conn:
        migrate(conn)
        totals = {}
        for token, lid, n in conn.execute(
                "SELECT token, listing_id, SUM(opens) FROM funnel_opens WHERE broker_id=? AND day>=? AND day<=?"
                " GROUP BY token, listing_id", (broker_id, first_day, vn_day(now))).fetchall():
            if not lid:
                lid = _single_listing(conn, token, broker_id)   # a one-home link counts for its home (spec 2.2)
            if lid:
                totals[lid] = totals.get(lid, 0) + int(n or 0)
        counted = sorted(((lid, n) for lid, n in totals.items() if n >= HOT_MIN_OPENS), key=lambda x: (-x[1], x[0]))
        if not counted:
            return []
        booked = {r[0] for r in conn.execute(
            "SELECT DISTINCT listing_id FROM share_bookings WHERE broker_id=? AND created_at>=? AND listing_id IS NOT NULL",
            (broker_id, since)).fetchall()}
        for v in conn.execute("SELECT listing_id, listing_ids FROM viewings WHERE broker_id=? AND created_at>=?",
                              (broker_id, since)).fetchall():
            if v[0]:
                booked.add(str(v[0]))
            try:
                ids = json.loads(v[1] or "[]")
            except (TypeError, ValueError):
                ids = []
            if isinstance(ids, list):
                booked.update(str(i) for i in ids)
        out = []
        for lid, n in counted:
            if lid in booked:
                continue
            row = conn.execute("SELECT * FROM tg_listings WHERE id=? AND broker_id=?", (lid, broker_id)).fetchone()
            if not row or row["status"] not in LIVE_STATUSES:
                continue
            row = dict(row)
            parsed = _parsed(row)
            out.append({"listing_id": lid, "opens": int(n), "title": listing_title(parsed), "photo": _first_photo(row),
                        "row": row, "parsed": parsed})
            if len(out) >= max(0, int(limit)):
                break
    for item in out:
        item["hint"] = _hint(item.pop("row"), item.pop("parsed"), path)
    return out


def _single_listing(conn, token, broker_id):
    row = conn.execute("SELECT listing_ids FROM share_pages WHERE token=? AND broker_id=?", (token, broker_id)).fetchone()
    try:
        ids = json.loads(row[0] or "[]") if row else []
    except (TypeError, ValueError):
        ids = []
    return str(ids[0]) if isinstance(ids, list) and len(ids) == 1 else ""


def _first_photo(row):
    try:
        items = json.loads(row.get("photos") or "[]")
    except (TypeError, ValueError):
        items = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and item.get("web_url"):
            return str(item["web_url"])
    return ""


def _day_start(day):
    d = dt.date.fromisoformat(day)
    return (dt.datetime(d.year, d.month, d.day) - dt.datetime(1970, 1, 1)).total_seconds() - 7 * 3600


def _clients(conn, broker_id, first, last, start_ts, end_ts):
    rows = conn.execute(
        "SELECT c.id AS client_id, c.name AS name, SUM(o.opens) AS opens, MAX(o.last_at) AS last_open_at"
        " FROM funnel_opens o JOIN share_pages p ON p.token = o.token"
        " JOIN clients c ON c.id = p.client_id AND c.broker_id = p.broker_id"
        " WHERE o.broker_id=? AND p.broker_id=? AND o.source='s' AND o.day>=? AND o.day<=?"
        " AND COALESCE(c.source, '') <> 'renter_bot'"
        " GROUP BY c.id ORDER BY last_open_at DESC LIMIT ?",
        (broker_id, broker_id, first, last, LIST_LIMIT)).fetchall()
    out = []
    for r in rows:
        taps = conn.execute("SELECT COUNT(*) FROM share_contact_clicks k JOIN share_pages p ON p.token = k.token"
                            " WHERE k.broker_id=? AND p.client_id=? AND k.clicked_at>=? AND k.clicked_at<?",
                            (broker_id, r["client_id"], start_ts, end_ts)).fetchone()[0]
        out.append({"client_id": r["client_id"], "name": r["name"] or "", "opens": int(r["opens"] or 0),
                    "taps": int(taps or 0), "last_open_at": float(r["last_open_at"] or 0)})
    return out


def broker_funnel(broker_id, start_ts, end_ts, now=None, path=None, lists=True, hot=None):
    """The numbers of one range: opens (Vietnam days covered by the range), contact_taps + by_channel, bookings,
    hot_listings (<= 3, always the last 7 days) and clients (<= 3). lists=False leaves both lists empty (the
    previous-range block of the Dashboard); hot= reuses an already computed hot list."""
    now = _now(now)
    first, last = _day_span(start_ts, end_ts)
    with closing(connect(path)) as conn:
        migrate(conn)
        _ensure_clicks(conn)
        opens = conn.execute("SELECT COALESCE(SUM(opens), 0) FROM funnel_opens WHERE broker_id=? AND day>=? AND day<=?",
                             (broker_id, first, last)).fetchone()[0]
        by_channel = {ch: 0 for ch in CHANNELS}
        for row in conn.execute("SELECT channel, COUNT(*) FROM share_contact_clicks WHERE broker_id=? AND clicked_at>=?"
                                " AND clicked_at<? GROUP BY channel", (broker_id, start_ts, end_ts)).fetchall():
            if row[0] in by_channel:
                by_channel[row[0]] = int(row[1])
        bookings = conn.execute("SELECT COUNT(*) FROM share_bookings WHERE broker_id=? AND created_at>=? AND created_at<?",
                                (broker_id, start_ts, end_ts)).fetchone()[0]
        clients = _clients(conn, broker_id, first, last, start_ts, end_ts) if lists else []
    if not lists:
        hot_rows = []
    elif hot is not None:
        hot_rows = list(hot)
    else:
        hot_rows = hot_listings(broker_id, now=now, path=path)
    return {"opens": int(opens or 0), "contact_taps": sum(by_channel.values()), "by_channel": by_channel,
            "bookings": int(bookings or 0), "hot_listings": hot_rows, "clients": clients}


def dashboard_blocks(broker_id, day_start_ts, now=None, path=None):
    """(funnel, funnel_prev) for GET /api/today: {'today','7d','30d'} each, Vietnam days ending with today
    (same ranges as the Dashboard tiles); the previous block is the same-length range just before, totals only."""
    now = _now(now)
    end = float(day_start_ts) + DAY
    hot = hot_listings(broker_id, now=now, path=path)
    cur, prev = {}, {}
    for key, n in (("today", 1), ("7d", 7), ("30d", 30)):
        cur[key] = broker_funnel(broker_id, end - n * DAY, end, now=now, path=path, hot=hot)
        prev[key] = broker_funnel(broker_id, end - 2 * n * DAY, end - n * DAY, now=now, path=path, lists=False)
    return cur, prev
