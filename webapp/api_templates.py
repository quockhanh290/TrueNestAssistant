"""HTTP-facing message-template operations.

Template interpretation stays in :mod:`templates_core` so the mini app and
the bot always produce the same text.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import db
import templates_core
from db.send_rules import send_language


LIMITS = {"name_max": 60, "content_max": 2000, "custom_max": 50}


def _custom_template_gate(broker_id):
    refusal = db.gate.feature_refusal(broker_id, "templates", source="web")
    if not refusal:
        return None
    return {"error": refusal["kind"], "error_vi": refusal["text_vi"],
            "feature": refusal["feature"],
            "required_tier": refusal["required_tier"]}, 402


def _listing_label(listing):
    parsed = listing.get("parsed") or {}
    parts = []
    bedrooms = parsed.get("bedrooms")
    if bedrooms is not None:
        parts.append("studio" if bedrooms == 0 else f"{int(bedrooms)}PN")
    if parsed.get("district"):
        parts.append(str(parsed["district"]))
    if parsed.get("price_vnd"):
        from utils import fmt_price
        parts.append(fmt_price(parsed["price_vnd"]))
    return " ".join(parts) or listing.get("raw_text") or listing["id"]


def _item(template, broker, client=None, listing=None):
    content = template["content"]
    return {
        "key": template["key"],
        "id": None if template["builtin"] else template["key"],
        "builtin": template["builtin"],
        "name": template["name"],
        "title": template["title"],
        "content": content,
        "lang": template["lang"],
        "langs": template["langs"],
        "filled": templates_core.render(
            content, broker, client, listing, lang=template["lang"]),
        "blanks": templates_core.blanks(templates_core.render(
            content, broker, client, listing, lang=template["lang"])),
        "unknown": templates_core.unknown_placeholders(content),
        **({"updated_at": template["updated_at"]}
           if template["updated_at"] is not None else {}),
    }


def _field_error(field, reason, error_vi, values=None):
    data = {"error": "bad_field", "field": field, "reason": reason,
            "fields": [{"field": field, "reason": reason}], "error_vi": error_vi}
    if values:
        data["values"] = values
    return data, 400


def _validate(name, content, existing_count):
    """Translate the shared validator's Vietnamese messages to API reasons."""
    errors = templates_core.validate(name, content, existing_count)
    if not errors:
        return None
    field, error_vi = errors[0]
    if field == "templates":
        return {"error": "limit_reached", "field": field, "error_vi": error_vi}, 409
    reason = {
        "Không được để trống.": "required",
        "Tối đa 60 ký tự.": "too_long",
        "Tối đa 2.000 ký tự.": "too_long",
    }.get(error_vi, "unknown_placeholder")
    values = templates_core.unknown_placeholders(content) if reason == "unknown_placeholder" else None
    return _field_error(field, reason, error_vi, values)


def _clean_value(data, key):
    value = data.get(key)
    if value is None:
        return "", None
    if not isinstance(value, str):
        return None, _field_error(key, "bad_type", "Giá trị phải là chữ.")
    return value.strip(), None


def list_templates_api(broker_id, client_id=None, listing_id=None, lang=None):
    """T1: visible templates, filled only by the shared core rules."""
    client, listing, source = templates_core.resolve_context(
        broker_id, client_id=client_id, listing_id=listing_id)
    keys = list(templates_core.BUILTINS) + [row["id"] for row in db.list_templates(broker_id)]
    results = [templates_core.fill(
        broker_id, key, client_id=client_id, listing_id=listing_id, lang=lang)
        for key in keys]
    items = [{
        "key": result["template"]["key"],
        "id": (None if result["template"]["builtin"]
               else result["template"]["key"]),
        "builtin": result["template"]["builtin"],
        "name": result["template"]["name"],
        "title": result["template"]["title"],
        "content": result["template"]["content"],
        "lang": result["lang"],
        "langs": result["langs"],
        "filled": result["filled"],
        "blanks": result["blanks"],
        "unknown": templates_core.unknown_placeholders(result["template"]["content"]),
        **({"updated_at": result["template"]["updated_at"]}
           if result["template"]["updated_at"] is not None else {}),
    } for result in results if result]
    return {
        "items": items,
        "context": {
            "client": ({"id": client["id"], "name": client.get("name") or "",
                        "language": send_language(client)}
                       if client else None),
            "default_lang": templates_core.default_lang(client),
            "lang_requested": lang if lang in ("vi", "en") else None,
            "listing": ({"id": listing["id"], "label": _listing_label(listing)}
                        if listing else None),
            "listing_source": "explicit" if source == "provided" else source,
        },
        "limits": {**LIMITS, "custom_count": db.count_templates(broker_id)},
    }, 200


def create_template_api(broker_id, data):
    """T2: create a private template after the shared validation."""
    data = data or {}
    unknown = sorted(set(data) - {"name", "content"})
    if unknown:
        return _field_error(unknown[0], "unknown_field", "Trường này không được hỗ trợ.")
    name, failure = _clean_value(data, "name")
    if failure:
        return failure
    content, failure = _clean_value(data, "content")
    if failure:
        return failure
    failure = _validate(name, content, db.count_templates(broker_id))
    if failure:
        return failure
    if refusal := _custom_template_gate(broker_id):
        return refusal
    template_id = db.create_template(broker_id, name, content)
    template = templates_core.find(broker_id, template_id)
    return {"item": _item(template, db.get_broker(broker_id) or {})}, 201


def update_template_api(broker_id, template_id, data):
    """T3: update a broker-owned private template."""
    data = data or {}
    unknown = sorted(set(data) - {"name", "content"})
    if unknown:
        return _field_error(unknown[0], "unknown_field", "Trường này không được hỗ trợ.")
    if not data:
        return {"error": "nothing_to_change"}, 400
    current = templates_core.find(broker_id, template_id)
    if not current or current["builtin"]:
        return {"error": "not_found"}, 404
    name, content = current["name"], current["content"]
    if "name" in data:
        name, failure = _clean_value(data, "name")
        if failure:
            return failure
    if "content" in data:
        content, failure = _clean_value(data, "content")
        if failure:
            return failure
    failure = _validate(name, content, 0)
    if failure:
        return failure
    if refusal := _custom_template_gate(broker_id):
        return refusal
    if name != current["name"] or content != current["content"]:
        db.update_template(template_id, broker_id, name, content)
    updated = templates_core.find(broker_id, template_id)
    return {"item": _item(updated, db.get_broker(broker_id) or {})}, 200


def delete_template_api(broker_id, template_id):
    """T4: built-ins and non-owned ids are deliberately indistinguishable."""
    if refusal := _custom_template_gate(broker_id):
        return refusal
    if not db.delete_template(template_id, broker_id=broker_id):
        return {"error": "not_found"}, 404
    return {"ok": True, "deleted": template_id}, 200
