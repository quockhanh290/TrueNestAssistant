"""Share pages, bookings, listing reports."""
from contextlib import closing
import datetime as _dt
import html
import logging
import uuid
import base64
import contextlib
import hashlib
import secrets
import sqlite3
import threading
import time

from .core import connect, _now, _migrate_listing_reports, _migrate_refresh_log
from . import vntime
import json
from .send_message import normalize_lang, client_pronoun



SHARE_TOKEN_BYTES = 9       # secrets.token_urlsafe(9) -> 12 chars


SHARE_TTL_DAYS = 30

def page_language(page, requested=None):
    """Choose a public page language without mutating the stored link."""
    from .send_message import LANGS
    if requested in LANGS:
        return requested
    stored = (page or {}).get("lang")
    return stored if stored in LANGS else "vi"

def booking_language(booking, page):
    """NOTICELANG 13/12: the language of anything written to the renter behind a booking. The link's own language when it
    has one; a link made from @bot pins none (lang ""), then the language the renter was viewing when they booked
    (share_bookings.consent_lang); else vi."""
    from .send_message import LANGS
    stored = (page or {}).get("lang")
    if stored in LANGS:
        return stored
    seen = (booking or {}).get("consent_lang")
    return seen if seen in LANGS else "vi"

def page_client_pronoun(page):
    client_id = (page or {}).get("client_id")
    if not client_id:
        return client_pronoun(None)
    from .clients import get_client
    return client_pronoun(get_client(client_id, broker_id=(page or {}).get("broker_id")))

from .brokers import pending_viewing_no_time_note
PENDING_VIEWING_NO_TIME_NOTE = pending_viewing_no_time_note()
PENDING_VIEWING_BOOKING_NOTE = "Đặt từ trang chia sẻ"


def annotate_same_building(items, listings):
    """Add the server-owned same-building hint to send-picker rows.

    ``listings`` is a mapping of listing id to the already-authorized listing
    row.  The UI only renders ``same_building_label``; it never decides which
    homes belong to the same building.
    """
    groups = {}
    for item in items or []:
        row = (listings or {}).get(item.get("id")) or {}
        building = str((row.get("parsed") or {}).get("building_name") or "").strip()
        if building:
            groups.setdefault(building.casefold(), []).append(item.get("id"))
    shared = {lid for ids in groups.values() if len(ids) >= 2 for lid in ids}
    return [dict(item, same_building_label="Cùng tòa với căn khác" if item.get("id") in shared else "")
            for item in (items or [])]


def prioritize_sent_listings(items, client, share_pages=()):
    """Put this client's most recently sent listings before other choices.

    The picker remains stable for rows that have never been sent.  The client
    record is the fast path; share pages are also consulted because sending an
    existing listing again must use the newest page timestamp.
    """
    if not client:
        return list(items or [])
    latest = {}
    for entry in client.get("sent_listings") or []:
        if isinstance(entry, dict) and entry.get("id"):
            latest[str(entry["id"])] = max(latest.get(str(entry["id"]), 0),
                                            float(entry.get("sent_at") or 0))
    for page in share_pages or ():
        stamp = float(page.get("created_at") or 0)
        for listing_id in page.get("listing_ids") or []:
            key = str(listing_id)
            latest[key] = max(latest.get(key, 0), stamp)
    if not latest:
        return list(items or [])
    position = {str(item.get("id")): i for i, item in enumerate(items or [])}
    return sorted(items or [], key=lambda item: (
        0 if str(item.get("id")) in latest else 1,
        -latest.get(str(item.get("id")), 0),
        position.get(str(item.get("id")), 0)))


def _gen_share_token(conn):
    """Unique 12-char URL-safe token (retries on collision)."""
    for _ in range(10):
        token = secrets.token_urlsafe(SHARE_TOKEN_BYTES)
        row = conn.execute(
            "SELECT 1 FROM share_pages WHERE token = ?", (token,)
        ).fetchone()
        if not row:
            return token
    raise RuntimeError("could not generate unique share token")


ORIGINS = ("client", "tg_send", "inline", "copy", "guest", "m_stock", "m_ask")   # LISTINGREPORT L1: roads that make a link


def clean_origin(origin):
    """A known road name, else None (an unknown value is stored as NULL, never an error)."""
    return origin if origin in ORIGINS else None


def create_share_page(broker_id, listing_ids, title="", client_id=None,
                      path=None, ttl_days=SHARE_TTL_DAYS, lang="vi",
                      prepared=False, origin=None):
    """Create a public share page. Returns the token. origin (LISTINGREPORT L1): the road that made the link."""
    title = (title or "").strip()[:100] or "Gợi ý nhà cho thuê"
    now = _now()
    conn = connect(path)
    try:
        token = _gen_share_token(conn)
        conn.execute(
            "INSERT INTO share_pages (token, broker_id, client_id,"
            " listing_ids, title, created_at, expires_at, lang, prepared_at,"
            " sent_confirmed_at, view_count, origin)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
            (token, broker_id, client_id,
             json.dumps(list(listing_ids or []), ensure_ascii=False),
             title or "", now, now + ttl_days * 86400,
             lang if lang == "" else normalize_lang(lang), now if prepared else None,
             None if prepared else now, clean_origin(origin)),
        )
        conn.commit()
        return token
    finally:
        conn.close()


def add_listings_to_share_page(token, broker_id, listing_ids, path=None):
    """Append listings (those not already there) to a live page of this broker; the link stays the same.
    False when the page is missing, cancelled, expired or not the broker's (the caller then starts a new page)."""
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT listing_ids, expires_at, cancelled_at FROM share_pages"
                           " WHERE token=? AND broker_id=?", (token, broker_id)).fetchone()
        if not row or row["cancelled_at"] or (row["expires_at"] and row["expires_at"] <= _now()):
            conn.rollback()
            return False
        try:
            have = json.loads(row["listing_ids"] or "[]")
        except (TypeError, ValueError):
            have = []
        merged = list(have) + [i for i in dict.fromkeys(listing_ids or []) if i not in have]
        if merged != have:
            conn.execute("UPDATE share_pages SET listing_ids=? WHERE token=? AND broker_id=?",
                         (json.dumps(merged, ensure_ascii=False), token, broker_id))
        conn.commit()
        return True


def confirm_prepared_share_page(token, broker_id, path=None):
    """Confirm one owned prepared share exactly once.

    Direct/legacy share pages are not confirmable through this path.  The
    conditional update is the idempotency boundary for Telegram callbacks.
    """
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT token,broker_id,client_id,listing_ids,lang,prepared_at,"
            " sent_confirmed_at FROM share_pages WHERE token=? AND broker_id=?",
            (token, broker_id),
        ).fetchone()
        if not row:
            return {"ok": False, "kind": "not_found"}
        if row["prepared_at"] is None:
            return {"ok": False, "kind": "not_prepared"}
        changed = False
        if row["sent_confirmed_at"] is None:
            cur = conn.execute(
                "UPDATE share_pages SET sent_confirmed_at=?"
                " WHERE token=? AND broker_id=? AND prepared_at IS NOT NULL"
                " AND sent_confirmed_at IS NULL",
                (_now(), token, broker_id),
            )
            changed = cur.rowcount > 0
            if changed:                      # SHAREFRESH: a confirmed send, counted once
                try:
                    from .listings import record_listings_shared
                    record_listings_shared(conn, broker_id, json.loads(row["listing_ids"] or "[]"), _now())
                except (TypeError, ValueError, sqlite3.OperationalError):
                    pass
            conn.commit()
        try:
            listing_ids = json.loads(row["listing_ids"] or "[]")
        except (TypeError, ValueError):
            listing_ids = []
        return {"ok": True, "changed": changed,
                "client_id": row["client_id"], "listing_ids": listing_ids,
                "lang": row["lang"]}


def mark_share_page_prepared(token, broker_id, path=None, origin=None):
    """Turn a newly composed owned page into an uncounted prepared page (origin: the road it now goes by, if given)."""
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE share_pages SET prepared_at=?, sent_confirmed_at=NULL,"
            " origin=COALESCE(?, origin)"
            " WHERE token=? AND broker_id=? AND prepared_at IS NULL",
            (_now(), clean_origin(origin), token, broker_id),
        )
        conn.commit()
        return cur.rowcount > 0


def get_share_page(token, path=None, bump_view=True):
    """Public share page by token. None if missing/expired.

    bump_view increments view_count (page render path only).
    """
    conn = connect(path)
    try:
        row = conn.execute(
            "SELECT * FROM share_pages WHERE token = ?", (token,)
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        if d["cancelled_at"] or (d["expires_at"] and d["expires_at"] <= _now()):
            return None
        if bump_view:
            conn.execute(
                "UPDATE share_pages SET view_count = view_count + 1"
                " WHERE token = ?",
                (token,),
            )
            conn.commit()
            d["view_count"] = (d["view_count"] or 0) + 1
        d["listing_ids"] = json.loads(d["listing_ids"] or "[]")
        return d
    finally:
        conn.close()


def list_share_pages(broker_id, path=None):
    """Broker's share pages, newest first."""
    conn = connect(path)
    try:
        rows = conn.execute(
            "SELECT * FROM share_pages WHERE broker_id = ?"
            " AND (prepared_at IS NULL OR sent_confirmed_at IS NOT NULL)"
            " ORDER BY created_at DESC",
            (broker_id,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["listing_ids"] = json.loads(d["listing_ids"] or "[]")
            out.append(d)
        return out
    finally:
        conn.close()


def earlier_listing_ids(page, path=None):
    """SENTALL 08/12: homes this broker sent the SAME client through OTHER /s/ links, newest link first, no repeats and
    none that is already on `page`. Links still counted: expired ones (their homes stay reachable here). Not counted:
    cancelled by the broker, and prepared links the broker never confirmed sending. A page with no client gives []."""
    if not page or not page.get("client_id"):
        return []
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT listing_ids FROM share_pages WHERE broker_id = ? AND client_id = ? AND token != ?"
            " AND cancelled_at IS NULL AND (prepared_at IS NULL OR sent_confirmed_at IS NOT NULL)"
            " ORDER BY created_at DESC, rowid DESC",
            (page["broker_id"], page["client_id"], page["token"])).fetchall()
    seen = {str(x) for x in page.get("listing_ids") or []}
    out = []
    for r in rows:
        for lid in json.loads(r["listing_ids"] or "[]"):
            if str(lid) not in seen:
                seen.add(str(lid))
                out.append(str(lid))
    return out


def get_share_page_any(token, path=None):
    """Return a link even when expired/cancelled (internal status only)."""
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM share_pages WHERE token = ?", (token,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["listing_ids"] = json.loads(d["listing_ids"] or "[]")
        return d


def session_token_usable(token, broker_id, client_id, listing_ids, path=None):
    """Return whether a composed page can be reused in this send session."""
    page = get_share_page_any(token, path=path)
    return bool(page and page.get("broker_id") == broker_id
                and page.get("client_id") == client_id
                and sorted(page.get("listing_ids") or []) == sorted(listing_ids or [])
                and not page.get("cancelled_at")
                and page.get("expires_at", 0) > _now())


def set_share_page_lang(token, lang, path=None):
    from .send_message import normalize_lang
    lang = normalize_lang(lang)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE share_pages SET lang = ? WHERE token = ?", (lang, token))
        conn.commit()


def cancel_share_page(token, broker_id, path=None):
    """Cancel a broker-owned public link but retain it for the retention job."""
    now = _now()
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE share_pages SET expires_at = ?, cancelled_at = ?"
            " WHERE token = ? AND broker_id = ? AND cancelled_at IS NULL",
            (now, now, token, broker_id),
        )
        conn.commit()
        return cur.rowcount == 1


def purge_expired_share_bookings(now=None, path=None):
    """Remove anonymous public bookings 90 days after their link expired."""
    cutoff = (now if now is not None else _now()) - 90 * 86400
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "DELETE FROM share_bookings WHERE token IN ("
            "SELECT token FROM share_pages WHERE expires_at <= ?"
            " AND client_id IS NULL)", (cutoff,))
        conn.commit()
        return cur.rowcount


CONTACT_CHANNELS = ("call", "zalo", "telegram", "whatsapp")
CONTACT_CHANNEL_LABEL = {"call": "Gọi", "zalo": "Zalo", "telegram": "Telegram", "whatsapp": "WhatsApp"}


def clean_contact_channel(value):
    """Channel the renter picked on /s/: missing is required, an unknown value is refused."""
    if value is None or value == "":
        return "channel_required"
    return value if value in CONTACT_CHANNELS else None


def _booking_code(booking_id, token):
    """Opaque 256-bit code derived from the booking's 192-bit random id; only its hash is stored."""
    raw = hashlib.sha256(f"truenest-booking-v1\0{token}\0{booking_id}".encode()).digest()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _booking_code_hash(code):
    return hashlib.sha256(str(code).encode()).hexdigest()


def _recent_duplicate_booking(conn, token, name, phone, listing_id, preferred_date):
    """The same person double-tapping: an identical booking stored in the last 60 seconds."""
    return conn.execute(
        "SELECT id FROM share_bookings WHERE token=? AND name=? AND phone=? "
        "AND COALESCE(listing_id,'')=COALESCE(?, '') "
        "AND COALESCE(preferred_date,'')=COALESCE(?, '') AND created_at >= ? LIMIT 1",
        (token, name or "", phone or "", listing_id, preferred_date or "", _now() - 60)).fetchone()


def create_share_booking(token, broker_id, name, phone, listing_id=None,
                         preferred_date="", note="", path=None, booking_id=None,
                         preferred_band=None, preferred_from=None,
                         contact_channel=None, viewing_id=None,
                         release_contact=False, return_code=False, renter_telegram_id=None,
                         consent_version=None, consent_at=None, consent_lang=None):
    """Viewing request from a public share page. Returns booking id."""
    conn = connect(path)
    try:
        previous = _recent_duplicate_booking(conn, token, name, phone, listing_id, preferred_date)
        if previous:
            result = {"booking_id": previous["id"],
                      "booking_code": _booking_code(previous["id"], token), "duplicate": True}
            return result if return_code else None
        bid = booking_id or "sb:" + secrets.token_hex(24)
        code = _booking_code(bid, token)
        created_at = _now()
        conn.execute(
            "INSERT INTO share_bookings (id, token, broker_id, listing_id,"
            " name, phone, preferred_date, note, status, created_at,"
            " preferred_band, preferred_from, contact_channel, viewing_id, contact_released_at, booking_code_hash,"
            " renter_telegram_id, consent_version, consent_at, consent_lang)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (bid, token, broker_id, listing_id, name or "", phone or "",
             preferred_date or "", note or "", created_at,
             preferred_band or None, preferred_from or None,
             contact_channel, viewing_id or None,
             created_at if release_contact else None, _booking_code_hash(code),
             int(renter_telegram_id) if renter_telegram_id else None,
             consent_version, consent_at, consent_lang),
        )
        conn.commit()
        result = {"booking_id": bid, "booking_code": code, "duplicate": False}
        return result if return_code else bid
    finally:
        conn.close()


def pending_viewing_time(preferred_date="", *, now=None, band=None):
    """Choose an end-client booking time using Vietnam wall-clock time.

    With a real band (morning/afternoon/evening) and a date, the time is the first valid hour
    of that band on that day (viewing_bands.first_valid_hour); the broker picks the real hour.
    """
    from . import viewing_bands, vntime
    now = now or vntime.now()
    try:
        day = _dt.date.fromisoformat(preferred_date) if preferred_date else None
    except (TypeError, ValueError):
        day = None
    if day is not None and band in viewing_bands.BANDS:
        hour = viewing_bands.first_valid_hour(day, band, now)
        if hour is not None:
            return vntime.to_ts(_dt.datetime.combine(
                day, _dt.time(hour), tzinfo=vntime.VN_TZ))
    return None


def _renter_client_for_broker(broker_id, telegram_user_id, path=None):
    """Most recent active client linked to this renter-bot user and this broker."""
    if telegram_user_id is None:
        return None
    try:
        with closing(connect(path)) as conn:
            row = conn.execute(
                "SELECT c.id FROM renter_contact_intents i"
                " JOIN renter_requests r ON r.id=i.request_id"
                " JOIN clients c ON c.id=i.client_id AND c.broker_id=i.broker_id"
                " WHERE r.renter_telegram_id=? AND i.broker_id=?"
                " AND i.client_id IS NOT NULL AND TRIM(i.client_id)<>''"
                " AND c.status NOT IN ('rented','cancelled')"
                " ORDER BY i.created_at DESC, i.rowid DESC LIMIT 1",
                (telegram_user_id, broker_id),
            ).fetchone()
        return row["id"] if row else None
    except sqlite3.OperationalError:
        return None


def _resolve_booking_client(page, name, phone, path=None, telegram_user_id=None):
    """Which broker client is this /s/ renter? Never creates one.

    One definition for booking and for the open-booking check: the client the page was sent to;
    else the broker's visible client with the same canonical number; else a duplicate-client match
    (number, then name). Returns (client_id or None, contact_open, client_cancelled)."""
    from . import client_rules, clients
    broker_id = page["broker_id"]
    if page.get("client_id"):
        client = clients.get_client(page["client_id"], path=path, broker_id=broker_id)
        if client and client.get("id"):
            return client["id"], True, bool(client.get("status") == "cancelled")
    open_client = client_rules.find_open_share_client_by_phone(broker_id, phone, path=path)
    if open_client:
        return open_client["id"], True, False
    renter_client_id = _renter_client_for_broker(
        broker_id, telegram_user_id, path=path)
    if renter_client_id:
        return renter_client_id, True, False
    matches = client_rules.find_duplicate_clients(broker_id, phone, name)
    if matches:
        return matches[0]["id"], False, False
    return None, False, False


def _booking_state(row, now):
    """pending / confirmed / expired / declined / cancelled for one share_bookings+viewings row."""
    from listings import write_core
    status, notes = row["viewing_status"], row.get("viewing_notes") or ""
    if row.get("renter_cancelled_at") is not None:
        return "cancelled"
    if row.get("expired_at") is not None or (status == "pending" and now > _booking_deadline(row)):
        return "expired"
    own = row.get("listing_state")       # BOOKALL: the answer for THIS home inside a visit
    if status in ("scheduled", "done") and own == "no":
        return "declined"
    if status == "scheduled" and own == "pending":
        return "pending"            # a home added to a visit that is already fixed waits for its own answer
    if status in ("scheduled", "done") or write_core.NO_SHOW_NOTE in notes:
        return "confirmed"
    if status == "pending":
        return "pending"
    if write_core.EXPIRED_NOTE in notes:
        return "expired"
    if write_core.DECLINE_NOTE in notes:
        return "declined"
    if row.get("confirmed_at") is not None:
        return "cancelled"
    return "declined"


def open_booking_for(page, name, phone, listing_id, path=None, now=None,
                     telegram_user_id=None):
    """Khanh 24/11: one open booking per renter per listing. Returns the open booking row or None.

    Open = waiting for the broker, or confirmed and not yet viewed. Cancelled, expired, declined and
    viewed bookings never block. Looks the renter up without creating anything."""
    if not listing_id:
        return None
    client_id, _, _ = _resolve_booking_client(
        page, name, phone, path=path, telegram_user_id=telegram_user_id)
    if not client_id:
        return None
    now = _now() if now is None else float(now)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT b.*,v.status AS viewing_status,v.scheduled_at,v.notes AS viewing_notes,x.state AS listing_state"
            " FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
            " LEFT JOIN viewing_listings x ON x.viewing_id=b.viewing_id AND x.listing_id=b.listing_id"
            " WHERE b.broker_id=? AND b.listing_id=? AND v.client_id=?"
            " AND v.status IN ('pending','scheduled') AND b.renter_cancelled_at IS NULL",
            (page["broker_id"], listing_id, client_id)).fetchall()
    for row in rows:
        row = dict(row)
        if _booking_state(row, now) in ("pending", "confirmed"):
            return row
    return None


OTHER_PHONE_NOTE = "khách để lại số"


def _other_phone_note(broker_id, client_id, phone, contact_open, path=None):
    """Khanh 24/11: a known client typed a number different from the profile's -> the profile keeps its own
    number and this note carries the new one. "" when unknown client, no profile number, or same number."""
    from . import client_rules, clients
    if not (contact_open and client_id):
        return ""
    client = clients.get_client(client_id, path=path, broker_id=broker_id) or {}
    have = client_rules.canonical_phone(client.get("phone") or "")
    typed = client_rules.canonical_phone(phone)
    if not have or not typed or have == typed:
        return ""
    return f"{OTHER_PHONE_NOTE} {typed}"


def find_mergeable_viewing(conn, broker_id, client_id, preferred_date, band):
    """BOOKALL 08/12: the open /s/ viewing of this client on the same day and part of the day, or None.

    A guest who books more homes later (same broker, same client, same day, same morning/afternoon/evening) joins
    the visit that is waiting or already fixed; another day or another part of the day is a visit of its own."""
    from . import viewing_bands
    if not (client_id and preferred_date and band in viewing_bands.BANDS):
        return None
    rows = conn.execute(
        "SELECT * FROM viewings v WHERE broker_id=? AND client_id=? AND status IN ('pending','scheduled')"
        " AND preferred_band=? AND EXISTS (SELECT 1 FROM share_bookings b WHERE b.viewing_id=v.id)"
        " ORDER BY created_at", (broker_id, client_id, band)).fetchall()
    for row in rows:
        day = _dt.datetime.fromtimestamp(float(row["scheduled_at"]), vntime.VN_TZ).date().isoformat()
        if day == preferred_date:
            return dict(row)
    return None


def booking_pending_viewing(page, booking_id, name, phone, listing_id=None,
                            preferred_date="", client_note="", path=None, now=None,
                            preferred_band=None, telegram_user_id=None,
                            listing_ids=None, token=None, booking_ids=None):
    """Create the pending viewing for one accepted public booking (or join it to the guest's open visit).

    BOOKALL 08/12: listing_ids = several homes of one booking -> ONE viewing.  With a token the same guest's open
    visit of that day and part of the day takes the homes instead (result merged=True, viewing_id = that visit,
    added_listing_ids = homes that joined; they start as "pending" even in a visit already fixed)."""
    from . import client_rules, clients, vntime
    from listings import write_core
    broker_id = page["broker_id"]
    clock_now = now or vntime.now()
    from . import viewing_bands
    band = preferred_band if preferred_band in viewing_bands.BANDS else None
    ids = list(dict.fromkeys(x for x in (listing_ids or ([listing_id] if listing_id else [])) if x))
    scheduled_at = pending_viewing_time(preferred_date, now=clock_now, band=band)
    if scheduled_at is None:
        return {"ok": False, "kind": "band_required", "viewing_id": None}
    if refusal := write_core.viewing_time_refusal(
            scheduled_at, now=vntime.to_ts(clock_now)):
        # Khanh 05/12: the guest never reads the broker-addressed sentence; /s/ words it
        # itself (webapp.share._share_booking_error, client pronoun).
        return {**{k: v for k, v in refusal.items() if k != "text_vi"}, "viewing_id": None}
    client_id, contact_open, client_cancelled = _resolve_booking_client(
        page, name, phone, path=path, telegram_user_id=telegram_user_id)
    if not client_id:
        client_id = clients.create_client(broker_id, name=name, phone=phone, path=path,
                                          client_source="share_booking", source_listing_id=listing_id)
        with closing(connect(path)) as conn:
            conn.execute("UPDATE clients SET phone_hidden=1 WHERE id=?", (client_id,))
            conn.commit()
    other_phone = _other_phone_note(broker_id, client_id, phone, contact_open, path=path)
    if token and ids and band and preferred_date:
        merged = _merge_into_open_viewing(
            broker_id, client_id, preferred_date, band, ids, booking_ids, path=path)
        if merged is not None:
            if not merged.get("ok"):
                return merged
            return {**merged, "client_cancelled": client_cancelled, "client_id": client_id,
                    "contact_open": contact_open, "other_phone_note": other_phone}
    notes = "\n".join(x for x in (
        PENDING_VIEWING_BOOKING_NOTE,
        (client_note or "").strip(),
        other_phone,
        pending_viewing_no_time_note(broker_id),
    ) if x)
    result = write_core.schedule_viewing(
        broker_id, client_id=client_id, listing_ids=ids,
        scheduled_at=scheduled_at, notes=notes,
        status="pending", allow_cancelled=True)
    if band and result.get("ok") and result.get("viewing_id"):
        from . import viewings
        viewings.update_viewing(result["viewing_id"], path=path, preferred_band=band)
    if result.get("ok") and result.get("viewing_id") and booking_ids:
        with closing(connect(path)) as conn:
            for lid, bid in booking_ids.items():
                conn.execute("UPDATE viewing_listings SET source_booking_id=? WHERE viewing_id=? AND listing_id=?",
                             (bid, result["viewing_id"], lid))
            conn.commit()
    return {**result, "client_cancelled": client_cancelled,
            "client_id": client_id, "contact_open": contact_open,
            "other_phone_note": other_phone}


def _merge_into_open_viewing(broker_id, client_id, preferred_date, band, ids, booking_ids, path=None):
    """One transaction: find the guest's open visit of that day/band and add the homes.  None = nothing to join.
    A refusal dict when a home is unusable or the visit would pass VIEWING_MAX_LISTINGS."""
    from listings import write_core
    from . import viewing_listings
    with closing(connect(path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            target = find_mergeable_viewing(conn, broker_id, client_id, preferred_date, band)
            if not target:
                conn.rollback()
                return None
            if any(not write_core.gate.usable_listing(broker_id, lid) for lid in ids):
                conn.rollback()
                return {"ok": False, "kind": "not_found", "viewing_id": None}
            added = viewing_listings.add_listings(conn, target["id"], ids, booking_ids)
            if added is None:
                conn.rollback()
                return {"ok": False, "kind": "too_many_listings", "field": "listing_ids",
                        "reason": "out_of_range", "viewing_id": None}
            released = conn.execute(
                "SELECT 1 FROM share_bookings WHERE viewing_id=? AND contact_released_at IS NOT NULL LIMIT 1",
                (target["id"],)).fetchone()
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    return {"ok": True, "kind": "merged", "merged": True, "viewing_id": target["id"],
            "viewing_status": target["status"], "added_listing_ids": added,
            "contact_released": bool(released), "status": target["status"]}


_BOOKING_LOCKS = {}
_BOOKING_LOCKS_GUARD = threading.Lock()
BOOKING_LOCK_WAIT = 10.0
BOOKING_LOCK_STALE = 60.0


def _booking_lock(broker_id, listing_id):
    """First-layer in-process lock; the SQLite row lock provides cross-process exclusion."""
    with _BOOKING_LOCKS_GUARD:
        return _BOOKING_LOCKS.setdefault((broker_id, listing_id or ""), threading.Lock())


def _acquire_booking_db_lock(broker_id, listing_id, path=None):
    """Acquire a short-lived SQLite row lock, returning its key and random owner."""
    lock_key = f"{broker_id}|{listing_id or ''}"
    owner = secrets.token_hex(16)
    deadline = time.monotonic() + max(0.0, float(BOOKING_LOCK_WAIT))
    stale_after = float(BOOKING_LOCK_STALE)
    while True:
        acquired = False
        try:
            with closing(connect(path)) as conn:
                conn.execute("PRAGMA busy_timeout=50")
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    now = time.time()
                    conn.execute(
                        "DELETE FROM share_booking_locks WHERE lock_key=? AND locked_at < ?",
                        (lock_key, now - stale_after),
                    )
                    conn.execute(
                        "INSERT INTO share_booking_locks(lock_key, owner, locked_at) VALUES (?,?,?)",
                        (lock_key, owner, now),
                    )
                    conn.commit()
                    acquired = True
                except (sqlite3.IntegrityError, sqlite3.OperationalError):
                    conn.rollback()
                finally:
                    conn.execute("PRAGMA busy_timeout=5000")
        except sqlite3.OperationalError:
            acquired = False
        if acquired:
            return lock_key, owner
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        time.sleep(min(0.05, remaining))


def _release_booking_db_lock(lock_key, owner, path=None):
    """Release only the SQLite lock row owned by this call."""
    with closing(connect(path)) as conn:
        conn.execute(
            "DELETE FROM share_booking_locks WHERE lock_key=? AND owner=?",
            (lock_key, owner),
        )
        conn.commit()


def create_share_booking_with_pending(page, token, name, phone, listing_id=None,
                                      preferred_date="", note="", path=None,
                                      preferred_band=None, preferred_from=None,
                                      contact_channel=None, telegram_user_id=None,
                                      consent_version=None, consent_at=None, consent_lang=None,
                                      listing_ids=None):
    """Persist a public booking and its pending viewing as one operation.

    BOOKALL 08/12: listing_ids (list, at most VIEWING_MAX_LISTINGS) books several homes at once into ONE viewing,
    one share_bookings row per home; a later booking of the same guest, day and part of the day joins that viewing.
    listing_id (one home, or none) keeps the old shape of the answer.

    The open-booking check and create step run under SQLite-backed locks per (broker, listing) and one per
    (broker, guest number, day, part of the day), so concurrent webapp processes cannot both pass the check nor
    both open a viewing for the same visit."""
    ids = list(dict.fromkeys(x for x in (listing_ids or ([listing_id] if listing_id else [])) if x))
    if not ids:
        keys = [(listing_id or "")]
    else:
        from . import client_rules
        merge_key = "merge|%s|%s|%s" % (client_rules.canonical_phone(phone), preferred_date or "", preferred_band or "")
        keys = [merge_key] + sorted(ids)
    with contextlib.ExitStack() as stack:
        held = []
        for key in keys:
            stack.enter_context(_booking_lock(page["broker_id"], key))
        try:
            for key in keys:
                db_lock = _acquire_booking_db_lock(page["broker_id"], key, path=path)
                if db_lock is None:
                    return {"ok": False, "pending": {"kind": "booking_busy"}, "booking_id": None}
                held.append(db_lock)
            if not ids:
                return _create_share_booking_with_pending(
                    page, token, name, phone, listing_id, preferred_date, note, path,
                    preferred_band, preferred_from, contact_channel, telegram_user_id,
                    consent_version, consent_at, consent_lang)
            return _create_share_bookings_with_pending(
                page, token, name, phone, ids, preferred_date, note, path,
                preferred_band, preferred_from, contact_channel, telegram_user_id,
                consent_version, consent_at, consent_lang)
        finally:
            for db_lock in reversed(held):
                _release_booking_db_lock(*db_lock, path=path)


def _create_share_bookings_with_pending(page, token, name, phone, ids, preferred_date="", note="", path=None,
                                        preferred_band=None, preferred_from=None,
                                        contact_channel=None, telegram_user_id=None,
                                        consent_version=None, consent_at=None, consent_lang=None):
    from listings import write_core
    from . import viewing_listings
    if len(ids) > write_core.VIEWING_MAX_LISTINGS:
        return {"ok": False, "pending": {"kind": "too_many_listings", "field": "listing_ids",
                                         "reason": "out_of_range"}, "booking_id": None}
    # Same person tapping twice within 60 s keeps the old answer (duplicate:true) for the homes already booked.
    with closing(connect(path)) as conn:
        twins = {lid: _recent_duplicate_booking(conn, token, name, phone, lid, preferred_date) for lid in ids}
    fresh = [lid for lid in ids if not twins[lid]]
    if not fresh:
        again = twins[ids[0]]
        return {"ok": True, "duplicate": True, "pending": {"kind": "duplicate"},
                "booking_id": again["id"], "booking_code": _booking_code(again["id"], token)}
    ids = fresh
    for lid in ids:
        if open_booking_for(page, name, phone, lid, path=path, telegram_user_id=telegram_user_id):
            return {"ok": False, "pending": {"kind": "booking_exists", "listing_id": lid}, "booking_id": None}
    booking_ids = {lid: "sb:" + secrets.token_hex(24) for lid in ids}
    pending = booking_pending_viewing(
        page, booking_ids[ids[0]], name, phone, listing_id=ids[0],
        preferred_date=preferred_date, client_note=note, path=path,
        preferred_band=preferred_band, telegram_user_id=telegram_user_id,
        listing_ids=ids, token=token, booking_ids=booking_ids)
    if not pending.get("ok"):
        return {"ok": False, "pending": pending, "booking_id": None}
    if pending.get("other_phone_note"):
        note = "\n".join(x for x in ((note or "").strip(), pending["other_phone_note"]) if x)
    release = bool(pending.get("contact_open") or pending.get("contact_released"))
    created = []
    try:
        for lid in ids:
            stored = create_share_booking(
                token, page["broker_id"], name, phone, listing_id=lid,
                preferred_date=preferred_date, note=note, path=path,
                booking_id=booking_ids[lid], preferred_band=preferred_band,
                preferred_from=preferred_from, contact_channel=contact_channel,
                viewing_id=pending.get("viewing_id"), release_contact=release, return_code=True,
                renter_telegram_id=telegram_user_id, consent_version=consent_version,
                consent_at=consent_at, consent_lang=consent_lang)
            if not stored.get("duplicate"):
                created.append({"booking_id": stored["booking_id"], "booking_code": stored["booking_code"],
                                "listing_id": lid})
    except Exception:
        _undo_new_bookings(pending, created, ids, path)
        raise
    if not created:
        _undo_new_bookings(pending, created, ids, path)
        return {"ok": True, "duplicate": True, "pending": {"kind": "duplicate"},
                "booking_id": twins[ids[0]]["id"] if twins.get(ids[0]) else None,
                "booking_code": ""}
    if release:
        # Khanh 24/11: giu so cu — chi ghi so khach go khi ho so chua co so (so khac da vao ghi chu).
        with closing(connect(path)) as conn:
            conn.execute(
                "UPDATE clients SET phone=CASE WHEN ? THEN clients.phone ELSE ? END, phone_hidden=0"
                " WHERE id=? AND broker_id=?",
                (1 if pending.get("other_phone_note") else 0, phone,
                 pending.get("client_id"), page["broker_id"]),
            )
            conn.commit()
    return {"ok": True, "booking_id": created[0]["booking_id"], "booking_code": created[0]["booking_code"],
            "bookings": created, "viewing_id": pending.get("viewing_id"), "merged": bool(pending.get("merged")),
            "added_listing_ids": [c["listing_id"] for c in created], "pending": pending}


def _undo_new_bookings(pending, created, ids, path=None):
    """A booking failed half way: the rows made so far and the viewing (or the homes that joined one) go away."""
    from . import viewing_listings, viewings
    with closing(connect(path)) as conn:
        for item in created:
            conn.execute("DELETE FROM share_bookings WHERE id=?", (item["booking_id"],))
        conn.commit()
    vid = pending.get("viewing_id")
    if not vid:
        return
    if pending.get("merged"):
        for lid in pending.get("added_listing_ids") or []:
            viewing_listings.drop_listing(vid, lid, "gone", path=path)
    else:
        viewings.delete_viewing(vid, path=path)


def _create_share_booking_with_pending(page, token, name, phone, listing_id=None,
                                       preferred_date="", note="", path=None,
                                       preferred_band=None, preferred_from=None,
                                       contact_channel=None, telegram_user_id=None,
                                       consent_version=None, consent_at=None, consent_lang=None):
    booking_id = "sb:" + secrets.token_hex(24)
    # Same person tapping twice within 60 s keeps the old answer (duplicate:true); only then block.
    with closing(connect(path)) as conn:
        again = _recent_duplicate_booking(conn, token, name, phone, listing_id, preferred_date)
    if again:
        return {"ok": True, "duplicate": True, "pending": {"kind": "duplicate"},
                "booking_id": again["id"], "booking_code": _booking_code(again["id"], token)}
    if open_booking_for(
            page, name, phone, listing_id, path=path,
            telegram_user_id=telegram_user_id):
        return {"ok": False, "pending": {"kind": "booking_exists"}, "booking_id": None}
    pending = booking_pending_viewing(
        page, booking_id, name, phone, listing_id=listing_id,
        preferred_date=preferred_date, client_note=note, path=path,
        preferred_band=preferred_band, telegram_user_id=telegram_user_id)
    if not pending.get("ok"):
        return {"ok": False, "pending": pending, "booking_id": None}
    if pending.get("other_phone_note"):
        note = "\n".join(x for x in ((note or "").strip(), pending["other_phone_note"]) if x)
    try:
        stored = create_share_booking(
            token, page["broker_id"], name, phone, listing_id=listing_id,
            preferred_date=preferred_date, note=note, path=path,
            booking_id=booking_id, preferred_band=preferred_band,
            preferred_from=preferred_from, contact_channel=contact_channel,
            viewing_id=pending.get("viewing_id"),
            release_contact=bool(pending.get("contact_open")), return_code=True,
            renter_telegram_id=telegram_user_id, consent_version=consent_version,
            consent_at=consent_at, consent_lang=consent_lang)
    except Exception:
        from . import viewings
        viewings.delete_viewing(pending["viewing_id"], path=path)
        raise
    if stored.get("duplicate"):
        from . import viewings
        viewings.delete_viewing(pending["viewing_id"], path=path)
        return {"ok": True, "duplicate": True, "pending": {"kind": "duplicate"},
                "booking_id": stored["booking_id"], "booking_code": stored["booking_code"]}
    if pending.get("contact_open"):
        # Khanh 24/11: giu so cu — chi ghi so khach go khi ho so chua co so (so khac da vao ghi chu).
        with closing(connect(path)) as conn:
            conn.execute(
                "UPDATE clients SET phone=CASE WHEN ? THEN clients.phone ELSE ? END, phone_hidden=0"
                " WHERE id=? AND broker_id=?",
                (1 if pending.get("other_phone_note") else 0, phone,
                 pending.get("client_id"), page["broker_id"]),
            )
            conn.commit()
    return {"ok": True, "booking_id": stored["booking_id"],
            "booking_code": stored["booking_code"], "pending": pending}


def contact_view(row):
    """Broker-facing contact fields of a booking row: number hidden until contact_released_at is set.

    Rows without the column (very old reads) count as released, like the migration does."""
    from .client_rules import mask_phone
    from .reply_log import mask_phones
    phone = str(row.get("phone") or "")
    hidden = bool(phone) and "contact_released_at" in row and row.get("contact_released_at") is None
    view = {"phone": mask_phone(phone) if hidden else phone, "phone_hidden": hidden,
            "contact_channel": row.get("contact_channel") or "call"}
    if hidden and isinstance(row.get("note"), str):
        view["note"] = mask_phones(row["note"])
    return view


def get_share_booking(booking_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM share_bookings WHERE id=?", (booking_id,)).fetchone()
        return dict(row) if row else None


NUDGE_AFTER_SECONDS = 2 * 3600             # BOOKALL 08/12: 2 AWAKE hours (was 6 wall-clock hours); see viewing_listings
NUDGE_MAX_AGE_SECONDS = 48 * 3600          # older pending bookings are not chased (first deploy must not flood)
EXPIRE_NOTICE_MAX_AGE = 48 * 3600
# VIEWFIX 12/12 (Khanh «Báo cả hai bên»): a visit closed MORE than EXPIRE_NOTICE_MAX_AGE after its deadline (the job
# was not running) used to be cancelled in silence. It is now always logged and told to ops in one line per run;
# the broker and the renter are told with the new words (renter/feat_renter_dispatch.py LATE_EXPIRED_TEXT vi/en by
# broker_lang, renter/feat_share_guest.py LATE_EXPIRED_HEAD by the renter's language). Khanh approved the words 12/12
# (via coordinator); this replaces the 24/11 Q4-A «close without a message». False = log + ops only.
LATE_EXPIRE_NOTICE_APPROVED = True
# Q4-A 24/11 kept (no flood on a deploy day): only a visit that crossed the 48-hour line within the last
# LATE_NOTICE_WINDOW gets the late notice; older ones close silently and only count in the ops line.
LATE_NOTICE_WINDOW = 24 * 3600


def _late_expire_report(late):
    """Log every visit closed late and tell ops once (booking code + broker id + date, never the renter's phone)."""
    log = logging.getLogger(__name__)
    for row in late:
        log.warning("share booking %s (broker %s) expired %.0f h after its deadline; closed late",
                    row["booking_code"], row["broker_id"], row["late_hours"])
    lines = ", ".join(f"{r['booking_code']} (môi giới {r['broker_id']}, ngày {r['day']})" for r in late[:10])
    more = f" và {len(late) - 10} lịch khác" if len(late) > 10 else ""
    n_told = sum(1 for r in late if r.get("told"))
    told = f"đã báo môi giới và khách {n_told} lịch, {len(late) - n_told} lịch không báo ai"
    try:
        from tgkit import admin_notify
        admin_notify.send_sync(f"⌛ {len(late)} lịch xem quá hạn hơn 48 giờ đã tự hủy, {told}: {lines}{more}.",
                               via="ops")
    except Exception:  # noqa: BLE001 - telling ops never stops the expiry job
        log.warning("late share booking expiry: ops alert not sent", exc_info=True)


def queue_share_booking_nudges(now, path=None):
    """Q5 (23/11/2026, BOOKALL 08/12): one reminder to the broker for the homes of a /s/ visit still waiting after
    2 awake hours (the broker's night window 23:00-06:00 does not count).

    Homes are grouped by viewing: ONE send_queue row "share_booking_nudge" per viewing (request_id = the first waiting
    booking), and nudged_at is stamped on every booking it covers, so a home is never reminded twice. Quiet hours are
    the broker's own (send_queue.send_due); the text and the pending check are made when it is sent. Returns how many
    reminders were queued."""
    from . import send_queue, viewing_listings
    now = float(now)
    with closing(connect(path)) as conn:
        waiting = conn.execute(
            "SELECT b.id, b.broker_id, b.viewing_id, b.listing_id, b.name, b.created_at FROM share_bookings b"
            " JOIN viewings v ON v.id = b.viewing_id"
            " LEFT JOIN viewing_listings x ON x.viewing_id=b.viewing_id AND x.listing_id=b.listing_id"
            " WHERE b.nudged_at IS NULL AND b.expired_at IS NULL AND b.renter_cancelled_at IS NULL"
            " AND (v.status = 'pending' OR (v.status = 'scheduled' AND x.state = 'pending'))"
            " AND b.created_at >= ? ORDER BY b.created_at, b.id", (now - NUDGE_MAX_AGE_SECONDS,)).fetchall()
    groups = {}
    for row in waiting:
        groups.setdefault(row["viewing_id"], []).append(dict(row))
    made = 0
    for viewing_id, items in groups.items():
        # due once the OLDEST waiting home has waited 2 awake hours
        if viewing_listings.awake_deadline(items[0]["created_at"], NUDGE_AFTER_SECONDS) > now:
            continue
        first = items[0]
        send_queue.enqueue("share_booking_nudge", first["id"], first["broker_id"],
                           {"booking_id": first["id"], "viewing_id": viewing_id,
                            "listing_id": first["listing_id"], "name": first["name"],
                            "listing_ids": [i["listing_id"] for i in items if i["listing_id"]]},
                           now=now, path=path)
        with closing(connect(path)) as conn:
            conn.executemany("UPDATE share_bookings SET nudged_at = ? WHERE id = ?",
                             [(now, i["id"]) for i in items])
            conn.commit()
        made += 1
    return made


def booking_still_pending(booking_id, path=None):
    """True while this /s/ booking still waits for the broker: its visit is pending, or its home was added to a fixed
    visit and has no answer yet."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT b.*,v.status AS viewing_status,v.scheduled_at,x.state AS listing_state FROM share_bookings b"
            " JOIN viewings v ON v.id = b.viewing_id"
            " LEFT JOIN viewing_listings x ON x.viewing_id=b.viewing_id AND x.listing_id=b.listing_id"
            " WHERE b.id = ? AND (v.status = 'pending' OR (v.status='scheduled' AND x.state='pending'))",
            (booking_id,)).fetchone()
    if not row or row["expired_at"] is not None or row["renter_cancelled_at"] is not None:
        return False
    if row["viewing_status"] == "scheduled":
        return True
    return _now() <= _booking_deadline(dict(row))


def expire_share_bookings(now, path=None):
    """Close pending /s/ viewings after their band deadline; enqueue at most one recent notice."""
    from . import send_queue
    from listings import write_core
    now = float(now)
    with closing(connect(path)) as conn:
        rows = [dict(r) for r in conn.execute(
            "SELECT b.*,v.status AS viewing_status,v.scheduled_at,v.notes AS viewing_notes"
            " FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
            " WHERE b.expired_at IS NULL AND v.status='pending'").fetchall()]
    expired = 0
    late = []
    for row in rows:
        deadline = _booking_deadline(row)
        if now <= deadline:
            continue
        with closing(connect(path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            fresh = conn.execute("SELECT status,notes FROM viewings WHERE id=?", (row["viewing_id"],)).fetchone()
            if not fresh or fresh["status"] != "pending":
                conn.rollback()
                continue
            notes = [x for x in str(fresh["notes"] or "").splitlines() if x.strip()]
            if write_core.EXPIRED_NOTE not in notes:
                notes.append(write_core.EXPIRED_NOTE)
            conn.execute("UPDATE viewings SET status='cancelled',notes=? WHERE id=? AND status='pending'",
                         ("\n".join(notes), row["viewing_id"]))
            conn.execute("UPDATE share_bookings SET expired_at=? WHERE id=? AND expired_at IS NULL",
                         (now, row["id"]))
            conn.commit()
        if now - deadline <= EXPIRE_NOTICE_MAX_AGE:
            send_queue.enqueue("share_booking_expired", row["id"], row["broker_id"],
                               {"booking_id": row["id"]}, now=now, path=path)
            from . import share_guest
            share_guest.enqueue(row["viewing_id"], "expired", now=now, path=path)   # FLOWFIX-C: the renter too
        else:
            day = f"{_dt.datetime.fromtimestamp(float(row.get('scheduled_at') or deadline), vntime.VN_TZ):%d/%m}"
            told = LATE_EXPIRE_NOTICE_APPROVED and now - deadline <= EXPIRE_NOTICE_MAX_AGE + LATE_NOTICE_WINDOW
            late.append({"booking_code": row["id"], "broker_id": row["broker_id"], "day": day,
                         "late_hours": (now - deadline) / 3600, "told": told})
            if told:
                send_queue.enqueue("share_booking_expired", row["id"], row["broker_id"],
                                   {"booking_id": row["id"], "late": True, "day": day}, now=now, path=path)
                from . import share_guest
                share_guest.enqueue(row["viewing_id"], "expired_late", slot_at=row.get("scheduled_at"),
                                    now=now, path=path)
        expired += 1
    if late:
        _late_expire_report(late)
    return expired


def booking_for_viewing(viewing_id, path=None):
    if not viewing_id:
        return None
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT * FROM share_bookings WHERE viewing_id=? ORDER BY created_at DESC LIMIT 1",
                           (viewing_id,)).fetchone()
        return dict(row) if row else None


def hidden_contact_viewing_ids(viewing_ids, path=None):
    """Which of these viewings still hide a /s/ renter's number (booking not released yet)."""
    ids = [v for v in (viewing_ids or []) if v]
    if not ids:
        return set()
    marks = ",".join("?" for _ in ids)
    with closing(connect(path)) as conn:
        rows = conn.execute(
            f"SELECT DISTINCT viewing_id FROM share_bookings WHERE contact_released_at IS NULL"
            f" AND viewing_id IN ({marks})", ids).fetchall()
    return {r[0] for r in rows}


def hidden_contact_client_ids(broker_id, path=None):
    with closing(connect(path)) as conn:
        rows = conn.execute("SELECT id FROM clients WHERE broker_id=? AND phone_hidden=1", (broker_id,)).fetchall()
    return {r[0] for r in rows}


def release_share_contact(viewing_id, now=None, path=None):
    """Open the number of the /s/ booking behind this viewing (broker confirmed or moved it).

    Writes contact_released_at only while it is empty, so a second tap keeps the first time."""
    if not viewing_id:
        return 0
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        cur = conn.execute(
            "UPDATE share_bookings SET contact_released_at=? WHERE viewing_id=? AND contact_released_at IS NULL",
            (now, viewing_id))
        if cur.rowcount:
            conn.execute("UPDATE clients SET phone_hidden=0 WHERE id=("
                         "SELECT client_id FROM viewings WHERE id=?)", (viewing_id,))
        conn.commit()
        return cur.rowcount


def mark_share_confirmed(viewing_id, now=None, path=None, listing_id=None):
    """Record the latest broker confirmation/reschedule for the renter status clock.

    BOOKALL: listing_id limits it to the booking of that one home (a home answered on its own); without it every
    booking of the visit whose home is not turned down gets the time."""
    with closing(connect(path)) as conn:
        if listing_id:
            cur = conn.execute("UPDATE share_bookings SET confirmed_at=? WHERE viewing_id=? AND listing_id=?",
                               (_now() if now is None else now, viewing_id, listing_id))
        else:
            cur = conn.execute(
                "UPDATE share_bookings SET confirmed_at=? WHERE viewing_id=? AND NOT EXISTS ("
                "SELECT 1 FROM viewing_listings x WHERE x.viewing_id=share_bookings.viewing_id"
                " AND x.listing_id=share_bookings.listing_id AND x.state IN ('no','pending'))",
                (_now() if now is None else now, viewing_id))
        conn.commit()
        return cur.rowcount


def revoke_share_contact(viewing_id, now=None, path=None):
    """Hide a released /s/ contact only when it was hidden before broker confirmation."""
    if not viewing_id:
        return False
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT b.id,b.created_at,b.contact_released_at,v.client_id FROM share_bookings b"
            " JOIN viewings v ON v.id=b.viewing_id WHERE b.viewing_id=?", (viewing_id,)).fetchone()
        if not row or row["contact_released_at"] is None:
            return False
        # A known/client-bound renter was open from creation; confirming did not change this timestamp.
        if float(row["contact_released_at"]) == float(row["created_at"]):
            return False
        conn.execute("UPDATE share_bookings SET contact_released_at=NULL WHERE id=?", (row["id"],))
        other = conn.execute(
            "SELECT 1 FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
            " WHERE v.client_id=? AND b.id<>? AND b.contact_released_at IS NOT NULL LIMIT 1",
            (row["client_id"], row["id"])).fetchone()
        if not other:
            conn.execute("UPDATE clients SET phone_hidden=1 WHERE id=?", (row["client_id"],))
        conn.commit()
        return True


STATUS_TEXT_KEYS = {"pending": "r_bk_pending", "confirmed": "r_bk_confirmed",
                    "declined": "r_bk_declined", "cancelled": "r_bk_cancelled",
                    "expired": "r_bk_expired"}
CALL_BUTTON_AFTER_SECONDS = 3600
CALL_QUIET_HOURS = (23, 6)


def call_button_at(confirmed_at):
    """Add one contact-hour, counting only 06:00-23:00 Vietnam time (settings CALL_QUIET_START/END)."""
    from . import settings
    quiet_from, quiet_to = int(settings.get("CALL_QUIET_START")), int(settings.get("CALL_QUIET_END"))
    current = _dt.datetime.fromtimestamp(float(confirmed_at), vntime.VN_TZ)
    remaining = CALL_BUTTON_AFTER_SECONDS
    while remaining:
        if current.hour < quiet_to:
            current = current.replace(hour=quiet_to, minute=0, second=0, microsecond=0)
        elif current.hour >= quiet_from:
            current = (current + _dt.timedelta(days=1)).replace(hour=quiet_to, minute=0, second=0, microsecond=0)
        end = current.replace(hour=quiet_from, minute=0, second=0, microsecond=0)
        usable = max(0, (end - current).total_seconds())
        if remaining <= usable:
            current += _dt.timedelta(seconds=remaining)
            remaining = 0
        else:
            remaining -= usable
            current = (current + _dt.timedelta(days=1)).replace(hour=quiet_to, minute=0, second=0, microsecond=0)
    return current.timestamp()


def _booking_deadline(row):
    from . import viewing_bands
    band = row.get("preferred_band")
    if band in viewing_bands.BANDS and row.get("preferred_date"):
        return viewing_bands.band_deadline_ts(row["preferred_date"], band)
    return float(row.get("scheduled_at") or 0)


def _booking_by_code(token, code, path=None):
    if not isinstance(token, str) or not isinstance(code, str) or not code:
        return None
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT b.*,v.status AS viewing_status,v.scheduled_at,v.notes AS viewing_notes,x.state AS listing_state"
            " FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
            " LEFT JOIN viewing_listings x ON x.viewing_id=b.viewing_id AND x.listing_id=b.listing_id"
            " JOIN share_pages p ON p.token=b.token"
            " WHERE b.token=? AND b.booking_code_hash=? AND p.expires_at>?",
            (token, _booking_code_hash(code), _now())).fetchone()
    return dict(row) if row else None


def page_closed_by_group_gate(page, path=None):
    """REMINDGATE2b (Khanh 06/12): the /s/ page of a broker outside the test group shows the existing «not found»
    screen and takes no booking. No exception, not even for a renter who already booked a viewing on it.
    Switch off -> never closed."""
    if not page:
        return False
    from . import group_status
    return page.get("broker_id") in group_status.renter_excluded(path)


def booking_status(token, code, now=None, path=None):
    """Public, privacy-safe state for exactly one opaque booking code."""
    row = _booking_by_code(token, code, path=path)
    if not row:
        return None
    now = _now() if now is None else float(now)
    state = _booking_state(row, now)
    fixed = float(row["scheduled_at"]) if state == "confirmed" else None
    call_after = call_button_at(row["confirmed_at"]) if state == "confirmed" and row.get("confirmed_at") else None
    show_call = state in ("declined", "expired") or bool(
        state == "confirmed" and call_after and now + 1 >= call_after)
    can_cancel = state == "pending" or (state == "confirmed" and now < float(row["scheduled_at"] or 0))
    out = {"state": state, "listing_id": row.get("listing_id"), "scheduled_at": fixed,
           "call_after": call_after, "show_call": show_call, "can_cancel": can_cancel}
    if state == "pending":   # SCARD2 12/12: the renter's own day + part of day (hour = the band's first, as booked)
        out["pending_at"] = float(row["scheduled_at"]) if row.get("scheduled_at") else None
        out["band"] = row.get("preferred_band") or ""
    # BOOKALL 08/12: still waiting for the broker after 2 AWAKE hours (the broker's night window does not count);
    # the /s/ page uses it to offer the broker's direct contact.  late_at = when it turned late.
    if state == "pending":
        from . import viewing_listings
        started = row.get("created_at") or now
        out["late_at"] = viewing_listings.awake_deadline(started)
        out["late"] = now >= out["late_at"]
    else:
        out["late"], out["late_at"] = False, None
    return out


def cancel_booking_by_code(token, code, now=None, path=None):
    """Cancel one public booking as its renter; all revocation rules remain in close_viewing."""
    row = _booking_by_code(token, code, path=path)
    if not row:
        return {"error": "not_found"}
    now = _now() if now is None else float(now)
    if row.get("renter_cancelled_at") is not None:
        return {"ok": True, "state": "cancelled"}
    state = booking_status(token, code, now=now, path=path)["state"]
    if state == "confirmed" and now >= float(row.get("scheduled_at") or 0):
        return {"error": "too_late"}
    if state not in ("pending", "confirmed"):
        return {"error": "not_cancellable"}
    from listings import write_core
    from . import send_queue, viewing_listings
    live = [r["listing_id"] for r in viewing_listings.rows(row["viewing_id"], path=path) if r["state"] != "no"]
    if row.get("listing_id") in live and len(live) > 1:
        # BOOKALL 08/12: the guest drops ONE home; the visit and the other homes stay. Only the last home closes it.
        viewing_listings.drop_listing(row["viewing_id"], row["listing_id"], "gone", path=path)
        with closing(connect(path)) as conn:
            conn.execute("UPDATE share_bookings SET renter_cancelled_at=? WHERE id=?", (now, row["id"]))
            conn.commit()
        # rides the share_booking_created door (its sender builds the text at send time): "dropped" selects B07
        send_queue.enqueue("share_booking_created", "drop:" + row["id"], row["broker_id"],
                           {"booking_id": row["id"], "viewing_id": row["viewing_id"],
                            "listing_id": row["listing_id"], "dropped": True}, now=now, path=path)
        return {"ok": True, "state": "cancelled", "viewing_kept": True}
    result = write_core.close_viewing(row["broker_id"], row["viewing_id"], "cancelled", origin="renter")
    if not result.get("ok"):
        return {"error": "not_cancellable"}
    with closing(connect(path)) as conn:
        conn.execute("UPDATE share_bookings SET renter_cancelled_at=? WHERE id=?",
                     (now, row["id"]))
        conn.commit()
    return {"ok": True, "state": "cancelled"}


def client_contact_channel(client_id, path=None):
    """Channel of the newest /s/ booking behind this client's viewings (call when none)."""
    with closing(connect(path)) as conn:
        row = conn.execute(
            "SELECT b.contact_channel FROM share_bookings b JOIN viewings v ON v.id=b.viewing_id"
            " WHERE v.client_id=? ORDER BY b.created_at DESC LIMIT 1", (client_id,)).fetchone()
    return (row[0] if row and row[0] else "call")


def channel_link(channel, phone):
    """URL button for the channel the renter picked (None for call: Telegram buttons cannot open tel:)."""
    import re as _re
    phone = str(phone or "")
    digits = _re.sub(r"\D", "", phone)
    if not digits:
        return None
    if phone.startswith("+"):
        intl = digits
    elif digits.startswith("0"):
        intl = "84" + digits[1:]
    else:
        intl = digits
    foreign = phone.startswith("+") and not intl.startswith("84")
    if channel == "zalo" and not foreign:
        return "https://zalo.me/" + (digits if digits.startswith("0") else "0" + intl[2:])
    if channel == "whatsapp":
        return "https://wa.me/" + intl
    if channel == "telegram":
        return "https://t.me/+" + intl
    return None


def released_contact_for_viewing(viewing_id, path=None):
    """{name, phone, contact_channel, link} once the booking's number is open, else None."""
    booking = booking_for_viewing(viewing_id, path=path)
    if not booking or booking.get("contact_released_at") is None or not booking.get("phone"):
        return None
    channel = booking.get("contact_channel") or "call"
    return {"name": booking.get("name") or "", "phone": booking["phone"], "contact_channel": channel,
            "link": channel_link(channel, booking["phone"])}


def list_share_bookings(token=None, broker_id=None, path=None):
    """Bookings for a share page and/or broker, newest first."""
    conn = connect(path)
    try:
        conds, vals = [], []
        if token:
            conds.append("token = ?")
            vals.append(token)
        if broker_id is not None:
            conds.append("broker_id = ?")
            vals.append(broker_id)
        where = ("WHERE " + " AND ".join(conds)) if conds else ""
        rows = conn.execute(
            f"SELECT * FROM share_bookings {where} ORDER BY created_at DESC",
            vals,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


REPORT_REASONS = ("rented", "price_wrong", "photo_wrong", "address_wrong",
                  "amenity_wrong")


REPORT_REASON_VI = {
    "rented": "Đã cho thuê rồi",
    "price_wrong": "Giá không đúng",
    "photo_wrong": "Ảnh không đúng thực tế",
    "address_wrong": "Địa chỉ sai",
    "amenity_wrong": "Tiện ích không đúng thực tế",
}


def format_listing_report_notification(listing, reason):
    """Build the escaped broker notice for a public listing report."""
    parsed = (listing or {}).get("parsed") or {}
    name = parsed.get("building_name") or parsed.get("district") or "Tin đăng"
    name = html.escape(str(name), quote=True)
    public_reasons = {
        "rented": "Đã cho thuê rồi",
        "price_wrong": "Giá không đúng",
        "photo_wrong": "Ảnh không đúng thực tế",
        "address_wrong": "Địa chỉ sai",
        "amenity_wrong": "Tiện ích không đúng thực tế",
    }
    reason_text = html.escape(public_reasons.get(reason, reason), quote=True)
    return {
        "text_html": ("\u26a0\ufe0f <b>Kh\u00e1ch b\u00e1o c\u00e1o tin</b>\n\n"
                      f"\U0001f3e0 {name}\nL\u00fd do: <b>{reason_text}</b>"),
        "button_text": "M\u1edf c\u0103n",
        "buttons": ([
            {"text": "🏠 Đã cho thuê", "callback_data":
             f"rented:{listing.get('id')}:0:s:a"},
            {"text": "✅ Vẫn còn", "callback_data":
             f"refresh:{listing.get('id')}:0:s:a"},
        ] if reason == "rented" else []),
    }


def create_listing_report(token, listing_id, broker_id, reason, path=None):
    """Store a client report. Returns report id, or None on bad reason."""
    if reason not in REPORT_REASONS:
        return None
    with closing(connect(path)) as conn:
        _migrate_listing_reports(conn)
        now = _now()
        day = vntime.from_ts(now).date().isoformat()
        existing = conn.execute(
            "SELECT created_at FROM listing_reports WHERE listing_id = ?",
            (listing_id,),
        ).fetchall()
        already_notified = any(
            vntime.from_ts(row["created_at"]).date().isoformat() == day
            for row in existing)
        cur = conn.execute(
            "INSERT INTO listing_reports"
            " (token, listing_id, broker_id, reason, created_at, reviewed)"
            " VALUES (?, ?, ?, ?, ?, 0)",
            (token, listing_id, broker_id, reason, now),
        )
        rid = cur.lastrowid
        conn.commit()
        conn.close()
        if not already_notified:
            from .listings import get_listing
            from . import queue_notification
            payload = format_listing_report_notification(
                get_listing(listing_id, path=path), reason)
            payload.update({"broker_id": broker_id, "listing_id": listing_id,
                            "listing_name": ((get_listing(listing_id, path=path) or {}
                                              ).get("parsed") or {}).get("district") or "Tin đăng"})
            queue_notification("listing_report", payload=payload, path=path)
        if reason == "rented":
            try:
                from . import availability
                availability.client_said_rented(listing_id, "report", path=path)
            except Exception:
                logging.getLogger(__name__).exception("availability report follow-up failed for %s", listing_id)
        return rid


def reserve_report_penalty(token, listing_id, report_id, reason, path=None):
    """Claim the single automatic penalty a public share link may cause.

    Returns True for the first penalty-worthy report coming from `token`
    and False for every later one (same listing again, or another listing
    on the same page). The check-and-claim is one INSERT on a primary key,
    so concurrent POSTs cannot both win. The report itself is always kept
    for admin review; only the automatic strike is limited.
    """
    conn = connect(path)
    _migrate_listing_reports(conn)
    try:
        cur = conn.execute(
            "INSERT OR IGNORE INTO report_penalties"
            " (token, listing_id, report_id, reason, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (token, listing_id, report_id, reason, _now()),
        )
        conn.commit()
        return cur.rowcount == 1
    finally:
        conn.close()


def get_latest_refresh_claim(listing_id, path=None):
    """Most recent refresh claim for a listing, or None."""
    with closing(connect(path)) as conn:
        _migrate_refresh_log(conn)
        row = conn.execute(
            "SELECT * FROM listing_refresh_log"
            " WHERE listing_id = ? ORDER BY created_at DESC LIMIT 1",
            (listing_id,),
        ).fetchone()
        conn.close()
        return dict(row) if row else None


def check_report_against_refresh(listing_id, path=None):
    """Does a client report likely indicate a false refresh claim?

    If the latest refresh claim was 'available' within the last 7 days and
    the report says the listing is rented -> probable false refresh.
    Returns the claim dict if suspicious, else None.
    """
    claim = get_latest_refresh_claim(listing_id, path=path)
    if not claim or claim["claimed_status"] != "available":
        return None
    if _now() - claim["created_at"] > 7 * 86400:
        return None
    return claim


def mark_report_reviewed(report_id, path=None):
    with closing(connect(path)) as conn:
        _migrate_listing_reports(conn)
        conn.execute(
            "UPDATE listing_reports SET reviewed = 1 WHERE id = ?",
            (report_id,),
        )
        conn.commit()
        conn.close()


def dismiss_listing_report(report_id, path=None):
    """Admin dismisses a queued public report; no penalty is created."""
    mark_report_reviewed(report_id, path=path)


def approve_listing_report_penalty(report_id, path=None):
    """Apply one admin-approved strike for a queued report, never at POST."""
    from .refresh import flag_false_refresh
    conn = connect(path)
    try:
        _migrate_listing_reports(conn)
        row = conn.execute("SELECT * FROM listing_reports WHERE id = ?", (report_id,)).fetchone()
        if not row or row["reviewed"]:
            return None
        cur = conn.execute(
            "INSERT OR IGNORE INTO report_penalties"
            " (token, listing_id, report_id, reason, created_at, broker_id)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (row["token"], row["listing_id"], row["id"], row["reason"], _now(), row["broker_id"]),
        )
        if cur.rowcount != 1:
            return None
        conn.commit()
    finally:
        conn.close()
    result = flag_false_refresh(row["listing_id"], path=path)
    if not result:
        return None
    mark_report_penalty_applied(report_id, result, path=path)
    mark_report_reviewed(report_id, path=path)
    return result


def list_unreviewed_reports(limit=50, path=None):
    """For Khanh's admin view: unreviewed reports with listing/broker info."""
    with closing(connect(path)) as conn:
        _migrate_listing_reports(conn)
        rows = conn.execute(
            "SELECT r.*, l.broker_id AS listing_broker,"
            " b.phone AS broker_phone"
            " FROM listing_reports r"
            " LEFT JOIN tg_listings l ON l.id = r.listing_id"
            " LEFT JOIN brokers b ON b.user_id = r.broker_id"
            " WHERE r.reviewed = 0 ORDER BY r.created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        return [dict(x) for x in rows]


# ------------------------------------------------- admin /baocao (17/10)

def mark_report_penalty_applied(report_id, result, path=None):
    """Record that the strike reserved by `report_id` was really applied.

    `result` is what refresh.flag_false_refresh returned (broker_id,
    banned_until). Lets /baocao tell "penalised" from "reserved only" and
    take back exactly this strike later.
    """
    if not report_id or not result:
        return
    with closing(connect(path)) as conn:
        _migrate_listing_reports(conn)
        conn.execute(
            "UPDATE report_penalties SET applied_at = ?, broker_id = ?,"
            " banned_until = ? WHERE report_id = ?",
            (_now(), result.get("broker_id"), result.get("banned_until"),
             report_id),
        )
        conn.commit()
        conn.close()


def _penalty_state(row):
    """'applied' | 'revoked' | 'reserved' | None for a joined report row.

    Rows from before 17/10 have no applied_at; there the pipeline marked
    the report reviewed only after the strike was applied, so a reserved
    + reviewed report counts as applied.
    """
    if row.get("p_token") is None:
        return None
    if row.get("p_revoked_at"):
        return "revoked"
    if row.get("p_applied_at") or row.get("reviewed"):
        return "applied"
    return "reserved"


def list_recent_reports(limit=20, path=None):
    """Newest share-page reports for the admin, with listing, broker and
    penalty state ("penalty": applied/revoked/reserved/None)."""
    with closing(connect(path)) as conn:
        _migrate_listing_reports(conn)
        rows = conn.execute(
            "SELECT r.*, l.parsed AS listing_parsed,"
            " b.display_name AS broker_name, b.username AS broker_username,"
            " p.token AS p_token, p.applied_at AS p_applied_at,"
            " p.revoked_at AS p_revoked_at"
            " FROM listing_reports r"
            " LEFT JOIN tg_listings l ON l.id = r.listing_id"
            " LEFT JOIN brokers b ON b.user_id = r.broker_id"
            " LEFT JOIN report_penalties p ON p.report_id = r.id"
            " ORDER BY r.created_at DESC, r.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        out = []
        for x in rows:
            d = dict(x)
            try:
                d["listing_parsed"] = json.loads(d.get("listing_parsed") or "{}")
            except (TypeError, ValueError):
                d["listing_parsed"] = {}
            d["penalty"] = _penalty_state(d)
            out.append(d)
        return out


def revoke_report_penalty(report_id, path=None):
    """Admin takes back the strike a share-page report caused.

    Gives back exactly one false-report strike, once. If that brings the
    broker under the ban threshold, the propose lock is lifted too (the
    lock exists only because the count reached the threshold). A lock that
    the remaining strikes still justify is kept.
    Returns {"broker_id", "false_count", "unlocked"} or None when the
    report caused no applied, still-standing penalty.
    """
    from .refresh import FALSE_REFRESH_BAN_COUNT
    from .core import _migrate_refresh_reputation
    conn = connect(path)
    try:
        _migrate_listing_reports(conn)
        _migrate_refresh_reputation(conn)
        row = conn.execute(
            "SELECT p.*, r.reviewed AS reviewed, r.broker_id AS r_broker,"
            " p.token AS p_token, p.applied_at AS p_applied_at,"
            " p.revoked_at AS p_revoked_at"
            " FROM report_penalties p"
            " LEFT JOIN listing_reports r ON r.id = p.report_id"
            " WHERE p.report_id = ?",
            (report_id,),
        ).fetchone()
        if not row or _penalty_state(dict(row)) != "applied":
            return None
        broker_id = row["broker_id"] or row["r_broker"]
        now = _now()
        # claim the revoke first so a double tap cannot give back two
        cur = conn.execute(
            "UPDATE report_penalties SET revoked_at = ?"
            " WHERE report_id = ? AND revoked_at IS NULL",
            (now, report_id),
        )
        if cur.rowcount != 1:
            conn.rollback()
            return None
        conn.execute(
            "UPDATE brokers SET false_refresh_reports ="
            " MAX(0, COALESCE(false_refresh_reports, 0) - 1)"
            " WHERE user_id = ?",
            (broker_id,),
        )
        b = conn.execute(
            "SELECT false_refresh_reports, refresh_cooldown_until"
            " FROM brokers WHERE user_id = ?",
            (broker_id,),
        ).fetchone()
        count = (b["false_refresh_reports"] or 0) if b else 0
        unlocked = False
        if b and b["refresh_cooldown_until"] and \
                b["refresh_cooldown_until"] > now and \
                count < FALSE_REFRESH_BAN_COUNT:
            conn.execute(
                "UPDATE brokers SET refresh_cooldown_until = NULL"
                " WHERE user_id = ?",
                (broker_id,),
            )
            unlocked = True
        conn.commit()
        return {"broker_id": broker_id, "false_count": count,
                "unlocked": unlocked}
    finally:
        conn.close()

def reusable_inline_tokens(broker_id, min_days, path=None):
    """listing id -> token of the newest live single-listing page with no client and no pinned language
    (made by inline mode), alive for at least ``min_days`` more days. One read for a whole query."""
    horizon = _now() + min_days * 86400
    with closing(connect(path)) as conn:
        rows = conn.execute(
            "SELECT token, listing_ids FROM share_pages WHERE broker_id = ? AND client_id IS NULL"
            " AND cancelled_at IS NULL AND lang = '' AND expires_at >= ? ORDER BY created_at DESC",
            (broker_id, horizon)).fetchall()
    out = {}
    for row in rows:
        try:
            ids = json.loads(row["listing_ids"] or "[]")
        except ValueError:
            continue
        if len(ids) == 1:
            out.setdefault(ids[0], row["token"])
    return out
