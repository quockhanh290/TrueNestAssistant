"""Durable usage counters for broker photo name bars."""
import datetime
from contextlib import closing

from .core import connect
from . import vntime


def migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS namebar_downloads ("
        "day TEXT NOT NULL, broker_id INTEGER NOT NULL, tier TEXT NOT NULL, "
        "style TEXT NOT NULL, brand INTEGER NOT NULL, n INTEGER NOT NULL, "
        "PRIMARY KEY(day, broker_id, tier, style, brand))"
    )


def record_download(broker_id, tier, style, brand):
    """Count a successful response; analytics must never break a download."""
    try:
        with closing(connect()) as conn:
            migrate(conn)
            conn.execute(
                "INSERT INTO namebar_downloads(day,broker_id,tier,style,brand,n) "
                "VALUES(?,?,?,?,?,1) ON CONFLICT(day,broker_id,tier,style,brand) "
                "DO UPDATE SET n=n+1",
                (vntime.today().isoformat(), broker_id, tier, style, 1 if brand else 0),
            )
            conn.commit()
    except Exception:
        return


def download_counts(days=30):
    try:
        days = max(1, int(days))
    except (TypeError, ValueError):
        days = 30
    start = (vntime.today() - datetime.timedelta(days=days - 1)).isoformat()
    try:
        with closing(connect()) as conn:
            migrate(conn)
            rows = conn.execute(
                "SELECT tier, COUNT(DISTINCT broker_id) brokers, SUM(n) downloads "
                "FROM namebar_downloads WHERE day>=? GROUP BY tier ORDER BY tier", (start,)
            ).fetchall()
        return [dict(row) for row in rows]
    except Exception:
        return []
