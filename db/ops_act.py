"""Persistence for administrator action alerts."""
from contextlib import closing

from .core import connect


SCHEMA = """
CREATE TABLE IF NOT EXISTS ops_alerts (
 id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, signal TEXT, target TEXT,
 data TEXT, created_at REAL, notified_at REAL, status TEXT DEFAULT 'open',
 tried_at REAL, confirm_text TEXT, confirm_code TEXT, confirm_until REAL,
 decided_at REAL, actor_id INTEGER, action TEXT, acting_at REAL
);
CREATE TABLE IF NOT EXISTS ops_action_log (
 id INTEGER PRIMARY KEY, alert_id INTEGER, signal TEXT, target TEXT,
 action TEXT, actor_id INTEGER, at REAL, ok INTEGER, result TEXT
);
"""


def ensure_tables(path=None, conn=None):
    if conn is not None:
        conn.executescript(SCHEMA)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(ops_alerts)")}
        if "acting_at" not in columns:
            conn.execute("ALTER TABLE ops_alerts ADD COLUMN acting_at REAL")
        return
    with closing(connect(path)) as own:
        own.executescript(SCHEMA)
        columns = {row[1] for row in own.execute("PRAGMA table_info(ops_alerts)")}
        if "acting_at" not in columns:
            own.execute("ALTER TABLE ops_alerts ADD COLUMN acting_at REAL")
        own.commit()


def log_action(conn, alert_id, signal, target, action, actor_id, at, ok, result):
    conn.execute(
        "INSERT INTO ops_action_log (alert_id, signal, target, action, actor_id, at, ok, result) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (alert_id, signal, target, action, actor_id, at, 1 if ok else 0, result))


AREAS = ("security", "reliability", "money", "ai", "abuse", "data")
SIGNAL_AREA = {
    "ssh_login": "security", "ssh_password": "security", "webapp_dev": "security",
    "queue_stuck": "reliability", "web_slow": "reliability", "web_5xx": "reliability",
    "restore_fail": "reliability", "service_silent": "reliability",
    "bill_wait": "money", "premium_wait": "money", "premium_due": "money", "fee_overdue": "money",
    "deal_gap": "money", "deal_trace": "money", "price_drop": "money",
    "ai_spend": "ai", "ai_cap": "ai", "ai_new_broker": "ai", "ai_share": "ai",
    "spam_lock": "abuse", "report_fake": "abuse", "report_wait": "abuse",
    "kho_wait": "data", "photo_fail": "data",
    # turn 6 (spec-6): after the areas above, in this order
    "admin_stranger": "security", "login_probe": "security", "unlimited_changed": "security",
    "deploy_fail": "reliability", "ai_fail": "ai", "maps_usage": "money",
}


def _counter_day(now):
    from . import vntime
    return vntime.from_ts(now).date().isoformat()


def bump_counter(name, n=1, now=None, path=None):
    """Add n to today's (VN day) counter `name`. Creates the table when missing. Raises on a DB error: callers that
    must not break (geo.map_google) wrap it."""
    import time
    day = _counter_day(time.time() if now is None else now)
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (name, day))")
        conn.execute("INSERT INTO ops_counters (name, day, n) VALUES (?, ?, ?) "
                     "ON CONFLICT(name, day) DO UPDATE SET n = n + excluded.n", (name, day, n))
        conn.commit()


def get_counter(name, now=None, path=None):
    """Today's (VN day) count of `name`; 0 when the table or row is missing."""
    import time
    day = _counter_day(time.time() if now is None else now)
    with closing(connect(path)) as conn:
        try:
            row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?", (name, day)).fetchone()
        except Exception:
            return 0
    return int(row[0]) if row else 0


MARK_DAY = "mark"


def signal_mark(name, now=None, path=None):
    """DEALGAP (Khanh 01/12): the epoch second a signal family was switched on. The first call stores `now` and
    every later call returns that stored value (one row of ops_counters, day "mark"; no new table)."""
    import time
    stamp = int(time.time() if now is None else now)
    with closing(connect(path)) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS ops_counters (name TEXT NOT NULL, day TEXT NOT NULL, "
                     "n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (name, day))")
        conn.execute("INSERT OR IGNORE INTO ops_counters (name, day, n) VALUES (?, ?, ?)", (name, MARK_DAY, stamp))
        conn.commit()
        row = conn.execute("SELECT n FROM ops_counters WHERE name=? AND day=?", (name, MARK_DAY)).fetchone()
    return int(row[0])


def open_tasks(limit=3, path=None):
    """Open alerts, most urgent area first, then oldest, then id; a signal with no area comes after `data`."""
    rank = {area: i for i, area in enumerate(AREAS)}
    with closing(connect(path)) as conn:
        try:
            rows = [dict(r) for r in conn.execute("SELECT * FROM ops_alerts WHERE status='open'")]
        except Exception:
            return []          # table not created yet: no tasks
    rows.sort(key=lambda r: (rank.get(SIGNAL_AREA.get(r["signal"]), len(AREAS)), r["created_at"] or 0, r["id"]))
    return rows[:limit]
