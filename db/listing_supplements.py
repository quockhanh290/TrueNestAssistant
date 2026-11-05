"""Shared rules for supplementing an existing listing from free text."""

import re
import unicodedata
import json
import time
import uuid
from contextlib import closing

from .core import connect


def _is_missing(value):
    return value is None or value == "" or value == [] or value == {}


def _fold(value):
    text = unicodedata.normalize("NFD", str(value or "").lower())
    return "".join(char for char in text
                   if unicodedata.category(char) != "Mn").replace("đ", "d")


def explicit_correction(text):
    """Whether the broker explicitly says an existing value was mistaken."""
    return bool(re.search(r"(?<!\w)(?:sua|nham)(?!\w)", _fold(text)))


def _migrate_conflicts(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS listing_supplement_conflicts ("
        "token TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, listing_id TEXT NOT NULL, "
        "field TEXT NOT NULL, value_json TEXT NOT NULL, status TEXT NOT NULL, "
        "created_at REAL NOT NULL)"
    )


def create_supplement_conflict(broker_id, listing_id, field, value, now=None):
    """Persist one conflict so Telegram callbacks survive restart."""
    token = uuid.uuid4().hex[:12]
    stamp = time.time() if now is None else now
    with closing(connect()) as conn:
        _migrate_conflicts(conn)
        conn.execute(
            "INSERT INTO listing_supplement_conflicts VALUES (?, ?, ?, ?, ?, 'open', ?)",
            (token, broker_id, listing_id, field,
             json.dumps(value, ensure_ascii=False), stamp))
        conn.commit()
    return token


def resolve_supplement_conflict(broker_id, token, *, change, source="bot"):
    """Apply or keep one broker-owned conflict exactly once."""
    with closing(connect()) as conn:
        _migrate_conflicts(conn)
        row = conn.execute(
            "SELECT * FROM listing_supplement_conflicts WHERE token=? AND broker_id=?",
            (token, broker_id)).fetchone()
        if not row or row["status"] != "open":
            return {"ok": False, "kind": "stale"}
        conn.execute(
            "UPDATE listing_supplement_conflicts SET status=? WHERE token=? AND status='open'",
            ("changed" if change else "kept", token))
        conn.commit()
    if not change:
        return {"ok": True, "kind": "kept", "listing_id": row["listing_id"],
                "field": row["field"]}
    from . import listing_rules
    value = json.loads(row["value_json"])
    result = listing_rules.edit_listing_field(
        broker_id, row["listing_id"], row["field"], value, source=source)
    return {"ok": bool(result.get("ok")), "kind": result.get("kind"),
            "listing_id": row["listing_id"], "field": row["field"],
            "value": value, "result": result}


def apply_listing_supplement(broker_id, listing_id, text, *, source="bot",
                             allow_explicit_correction=True,
                             force_correction=False):
    """Apply missing values and return non-explicit conflicts without overwriting."""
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
    conflicts = []
    errors = []
    is_explicit = (force_correction
                   or (allow_explicit_correction and explicit_correction(text)))
    for field, value in candidates.items():
        current = db.get_listing(listing_id)
        current_parsed = (current or {}).get("parsed") or {}
        if field not in listing_rules.EDITABLE_LISTING_FIELDS or _is_missing(value):
            continue
        current_value = current_parsed.get(field)
        if not _is_missing(current_value) and current_value != value and not is_explicit:
            conflicts.append({"field": field, "current": current_value,
                              "value": value})
            continue
        if current_value == value:
            continue
        try:
            edit = listing_rules.edit_listing_field(
                broker_id, listing_id, field, value, source=source)
        except db.FieldError as exc:
            errors.append({"ok": False, "kind": "bad_value",
                           "field": field, "reason": exc.reason})
            continue
        if edit.get("ok"):
            if edit.get("kind") != "unchanged":
                updated.append(field)
        else:
            errors.append(edit)

    if "available_from" in updated:
        fresh = db.get_listing(listing_id) or listing
        parsed = dict(fresh.get("parsed") or {})
        value = parsed.get("available_from")
        try:
            year, month, day = str(value).split("-", 2)
            parsed["availability_note"] = f"from {int(day)}/{int(month)}"
            db.update_listing(listing_id, parsed=parsed)
        except (AttributeError, TypeError, ValueError):
            pass

    if updated or conflicts:
        fresh = db.get_listing(listing_id) or listing
        old_raw = fresh.get("raw_text") or ""
        db.update_listing(
            listing_id, raw_text=(old_raw + "\n" + str(text or "")).strip())
    kind = "conflict" if conflicts else ("changed" if updated else "unchanged")
    return {"ok": True, "kind": kind, "updated": updated,
            "conflicts": conflicts, "explicit": is_explicit, "errors": errors,
            "fields": {k: v for k, v in candidates.items()
                       if k not in ("description", "photo_count") and v is not None},
            "listing": db.get_listing(listing_id)}
