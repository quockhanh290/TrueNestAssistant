"""BOTLANG (Khanh 10/12): the lines of a bot message to an English broker that are still Vietnamese after translation.

Only a "shape" is stored (the line with numbers, links, names and quotes taken out, see tgkit.lang_shape), never the
text itself, so the table holds no client or broker data. One row per shape; count goes up each time it is seen."""
import time
from contextlib import closing

from .core import connect

_SQL = ("CREATE TABLE IF NOT EXISTS bot_lang_misses (shape TEXT PRIMARY KEY, kind TEXT, "
        "count INTEGER NOT NULL, first_at TEXT, last_at TEXT)")
KINDS = ("text", "button", "caption")


def migrate(conn):
    conn.execute(_SQL)


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


_UPSERT = ("INSERT INTO bot_lang_misses (shape, kind, count, first_at, last_at) VALUES (?,?,?,?,?) "
           "ON CONFLICT(shape) DO UPDATE SET count = count + excluded.count, last_at = excluded.last_at")


def record_many(items, path=None):
    """items: iterable of (shape, kind, n). One transaction: each shape's count goes up by n, last_at now."""
    now = _now()
    rows = [(sh, k if k in KINDS else "text", int(n), now, now) for sh, k, n in items]
    if not rows:
        return
    with closing(connect(path)) as conn:
        conn.execute(_SQL)
        conn.executemany(_UPSERT, rows)
        conn.commit()


def record_miss(shape, kind, path=None, n=1):
    """Add n sightings of this shape (UPSERT). kind: 'text' | 'button' | 'caption'."""
    record_many([(shape, kind, n)], path)


def list_misses(limit=100, path=None):
    """[(count, kind, shape, last_at)], the most frequent first."""
    with closing(connect(path)) as conn:
        conn.execute(_SQL)
        return [tuple(r) for r in conn.execute(
            "SELECT count, kind, shape, last_at FROM bot_lang_misses ORDER BY count DESC, last_at DESC LIMIT ?",
            (int(limit),))]
