"""Pure write workflows shared by Telegram and the mini app.

This module deliberately has no Telegram imports and performs no I/O other
than the database writes that make up the workflows.
"""
import datetime
import html
import json
import logging

import config
import db
import db.client_rules as client_rules
import db.gate as gate
import db.listing_rules as listing_rules
from db.validate import commission_money
from utils import fmt_price


log = logging.getLogger(__name__)


def _critical_missing(listing):
    parsed = listing.get("parsed") or {}
    values = {
        "price_vnd": parsed.get("price_vnd"),
        "primary_phone": parsed.get("primary_phone"),
        "district": parsed.get("district"),
        "photos": listing.get("photo_file_ids") or [],
    }
    return [field for field in listing_rules.REQUIRED_LISTING_FIELDS
            if not values[field]]


def submit_listing(broker_id, listing_id=None, *, raw_text="", photo_file_ids=None,
                   parsed=None, missing_fields=None, content_hash=None,
                   changed_by=None, source="bot", duplicate_action="ask", duplicate_of=None,
                   lenient=False, check_missing=True, check_missing_only=False):
    """Create/finalise a listing and return a plain description of the result.

    ``ask`` leaves a detected duplicate draft untouched; ``new`` submits it;
    ``link`` records the supplied original as ``duplicate_of`` and keeps the
    draft, exactly like the Telegram duplicate button.
    """
    if listing_id is None:
        actor = changed_by or source
        listing_id = db.create_listing(
            broker_id, raw_text=raw_text, photo_file_ids=photo_file_ids or [],
            parsed=parsed or {}, missing_fields=missing_fields or [],
            status="draft", content_hash=content_hash, lenient=lenient,
            changed_by=actor)
        if lenient:
            listing_id = listing_id[0]
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != broker_id:
        return {"ok": False, "kind": "not_found"}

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
                db.update_listing(listing_id, duplicate_of=duplicate_of)
                return {"ok": True, "kind": "linked_duplicate",
                        "listing_id": listing_id, "duplicate_of": duplicate_of,
                        "missing_fields": missing, "submitted": False,
                        "enqueue_referral_check": False}
            return {"ok": True, "kind": "pending_info", "listing_id": listing_id,
                    "missing_fields": missing, "submitted": False,
                    "enqueue_referral_check": False}

    exact = (db.find_exact_duplicate_by_hash(broker_id, listing.get("content_hash"),
                                              exclude_id=listing_id)
             if listing.get("content_hash") else None)
    potential = None
    if not exact:
        matches = db.find_potential_duplicates(broker_id, listing.get("parsed") or {},
                                               exclude_id=listing_id)
        potential = matches[0] if matches else None
    duplicate = exact or potential
    if duplicate and duplicate_action == "ask":
        return {"ok": True, "kind": "possible_duplicate", "listing_id": listing_id,
                "duplicate": duplicate, "submitted": False,
                "enqueue_referral_check": False}
    if duplicate_action == "link":
        target = duplicate_of or (duplicate.get("id") if duplicate else None)
        if target:
            db.update_listing(listing_id, duplicate_of=target)
        return {"ok": True, "kind": "linked_duplicate", "listing_id": listing_id,
                "duplicate_of": target, "submitted": False,
                "enqueue_referral_check": False}
    if duplicate_action not in ("new", "ask", "link"):
        return {"ok": False, "kind": "bad_duplicate_action"}

    db.set_listing_status(listing_id, "submitted", changed_by=changed_by or source)
    post_saved = False
    try:
        from feat_write import generate_post
        post = generate_post(db.get_listing(listing_id), "vi")
        if post and post.strip():
            db.save_post(listing_id, post.strip(), "vi")
            post_saved = True
    except Exception:
        # Post generation has always been best-effort in the bot flow.
        log.warning(
            "auto-generate vi post failed for %s", listing_id, exc_info=True)
    db.queue_notification("referral_check", payload={"broker_id": broker_id})
    return {"ok": True, "kind": "submitted", "listing_id": listing_id,
            "submitted": True, "post_saved": post_saved,
            "enqueue_referral_check": True}


def attach_photos(broker_id, listing_id, file_ids, *, source):
    """Attach photos and re-run the common submission path when appropriate."""
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "missing_fields": []}
    photos = list(listing.get("photo_file_ids") or []) + list(file_ids or [])
    db.update_listing(listing_id, photo_file_ids=photos)
    if listing.get("status") in ("draft", "pending_info"):
        return submit_listing(broker_id, listing_id, source=source,
                              duplicate_action="ask", check_missing=True)
    return {"ok": True, "kind": "appended", "listing_id": listing_id,
            "missing_fields": list(listing.get("missing_fields") or [])}


def schedule_viewing(broker_id, *, client_id=None, client_name="", listing_ids=None,
                     scheduled_at=None, notes="", fill_client_name=True):
    """Create a viewing and record contact; never schedules reminders."""
    client = db.get_client(client_id, broker_id=broker_id) if client_id else None
    if refusal := client_rules.client_closed_refusal(client): return refusal
    if client_id and not client:
        return {"ok": False, "kind": "not_found"}
    name = client_name or (client.get("name", "") if client and fill_client_name else "")
    viewing_id = db.create_viewing(broker_id, client_id=client_id, client_name=name,
                                   listing_ids=listing_ids or [], scheduled_at=scheduled_at,
                                   notes=notes)
    if client_id:
        db.touch_contact(client_id, broker_id=broker_id)
    return {"ok": bool(viewing_id), "kind": "scheduled" if viewing_id else "not_found",
            "viewing_id": viewing_id, "client_name": name}


def record_deal(broker_id, *, client_id=None, client_name="", listing_id=None,
                commission_vnd=None, closed_at=None, notes=""):
    """Create a deal, close the client, and expose data for caller-owned UI.

    Order (same for bot and web): typed fields first (amount, date), then
    the client rules (cancelled, not found, typed-name match), then the
    listing, then the insert."""
    import db.deals as deal_rules
    commission_vnd, closed_at = deal_rules.deal_field_values(commission_vnd, closed_at)
    client = db.get_client(client_id, broker_id=broker_id) if client_id else None
    if refusal := client_rules.client_closed_refusal(client): return refusal
    if client_id and not client:
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    if not client_id and client_name.strip():
        candidates = client_rules.match_clients_by_name(broker_id, client_name)
        if candidates:
            return {"ok": False, "kind": "client_match", "deal_id": None,
                    "text_vi": f"Em tìm thấy hồ sơ khách “{candidates[0].get('name') or client_name}”. Anh chọn hồ sơ này nhé?",
                    "candidates": candidates, "enqueue_deal_fee_instructions": False}
        return {"ok": False, "kind": "client_profile_required", "deal_id": None,
                "text_vi": "Chưa có hồ sơ khách này. Anh tạo hồ sơ trước rồi tiếp tục deal nhé?",
                "candidates": [], "enqueue_deal_fee_instructions": False}
    if listing_id and not gate.usable_listing(broker_id, listing_id):
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    # This mirrors the bot's deal flow: selected client profile wins over an
    # omitted display name, so the denormalised deal remains readable.
    client_name = client_name or (client.get("name", "") if client else "")
    try:
        deal_id = db.create_deal(broker_id, client_id=client_id, client_name=client_name,
                                 listing_id=listing_id, commission_vnd=commission_vnd,
                                 closed_at=closed_at, notes=notes)
    except LookupError:
        return {"ok": False, "kind": "not_found", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    if not deal_id:
        return {"ok": False, "kind": "duplicate_deal", "deal_id": None,
                "enqueue_deal_fee_instructions": False}
    if client and client.get("status") != "rented":
        db.update_client(client_id, broker_id=broker_id, status="rented")
    deal = db.get_deal(deal_id)
    return {"ok": True, "kind": "created", "deal_id": deal_id, "deal": deal,
            "commission_vnd": commission_vnd,
            "enqueue_deal_fee_instructions": True}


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
                f"Phí sàn: {fmt_price(audit_row['fee_old'])} → {fmt_price(audit_row['fee_new'])} "
                f"({delta:+,}đ)")
    return {"text": body + f"\n{db.vntime.fmt(audit_row['at'], '%H:%M %d/%m/%Y')}",
            "parse_mode": "HTML"}
