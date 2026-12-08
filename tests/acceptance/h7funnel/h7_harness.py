"""H7 acceptance harness (07/12/2026): «môi giới xem phễu của chính mình».

Spec: review-06-12/h7-pheu-mg-dac-ta-07-12.md (sections 1.2, 2, 3, 4, 5, 8; Khanh's decisions in 8).

ACCEPTANCE FILE: written before any product code (round 0, Opus). The coder must not edit, rename, skip or xfail
anything in this folder; change product code only. If a test looks wrong, stop and report file:line and the reason.

Worlds come from the BROKERKHO harness (one temporary SQLite file per test, config.DB_PATH checked against the real
broker_bot.db, the real webapp.server in a thread, signed initData). Brokers: P, Q, E premium; F free.

CONTRACT the tests read (names fixed by the coordinator's brief; where the brief left a gap the choice is marked GATE):
- db.funnel.record_open(token, broker_id, listing_id=None, source="s", visitor_key=None, now=None, path=None) -> bool
  one open into a NEW table (VN day, token, broker, listing, source 's'|'m', count). Same visitor_key + same token
  inside 30 minutes -> not counted, returns False. No raw IP / User-Agent stored.
- db.funnel.broker_funnel(broker_id, start_ts, end_ts, now=None, path=None) -> dict with keys
  opens, contact_taps, by_channel{phone,zalo,whatsapp,telegram}, bookings, hot_listings (<=3), clients (<=3).
- db.funnel.hot_listings(broker_id, now=None, limit=3, path=None) -> [{"listing_id", "opens", "hint"}], opens desc.
  hint = {"kind": "price", "pct": int} | {"kind": "photos", "count": int} | {"kind": "send"}   (GATE: key names
  pct / count; the brief only fixed "kind").
- db.funnel.market_median(listing, path=None) -> (median_vnd, n) | None; tests monkeypatch it on the module, so
  hot_listings must look it up as a module global at call time.
- clients item: client_id, name, opens, taps, last_open_at; newest last open first.
- db.funnel.log_seen(broker_id, where, now=None, path=None), where in {"dashboard","brief"};
  db.funnel.seen_counts(broker_id, start_ts, end_ts, path=None) -> {"dashboard": n, "brief": n}.
- GET /s/<token>: User-Agent matching db.kho_metrics.BOT_UA, or ?own=1, is not an open; view_count unchanged
  behaviour. GET /m/<slug>/<listing> also records an open (source 'm') and still counts broker_page_views.
- POST /s/<token>/contact takes an optional listing_id (must belong to the link, else ignored, never an error);
  share_contact_clicks.listing_id; a one-listing link fills it by itself.
- GET /api/today: unlocked -> "funnel" {"today","7d","30d"} + "funnel_prev" same shape; locked (Free) -> no funnel.
  ?seen=dashboard|brief -> log_seen.
New product code is reached through need(): missing = a clear failure inside the test, never a collection error.
"""
import datetime as dt
import importlib
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ACC = HERE.parent
ROOT = HERE.parents[2]
for p in (str(ROOT), str(ROOT / "tests"), str(ROOT / "webapp"), str(ACC / "brokerkho")):
    if p not in sys.path:
        sys.path.insert(0, p)

from brokerkho_harness import (  # noqa: E402,F401
    DAY, E, F, P, Q, app, open_page, world,
)

SPEC = "review-06-12/h7-pheu-mg-dac-ta-07-12.md"
HOUR = 3600.0
MIN = 60.0
CHANNELS = ("phone", "zalo", "whatsapp", "telegram")
FUNNEL_KEYS = ("opens", "contact_taps", "by_channel", "bookings", "hot_listings", "clients")
RANGES = ("today", "7d", "30d")


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (H7, {SPEC}): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (H7, {SPEC})")
    return getattr(mod, attr)


def funnel():
    return need("db.funnel")


# ---- Vietnam clock --------------------------------------------------------------------------------------------
def vn(y, m, d, hh=0, mm=0):
    from db import vntime
    return vntime.to_ts(dt.datetime(y, m, d, hh, mm, tzinfo=vntime.VN_TZ))


NOW = vn(2026, 12, 7, 12, 0)                 # Mon 07/12/2026 12:00 VN, the fixed clock of the db-level tests
TODAY0 = vn(2026, 12, 7)                     # 00:00 VN today
TODAY_END = TODAY0 + DAY


def day_bounds_vn(ts):
    """(start, end) of the Vietnam day holding ts."""
    from db import vntime
    d = vntime.from_ts(ts).date()
    start = vn(d.year, d.month, d.day)
    return start, start + DAY


# ---- seeds (plain SQL on tables that exist on main) ------------------------------------------------------------
def sql(world, query, args=()):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, args)
        out = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return out


def listing(world, lid, broker, *, photos=6, price=12_000_000, status="submitted", building="Azura", created=None):
    created = NOW - 30 * DAY if created is None else created
    entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}", "web_url": f"/media/pub/{lid}_{i}.jpg"}
               for i in range(photos)]
    parsed = {"price_vnd": price, "district": "Hải Châu", "ward": "Thạch Thang", "bedrooms": 2, "bathrooms": 2,
              "property_type": "apartment", "furnishing": "full", "area_m2": 65, "building_name": building,
              "street": "Bạch Đằng"}
    sql(world, "INSERT INTO tg_listings(id, broker_id, raw_text, photos, photo_file_ids, parsed, status, created_at,"
               " updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (lid, broker, f"Cho thuê căn {building}", json.dumps(entries),
         json.dumps([e["telegram_file_id"] for e in entries]), json.dumps(parsed, ensure_ascii=False), status,
         created, created))
    return lid


def client(world, cid, broker, name, source=None):
    sql(world, "INSERT INTO clients (id, broker_id, name, phone, created_at, updated_at, source) VALUES (?,?,?,?,?,?,?)",
        (cid, broker, name, "0900000000", NOW - 20 * DAY, NOW - 20 * DAY, source))
    return cid


def share(world, token, broker, listing_ids, client_id=None, created=None):
    created = NOW - 20 * DAY if created is None else created
    sql(world, "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, title, created_at, expires_at,"
               " lang, sent_confirmed_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (token, broker, client_id, json.dumps(list(listing_ids)), "", created, time.time() + 30 * DAY, "vi", created))
    return token


def _ensure_clicks(world):
    sql(world, "CREATE TABLE IF NOT EXISTS share_contact_clicks (id INTEGER PRIMARY KEY AUTOINCREMENT,"
               " token TEXT NOT NULL, broker_id INTEGER NOT NULL, client_id TEXT, channel TEXT NOT NULL,"
               " clicked_at REAL NOT NULL)")


def click(world, token, broker, channel, at, client_id=None):
    _ensure_clicks(world)
    sql(world, "INSERT INTO share_contact_clicks (token, broker_id, client_id, channel, clicked_at) VALUES (?,?,?,?,?)",
        (token, broker, client_id, channel, at))


def booking(world, token, broker, listing_id, at):
    bid = f"B{token}{listing_id}{int(at)}"
    sql(world, "INSERT INTO share_bookings (id, token, broker_id, listing_id, name, phone, created_at)"
               " VALUES (?,?,?,?,?,?,?)", (bid, token, broker, listing_id, "Lan", "0901234567", at))
    return bid


def viewing(world, vid, broker, at, listing_id=None, listing_ids=()):
    sql(world, "INSERT INTO viewings (id, broker_id, client_name, listing_id, listing_ids, scheduled_at, status,"
               " created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (vid, broker, "Khách", listing_id, json.dumps(list(listing_ids)), at + DAY, "scheduled", at, at))
    return vid


def opens(world, token, broker, n, *, listing_id=None, at=None, source="s", prefix="v"):
    """n opens by n different visitors, one minute apart, all on the VN day of `at`."""
    rec = need("db.funnel", "record_open")
    at = NOW - DAY if at is None else at
    for i in range(n):
        got = rec(token, broker, listing_id=listing_id, source=source, visitor_key=f"{prefix}{token}{i}",
                  now=at + i * MIN, path=world.path)
        assert got is True, f"lượt mở mới (khách {prefix}{i}) phải được đếm, record_open trả {got!r}"


def bf(world, broker, start, end, now=NOW):
    out = need("db.funnel", "broker_funnel")(broker, start, end, now=now, path=world.path)
    for key in FUNNEL_KEYS:
        assert key in out, f"broker_funnel thiếu khoá {key}: {out}"
    return out


def hot(world, broker, now=NOW, limit=3):
    return need("db.funnel", "hot_listings")(broker, now=now, limit=limit, path=world.path)


def no_market(monkeypatch):
    monkeypatch.setattr(funnel(), "market_median", lambda *a, **k: None)


def market(monkeypatch, median, n):
    monkeypatch.setattr(funnel(), "market_median", lambda *a, **k: (median, n))
