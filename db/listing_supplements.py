"""Shared rules for supplementing an existing listing from free text."""

import re
import unicodedata
import json
import time
import uuid
from contextlib import closing

from .core import connect


_CONFUSABLE_RE = re.compile(
    r"\b(?:thue\s+(?:toi|den)|het\s+hop\s+dong|da\s+cho\s+thue|"
    r"trong\s+lai)\b"
)

_AI_CARD_FIELDS = (
    "price_vnd", "bedrooms", "bathrooms", "area_m2", "property_type",
    "furnishing", "furnished", "pet_friendly", "pet_policy",
    "deposit_months", "deposit", "min_lease_months", "available_from",
    "district", "ward", "street", "electricity_price", "water_price",
    "electricity_unit", "water_unit", "management_fee",
)


def _is_missing(value):
    return value is None or value == "" or value == [] or value == {}


def _fold(value):
    text = unicodedata.normalize("NFD", str(value or "").lower())
    return "".join(char for char in text
                   if unicodedata.category(char) != "Mn").replace("đ", "d")


def _same_value(left, right):
    try:
        return float(left) == float(right)
    except (TypeError, ValueError):
        return left == right


def _rule_candidates(text):
    from intake import parser as listing_parser
    fields = listing_parser.stated_fields(listing_parser.parse_listing(str(text or "")))
    out = {key: value for key, value in fields.items()
           if key not in ("description", "photo_count") and value is not None}
    if "bathrooms" not in out:
        # BWFIX E (28/11): câu trả lời "2 phòng tắm" — parser bài đăng chỉ đọc WC/bath. Chỉ thêm ở
        # đường trả lời thẻ/form, không đổi parser bài đăng (bộ chuẩn đông cứng giữ nguyên).
        m = re.search(r"(?<!\d)(\d{1,2})\s*(?:phong\s*tam|ptam)\b",
                      listing_parser._strip_accents(listing_parser._norm(str(text or ""))))
        if m:
            out["bathrooms"] = float(m.group(1))
    # FIXEDIT 13/12 (D): «địa chỉ 12 Lê Duẩn» — bộ đọc chỉ trả tên đường; số nhà viết ngay trước
    # tên đường đi vào khoá số nhà riêng như lúc tạo căn (XT2, db/listings.py).
    from geo import location_fields
    return location_fields.add_number_from_text(out, str(text or ""))


def reply_rules_certainty(card_parsed, text):
    """Return whether deterministic parsing is sufficient for this reply."""
    candidates = _rule_candidates(text)
    if explicit_correction(text):
        return True, []
    card = card_parsed if isinstance(card_parsed, dict) else {}
    reasons = []
    if not candidates:
        reasons.append("no_fields")
    if any(not _is_missing(card.get(field)) and
           not _same_value(card.get(field), value)
           for field, value in candidates.items()):
        reasons.append("differs_from_card")
    if _CONFUSABLE_RE.search(_fold(text)):
        reasons.append("confusable_phrase")
    return not reasons, reasons


def explicit_correction(text):
    """Whether the broker explicitly says an existing value was mistaken."""
    # FIXEDIT 13/12 (C): «sai», «không phải», «chưa đúng» cũng là lời sửa.
    return bool(re.search(
        r"(?<!\w)(?:sua|nham|sai|khong phai|chua dung)(?!\w)", _fold(text)))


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


def apply_listing_supplement(broker_id, listing_id, text, *, source="bot", **kw):
    """LISTINGHIST: the broker's own supplement text is 'broker_edit' (its machine-read amenities stay
    'ai_reparse' inside apply_reread_amenities)."""
    from . import listing_history
    with listing_history.change_source("broker_edit", actor_id=broker_id):
        return _apply_listing_supplement(broker_id, listing_id, text, source=source, **kw)


def _apply_listing_supplement(broker_id, listing_id, text, *, source="bot",
                             allow_explicit_correction=True,
                             force_correction=False, candidates=None, overwrite=False):
    """Apply missing values and return non-explicit conflicts without overwriting.

    overwrite=True (FIXEDIT 13/12, thẻ nháp chờ lưu): giá trị khác trên thẻ được ghi luôn, không
    thành xung đột Đổi/Giữ; câu trả lời vẫn là câu bổ sung thường (explicit giữ nguyên)."""
    from . import listing_rules
    from .gate import usable_listing
    import db

    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "updated": []}

    if candidates is None:
        from ai import listing_ai
        result = listing_ai.read_listing(
            text, photo_count=len(listing.get("photo_file_ids") or []))
        candidates = result.get("fields") or {}
    else:
        candidates = dict(candidates)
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
        if field == "amenities":      # PARSEA: machine-read amenities merge below, never conflict / overwrite
            continue
        current_value = current_parsed.get(field)
        if (not _is_missing(current_value) and current_value != value
                and not is_explicit and not overwrite):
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

    if candidates.get("amenities_auto") and listing_rules.apply_reread_amenities(
            listing_id, candidates.get("amenities_auto")):
        updated.append("amenities")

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


def _empty_result(listing, *, intent, via, fallback_reason=None):
    return {
        "ok": True, "kind": "unchanged", "updated": [], "conflicts": [],
        "explicit": False, "errors": [], "fields": {}, "listing": listing,
        "intent": intent, "via": via, "fallback_reason": fallback_reason,
    }


def _masked_ai_context(listing, reply_to):
    from .reply_log import mask_phones
    parsed = (listing or {}).get("parsed") or {}
    card = {field: parsed[field] for field in _AI_CARD_FIELDS
            if not _is_missing(parsed.get(field))}
    missing = [field for field in _AI_CARD_FIELDS
               if _is_missing(parsed.get(field))]

    def mask(value):
        if isinstance(value, dict):
            return {key: mask(item) for key, item in value.items()}
        if isinstance(value, list):
            return [mask(item) for item in value]
        return mask_phones(value) if isinstance(value, str) else value

    return mask({"reply_to": reply_to, "card": card, "missing": missing})


def reply_ai_fallback_reason(broker_id, *, now=None):
    """Why this reply skips the AI (None = call it): off, no_key, cap, global_cap."""
    import os
    from ai import reply_ai
    from . import reply_ai_budget
    from .gate import is_unlimited
    if not reply_ai.enabled():
        return "off"
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return "no_key"
    from . import settings
    broker_cap = settings.get("REPLY_AI_DAILY_CAP")
    global_cap = settings.get("REPLY_AI_GLOBAL_DAILY_CAP")
    # Owner test accounts skip the per-broker cap (owner popup 07/11: trials
    # spent 27/30 in a day); the global cap still counts them.
    if (not is_unlimited(broker_id)
            and reply_ai_budget.calls_today(broker_id, now=now) >= broker_cap):
        return "cap"
    if reply_ai_budget.calls_today_all(now=now) >= global_cap:
        return "global_cap"
    return None


def understand_reply(broker_id, listing_id, text, *, source="bot",
                     reply_to="card", now=None, confirmed_correction=False):
    """Understand one existing-card reply through rules, AI, or fallback."""
    import os
    import db
    from ai import reply_ai
    from . import reply_ai_budget
    from .gate import usable_listing

    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "updated": [],
                "intent": "unclear", "via": "fallback",
                "fallback_reason": "off"}
    parsed = listing.get("parsed") or {}
    from .money import has_negative_amount
    if has_negative_amount(text):
        # One shared rule with the mini app (money.parse_price_answer): a negative
        # amount is rejected, never read as its absolute value.
        return {"ok": True, "kind": "negative_price", "updated": [],
                "conflicts": [], "errors": [], "fields": {},
                "intent": "supplement", "via": "rules", "fallback_reason": None}
    candidates = _rule_candidates(text)
    # FIXEDIT 13/12 (B): thẻ nháp đang chờ lưu thì câu sửa đổi luôn, không hỏi Đổi/Giữ; câu hỏi đó
    # chỉ còn cho căn đã lưu (tin mới mâu thuẫn căn cũ). Áp cho nhánh luật, nhánh AI và đường lùi.
    pending = listing.get("status") == "draft"
    if confirmed_correction:
        result = apply_listing_supplement(
            broker_id, listing_id, text, source=source,
            allow_explicit_correction=False, force_correction=True)
        result.update(intent="correct", via="rules", fallback_reason=None)
        return result
    certain, _reasons = reply_rules_certainty(parsed, text)
    if certain:
        result = apply_listing_supplement(
            broker_id, listing_id, text, source=source,
            allow_explicit_correction=False, candidates=candidates, overwrite=pending)
        result.update(intent=("correct" if explicit_correction(text)
                              else "supplement"),
                      via="rules", fallback_reason=None)
        return result

    fallback_reason = reply_ai_fallback_reason(broker_id, now=now)

    if fallback_reason:
        result = apply_listing_supplement(
            broker_id, listing_id, text, source=source,
            allow_explicit_correction=False, overwrite=pending)
        result.update(intent="supplement", via="fallback",
                      fallback_reason=fallback_reason)
        return result

    context = _masked_ai_context(listing, reply_to)
    answer = None
    try:
        from .reply_log import mask_phones
        answer = reply_ai.call_model(
            context, mask_phones(str(text or "")[:500]),
            timeout=reply_ai.TIMEOUT)
    except Exception:
        answer = None
    valid = (isinstance(answer, dict) and answer.get("intent") in reply_ai.INTENTS
             and isinstance(answer.get("fields"), dict))
    cost = (reply_ai.last_cost_usd()
            if callable(getattr(reply_ai, "last_cost_usd", None)) else 0.0)
    reply_ai_budget.record_call(
        broker_id, ok=valid, cost_usd=cost, now=now)
    if not valid:
        result = apply_listing_supplement(
            broker_id, listing_id, text, source=source,
            allow_explicit_correction=False, overwrite=pending)
        result.update(intent="supplement", via="fallback",
                      fallback_reason="ai_failed")
        return result

    intent = answer["intent"]
    ai_fields = dict(answer["fields"])
    ai_fields.pop("landlord_phone", None)
    if "type" in ai_fields and "property_type" not in ai_fields:
        ai_fields["property_type"] = ai_fields.pop("type")
    ai_fields.pop("primary_phone", None)
    if not _is_missing(candidates.get("primary_phone")):
        ai_fields["primary_phone"] = candidates["primary_phone"]
    if intent == "status_update":
        occupied = ai_fields.pop("occupied_until", None)
        if occupied is not None:
            ai_fields["available_from"] = occupied
        if ai_fields.get("status") in {"rented", "unlisted", "available"}:
            return _empty_result(listing, intent=intent, via="ai")
    if intent in {"renter_request", "new_listing", "unclear"}:
        return _empty_result(listing, intent=intent, via="ai")
    allowed = set(__import__("db.listing_rules", fromlist=["x"]).EDITABLE_LISTING_FIELDS)
    filtered = {
        field: value for field, value in ai_fields.items()
        if ((field in allowed and field not in ("primary_phone", "landlord_phone")) or
            (field == "primary_phone" and field in candidates))
    }
    result = apply_listing_supplement(
        broker_id, listing_id, text, source=source,
        allow_explicit_correction=False, candidates=filtered, overwrite=pending)
    result.update(intent=intent, via="ai", fallback_reason=None)
    return result
