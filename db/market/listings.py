"""Chuẩn hoá căn đang chào thành đầu vào không phụ thuộc DB cho hàm cards.

Nguồn trường: ``db/listing_rules.py`` dùng ``price_vnd``, ``bedrooms``,
``property_type`` và ``district`` trong ``parsed``; tiện nghi nằm trong
``amenities``. Trạng thái đang chào dùng ``AVAILABLE_LISTING_STATUSES`` tại đó.
"""
from __future__ import annotations


def _bed(parsed):
    if parsed.get("property_type") == "studio":
        return "studio"
    try:
        n = float(parsed.get("bedrooms"))
    except (TypeError, ValueError):
        return None
    return "studio" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3+"


def listing_inputs(broker_id, path=None):
    from db.listings import list_broker_listings
    from db.listing_rules import AVAILABLE_LISTING_STATUSES, listing_display_name

    rows = list_broker_listings(broker_id, limit=100000, statuses=AVAILABLE_LISTING_STATUSES, path=path)
    out = []
    for row in rows:
        parsed = row.get("parsed") or {}
        try:
            price_m = float(parsed.get("price_vnd")) / 1_000_000
        except (TypeError, ValueError):
            continue
        bed, district = _bed(parsed), parsed.get("district")
        if not bed or not district or price_m <= 0:
            continue
        amenities = set(parsed.get("amenities") or [])
        out.append({
            "id": row["id"], "title": listing_display_name(parsed), "price_m": price_m,
            "bed": bed, "district": district,
            "fields": {
                "wifi": "wifi" in amenities,
                "quiet": parsed.get("quiet") if "quiet" in parsed else ("quiet" in amenities or None),
                "lease_term": parsed.get("contract_term") or parsed.get("lease_term"),
                "deposit": parsed.get("deposit"),
            },
        })
    return out

