"""ADMINBROKERS lượt 3 (Khanh 05/12 + 06/12): «Không có căn hợp» on a TrueNest renter lead.

A broker who received a renter lead (send_queue kind ``renter_lead``, status ``sent``) can say he has no fitting home.
One row per (request, broker); a second tap records nothing new. The renter is told nothing (no outbox row, no status
change of the request). ``db.admin_brokers`` leaves a declined lead out of «Bỏ lỡ khách».

Shared by the broker bot (renter/feat_renter_dispatch.nofit_cb) and the mini app (POST /api/propose/<id>/decline).
"""
import sqlite3
from contextlib import closing

from .core import connect, _now

BUTTON_TEXT_VI = "Không có căn hợp"
# Khanh duyệt nguyên văn 06/12/2026 (môi giới chưa chọn xưng hô đọc «bạn», luật 05/12; anh/chị theo lựa chọn).
DONE_TEXT_VI = "Đã ghi: {pn} không có căn hợp khách này. Lần này không tính là bỏ lỡ khách."


def done_text(broker_id, path=None):
    from .brokers import broker_pronoun
    return DONE_TEXT_VI.format(pn=broker_pronoun(broker_id, path=path))
CALLBACK_PREFIX = "nofit:"

_SCHEMA = ("CREATE TABLE IF NOT EXISTS lead_declines ("
           "request_id TEXT NOT NULL, broker_id INTEGER NOT NULL, created_at REAL NOT NULL, "
           "PRIMARY KEY (request_id, broker_id))")


def ensure_table(conn):
    conn.execute(_SCHEMA)


def _lead_sent(conn, request_id, broker_id):
    try:
        return conn.execute(
            "SELECT 1 FROM send_queue WHERE kind = 'renter_lead' AND status = 'sent' "
            "AND request_id = ? AND broker_id = ? LIMIT 1", (request_id, int(broker_id))).fetchone() is not None
    except sqlite3.OperationalError:          # no outbox table (old or test database): nothing was sent
        return False


def can_decline(request_id, broker_id, path=None):
    """True when this broker was sent the lead of this request (only then is the button shown / accepted)."""
    if not request_id or broker_id is None:
        return False
    with closing(connect(path)) as conn:
        return _lead_sent(conn, str(request_id), broker_id)


def declined_on(conn, request_id, broker_id):
    """is_declined on an open connection (OFFERBAL 07/12: a new round does not send the lead again to him)."""
    try:
        return conn.execute("SELECT 1 FROM lead_declines WHERE request_id = ? AND broker_id = ?",
                            (str(request_id), int(broker_id))).fetchone() is not None
    except sqlite3.OperationalError:          # table made on the first tap
        return False


def is_declined(request_id, broker_id, path=None):
    if not request_id or broker_id is None:
        return False
    with closing(connect(path)) as conn:
        try:
            return conn.execute("SELECT 1 FROM lead_declines WHERE request_id = ? AND broker_id = ?",
                                (str(request_id), int(broker_id))).fetchone() is not None
        except sqlite3.OperationalError:      # table made on the first tap
            return False


def decline(request_id, broker_id, *, now=None, path=None):
    """Record «không có căn» for (request, broker).

    Returns {"ok": True, "already": bool} or {"ok": False, "reason": "not_lead"} when this broker never got the lead
    (another broker's button, a forged callback). Idempotent: the primary key keeps one row.
    """
    if not request_id or broker_id is None:
        return {"ok": False, "reason": "not_lead"}
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        if not _lead_sent(conn, str(request_id), broker_id):
            return {"ok": False, "reason": "not_lead"}
        ensure_table(conn)
        cur = conn.execute("INSERT OR IGNORE INTO lead_declines (request_id, broker_id, created_at) VALUES (?, ?, ?)",
                           (str(request_id), int(broker_id), float(now)))
        conn.commit()
        return {"ok": True, "already": cur.rowcount == 0}
