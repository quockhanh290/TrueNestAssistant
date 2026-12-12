"""LISTINGREPORT L3 (11/12/2026): the read side of the per-home report and the personal-page report.

Spec docs/spec/listingreport-2026-12-11.md sections 2 (every number), 4 (fixed hint rules, no AI), 5 (tier lock), 6 (API) and
12 (Khanh's decisions). This module only READS the tables L1/L2 write (funnel_opens, funnel_listing_opens, funnel_open_src,
share_contact_clicks, mpage_opens, mpage_events, mpage_impressions, mpage_visitors) plus share_pages, clients, viewings,
share_bookings and deals. It returns numbers and codes (kind, count, source); the screen builds every sentence.

Rules that are easy to get wrong:
- Days are Vietnam days (UTC+7, db.funnel.vn_day); 7d = 7 days ending today inclusive; `all` = from the home's / page's creation.
- A client counts once; «Đã gửi» = clients the broker really sent a link with this home (not cancelled, not prepared-and-never-
  confirmed) united with clients.sent_listings; sent time = sent_at else share_pages.created_at (spec 2.1.a).
- A several-home link counts for the home the visitor opened (funnel_listing_opens), never for every home; its list screen counts
  for none. Opens from the renter bot (renter_page_events click_listing) are views with source «truenest» (Q10).
- Contacts are every tap (no dedupe, Q11); the broker's own taps / opens were never written (L1/L2), so nothing to subtract here.
- A free broker gets only the numbers the tier shows; the others are not computed at all (spec 5: not sent, not just hidden).
"""
import datetime as dt
import json
import logging
import time
from contextlib import closing
from fractions import Fraction

from . import funnel
from .core import connect

log = logging.getLogger(__name__)

DAY = 86400.0
RANGES = ("7d", "30d", "all")
DEFAULT_RANGE = "30d"
MIN_VIEWS = 10                  # a home needs >= 10 views for the source hints (T2, T3)
MIN_SRC_VIEWS = 5               # a source needs >= 5 views (page: >= 5 opens)
UNSEEN_DAYS = 3                 # T1: sent >= 3 days ago and still unopened
COLD_MAX_DAYS = 14              # «Chưa ai xem N ngày», N <= 14 (Khanh 11/12)
COLD_MIN_AGE = DAY              # a home posted < 1 day ago is not judged
TIPS_MAX = 3
FIXES_MAX = 3
TOP_LISTINGS = 5
DAILY_MAX = 400
CHANNELS = ("phone", "zalo", "telegram", "whatsapp")
EVENT_KINDS = ("map", "filter", "compare", "save", "share")
SORTS = ("views", "contacts", "cold")
NOT_A_TIP_SRC = ("unknown", "m")        # «Không rõ» and «Trang cá nhân» never name a source in a hint (spec 4.1)
TAPS_LISTING_SINCE = "2026-12-07"       # contact taps carry a home from this day (db/broker_contacts.py)
PRICE_OVER_PCT = funnel.PRICE_OVER_PCT
PRICE_MIN_COMPARABLES = funnel.PRICE_MIN_COMPARABLES
FEW_PHOTOS = funnel.FEW_PHOTOS


def norm_range(value):
    return value if value in RANGES else DEFAULT_RANGE


def _now(now):
    return time.time() if now is None else float(now)


def _span(range_, now, since_ts):
    """(first_day, last_day, start_ts, end_ts) of the Vietnam days the range covers, today included."""
    last = funnel.vn_day(now)
    if range_ == "7d":
        first = funnel._day_shift(last, -6)
    elif range_ == "30d":
        first = funnel._day_shift(last, -29)
    else:
        first = funnel.vn_day(since_ts) if since_ts else last
        if first > last:
            first = last
    return first, last, funnel._day_start(first), funnel._day_start(last) + DAY


def _days(first, last):
    out = []
    d = dt.date.fromisoformat(first)
    end = dt.date.fromisoformat(last)
    while d <= end:
        out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out[-DAILY_MAX:]


def _like(value):
    """LIKE pattern for a JSON string item ("value") with % _ \\ escaped; callers re-check the parsed list."""
    esc = str(value).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return '%"' + esc + '"%'


def _json_list(text):
    try:
        got = json.loads(text or "[]")
    except (TypeError, ValueError):
        return []
    return got if isinstance(got, list) else []


def _chunks(items, size=400):
    items = list(items)
    for i in range(0, len(items), size):
        yield items[i:i + size]


def _min_day(conn, table, column="day"):
    try:
        row = conn.execute("SELECT MIN(%s) FROM %s" % (column, table)).fetchone()
    except Exception:
        return None
    return row[0] if row and row[0] else None


def _renter_clicks(conn, listing_ids, start_ts, end_ts):
    """{listing_id: [timestamps]} of renter-bot clicks on these homes (Q10). No renter tables -> none."""
    out = {}
    ids = [str(i) for i in listing_ids]
    try:
        for part in _chunks(ids):
            marks = ",".join("?" * len(part))
            for lid, at in conn.execute(
                    "SELECT listing_id, created_at FROM renter_page_events WHERE kind='click_listing' AND created_at>=?"
                    " AND created_at<? AND listing_id IN (%s)" % marks, (start_ts, end_ts, *part)):
                out.setdefault(str(lid), []).append(float(at))
    except Exception:
        return {}
    return out


# ---- the clients a home was sent to ----------------------------------------------------------------------------------

def _sent_clients(conn, broker_id, listing_id):
    """{client_id: {'sent_at', 'tokens', 'name', 'truenest'}} of the broker's own clients sent a link with this home."""
    lid = str(listing_id)
    sent = {}
    for row in conn.execute(
            "SELECT token, client_id, listing_ids, created_at FROM share_pages WHERE broker_id=? AND client_id IS NOT NULL"
            " AND client_id <> '' AND cancelled_at IS NULL AND (prepared_at IS NULL OR sent_confirmed_at IS NOT NULL)"
            " AND listing_ids LIKE ? ESCAPE '\\'", (broker_id, _like(lid))).fetchall():
        if lid not in {str(x) for x in _json_list(row["listing_ids"])}:
            continue
        item = sent.setdefault(row["client_id"], {"sent_at": None, "page_at": None, "tokens": []})
        item["tokens"].append(row["token"])
        at = float(row["created_at"] or 0)
        item["page_at"] = at if item["page_at"] is None else min(item["page_at"], at)
    for row in conn.execute(
            "SELECT id, sent_listings FROM clients WHERE broker_id=? AND sent_listings LIKE ? ESCAPE '\\'",
            (broker_id, _like(lid))).fetchall():
        for entry in _json_list(row["sent_listings"]):
            if isinstance(entry, dict) and str(entry.get("id")) == lid:
                item = sent.setdefault(row["id"], {"sent_at": None, "page_at": None, "tokens": []})
                try:
                    item["sent_at"] = float(entry.get("sent_at"))
                except (TypeError, ValueError):
                    pass
    out = {}
    for part in _chunks(sent):
        marks = ",".join("?" * len(part))
        for c in conn.execute("SELECT id, name, source FROM clients WHERE broker_id=? AND id IN (%s)" % marks,
                              (broker_id, *part)).fetchall():
            item = sent[c["id"]]
            at = item["sent_at"] if item["sent_at"] is not None else item["page_at"]
            if at is None:
                continue
            out[c["id"]] = {"sent_at": at, "tokens": item["tokens"], "name": c["name"] or "",
                            "truenest": (c["source"] or "") == "renter_bot"}
    return out


def _opens_by_token(conn, broker_id, listing_id, first, last):
    got = {}
    for table, where in (("funnel_opens", " AND source='s'"), ("funnel_listing_opens", "")):
        for token, n in conn.execute(
                "SELECT token, SUM(opens) FROM %s WHERE broker_id=? AND listing_id=? AND day>=? AND day<=?%s GROUP BY token"
                % (table, where), (broker_id, listing_id, first, last)).fetchall():
            got[token] = got.get(token, 0) + int(n or 0)
    return got


def _view_days(conn, broker_id, listing_id, first, last, start_ts, end_ts):
    """{day: views} of one home from funnel_opens (s + m), funnel_listing_opens and the renter bot."""
    days = {}
    for table in ("funnel_opens", "funnel_listing_opens"):
        for day, n in conn.execute(
                "SELECT day, SUM(opens) FROM %s WHERE broker_id=? AND listing_id=? AND day>=? AND day<=? GROUP BY day" % table,
                (broker_id, listing_id, first, last)).fetchall():
            days[day] = days.get(day, 0) + int(n or 0)
    for at in _renter_clicks(conn, [listing_id], start_ts, end_ts).get(str(listing_id), []):
        d = funnel.vn_day(at)
        days[d] = days.get(d, 0) + 1
    return days


def _clicks(conn, broker_id, listing_id, start_ts, end_ts):
    return conn.execute(
        "SELECT token, client_id, channel, src, clicked_at FROM share_contact_clicks WHERE broker_id=? AND listing_id=?"
        " AND clicked_at>=? AND clicked_at<?", (broker_id, listing_id, start_ts, end_ts)).fetchall()


def _viewings_of(conn, broker_id, listing_id, start_ts, end_ts):
    lid = str(listing_id)
    out = []
    for v in conn.execute(
            "SELECT id, client_id, listing_id, listing_ids, scheduled_at FROM viewings WHERE broker_id=? AND status<>'cancelled'"
            " AND created_at>=? AND created_at<? AND (listing_id=? OR listing_ids LIKE ? ESCAPE '\\')",
            (broker_id, start_ts, end_ts, lid, _like(lid))).fetchall():
        if str(v["listing_id"] or "") == lid or lid in {str(x) for x in _json_list(v["listing_ids"])}:
            out.append(v)
    return out


def _booking_count(conn, broker_id, listing_id, start_ts, end_ts):
    return conn.execute(
        "SELECT COUNT(*) FROM share_bookings WHERE broker_id=? AND listing_id=? AND viewing_id IS NULL AND expired_at IS NULL"
        " AND renter_cancelled_at IS NULL AND created_at>=? AND created_at<?",
        (broker_id, listing_id, start_ts, end_ts)).fetchone()[0]


def _sources(conn, listing_id, first, last, start_ts, end_ts, total_views):
    """[{'src','views'}] most first. A /m/ token is always «m» (Trang cá nhân); what the table does not cover is «unknown»."""
    by = {}
    for src, n in conn.execute(
            "SELECT CASE WHEN token LIKE 'm/%' THEN 'm' ELSE src END, SUM(opens) FROM funnel_open_src"
            " WHERE listing_id=? AND day>=? AND day<=? GROUP BY 1", (listing_id, first, last)).fetchall():
        by[src] = by.get(src, 0) + int(n or 0)
    renter = len(_renter_clicks(conn, [listing_id], start_ts, end_ts).get(str(listing_id), []))
    if renter:
        by["truenest"] = by.get("truenest", 0) + renter
    rest = int(total_views) - sum(by.values())
    if rest > 0:
        by["unknown"] = by.get("unknown", 0) + rest
    return [{"src": s, "views": n} for s, n in sorted(by.items(), key=lambda kv: (-kv[1], kv[0])) if n > 0]


# ---- hints -----------------------------------------------------------------------------------------------------------

def source_tips(sources, total):
    """T3 then T2 on [{'src','views','contacts'}] of one home or one page (Q5 order: best source, then views without contact).
    `total` = the home's views (page: opens); below MIN_VIEWS none."""
    tips = []
    if total < MIN_VIEWS:
        return tips
    pool = [s for s in sources if s["src"] not in NOT_A_TIP_SRC and s["views"] >= MIN_SRC_VIEWS]
    if len(pool) >= 2:
        best = None
        for s in pool:
            if s["contacts"] < 1:
                continue
            key = (Fraction(s["contacts"], s["views"]), s["views"])
            if best is None or key > best[0] or (key == best[0] and s["src"] < best[1]["src"]):
                best = (key, s)
        if best:
            tips.append({"kind": "best_src", "src": best[1]["src"], "contacts": best[1]["contacts"], "views": best[1]["views"]})
    silent = [s for s in pool if s["contacts"] == 0]
    if silent:
        top = sorted(silent, key=lambda s: (-s["views"], s["src"]))[0]
        tips.append({"kind": "src_no_contact", "src": top["src"], "views": top["views"]})
    return tips


def _reason_code(row, parsed, path):
    """T2's reason: price (too high) > photos (few) > state_price (say the price plainly)."""
    if _price_fix(row, parsed, path):
        return "price"
    if funnel._photo_count(row) < FEW_PHOTOS:
        return "photos"
    return "state_price"


_MARKET_TTL = 900.0
_MARKET_MEMO = {}
_MARKET_BASE = {}


def _market_base(path):
    """geo.market's grouping of every open home (the slow read: one query per home, 0.9 s at 800 homes), shared by every report
    for 15 minutes. A report is a hint, so a quarter of an hour of staleness is fine; the read is the same one get_market_insight makes."""
    from geo import market
    now = time.time()
    hit = _MARKET_BASE.get(path)
    if hit and now - hit[0] < _MARKET_TTL:
        return hit[1]
    base = market._market_base(path)
    _MARKET_BASE.clear()
    _MARKET_BASE[path] = (now, base)
    return base


def _market(row, parsed, price, path):
    """(median, comparables) from funnel.market_median, remembered 15 minutes per (home, price, cell)."""
    from geo import market
    key = (path, row["id"], price, parsed.get("district"), parsed.get("bedrooms"), parsed.get("property_type"))
    hit = _MARKET_MEMO.get(key)
    now = time.time()
    if hit and now - hit[0] < _MARKET_TTL:
        return hit[1]
    with market.cells_scope():
        market._SCOPE.get().setdefault(path, _market_base(path))
        got = funnel.market_median(dict(row, parsed=parsed), path=path)
    if len(_MARKET_MEMO) > 2000:
        _MARKET_MEMO.clear()
    _MARKET_MEMO[key] = (now, got)
    return got


def _price_fix(row, parsed, path):
    try:
        price = int(float(parsed.get("price_vnd") or 0))
    except (TypeError, ValueError):
        return None
    if price <= 0:
        return None
    got = _market(row, parsed, price, path)
    if not got:
        return None
    median, n = got
    if n >= PRICE_MIN_COMPARABLES and median and price * 100 >= median * (100 + PRICE_OVER_PCT):
        return {"kind": "price", "price": price, "pct": int(round((price - median) * 100.0 / median)),
                "median": int(median), "n": int(n), "district": parsed.get("district") or "",
                "bedrooms": parsed.get("bedrooms"), "property_type": parsed.get("property_type") or ""}
    return None


def _fixes(conn, broker_id, row, parsed, first, last, now, path, limit=FIXES_MAX):
    """Why a home nobody opens: rules 1-6 of spec 4.2 in order, each evaluated only while fewer than `limit` were found."""
    out = []
    lid = row["id"]
    r = _price_fix(row, parsed, path)
    if r:
        out.append(r)
    if len(out) < limit:
        photos = funnel._photo_count(row)
        if photos < FEW_PHOTOS:
            out.append({"kind": "photos", "count": photos})
    if len(out) < limit and not _sent_clients(conn, broker_id, lid):
        from . import matching
        try:
            n = int(matching.listing_clients(broker_id, dict(row), limit=1).get("total") or 0)
        except Exception:
            log.exception("listing_report: matching failed")
            n = 0
        if n >= 1:
            out.append({"kind": "send", "n": n})
    if len(out) < limit:
        try:
            from . import listing_rules, listings
            ldict = listings._listing_dict(row)
            items = listing_rules.missing_required_fields(ldict, allow_legacy_pet_friendly=True)
            miss = [it["field"] for it in items]
            labels = [it["label"] for it in items]
        except Exception:
            log.exception("listing_report: missing fields failed")
            miss, labels = [], []
        if miss:
            out.append({"kind": "missing", "fields": miss, "labels": labels})   # labels: Vietnamese names for the screen (L4)
    if len(out) < limit:
        hidden = conn.execute("SELECT 1 FROM broker_page_hidden WHERE broker_id=? AND listing_id=?", (broker_id, lid)).fetchone()
        if hidden:
            out.append({"kind": "hidden"})
        else:
            try:
                from . import availability, listings
                ldict = listings._listing_dict(row)
                state = availability.own_state(ldict, now, path)
                age = int(availability._own_age_days(ldict, now))
            except Exception:
                state, age = "ok", 0
            if state in ("uncertain", "hidden"):
                out.append({"kind": "stale", "state": state, "days": age})   # days: «Lần cuối xác nhận còn trống {N} ngày trước» (L4)
    if len(out) < limit:
        seen = conn.execute("SELECT COALESCE(SUM(n),0) FROM mpage_impressions WHERE broker_id=? AND listing_id=? AND day>=? AND day<=?",
                            (broker_id, lid, first, last)).fetchone()[0]
        if seen:
            out.append({"kind": "seen_not_tapped", "seen": int(seen)})
    return out[:limit]


_REASON_KEYS = {"price": ("pct",), "photos": ("count",), "send": ("n",), "missing": ("fields", "labels"), "stale": ("state", "days"),
                "seen_not_tapped": ("seen",)}


def _cold_days(row, now):
    """N (1..14) when the home is old enough to be judged, else 0."""
    age = float(now) - float(row["created_at"] or now)
    if age < COLD_MIN_AGE:
        return 0
    return min(COLD_MAX_DAYS, int(age // DAY))


def _cold_window(now):
    last = funnel.vn_day(now)
    return funnel._day_shift(last, -(COLD_MAX_DAYS - 1)), last


def _opened_in_window(conn, broker_id, ids, now):
    """Set of home ids with >= 1 open in the last 14 Vietnam days, every source (funnel_opens s+m, per-home opens, renter bot)."""
    first, last = _cold_window(now)
    got = set()
    for table in ("funnel_opens", "funnel_listing_opens"):
        for (lid,) in conn.execute("SELECT DISTINCT listing_id FROM %s WHERE broker_id=? AND day>=? AND day<=?" % table,
                                   (broker_id, first, last)):
            if lid:
                got.add(str(lid))
    got.update(_renter_clicks(conn, ids, funnel._day_start(first), funnel._day_start(last) + DAY))
    return got


def _own_listing(conn, broker_id, listing_id):
    row = conn.execute("SELECT * FROM tg_listings WHERE id=? AND broker_id=?", (listing_id, broker_id)).fetchone()
    return dict(row) if row else None


def _open_status(row):
    from . import broker_page
    return row["status"] in broker_page.OPEN_STATUSES and not (row.get("duplicate_of") or "")


# ---- one home --------------------------------------------------------------------------------------------------------

def listing_report(broker_id, listing_id, range_="30d", full=True, now=None, path=None):
    """The report of one home of the broker (spec 2.1, 6.1) or None when the home is not his. full=False (free tier): only
    Đã gửi, Lượt xem, Liên hệ are computed; everything else stays null / empty."""
    now = _now(now)
    range_ = norm_range(range_)
    with closing(connect(path)) as conn:
        funnel.migrate(conn)
        funnel._ensure_clicks(conn)
        row = _own_listing(conn, broker_id, listing_id)
        if not row:
            return None
        lid = row["id"]
        first, last, start_ts, end_ts = _span(range_, now, row["created_at"])
        sent_all = _sent_clients(conn, broker_id, lid)
        sent = {cid: c for cid, c in sent_all.items() if start_ts <= c["sent_at"] < end_ts}
        by_token = _opens_by_token(conn, broker_id, lid, first, last)
        for c in sent.values():
            c["opens"] = sum(by_token.get(t, 0) for t in c["tokens"])
        seen_clients = sum(1 for c in sent.values() if c["opens"] > 0)
        day_views = _view_days(conn, broker_id, lid, first, last, start_ts, end_ts)
        views = sum(day_views.values())
        clicks = _clicks(conn, broker_id, lid, start_ts, end_ts)
        tiles = {
            "sent": {"value": len(sent), "unseen": len(sent) - seen_clients},
            "views": {"value": views, "clients_seen": seen_clients},
            "contacts": {"value": len(clicks), "clients": len({c["client_id"] for c in clicks if c["client_id"]})},
            "viewings": None, "deals": None, "truenest": None,
        }
        out = {"range": range_, "first_day": first, "last_day": last, "tiles": tiles, "by_channel": [], "sources": [],
               "daily": [], "clients": [], "tips": [], "cold": None, "data_since": _data_since(conn)}
        if not full:
            return out
        counts = {ch: 0 for ch in CHANNELS}
        for c in clicks:
            if c["channel"] in counts:
                counts[c["channel"]] += 1
        out["by_channel"] = [{"channel": ch, "n": n} for ch, n in sorted(counts.items(), key=lambda kv: (-kv[1], CHANNELS.index(kv[0])))]
        vlist = _viewings_of(conn, broker_id, lid, start_ts, end_ts)
        upcoming = [v for v in vlist if float(v["scheduled_at"] or 0) > now]
        tiles["viewings"] = {"value": len(vlist) + _booking_count(conn, broker_id, lid, start_ts, end_ts), "upcoming": len(upcoming)}
        deals = conn.execute("SELECT client_id FROM deals WHERE broker_id=? AND listing_id=? AND closed_at>=? AND closed_at<?",
                             (broker_id, lid, start_ts, end_ts)).fetchall()
        tiles["deals"] = {"value": len(deals)}
        tiles["truenest"] = {"value": sum(1 for c in sent.values() if c["truenest"]), "of": len(sent)}
        # sources, with the contacts of the same source
        m_tokens = {r[0] for r in conn.execute("SELECT token FROM broker_page_share WHERE broker_id=? AND listing_id=?",
                                               (broker_id, lid))}
        contacts_by_src = {}
        click_days = {}
        for c in clicks:
            s = "m" if c["token"] in m_tokens or str(c["token"]).startswith("m/") else (c["src"] or "unknown")
            contacts_by_src[s] = contacts_by_src.get(s, 0) + 1
            d = funnel.vn_day(c["clicked_at"])
            click_days[d] = click_days.get(d, 0) + 1
        sources = _sources(conn, lid, first, last, start_ts, end_ts, views)
        for s in sources:
            s["contacts"] = contacts_by_src.get(s["src"], 0)
        out["sources"] = sources
        out["daily"] = [{"day": d, "views": day_views.get(d, 0), "contacts": click_days.get(d, 0)} for d in _days(first, last)]
        # per client
        closed = {d["client_id"] for d in deals if d["client_id"]}
        up_by_client = {}
        for v in upcoming:
            if v["client_id"]:
                at = float(v["scheduled_at"])
                up_by_client[v["client_id"]] = min(up_by_client.get(v["client_id"], at), at)
        chans = {}
        for c in clicks:
            if c["client_id"]:
                chans.setdefault(c["client_id"], set()).add(c["channel"])
        rows = []
        for cid, c in sent.items():
            if cid in closed:
                state = "closed"
            elif cid in up_by_client:
                state = "viewing"
            elif cid in chans:
                state = "contacted"
            elif c["opens"] > 0:
                state = "seen"
            else:
                state = "unseen"
            rows.append({"client_id": cid, "name": c["name"], "truenest": c["truenest"], "sent_at": c["sent_at"],
                         "opens": c["opens"], "channels": [ch for ch in CHANNELS if ch in chans.get(cid, ())], "state": state,
                         "viewing_at": up_by_client.get(cid)})
        rows.sort(key=lambda r: (-r["sent_at"], r["client_id"]))
        out["clients"] = rows
        # tips: T3, T2, T1 (Q5)
        tips = source_tips(sources, views)
        for t in tips:
            if t["kind"] == "src_no_contact":
                t["reason"] = _reason_code(row, funnel._parsed(row), path)
                if t["reason"] == "price":     # numbers the approved reason sentences carry (L4)
                    t["pct"] = _price_fix(row, funnel._parsed(row), path)["pct"]
                elif t["reason"] == "photos":
                    t["count"] = funnel._photo_count(row)
        late = sum(1 for c in sent.values() if c["opens"] == 0 and c["sent_at"] <= now - UNSEEN_DAYS * DAY)
        if late:
            tips.append({"kind": "unseen", "n": late})
        out["tips"] = tips[:TIPS_MAX]
        # cold
        n = _cold_days(row, now)
        if n and _open_status(row) and lid not in _opened_in_window(conn, broker_id, [lid], now):
            cf, cl = _cold_window(now)
            out["cold"] = {"days": n, "fixes": _fixes(conn, broker_id, row, funnel._parsed(row), cf, cl, now, path)}
        return out


def _data_since(conn):
    return {"listing_opens": _min_day(conn, "funnel_listing_opens"), "sources": _min_day(conn, "funnel_open_src"),
            "taps_listing": TAPS_LISTING_SINCE}


# ---- the personal page -----------------------------------------------------------------------------------------------

def _m_tokens(conn, broker_id):
    return [r[0] for r in conn.execute("SELECT token FROM broker_page_share WHERE broker_id=?", (broker_id,))]


def _page_clicks(conn, broker_id, start_ts, end_ts):
    """Taps on /m/: the page button (token 'm/<name>') and the contact of a home page (hidden share token)."""
    tokens = set(_m_tokens(conn, broker_id))
    out = []
    for r in conn.execute(
            "SELECT token, channel, src, listing_id, clicked_at FROM share_contact_clicks WHERE broker_id=? AND clicked_at>=?"
            " AND clicked_at<?", (broker_id, start_ts, end_ts)):
        if str(r["token"]).startswith("m/") or r["token"] in tokens:
            out.append(r)
    return out


def _listing_stats(conn, broker_id, ids, first, last, start_ts, end_ts):
    """{id: {'views', 'contacts', 'viewings'}} for these homes in one pass per table."""
    stat = {i: {"views": 0, "contacts": 0, "viewings": 0} for i in ids}
    for table in ("funnel_opens", "funnel_listing_opens"):
        for lid, n in conn.execute("SELECT listing_id, SUM(opens) FROM %s WHERE broker_id=? AND day>=? AND day<=?"
                                   " GROUP BY listing_id" % table, (broker_id, first, last)):
            if lid in stat:
                stat[lid]["views"] += int(n or 0)
    for lid, ats in _renter_clicks(conn, list(stat), start_ts, end_ts).items():
        stat[lid]["views"] += len(ats)
    for lid, n in conn.execute("SELECT listing_id, COUNT(*) FROM share_contact_clicks WHERE broker_id=? AND clicked_at>=?"
                               " AND clicked_at<? AND listing_id IS NOT NULL GROUP BY listing_id", (broker_id, start_ts, end_ts)):
        if lid in stat:
            stat[lid]["contacts"] += int(n)
    for v in conn.execute("SELECT listing_id, listing_ids FROM viewings WHERE broker_id=? AND status<>'cancelled'"
                          " AND created_at>=? AND created_at<?", (broker_id, start_ts, end_ts)):
        got = {str(v["listing_id"])} if v["listing_id"] else set()
        got |= {str(x) for x in _json_list(v["listing_ids"])}
        for lid in got & set(stat):
            stat[lid]["viewings"] += 1
    for lid, n in conn.execute("SELECT listing_id, COUNT(*) FROM share_bookings WHERE broker_id=? AND viewing_id IS NULL"
                               " AND expired_at IS NULL AND renter_cancelled_at IS NULL AND created_at>=? AND created_at<?"
                               " AND listing_id IS NOT NULL GROUP BY listing_id", (broker_id, start_ts, end_ts)):
        if lid in stat:
            stat[lid]["viewings"] += int(n)
    return stat


def _cold_map(conn, broker_id, rows, now):
    """{id: N} of the given listing rows that nobody opened (spec 2.4 with Khanh's Q13: judged from day 2, N <= 14)."""
    ids = [r["id"] for r in rows]
    opened = _opened_in_window(conn, broker_id, ids, now)
    out = {}
    for r in rows:
        n = _cold_days(r, now)
        if n and r["id"] not in opened:
            out[r["id"]] = n
    return out


def _shown_rows(conn, broker_id):
    from . import broker_page
    marks = ",".join("?" * len(broker_page.OPEN_STATUSES))
    return [dict(r) for r in conn.execute(
        "SELECT * FROM tg_listings WHERE broker_id=? AND status IN (%s) AND COALESCE(duplicate_of,'')=''"
        " AND id NOT IN (SELECT listing_id FROM broker_page_hidden WHERE broker_id=?) ORDER BY created_at DESC, id"
        % marks, (broker_id, *broker_page.OPEN_STATUSES, broker_id)).fetchall()]


def page_report(broker_id, range_="30d", full=True, now=None, path=None):
    """The report of the broker's /m/ page (spec 2.2, 6.2). None when he has no page. full=False: no contacts, viewings,
    deals, sources, tips or lists."""
    now = _now(now)
    range_ = norm_range(range_)
    with closing(connect(path)) as conn:
        funnel.migrate(conn)
        funnel._ensure_clicks(conn)
        page = conn.execute("SELECT slug, created_at FROM broker_pages WHERE broker_id=?", (broker_id,)).fetchone()
        if not page:
            return None
        first, last, start_ts, end_ts = _span(range_, now, page["created_at"])
        shown = _shown_rows(conn, broker_id)
        opens = conn.execute("SELECT COALESCE(SUM(opens),0) FROM mpage_opens WHERE broker_id=? AND day>=? AND day<=?",
                             (broker_id, first, last)).fetchone()[0]
        visitors = conn.execute("SELECT COUNT(DISTINCT vkey) FROM mpage_visitors WHERE broker_id=? AND day>=? AND day<=?",
                                (broker_id, first, last)).fetchone()[0]
        listing_views = conn.execute("SELECT COALESCE(SUM(opens),0) FROM funnel_opens WHERE broker_id=? AND source='m'"
                                     " AND day>=? AND day<=?", (broker_id, first, last)).fetchone()[0]
        tiles = {"page_opens": int(opens), "visitors": int(visitors), "listing_views": int(listing_views),
                 "contacts": None, "viewings": None, "deals": None}
        out = {"slug": page["slug"], "shown": len(shown), "range": range_, "first_day": first, "last_day": last,
               "tiles": tiles, "tips": [], "sources": [], "top_listings": [], "by_channel": [], "contact_clients": None,
               "actions": None, "daily": [], "data_since": _page_since(conn),
               "visitors_note": "code_30d" if range_ == "all" else None}
        if not full:
            return out
        clicks = _page_clicks(conn, broker_id, start_ts, end_ts)
        tiles["contacts"] = len(clicks)
        tokens = _m_tokens(conn, broker_id) + [r[0] for r in conn.execute("SELECT token FROM broker_page_ask WHERE broker_id=?", (broker_id,))]
        booked = 0
        for part in _chunks(tokens):
            marks = ",".join("?" * len(part))
            booked += conn.execute(
                "SELECT COUNT(*) FROM share_bookings WHERE broker_id=? AND expired_at IS NULL AND renter_cancelled_at IS NULL"
                " AND created_at>=? AND created_at<? AND token IN (%s)" % marks, (broker_id, start_ts, end_ts, *part)).fetchone()[0]
        tiles["viewings"] = booked
        tiles["deals"] = _page_deals(conn, broker_id, tokens, start_ts, end_ts)
        counts = {ch: 0 for ch in CHANNELS}
        by_src_contacts = {}
        click_days = {}
        for c in clicks:
            if c["channel"] in counts:
                counts[c["channel"]] += 1
            s = c["src"] or "unknown"
            by_src_contacts[s] = by_src_contacts.get(s, 0) + 1
            d = funnel.vn_day(c["clicked_at"])
            click_days[d] = click_days.get(d, 0) + 1
        out["by_channel"] = [{"channel": ch, "n": n} for ch, n in sorted(counts.items(), key=lambda kv: (-kv[1], CHANNELS.index(kv[0])))]
        src_rows = {}
        for src, n in conn.execute("SELECT src, SUM(opens) FROM mpage_opens WHERE broker_id=? AND day>=? AND day<=? GROUP BY src",
                                   (broker_id, first, last)):
            src_rows[src] = int(n or 0)
        out["sources"] = [{"src": s, "opens": n, "contacts": by_src_contacts.get(s, 0)}
                          for s, n in sorted(src_rows.items(), key=lambda kv: (-kv[1], kv[0])) if n > 0]
        ev = {k: 0 for k in EVENT_KINDS}
        for kind, n in conn.execute("SELECT kind, SUM(n) FROM mpage_events WHERE broker_id=? AND day>=? AND day<=? GROUP BY kind",
                                    (broker_id, first, last)):
            if kind in ev:
                ev[kind] = int(n or 0)
        out["actions"] = ev
        open_days = {d: int(n or 0) for d, n in conn.execute(
            "SELECT day, SUM(opens) FROM mpage_opens WHERE broker_id=? AND day>=? AND day<=? GROUP BY day", (broker_id, first, last))}
        out["daily"] = [{"day": d, "opens": open_days.get(d, 0), "contacts": click_days.get(d, 0)} for d in _days(first, last)]
        stats = _listing_stats(conn, broker_id, [r["id"] for r in shown], first, last, start_ts, end_ts)
        by_id = {r["id"]: r for r in shown}
        ranked = sorted((i for i in stats if stats[i]["views"] > 0), key=lambda i: (-stats[i]["views"], -stats[i]["contacts"], i))
        out["top_listings"] = [{"id": i, "title": funnel.listing_title(funnel._parsed(by_id[i])), "photo": funnel._first_photo(by_id[i]),
                                "views": stats[i]["views"], "contacts": stats[i]["contacts"]} for i in ranked[:TOP_LISTINGS]]
        cold = _cold_map(conn, broker_id, shown, now)
        tips = []
        if opens >= MIN_VIEWS:
            as_views = [{"src": s["src"], "views": s["opens"], "contacts": s["contacts"]} for s in out["sources"]]
            tips += [t for t in source_tips(as_views, opens) if t["kind"] == "best_src"]       # P1
            pool = [s for s in out["sources"] if s["src"] not in NOT_A_TIP_SRC and s["opens"] >= MIN_SRC_VIEWS]
            if pool:
                top = sorted(pool, key=lambda s: (-s["opens"], s["src"]))[0]
                # P2: the busiest source converts below the page's own rate (cross-multiplied, no float)
                if top["contacts"] * opens < len(clicks) * top["opens"]:
                    tips.append({"kind": "src_low_contact", "src": top["src"], "opens": top["opens"], "contacts": top["contacts"]})
        if cold:
            tips.append({"kind": "cold", "n": len(cold)})
        out["tips"] = tips[:TIPS_MAX]
        return out


def _page_since(conn):
    return {"page_opens": _min_day(conn, "mpage_opens"), "events": _min_day(conn, "mpage_events"),
            "impressions": _min_day(conn, "mpage_impressions"), "visitors": _min_day(conn, "mpage_visitors")}


def _page_deals(conn, broker_id, m_tokens, start_ts, end_ts):
    """Q6 (Khanh 11/12): deals on a home of the page (the broker's, not hidden from the page) whose client booked a viewing
    through a /m/ link. A rented home has left the open list, so «on the page» here means the broker's own, not hidden."""
    clients = set()
    for part in _chunks(m_tokens):
        marks = ",".join("?" * len(part))
        for (cid,) in conn.execute(
                "SELECT DISTINCT v.client_id FROM share_bookings b JOIN viewings v ON v.id = b.viewing_id"
                " WHERE b.broker_id=? AND v.client_id IS NOT NULL AND b.token IN (%s)" % marks, (broker_id, *part)):
            clients.add(cid)
    if not clients:
        return 0
    n = 0
    for d in conn.execute(
            "SELECT d.client_id FROM deals d JOIN tg_listings l ON l.id = d.listing_id AND l.broker_id = d.broker_id"
            " WHERE d.broker_id=? AND d.closed_at>=? AND d.closed_at<? AND d.client_id IS NOT NULL"
            " AND d.listing_id NOT IN (SELECT listing_id FROM broker_page_hidden WHERE broker_id=?)",
            (broker_id, start_ts, end_ts, broker_id)):
        if d["client_id"] in clients:
            n += 1
    return n


def page_listings(broker_id, range_="30d", sort="views", now=None, path=None):
    """Màn D (spec 2.3, 6.3): every home shown on the page with views / contacts / viewings; None when no page.
    sort=cold keeps only the homes nobody opened and gives each its first fix as `reason`."""
    now = _now(now)
    range_ = norm_range(range_)
    sort = sort if sort in SORTS else "views"
    from geo import market
    with closing(connect(path)) as conn, market.cells_scope():      # one market read for every home of the list
        funnel.migrate(conn)
        funnel._ensure_clicks(conn)
        page = conn.execute("SELECT created_at FROM broker_pages WHERE broker_id=?", (broker_id,)).fetchone()
        if not page:
            return None
        first, last, start_ts, end_ts = _span(range_, now, page["created_at"])
        shown = _shown_rows(conn, broker_id)
        stats = _listing_stats(conn, broker_id, [r["id"] for r in shown], first, last, start_ts, end_ts)
        won = {d[0] for d in conn.execute("SELECT DISTINCT listing_id FROM deals WHERE broker_id=? AND closed_at>=? AND closed_at<?"
                                          " AND listing_id IS NOT NULL", (broker_id, start_ts, end_ts))}
        cold = _cold_map(conn, broker_id, shown, now) if sort == "cold" else {}
        rows = []
        for r in shown:
            if sort == "cold" and r["id"] not in cold:
                continue
            s = stats[r["id"]]
            rows.append({"id": r["id"], "title": funnel.listing_title(funnel._parsed(r)), "photo": funnel._first_photo(r),
                         "views": s["views"], "contacts": s["contacts"], "viewings": s["viewings"], "won": r["id"] in won,
                         "reason": None, "days": None})
        if sort == "contacts":
            rows.sort(key=lambda x: (-x["contacts"], -x["views"], x["id"]))
        else:
            rows.sort(key=lambda x: (-x["views"], x["id"]))
        if sort == "cold":
            cf, cl = _cold_window(now)
            by_id = {r["id"]: r for r in shown}
            for item in rows:
                item["days"] = cold[item["id"]]
                r = by_id[item["id"]]
                fixes = _fixes(conn, broker_id, r, funnel._parsed(r), cf, cl, now, path, limit=1)
                if fixes:
                    f = fixes[0]
                    keep = _REASON_KEYS.get(f["kind"], ())
                    item["reason"] = {"kind": f["kind"], **{k: f[k] for k in keep}}
        return {"total": len(rows), "range": range_, "sort": sort, "rows": rows}
