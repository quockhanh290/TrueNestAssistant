"""READMETER 06/12: how many API reads each broker account makes per UTC hour. Counts only: no content, no IP."""
from contextlib import closing

from .core import connect

KEEP_DAYS = 90


def migrate(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS read_counts (
        broker_id INTEGER NOT NULL, hour_start INTEGER NOT NULL, n INTEGER NOT NULL,
        PRIMARY KEY (broker_id, hour_start))""")


def get(broker_id, hour_start):
    with closing(connect()) as conn:
        row = conn.execute("SELECT n FROM read_counts WHERE broker_id = ? AND hour_start = ?",
                           (broker_id, hour_start)).fetchone()
    return int(row[0]) if row else 0


def save(items, prune_before=None):
    """items: iterable of (broker_id, hour_start, n); n is the absolute count for that hour (never lowers a stored one)."""
    with closing(connect()) as conn:
        conn.executemany(
            "INSERT INTO read_counts (broker_id, hour_start, n) VALUES (?,?,?) "
            "ON CONFLICT(broker_id, hour_start) DO UPDATE SET n = MAX(n, excluded.n)", list(items))
        if prune_before is not None:
            conn.execute("DELETE FROM read_counts WHERE hour_start < ?", (int(prune_before),))
        conn.commit()
