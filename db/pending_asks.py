"""PENDSKIP (Khanh 04/12): one book of the questions the bot is waiting for a broker to answer.

Spec: docs/spec/pending-question-skip-2026-12-04.md section 3.1.  One row per open question; the
flows keep their own flags (awaiting, onboarding, same_post_sibling...), this book only drives
"ask again once after the next card", "left for later" and the Cần xem mark.  It lives in the DB so a
bot restart does not forget a question.

A row is open while closed_at and skipped_at are both NULL.  skip_how: button / auto_second_post /
auto_timeout.  `detail` is JSON private to the kind (fields still asked, the flag to restore...).
"""
from __future__ import annotations

import json
import time
from contextlib import closing, contextmanager

from .core import connect

KINDS = ("onboarding", "contact", "field", "dup", "sibling", "photo", "bundle", "cap")
SKIP_HOWS = ("button", "auto_second_post", "auto_timeout")


def migrate(conn) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS pending_asks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            broker_id INTEGER NOT NULL,
            channel TEXT NOT NULL DEFAULT 'telegram',
            kind TEXT NOT NULL,
            ref_id TEXT NOT NULL DEFAULT '',
            question_text TEXT NOT NULL,
            detail TEXT,
            asked_msg_id INTEGER,
            quote_msg_id INTEGER,
            asked_at REAL NOT NULL,
            reasked_at REAL,
            skipped_at REAL,
            closed_at REAL,
            skip_how TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_pending_asks_open
            ON pending_asks (broker_id, closed_at, skipped_at);
        """
    )


def _row(r) -> dict:
    out = dict(r)
    try:
        out["detail"] = json.loads(out.get("detail") or "{}")
    except (TypeError, ValueError):
        out["detail"] = {}
    return out


@contextmanager
def _conn():
    import sqlite3
    with closing(connect()) as conn:
        conn.row_factory = sqlite3.Row
        yield conn


def open_ask(broker_id, kind, question_text, *, ref_id="", channel="telegram", detail=None,
             asked_msg_id=None, quote_msg_id=None, asked_at=None) -> int:
    """Record one open question.  An open row of the same (broker, kind, ref) is replaced, so a question
    asked again by its own flow (next field group, next onboarding step) never stacks up."""
    if kind not in KINDS:
        raise ValueError(f"unknown pending ask kind: {kind}")
    now = time.time()
    with _conn() as conn:
        conn.execute(
            "UPDATE pending_asks SET closed_at=? WHERE broker_id=? AND kind=? AND ref_id=? "
            "AND closed_at IS NULL AND skipped_at IS NULL",
            (now, broker_id, kind, str(ref_id or "")))
        cur = conn.execute(
            "INSERT INTO pending_asks (broker_id, channel, kind, ref_id, question_text, detail, asked_msg_id,"
            " quote_msg_id, asked_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (broker_id, channel or "telegram", kind, str(ref_id or ""), question_text,
             json.dumps(detail or {}, ensure_ascii=False), asked_msg_id, quote_msg_id,
             now if asked_at is None else asked_at))
        conn.commit()
        return cur.lastrowid


def get(ask_id) -> dict | None:
    with _conn() as conn:
        r = conn.execute("SELECT * FROM pending_asks WHERE id=?", (ask_id,)).fetchone()
    return _row(r) if r else None


def open_asks(broker_id, kinds=None) -> list[dict]:
    """Open questions of one broker, oldest first."""
    sql = "SELECT * FROM pending_asks WHERE broker_id=? AND closed_at IS NULL AND skipped_at IS NULL"
    args = [broker_id]
    if kinds:
        sql += " AND kind IN (%s)" % ",".join("?" * len(kinds))
        args += list(kinds)
    with _conn() as conn:
        rows = conn.execute(sql + " ORDER BY asked_at, id", args).fetchall()
    return [_row(r) for r in rows]


def live_asks(broker_id, kinds) -> list[dict]:
    """Rows not closed yet (open, or left for later), oldest first."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_asks WHERE broker_id=? AND closed_at IS NULL AND kind IN (%s)"
            " ORDER BY asked_at, id" % ",".join("?" * len(kinds)), [broker_id, *kinds]).fetchall()
    return [_row(r) for r in rows]


def close(ask_id) -> bool:
    """Answered / no longer applies.  A row left for later is closed too (its Cần xem mark goes away)."""
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE pending_asks SET closed_at=? WHERE id=? AND closed_at IS NULL",
            (time.time(), ask_id))
        conn.commit()
        return cur.rowcount > 0


def close_kinds(broker_id, kinds) -> int:
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE pending_asks SET closed_at=? WHERE broker_id=? AND closed_at IS NULL AND skipped_at IS NULL"
            " AND kind IN (%s)" % ",".join("?" * len(kinds)),
            [time.time(), broker_id, *kinds])
        conn.commit()
        return cur.rowcount


def mark_reasked(ask_id, *, asked_msg_id=None, **detail) -> None:
    """The one reask went out.  `detail` keys (the reask text, the group key) are merged into `detail`."""
    with _conn() as conn:
        conn.execute("UPDATE pending_asks SET reasked_at=?, asked_msg_id=COALESCE(?, asked_msg_id) WHERE id=?",
                     (time.time(), asked_msg_id, ask_id))
        conn.commit()
    if detail:
        update_detail(ask_id, **detail)


def update_detail(ask_id, **values) -> None:
    with _conn() as conn:
        r = conn.execute("SELECT detail FROM pending_asks WHERE id=?", (ask_id,)).fetchone()
        if not r:
            return
        try:
            detail = json.loads(r["detail"] or "{}")
        except (TypeError, ValueError):
            detail = {}
        detail.update(values)
        conn.execute("UPDATE pending_asks SET detail=? WHERE id=?", (json.dumps(detail, ensure_ascii=False), ask_id))
        conn.commit()


def unskip(ask_id) -> bool:
    """«↩ Chọn lại» (BTNLOCK, 10 minutes): a question left for later by the button is open again."""
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE pending_asks SET skipped_at=NULL, skip_how=NULL WHERE id=? AND closed_at IS NULL"
            " AND skip_how='button'", (ask_id,))
        conn.commit()
        return cur.rowcount > 0


def due_reask(before) -> list[dict]:
    """K1: open rows never asked again whose question is older than `before` (epoch)."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_asks WHERE closed_at IS NULL AND skipped_at IS NULL AND reasked_at IS NULL"
            " AND asked_at <= ? ORDER BY broker_id, asked_at, id", (before,)).fetchall()
    return [_row(r) for r in rows]


def due_timeout(before) -> list[dict]:
    """K1: open rows asked again before `before` and still not answered."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_asks WHERE closed_at IS NULL AND skipped_at IS NULL AND reasked_at IS NOT NULL"
            " AND reasked_at <= ? ORDER BY broker_id, reasked_at, id", (before,)).fetchall()
    return [_row(r) for r in rows]


def by_reask_msg(broker_id, msg_id) -> dict | None:
    """The open question whose reask (C1) is the message `msg_id` (a reply quoting it answers that question)."""
    with _conn() as conn:
        r = conn.execute(
            "SELECT * FROM pending_asks WHERE broker_id=? AND asked_msg_id=? AND reasked_at IS NOT NULL"
            " AND closed_at IS NULL AND skipped_at IS NULL ORDER BY id DESC LIMIT 1", (broker_id, msg_id)).fetchone()
    return _row(r) if r else None


def skipped_rows(broker_id) -> list[dict]:
    """Questions left for later and not closed (the Cần xem mark), oldest first."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_asks WHERE broker_id=? AND skipped_at IS NOT NULL AND closed_at IS NULL"
            " AND ref_id != '' ORDER BY skipped_at, id", (broker_id,)).fetchall()
    return [_row(r) for r in rows]


def mark_skipped(ask_id, how) -> bool:
    """Left for later (K3: never asked again).  False when the row was no longer open."""
    if how not in SKIP_HOWS:
        raise ValueError(f"unknown skip_how: {how}")
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE pending_asks SET skipped_at=?, skip_how=? WHERE id=? AND closed_at IS NULL"
            " AND skipped_at IS NULL", (time.time(), how, ask_id))
        conn.commit()
        return cur.rowcount > 0


def skipped_refs(broker_id) -> dict:
    """{ref_id: skipped_at} of the questions left for later that are not closed: the Cần xem mark."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT ref_id, MAX(skipped_at) AS at FROM pending_asks WHERE broker_id=? AND skipped_at IS NOT NULL"
            " AND closed_at IS NULL AND ref_id != '' GROUP BY ref_id", (broker_id,)).fetchall()
    return {r["ref_id"]: r["at"] for r in rows}
