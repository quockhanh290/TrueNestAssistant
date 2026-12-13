"""FLOWFIX-C (Khanh 29/11): tell the /s/ renter, in the renter bot, what the broker answered.

A renter who booked on the public page /s/<token> inside the renter bot's mini app has a signed Telegram id
(stored in share_bookings.renter_telegram_id). When the broker confirms, moves, declines, or the request
expires, one message goes to that renter through the existing renter queue (renter_message_queue), but only
when the bot can reach the person: Telegram refuses a bot that writes first, so the id must show a chat with
the renter bot (a request, an open draft, or an earlier message the bot sent them). Anyone else keeps the old
way: the /s/ page shows the newest state when it is opened again (booking-status by code).

Logic only (rules R24): no telegram, no HTTP. The sender is renter/feat_share_guest.py.
The text (a client-text map keyed by event, R13) is laid out in the sender: no broker text, no phone, only the area.
"""
import hashlib
import json
import sqlite3
from contextlib import closing

from .core import connect, _now
from .send_message import LANGS

KIND = "sharenotice:booking"        # not "notice:%", so renter_notify.outbox_batch never touches it
EVENTS = ("confirmed", "moved", "declined", "expired", "cancelled",
          "expired_late")   # VIEWFIX 12/12: closed long after its deadline (db.share.LATE_EXPIRE_NOTICE_APPROVED)
BATCH = 20

def chat_started(tg_id, path=None):
    """True when the renter bot can message this Telegram user: they pressed Start (WEBNOTIFY 12/12: the bot records
    every /start in renter_bot_starts), made a request, hold a draft, or the bot already sent them something."""
    if not tg_id:
        return False
    probes = ("SELECT 1 FROM renter_bot_starts WHERE renter_telegram_id=? LIMIT 1",
              "SELECT 1 FROM renter_requests WHERE renter_telegram_id=? LIMIT 1",
              "SELECT 1 FROM renter_drafts WHERE renter_telegram_id=? LIMIT 1",
              "SELECT 1 FROM renter_message_queue WHERE renter_telegram_id=? AND sent_at IS NOT NULL LIMIT 1")
    with closing(connect(path)) as conn:
        for sql in probes:
            try:
                if conn.execute(sql, (int(tg_id),)).fetchone():
                    return True
            except sqlite3.OperationalError as exc:
                if "no such table" not in str(exc).lower():
                    raise
    return False


def _language(conn, booking, token_lang):
    row = None
    try:
        row = conn.execute("SELECT language FROM renter_requests WHERE renter_telegram_id=?"
                           " ORDER BY created_at DESC LIMIT 1", (booking["renter_telegram_id"],)).fetchone()
    except sqlite3.OperationalError:
        pass
    lang = row[0] if row else None
    if lang in LANGS:
        return lang
    from .share import booking_language          # NOTICELANG 13/12: a link with lang "" falls back to the booking's consent_lang
    return booking_language(booking, {"lang": token_lang})


def enqueue(viewing_id, event, slot_at=None, now=None, path=None):
    """Queue ONE message for the /s/ renter behind this viewing. Returns the queue id, or None when there is
    no reachable renter (no booking, no Telegram id, never started the bot) or it was queued already."""
    if event not in EVENTS or not viewing_id:
        return None
    now = _now() if now is None else float(now)
    try:
        with closing(connect(path)) as conn:
            booking = conn.execute(
                "SELECT b.id,b.token,b.renter_telegram_id,b.consent_lang,p.lang AS page_lang FROM share_bookings b"
                " LEFT JOIN share_pages p ON p.token=b.token WHERE b.viewing_id=?"
                " ORDER BY b.created_at DESC LIMIT 1", (viewing_id,)).fetchone()
            if not booking or not booking["renter_telegram_id"]:
                return None
            booking = dict(booking)
            if not chat_started(booking["renter_telegram_id"], path):
                return None
            lang = _language(conn, booking, booking["page_lang"])
            qid = "rmq:gn:" + hashlib.sha1(
                f"{booking['id']}|{event}|{int(slot_at or 0)}".encode()).hexdigest()[:16]
            from renter import renter_notify          # quiet hours (the same ones the renter outbox keeps)
            when = renter_notify.quiet_until(now, path)
            made = conn.execute(
                "INSERT OR IGNORE INTO renter_message_queue"
                " (id,renter_telegram_id,request_id,kind,payload,created_at,next_try_at) VALUES (?,?,NULL,?,?,?,?)",
                (qid, booking["renter_telegram_id"], KIND,
                 json.dumps({"booking_id": booking["id"], "event": event, "slot_at": slot_at, "lang": lang}),
                 now, when))
            conn.commit()
            return qid if made.rowcount else None
    except sqlite3.OperationalError as exc:        # an old DB without the queue table: nothing to send through
        if "no such" in str(exc).lower():
            return None
        raise


def _still_true(conn, booking, payload):
    """The answer the message announces must still be the state of the booking when it goes out."""
    view = conn.execute("SELECT status,scheduled_at FROM viewings WHERE id=?", (booking["viewing_id"],)).fetchone()
    if not view or booking["renter_cancelled_at"] is not None:
        return False
    event = payload.get("event")
    if event in ("confirmed", "moved"):
        return view["status"] == "scheduled" and float(view["scheduled_at"] or 0) == float(payload.get("slot_at") or 0)
    if event in ("declined", "cancelled"):
        return view["status"] == "cancelled"
    if event in ("expired", "expired_late"):
        return booking["expired_at"] is not None
    return False


def due(now, path=None):
    """Messages ready to go: [{row, booking, payload}]. A message whose answer is out of date is dropped here."""
    now = float(now)
    out = []
    with closing(connect(path)) as conn:
        try:
            rows = [dict(r) for r in conn.execute(
                "SELECT * FROM renter_message_queue WHERE kind=? AND sent_at IS NULL AND failed_at IS NULL"
                " AND next_try_at<=? ORDER BY created_at,id LIMIT ?", (KIND, now, BATCH))]
        except sqlite3.OperationalError:
            return out
        for row in rows:
            payload = json.loads(row["payload"] or "{}")
            booking = conn.execute("SELECT * FROM share_bookings WHERE id=?", (payload.get("booking_id"),)).fetchone()
            if not booking or not _still_true(conn, dict(booking), payload):
                conn.execute("UPDATE renter_message_queue SET failed_at=? WHERE id=?", (now, row["id"]))
                continue
            out.append({"row": row, "booking": dict(booking), "payload": payload})
        conn.commit()
    return out
