"""SILENCE B1: one private notice per kind per broker per Vietnam day, kept in the DB so a restart does not repeat it."""
from contextlib import closing

from .core import connect


_DDL = ("CREATE TABLE IF NOT EXISTS group_notice_sent ("
        "broker_id INTEGER NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL, "
        "PRIMARY KEY(broker_id, kind))")


def migrate(conn):
    conn.execute(_DDL)


def claim(broker_id, kind, day, *, path=None):
    """True when this (broker, kind) has not been told on `day` (YYYY-MM-DD, Vietnam time); records it atomically."""
    with closing(connect(path)) as conn:
        conn.execute(_DDL)
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT day FROM group_notice_sent WHERE broker_id=? AND kind=?",
                           (int(broker_id), str(kind))).fetchone()
        if row and row[0] == day:
            conn.rollback()
            return False
        conn.execute("INSERT INTO group_notice_sent(broker_id,kind,day) VALUES (?,?,?) "
                     "ON CONFLICT(broker_id,kind) DO UPDATE SET day=excluded.day",
                     (int(broker_id), str(kind), day))
        conn.commit()
        return True
