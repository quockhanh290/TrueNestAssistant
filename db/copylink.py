"""Shared policy for copying one listing's public link."""
from . import gate, matching, share
from .core import _now
from . import send_rules
import photo_rules


MIN_REUSE_DAYS = 7


def _refusal(kind, text_vi):
    return {"ok": False, "refusal": {"kind": kind, "text_vi": text_vi}}


def _status_refusal(status):
    if status in ("draft", "pending_info"):
        text = "Căn đang ở trạng thái nháp. Điền đủ thông tin trước khi sao chép link."
    elif status == "rented":
        text = "Căn đã cho thuê nên chưa thể sao chép link."
    elif status in ("deposited", "negotiating"):
        text = "Căn đã đặt cọc hoặc đang chốt thuê nên chưa thể sao chép link."
    elif status == "expired":
        text = "Căn đã hết hạn nên chưa thể sao chép link."
    else:
        text = "Trạng thái căn hiện tại chưa thể gửi cho khách."
    return _refusal("not_sendable", text)


def listing_link(broker_id, listing_id, *, path=None):
    """Return or create the reusable no-client public page for one listing."""
    listing = gate.usable_listing(broker_id, listing_id, path=path)
    if not listing:
        return _refusal("not_found", "Không tìm thấy căn này.")

    if not matching.is_sendable(listing):
        status = listing.get("status")
        if status not in matching.SENDABLE_STATUSES:
            return _status_refusal(status)
        if not (listing.get("parsed") or {}).get("price_vnd"):
            return _refusal("no_price", "Căn chưa có giá. Điền giá trước khi sao chép link.")
        return _refusal("no_photo", photo_rules.REASON_MESSAGES["no_photo"])

    base = send_rules.public_base_url()
    if not base:
        return _refusal("no_public_url", "Chưa có địa chỉ trang công khai.")

    min_expiry = _now() + MIN_REUSE_DAYS * 86400
    reusable = next((page for page in share.list_share_pages(broker_id, path=path)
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
                                        lang="vi", path=path)
        lang = "vi"
        reused = False
    url = send_rules.share_links(base, token, 1)["url"]
    return {"ok": True, "token": token, "url": url,
            "reused": reused, "lang": lang}
