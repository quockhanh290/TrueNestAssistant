"""KHO acceptance harness (5/11/2026): the stock page (/v2/kho/<rid>) and the area price numbers.
Spec: .coord/clientbot/kho-spec.md. Written by the coordinator before any code exists.

ACCEPTANCE FILE: Codex must not edit, rename, skip or xfail anything in this folder; change product code only.

Worlds come from the CB3 harness (temporary SQLite file, fixed clock Tue 3/11/2026 08:00 VN, fake bot, real threaded HTTP
server, renter bot token). New here: a temporary market store (the REAL market_cells schema, file in tmp_path, found
through the MARKET_CELLS_PATH environment variable that market_cells.market_for_request already reads), and builders for
listings with a known quality score.

DATA CONTRACT (the spec names routes; the gate fixed these names so UI and tests agree):
- GET  /api/renter/stock/<rid>      -> 200 {"lang", "texts": {"title"...}, "read_only": null|"closed"|"expired",
      "request": {"summary": text}, "items": [item...]}; item = {"key", "title", "price_vnd", "price_text", "thumb",
      "incomplete": bool}. items: complete ones by price ascending, then incomplete ones by price ascending. No broker
      field of any kind.
- POST /api/renter/stock/<rid>/ask  body {"keys": [...]} -> 200 {"ok": true, "count": n}; 404 unknown key / not the
      owner; 409 {"error": "read_only"}; 400 bad body. Idempotent.
- every home dict in GET /api/renter/offers/<rid> (any depth, the dicts that have "key" and "price_vnd") gets
  "price_position": {"state": "below"|"about"|"above"|"unknown", "pct": int|None, "text": str}.
- market_cells.price_position(price_vnd, median_vnd) -> {"state", "pct"} (the one function web and bot call).
DOM CONTRACT: see test_kho_ui.py, top of file.
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import (  # noqa: E402,F401
    CONTACT, H, L, M, NAMES, OTHER_TG, PHONES, RENTER_TG, SLOTS, T, T0, BROKER_TOKEN, app, buttons, leaks, need,
    phone, post_times, prod, rw, walk_dicts)
from cb_harness import lang_ok  # noqa: E402,F401
from compare_harness import MAIN, expire  # noqa: E402,F401

STOCK = "/api/renter/stock/"
OFFERS = "/api/renter/offers/"
# 13 prices; median exactly 12.0M, p25 11.5M, p75 12.5M, so the numbers on screen are easy to check.
POINTS = [10_000_000, 10_500_000, 11_000_000, 11_500_000, 11_500_000, 12_000_000, 12_000_000, 12_000_000,
          12_500_000, 12_500_000, 13_000_000, 13_500_000, 14_000_000]
AS_OF = "2026-11-02"


def broker_secrets():
    out = []
    for uid in (L, T, M, H):
        out += [NAMES[uid], PHONES[uid], str(uid), f"user{uid}"]
    return out


def market(monkeypatch, tmp_path, points=POINTS, district="hai chau", bedrooms=2, present=True):
    """Write a runtime market store in the real schema and point market_cells at it (or at a missing file)."""
    path = tmp_path / "market_cells.db"
    monkeypatch.setenv("MARKET_CELLS_PATH", str(path))
    if not present:
        return path
    with closing(sqlite3.connect(str(path))) as conn:
        conn.executescript("""
            CREATE TABLE market_points (source TEXT NOT NULL, district_key TEXT NOT NULL, bedrooms INTEGER,
                property_type TEXT, price_vnd INTEGER NOT NULL, day TEXT NOT NULL);
            CREATE TABLE market_basis (source TEXT PRIMARY KEY, as_of TEXT, rows_read INTEGER NOT NULL,
                rows_used INTEGER NOT NULL, built_at REAL NOT NULL);
        """)
        for source in ("facebook", "nhatot"):
            conn.executemany("INSERT INTO market_points VALUES (?,?,?,?,?,?)",
                             [(source, district, bedrooms, "apartment", p, AS_OF) for p in points])
            conn.execute("INSERT INTO market_basis VALUES (?,?,?,?,?)", (source, AS_OF, len(points), len(points), T0))
        conn.commit()
    return path


def good(rw, uid, price, district="Hải Châu", bedrooms=2, **parsed):
    """A live matching listing at quality >= 50."""
    lid = rw.home(uid, price, bedrooms, district, **parsed)
    rw.lift_to_50(lid)
    from db import listing_rules
    assert listing_rules.listing_quality(rw.db.get_listing(lid)) >= 50
    return lid


def poor(rw, uid, price, district="Hải Châu", bedrooms=2, **parsed):
    """A live matching listing under 50 points (the harness listing has price, bedrooms, district, type, 3 photos)."""
    lid = rw.home(uid, price, bedrooms, district, **parsed)
    from db import listing_rules
    assert listing_rules.listing_quality(rw.db.get_listing(lid)) < 50, "the poor listing must stay under 50"
    return lid


def stock_world(rw):
    """Request: Hải Châu, 2 bedrooms, up to 15M. Distinct prices so a price names one listing.
    Matching: L 11.0M good, L 13.2M good, L 9.9M poor, M 10.4M good, M 12.2M poor.
    Not matching: T 25M (over budget), H 3 bedrooms in Thanh Khê 11.1M, L 12.9M in Thanh Khê."""
    ids = {
        "l11": good(rw, L, 11_000_000), "l132": good(rw, L, 13_200_000), "l99": poor(rw, L, 9_900_000),
        "m104": good(rw, M, 10_400_000), "m122": poor(rw, M, 12_200_000),
        "t25": good(rw, T, 25_000_000), "h111": good(rw, H, 11_100_000, "Thanh Khê", 3),
        "l129": good(rw, L, 12_900_000, "Thanh Khê"),
    }
    rid = rw.request()
    return rid, rw.mr_of(rid), ids


def get_stock(app, rid, uid=RENTER_TG, **kw):
    return app.call("GET", STOCK + rid, uid=uid, **kw)


def stock_ok(app, rid, uid=RENTER_TG):
    status, body = get_stock(app, rid, uid)
    assert status == 200, (status, str(body)[:300])
    assert isinstance(body.get("items"), list), str(body)[:300]
    return body


def ask(app, rid, keys, uid=RENTER_TG):
    return app.call("POST", STOCK + rid + "/ask", uid=uid, body={"keys": list(keys)})


def prices(body):
    return [item["price_vnd"] for item in body["items"]]


def key_of(body, price):
    found = [item["key"] for item in body["items"] if item["price_vnd"] == price]
    assert len(found) == 1, f"expected one item at {price}, got {found}"
    return found[0]


def responses(rw, mr):
    """{broker_id: [listing ids]} of the proposals on this match request."""
    out = {}
    for row in rw.q("SELECT responder_broker_id, listing_ids FROM match_responses WHERE request_id=?", mr):
        out[row["responder_broker_id"]] = json.loads(row["listing_ids"] or "[]")
    return out


def web_urls(call):
    return [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]


# ---- photos: real dHash storage is tg_listings.photo_hashes = {photo url: 16 hex chars} (db.add_photo_hash) ----
PHOTO = ["0f0f0f0f0f0f0f0f", "ff00ff00ff00ff00", "123456789abcdef0", "fedcba9876543210", "a5a5a5a5c3c3c3c3"]   # far apart


def flip(hexhash, bits):
    """The same photo seen a little differently: exactly `bits` bits changed (Hamming distance = bits)."""
    value = int(hexhash, 16) ^ ((1 << bits) - 1)
    return f"{value:016x}"


def photos(rw, listing_id, *hashes):
    """Give the listing these dHashes (real storage column), one url per hash."""
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE tg_listings SET photo_hashes=? WHERE id=?",
                     (json.dumps({f"https://img.test/{listing_id}/{i}.jpg": h for i, h in enumerate(hashes)}), listing_id))
        conn.commit()
    return listing_id
