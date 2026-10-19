"""One send-to-client policy shared by Telegram and the mini app."""
from . import gate, clients, client_rules, matching, share
import photo_rules

SEND_MAX_LISTINGS = 4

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
                        "text_vi": photo_rules.REASON_MESSAGES["no_photo"]}
            return {"kind": "not_found", "text_vi": "Khách hoặc tin không còn nữa."}
    return None

def record_sent_to_client(broker_id, client_id, listing_ids, *, source):
    clients.record_sent_listings(client_id, listing_ids, broker_id=broker_id)
    for listing_id in listing_ids:
        clients.link_listing(client_id, listing_id, broker_id=broker_id)
    clients.update_client(client_id, broker_id=broker_id, status="sent")
    clients.touch_contact(client_id, broker_id=broker_id)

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
