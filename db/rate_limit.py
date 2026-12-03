"""SIPLIMIT: sliding-window hit counters kept in SQLite so a public-page limit survives a restart.

One table ``rate_hits(bucket, key, ts)`` (wall-clock seconds). ``hit`` counts several keys of one bucket
together (e.g. share link + client IP); it returns True when allowed (and records the hit), False when any
key is at the limit (nothing recorded). Any DB error raises ``RateStoreError`` so the caller can fall back
to its in-memory counter instead of blocking the visitor.
"""
import threading
import time

from core.rate_window import SlidingWindow
from . import core as dbcore

_lock = threading.Lock()
_last_purge = {}
PURGE_EVERY = 600.0          # seconds between global sweeps per DB
KEEP_SECONDS = 86400.0       # rows older than this are never needed (the longest window is 1 hour)


class RateStoreError(Exception):
    pass


def migrate(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS rate_hits (
            bucket TEXT NOT NULL,
            key    TEXT NOT NULL,
            ts     REAL NOT NULL
        )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rate_hits ON rate_hits(bucket, key, ts)")


def hit(bucket, keys, limit, window, now=None, path=None):
    """True = allowed and counted; False = over the limit for any key. Raises RateStoreError on DB trouble."""
    now = time.time() if now is None else now
    keys = [str(k) for k in keys]
    try:
        conn = dbcore.connect(path)
        try:
            ident = path or dbcore.config.DB_PATH
            migrate(conn)                       # IF NOT EXISTS: cheap, and survives a recreated test DB
            with _lock:
                conn.execute("BEGIN IMMEDIATE")
                cutoff = now - window
                over = False
                for k in keys:
                    conn.execute("DELETE FROM rate_hits WHERE bucket=? AND key=? AND ts<=?", (bucket, k, cutoff))
                    n = conn.execute("SELECT COUNT(*) FROM rate_hits WHERE bucket=? AND key=? AND ts>?",
                                     (bucket, k, cutoff)).fetchone()[0]
                    if n >= limit:
                        over = True
                if not over:
                    conn.executemany("INSERT INTO rate_hits(bucket, key, ts) VALUES (?,?,?)",
                                     [(bucket, k, now) for k in keys])
                if now - _last_purge.get(ident, 0.0) > PURGE_EVERY:
                    conn.execute("DELETE FROM rate_hits WHERE ts<?", (now - KEEP_SECONDS,))
                    _last_purge[ident] = now
                conn.commit()
            return not over
        finally:
            conn.close()
    except Exception as exc:                      # noqa: BLE001 - caller falls back to RAM
        raise RateStoreError(str(exc)) from exc


def clear_bucket(prefix=None, path=None):
    """Delete stored hits (all, or buckets starting with ``prefix``). Never raises."""
    try:
        conn = dbcore.connect(path)
        try:
            migrate(conn)
            if prefix:
                conn.execute("DELETE FROM rate_hits WHERE bucket LIKE ?", (prefix + "%",))
            else:
                conn.execute("DELETE FROM rate_hits")
            conn.commit()
        finally:
            conn.close()
    except Exception:                             # noqa: BLE001
        pass


class PersistentWindow(SlidingWindow):
    """SlidingWindow whose counts live in the DB (same limit/window); falls back to RAM if the DB fails.
    ``now`` passed by callers (monotonic) is ignored for the DB: stored hits use wall-clock time."""

    def __init__(self, bucket, limit, window, max_keys=20000):
        super().__init__(limit, window, max_keys)
        self.bucket = bucket

    def hit(self, key, now):
        try:
            return hit(self.bucket, [key], self.limit, self.window)
        except RateStoreError:
            return super().hit(key, now)

    def clear(self):
        super().clear()
        clear_bucket(self.bucket)
