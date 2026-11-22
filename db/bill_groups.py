"""Durable grouped receipt state.

The tables are deliberately created only by :func:`record_group`: old and
read-only databases must not be changed merely because billing state is read.
"""
from __future__ import annotations

import secrets
import sqlite3
from contextlib import closing

from .core import _now, connect
from .deal_source import deal_fee_vnd


_SCHEMA = """
CREATE TABLE IF NOT EXISTS bill_groups (
    id TEXT PRIMARY KEY,
    broker_id INTEGER NOT NULL,
    sent_at REAL NOT NULL,
    status TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS bill_group_deals (
    group_id TEXT NOT NULL REFERENCES bill_groups(id),
    deal_id TEXT NOT NULL,
    PRIMARY KEY (group_id, deal_id)
);
CREATE INDEX IF NOT EXISTS idx_bill_group_deal ON bill_group_deals(deal_id);
"""


def new_group_id():
    return "many:" + secrets.token_hex(6)


def _missing_table(exc):
    return isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc).lower()


def _group(conn, group_id):
    try:
        row = conn.execute("SELECT * FROM bill_groups WHERE id = ?", (group_id,)).fetchone()
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return None
        raise
    return dict(row) if row else None


def get_group(group_id, path=None):
    with closing(connect(path)) as conn:
        group = _group(conn, group_id)
        if not group:
            return None
        rows = conn.execute(
            "SELECT d.* FROM bill_group_deals bgd JOIN deals d ON d.id = bgd.deal_id "
            "WHERE bgd.group_id = ? ORDER BY d.closed_at, d.id", (group_id,)).fetchall()
        group["deals"] = [dict(row) for row in rows]
        return group


def open_group_for_deal(deal_id, path=None, conn=None):
    def query(target):
        try:
            row = target.execute(
                "SELECT bg.id FROM bill_groups bg JOIN bill_group_deals bgd ON bgd.group_id = bg.id "
                "WHERE bg.status = 'open' AND bgd.deal_id = ? LIMIT 1", (deal_id,)).fetchone()
        except sqlite3.OperationalError as exc:
            if _missing_table(exc):
                return None
            raise
        return row["id"] if row else None

    if conn is not None:
        return query(conn)
    with closing(connect(path)) as opened:
        return query(opened)


def _replace_open_groups(conn, deal_ids, now):
    """Replace groups touching *deal_ids* and unlock their other members."""
    if not deal_ids:
        return
    marks = ",".join("?" for _ in deal_ids)
    try:
        rows = conn.execute(
            f"SELECT DISTINCT bg.id FROM bill_groups bg JOIN bill_group_deals bgd ON bgd.group_id = bg.id "
            f"WHERE bg.status = 'open' AND bgd.deal_id IN ({marks})", tuple(deal_ids)).fetchall()
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return
        raise
    group_ids = [row["id"] for row in rows]
    if not group_ids:
        return
    group_marks = ",".join("?" for _ in group_ids)
    conn.execute(
        f"UPDATE bill_groups SET status = 'replaced' WHERE status = 'open' AND id IN ({group_marks})",
        tuple(group_ids))
    selected = set(deal_ids)
    members = conn.execute(
        f"SELECT DISTINCT deal_id FROM bill_group_deals WHERE group_id IN ({group_marks})",
        tuple(group_ids)).fetchall()
    other_ids = [row["deal_id"] for row in members if row["deal_id"] not in selected]
    if other_ids:
        other_marks = ",".join("?" for _ in other_ids)
        conn.execute(
            f"UPDATE deals SET bill_sent_at = NULL, updated_at = ? "
            f"WHERE paid = 0 AND id IN ({other_marks})", (now, *other_ids))


def set_single_sent(deal_id, sent_at, path=None):
    """Set one bill and replace any open group containing it atomically."""
    with closing(connect(path)) as conn:
        now = _now()
        cur = conn.execute(
            "UPDATE deals SET bill_sent_at = ?, updated_at = ? WHERE id = ? AND paid = 0",
            (sent_at, now, deal_id))
        if cur.rowcount == 1:
            _replace_open_groups(conn, [deal_id], now)
        conn.commit()
        return cur.rowcount == 1


def record_group(group_id, broker_id, sent_at, snapshots, path=None):
    """Record a delivered group; return True only when its snapshot still matches."""
    with closing(connect(path)) as conn:
        conn.executescript(_SCHEMA)
        conn.execute("BEGIN IMMEDIATE")
        now = _now()
        ids = [item["id"] for item in snapshots]
        rows = []
        if ids:
            marks = ",".join("?" for _ in ids)
            rows = conn.execute(f"SELECT * FROM deals WHERE id IN ({marks})", tuple(ids)).fetchall()
        by_id = {row["id"]: row for row in rows}
        valid = len(ids) == len(set(ids)) == len(rows)
        for item in snapshots:
            row = by_id.get(item["id"])
            valid = valid and bool(row) and row["broker_id"] == broker_id and not row["paid"]
            valid = valid and int(deal_fee_vnd(dict(row))) == int(item["fee"])
            valid = valid and row["bill_sent_at"] == item["bill_sent_at"]
        status = "open" if valid else "replaced"
        if valid:
            _replace_open_groups(conn, ids, now)
            marks = ",".join("?" for _ in ids)
            cur = conn.execute(
                f"UPDATE deals SET bill_sent_at = ?, updated_at = ? "
                f"WHERE paid = 0 AND id IN ({marks})", (sent_at, now, *ids))
            if cur.rowcount != len(ids):
                conn.rollback()
                return False
        conn.execute(
            "INSERT INTO bill_groups (id, broker_id, sent_at, status, created_at) VALUES (?,?,?,?,?)",
            (group_id, broker_id, sent_at, status, now))
        conn.executemany(
            "INSERT INTO bill_group_deals (group_id, deal_id) VALUES (?,?)",
            [(group_id, did) for did in ids])
        conn.commit()
        return valid


def decide_group(action, group_id, expected_sent_at=None, path=None):
    """Atomically confirm or reject every member of one open group."""
    with closing(connect(path)) as conn:
        group = _group(conn, group_id)
        if not group:
            return {"state": "not_found", "decided_now": False}
        if group["status"] != "open":
            return {"state": group["status"], "broker_id": group["broker_id"], "decided_now": False}
        if expected_sent_at is not None and group["sent_at"] != expected_sent_at:
            return {"state": "changed", "broker_id": group["broker_id"], "decided_now": False}
        rows = conn.execute(
            "SELECT bgd.deal_id, d.id, d.paid, d.bill_sent_at FROM bill_group_deals bgd "
            "LEFT JOIN deals d ON d.id = bgd.deal_id WHERE bgd.group_id = ?",
            (group_id,)).fetchall()
        if not rows or any(not row["id"] or row["paid"] or row["bill_sent_at"] != group["sent_at"]
                           for row in rows):
            return {"state": "changed", "broker_id": group["broker_id"], "decided_now": False}
        status = "confirmed" if action == "confirm" else "rejected"
        won = conn.execute(
            "UPDATE bill_groups SET status = ? WHERE id = ? AND status = 'open'", (status, group_id)).rowcount
        if won != 1:
            conn.rollback()
            latest = _group(conn, group_id) or {}
            return {"state": latest.get("status", "changed"), "broker_id": group["broker_id"],
                    "decided_now": False}
        ids = [row["id"] for row in rows]
        marks = ",".join("?" for _ in ids)
        now = _now()
        if action == "confirm":
            cur = conn.execute(
                f"UPDATE deals SET paid = 1, updated_at = ? WHERE paid = 0 "
                f"AND bill_sent_at = ? AND id IN ({marks})", (now, group["sent_at"], *ids))
        else:
            cur = conn.execute(
                f"UPDATE deals SET bill_sent_at = NULL, updated_at = ? WHERE paid = 0 "
                f"AND bill_sent_at = ? AND id IN ({marks})", (now, group["sent_at"], *ids))
        if cur.rowcount != len(ids):
            conn.rollback()
            return {"state": "changed", "broker_id": group["broker_id"], "decided_now": False}
        conn.commit()
        return {"state": status, "broker_id": group["broker_id"], "decided_now": True}


def waiting_groups(cutoff, path=None):
    """Open groups old enough for OPSACT, plus member ids to suppress as singles."""
    with closing(connect(path)) as conn:
        try:
            groups = conn.execute(
                "SELECT bg.id, bg.broker_id, bg.sent_at, COALESCE(SUM(d.fee_vnd), 0) AS fee "
                "FROM bill_groups bg JOIN bill_group_deals bgd ON bgd.group_id = bg.id "
                "JOIN deals d ON d.id = bgd.deal_id WHERE bg.status = 'open' AND bg.sent_at <= ? "
                "GROUP BY bg.id, bg.broker_id, bg.sent_at", (cutoff,)).fetchall()
            members = conn.execute(
                "SELECT bgd.deal_id FROM bill_groups bg JOIN bill_group_deals bgd ON bgd.group_id = bg.id "
                "WHERE bg.status = 'open'").fetchall()
        except sqlite3.OperationalError as exc:
            if _missing_table(exc):
                return [], set()
            raise
        return [dict(row) for row in groups], {row["deal_id"] for row in members}
