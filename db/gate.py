"""Shared entitlement and ownership gates for bot and web writers."""
from __future__ import annotations

from .brokers import tier_allows
from .clients import get_client
from .listings import get_listing
from .ownership import owner_of


# Feature -> minimum tier required.
FEATURE_TIER = {
    "natural_query": "pro",
    "auto_match": "pro",
    "fb_multilang": "pro",
    "viewings": "pro",
    "templates": "pro",
    "commission": "pro",
    "refresh": "pro",
    "send2client": "pro",
    "followup": "free",
    "broadcast": "max",
    "analytics": "max",
    "enterprise_volume": "enterprise",
}

FEATURE_NAME_VI = {
    "natural_query": "Tìm kiếm bằng ngôn ngữ tự nhiên",
    "auto_match": "Tự động gợi ý tin cho khách",
    "fb_multilang": "Viết bài tiếng Hàn/Trung/Nga",
    "viewings": "Lịch xem nhà",
    "templates": "Mẫu tin nhắn",
    "commission": "Theo dõi hoa hồng",
    "refresh": "Gợi ý cập nhật tin cũ",
    "send2client": "Gửi tin cho khách",
    "broadcast": "Match liên broker",
    "analytics": "Thống kê chi tiết",
    "enterprise_volume": "Kho tin trên 300 căn",
}


def feature_refusal(broker_id, feature):
    """Return the stable refusal payload, or ``None`` when feature is usable."""
    required_tier = FEATURE_TIER.get(feature, "max")
    if tier_allows(broker_id, required_tier):
        return None
    return {
        "kind": "tier_required",
        "feature": feature,
        "required_tier": required_tier,
        "text_vi": f"{FEATURE_NAME_VI.get(feature, 'Tính năng này')} cần gói {required_tier.title()}.",
    }


def requires_tier(broker_id, feature):
    """Compatibility boolean used by existing bot handlers."""
    return feature_refusal(broker_id, feature) is None


def premium_gate_text(feature, pn, tier_labels, tier_prices):
    """Build the Vietnamese upgrade prompt from the shared feature catalogue."""
    from .brokers import plan_cards

    required_tier = FEATURE_TIER.get(feature, "pro")
    name = FEATURE_NAME_VI.get(feature, "Tính năng này")
    label = tier_labels.get(required_tier, "Pro 💎")
    # Enterprise is a sales tier, not a displayed card.  The upgrade prompt
    # names the displayed Pro plan, so take its price from the same catalogue
    # that renders those cards rather than producing empty brackets.
    display_tier = required_tier if required_tier in tier_prices else "pro"
    card = next((c for c in plan_cards() if c["tier"] == display_tier), None)
    price = (f"{card['price_vnd'] // 1000}k/tháng" if card and card["price_vnd"]
             else tier_prices.get(display_tier, ""))
    return (
        f"🔒 <b>{name}</b> là tính năng {label} ({price}).\n\n"
        f"{pn.capitalize()} nâng cấp để dùng nhé — chỉ vài phút thôi ạ 😊"
    )


async def send_gate(update_or_q, feature, uid, *, text, reply_markup, edit=False):
    """Deliver a gate prompt while preserving the bot's Update/callback behaviour."""
    if (not edit and getattr(update_or_q, "message", None) is None
            and getattr(update_or_q, "callback_query", None) is not None):
        update_or_q, edit = update_or_q.callback_query, True
    if edit:
        await update_or_q.edit_message_text(text, parse_mode="HTML",
                                            reply_markup=reply_markup)
    else:
        await update_or_q.message.reply_text(text, parse_mode="HTML",
                                             reply_markup=reply_markup)


def usable_listing(broker_id, listing_id):
    """Return a live listing owned by broker, otherwise ``None``."""
    if owner_of("listing", listing_id) != broker_id:
        return None
    listing = get_listing(listing_id)
    if not listing or listing.get("status") == "deleted":
        return None
    return listing


def split_usable_listings(broker_id, ids):
    """Partition listing IDs in input order into usable and rejected IDs."""
    ok_ids, bad_ids = [], []
    for listing_id in ids:
        (ok_ids if usable_listing(broker_id, listing_id) else bad_ids).append(listing_id)
    return ok_ids, bad_ids


def owned_client(broker_id, client_id):
    """Return a client only when it belongs to broker."""
    return get_client(client_id, broker_id=broker_id)
