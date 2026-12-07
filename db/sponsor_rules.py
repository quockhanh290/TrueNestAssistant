"""Pure eligibility rules for sponsored listings."""
from __future__ import annotations

import time

from . import descsrc
from .listing_rules import (
    AVAILABLE_LISTING_STATUSES,
    REQUIRED_LISTING_FIELDS,
    critical_missing_fields,
    listing_field_label,
    listing_photo_count,
)

SPONSOR_CONFIRM_DAYS = 14


def listing_gaps(listing, now=None):
    listing = listing or {}
    now = time.time() if now is None else now
    ordinary = set(critical_missing_fields(listing, allow_legacy_pet_friendly=True))
    missing = []
    for field in REQUIRED_LISTING_FIELDS:
        if field == "photos":
            if listing_photo_count(listing) < 3:
                missing.append(field)
        elif field in ordinary:
            missing.append(field)
    area = (listing.get("parsed") or {}).get("area_m2")
    if not isinstance(area, (int, float)) or isinstance(area, bool) or area <= 0:
        missing.append("area_m2")
    fresh_at = listing.get("confirmed_at")
    if fresh_at is None:
        fresh_at = listing.get("updated_at")
    stale = fresh_at is None or now - fresh_at > SPONSOR_CONFIRM_DAYS * 86400
    price_warning = descsrc.description_price_warning(listing) is not None
    inactive = listing.get("status") not in AVAILABLE_LISTING_STATUSES
    return {"ok": not (missing or stale or price_warning or inactive), "missing": missing,
            "stale": stale, "price_warning": price_warning, "inactive": inactive}


def missing_text_vi(missing):
    labels = []
    for field in missing or []:
        label = "ảnh (cần 3)" if field == "photos" else listing_field_label(field)
        labels.append(label[:1].lower() + label[1:])
    return "Thiếu " + ", ".join(labels) if labels else ""

