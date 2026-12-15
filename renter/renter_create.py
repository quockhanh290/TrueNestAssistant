"""RCREATE (Khanh 09/12): the renter makes a rental request in the mini app (route /request/new) instead of the bot's
questions. Three fields are required (maximum budget, bedrooms, area); the rest only sharpens the match.

The draft the bot already holds (what the renter said before tapping "Create request in the mini app") fills the form.
Sending goes through the SAME road as the bot's confirm button: the checks of validate_edit, then the draft is saved and
rules.submit_draft makes the request (open-request check, 3 per 7 days, BEGIN IMMEDIATE, bridge to the match). The gates
(RENTERGATE, consent) are the server's role="renter" checks for every /api/renter/* route. Ownership is the signed
initData's user; nothing here trusts a start_param."""
import secrets

from db import renter
from renter import renter_rules as rules
from renter import renter_text

REQUIRED = ("max_price", "accepted_bedrooms", "area")
NOTICE_KIND = "notice:request_created_web"


def _lang(tg_id, draft=None):
    return rules.display_language((draft or {}).get("language") or rules.known_language(tg_id), "vi")


def _texts(lang):
    return {kind: rules._edit_text(kind, lang, n=0, min=0, left=0, used=0, days=7, field="", date="—", until="—")
            for kind in renter_text.EDIT_KINDS}


def _options():
    return {"accepted_bedrooms": list(rules.BEDROOM_OPTIONS),
            "bedrooms_more": list(rules.client_rules.BEDROOM_MORE_OPTIONS),
            "areas": list(rules.AREA_KEYS.values()),
            "excluded_areas": list(rules.AREA_KEYS.values()),
            "property_types": sorted(rules.schema.PROPERTY_TYPES),
            "lease_months": [3, 6, 12], "furnishing": ["full", "basic", "empty"],
            "softreq_keys": list(rules.softreq.KEYS), "budget_quick": list(rules.BUDGET_OPTIONS)}


def draft_page(tg_id, now):
    """GET /api/renter/draft: {status ok|already_open|limit_7d, fields prefilled from the bot's draft, options, texts}."""
    stamp = rules._ts(now)
    draft = renter.get_draft(tg_id, stamp)
    lang = _lang(tg_id, draft)
    status = rules.start_gate(tg_id, now)
    page = {"lang": lang, "status": status, "prefilled": False, "options": _options(), "texts": _texts(lang),
            "fields": rules.edit_view({"parsed_fields": {}})}
    if draft and draft.get("parsed_fields"):
        fields = rules.edit_view({"parsed_fields": draft["parsed_fields"], "original_text": draft.get("original_text")})
        page["fields"] = fields
        page["prefilled"] = any(fields.get(k) not in (None, "", [], {}) for k in
                                ("max_price", "accepted_bedrooms", "areas", "near", "move_in", "min_price"))
        pin = fields.get("near")
        if pin:
            from geo import near as near_geo
            x, y = near_geo.frame_from_point(pin["lat"], pin["lon"])
            page["near_frame"] = {"x": x, "y": y}
    if status == "already_open":
        active = renter.get_active_request(tg_id) or {}
        page["open_request_id"] = active.get("id")
    if status == "limit_7d":
        page["limit_text"] = rules._edit_text("limit_7d", lang, date=rules.limit_7d_until(tg_id, now))
    return page


def _missing(patch):
    out = []
    if patch.get("max_price") is None:
        out.append("max_price")
    if not patch.get("accepted_bedrooms"):
        out.append("accepted_bedrooms")
    if not patch.get("areas") and not patch.get("near"):
        out.append("areas")
    return out


def create_from_app(tg_id, changes, now):
    """POST /api/renter/request. Returns {"ok", "request_id", ...} or {"ok": False, "reason": invalid|already_open|limit_7d|stale}."""
    stamp = rules._ts(now)
    draft = renter.get_draft(tg_id, stamp)
    lang = _lang(tg_id, draft)
    gate = rules.start_gate(tg_id, now)
    if gate != "ok":
        return {"ok": False, "reason": gate, "lang": lang}
    base = dict((draft or {}).get("parsed_fields") or {})
    base = {k: v for k, v in base.items() if not str(k).startswith("kho_") and k != "beds_more_open"}
    checked = rules.validate_edit(changes if isinstance(changes, dict) else {}, dict(base, _language=lang), now)
    errors = list(checked.get("errors") or [])
    patch = dict(checked.get("fields") or {})
    # an untouched field the draft already holds counts as sent (validate_edit drops values equal to the current ones)
    view = rules.edit_view({"parsed_fields": base})
    merged_view = dict(view, **{k: v for k, v in patch.items()})
    asked = [k for k in _missing(dict(merged_view, areas=patch.get("areas") or view["areas"],
                                      near=patch.get("near") or view["near"]))
             if not any(e.get("field") == ("areas" if k == "areas" else k) for e in errors)]
    for key in asked:
        errors.append(rules._edit_error("areas" if key == "areas" else key, "required", lang))
    if errors:
        return {"ok": False, "reason": "invalid", "errors": errors, "lang": lang,
                "text": rules._edit_text("edit_invalid", lang)}
    verdict = None
    if patch.get("free_text"):                 # RFREE: judged once when the text is sent with the new request
        verdict = rules.free_text_verdict(patch["free_text"], tg_id, lang)
        if verdict.get("error"):
            return {"ok": False, "reason": "invalid", "errors": [verdict["error"]], "lang": lang,
                    "text": rules._edit_text("edit_invalid", lang)}
    fields = dict(base)
    for alias, key in (("budget_min", "min_price"), ("budget_max", "max_price"), ("bedroom_options", "accepted_bedrooms")):
        if key in patch:
            fields.pop(alias, None)
    if "max_price" in patch:
        fields.pop("budget_approx", None)
    fields.update(patch)
    if "property_type" in patch:
        fields.pop("property_types", None)       # EMBERSTEPS 15/12: a single type sent from the app replaces the list
    if verdict is not None:
        rules.free_text.apply(fields, patch["free_text"], verdict, chips_set=set(patch))
    if "accepted_bedrooms" in patch:
        fields["bedrooms"] = rules._bedroom_scalar(patch["accepted_bedrooms"])
    if patch.get("areas"):
        fields["district"] = patch["areas"][0]["district"]
        fields["ward"] = patch["areas"][0].get("ward")
    token = (draft or {}).get("token") or secrets.token_hex(4)
    renter.save_draft(tg_id, token, "confirm", fields, (draft or {}).get("original_text", ""), lang, stamp)
    result = rules.submit_draft(tg_id, token, "", now)
    if not result["ok"]:
        return {"ok": False, "reason": result["reason"], "lang": lang}
    rid = result["request_id"]
    renter.queue_message(tg_id, NOTICE_KIND, {"request_id": rid, "language": lang}, request_id=rid)
    request = renter.get_request(rid) or {}
    from renter import renter_stock
    until = rules.dt.datetime.fromtimestamp(float(request.get("expires_at") or stamp), rules.ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m")
    return {"ok": True, "request_id": rid, "lang": lang,
            "need": renter_stock.need_line(request, lang) if request else "",
            "next_text": renter_text.get("saved_next", lang, until=until),
            "free_text_notice": (verdict or {}).get("notice") or ""}
