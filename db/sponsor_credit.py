"""Sponsored-listing credit ledger, holds, and manual top-ups."""
from __future__ import annotations

import sqlite3
from contextlib import closing

from .core import _now, connect


_SCHEMA = """
CREATE TABLE IF NOT EXISTS sponsor_credit_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id INTEGER NOT NULL,
    delta INTEGER NOT NULL CHECK(delta <> 0),
    kind TEXT NOT NULL CHECK(kind IN ('grant','topup','spend','adjust')),
    ref TEXT,
    actor TEXT,
    note TEXT,
    created_at REAL NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_sponsor_credit_kind_ref
    ON sponsor_credit_ledger(kind, ref) WHERE ref IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS sponsor_credit_ledger_no_update
BEFORE UPDATE ON sponsor_credit_ledger BEGIN
    SELECT RAISE(ABORT, 'sponsor_credit_ledger is append-only');
END;
CREATE TRIGGER IF NOT EXISTS sponsor_credit_ledger_no_delete
BEFORE DELETE ON sponsor_credit_ledger BEGIN
    SELECT RAISE(ABORT, 'sponsor_credit_ledger is append-only');
END;
CREATE TABLE IF NOT EXISTS sponsor_holds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER NOT NULL,
    broker_id INTEGER NOT NULL,
    listing_id INTEGER NOT NULL,
    offer_key TEXT,
    held_at REAL NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('held','spent','released')),
    settled_at REAL,
    reason TEXT,
    UNIQUE(request_id, broker_id)
);
CREATE TABLE IF NOT EXISTS sponsor_topups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_id INTEGER NOT NULL,
    amount_vnd INTEGER NOT NULL,
    credits INTEGER NOT NULL CHECK(credits > 0),
    price_vnd INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')),
    sent_at REAL NOT NULL,
    decided_at REAL,
    decided_by TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_sponsor_topup_pending
    ON sponsor_topups(broker_id) WHERE status = 'pending';
"""


def migrate(conn):
    conn.executescript(_SCHEMA)


def _row(row):
    return dict(row) if row is not None else None


def _total_conn(conn, broker_id):
    row = conn.execute(
        "SELECT COALESCE(SUM(delta), 0) AS n FROM sponsor_credit_ledger WHERE broker_id = ?",
        (broker_id,),
    ).fetchone()
    return int(row["n"])


def _held_conn(conn, broker_id):
    row = conn.execute(
        "SELECT COUNT(*) AS n FROM sponsor_holds WHERE broker_id = ? AND status = 'held'",
        (broker_id,),
    ).fetchone()
    return int(row["n"])


def total(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return _total_conn(conn, broker_id)
    except sqlite3.OperationalError:
        return 0


def held_count(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return _held_conn(conn, broker_id)
    except sqlite3.OperationalError:
        return 0


def available(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return _total_conn(conn, broker_id) - _held_conn(conn, broker_id)
    except sqlite3.OperationalError:
        return 0


def has_history(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT EXISTS(SELECT 1 FROM sponsor_credit_ledger WHERE broker_id = ?) "
                "OR EXISTS(SELECT 1 FROM sponsor_topups WHERE broker_id = ?) AS yes",
                (broker_id, broker_id),
            ).fetchone()
            return bool(row["yes"])
    except sqlite3.OperationalError:
        return False


def grant(broker_id, n, actor, note=None, ref=None, path=None):
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        raise ValueError("positive_credit")
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "INSERT INTO sponsor_credit_ledger (broker_id, delta, kind, ref, actor, note, created_at) "
            "VALUES (?, ?, 'grant', ?, ?, ?, ?)",
            (broker_id, n, ref, actor, note, _now()),
        )
        conn.commit()
        return {"id": cur.lastrowid, "broker_id": broker_id, "delta": n, "kind": "grant"}


def adjust(broker_id, delta, actor, note, path=None):
    if not isinstance(delta, int) or isinstance(delta, bool) or delta == 0:
        raise ValueError("nonzero_credit")
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if _total_conn(conn, broker_id) + delta < _held_conn(conn, broker_id):
            conn.rollback()
            raise ValueError("below_held")
        cur = conn.execute(
            "INSERT INTO sponsor_credit_ledger (broker_id, delta, kind, actor, note, created_at) "
            "VALUES (?, ?, 'adjust', ?, ?, ?)",
            (broker_id, delta, actor, note, _now()),
        )
        conn.commit()
        return {"id": cur.lastrowid, "broker_id": broker_id, "delta": delta, "kind": "adjust"}


def hold(request_id, broker_id, listing_id, offer_key=None, path=None):
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM sponsor_holds WHERE request_id = ? AND broker_id = ?",
            (request_id, broker_id),
        ).fetchone():
            conn.rollback()
            return {"ok": False, "reason": "already_held"}
        if _total_conn(conn, broker_id) - _held_conn(conn, broker_id) < 1:
            conn.rollback()
            return {"ok": False, "reason": "no_credit"}
        cur = conn.execute(
            "INSERT INTO sponsor_holds (request_id, broker_id, listing_id, offer_key, held_at, status) "
            "VALUES (?, ?, ?, ?, ?, 'held')",
            (request_id, broker_id, listing_id, offer_key, _now()),
        )
        conn.commit()
        return {"ok": True, "hold_id": cur.lastrowid}


def spend(hold_id, path=None):
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM sponsor_holds WHERE id = ?", (hold_id,)).fetchone()
        if not row or row["status"] != "held":
            conn.rollback()
            return {"ok": False, "reason": "not_held"}
        now = _now()
        conn.execute(
            "UPDATE sponsor_holds SET status = 'spent', settled_at = ? WHERE id = ? AND status = 'held'",
            (now, hold_id),
        )
        conn.execute(
            "INSERT INTO sponsor_credit_ledger (broker_id, delta, kind, ref, actor, created_at) "
            "VALUES (?, -1, 'spend', ?, 'system', ?)",
            (row["broker_id"], "hold:%s" % hold_id, now),
        )
        conn.commit()
        return {"ok": True, "hold_id": hold_id}


def release(hold_id, reason, path=None):
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "UPDATE sponsor_holds SET status = 'released', settled_at = ?, reason = ? "
            "WHERE id = ? AND status = 'held'",
            (_now(), reason, hold_id),
        )
        conn.commit()
        return {"ok": cur.rowcount == 1, "hold_id": hold_id}


def create_topup(broker_id, amount_vnd, credits, price_vnd, sent_at, path=None):
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            cur = conn.execute(
                "INSERT INTO sponsor_topups (broker_id, amount_vnd, credits, price_vnd, status, sent_at) "
                "VALUES (?, ?, ?, ?, 'pending', ?)",
                (broker_id, amount_vnd, credits, price_vnd, sent_at),
            )
        except sqlite3.IntegrityError:
            conn.rollback()
            return None
        conn.commit()
        return cur.lastrowid


def get_topup(topup_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return _row(conn.execute("SELECT * FROM sponsor_topups WHERE id = ?", (topup_id,)).fetchone())
    except sqlite3.OperationalError:
        return None


def pending_topup(broker_id, path=None):
    try:
        with closing(connect(path)) as conn:
            return _row(conn.execute(
                "SELECT * FROM sponsor_topups WHERE broker_id = ? AND status = 'pending'",
                (broker_id,),
            ).fetchone())
    except sqlite3.OperationalError:
        return None


def decide_topup(topup_id, action, expected_sent_at, actor, path=None):
    if action not in ("confirm", "reject"):
        raise ValueError("bad_action")
    wanted = "approved" if action == "confirm" else "rejected"
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM sponsor_topups WHERE id = ?", (topup_id,)).fetchone()
        if not row:
            conn.rollback()
            return {"state": "not_found", "decided_now": False, "broker_id": None, "credits": 0}
        base = {"broker_id": row["broker_id"], "credits": row["credits"]}
        if row["status"] != "pending":
            conn.rollback()
            return dict(base, state="already", decided_now=False, status=row["status"])
        if row["sent_at"] != expected_sent_at:
            conn.rollback()
            return dict(base, state="changed", decided_now=False)
        cur = conn.execute(
            "UPDATE sponsor_topups SET status = ?, decided_at = ?, decided_by = ? "
            "WHERE id = ? AND status = 'pending' AND sent_at = ?",
            (wanted, _now(), actor, topup_id, expected_sent_at),
        )
        if cur.rowcount != 1:
            conn.rollback()
            return dict(base, state="changed", decided_now=False)
        if wanted == "approved":
            conn.execute(
                "INSERT INTO sponsor_credit_ledger (broker_id, delta, kind, ref, actor, created_at) "
                "VALUES (?, ?, 'topup', ?, ?, ?)",
                (row["broker_id"], row["credits"], "topup:%s" % topup_id, actor, _now()),
            )
        conn.commit()
        return dict(base, state=wanted, decided_now=True)

