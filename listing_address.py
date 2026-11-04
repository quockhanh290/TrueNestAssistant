"""Shared listing-address normalization and display rules."""
import unicodedata


def _name_key(value):
    text = unicodedata.normalize("NFKC", str(value or "")).strip().casefold()
    return " ".join(text.split())


def ward_written_for_storage(written_ward, stored_ward, existing=None, *, edited=False):
    """Return the old ward spelling worth retaining beside a canonical ward.

    ``edited`` means the broker deliberately replaced the ward, so a previous
    written spelling must not leak into the new address.
    """
    written = str(written_ward or "").strip()
    stored = str(stored_ward or "").strip()
    if written and stored and _name_key(written) != _name_key(stored):
        return written
    previous = str(existing or "").strip()
    if (not edited and previous and stored
            and _name_key(previous) != _name_key(stored)):
        return previous
    return None


def format_listing_address(parsed, fields, *, guessed_fields=(),
                           include_ward_written=True, first_only=False):
    """Build one address string, collapsing adjacent duplicate names.

    Callers choose the fields and their existing order.  When two adjacent
    area levels have the same name, the ward representation wins so its
    historical written name can be shown as ``New ward (Old ward)``.
    """
    values = parsed or {}
    guessed = set(guessed_fields or ())
    parts = []
    for field in fields:
        raw = values.get(field)
        if raw in (None, ""):
            continue
        base = str(raw).strip()
        label = base
        if field == "ward" and include_ward_written:
            old = str(values.get("ward_written") or "").strip()
            if old and _name_key(old) != _name_key(base):
                label = f"{base} ({old})"
        if field in guessed:
            label += " (em đoán)"
        item = {"field": field, "key": _name_key(base), "label": label}
        if parts and item["key"] == parts[-1]["key"]:
            if field == "ward" and parts[-1]["field"] != "ward":
                parts[-1] = item
        else:
            parts.append(item)
        if first_only:
            break
    return ", ".join(item["label"] for item in parts)
