"""RENTMAP 08/12 (Khanh, lượt 2): the pin box uses the Google Maps JavaScript API (draggable map) while the monthly
free quota lasts; past it, or without a key, the page falls back to the signed static image.

The counter is the renter's own table (near_map_loads) in the renter database; a "month" is the Google billing month,
which resets on the 1st at 00:00 US/Pacific. One call of mode() = one map load the page is about to make."""
import os
from contextlib import closing
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from db import renter

PACIFIC = ZoneInfo("America/Los_Angeles")      # US/Pacific
DEFAULT_LIMIT = 9000                           # Google's free tier is 10,000 loads a month; keep a margin
LIMIT_ENV = "NEAR_MAP_MONTHLY_LIMIT"           # easy to change without a deploy of code
KEY_ENV = "GOOGLE_MAPS_JS_KEY"                 # the browser key for the JavaScript API; never the static-image key

_DDL = """CREATE TABLE IF NOT EXISTS near_map_loads (
    month TEXT PRIMARY KEY, loads INTEGER NOT NULL DEFAULT 0, updated_at REAL)"""


_DDL_SRC = """CREATE TABLE IF NOT EXISTS near_map_loads_src (
    month TEXT NOT NULL, source TEXT NOT NULL, loads INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (month, source))"""


def limit():
    try:
        value = int(os.environ.get(LIMIT_ENV, "") or DEFAULT_LIMIT)
    except ValueError:
        return DEFAULT_LIMIT
    return value if value >= 0 else DEFAULT_LIMIT


def month_key(now_ts):
    """'YYYY-MM' of the Pacific calendar month holding the timestamp (UTC seconds)."""
    return datetime.fromtimestamp(float(now_ts), timezone.utc).astimezone(PACIFIC).strftime("%Y-%m")


def used(now_ts, path=None):
    with closing(renter.connect(path)) as conn:
        conn.execute(_DDL)
        row = conn.execute("SELECT loads FROM near_map_loads WHERE month=?", (month_key(now_ts),)).fetchone()
    return int(row[0]) if row else 0


def used_by_source(now_ts, source, path=None):
    """MMAP 10/12: loads of this month that came from one page (e.g. "m_page"); the total above counts every source."""
    with closing(renter.connect(path)) as conn:
        conn.execute(_DDL_SRC)
        row = conn.execute("SELECT loads FROM near_map_loads_src WHERE month=? AND source=?",
                           (month_key(now_ts), str(source))).fetchone()
    return int(row[0]) if row else 0


def mode(now_ts, path=None, source=None):
    """{"mode": "dynamic", "key": ...} while this month's loads are under the limit (and counts this one), else
    {"mode": "static"}. No key in the environment: always static and nothing is counted.
    source (MMAP 10/12): a label ("m_page") also counted in near_map_loads_src; the cap stays one shared total."""
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        return {"mode": "static"}
    cap = limit()
    month = month_key(now_ts)
    with closing(renter.connect(path)) as conn:
        conn.execute(_DDL)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT loads FROM near_map_loads WHERE month=?", (month,)).fetchone()
        loads = int(row[0]) if row else 0
        if loads >= cap:
            conn.rollback()
            return {"mode": "static"}
        conn.execute("INSERT INTO near_map_loads(month, loads, updated_at) VALUES (?,1,?) "
                     "ON CONFLICT(month) DO UPDATE SET loads=loads+1, updated_at=excluded.updated_at",
                     (month, float(now_ts)))
        if source:
            conn.execute(_DDL_SRC)
            conn.execute("INSERT INTO near_map_loads_src(month, source, loads) VALUES (?,?,1) "
                         "ON CONFLICT(month, source) DO UPDATE SET loads=loads+1", (month, str(source)))
        conn.commit()
    return {"mode": "dynamic", "key": key}
