"""Shared policy for copying one listing's public link."""
from . import gate, matching, share
from .core import _now
from . import send_rules
from media import photo_rules


MIN_REUSE_DAYS = 7


def _refusal(kind, text_vi):
    return {"ok": False, "refusal": {"kind": kind, "text_vi": text_vi}}


def _status_refusal(status):
    if status in ("draft", "pending_info"):
        text = "Căn còn nháp, điền đủ thông tin để chép link."
    elif status == "rented":
        text = "Căn đã cho thuê, chưa chép link được."
    elif status in ("deposited", "negotiating"):
        text = "Căn đã cọc hoặc đang chốt, chưa chép link được."
    elif status == "expired":
        text = "Căn đã hết hạn, chưa chép link được."
    else:
        text = "Trạng thái căn hiện tại chưa thể gửi cho khách."
    return _refusal("not_sendable", text)


def _pages(broker_id, path, include_prepared):
    """Live page candidates; inline mode also reuses its still-unconfirmed prepared pages."""
    if not include_prepared:
        return share.list_share_pages(broker_id, path=path)
    import json
    from contextlib import closing
    with closing(share.connect(path)) as conn:
        rows = conn.execute("SELECT * FROM share_pages WHERE broker_id = ? ORDER BY created_at DESC",
                            (broker_id,)).fetchall()
    out = []
    for row in rows:
        page = dict(row)
        page["listing_ids"] = json.loads(page["listing_ids"] or "[]")
        out.append(page)
    return out


def listing_link(broker_id, listing_id, *, path=None, prepared=False, allow_no_photo=False):
    """Return or create the reusable no-client public page for one listing."""
    listing = gate.usable_listing(broker_id, listing_id, path=path)
    if not listing:
        return _refusal("not_found", "Không tìm thấy căn này.")

    sendable = matching.is_sendable(listing) or bool(
        allow_no_photo and listing.get("status") in matching.SENDABLE_STATUSES
        and (listing.get("parsed") or {}).get("price_vnd"))
    if not sendable:
        status = listing.get("status")
        if status not in matching.SENDABLE_STATUSES:
            return _status_refusal(status)
        if not (listing.get("parsed") or {}).get("price_vnd"):
            return _refusal("no_price", "Căn chưa có giá, điền giá để chép link.")
        return _refusal("no_photo", "Căn chưa có ảnh, thêm ảnh để chép link.")

    base = send_rules.public_base_url()
    if not base:
        return _refusal("no_public_url", "Chưa có địa chỉ trang công khai.")

    min_expiry = _now() + MIN_REUSE_DAYS * 86400
    reusable = next((page for page in _pages(broker_id, path, prepared)
                     if not page.get("client_id")
                     and page.get("listing_ids") == [listing_id]
                     and not page.get("cancelled_at")
                     and (page.get("expires_at") or 0) >= min_expiry), None)
    if reusable:
        token = reusable["token"]
        lang = reusable.get("lang") or "vi"
        reused = True
    else:
        token = share.create_share_page(broker_id, [listing_id], client_id=None,
                                        lang="vi", path=path, prepared=prepared)
        lang = "vi"
        reused = False
    url = send_rules.share_links(base, token, 1)["url"]
    return {"ok": True, "token": token, "url": url,
            "reused": reused, "lang": lang}


def listing_card(broker_id, listing_id, *, template="short", lang=None, path=None,
                 prepared=False, allow_no_photo=False):
    """ONE card for a client outside Telegram (Zalo / WhatsApp / walk-in) and for inline mode:
    the client-message template (link on its own line) plus the reusable /s/ link of the listing.
    Returns listing_link()'s dict plus ``text``."""
    out = listing_link(broker_id, listing_id, path=path, prepared=prepared,
                       allow_no_photo=allow_no_photo)
    if not out.get("ok"):
        return out
    from core import utils
    from .send_message import build_client_message
    listing = gate.usable_listing(broker_id, listing_id, path=path)
    out["text"] = build_client_message(
        None, [listing], utils.get_pronoun(broker_id),
        lang or send_rules.default_send_language(None),
        base_url=send_rules.public_base_url(), token=out["token"], template=template)
    return out
