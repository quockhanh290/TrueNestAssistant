"""Shared rules for supplementing an existing listing from free text."""


def _is_missing(value):
    return value is None or value == "" or value == [] or value == {}


def apply_listing_supplement(broker_id, listing_id, text, *, source="bot"):
    """Read free text and fill only fields currently missing on one listing."""
    from . import listing_rules
    from .gate import usable_listing
    import db
    import listing_ai

    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "updated": []}

    result = listing_ai.read_listing(
        text, photo_count=len(listing.get("photo_file_ids") or []))
    candidates = result.get("fields") or {}
    updated = []
    errors = []
    for field, value in candidates.items():
        current = db.get_listing(listing_id)
        current_parsed = (current or {}).get("parsed") or {}
        if (field not in listing_rules.EDITABLE_LISTING_FIELDS
                or not _is_missing(current_parsed.get(field))
                or _is_missing(value)):
            continue
        edit = listing_rules.edit_listing_field(
            broker_id, listing_id, field, value, source=source)
        if edit.get("ok"):
            if edit.get("kind") != "unchanged":
                updated.append(field)
        else:
            errors.append(edit)

    fresh = db.get_listing(listing_id) or listing
    old_raw = fresh.get("raw_text") or ""
    db.update_listing(
        listing_id, raw_text=(old_raw + "\n" + str(text or "")).strip())
    return {"ok": True, "kind": "changed" if updated else "unchanged",
            "updated": updated, "errors": errors,
            "listing": db.get_listing(listing_id)}
