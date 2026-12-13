"""API logic for clients, deals, broker profile, notify prefs, premium requests.

Thin wrappers over db/ — no SQL here. UI calls these via webapp/server.py.
All functions return (dict, http_status) tuples.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import os
import time
import datetime as _dt
from listings import write_core
from intake.normalize import normalize_phone

import db
import db.deals as deal_rules
from db.deal_source import deal_fee_vnd, fee_state, NO_FEE_NOTE_VI
import db.gate as gate
import db.matching as matching
import db.listing_rules as listing_rules
from db import vntime
from db import bridge_links
from db import broker_contacts
from core import utils
from core import config
from db.validate import choice
from db import client_rules
from db.client_rules import CLIENT_STATUS_LABEL


# FEERENT 5 (B1, Khanh duyet nguyen van 11/12): the error when a TrueNest client's deal has no listed rent and none typed.
RENT_REQUIRED_VI = "Nhập tiền nhà mỗi tháng để tính phí giới thiệu."


def parse_text_api(kind, text, broker_id=None):
    """R10 parser endpoint. Parsers are pure and this function never writes."""
    if not isinstance(text, str) or len(text) > 5000:
        return {"error": "bad_text"}, 400
    if kind == "listing":
        from ai import listing_ai
        from intake import parser as listing_parser
        from core import schema
        parsed = listing_ai.read_listing(text)
        fields, notice_vi = listing_rules.listing_area_notice(
            parsed["fields"], broker_id)
        score, _ = schema.quality_score(fields, 0)
        intake_kind, _ = listing_parser.intake_verdict(text)
        out = {"fields": fields, "missing": parsed["missing"],
               "quality_score": score, "intake_kind": intake_kind}
        district_options = listing_rules.district_options(fields)
        if district_options:
            out["district_options"] = district_options
        notices = [notice_vi] if notice_vi else []
        amenity_notice = listing_rules.auto_amenities_notice(fields)
        if amenity_notice:
            notices.append(amenity_notice)
        from intake import bundle70
        options = bundle70.unit_options(text)
        if len(options) >= 2:     # SPLIT70: one question replaces the several-prices warning and the table question
            from core.utils import get_pronoun
            out["unit_options"] = options
            out["unit_question"] = bundle70.question(options, get_pronoun(broker_id))[0]
        else:
            price_notice = listing_rules.several_prices_notice(text)
            if price_notice:
                notices.append(price_notice)
            table_question = listing_rules.price_table_question(text)
            if table_question:
                notices.append(table_question)
        if intake_kind == "renter_request":
            notices.append("Nội dung này có vẻ là nhu cầu tìm thuê nhà.")
        elif intake_kind == "not_rental":
            notices.append("Nội dung này không giống một bài cho thuê.")
        if notices:
            out["notice_vi"] = "\n".join(notices)
        return out, 200
    if kind == "client":
        from broker_clients.feat_clients import parse_client_freetext
        parsed = parse_client_freetext(text)
        out = {"fields": parsed, "urgency": parsed["urgency"]}
        if parsed.get("area_outside"):
            out["notice_vi"] = client_rules.area_outside_text(
                parsed["area_outside"], broker_id=broker_id)
        elif parsed.get("area_unknown"):  # Khanh 17/11 (f): same sentence as the bot
            out["notice_vi"] = client_rules.area_unknown_text(
                parsed["area_unknown"], broker_id=broker_id)
        return out, 200
    return {"error": "bad_kind", "field": "kind"}, 400


def premium_status_api(broker_id):
    """R14, deliberately avoiding get_tier's expiry downgrade write."""
    tier = db.gate.effective_tier(broker_id)
    b = db.get_broker(broker_id) or {}
    expires = b.get("tier_expires_at")
    pending = db.get_pending_premium_request(broker_id)
    trials = {}
    for feature, limit in db.TRIAL_LIMITS.items():
        if db.TIER_ORDER.get(tier, 0) >= db.TIER_ORDER[db.TRIAL_TIER[feature]]:
            remaining = -1
        else:
            remaining = max(0, limit - db.get_trial_usage(broker_id, feature))
        trials[feature] = {"remaining": remaining, "limit": limit}
    plans = db.brokers.plan_cards()
    safe = db.gate.payment_safe_mode()
    if safe:    # PAYSAFE (P3): no price, no transfer, no fee note inside Telegram; the web page keeps them
        plans = [{k: v for k, v in card.items() if k not in ("transfer_info", "price_vnd", "note_vi")}
                 for card in plans]
    out = {"tier": tier, "tier_expires_at": expires,
           "trial_available": db.gate.personal_trial_available(broker_id),
           "pending": ({k: pending.get(k) for k in ("id", "tier_requested", "created_at")}
                       if pending else None), "trials": trials, "plans": plans, "safe_mode": safe}
    if safe:
        out["account_code"] = str(broker_id)
    return out, 200


# ---------------------------------------------------------------- referral

def get_referral_api(broker_id):
    """GET /api/referral — invite link + progress + reward status."""
    prog = db.get_referral_progress(broker_id)
    username = (os.getenv("BOT_USERNAME", "") or "").lstrip("@")
    link = f"https://t.me/{username}?start=ref_{broker_id}" if username else ""
    return {
        "link": link,
        "invited": prog["invited"],
        "qualified": prog["qualified"],
        "needed": prog["needed"],
        "reward_months_active": db.active_referral_months(broker_id),
        "max_stack": db.referral._cfg("REFERRAL_MAX_STACK"),
    }, 200


# ---------------------------------------------------------------- clients

def _client_statuses():
    """Writable statuses with the shared labels, for the mini app picker."""
    return [{"status": s, "label": CLIENT_STATUS_LABEL[s]}
            for s in client_rules._WRITABLE_STATUSES]


def _client_field_error(exc, broker_id=None):
    """400 body for a client FieldError, with the bot's field-specific text."""
    body = {"error": "bad_field", "field": exc.field, "reason": exc.reason,
            "fields": exc.fields,
            "error_vi": client_rules.client_error_text(exc.field, exc.reason, broker_id)}
    if exc.suggested_value is not None:
        body["suggested_value"] = exc.suggested_value
    return body, 400


def _client_errors(errors, broker_id=None):
    from db.validate import combined_field_error
    return _client_field_error(combined_field_error(errors), broker_id)

def _shown_phone(c):
    """(phone as the broker may see it, hidden?) - UX-FIX Q1-B: a /s/ renter's number stays masked
    until the broker confirms the viewing."""
    phone = c.get("phone") or ""
    hidden = bool(phone) and bool(c.get("phone_hidden"))
    return (client_rules.mask_phone(phone) if hidden else phone), hidden


def _mask_notes(notes, viewing_id):
    """A viewing's notes hide phone-shaped numbers while its /s/ booking is still unconfirmed."""
    if notes and viewing_id and viewing_id in db.share.hidden_contact_viewing_ids([viewing_id]):
        from db.reply_log import mask_phones
        return mask_phones(notes)
    return notes


def _source_titles(broker_id, clients):
    """VIEWINGTIME 1b: {listing_id: display name} of the homes the clients came from ("" when deleted)."""
    ids = [c.get("source_listing_id") for c in clients if c.get("source_listing_id")]
    found = db.listing_titles(broker_id, ids) if ids else {}
    return {i: (_listing_title(found[i]) if i in found and found[i].get("status") != "deleted" else "")
            for i in ids}


def _client_summary(c, source_titles=None):
    """Compact dict for list views."""
    if source_titles is None:
        source_titles = _source_titles(c.get("broker_id"), [c])
    phone, phone_hidden = _shown_phone(c)
    bedroom_choices = client_rules.client_bedroom_choices(c)
    bedroom_label = client_rules.bedroom_choices_label(bedroom_choices)
    return {
        "id": c["id"],
        "name": c.get("name") or client_rules.CLIENT_NAME_EMPTY_TEXT,
        "phone": phone,
        "phone_text": phone or client_rules.CLIENT_PHONE_EMPTY_TEXT,
        "phone_hidden": phone_hidden,
        "status": c.get("status"),
        "status_vi": CLIENT_STATUS_LABEL.get(c.get("status"), c.get("status")),
        "urgency": c.get("urgency"),
        "req_summary": (client_rules.client_req_summary(c)
                        or c.get("requirements_raw") or "—"),
        "notes": c.get("notes") or "",
        "updated_at": c.get("updated_at"),
        "accepted_bedrooms": bedroom_choices,
        "bedroom_label": bedroom_label,
        "bedroom_choice_labels": client_rules.bedroom_choice_labels_for_values(bedroom_choices),
        "source": c.get("source") or "unknown",
        "source_listing_id": c.get("source_listing_id") or None,
        "source_listing_title": source_titles.get(c.get("source_listing_id"), ""),
        "needs_requirements": not matching.client_is_matchable(c),
    }


def list_clients_api(broker_id, status=None, q=None):
    """GET /api/clients — broker's clients, urgency-first."""
    if status is not None:
        choice(status, "status", db.CLIENT_STATUSES)
    clients = db.list_clients(broker_id, status=status, limit=10000)
    if q:
        needle = q.lower()
        clients = [c for c in clients if needle in " ".join(
            (c.get("name") or "", _shown_phone(c)[0])).lower()]
    next_viewings = db.client_next_viewings(broker_id)
    source_titles = _source_titles(broker_id, clients)
    items = []
    for c in clients:
        item = _client_summary(c, source_titles)
        item["following"] = c.get("status") not in db.clients.CLOSED_CLIENT_STATUSES
        # BWFIX2 B: a closed client (rented / cancelled) shows no "hẹn xem" line on the list.
        item["next_viewing"] = next_viewings.get(c["id"]) if item["following"] else None
        items.append(item)
    return {"clients": items, "following_count": db.following_client_count(broker_id),
            "status_counts": db.client_status_counts(broker_id),
            "statuses": _client_statuses()}, 200



def _deal_client_name(broker_id, d):
    """Tên khách của deal: ghi tay trên deal, nếu trống thì lấy từ hồ sơ khách gắn (client_id)."""
    name = (d.get("client_name") or "").strip()
    if name or not d.get("client_id"):
        return name
    c = db.get_client(d["client_id"], broker_id=broker_id)
    return (c.get("name") or "").strip() if c else ""


def _is_building_exclusion(area):
    return isinstance(area, dict) and bool(area.get("building") or area.get("level") == "building")


def _excluded_buildings(areas):
    """CLIENTREAD2: the building names a client refuses (excluded_areas keeps them as {"building": name})."""
    return [a.get("building") or a.get("name") for a in (areas or []) if _is_building_exclusion(a)]


def _with_excluded_buildings(areas, names):
    """Replace the building exclusions in excluded_areas by names, keep district/ward exclusions."""
    names = db.clients.clean_text_list(names, "excluded_buildings")
    return [a for a in (areas or []) if not _is_building_exclusion(a)] + [{"building": n} for n in names]


def get_client_api(broker_id, client_id):
    """GET /api/client/<id> — detail + viewings."""
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    out = _client_summary(c)
    out["contact_channel"] = db.share.client_contact_channel(client_id)
    out["requirements_raw"] = c.get("requirements_raw") or ""
    out["budget_min"] = c.get("budget_min")
    out["budget_max"] = c.get("budget_max")
    out["budget_approx"] = bool(c.get("budget_approx"))
    out["bedrooms"] = c.get("bedrooms")
    out["accepted_bedrooms"] = client_rules.client_bedroom_choices(c)
    out["bedroom_label"] = client_rules.bedroom_choices_label(out["accepted_bedrooms"])
    out["bedroom_choice_labels"] = client_rules.bedroom_choice_labels_for_values(out["accepted_bedrooms"])
    out["district"] = c.get("district")
    out["ward"] = c.get("ward")
    out["accepted_areas"] = c.get("accepted_areas") or []
    out["area_label"] = client_rules.client_area_label(c)
    out["property_type"] = c.get("property_type")
    out["move_in_date"] = c.get("move_in_date") or None
    out["move_in_text"] = (client_rules.move_in_text(c["move_in_date"])
                           if c.get("move_in_date") else "")
    out["pets"] = c.get("pets") or None
    out["lease_months"] = c.get("lease_months")
    out["want_amenities"] = c.get("want_amenities") or []
    out["want_views"] = c.get("want_views") or []
    out["want_lease_type"] = c.get("want_lease_type") or None
    out["needs_foreigner_ok"] = bool(c.get("needs_foreigner_ok"))
    out["needs_ev"] = bool(c.get("needs_ev"))
    out["contacts"] = c.get("contacts") or []
    out["preferred_buildings"] = c.get("preferred_buildings") or []
    out["excluded_buildings"] = _excluded_buildings(c.get("excluded_areas"))
    out["wants_labels"] = client_rules.client_wants_labels(c)
    out["gender"] = c.get("gender") or None
    out["language"] = c.get("language") or None
    out["sent_listings"] = c.get("sent_listings") or []
    import db.viewings as viewing_rules
    out["viewed_listings"] = viewing_rules.seen_listing_ids(c)
    def listing_id(value):
        return value.get("id") if isinstance(value, dict) else value

    listing_ids = [listing_id(v) for v in
                   out["sent_listings"] + out["viewed_listings"]]
    titles = db.listing_titles(broker_id, listing_ids)
    def listing_item(value, sent=False):
        lid = listing_id(value)
        if lid not in titles:
            return None
        item = {"id": lid, "title": _listing_title(titles.get(lid, {})),
                "price_vnd": (titles.get(lid, {}).get("parsed") or {}).get("price_vnd"),
                "status": titles.get(lid, {}).get("status")}
        if sent and isinstance(value, dict) and "sent_at" in value:
            item["sent_at"] = value["sent_at"]
        return item
    out["sent_listings"] = [item for item in
                            (listing_item(v, sent=True) for v in out["sent_listings"])
                            if item]
    out["viewed_listings"] = [item for item in
                              (listing_item(v) for v in out["viewed_listings"])
                              if item]
    out["notes_list"] = [line for line in (c.get("notes") or "").splitlines() if line]
    out["closed"] = c.get("status") == "cancelled"
    # XBROKER2: same entry state as the Căn hợp screen (db.xbroker.entry_for_client).
    if out["closed"]:
        out["xbroker"], out["has_match"] = None, False
    else:
        _xb, _mc = db.xbroker.entry_and_match_count(broker_id, client_id)
        out["xbroker"], out["has_match"] = _xb, _mc > 0
        if out["needs_requirements"]:     # VIEWINGTIME 1b: "Thêm nhu cầu" replaces the entry
            out["xbroker"] = None
    out["similar_listings"] = []
    if out["needs_requirements"] and not out["closed"] and c.get("source_listing_id"):
        import api as _api
        if not gate.feature_refusal(broker_id, "auto_match"):
            try:
                out["similar_listings"] = _api.similar_cards(broker_id, c, limit=5)
            except Exception:
                out["similar_listings"] = []
    out["statuses"] = _client_statuses()
    # viewings for this client
    try:
        from broker_clients.feat_viewings import parse_feedback_map
        vws = db.client_viewings(client_id, broker_id=broker_id)
        now = vntime.now()
        out["viewings"] = []
        for v in vws[:20]:
            state = viewing_rules.viewing_state(v, now=now)
            out["viewings"].append({
                "id": v["id"],
                "scheduled_at": v.get("scheduled_at"),
                "status": v.get("status"),
                "state": state,
                "status_label": viewing_rules.status_label(state),
                "listing_ids": v.get("listing_ids") or [],
                "listing_titles": [_listing_title(db.listing_titles(broker_id, v.get("listing_ids") or {}).get(lid, {}))
                                   for lid in v.get("listing_ids") or []],
                "notes": _mask_notes(v.get("notes") or "", v["id"]),
                "feedback": parse_feedback_map(v),
            })
    except Exception:
        out["viewings"] = []
    return out, 200


def _queue_client_match_notice(broker_id, client_id):
    from db.client_match_notice import queue_client_match_notice
    queue_client_match_notice(broker_id, client_id)


def create_client_api(broker_id, data):
    """POST /api/clients — create a client.

    A duplicate of an open client (same phone, else same name) is asked
    about, never blocked: 409 duplicate_client with the candidates, unless
    the body carries duplicate_action "new".
    """
    try:
        return _create_client(broker_id, data or {})
    except db.FieldError as exc:
        return _client_field_error(exc, broker_id)


def _create_client(broker_id, data):
    errors = client_rules.validate_client_fields(
        {k: data[k] for k in ("name", "requirements_raw") if k in data},
        creating=True)
    if errors:
        return _client_errors(errors, broker_id)
    name = data["name"].strip()
    allowed = {"name", "phone", "requirements_raw", "urgency", "budget_min",
               "budget_max", "bedrooms", "accepted_bedrooms", "district", "ward", "property_type",
                "move_in_date", "pets", "lease_months", "budget_approx", "accepted_areas", "gender", "language", "duplicate_action",
                "excluded_buildings", *db.clients.WANT_FIELDS, *db.clients.TEXT_LIST_FIELDS}
    unknown = set(data) - allowed
    if unknown:
        errors = [db.FieldError(name, "unknown_field") for name in sorted(unknown)]
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    duplicate_action = data.get("duplicate_action")
    if duplicate_action is not None:
        choice(duplicate_action, "duplicate_action", ("ask", "new"))
    req = {}
    if data.get("budget_max") is not None:
        req["max_price"] = data["budget_max"]
    if data.get("budget_min") is not None:
        req["min_price"] = data["budget_min"]
    br = data.get("bedrooms")
    if br not in (None, ""):
        req["bedrooms"] = br
    if "accepted_bedrooms" in data:
        req.update(client_rules.bedroom_choice_fields(data["accepted_bedrooms"]))
    if "accepted_areas" in data:
        req["accepted_areas"] = data["accepted_areas"]
    if data.get("district"):
        if not isinstance(data["district"], str):
            raise db.FieldError("district", "bad_type")
        req["district"] = data["district"].strip()
    if data.get("ward"):
        if not isinstance(data["ward"], str):
            raise db.FieldError("ward", "bad_type")
        req["ward"] = data["ward"].strip()
    outside_place = client_rules.outside_area_place(req)
    if data.get("property_type"):
        if not isinstance(data["property_type"], str):
            raise db.FieldError("property_type", "bad_type")
        req["property_type"] = data["property_type"].strip()
    if data.get("budget_approx"):
        req["budget_approx"] = True
    for key in ("move_in_date", "pets", "lease_months", *db.clients.WANT_FIELDS):
        if key in data:
            req[key] = data[key]
    raw = (data.get("requirements_raw") or "").strip()
    language = data.get("language") if "language" in data else client_rules.read_client_language(raw)
    # CLIENTREAD (Khanh 28/11): the pasted text gives the same exclusions and client note as the bot paste,
    # whatever the form sends (the form has no field for them yet).
    pasted = client_rules.read_client_requirements(raw) if raw else {}
    if "excluded_areas" in data:
        req["excluded_areas"] = data["excluded_areas"]
    elif pasted.get("excluded_areas"):
        req["excluded_areas"] = pasted["excluded_areas"]
    # CLIENTREAD2: the form sends what the broker kept or typed; without it the pasted text decides.
    if "excluded_buildings" in data:
        req["excluded_areas"] = _with_excluded_buildings(req.get("excluded_areas"), data["excluded_buildings"])
    for key in db.clients.TEXT_LIST_FIELDS:
        value = data[key] if key in data else pasted.get(key)
        if value:
            req[key] = db.clients.clean_text_list(value, key)
    if not isinstance(data.get("phone", ""), str):
        raise db.FieldError("phone", "bad_type")
    phone = (data.get("phone") or "").strip()
    if phone:
        phones = normalize_phone(phone)
        if not phones:
            raise db.FieldError("phone", "bad_phone")
        phone = phones[0]
    if duplicate_action != "new":
        duplicates = client_rules.find_duplicate_clients(broker_id, phone, name)
        if duplicates:
            return {"error": "duplicate_client", "error_vi": client_rules.duplicate_client_text(broker_id),
                    "candidates": [{
                        "id": c["id"], "name": c.get("name") or "—",
                        "phone": _shown_phone(c)[0],
                        "status": c.get("status"),
                        "status_vi": CLIENT_STATUS_LABEL.get(c.get("status"),
                                                             c.get("status")),
                        "row_text": client_rules.duplicate_client_row(c),
                    } for c in duplicates]}, 409
    cid = db.create_client(
        broker_id,
        name=name, phone=phone, requirements_raw=raw,
        requirements=req,
        urgency=data.get("urgency") or "normal",
        gender=client_rules.clean_gender(data.get("gender")),
        language=language,
        status="new",
    )
    note = client_rules.paste_note_text(pasted)
    if note:
        db.add_note(cid, note, broker_id=broker_id)
    _queue_client_match_notice(broker_id, cid)      # PILOTBUG D (T13): web -> outbox -> bot M1
    out = {"id": cid, "client": get_client_api(broker_id, cid)[0]}
    if outside_place:
        out["notice_vi"] = client_rules.area_outside_text(
            outside_place, broker_id=broker_id, saved=True)
    return out, 201


def update_client_api(broker_id, client_id, fields):
    """PUT /api/client/<id> — update allowed fields.

    Status goes through the shared rule: contact time moves only on a real
    change, and ask_commission is true on a real change to contracted or
    rented (the mini app then offers to record the commission).
    """
    try:
        return _update_client(broker_id, client_id, fields)
    except db.FieldError as exc:
        return _client_field_error(exc, broker_id)


def _update_client(broker_id, client_id, fields):
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    if "notes" in (fields or {}):
        raise db.FieldError("notes", "use_notes_route")
    allowed = {"name", "phone", "requirements_raw", "status",
               "urgency", "budget_min", "budget_max",
               "bedrooms", "accepted_bedrooms", "district", "ward", "property_type", "move_in_date",
                "pets", "lease_months", "budget_approx", "accepted_areas", "gender", "language",
               "excluded_buildings", *db.clients.WANT_FIELDS, *db.clients.TEXT_LIST_FIELDS}
    unknown = set(fields or {}) - allowed
    if unknown:
        errors = [db.FieldError(name, "unknown_field") for name in sorted(unknown)]
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    clean = dict(fields or {})
    if "gender" in clean:
        clean["gender"] = client_rules.clean_gender(clean["gender"])
    if "accepted_bedrooms" in clean:
        choices = clean.pop("accepted_bedrooms")
        clean.update(client_rules.bedroom_choice_fields(choices, c))
    if "excluded_buildings" in clean:
        clean["excluded_areas"] = _with_excluded_buildings(c.get("excluded_areas"), clean.pop("excluded_buildings"))
    for key in db.clients.TEXT_LIST_FIELDS:
        if key in clean:
            clean[key] = db.clients.clean_text_list(clean[key], key)
    outside_place = client_rules.outside_area_place(clean)
    if not clean:
        return {"error": "no_fields"}, 400
    errors = client_rules.validate_client_fields(
        {k: v for k, v in clean.items()
         if k == "name" or (k == "requirements_raw" and v is not None)},
        creating=False)
    if errors:
        return _client_errors(errors, broker_id)
    if "name" in clean:
        clean["name"] = clean["name"].strip()
    if "phone" in clean and isinstance(clean["phone"], str) and c.get("phone_hidden") \
            and clean["phone"].strip() == _shown_phone(c)[0]:
        clean.pop("phone")      # the edit form sends back the masked number it was shown: keep the real one
    if "phone" in clean:
        if not isinstance(clean["phone"], str):
            raise db.FieldError("phone", "bad_type")
        clean["phone"] = (clean["phone"] or "").strip()
        if clean["phone"]:
            phones = normalize_phone(clean["phone"])
            if not phones:
                raise db.FieldError("phone", "bad_phone")
            clean["phone"] = phones[0]
    status = clean.pop("status", None)
    if status is not None:
        # Legacy "viewing" still reads, but is not written any more
        # (same reason word as db.update_client).
        if status == "viewing":
            raise db.FieldError("status", "legacy_status")
        if status != "cancelled":
            choice(status, "status", client_rules._WRITABLE_STATUSES)
    changed = {k: v for k, v in clean.items() if c.get(k) != v}
    if changed and not db.update_client(client_id, broker_id=broker_id, **changed):
        return {"error": "not_found"}, 404
    updated = list(changed)
    if changed:
        _queue_client_match_notice(broker_id, client_id)
    ask_commission = False
    if status is not None:
        result = client_rules.set_client_status(broker_id, client_id, status)
        if not result["ok"]:
            if result.get("kind") == "use_cancel":
                return {"error": "use_cancel", "error_vi": result["text_vi"]}, 400
            return {"error": "not_found"}, 404
        if result["changed"]:
            updated.append("status")
        ask_commission = result["ask_commission"]
    out = {"updated": updated, "ask_commission": ask_commission,
           "client": get_client_api(broker_id, client_id)[0]}
    if outside_place:
        out["notice_vi"] = client_rules.area_outside_text(
            outside_place, broker_id=broker_id, saved=True)
    return out, 200


def add_client_note_api(broker_id, client_id, note):
    """POST /api/client/<id>/notes — append a note."""
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    if note is None:
        note = ""
    errors = client_rules.validate_client_fields({"notes": note}, creating=False)
    if errors:
        return _client_errors(errors, broker_id)
    note = note.strip()
    if not note:
        return {"error": "empty"}, 400
    db.add_note(client_id, note, broker_id=broker_id)
    return {"ok": True}, 200


def cancel_client_api(broker_id, client_id):
    """POST /api/client/<id>/cancel — the web "delete": close as cancelled.

    The row is kept (owner decision 18/10/2026), exactly like the bot.
    Repeating it is harmless: the second call changes nothing.
    """
    c = db.get_client(client_id)
    if not c or c.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    result = client_rules.cancel_client(broker_id, client_id)
    if not result["ok"]:
        return {"error": "not_found"}, 404
    return {"id": client_id, "cancelled": True, "changed": result["changed"],
            "client": get_client_api(broker_id, client_id)[0]}, 200


def reopen_client_api(broker_id, client_id):
    """POST /api/client/<id>/reopen — restore a cancelled client to new."""
    result = client_rules.reopen_client(broker_id, client_id, source="web")
    if not result["ok"]:
        status = 404 if result["kind"] == "not_found" else 400
        return {"error": result["kind"]}, status
    return {"id": client_id, "reopened": True, "changed": result["changed"],
            "client": get_client_api(broker_id, client_id)[0]}, 200


# ---------------------------------------------------------------- viewings

def _viewing_time_from_body(data):
    """scheduled_at (epoch) or date + time (Vietnam wall clock) -> epoch."""
    if data.get("scheduled_at") in (None, ""):
        if not (data.get("date") and data.get("time")):
            raise db.FieldError("scheduled_at", "required")
        try:
            wall = _dt.datetime.fromisoformat(f"{data['date']}T{data['time']}")
            if wall.tzinfo is not None:
                raise ValueError
            return vntime.to_ts(wall)
        except (TypeError, ValueError):
            raise db.FieldError("scheduled_at", "bad_date") from None
    from db.validate import to_epoch
    return to_epoch(data.get("scheduled_at"), "scheduled_at")


def _viewing_refusal_response(result):
    """write_core viewing refusal -> (body, status); one shape for every
    viewing route.  Field refusals keep the bad_field shape of the server."""
    kind = result.get("kind")
    if kind in ("bad_time", "too_many_listings"):
        return {"error": "bad_field", "field": result["field"], "reason": result["reason"],
                "fields": [{"field": result["field"], "reason": result["reason"]}],
                "error_vi": result["text_vi"]}, 400
    if kind in ("hour_required", "hour_outside_band", "hour_too_soon"):
        return {"error": kind, "field": "time", "error_vi": result["text_vi"],
                "band_hours": result.get("band_hours") or []}, 400
    if kind == "client_cancelled":
        return {"error": kind, "error_vi": result["text_vi"]}, 400
    if kind in ("client_match", "client_profile_required"):
        # Same shape as POST /api/deals and duplicate_client (one component).
        return {"error": kind, "error_vi": result["text_vi"],
                "candidates": [{"id": c["id"], "name": c.get("name") or "—",
                                "phone": _shown_phone(c)[0], "status": c.get("status"),
                                "status_vi": CLIENT_STATUS_LABEL.get(c.get("status"), c.get("status"))}
                               for c in result["candidates"]]}, 409
    if kind in ("viewing_closed", "not_pending", "too_early"):
        return {"error": kind, "error_vi": result["text_vi"],
                "status": result.get("status")}, 409
    if kind in ("bad_outcome", "feedback_bad_type", "feedback_foreign_listing",
                "feedback_too_long"):
        return {"error": kind, "error_vi": result.get("text_vi")}, 400
    body = {"error": "not_found"}
    if result.get("text_vi"):
        body["error_vi"] = result["text_vi"]
    return body, 404


def _overlap_warnings(result):
    ids = result.get("overlap_warning") or []
    warnings = [{"code": "time_overlap", "viewing_id": vid} for vid in ids]
    out = {"warnings": warnings}
    if ids:
        out["warning_vi"] = write_core.VIEWING_OVERLAP_TEXT.format(n=len(ids))
    return out


def create_viewing_api(broker_id, data):
    """POST /api/viewings — schedule a viewing (rules in write_core)."""
    data = data or {}
    unknown = set(data) - {"client_id", "client_name", "listing_ids", "date", "time", "scheduled_at", "notes"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    if not isinstance(data.get("client_name", ""), str):
        raise db.FieldError("client_name", "bad_type")
    if not data.get("client_id") and not (data.get("client_name") or "").strip():
        raise db.FieldError("client_id", "required")
    # A viewing without a time used to be stored at "now"; the app always
    # sends one, so a missing time is a client bug -> 400 (17/10/2026)
    scheduled_at = _viewing_time_from_body(data)
    if not isinstance(data.get("client_name", ""), str) or len((data.get("client_name") or "").strip()) > 100:
        raise db.FieldError("client_name", "out_of_range")
    if not isinstance(data.get("notes", ""), str) or len((data.get("notes") or "").strip()) > 1000:
        raise db.FieldError("notes", "out_of_range")
    result = write_core.schedule_viewing(
        broker_id, client_id=data.get("client_id"),
        client_name=(data.get("client_name") or "").strip(),
        listing_ids=data.get("listing_ids") or [], scheduled_at=scheduled_at,
        notes=(data.get("notes") or "").strip())
    if not result.get("ok"):
        return _viewing_refusal_response(result)
    return {"id": result["viewing_id"], "scheduled_at": scheduled_at,
            **_overlap_warnings(result)}, 201


def _listing_title(row):
    return listing_rules.listing_display_name(row.get("parsed") or {})


def _band_hours(v):
    """Hours the broker may still confirm for a pending booking with a part of the day."""
    import datetime as _dt
    from db import viewing_bands, vntime
    try:
        day = _dt.datetime.fromtimestamp(float(v["scheduled_at"]), vntime.VN_TZ).date()
    except (TypeError, ValueError, KeyError):
        return []
    return viewing_bands.confirmable_hours(day, v.get("preferred_band"))


def _viewing_item(v, listings, flags=None, *, photo_token=None):
    from broker_clients.feat_viewings import parse_feedback_map
    from db.viewings import is_no_show, status_label, viewing_state
    state = viewing_state(v)
    band = v.get("preferred_band") or None
    source = v.get("source") or ("share" if v.get("status") == "pending" else "broker")
    homes = db.viewings.viewing_homes(
        v.get("broker_id"), v.get("listing_ids") or [], photo_token=photo_token)
    booking = db.share.booking_for_viewing(v.get("id"))
    released = db.share.released_contact_for_viewing(v.get("id"))
    # BOOKALL 08/12: the answer for each home of the visit (pending / ok) and whether it waited > 2 awake hours
    from db import viewing_listings
    states = viewing_listings.states_map(v["id"]) if v.get("id") else {}
    for home in homes:
        home["state"] = states.get(home.get("id")) or "pending"
    late = (v.get("status") == "pending" or "pending" in states.values()) and viewing_listings.is_late(
        v.get("created_at") or 0)
    return {
        "listing_states": {lid: states.get(lid) or "pending" for lid in v.get("listing_ids") or []},
        "late": bool(late),
        "confirmed_at": v.get("confirmed_at"),
        "preferred_band": band,
        "band_hours": _band_hours(v) if band and v.get("status") == "pending" else [],
        "id": v["id"],
        "client_id": v.get("client_id"),
        "client_name": v.get("client_name") or "",
        "listing_ids": v.get("listing_ids") or [],
        "scheduled_at": v.get("scheduled_at"),
        "status": v.get("status"),
        "state": state,
        "status_label": status_label(state),
        "no_show": is_no_show(v),
        "notes": _mask_notes(v.get("notes") or "", v["id"]),
        "feedback": parse_feedback_map(v),
        "listing_titles": [_listing_title(listings[lid]) for lid in v.get("listing_ids") or [] if lid in listings],
        "address": [((listings[lid].get("parsed") or {}).get("street"))
                    for lid in v.get("listing_ids") or [] if lid in listings],
        "homes": homes,
        "contact_channel": booking.get("contact_channel") if booking else None,
        "contact_link": released.get("link") if released else None,
        "time_notice_text": db.viewings.time_notice_text(v, homes),
        "source": source,
        "source_label": v.get("source_label") or
                        ("Khách thuê" if source == "renter" else
                         "Trang giới thiệu căn" if source == "share" else ""),
        "target": v.get("target") or "/viewings/" + v["id"],
        # OUTCOMEUI: a TrueNest viewing (released renter contact) is answered per home on /viewings/:id/outcome
        "truenest": bool((flags or {}).get(v["id"])),
        "outcome_open": bool((flags or {}).get(v["id"], {}).get("open")),
        "outcome_happened": (flags or {}).get(v["id"], {}).get("happened"),
        **({"request_id": v["request_id"]} if v.get("request_id") else {}),
    }


def list_viewings_api(broker_id, scope="upcoming", *, photo_token=None):
    """GET /api/viewings — the shared overview (db.viewings.viewings_overview).

    Pro only, like the bot (Q10). scope upcoming = overview "upcoming";
    past = "awaiting_feedback" + "past"; all = the three.  Every response
    also carries the awaiting-feedback list the bot shows on /viewings."""
    if scope not in ("upcoming", "past", "all"):
        return {"error": "bad_scope", "field": "scope"}, 400
    refusal = gate.feature_refusal(broker_id, "viewings", source="web", readonly=True)
    if refusal:
        return {"error": refusal["kind"], "error_vi": refusal["text_vi"],
                "feature": refusal["feature"], "required_tier": refusal["required_tier"]}, 403
    import db.viewings as viewing_rules
    overview = viewing_rules.viewings_overview(broker_id)
    from db import renter as renter_rules
    renter_pending = renter_rules.pending_viewing_requests(broker_id)
    if scope == "upcoming":
        vws = overview["upcoming"] + renter_pending
    elif scope == "past":
        vws = overview["awaiting_feedback"] + overview["past"]
    else:
        vws = overview["upcoming"] + renter_pending + overview["awaiting_feedback"] + overview["past"]
    every = overview["upcoming"] + renter_pending + overview["awaiting_feedback"] + overview["past"]
    ids = [lid for v in every for lid in (v.get("listing_ids") or [])]
    listings = db.listing_titles(broker_id, ids)
    from db import deal_outcome
    flags = deal_outcome.truenest_flags(broker_id, [v["id"] for v in every])
    return {"viewings": [_viewing_item(v, listings, flags, photo_token=photo_token) for v in vws],
            "awaiting_feedback": [_viewing_item(v, listings, flags, photo_token=photo_token)
                                  for v in overview["awaiting_feedback"]],
            "pending_count": sum(v.get("status") == "pending" for v in every)}, 200


def _viewing_write_response(broker_id, result):
    if not result.get("ok"):
        return _viewing_refusal_response(result)
    v = db.get_viewing(result["viewing_id"])
    listings = db.listing_titles(broker_id, v.get("listing_ids") or [])
    out = {"id": v["id"], "status": v.get("status"), "changed": bool(result.get("changed")),
           "viewing": _viewing_item(v, listings)}
    if "overlap_warning" in result:
        out.update(_overlap_warnings(result))
    return out, 200


def close_viewing_api(broker_id, viewing_id, outcome, data=None):
    """POST /api/viewing/<id>/cancel (outcome cancelled or no_show) and
    /done.  The row is kept; a repeat is 200 with changed false."""
    data = data or {}
    if outcome == "done":
        if data.get("liked") is True and set(data) == {"liked"}:
            return _viewing_write_response(
                broker_id, write_core.close_viewing_liked(broker_id, viewing_id))
        unknown = set(data) - {"feedback"}
        if unknown:
            from db.validate import combined_field_error
            raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
        result = write_core.close_viewing_with_feedback(
            broker_id, viewing_id, data.get("feedback", {}))
    else:
        result = write_core.close_viewing(broker_id, viewing_id, outcome)
    return _viewing_write_response(broker_id, result)


def confirm_viewing_api(broker_id, viewing_id, data=None):
    """POST /api/viewing/<id>/confirm — accept a pending booking.

    Body {} (booking without a part of the day) or {"time": "HH:MM"} (the hour the broker picks
    inside the booked part of the day)."""
    data = data or {}
    unknown = set(data) - {"time", "listings"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    ok_ids = data.get("listings")        # BOOKALL 08/12: homes whose owner agreed (None = all)
    if ok_ids is not None and not isinstance(ok_ids, list):
        raise db.FieldError("listings", "bad_type")
    return _viewing_write_response(
        broker_id, write_core.confirm_viewing(
            broker_id, viewing_id, source="web", hour=data.get("time"), ok_listing_ids=ok_ids))


def answer_viewing_listing_api(broker_id, viewing_id, listing_id, data=None):
    """POST /api/viewing/<id>/listing/<listing>/answer {ok: true|false} — BOOKALL 08/12: answer ONE home of a visit
    (a home the guest added to a fixed visit). false = it cannot be seen; the last home gone closes the visit."""
    data = data or {}
    if set(data) - {"ok"} or not isinstance(data.get("ok"), bool):
        raise db.FieldError("ok", "required")
    result = write_core.answer_viewing_listing(broker_id, viewing_id, listing_id, data["ok"], source="web")
    if not result.get("ok"):
        if result.get("kind") == "listing_not_in_viewing":
            return {"error": result["kind"], "error_vi": result["text_vi"]}, 404
        return _viewing_refusal_response(result)
    if data["ok"]:
        db.share.mark_share_confirmed(viewing_id, listing_id=listing_id)
    return _viewing_write_response(broker_id, result)


def reschedule_viewing_api(broker_id, viewing_id, data):
    """POST /api/viewing/<id>/reschedule — body scheduled_at or date + time."""
    data = data or {}
    unknown = set(data) - {"date", "time", "scheduled_at"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    new_time = _viewing_time_from_body(data)
    return _viewing_write_response(
        broker_id, write_core.reschedule_viewing(broker_id, viewing_id, new_time, source="web"))


def decline_viewing_api(broker_id, viewing_id):
    """POST /api/viewing/<id>/decline — turn down a pending booking."""
    return _viewing_write_response(
        broker_id, write_core.decline_viewing(broker_id, viewing_id, source="web"))


# ---------------------------------------------------------------- deals / commission

def list_deals_api(broker_id, month=None, months=None):
    """GET /api/deals — deals with monthly summary.

    month: "YYYY-MM" or None for current month.
    """
    refusal = gate.feature_refusal(broker_id, "commission", readonly=True)
    if refusal:
        return {"error": refusal["kind"], "error_vi": refusal["text_vi"],
                "feature": refusal["feature"], "required_tier": refusal["required_tier"]}, 403
    import datetime as _dt
    from db import vntime
    if months is not None:
        try:
            months = int(months)
        except (TypeError, ValueError):
            return {"error": "bad_field", "field": "months"}, 400
        if not 1 <= months <= 12:
            return {"error": "bad_field", "field": "months"}, 400
        now = vntime.now()
        end_month = _dt.datetime(now.year, now.month, 1)
        start_year = end_month.year
        start_month = end_month.month - months + 1
        while start_month <= 0:
            start_year -= 1
            start_month += 12
        start_month_dt = _dt.datetime(start_year, start_month, 1)
        next_month = end_month.month + 1
        next_year = end_month.year + (1 if next_month > 12 else 0)
        next_month = 1 if next_month > 12 else next_month
        by_month = deal_rules.deal_month_summaries(
            broker_id, vntime.to_ts(start_month_dt),
            vntime.to_ts(_dt.datetime(next_year, next_month, 1)))
        rows = {row["month"]: row for row in by_month}
        result = []
        for offset in range(months - 1, -1, -1):
            m = end_month.month - offset
            y = end_month.year
            while m <= 0:
                y -= 1
                m += 12
            key = f"{y:04d}-{m:02d}"
            result.append(rows.get(key, {"month": key, "paid_count": 0,
                                         "paid_commission_vnd": 0,
                                         "owed_count": 0,
                                         "owed_commission_vnd": 0,
                                         "total_commission_vnd": 0,
                                         "fee_paid_vnd": 0,
                                         "fee_owed_vnd": 0}))
        if not gate.fee_is_shown(broker_id):
            for row in result:
                row["fee_paid_vnd"] = None
                row["fee_owed_vnd"] = None
        return {"by_month": result}, 200

    try:
        summary = deal_rules.month_summary(broker_id, month)
    except ValueError:
        return {"error": "bad_month"}, 400
    deals = summary["deals"]
    closed = []
    negotiating = []
    for d in deals:
        amt = d.get("commission_vnd") or 0
        paid = bool(d.get("paid"))
        item = {
            "id": d["id"],
            "client_name": _deal_client_name(broker_id, d),
            "listing_id": d.get("listing_id") or "",
            "commission_vnd": amt,
            "rent_vnd": _deal_rent_vnd(d),       # NOCOMM 13/12: a deal saved without a commission shows its rent
            "paid": paid,
            "fee_paid": paid,
            "platform_fee_vnd": None,
            "notes": d.get("notes") or "",
            "closed_at": d.get("closed_at"),
            "can_edit": not paid and d.get("bill_sent_at") is None,
            "bill_pending": d.get("bill_sent_at") is not None,
        }
        if not gate.fee_is_shown_for_deal(d):
            item["fee_paid"] = None
            item["platform_fee_vnd"] = None
        else:
            # COMMREC 29/11: the row's own fee, so a no-fee deal is not labelled "Chờ phí" when another deal owes.
            item["platform_fee_vnd"] = deal_fee_vnd(d)
        item["listing_title"] = deal_rules.deal_listing_label(broker_id, d) or None
        if gate.deal_counts_as_settled(d):
            closed.append(item)
        else:
            negotiating.append(item)
    output = {
        "month_total": summary["total_commission_vnd"],
        "fee_paid_vnd": summary["fee_paid_vnd"],
        "fee_owed_vnd": summary["fee_owed_vnd"],
        "month": summary["month"],
        "closed": closed,
        "negotiating": negotiating,
    }
    if not gate.fee_is_shown(broker_id):
        output["fee_paid_vnd"] = None
        output["fee_owed_vnd"] = None
    else:
        output["fee_paid_vnd"] = summary["fee_paid_vnd"]
        output["fee_owed_vnd"] = summary["fee_owed_vnd"]
    return output, 200


def _deal_rent_vnd(deal):
    """NOCOMM 13/12: the monthly rent of a deal - the one typed, else the base its fee was worked from; None if neither."""
    value = int((deal or {}).get("rent_price_vnd") or (deal or {}).get("fee_base_vnd") or 0)
    return value or None


def create_deal_api(broker_id, data, *, require_client=False, route_status=200):
    """POST /api/deals — record a deal/commission."""
    data = data or {}
    data = data or {}
    unknown = set(data) - {"client_id", "client_name", "listing_id", "commission_amount", "closed_at", "closed_date", "notes",
                              "rent_price_vnd", "move_in_date", "lease_months"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    if not isinstance(data.get("client_name", ""), str):
        raise db.FieldError("client_name", "bad_type")
    if require_client and not data.get("client_id") and not (data.get("client_name") or "").strip():
        raise db.FieldError("client_id", "required")
    if not isinstance(data.get("client_name", ""), str) or len((data.get("client_name") or "").strip()) > 100:
        raise db.FieldError("client_name", "out_of_range")
    if not isinstance(data.get("notes", ""), str) or len((data.get("notes") or "").strip()) > 1000:
        raise db.FieldError("notes", "out_of_range")
    closed_at = data.get("closed_at")
    if closed_at in (None, "") and data.get("closed_date") not in (None, ""):
        try:
            wall = _dt.datetime.fromisoformat(data["closed_date"])
            if wall.tzinfo is not None:
                raise ValueError
            closed_at = vntime.to_ts(wall)
        except (TypeError, ValueError):
            raise db.FieldError("closed_date", "bad_date") from None
    if closed_at not in (None, ""):
        from db.validate import to_epoch
        closed_at = to_epoch(closed_at, "closed_at")
    try:
        result = write_core.record_deal(
            broker_id, client_id=data.get("client_id"), client_name=(data.get("client_name") or "").strip(),
            listing_id=data.get("listing_id"), commission_vnd=data.get("commission_amount"),
            closed_at=closed_at, notes=(data.get("notes") or "").strip(),
            rent_price_vnd=data.get("rent_price_vnd"), move_in_date=data.get("move_in_date"),
            lease_months=data.get("lease_months"))
    except db.FieldError as exc:
        if exc.field == "rent_price_vnd" and exc.reason == "required":
            # FEERENT 5 (B1, Khanh duyet nguyen van 11/12): a TrueNest client's deal with no listed rent to base the fee on
            return {"error": "bad_field", "field": exc.field, "reason": exc.reason, "error_vi": RENT_REQUIRED_VI}, 400
        if exc.field in ("rent_price_vnd", "move_in_date", "lease_months"):
            raise
        if require_client:
            if exc.field == "commission_vnd":
                raise db.FieldError("commission_amount", exc.reason,
                                    exc.suggested_value)
            raise
        return {"error": "bad_amount"}, 400
    if result.get("kind") == "client_cancelled":
        return {"error": result["kind"], "error_vi": result["text_vi"]}, 400
    if result.get("kind") in ("client_match", "client_profile_required"):
        return {"error": result["kind"], "error_vi": result["text_vi"],
                "candidates": [{"id": c["id"], "name": c.get("name") or "—",
                                "phone": _shown_phone(c)[0], "status": c.get("status"),
                                "status_vi": CLIENT_STATUS_LABEL.get(c.get("status"), c.get("status"))}
                               for c in result["candidates"]]}, 409
    if result.get("kind") == "not_found":
        return {"error": "not_found"}, 404
    if result.get("kind") == "duplicate_deal":
        return {"error": "duplicate_deal", "existing_id": db.recent_duplicate_deal_id(
            broker_id, data.get("client_id"), data.get("listing_id"))}, 409
    deal = result["deal"]
    # DEAL30 D5: bank text and fee block only for a charged TrueNest deal (record_deal decides, bot = web).
    show_fee = bool(result.get("enqueue_deal_fee_instructions")) and gate.fee_is_shown(broker_id)
    if show_fee:
        db.queue_notification("deal_fee_instructions", payload={"broker_id": broker_id, "deal_id": result["deal_id"]})
    fee = deal_fee_vnd(deal)
    state = fee_state(deal, gate.fee_is_shown_for_deal(deal))
    return {"id": result["deal_id"], "commission_vnd": deal.get("commission_vnd"),
            # NOCOMM 13/12 M8: the done card shows the rent + lease months when no commission was typed
            "rent_vnd": _deal_rent_vnd(deal), "lease_months": deal.get("lease_months"),
            "fee": ({"platform_fee_vnd": fee, "rate": float(deal.get("fee_rate") or 0), "paid": False,
                    "bank": db.settings.get("PAYMENT_BANK"), "momo": db.settings.get("PAYMENT_MOMO"),
                    "transfer_note": result["deal_id"][-6:]} if show_fee else None),
            # COMMREC 29/11: why there is no fee block, one rule with the bot's message (db.deal_source.fee_state).
            "fee_state": state,
            "fee_note_vi": NO_FEE_NOTE_VI if state == "none" else None,
            "listing_rented": bool(result.get("listing_rented")),
            # XRENTCONFIRM: the bot tells A the owner was asked; the app shows the same sentence (BOT = MINI APP)
            "owner_asked_text": result.get("owner_asked_text"),
            "client_status": "rented" if data.get("client_id") else None}, route_status


def _deal_write_item(deal, changed):
    paid = bool(deal.get("paid"))
    return {"id": deal["id"], "commission_vnd": deal.get("commission_vnd"),
             "platform_fee_vnd": (deal_fee_vnd(deal)
                                   if gate.fee_is_shown_for_deal(deal) else None),
            "closed_at": deal.get("closed_at"), "notes": deal.get("notes") or "",
             "fee_paid": paid if gate.fee_is_shown_for_deal(deal) else None,
            "changed": changed,
            "can_edit": not paid and deal.get("bill_sent_at") is None,
            "bill_pending": deal.get("bill_sent_at") is not None}


def get_deal_api(broker_id, deal_id):
    """GET /api/deal/<id> - one deal of the caller (ownership is checked by the route)."""
    refusal = gate.feature_refusal(broker_id, "commission", readonly=True)
    if refusal:
        return {"error": refusal["kind"], "error_vi": refusal["text_vi"],
                "feature": refusal["feature"], "required_tier": refusal["required_tier"]}, 403
    deal = db.get_deal(deal_id)
    if not deal or deal.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    paid = bool(deal.get("paid"))
    shown = gate.fee_is_shown_for_deal(deal)
    move_in, move_in_source = deal.get("move_in_date"), "deal"
    if not move_in:
        client = (db.get_client(deal["client_id"], broker_id=broker_id)
                  if deal.get("client_id") else None)
        move_in = (client or {}).get("move_in_date") or None
        move_in_source = "client" if move_in else None
    return {"id": deal["id"], "client_id": deal.get("client_id"),
            "client_name": _deal_client_name(broker_id, deal),
            "listing_id": deal.get("listing_id") or "",
            "listing_title": deal_rules.deal_listing_label(broker_id, deal) or None,
            "commission_vnd": deal.get("commission_vnd"),
            "platform_fee_vnd": deal_fee_vnd(deal) if shown else None,
            "rent_price_vnd": deal.get("rent_price_vnd"),
            "lease_months": deal.get("lease_months"),
            "rent_vnd": _deal_rent_vnd(deal),
            "move_in_date": move_in, "move_in_source": move_in_source,
            "closed_at": deal.get("closed_at"), "paid": paid,
            "bill_sent_at": deal.get("bill_sent_at"), "received_at": deal.get("received_at"),
            "can_edit": not paid and deal.get("bill_sent_at") is None,
            "bill_pending": deal.get("bill_sent_at") is not None}, 200


def post_preview_api(broker_id):
    """GET /api/post/preview — render saved settings without writing a post."""
    result = listing_rules.preview_post_for(broker_id)
    if not result["ok"]:
        return {"error": result["kind"],
                "error_vi": result["error_vi"]}, 400
    return {"listing": result["listing"], "lang": result["lang"],
            "text": result["text"]}, 200


def _queue_deal_audit(broker_id, deal_id, action, field=None):
    """Queue exactly the admin-visible audit row created by a shared write."""
    for row in db.audit_for_admin(0, broker_id):
        if row["deal_id"] == deal_id and row["action"] == action and row["source"] == "web" and (field is None or row["field"] == field):
            notification_kind = "deal_changed"
            db.queue_notification(notification_kind, payload={"audit_id": row["id"]})
            return


def update_deal_api(broker_id, deal_id, data):
    """PUT /api/deal/<id>; validation and persistence stay in write_core."""
    data = data or {}
    allowed = {"commission_amount", "closed_date", "closed_at", "notes",
               "rent_price_vnd", "move_in_date", "lease_months"}
    unknown = set(data) - allowed
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(key, "unknown_field") for key in sorted(unknown)])
    supplied = [key for key in allowed if key in data]
    if not supplied:
        return {"error": "nothing_to_change"}, 400
    if "closed_date" in data and "closed_at" in data:
        return {"error": "bad_field", "field": "closed_at", "reason": "duplicate_field"}, 400
    fields = []
    if "commission_amount" in data:
        fields.append(("commission_vnd", data["commission_amount"]))
    if "closed_date" in data:
        fields.append(("closed_at", data["closed_date"]))
    if "closed_at" in data:
        fields.append(("closed_at", data["closed_at"]))
    if "notes" in data:
        fields.append(("notes", data["notes"]))
    for extra in ("rent_price_vnd", "move_in_date", "lease_months"):
        if extra in data:
            fields.append((extra, data[extra]))
    # Validate every proposed value before committing any field.
    for field, value in fields:
        write_core.deal_edit_value(field, value)
    changed = []
    deal = None
    for field, value in fields:
        result = write_core.save_deal_edit(broker_id, deal_id, broker_id, "web", field, value)
        if not result["ok"]:
            return {"error": "not_found"}, 404
        changed.extend(result["changed"])
        deal = result["deal"]
        if field == "commission_vnd" and result["changed"]:
            _queue_deal_audit(broker_id, deal_id, "edit", "commission_vnd")
    return _deal_write_item(deal, changed), 200


def cancel_deal_api(broker_id, deal_id):
    """POST /api/deal/<id>/cancel; one shared delete and one queued notice."""
    result = write_core.cancel_deal_with_client_status(broker_id, deal_id, broker_id, "web")
    if not result["ok"]:
        return {"error": "not_found"}, 404
    _queue_deal_audit(broker_id, deal_id, "delete")
    return {"id": deal_id, "deleted": True,
            "client_status": (result["client"] or {}).get("status"),
            "client_has_other_deals": result["client_has_other_deals"],
            "ask_client_status": result["ask_client_status"],
            "client": result["client"],
            # FLOWFIX-D F15: same question the bot asks (db.deals.reopen_question_after_delete), or null.
            "reopen": db.deals.reopen_question_after_delete(broker_id, result["deal"])}, 200


def reopen_listing_api(broker_id, listing_id, data):
    """POST /api/listing/<id>/reopen {choice: "free"|"rented"} - FLOWFIX-D F15 answer to "Mở lại căn này?"."""
    data = data or {}
    if set(data) - {"choice"} or data.get("choice") not in ("free", "rented"):
        raise db.FieldError("choice", "bad_value")
    result = db.deals.answer_reopen_after_delete(broker_id, listing_id, data["choice"], source="webapp")
    if not result["ok"]:
        return {"error": result["kind"], "error_vi": db.deals.REOPEN_STALE_VI}, 409
    return {"ok": True, "kind": result["kind"], "status": result["status"],
            "message_vi": (db.deals.REOPEN_DONE_FREE_VI if result["kind"] == "reopened"
                           else db.deals.REOPEN_DONE_KEEP_VI)}, 200


# ---------------------------------------------------------------- broker profile

def _profile_share_mode(broker_id):
    """AVAIL L3: the Cài đặt block {mode, title, options} (same payload as GET /api/share-mode); None if it cannot be built."""
    try:
        import sys
        _api = sys.modules.get('api') or sys.modules.get('webapp.api') or __import__('api')   # the module that imported us
        body, status = _api.get_share_mode(broker_id)
        return body if status == 200 else None
    except Exception:
        return None


def get_profile_api(broker_id, first_name=None):
    """GET /api/profile — broker info + reputation + stats."""
    b = db.get_broker(broker_id) or {}
    score = utils.broker_profile_score(broker_id)
    counts = db.brokers.profile_listing_counts(broker_id)
    stats = {"total_listings": counts["total"], "active_listings": counts["active"]}
    try:
        listings = db.list_broker_listings(
            broker_id, limit=10000, offset=0,
            statuses=tuple(s for s in db.LISTING_STATUSES if s != "deleted"))
        stats["rented_listings"] = len(
            [l for l in listings if l.get("status") == "rented"])
    except Exception:
        stats = {"total_listings": 0, "active_listings": 0,
                 "rented_listings": 0}
    # view count from shares
    try:
        shares = db.list_share_pages(broker_id)
        stats["share_views"] = sum(s.get("view_count") or 0 for s in shares)
    except Exception:
        stats["share_views"] = 0
    try:
        stats["deals_this_month"] = int(db.deals.month_summary(broker_id)["count"])
    except Exception:
        stats["deals_this_month"] = 0
    profile = {
        "name": (b.get("name") or "").strip() or db.brokers.broker_display_name(b) or b.get("username") or "",
        "first_name": (first_name or "").strip(),
        "phone": b.get("phone") or "",
        "zalo": b.get("zalo") or "",
        "facebook": b.get("facebook") or "",
        "pronoun": db.brokers.broker_pronoun_choice(broker_id, broker=b),
        "ui_lang": db.core.get_broker_ui_lang(broker_id),     # BOTLANG 09/12
        "address": db.brokers.broker_pronoun(broker_id, broker=b),
        "work_areas": db.brokers.broker_work_areas(b),
        "bio": b.get("bio") or "",
        "tier": db.gate.effective_tier(broker_id),
        "tier_expires_at": b.get("tier_expires_at"),
        "score": score.get("score"),
        "completeness": score.get("completeness"),
        "freshness": score.get("freshness"),
        "complete_listings": score.get("complete_listings"),
        "fresh_listings": score.get("fresh_listings"),
        "false_refresh_reports": score.get("false_refresh_reports") or 0,
        "is_admin": config.is_admin(broker_id),
        "pilot_mode_enabled": gate.pilot_mode_status().get("enabled", False),
        "stats": stats,
        # Cài đặt v3: dòng phụ của «Liên kết Zalo / WhatsApp» (Khanh 27/11), một lần gọi với hồ sơ.
        "bridges": bridge_links.link_status(broker_id),
        # AVAIL L3: Cài đặt › «Khi chia sẻ căn cho khách» (cùng nội dung GET /api/share-mode), không thêm lệnh gọi cho trang Cài đặt.
        "share_mode": _profile_share_mode(broker_id),
        # CONTACTSET 29/11: Cài đặt › Thông tin liên lạc (Telegram / Zalo / WhatsApp + công tắc hiện trên /s/).
        "contacts": broker_contacts.view(b),
    }
    try:   # TRIALPROFILE 10/12: dòng «Dùng thử x/N» ở Hồ sơ, cùng nguồn với trang chính (today.pilot).
        from core import pilot_progress
        profile["pilot"] = pilot_progress.broker_summary(broker_id)
    except Exception:
        profile["pilot"] = {}
    profile["sponsor_credit"] = {
        "available": db.sponsor_credit.available(broker_id),
        "show": db.gate.sponsor_enabled() or db.sponsor_credit.has_history(broker_id),
    }
    return profile, 200


def set_test_tier_api(broker_id, tier):
    """PUT /api/admin/test-tier — owner-only test entitlement switch."""
    result = db.brokers.set_test_tier(broker_id, tier)
    if result["kind"] == "not_admin":
        return {"error": result["kind"], "error_vi": result["text_vi"]}, 403
    if result["kind"] != "ok":
        return {"error": result["kind"], "error_vi": result["text_vi"]}, 400
    return result, 200


def update_profile_api(broker_id, fields):
    """PUT /api/profile — update display name / phone / pronoun."""
    extra = ("work_areas", "bio")
    allowed = {"display_name", "name", "phone", "zalo", "facebook", "pronoun", "ui_lang", *extra}
    clean = dict(fields or {})
    if not clean:
        return {"error": "no_fields"}, 400
    if set(clean) - allowed:
        return {"error": "bad_field", "field": sorted(set(clean) - allowed)[0]}, 400
    # BOTLANG (Khanh 09/12): the mini app language, read by the broker bot. Only 'vi' / 'en'; checked before any write.
    if "ui_lang" in clean and clean["ui_lang"] not in db.core.UI_LANGS:
        return {"error": "bad_field", "field": "ui_lang", "reason": "bad_value"}, 400
    ui_lang = clean.pop("ui_lang", None)
    try:
        for field in extra:        # check both before any write
            if field in clean:
                db.brokers.validate_profile_extra(field, clean[field])
        for field, value in clean.items():
            if field in extra:
                db.brokers.save_profile_extra(broker_id, field, value)
            else:
                db.brokers.update_broker_contact(
                    broker_id, "name" if field == "display_name" else field, value)
    except db.FieldError as exc:
        return {"error": "bad_field", "field": exc.field, "reason": exc.reason,
                "error_vi": db.brokers.contact_refusal_text(exc.field, exc.reason, broker_id)}, 400
    if ui_lang is not None:          # after the other fields, so a refused field writes nothing
        db.core.set_broker_ui_lang(broker_id, ui_lang)
        return {"ok": True, "ui_lang": ui_lang}, 200
    return {"ok": True}, 200


# ---------------------------------------------------------------- listing defaults (BRIDGEQA2 M6)

def get_listing_defaults_api(broker_id):
    """GET /api/listing-defaults - the four fields in FIELDS order, the caller's value or null."""
    from db import listing_defaults as ld
    current = ld.get_defaults(broker_id)
    return {"fields": [
        {"field": f, "label": ld.FIELD_LABELS[f], "value": current.get(f),
         "choices": [{"value": v, "label": lab} for v, lab in ld.choices(f)]}
        for f in ld.FIELDS]}, 200


def put_listing_defaults_api(broker_id, body):
    """PUT /api/listing-defaults {field, value}; value null = clear. The owner is the caller."""
    from db import listing_defaults as ld
    body = body if isinstance(body, dict) else {}
    field, value = body.get("field"), body.get("value")
    try:
        if not isinstance(field, str):
            raise db.FieldError(str(field), "bad_field")
        if value is None:
            ld.clear_default(broker_id, field)
        elif isinstance(value, (str, int)) and not isinstance(value, bool):
            ld.set_default(broker_id, field, value)
        else:
            raise db.FieldError(field, "bad_value")
    except db.FieldError as exc:
        return {"error": "bad_field", "field": exc.field, "reason": exc.reason}, 400
    return {"ok": True}, 200


# ---------------------------------------------------------------- notify prefs

def get_notify_prefs_api(broker_id):
    """GET /api/notify/prefs."""
    prefs = db.get_notify_prefs(broker_id)
    # Chữ nhãn thuộc về bot (db.core.NOTIFY_PREF_LABELS); web chỉ thêm một
    # biểu tượng trình bày, để hai bề mặt không tự đặt tên khác nhau.
    emojis = {
        "notify_match": "🎯", "notify_quality": "📉", "notify_trial": "🎁",
        "notify_booking": "📅", "notify_viewing": "📅", "notify_digest": "📰",
        "notify_followup": "🔔", "notify_news": "📣",
    }
    labels = dict(db.NOTIFY_PREF_LABELS, **db.NOTIFY_WEB_LABELS)
    return {"prefs": [
        {"key": k, "label": (emojis.get(k, "") + " " + labels.get(k, k)).strip(), "enabled": bool(v)}
        for k, v in prefs.items()
    ], "quiet": db.get_quiet_hours(broker_id)}, 200


def set_notify_pref_api(broker_id, pref, value):
    """PUT /api/notify/prefs — toggle one preference."""
    if pref == "quiet":
        # N1-fix: quiet hours {"mode", "start", "end"}; bad value -> 400, nothing saved
        try:
            quiet = db.set_quiet_hours(broker_id, value)
        except db.FieldError as e:
            return {"error": "bad_quiet", "reason": e.reason}, 400
        return {"ok": True, "pref": "quiet", "quiet": quiet}, 200
    if pref not in db.NOTIFY_PREFS and pref not in db.NOTIFY_WEB_PREFS:
        return {"error": "unknown_pref"}, 400
    # bool("false") is True: the db layer reads "false"/"0"/"off" as off and
    # refuses anything else (FieldError -> 400)
    from db.validate import to_bool
    enabled = to_bool(value, "enabled")
    db.set_notify_pref(broker_id, pref, enabled)
    return {"ok": True, "pref": pref, "enabled": enabled}, 200


# ---------------------------------------------------------------- premium

def request_premium_api(broker_id, tier):
    """Broker asks for a Premium upgrade."""
    if db.gate.payment_safe_mode():     # PAYSAFE (P3): the mini app no longer takes payment requests
        from db import paysafe_text
        return {"error": "gone", "error_vi": paysafe_text.R0_VI}, 410
    refusal = db.brokers.premium_request_refusal(broker_id, tier)
    if refusal:
        return {"error": refusal["kind"], "error_vi": refusal["text_vi"]}, (409 if refusal["kind"] != "bad_tier" else 400)
    rid = db.create_premium_request(broker_id, tier_requested=tier)
    # Notify Khanh via outbox -> bot DM (same as bot flow's direct DM).
    # Without this, webapp upgrade requests sit silently in the DB.
    try:
        broker = db.get_broker(broker_id) or {}
        db.queue_notification(
            "premium_request", None,
            {"broker_id": broker_id,
             "request_id": rid,
             "tier": tier,
             "broker_name": (broker.get("display_name")
                             or broker.get("username")
                             or str(broker_id))})
    except Exception:
        pass
    return {"id": rid, "tier": tier}, 200


def start_personal_trial_api(broker_id):
    """POST /api/premium/trial through the shared domain transition."""
    result = db.gate.start_personal_trial(broker_id)
    if result["kind"] == "started":
        return result, 200
    return {"error": result["kind"], "error_vi": result["text_vi"]}, 409


def viewing_outcome_api(broker_id, viewing_id, data):
    """POST /api/viewing/<id>/outcome - DEAL30 D6, same rules as the bot's dov:/dol: buttons (db.deal_outcome).
    Body: {"happened": true|false} or {"listing_id": id, "outcome": closed|closing|considering|dropped}."""
    from db import deal_outcome
    data = data or {}
    unknown = set(data) - {"happened", "listing_id", "outcome", "no_show"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    try:
        if "no_show" in data:
            if data["no_show"] is not True:
                raise db.FieldError("no_show", "bad_type")
            return _truenest_no_show(broker_id, viewing_id)
        if "happened" in data:
            if not isinstance(data["happened"], bool):
                raise db.FieldError("happened", "bad_type")
            result = deal_outcome.record_happened(broker_id, viewing_id, data["happened"], "webapp")
            return {"ok": True, **result}, 200
        if "listing_id" in data or "outcome" in data:
            if not isinstance(data.get("listing_id"), str) or not data.get("listing_id"):
                raise db.FieldError("listing_id", "required")
            result = deal_outcome.record_listing_outcome(
                broker_id, viewing_id, data["listing_id"], data.get("outcome"), "webapp")
            _retire_home_messages(broker_id, viewing_id, data["listing_id"], data.get("outcome"))
            return {"ok": True, **result}, 200
    except LookupError:
        return {"error": "not_found"}, 404
    except ValueError as exc:
        if str(exc) == deal_outcome.TOO_EARLY:
            from db import viewings as viewing_rules
            return {"error": "too_early", "error_vi": viewing_rules.RESULT_TOO_EARLY_TEXT}, 409
        return {"error": str(exc) or "bad_value"}, 400
    return {"error": "nothing_to_change"}, 400


def _retire_home_messages(broker_id, viewing_id, listing_id, outcome):
    """OUTCOMEUI: a result written from the app retires the bot's per-home question(s) so an old button cannot overwrite it.
    The bot sends the edit (outbox row `viewing_home_done`, handled in feat_match.send_outbox_notifications);
    listing_id None = the whole viewing (no-show). Never fails the save."""
    try:
        from db import deal_outcome
        index = None
        if listing_id is not None:
            viewing = db.get_viewing(viewing_id) or {}
            ids = viewing.get("listing_ids") or []
            if listing_id not in ids:
                return
            index = ids.index(listing_id)
            text = "✓ Đã ghi: " + deal_outcome.OUTCOME_DONE_VI.get(outcome, str(outcome))
        else:
            text = "✓ Khách không đến"
        if deal_outcome.home_messages(viewing_id):
            db.queue_notification("viewing_home_done", payload={
                "viewing_id": viewing_id, "broker_id": broker_id, "home_index": index, "text": text})
    except Exception:
        pass


def _truenest_no_show(broker_id, viewing_id):
    """OUTCOMEUI: "Khách không đến" for a TrueNest viewing, same steps as the bot (feat_viewings vw_noshow "y"):
    refuse when a home already has an outcome, close the viewing as no_show, then record happened = False."""
    from db import deal_outcome
    if not deal_outcome.is_truenest_viewing(viewing_id, broker_id):
        return {"error": "not_found"}, 404
    allowed = deal_outcome.can_record_no_show(broker_id, viewing_id)
    if not allowed.get("ok"):
        if allowed.get("reason") == "too_early":
            from db import viewings as viewing_rules
            return {"error": "too_early", "error_vi": viewing_rules.RESULT_TOO_EARLY_TEXT}, 409
        if allowed.get("reason") in ("has_outcome", "happened"):
            return {"error": "has_outcome",
                    "error_vi": "Buổi này đã có căn ghi kết quả nên không ghi khách không đến được."}, 409
        return {"error": "not_found"}, 404
    result = write_core.close_viewing(broker_id, viewing_id, "no_show")
    if not result.get("ok"):
        return _viewing_refusal_response(result)
    recorded = deal_outcome.record_happened(broker_id, viewing_id, False, "webapp", first_only=True)
    _retire_home_messages(broker_id, viewing_id, None, None)
    v = db.get_viewing(viewing_id) or {}
    return {"ok": True, "no_show": True, "viewing_id": viewing_id, "client_id": v.get("client_id"),
            "client_name": v.get("client_name") or "", "changed": recorded["changed"]}, 200


def viewing_outcome_info_api(broker_id, viewing_id):
    """GET /api/viewing/<id>/outcome - what /viewings/:id/outcome shows: the TrueNest viewing and one row per home
    with the outcome already recorded (db.deal_outcome, the data the bot keeps). Another broker's viewing or one
    that is not a TrueNest viewing = 404."""
    from db import deal_outcome
    import api as api_main
    info = deal_outcome.truenest_viewing_info(broker_id, viewing_id)
    if not info:
        # owned but not a TrueNest viewing (own client) = 409; not owned or missing = 404 (ownership matrix)
        v = db.get_viewing(viewing_id)
        if v and v.get("broker_id") == broker_id:
            return {"error": "not_truenest"}, 409
        return {"error": "not_found"}, 404
    viewing, outcomes = info["viewing"], info["outcomes"]
    homes = []
    for lid in viewing["listing_ids"]:
        row = db.get_listing(lid)
        if not row or row.get("broker_id") != broker_id:
            homes.append({"listing_id": lid, "title": "Căn đã xem", "sub": "", "photo": "",
                          "outcome": outcomes.get(lid)})
            continue
        s = api_main.listing_summary(row, viewer_id=broker_id)
        photo = next((p for p in (s.get("photos") or []) if p and (p.get("thumbnail") or p.get("web_url"))), {})
        homes.append({"listing_id": lid, "title": _listing_title(row),
                      "sub": " · ".join(x for x in (s.get("district"), s.get("price")) if x),
                      "photo": photo.get("thumbnail") or photo.get("web_url") or "",
                      "outcome": outcomes.get(lid)})
    return {"viewing_id": viewing_id, "client_id": info["intent"].get("client_id"),
            "client_name": viewing.get("client_name") or "", "scheduled_at": viewing.get("scheduled_at"),
            "status": viewing.get("status"), "happened": info["happened"],
            "open": viewing.get("status") != "cancelled" and not deal_outcome.is_answered(viewing_id),
            "homes": homes}, 200


def rented_by_api(broker_id, listing_id, data):
    """POST /api/listing/<id>/rented-by - DEAL30 D7 answer: {"request_id": id} = yes, {"request_id": null} = another."""
    from db import deal_outcome
    data = data or {}
    unknown = set(data) - {"request_id"}
    if unknown or "request_id" not in data or not (data["request_id"] is None or isinstance(data["request_id"], str)):
        raise db.FieldError("request_id", "bad_type")
    if db.get_listing(listing_id) is None or db.get_listing(listing_id).get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    try:
        result = deal_outcome.answer_rented_by(broker_id, listing_id, data["request_id"], "webapp")
    except LookupError:
        return {"error": "not_found"}, 404
    return {"ok": True, **result}, 200
