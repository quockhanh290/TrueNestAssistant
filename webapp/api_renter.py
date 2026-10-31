"""Thin HTTP adapters for renter request editing."""

import renter_rules
from db.core import _now


def get_request(tg_id, request_id, now=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    return (renter_rules.edit_page(row, now), 200) if row else ({"error": "not_found"}, 404)


def put_request(tg_id, request_id, body, now=None):
    now = _now() if now is None else now
    changes = body.get("changes") if isinstance(body, dict) else None
    result = renter_rules.edit_request(tg_id, request_id, changes, now)
    if result.get("ok"):
        row = renter_rules.owned_request(tg_id, request_id)
        return {"ok": True, "changed": result["changed"],
                **renter_rules.edit_page(row, now)}, 200
    reason = result.get("reason")
    if reason == "not_found":
        return {"error": "not_found"}, 404
    if reason == "invalid":
        fields = [dict(item, reason=item["code"], error_vi=item["text"])
                  for item in result["errors"]]
        return {"error": "bad_field", "reason": "invalid", "errors": result["errors"],
                "fields": fields,
                "text": result["text"]}, 400
    if reason in ("not_editable", "limit_reached", "below_proposed"):
        data = {"error": reason, "text": result["text"], "why": result.get("why", reason)}
        for key in ("proposed", "min_allowed"):
            if key in result:
                data[key] = result[key]
        return data, 409
    return {"error": "bad_field", "text": result.get("text", "")}, 400
