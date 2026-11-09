"""Shared confirmation rules for customer-visible listing descriptions."""

from __future__ import annotations

import hashlib
import json
from contextlib import closing

from . import core


def _text(listing):
    value = ((listing or {}).get("parsed") or {}).get("description")
    return value.strip() if isinstance(value, str) else ""


def is_confirmed(listing):
    return bool(_text(listing) and (listing or {}).get("description_source") == "broker")


def public_description(listing):
    return _text(listing) if is_confirmed(listing) else ""


def description_view(listing):
    text = _text(listing)
    if text:
        return {"kind": "description", "text": text, "confirmed": is_confirmed(listing)}
    if listing and listing.get("id"):
        from .listings import get_saved_post
        post = get_saved_post(listing["id"], "vi") or ""
        if post.strip():
            return {"kind": "post", "text": post.strip(), "confirmed": False}
    return {"kind": "none", "text": "", "confirmed": False}


def text_hash(text):
    normalized = str(text or "").replace("\r\n", "\n").strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def confirm_description(broker_id, listing_id, expected_hash, *, source):
    """Confirm exactly the saved text the broker saw, without editing or rebuilding posts."""
    from . import listings, rawdesc

    listing = listings.get_listing(listing_id)
    if (not listing or listing.get("broker_id") != broker_id
            or listing.get("status") == "deleted"):
        return {"ok": False, "kind": "not_found"}
    current = _text(listing)
    if not current or text_hash(current) != str(expected_hash or ""):
        return {"ok": False, "kind": "conflict", "description": current}
    already = is_confirmed(listing)
    if not already:
        if not rawdesc.mark_broker(listing_id, expected_text=current):
            fresh = listings.get_listing(listing_id)
            return {"ok": False, "kind": "conflict", "description": _text(fresh)}
        with closing(core.connect()) as conn:
            listings._log_field_edit(conn, listing_id, "description", current,
                                     "confirm", source, core._now())
            conn.commit()
    fresh = listings.get_listing(listing_id)
    return {"ok": True, "kind": "already" if already else "confirmed",
            "description": current, "description_view": description_view(fresh)}
