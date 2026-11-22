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
