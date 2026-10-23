"""One send-to-client policy shared by Telegram and the mini app."""
from . import gate, clients, client_rules, matching, share, vntime
from .send_message import public_base_url as _public_base_url, normalize_lang, REMINDER_LINE, build_client_message
import config
import photo_rules

SEND_MAX_LISTINGS = 4


def public_base_url():
    return _public_base_url(config)


def share_links(base, token, count):
    from .send_message import share_links as _share_links
    return _share_links(base, token, count)


def prepare_send(broker_id, listing_ids, client_id=None, *, lang="vi", existing_token=None,
                 pronoun="chi", path=None):
    ids = list(dict.fromkeys(listing_ids or []))
    refusal = send_refusal(broker_id, ids, client_id)
    if refusal:
        return {"ok": False, "refusal": refusal,
                "dropped_listing_ids": dropped_listing_ids(broker_id, ids, client_id)}
    base = public_base_url()
    lang = normalize_lang(lang)
    client = clients.get_client(client_id, broker_id=broker_id) if client_id else None
    if client_id and not client:
        return {"ok": False, "refusal": {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}}
    token = None
    if base:
        if existing_token and share.session_token_usable(existing_token, broker_id, client_id, ids, path=path):
            token = existing_token
            share.set_share_page_lang(token, lang, path=path)
        if not token:
            title = f"Căn cho {client.get('name')}" if client and client.get("name") else "Gợi ý nhà cho thuê"
            token = share.create_share_page(broker_id, ids, title=title, client_id=client_id, lang=lang, path=path)
    message = build_client_message(client, [gate.usable_listing(broker_id, lid, path=path) for lid in ids], pronoun, lang, base_url=base, token=token)
    return {"ok": True, "token": token, "base_url": base, "lang": lang, "message": message,
            "reminder": None if base else REMINDER_LINE, "title": (f"Căn cho {client.get('name')}" if client and client.get("name") else "Gợi ý nhà cho thuê"), "listing_ids": ids}


def queue_missing_address_notice(broker_id, *, path=None):
    from . import queue_notification
    day = vntime.today().isoformat()
    from .core import connect
    from contextlib import closing
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT 1 FROM outbox_notifications WHERE ntype='sendlink_missing_address' AND json_extract(payload, '$.day')=? LIMIT 1", (day,)).fetchone()
    if not row:
        queue_notification("sendlink_missing_address", payload={"broker_id": broker_id, "day": day}, path=path)

# One monotonic order for broker-facing client progress.  Sending a listing
# may advance a client to ``sent``, but must never move an existing later
# status backwards.
CLIENT_STATUS_ORDER = client_rules.CLIENT_PIPELINE

def send_refusal(broker_id, listing_ids, client_id=None):
    refusal = gate.feature_refusal(broker_id, "send2client")
    if refusal:
        return refusal
    if client_id:
        client = gate.owned_client(broker_id, client_id)
        if not client:
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
        if refusal := client_rules.client_closed_refusal(client):
            return {k: v for k, v in refusal.items() if k != "ok"}
    ids = list(dict.fromkeys(listing_ids or []))
    if len(ids) > SEND_MAX_LISTINGS:
        return {"kind": "too_many", "text_vi": "Mỗi lần chỉ gửi tối đa 4 căn nhé."}
    if not ids:
        return {"kind": "no_valid_listings", "text_vi": "Chưa có tin hợp lệ để gửi."}
    for lid in ids:
        listing = gate.usable_listing(broker_id, lid)
        if not listing:
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
        if not matching.is_sendable(listing):
            if photo_rules.photo_badge(listing.get("status"),
                                       photo_rules.photo_count(listing)):
                return {"kind": "no_photo",
                        "text_vi": photo_rules.REASON_MESSAGES["no_photo"],
                        }
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
    return None


def dropped_listing_ids(broker_id, listing_ids, client_id=None):
    """Return listing ids rejected by the listing-level send policy."""
    ids = list(dict.fromkeys(listing_ids or []))
    if client_id and not gate.owned_client(broker_id, client_id):
        return []
    if len(ids) > SEND_MAX_LISTINGS:
        return []
    refusal = send_refusal(broker_id, ids, client_id)
    if not refusal or refusal.get("kind") not in {"not_found", "no_photo"}:
        return []
    dropped = []
    for lid in ids:
        listing = gate.usable_listing(broker_id, lid)
        if not listing or not matching.is_sendable(listing):
            dropped.append(lid)
    return dropped

def record_sent_to_client(broker_id, client_id, listing_ids, *, source):
    clients.record_sent_listings(client_id, listing_ids, broker_id=broker_id)
    for listing_id in listing_ids:
        clients.link_listing(client_id, listing_id, broker_id=broker_id)
    client = clients.get_client(client_id, broker_id=broker_id)
    current = (client or {}).get("status")
    if current == "viewing" or (current in CLIENT_STATUS_ORDER and
                                 client_rules.client_status_rank(current) >=
                                 client_rules.client_status_rank("sent")):
        next_status = current
    else:
        next_status = "sent"
    if next_status != current:
        clients.update_client(client_id, broker_id=broker_id, status=next_status)
    clients.touch_contact(client_id, broker_id=broker_id)


def raise_client_status(broker_id, client_id, target, *, path=None):
    """Advance an owned client only when ``target`` is further along."""
    client = clients.get_client(client_id, broker_id=broker_id, path=path)
    if not client:
        return {"ok": False, "changed": False, "kind": "not_found"}
    if client.get("status") == "cancelled":
        return {"ok": True, "changed": False, "status": "cancelled",
                "kind": "client_cancelled"}
    current = client.get("status")
    if client_rules.client_status_rank(target) <= client_rules.client_status_rank(current):
        return {"ok": True, "changed": False, "status": current}
    clients.update_client(client_id, broker_id=broker_id, status=target, path=path)
    return {"ok": True, "changed": True, "status": target}

def share_list(broker_id, client_id=None):
    import time
    import db
    rows = []
    for page in db.share_pages_for_client(broker_id, client_id=client_id):
        if client_id and page.get("client_id") != client_id:
            continue
        cancelled = bool(page.get("cancelled_at"))
        expired = bool(page.get("expires_at") and page["expires_at"] <= time.time())
        rows.append({"token": page["token"], "url": page["token"],
                     "active": not cancelled and not expired, "cancelled": cancelled,
                     "expired": expired, "views": page.get("view_count") or 0,
                     "bookings": len(db.list_share_bookings(token=page["token"])), "page": page})
    return rows

def cancel_share(broker_id, token):
    return share.cancel_share_page(token, broker_id)
