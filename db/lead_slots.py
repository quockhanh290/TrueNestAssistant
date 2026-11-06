"""Shared counting rules for renter lead-round slots."""
import sqlite3


def response_count(conn, request_id, *, include_renter_asked=False):
    """Count stored responses, optionally including stock-page asks.

    Older databases do not have ``renter_asked`` until their next migration;
    for those databases every stored response keeps its historical meaning.
    """
    if include_renter_asked:
        return conn.execute(
            "SELECT COUNT(*) FROM match_responses WHERE request_id=?",
            (request_id,)).fetchone()[0]
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM match_responses"
            " WHERE request_id=? AND COALESCE(renter_asked,0)=0",
            (request_id,)).fetchone()[0]
    except sqlite3.OperationalError as exc:
        if "no such column: renter_asked" not in str(exc):
            raise
        return conn.execute(
            "SELECT COUNT(*) FROM match_responses WHERE request_id=?",
            (request_id,)).fetchone()[0]
