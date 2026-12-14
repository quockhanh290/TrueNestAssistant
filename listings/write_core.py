"""Pure write workflows shared by Telegram and the mini app.

This module deliberately has no Telegram imports and performs no I/O other
than the database writes that make up the workflows.
"""
import datetime
import html
import json
import logging
import re

from core import config
import db
import db.client_rules as client_rules
import db.gate as gate
import db.listing_rules as listing_rules
from db import pair_events
from db import listing_history
from db.validate import commission_money
from media.listing_photos import add_entry, list_entries, photo_count
from core.utils import fmt_price
from db.brokers import broker_pronoun as get_pronoun


log = logging.getLogger(__name__)


def _critical_missing(listing):
    return listing_rules.critical_missing_fields(listing)


def submit_listing(broker_id, listing_id=None, *, raw_text="", photos=None,
                   parsed=None, missing_fields=None, content_hash=None,
                   changed_by=None, source="bot", duplicate_action="ask", duplicate_of=None,
                   lenient=False, check_missing=True, check_missing_only=False,
                   photo_hashes=None, **legacy):
    """Create/finalise a listing and return a plain description of the result.

    ``ask`` leaves a detected duplicate draft untouched; ``new`` submits it;
    ``link`` records the supplied original as ``duplicate_of`` and keeps the
    draft, exactly like the Telegram duplicate button.

    ``photo_hashes`` (DUPUPDATE2-L2, web only): ``(url, dhash, phash)`` tuples the server computed; they are
    stored on the listing before the duplicate check, so web photos are compared like bot photos.
    """
    created_now = listing_id is None
    if created_now:
        actor = changed_by or source
        legacy_name = "photo_" + "file_ids"
        if photos is None:
            photos = legacy.pop(legacy_name, [])
        if legacy:
            raise TypeError("unexpected keyword argument: " + next(iter(legacy)))
        entries = list_entries({"photos": photos}) if photos else []
        if photos and not entries:
            entries = [entry for value in photos for entry in
                       add_entry([], telegram_file_id=value)]
        listing_id = db.create_listing(
            broker_id, raw_text=raw_text, photos=entries,
            parsed=parsed or {}, missing_fields=missing_fields or [],
            status="draft", content_hash=content_hash, lenient=lenient,
            changed_by=actor,
            # SRCINFO 13/12 (Khanh): a home typed in the mini app has its own channel, never 'telegram'.
            source_channel="app" if source == "webapp" else "telegram")
        if lenient:
            listing_id = listing_id[0]
        typed_description = str((parsed or {}).get("description") or "").strip()
        if typed_description:
            from db import rawdesc
            rawdesc.mark_broker(listing_id)
    for url, dhash, phash in (photo_hashes or ()):
        db.add_photo_hash(listing_id, url, dhash, phash)
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != broker_id:
        return {"ok": False, "kind": "not_found"}
    # Finalisation can be reached twice by a web save: the shared field edit
    # may submit the last missing field before the API handoff runs.
    if listing.get("status") == "submitted":
        return {"ok": True, "kind": "already_submitted", "listing_id": listing_id,
                "submitted": False, "enqueue_referral_check": False}

    # DEBTGATE (Khanh 01/12/2026): the one publish door. A broker who owes a fee more than 7 days after the deal
    # closed keeps taking drafts, but cannot publish; the listing stays a draft and the caller says why.
    # Khanh 01/12: an active Premium plan is exempt (the /v3/pay screen and the hub line still show).
    from db.deal_source import fee_enforced
    from db.listing_rules import _paid_premium, pilot_exempts_debt
    if (fee_enforced() and not check_missing_only and not _paid_premium(broker_id)
            and not pilot_exempts_debt()):
        debt = db.overdue_fees(broker_id)
        if debt["count"]:
            try:
                from db import debtgate
                debtgate.hold(broker_id, listing_id)
            except Exception:
                log.warning("could not remember the held draft %s", listing_id, exc_info=True)
            return {"ok": False, "kind": "debt_overdue", "listing_id": listing_id,
                    "submitted": False, "debt": debt, "enqueue_referral_check": False}

    if duplicate_action == "ask":
        same = db.find_same_post(
            broker_id, raw_text=listing.get("raw_text") or "",
            photo_hashes=db.listing_hash_groups(listing), exclude_id=listing_id)
        if same:
            return {"ok": True, "kind": "same_post", "listing_id": listing_id,
                    "duplicate": same, "submitted": False,
                    "enqueue_referral_check": False}

    if check_missing:
        retained = [m for m in listing.get("missing_fields", [])
                    if m not in listing_rules.REQUIRED_LISTING_FIELDS]
        missing = _critical_missing(listing)
        stored_missing = list(dict.fromkeys(retained + missing))
        db.update_listing(listing_id, missing_fields=stored_missing)
        if check_missing_only:
            return {"ok": True, "kind": "pending_info" if missing else "ready",
                    "listing_id": listing_id, "missing_fields": missing,
                    "submitted": False, "enqueue_referral_check": False}
        if missing:
            db.set_listing_status(listing_id, "pending_info", changed_by=changed_by or source)
            # Web listings have no photo upload in this round.  Preserve an
            # explicit "link duplicate" choice even though missing photos
            # prevent publication; the broker asked to keep this reference.
            if duplicate_action == "link" and duplicate_of:
                with listing_history.change_source("dedup_merge", src_listing_id=duplicate_of):
                    db.update_listing(listing_id, duplicate_of=duplicate_of)
                return {"ok": True, "kind": "linked_duplicate",
                        "listing_id": listing_id, "duplicate_of": duplicate_of,
                        "missing_fields": missing, "submitted": False,
                        "enqueue_referral_check": False}
            out = {"ok": True, "kind": "pending_info", "listing_id": listing_id,
                   "missing_fields": missing, "submitted": False,
                   "enqueue_referral_check": False}
            # CXDRAFT: an incomplete draft is compared too; saving never waits for it
            # and a failing check only means no question.
            try:
                from intake import review_queue
                notice = review_queue.notice_duplicate(broker_id, listing_id)
                if notice:
                    out["duplicate_notice"] = notice
            except Exception:
                log.warning("duplicate notice failed for %s", listing_id, exc_info=True)
            return out

    parsed = dict(listing.get("parsed") or {})
    if "available_from" in parsed:
        normalized_available = listing_rules.normalize_available_from(parsed["available_from"])
        if normalized_available != parsed["available_from"]:
            parsed["available_from"] = normalized_available
            db.update_listing(listing_id, parsed=parsed)
            listing["parsed"] = parsed

    duplicate = db.find_duplicate_listing(
        broker_id, parsed=listing.get("parsed") or {},
        raw_text=listing.get("raw_text") or "",
        photo_hashes=db.listing_hash_groups(listing),
        exclude_id=listing_id)
    if duplicate:
        from intake import review_queue
        duplicate = review_queue.drop_answered(broker_id, listing_id, duplicate)
    if duplicate and duplicate_action == "ask":
        return {"ok": True, "kind": "possible_duplicate", "listing_id": listing_id,
                "duplicate": duplicate, "submitted": False,
                "enqueue_referral_check": False}
    if duplicate_action == "link":
        target = duplicate_of or (duplicate.get("id") if duplicate else None)
        if target:
            with listing_history.change_source("dedup_merge", src_listing_id=target):
                db.update_listing(listing_id, duplicate_of=target)
        return {"ok": True, "kind": "linked_duplicate", "listing_id": listing_id,
                "duplicate_of": target, "submitted": False,
                "enqueue_referral_check": False}
    if duplicate_action not in ("new", "ask", "link"):
        return {"ok": False, "kind": "bad_duplicate_action"}

    db.set_listing_status(listing_id, "submitted", changed_by=changed_by or source)
    # AVAIL L1 (E1): a new post refreshes the catalogue card of the same home's copies of other brokers (spec 2, 2.1).
    from db import availability
    availability.hook_confirmed(listing_id, "new_post")
    post_saved = False
    try:
        from listings.feat_write import generate_post
        post = generate_post(db.get_listing(listing_id), "vi")
        if post and post.strip():
            from db.listing_rules import post_meta
            current = db.get_listing(listing_id)
            settings = db.get_post_settings(broker_id)
            db.save_post(listing_id, post.strip(), "vi",
                         meta=post_meta(current.get("parsed"), settings, post))
            post_saved = True
    except Exception:
        # Post generation has always been best-effort in the bot flow.
        log.warning(
            "auto-generate vi post failed for %s", listing_id, exc_info=True)
    db.queue_notification("referral_check", payload={"broker_id": broker_id})
    db.queue_notification("listing_match", payload={"broker_id": broker_id,
                                                     "listing_id": listing_id})
    return {"ok": True, "kind": "submitted", "listing_id": listing_id,
            "submitted": True, "post_saved": post_saved,
            "enqueue_referral_check": True}


def attach_photos(broker_id, listing_id, file_ids, *, source):
    """Attach photos and re-run the common submission path when appropriate."""
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "missing_fields": []}
    entries = list_entries(listing)
    for file_id in file_ids or []:
        entries = add_entry(entries, telegram_file_id=file_id)
    db.update_listing(listing_id, photos=entries)
    if listing.get("status") in ("draft", "pending_info"):
        return submit_listing(broker_id, listing_id, source=source,
                              duplicate_action="ask", check_missing=True)
    return {"ok": True, "kind": "appended", "listing_id": listing_id,
            "missing_fields": list(listing.get("missing_fields") or [])}


# ------------------------------------------------------------------ viewings
# One set of viewing rules for the bot and the mini app (RV).  Bot limits
# for every limit: at most 5 listings (BOOKALL 08/12; was 3), a listing is optional, the time is at
# most 5 minutes in the past and at most one year ahead.  No viewing row is
# ever deleted: cancel, done, no-show and decline close it.
VIEWING_MAX_LISTINGS = 5      # BOOKALL 08/12: was 3
VIEWING_PAST_GRACE_S = 300
VIEWING_MAX_AHEAD_S = 365 * 86400
VIEWING_OVERLAP_WINDOW_S = 3600
NO_SHOW_NOTE = "Khách không đến"
DECLINE_NOTE = "Môi giới từ chối"
EXPIRED_NOTE = "Hết hạn: môi giới chưa phản hồi"
VIEWING_NOT_FOUND_TEXT = "Lịch xem này không còn nữa."
VIEWING_CLOSED_TEXT = "Lịch xem này đã đóng rồi ạ."
VIEWING_OVERLAP_TEXT = "⚠️ Giờ này trùng với {n} lịch khác trong vòng 1 tiếng."


def _viewing_address_texts(broker_id):
    from db.brokers import broker_pronoun
    pn = broker_pronoun(broker_id)
    Pn = pn.capitalize()
    return {
        "required": f"Lịch xem cần có ngày giờ. {Pn} chọn giờ giúp em nhé.",
        "in_the_past": f"Giờ hẹn đã qua rồi ạ. {Pn} chọn giờ khác giúp em nhé.",
        "too_far": f"Giờ hẹn xa hơn 1 năm. {Pn} chọn giờ gần hơn giúp em nhé.",
        "too_many": f"Mỗi lịch xem tối đa 5 căn thôi ạ. {Pn} bỏ bớt căn giúp em nhé.",
        "listing_gone": ("Có căn trong lịch không còn dùng được (đã xóa hoặc không phải "
                         f"của {pn}). {Pn} chọn lại căn giúp em nhé."),
        "client_match": "Em tìm thấy hồ sơ khách “{name}”. "
                        f"{Pn} chọn hồ sơ này để đặt lịch nhé?",
        "client_required": (f"Chưa có hồ sơ khách này. {Pn} tạo hồ sơ trước "
                            "rồi tiếp tục đặt lịch nhé?"),
        "move_too_soon": f"Khi đổi lịch, giờ xem mới phải cách thời điểm hiện tại ít nhất 1 giờ. {Pn} chọn thời gian khác nhé.",
        "not_pending": ("Lịch này không còn chờ xác nhận. "
                        f"Muốn bỏ lịch thì {pn} dùng nút Hủy lịch nhé."),
    }


def viewing_time_refusal(scheduled_at, now=None, broker_id=None):
    """The one time window for every viewing write, or None when it is fine."""
    import time as _time
    now = _time.time() if now is None else now
    reason = None
    if scheduled_at is None:
        reason = "required"
    elif scheduled_at < now - VIEWING_PAST_GRACE_S:
        reason = "in_the_past"
    elif scheduled_at > now + VIEWING_MAX_AHEAD_S:
        reason = "too_far"
    if reason is None:
        return None
    text = _viewing_address_texts(broker_id)[reason]
    return {"ok": False, "kind": "bad_time", "field": "scheduled_at",
            "reason": reason, "text_vi": text}


VIEWING_MOVE_MIN_NOTICE_S = 3600    # Khanh 30/11: a viewing may only be moved to a time at least 1 hour from the move


def viewing_move_refusal(new_time, now=None, broker_id=None):
    """None, or the refusal for a new viewing time closer than 1 hour to the moment of the move."""
    import time as _time
    now = _time.time() if now is None else now
    if new_time is not None and new_time < now + VIEWING_MOVE_MIN_NOTICE_S:
        return {"ok": False, "kind": "bad_time", "field": "scheduled_at", "reason": "move_too_soon",
                "text_vi": _viewing_address_texts(broker_id)["move_too_soon"]}
    return None


def _viewing_overlap(broker_id, viewing_id, scheduled_at):
    """IDs of the confirmed viewings within an hour of scheduled_at."""
    import db.viewings as viewing_rules
    return [v["id"] for v in viewing_rules.overlapping_viewings(
        broker_id, scheduled_at, exclude_id=viewing_id,
        window=VIEWING_OVERLAP_WINDOW_S)]


def _owned_viewing(broker_id, viewing_id):
    v = db.get_viewing(viewing_id) if viewing_id else None
    return v if v and v.get("broker_id") == broker_id else None


def _viewing_refusal(kind, broker_id=None, **extra):
    texts = {"not_found": VIEWING_NOT_FOUND_TEXT, "viewing_closed": VIEWING_CLOSED_TEXT,
             "not_pending": _viewing_address_texts(broker_id)["not_pending"]}
    return {"ok": False, "kind": kind, "text_vi": texts.get(kind, VIEWING_NOT_FOUND_TEXT),
            "viewing_id": None, **extra}


def _renter_viewing_changed(viewing_id, scheduled_at, cancelled=False, *, cancelled_by="broker", notify=True,
                             reopen=True):
    """Update a CB3 intent and enqueue its renter notice, if this is one."""
    import json as _json
    import uuid as _uuid
    from contextlib import closing as _closing
    from db.core import connect as _connect, _now as _clock
    now = _clock()
    share_booking = db.share.booking_for_viewing(viewing_id)
    share_revoked = False
    if cancelled and cancelled_by == "renter" and (scheduled_at is None or float(scheduled_at) > now):
        share_revoked = db.share.revoke_share_contact(viewing_id, now=now)
        if share_booking and share_booking.get("confirmed_at") is not None:
            from db import send_queue as _send_queue
            _send_queue.enqueue("share_booking_cancelled", share_booking["id"], share_booking["broker_id"],
                                {"booking_id": share_booking["id"], "slot_at": scheduled_at,
                                 "revoked": share_revoked}, now=now)
    with _closing(_connect()) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='renter_contact_intents'").fetchone():
            return {"revoked": share_revoked}
        intent = conn.execute("SELECT request_id,broker_id,slot_at FROM renter_contact_intents WHERE viewing_id=?",
                              (viewing_id,)).fetchone()
        if not intent:
            return {"revoked": share_revoked}
        status = "cancelled" if cancelled else "booked"
        conn.execute("UPDATE renter_contact_intents SET status=?,slot_at=?,cancelled_by=?,updated_at=? WHERE viewing_id=?",
                     (status, None if cancelled else scheduled_at,
                      cancelled_by if cancelled else None, now, viewing_id))
        revoked = False
        if cancelled and cancelled_by == "renter" and (scheduled_at is None or float(scheduled_at) > now):
            # Khanh 24/11: only the renter cancelling before the visit revokes the contact.
            from db import renter_ended
            revoked = renter_ended.revoke_contact(conn, intent["request_id"], intent["broker_id"], now)
        pair_events.on_viewing_changed(conn, intent, viewing_id, scheduled_at, cancelled, cancelled_by, revoked, now)
        if cancelled and reopen:
            # KHO-REOPEN: the invitations this booking closed open again, in this same transaction.
            from renter import renter_schedule
            renter_schedule.reopen_closed_by(conn, viewing_id, now)
        if not notify:
            conn.commit()
            return {"revoked": revoked, "share_revoked": share_revoked}
        request = conn.execute("SELECT renter_telegram_id FROM renter_requests WHERE id=?",
                               (intent["request_id"],)).fetchone()
        sequence = conn.execute("SELECT COUNT(*) FROM renter_notice_log WHERE request_id=?"
                                " AND kind='notice:viewing_changed' AND ref LIKE ?",
                                (intent["request_id"], viewing_id + ":%" )).fetchone()[0] + 1
        ref = f"{viewing_id}:{sequence}"
        made = conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at)"
                            " VALUES (?,'notice:viewing_changed',?,?)", (intent["request_id"], ref, now))
        if request and made.rowcount:
            conn.execute("INSERT INTO renter_message_queue"
                         " (id,renter_telegram_id,request_id,kind,payload,created_at,next_try_at)"
                         " VALUES (?,?,?,'notice:viewing_changed',?,?,?)",
                         ("rmq:" + _uuid.uuid4().hex[:12], request[0], intent["request_id"],
                          _json.dumps({"viewing_id": viewing_id, "slot_at": scheduled_at,
                                       "cancelled": bool(cancelled)}), now, now))
        conn.commit()
        return {"revoked": revoked, "share_revoked": share_revoked}


def _own_deleted(broker_id, listing_id):
    """KHO-RULE 64: a broker who removed his listing after being asked still takes the renter (the one flag)."""
    row = db.get_listing(listing_id)
    return bool(row and row.get("broker_id") == broker_id and row.get("status") == "deleted")


def schedule_viewing(broker_id, *, client_id=None, client_name="", listing_ids=None,
                     scheduled_at=None, notes="", fill_client_name=True,
                     status="scheduled", allow_cancelled=False,
                     max_listings=VIEWING_MAX_LISTINGS, connection=None, own_deleted_listing_ok=False):
    """Create a viewing and record contact; never schedules reminders.

    Order (same for bot and web): time window, number of listings, client
    rules (cancelled, not found, typed name without a profile), then every
    listing must be usable, then the insert.  status "pending" is an
    end-client booking waiting for the broker (Chờ xác nhận)."""
    from db.validate import to_id_list
    texts = _viewing_address_texts(broker_id)
    ids = list(dict.fromkeys(to_id_list(listing_ids, "listing_ids")))
    if refusal := viewing_time_refusal(scheduled_at, broker_id=broker_id):
        return {**refusal, "viewing_id": None}
    if len(ids) > max_listings:
        return {"ok": False, "kind": "too_many_listings", "field": "listing_ids",
                "reason": "out_of_range", "text_vi": texts["too_many"],
                "viewing_id": None}
    client = (db.get_client(client_id, broker_id=broker_id, connection=connection)
              if client_id and connection is not None else
              db.get_client(client_id, broker_id=broker_id) if client_id else None)
    if not allow_cancelled and (refusal := client_rules.client_closed_refusal(client)):
        return {**refusal, "viewing_id": None}
    if client_id and not client:
        return {"ok": False, "kind": "not_found", "viewing_id": None}
    if not client_id and (client_name or "").strip():
        candidates = client_rules.match_clients_by_name(broker_id, client_name)
        if candidates:
            return {"ok": False, "kind": "client_match", "viewing_id": None,
                    "text_vi": texts["client_match"].format(
                        name=candidates[0].get("name") or client_name.strip()),
                    "candidates": candidates}
        return {"ok": False, "kind": "client_profile_required", "viewing_id": None,
                "text_vi": texts["client_required"], "candidates": []}
    if any(not gate.usable_listing(broker_id, lid)
           and not (own_deleted_listing_ok and _own_deleted(broker_id, lid)) for lid in ids):
        return {"ok": False, "kind": "not_found", "viewing_id": None,
                "text_vi": texts["listing_gone"]}
    name = client_name or (client.get("name", "") if client and fill_client_name else "")
    viewing_kwargs = {"client_id": client_id, "client_name": name,
                      "listing_ids": ids, "scheduled_at": scheduled_at,
                      "notes": notes, "status": status}
    if connection is not None:
        viewing_kwargs["connection"] = connection
    viewing_id = db.create_viewing(broker_id, **viewing_kwargs)
    if not viewing_id:
        return {"ok": False, "kind": "not_found", "viewing_id": None}
    if client_id and status == "scheduled":
        if connection is None:
            db.touch_contact(client_id, broker_id=broker_id)
        else:
            stamp = db.core._now()
            connection.execute("UPDATE clients SET last_contact_at=?,noshow_at=NULL,updated_at=?"
                               " WHERE id=? AND broker_id=?", (stamp, stamp, client_id, broker_id))
    return {"ok": True, "kind": "scheduled" if status == "scheduled" else "pending",
            "viewing_id": viewing_id, "client_name": name, "status": status,
            "overlap_warning": _viewing_overlap(broker_id, viewing_id, scheduled_at)}


def close_viewing(broker_id, viewing_id, outcome, note="", *, feedback=None, origin="broker", reopen=True):
    """Close an open viewing as cancelled, done or no_show; never deletes.

    no_show is stored as cancelled with the note "Khách không đến".  Closing
    again with the same outcome is "unchanged" (idempotent); a closed
    viewing is never reopened by another outcome.  done records contact and
    moves an early-pipeline client to "viewed" (Pro), as the bot did."""
    import db.viewings as viewing_rules
    if outcome not in ("cancelled", "done", "no_show"):
        return {"ok": False, "kind": "bad_outcome"}
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    target = "done" if outcome == "done" else "cancelled"
    note = NO_SHOW_NOTE if outcome == "no_show" else (note or "").strip()
    lines = [x for x in (v.get("notes") or "").splitlines() if x.strip()]
    if v.get("status") == target and (not note or note in lines):
        return {"ok": True, "kind": "unchanged", "changed": False,
                "viewing_id": viewing_id, "status": target}
    if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
        return _viewing_refusal("viewing_closed", status=v.get("status"))
    if outcome in ("done", "no_show") and viewing_rules.result_too_early(v.get("scheduled_at")):
        return {"ok": False, "kind": "too_early", "text_vi": viewing_rules.RESULT_TOO_EARLY_TEXT,
                "viewing_id": viewing_id}       # VIEWFUTURE: cancel stays allowed, a result waits for the time
    fields = {"status": target}
    if note:
        fields["notes"] = f"\n".join(lines + [note])
    if feedback is not None:
        fields["feedback"] = feedback
    db.update_viewing(viewing_id, **fields)
    if outcome == "cancelled":
        from db import viewing_listings
        viewing_listings.close_pending(viewing_id)           # BOOKALL: homes still waiting become "no"
        renter_change = _renter_viewing_changed(viewing_id, v.get("scheduled_at"), cancelled=True,
                                                cancelled_by=origin, notify=origin != "renter",
                                                reopen=reopen) or {}
        if origin == "broker" and v.get("status") == "scheduled":
            from db import share_guest
            share_guest.enqueue(viewing_id, "cancelled", v.get("scheduled_at"))   # L5-B: the /s/ renter hears it in the bot
    else:
        renter_change = {}
        pair_events.on_viewing_closed(viewing_id, outcome, origin)
    client_id = v.get("client_id")
    client = db.get_client(client_id, broker_id=broker_id) if client_id else None
    if outcome == "no_show" and client_id and client:
        db.update_client(client_id, broker_id=broker_id, noshow_at=db.core._now())
    if target == "done" and client:
        db.touch_contact(client_id, broker_id=broker_id)
        # pipeline: viewing done -> client has viewed (auto-transition is
        # Pro). Only forward: a client already negotiating or further on
        # keeps its status.
        if (gate.requires_tier(broker_id, "send2client") and client.get("status") in
                ("new", "sent", "pending_viewing", "scheduled", "viewing")):
            db.update_client(client_id, broker_id=broker_id, status="viewed")
    return {"ok": True, "kind": target, "changed": True, "revoked": bool(renter_change.get("revoked")),
            "viewing_id": viewing_id, "status": target}


VIEWING_LIKED_TEXT = "Khách thích"


def close_viewing_liked(broker_id, viewing_id):
    """Close a viewing with the shared one-tap liked result."""
    return close_viewing(
        broker_id, viewing_id, "done",
        feedback=json.dumps({"_all": VIEWING_LIKED_TEXT}, ensure_ascii=False),
    )


def delete_listing_photos(broker_id, listing_id, entry_ids, *, source="bot"):
    from db.gate import usable_listing
    from media import photo_rules
    from media import listing_photos
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "deleted": 0, "remaining": 0, "hidden": False}
    entries = listing_photos.list_entries(listing)
    kept, deleted, gone_keys = entries, 0, set()
    for entry_id in entry_ids:
        before = len(kept)
        kept, dropped = listing_photos.delete_entry(kept, entry_id)
        if len(kept) < before:
            deleted += 1
            gone_keys |= set(dropped)   # PHOTOFIX2: the hash keys of a deleted photo go with it
    if not deleted:
        return {"ok": False, "kind": "photo_not_found", "deleted": 0,
                "remaining": listing_photos.photo_count(entries), "hidden": False}
    remaining = listing_photos.photo_count(kept)
    db.update_listing(
        listing_id, photos=kept,
        photo_hashes={k: v for k, v in (listing.get("photo_hashes") or {}).items() if k not in gone_keys},
        photo_phashes={k: v for k, v in (listing.get("photo_phashes") or {}).items() if k not in gone_keys})
    _status, hidden = photo_rules.after_delete(listing.get("status"), remaining)
    return {"ok": True, "kind": "deleted", "deleted": deleted,
            "remaining": remaining, "hidden": hidden}


VIEWING_FEEDBACK_FOREIGN_TEXT = "Phản hồi có căn không thuộc lịch xem này."
VIEWING_FEEDBACK_MAX_LENGTH = 1000
VIEWING_FEEDBACK_TOO_LONG_TEXT = "Mỗi phản hồi tối đa 1000 ký tự."
VIEWING_FEEDBACK_BAD_TYPE_TEXT = "Phản hồi phải là chữ."


def close_viewing_with_feedback(broker_id, viewing_id, feedback_map):
    """Close a viewing done, optionally retaining its per-listing feedback."""
    import db.viewings as viewing_rules
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
        return close_viewing(broker_id, viewing_id, "done")
    if not isinstance(feedback_map, dict):
        return {"ok": False, "kind": "feedback_bad_type",
                "text_vi": VIEWING_FEEDBACK_BAD_TYPE_TEXT}
    allowed = set(v.get("listing_ids") or []) or {"_all"}
    clean = {}
    for listing_id, value in feedback_map.items():
        if listing_id not in allowed:
            return {"ok": False, "kind": "feedback_foreign_listing",
                    "text_vi": VIEWING_FEEDBACK_FOREIGN_TEXT}
        if not isinstance(value, str):
            return {"ok": False, "kind": "feedback_bad_type",
                    "text_vi": VIEWING_FEEDBACK_BAD_TYPE_TEXT}
        value = value.strip()
        if len(value) > VIEWING_FEEDBACK_MAX_LENGTH:
            return {"ok": False, "kind": "feedback_too_long",
                    "text_vi": VIEWING_FEEDBACK_TOO_LONG_TEXT}
        if value:
            clean[listing_id] = value
    return close_viewing(broker_id, viewing_id, "done",
                         feedback=json.dumps(clean, ensure_ascii=False) if clean else None)


HOUR_REFUSAL_VI = {
    "hour_required": "Lịch này khách đặt theo buổi, mình chọn giờ cụ thể trong buổi để xác nhận nhé.",
    "hour_outside_band": "Giờ này nằm ngoài buổi khách đã chọn, mình chọn một giờ trong buổi hoặc bấm Đổi giờ nhé.",
    "hour_too_soon": "Giờ này đã qua rồi, mình chọn giờ khác trong buổi hoặc bấm Đổi giờ nhé.",
}


def _band_hour_refusal(viewing, hour, now=None):
    """(refusal dict, None) or (None, epoch of the chosen hour) for a pending viewing with a band."""
    import datetime as _dt
    import time as _time
    from db import viewing_bands, vntime
    band = viewing.get("preferred_band")
    day = _dt.datetime.fromtimestamp(viewing["scheduled_at"], vntime.VN_TZ).date()
    kind = None
    if hour in (None, ""):
        kind = "hour_required"
    else:
        text = str(hour).strip()
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", text)
        if not m or m.group(2) != "00" or int(m.group(1)) not in viewing_bands.BANDS[band]:
            kind = "hour_outside_band"
        else:
            text = f"{int(m.group(1)):02d}:00"
            if text not in viewing_bands.confirmable_hours(
                    day, band, _time.time() if now is None else now):
                kind = "hour_too_soon"
    if kind:
        return {"ok": False, "kind": kind, "field": "time", "text_vi": HOUR_REFUSAL_VI[kind],
                "viewing_id": viewing["id"],
                "band_hours": viewing_bands.confirmable_hours(day, band, _time.time())}, None
    return None, viewing_bands.hour_ts(day, int(text[:2]))


def _one_thread_connections(fn):
    """AVAIL speed (11/12): a viewing answer opens ~13 short connections and each one re-reads the schema (~5 ms);
    reuse this thread's connections for the whole call (same pool as one web request), closed again at the end."""
    import functools

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        from db.core import reuse_connections
        with reuse_connections():
            return fn(*a, **kw)
    return wrapper


def _pair_late_event(viewing_id, viewing):
    """BOOKALL: first confirmation after 2 awake hours -> one timeline row for a TrueNest-renter pair."""
    import time as _time
    pair_events.on_confirmed_late(viewing_id, viewing.get("created_at") or _time.time(), _time.time())


@_one_thread_connections
def confirm_viewing(broker_id, viewing_id, *, source, hour=None, ok_listing_ids=None):
    """Broker accepts a pending (end-client) booking: it becomes scheduled,
    counts for overlap and gets reminders from now on.

    A booking that names a part of the day (preferred_band) needs the broker's hour inside
    that band ("HH:00"); without a band the stored time is kept (hour ignored).

    BOOKALL 08/12: ok_listing_ids (optional) are the homes whose owner agreed; every other home of the
    visit becomes "no".  None keeps every home.  Naming no home at all is refused (decline the visit)."""
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    if v.get("status") == "scheduled":
        return {"ok": True, "kind": "unchanged", "changed": False,
                "viewing_id": viewing_id, "status": "scheduled",
                "scheduled_at": v.get("scheduled_at"), "overlap_warning": []}
    if v.get("status") != "pending":
        return _viewing_refusal("viewing_closed", status=v.get("status"))
    from db import viewing_bands
    new_time = v.get("scheduled_at")
    if v.get("preferred_band") in viewing_bands.BANDS:
        refusal, new_time = _band_hour_refusal(v, hour)
        if refusal:
            return refusal
    if refusal := viewing_time_refusal(new_time, broker_id=broker_id):
        return {**refusal, "viewing_id": viewing_id}
    if ok_listing_ids is not None:
        live = [x for x in (v.get("listing_ids") or []) if x in set(ok_listing_ids)]
        if v.get("listing_ids") and not live:
            return {"ok": False, "kind": "no_listing_ok", "viewing_id": viewing_id,
                    "text_vi": "Chọn ít nhất một căn chủ nhà đồng ý, hoặc từ chối cả buổi."}
    import db.viewings as viewing_rules
    from db import viewing_listings
    db.update_viewing(viewing_id, status="scheduled", scheduled_at=new_time,
                      notes=viewing_rules.drop_no_time_note(v.get("notes")))   # BWFIX2 C: hour is fixed now
    kept_ids = viewing_listings.apply_choice(viewing_id, ok_listing_ids)   # BOOKALL: per-home answer (None = all ok)
    viewing_listings.mark_confirmed(viewing_id)
    _pair_late_event(viewing_id, v)
    db.share.release_share_contact(viewing_id)      # UX-FIX Q1-B: the broker fixed the time, the number opens
    db.share.mark_share_confirmed(viewing_id)
    from db import share_guest
    share_guest.enqueue(viewing_id, "confirmed", new_time)      # FLOWFIX-C: the /s/ renter hears it in the bot
    if new_time != v.get("scheduled_at"):
        _renter_viewing_changed(viewing_id, new_time)
    if v.get("client_id"):
        db.touch_contact(v["client_id"], broker_id=broker_id)
    db.listings.mark_strong_signal(kept_ids, broker_id, "viewing_ok")     # AVAIL L4: accepting = the homes he kept are live
    return {"ok": True, "kind": "confirmed", "changed": True, "viewing_id": viewing_id,
            "status": "scheduled", "scheduled_at": new_time,
            "overlap_warning": _viewing_overlap(broker_id, viewing_id, new_time)}


@_one_thread_connections
def reschedule_viewing(broker_id, viewing_id, new_time, *, source):
    """Move an open viewing to new_time (same time window as scheduling).
    The broker picked the time, so a pending booking becomes scheduled."""
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    import db.viewings as viewing_rules
    if v.get("status") not in viewing_rules.OPEN_VIEWING_STATUSES:
        return _viewing_refusal("viewing_closed", status=v.get("status"))
    if refusal := viewing_time_refusal(new_time, broker_id=broker_id):
        return {**refusal, "viewing_id": viewing_id}
    if v.get("status") == "scheduled" and v.get("scheduled_at") == new_time:
        return {"ok": True, "kind": "unchanged", "changed": False, "viewing_id": viewing_id,
                "status": "scheduled", "scheduled_at": new_time,
                "overlap_warning": _viewing_overlap(broker_id, viewing_id, new_time)}
    if refusal := viewing_move_refusal(new_time, broker_id=broker_id):
        return {**refusal, "viewing_id": viewing_id}
    was_pending = v.get("status") == "pending"
    db.update_viewing(viewing_id, scheduled_at=new_time, status="scheduled",
                      notes=viewing_rules.drop_no_time_note(v.get("notes")))   # BWFIX2 C
    if was_pending:           # BOOKALL: the broker picked one time for the whole visit = every home waiting is ok
        from db import viewing_listings
        viewing_listings.apply_choice(viewing_id, None)
        viewing_listings.mark_confirmed(viewing_id)
        _pair_late_event(viewing_id, v)
    db.share.release_share_contact(viewing_id)      # UX-FIX Q1-B
    db.share.mark_share_confirmed(viewing_id)
    from db import share_guest
    share_guest.enqueue(viewing_id, "moved" if v.get("status") == "scheduled" else "confirmed", new_time)   # FLOWFIX-C
    _renter_viewing_changed(viewing_id, new_time)
    if v.get("client_id"):
        db.touch_contact(v["client_id"], broker_id=broker_id)
    if not was_pending:       # AVAIL L4: moving a scheduled visit = he still tends these homes (weak)
        db.listings.mark_soft_signal(v.get("listing_ids") or [], broker_id, "viewing_moved")
    return {"ok": True, "kind": "rescheduled", "changed": True, "viewing_id": viewing_id,
            "status": "scheduled", "scheduled_at": new_time,
            "overlap_warning": _viewing_overlap(broker_id, viewing_id, new_time)}


def decline_viewing(broker_id, viewing_id, *, source):
    """Broker turns down a pending booking: cancelled with the note
    "Môi giới từ chối", row kept.  A confirmed viewing is cancelled with
    close_viewing instead."""
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    if v.get("status") == "scheduled":
        return _viewing_refusal("not_pending", broker_id=broker_id, status="scheduled")
    result = close_viewing(broker_id, viewing_id, "cancelled", DECLINE_NOTE)
    if result.get("ok"):
        from db import share_guest
        share_guest.enqueue(viewing_id, "declined")          # FLOWFIX-C: the /s/ renter hears it in the bot
    return result


def answer_viewing_listing(broker_id, viewing_id, listing_id, ok, *, source):
    """BOOKALL 08/12: the broker answers ONE home of an open visit (a home the guest added later, or a row of the
    confirm sheet): ok=True -> state ok, ok=False -> the home leaves the visit (state no).  The visit and the
    other homes stay as they are.  When no live home is left the visit is closed like a decline."""
    v = _owned_viewing(broker_id, viewing_id)
    if not v:
        return _viewing_refusal("not_found")
    if v.get("status") not in ("pending", "scheduled"):
        return _viewing_refusal("viewing_closed", status=v.get("status"))
    from db import viewing_listings
    current = viewing_listings.states_map(viewing_id)
    if listing_id not in current:
        return {"ok": False, "kind": "listing_not_in_viewing", "viewing_id": viewing_id,
                "text_vi": "Căn này không còn trong buổi xem."}
    if ok:
        viewing_listings.set_state(viewing_id, listing_id, "ok")
        db.listings.mark_strong_signal(listing_id, broker_id, "viewing_ok")     # AVAIL L4
        return {"ok": True, "kind": "listing_ok", "changed": True, "viewing_id": viewing_id,
                "listing_id": listing_id, "listing_state": "ok", "viewing_status": v.get("status")}
    left = viewing_listings.drop_listing(viewing_id, listing_id, "no")
    closed = False
    if left == 0:
        result = close_viewing(broker_id, viewing_id, "cancelled", DECLINE_NOTE)
        closed = bool(result.get("ok"))
        if closed:
            from db import share_guest
            share_guest.enqueue(viewing_id, "declined")
    return {"ok": True, "kind": "listing_no", "changed": True, "viewing_id": viewing_id,
            "listing_id": listing_id, "listing_state": "no", "viewing_closed": closed,
            "viewing_status": "cancelled" if closed else v.get("status")}


def record_deal(broker_id, *, client_id=None, client_name="", listing_id=None,
                commission_vnd=None, closed_at=None, notes="", rent_price_vnd=None,
                move_in_date=None, lease_months=None):
    """Create a deal, close the client, and expose data for caller-owned UI.

    Order (same for bot and web): typed fields first (amount, date), then
    the client rules (cancelled, not found, typed-name match), then the
    listing, then the insert."""
    import db.deals as deal_rules
    commission_vnd, closed_at = deal_rules.deal_field_values(commission_vnd, closed_at)
    for name, value in (("rent_price_vnd", rent_price_vnd), ("move_in_date", move_in_date),
                        ("lease_months", lease_months)):
        deal_rules.deal_extra_value(name, value)       # refuse early; fee rule never reads them
    client = db.get_client(client_id, broker_id=broker_id) if client_id else None
    if refusal := client_rules.client_closed_refusal(client): return refusal
    if client_id and not client:
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    if not client_id and client_name.strip():
        candidates = client_rules.match_clients_by_name(broker_id, client_name)
        if candidates:
            return {"ok": False, "kind": "client_match", "deal_id": None,
                    "text_vi": f"Em tìm thấy hồ sơ khách “{candidates[0].get('name') or client_name}”. {get_pronoun(broker_id).capitalize()} chọn hồ sơ này nhé?",
                    "candidates": candidates, "enqueue_deal_fee_instructions": False}
        return {"ok": False, "kind": "client_profile_required", "deal_id": None,
                "text_vi": f"Chưa có hồ sơ khách này. {get_pronoun(broker_id).capitalize()} tạo hồ sơ trước rồi tiếp tục giao dịch nhé?",
                "candidates": [], "enqueue_deal_fee_instructions": False}
    if listing_id and not gate.usable_listing(broker_id, listing_id):
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    # This mirrors the bot's deal flow: selected client profile wins over an
    # omitted display name, so the denormalised deal remains readable.
    client_name = client_name or (client.get("name", "") if client else "")
    try:
        created = db.create_deal(
            broker_id, client_id=client_id, client_name=client_name,
            listing_id=listing_id, commission_vnd=commission_vnd,
            closed_at=closed_at, notes=notes, return_result=True,
            rent_price_vnd=rent_price_vnd, move_in_date=move_in_date,
            lease_months=lease_months)
        deal_id = created["deal_id"]
        listing_rented = bool(created["listing_rented"])
    except LookupError:
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    if not deal_id:
        return {"ok": False, "kind": "duplicate_deal", "deal_id": None,
                "enqueue_deal_fee_instructions": False,
                "listing_rented": False}
    if client and client.get("status") != "rented":
        db.update_client(client_id, broker_id=broker_id, status="rented")
    if gate.pilot_mode_status().get("enabled"):
        gate.mark_deal_fee_waived(deal_id)
    deal = db.get_deal(deal_id)
    if deal and deal.get("source") != "truenest":
        # DEAL30 D12: a home shown to a TrueNest renter, deal on another card without a closed report -> flag, never a fee.
        from db import deal_outcome
        deal_outcome.flag_other_card(broker_id, client_id, listing_id)
    return {"ok": True, "kind": "created", "deal_id": deal_id, "deal": deal,
            "commission_vnd": commission_vnd,
            "listing_rented": listing_rented,
            "owner_asked_text": created.get("owner_asked_text"),   # XRENTCONFIRM: A is told the owner was asked
            # DEAL30 D5: the bank text goes out only for a deal that owes a fee (bot and web read this one flag)
            "enqueue_deal_fee_instructions": int((deal or {}).get("fee_vnd") or 0) > 0}


def deal_edit_value(field, value):
    """Normalise one broker-facing deal edit value for both bot and web.

    The database remains the final authority at commit time.  This helper is
    deliberately shared so a preview cannot accept a value that the mini app
    later interprets differently.
    """
    if field == "commission_vnd":
        return commission_money(value)
    if field == "notes":
        if not isinstance(value, str) or len(value) > 500:
            raise db.FieldError("notes", "bad_text")
        return value
    if field in ("rent_price_vnd", "move_in_date", "lease_months"):
        import db.deals as deal_rules
        return deal_rules.deal_extra_value(field, value)
    if field == "closed_at":
        if not isinstance(value, str):
            raise db.FieldError("closed_at", "bad_date")
        text = value.strip()
        try:
            day = (datetime.date.fromisoformat(text) if "-" in text else
                   datetime.datetime.strptime(text, "%d/%m/%Y").date())
        except ValueError:
            raise db.FieldError("closed_at", "bad_date") from None
        if day > db.vntime.today():
            raise db.FieldError("closed_at", "too_far")
        return db.vntime.to_ts(datetime.datetime.combine(day, datetime.time.min))
    raise db.FieldError(field, "unknown_field")


def preview_deal_edit(broker_id, deal_id, field, value):
    """Return an owned, unlocked deal and a validated, unsaved edit preview."""
    if db.owner_of("deal", deal_id) != broker_id:
        return {"ok": False, "kind": "not_found"}
    deal = db.get_deal(deal_id)
    if deal.get("paid"):
        return {"ok": False, "kind": "deal_paid"}
    if deal.get("bill_sent_at") is not None:
        return {"ok": False, "kind": "bill_pending"}
    return {"ok": True, "kind": "preview", "deal": deal, "field": field,
            "value": deal_edit_value(field, value)}


def save_deal_edit(broker_id, deal_id, actor_id, source, field, value):
    """Commit one validated field and expose the DB conflict contract."""
    result = db.update_deal(deal_id, broker_id, actor_id, source,
                            **{field: deal_edit_value(field, value)})
    if result is None:
        return {"ok": False, "kind": "not_found"}
    return {"ok": True, "kind": "saved", **result}


def cancel_deal_with_client_status(broker_id, deal_id, actor_id, source):
    """Delete a deal and say whether its rented client needs a status choice.

    This is the common round-2b contract: callers render the question, while
    this workflow owns the condition that makes the question necessary.
    """
    if db.owner_of("deal", deal_id) != broker_id:
        return {"ok": False, "kind": "not_found"}
    old = db.get_deal(deal_id)
    result = db.cancel_deal(deal_id, broker_id, actor_id, source)
    if result is None:
        return {"ok": False, "kind": "not_found"}
    client = (db.get_client(old.get("client_id"), broker_id=broker_id)
              if old.get("client_id") else None)
    has_other_deals = bool(old.get("client_id") and any(
        d.get("client_id") == old["client_id"] for d in db.list_deals(broker_id)))
    return {"ok": True, "kind": "deleted", "deal": old,
            "ask_client_status": bool(client and client.get("status") == "rented"
                                       and not has_other_deals),
            "client": client, "client_has_other_deals": has_other_deals}


def deal_admin_message(audit_row):
    """Build the exact admin notice shared by bot and queued web writes."""
    snapshot = json.loads(audit_row["snapshot"])
    broker = db.get_broker(audit_row["broker_id"]) or {}
    who = html.escape(str(broker.get("display_name") or broker.get("username")
                          or audit_row["broker_id"]))
    label = html.escape(str(snapshot.get("client_name") or "Khách"))
    if audit_row["action"] == "delete":
        body = f"🗑 <b>ĐÃ XOÁ deal</b>\nBroker: {who}\nKhách: {label}"
    else:
        delta = int(audit_row["fee_new"] or 0) - int(audit_row["fee_old"] or 0)
        body = (f"💵 <b>Đổi hoa hồng</b>\nBroker: {who}\nKhách: {label}\n"
                f"{fmt_price(int(audit_row['old_value']))} → {fmt_price(int(audit_row['new_value']))}\n"
                f"Phí giới thiệu: {fmt_price(audit_row['fee_old'])} → {fmt_price(audit_row['fee_new'])} "
                f"({delta:+,}đ)")
    return {"text": body + f"\n{db.vntime.fmt(audit_row['at'], '%H:%M %d/%m/%Y')}",
            "parse_mode": "HTML"}
