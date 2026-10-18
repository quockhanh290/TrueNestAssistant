"""API logic for the TrueNest broker webapp.

All data access goes through the parent package's db.py — no duplicated
SQL or schema knowledge here. Functions take plain arguments and return
(JSON-serializable dict, http_status) tuples.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import db  # noqa: E402
import utils  # noqa: E402
import schema as master_schema  # noqa: E402
import config  # noqa: E402
import write_core  # noqa: E402


# ---------------------------------------------------------------- helpers

def _fmt_price(vnd):
    """12_500_000 -> '12.5tr', 7_000_000 -> '7tr'."""
    if not vnd:
        return "—"
    try:
        tr = float(vnd) / 1_000_000
    except (TypeError, ValueError):
        return "—"
    s = f"{tr:.1f}".rstrip("0").rstrip(".")
    return f"{s}tr"


def _bedroom_label(br, ptype):
    if ptype == "studio":
        return "Studio"
    if br is None:
        return "—"
    try:
        n = int(float(br))
    except (TypeError, ValueError):
        return "—"
    return f"{n}PN"


def _title(parsed):
    """Short title like '2PN An Thượng' or 'Studio Monarchy'."""
    br = _bedroom_label(parsed.get("bedrooms"), parsed.get("property_type"))
    place = parsed.get("building_name") or parsed.get("district") or ""
    return f"{br} {place}".strip()


def listing_summary(row):
    """Compact dict for the list view. Fields follow canonical master schema."""
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    photo_count = len(row.get("photo_file_ids") or [])
    score, _ = master_schema.quality_score(p, photo_count)
    return {
        "id": row["id"],
        "title": _title(p),
        "price": _fmt_price(p.get("price_vnd")),
        "price_vnd": p.get("price_vnd"),
        "bedrooms": p.get("bedrooms"),
        "bedroom_label": _bedroom_label(p.get("bedrooms"),
                                        p.get("property_type")),
        "area_m2": p.get("area_m2"),
        "bathrooms": p.get("bathrooms"),
        "district": p.get("district"),
        "status": row.get("status"),
        "photo_count": photo_count,
        "photo_urls": list(row.get("photo_urls") or []),
        "has_post": bool(db._parse_saved_post(row.get("saved_post"))),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
        # last time the broker confirmed it is still available (freshness);
        # updated_at moves on any edit (17/10/2026)
        "confirmed_at": db.confirmed_ts(row),
        "quality_score": score,
        "amenities": p.get("amenities") or [],
        "highlights": p.get("highlights") or [],
    }


def listing_detail(row):
    """Full detail dict for the detail view. Fields follow canonical master schema."""
    p = master_schema.normalize_parsed(row.get("parsed") or {})
    d = listing_summary(row)
    photo_count = len(row.get("photo_file_ids") or [])
    score, missing = master_schema.quality_score(p, photo_count)
    d.update({
        "raw_text": row.get("raw_text", ""),
        "description": p.get("description", ""),
        "address": p.get("street"),
        "building_name": p.get("building_name"),
        "furnishing": p.get("furnishing"),
        "pet_friendly": p.get("pet_friendly"),
        "amenities": p.get("amenities"),
        "highlights": p.get("highlights"),
        "phone": p.get("primary_phone"),
        "deposit_months": p.get("deposit_months"),
        "available_from": p.get("available_from"),
        "min_lease_months": p.get("min_lease_months"),
        "electricity_price": p.get("electricity_price"),
        "water_price": p.get("water_price"),
        "ward": p.get("ward"),
        "property_type": p.get("property_type"),
        "floor_number": p.get("floor_number"),
        "unit_number": p.get("unit_number"),
        "management_fee": p.get("management_fee"),
        "balcony_direction": p.get("balcony_direction"),
        "view": p.get("view"),
        "alley_info": p.get("alley_info"),
        "house_floors": p.get("house_floors"),
        "post_langs": db.get_saved_post_langs(row["id"]),
        "missing_fields": row.get("missing_fields") or [],
        "quality_score": score,
        "quality_missing": missing,
        "quality_breakdown": master_schema.quality_breakdown(p, photo_count)[1],
        "schema_version": "1.0",
        "photos_deep_link": _photos_deep_link(row["id"]),
    })
    return d


def _photos_deep_link(listing_id):
    """Telegram entry point for adding photos to a pending web listing."""
    username = (getattr(config, "BOT_USERNAME", "") or "").strip().lstrip("@")
    safe = str(listing_id).lower().replace(":", "_")
    if not all(c.isascii() and (c.islower() or c.isdigit() or c == "_")
               for c in safe):
        safe = ""
    return f"https://t.me/{username}?start=photos_{safe}" if username and safe else None


# ---------------------------------------------------------------- endpoints

def get_listings(broker_id, q=None, bedrooms=None, status=None,
                 limit=50, offset=0, min_price=None, max_price=None,
                 min_score=None, district=None, furnishing=None,
                 pet_friendly=None, min_area=None, property_type=None,
                 ids=None):
    """GET /api/listings — filters map to schema FILTER_GROUPS.

    ids: optional list of listing IDs to return (broker ownership checked).
    Used by batch deep links (?view=batch&ids=...).
    """
    # Batch/deep-link mode: return exactly these IDs (ownership-checked).
    if ids:
        items = []
        for lid in ids:
            row = db.get_listing(lid)
            if (row and row.get("broker_id") == broker_id
                    and row.get("status") != "deleted"):
                items.append(listing_summary(row))
        return {"items": items, "total": len(items),
                "limit": limit, "offset": 0,
                "filter_groups": getattr(master_schema, "FILTER_GROUPS", {})}, 200

    filters = {}
    if bedrooms:
        if bedrooms == "studio":
            filters["property_type"] = "studio"
        elif bedrooms.endswith("+"):
            try:
                filters["min_bedrooms"] = float(bedrooms[:-1])
            except ValueError:
                pass
        else:
            try:
                filters["bedrooms"] = float(bedrooms)
            except ValueError:
                pass
    if status:
        filters["status"] = status
    if property_type:
        filters["property_type"] = property_type
    if district:
        filters["district"] = district

    if filters:
        candidate_total = db.count_search(broker_id, filters)
        rows = db.search_listings(broker_id, filters,
                                  limit=candidate_total, offset=0)
    else:
        # Keep the unfiltered inventory view aligned with search_listings():
        # deleted records are an audit trail, not mini-app inventory.
        candidate_total = db.count_search(broker_id, {})
        rows = db.search_listings(broker_id, {}, limit=candidate_total,
                                  offset=0)

    items = []
    for r in rows:
        p = master_schema.normalize_parsed(r.get("parsed") or {})
        photo_count = len(r.get("photo_file_ids") or [])
        score, _ = master_schema.quality_score(p, photo_count)

        # Python-side filters (not in db.search_listings)
        price = p.get("price_vnd")
        if min_price and (not price or price < min_price):
            continue
        if max_price and (not price or price > max_price):
            continue
        if min_score and score < min_score:
            continue
        if furnishing and p.get("furnishing") != furnishing:
            continue
        if pet_friendly is not None and p.get("pet_friendly") != pet_friendly:
            continue
        area = p.get("area_m2")
        if min_area and (not area or area < min_area):
            continue

        summary = listing_summary(r)
        if q:
            ql = q.lower()
            searchable = " ".join(str(p.get(k) or "") for k in
                                    ("building_name", "street", "district"))
            if ql not in (summary["title"] + " " + searchable).lower():
                continue
        items.append(summary)

    total = len(items)
    items = items[offset:offset + limit]
    return {"items": items, "total": total,
            "limit": limit, "offset": offset,
            "status_counts": db.listing_status_counts(broker_id),
            "filter_groups": getattr(master_schema, "FILTER_GROUPS", {})}, 200


def get_client_matches(broker_id, client_id, include_stale=False, limit=30):
    """R1: the same cross-broker scorer powers the broker's own inventory."""
    import feat_match
    client = db.get_client(client_id)
    if not client or client.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    rows = [row for row in db.list_broker_listings(broker_id, limit=10000,
                                                    offset=0)
            if row.get("status") != "deleted"]
    eligible, failed = feat_match.filter_hard_criteria(rows, client)
    stale = 0
    candidates = []
    for row in eligible:
        age, _emoji, label, mult, tier = freshness_info(row)
        if tier == "stale" and not include_stale:
            stale += 1
            continue
        candidates.append((row, round(feat_match.score_match(row, client) * mult, 1),
                           int(age), label))
    candidates.sort(key=lambda x: x[1], reverse=True)
    items = []
    for row, score, age, label in candidates[:limit]:
        item = listing_summary(row)
        item.update({"match_score": score,
                     "savings_vnd": max(0, (client.get("budget_max") or 0) -
                                        (item.get("price_vnd") or 0)),
                     "age_days": age, "freshness_label": label})
        items.append(item)
    wanted = ("id", "name", "budget_min", "budget_max", "bedrooms", "district", "property_type")
    return {"client": {k: client.get(k) for k in wanted}, "items": items,
            "total": len(candidates),
            "hidden": {"hard": failed, "stale": stale}}, 200


def get_listing_clients(broker_id, listing_id, limit=20):
    import feat_match
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    clients = [c for c in db.list_clients(broker_id, limit=10000)
               if c.get("status") not in db.CLOSED_CLIENT_STATUSES]
    items = [{"id": c["id"], "name": c.get("name") or "", "status": c.get("status"),
              "urgency": c.get("urgency"),
              "match_score": round(feat_match.score_match(row, c), 1)} for c in clients]
    items.sort(key=lambda x: x["match_score"], reverse=True)
    return {"count": len(items), "items": items[:limit]}, 200


def get_listing(broker_id, listing_id):
    """GET /api/listing/<id>"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    return listing_detail(row), 200


# Fields the webapp is allowed to edit, mapped to update_listing_field keys.
EDITABLE_FIELDS = {
    "price_vnd", "bedrooms", "bathrooms", "area_m2", "district", "ward",
    "street", "building_name", "unit_number", "floor_number",
    "management_fee", "balcony_direction", "view", "alley_info",
    "house_floors", "property_type", "furnishing", "furnished",
    "pet_friendly", "primary_phone", "deposit_months", "deposit",
    "available_from", "min_lease_months", "electricity_price",
    "water_price", "description", "private_note",
}


def update_listing(broker_id, listing_id, fields):
    """PUT /api/listing/<id>  — fields: {name: value}"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    # Check every value first (FieldError -> 400 bad_field), so a bad value
    # never leaves the listing half-updated. Before 17/10 a value that
    # float() could not read was skipped silently and the reply was 200.
    from db.listings import _check_parsed_value
    checked = {}
    unknown = set(fields or {}) - EDITABLE_FIELDS
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(name, "unknown_field")
                                    for name in sorted(unknown)])
    errors = []
    normalized_fields = {}
    for name, value in (fields or {}).items():
        key = master_schema.FIELD_ALIASES.get(name, name)
        normalized_fields[key] = value
    for name, value in normalized_fields.items():
        if name in EDITABLE_FIELDS and name not in ("description", "private_note"):
            try:
                checked[name] = _check_parsed_value(name, value)
            except db.FieldError as exc:
                errors.append(exc)
    if errors:
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    parsed = row.get("parsed") or {}
    updated = []
    for name, value in normalized_fields.items():
        if name not in EDITABLE_FIELDS:
            continue
        value = checked.get(name, value)
        key = master_schema.FIELD_ALIASES.get(name, name)
        old = row.get("private_note") if name == "private_note" else parsed.get(key)
        if old == value:
            continue
        if name == "description":
            ok = db.update_listing_field(listing_id, "description", value,
                                         changed_by="webapp")
        elif name in ("district", "ward", "street", "building_name"):
            ok = db.update_listing_field(
                listing_id, "location", {name: value}, changed_by="webapp")
        else:
            ok = db.update_listing_field(listing_id, name, value,
                                         changed_by="webapp")
        if ok:
            updated.append(name)
    fresh = db.get_listing(listing_id)
    return {"updated": updated, "listing": listing_detail(fresh)}, 200


def create_listing(broker_id, data):
    """POST /api/listings through the shared Telegram submission workflow."""
    data = data or {}
    unknown = set(data) - {"fields", "duplicate_action", "duplicate_of"}
    if unknown:
        from db.validate import combined_field_error
        raise combined_field_error([db.FieldError(k, "unknown_field") for k in sorted(unknown)])
    fields = data.get("fields")
    if not isinstance(fields, dict):
        raise db.FieldError("fields", "not_an_object")
    allowed_fields = set(master_schema.MASTER_SCHEMA) | set(master_schema.FIELD_ALIASES)
    errors = [db.FieldError(key, "unknown_field") for key in sorted(set(fields) - allowed_fields)]
    errors.extend(db.FieldError(key, "required") for key in ("price_vnd", "district")
                  if fields.get(key) in (None, ""))
    normalized = {}
    from db.listings import _check_parsed_value
    for key, value in fields.items():
        canonical = master_schema.FIELD_ALIASES.get(key, key)
        if canonical not in master_schema.MASTER_SCHEMA:
            continue
        try:
            normalized[canonical] = _check_parsed_value(canonical, value)
        except db.FieldError as exc:
            errors.append(exc)
    if errors:
        from db.validate import combined_field_error
        raise combined_field_error(errors)
    action = data.get("duplicate_action", "ask")
    if action not in ("ask", "new", "link"):
        raise db.FieldError("duplicate_action", "not_allowed")
    if action == "link" and not data.get("duplicate_of"):
        raise db.FieldError("duplicate_of", "required")
    if db.requires_enterprise_tier(broker_id):
        return {"error": "enterprise_required"}, 402
    tier = db.get_tier(broker_id)
    if db.count_recent_listings(broker_id, hours=1) >= config.RATE_LIMITS_PER_HOUR[tier]:
        return {"error": "rate_limited"}, 429
    fields = normalized
    if not fields.get("primary_phone"):
        fields["primary_phone"] = db.get_broker_phone(broker_id) or ""
    result = write_core.submit_listing(
        broker_id, raw_text="", photo_file_ids=[], parsed=fields,
        content_hash=utils.content_hash_for_listing(
            [json.dumps(fields, sort_keys=True, ensure_ascii=False)], []),
        changed_by="webapp", duplicate_action=action,
        duplicate_of=data.get("duplicate_of"), lenient=False, check_missing=True)
    lid = result["listing_id"]
    if result.get("enqueue_referral_check"):
        db.queue_notification("referral_check", payload={"broker_id": broker_id})
    listing = db.get_listing(lid)
    score, _ = master_schema.quality_score(listing.get("parsed") or {},
                                           len(listing.get("photo_file_ids") or []))
    return {"id": lid, "status": listing.get("status"), "quality_score": score,
             "missing_fields": listing.get("missing_fields") or [],
             "photos_deep_link": _photos_deep_link(lid),
             "listing": listing_detail(listing)}, 201


def set_status(broker_id, listing_id, status):
    """PUT /api/listing/<id>/status — {status}"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    if status not in db.LISTING_STATUSES:
        return {"error": "invalid_status"}, 400
    ok = db.set_listing_status(listing_id, status, changed_by="webapp")
    if not ok:
        return {"error": "invalid_status"}, 400
    return {"status": status}, 200


def refresh_listing(broker_id, listing_id, claimed_status):
    """POST /api/listing/<id>/refresh — broker verifies listing status.

    Body: {"status": "available" | "rented"} (Khanh 2026-10-16, revised:
    refresh is NOT 1-tap — broker must confirm real-world verification).
    - "available": bump updated_at, reset freshness age to 0, log claim.
    - "rented": set status to rented, log claim.
    False "available" claims are penalized (-10 profile points each;
    3 strikes -> 7-day propose cooldown).
    """
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    if claimed_status == "rented":
        db.set_listing_status(listing_id, "rented", changed_by="webapp")
        db.log_refresh_claim(listing_id, broker_id, "rented")
        return {"ok": True, "status": "rented",
                "message_vi": "Đã đánh dấu đã cho thuê."}, 200
    if claimed_status != "available":
        return {"error": "invalid_status",
                "error_vi": "Trạng thái không hợp lệ."}, 400
    # Velocity check (Khanh 2026-10-16): ≥5 refreshes in 10 min is suspicious.
    # Don't block — flag it and warn the broker via bot DM.
    velocity_suspicious = db.check_refresh_velocity(broker_id)
    recent_count = db.count_recent_refreshes(broker_id)
    if not db.refresh_listing(listing_id, broker_id=broker_id,
                              claimed_status="available",
                              velocity_flag=velocity_suspicious):
        return {"error": "not_found"}, 404
    if velocity_suspicious:
        try:
            db.queue_notification(
                "velocity_warning", None,
                {"broker_id": broker_id,
                 "count": recent_count + 1,
                 "window_min": db.VELOCITY_WINDOW_MIN})
        except Exception:
            pass
    return {"ok": True, "status": "available", "age_days": 0.0,
            "freshness_emoji": "🟢", "freshness_label": "Mới",
            "velocity_flagged": velocity_suspicious,
            "warning_vi": (
                "Cập nhật mà không kiểm tra thực tế, nếu bị phát hiện "
                "sẽ bị trừ điểm uy tín.")}, 200


def get_post(broker_id, listing_id, lang="vi"):
    """GET /api/post/<id>?lang=vi"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    text = db.get_saved_post(listing_id, lang=lang)
    return {"lang": lang, "text": text,
            "langs": db.get_saved_post_langs(listing_id)}, 200


def put_post(broker_id, listing_id, lang, text):
    """PUT /api/post/<id> — {lang, text}"""
    row = db.get_listing(listing_id)
    if not row or row.get("broker_id") != broker_id:
        return {"error": "not_found"}, 404
    if lang not in ("vi", "en", "ko", "zh", "ru"):
        return {"error": "invalid_lang"}, 400
    db.save_post(listing_id, text or "", lang=lang)
    return {"lang": lang,
            "langs": db.get_saved_post_langs(listing_id)}, 200


# ---------------------------------------------------------------- trials

def get_trial(broker_id, feature):
    """GET /api/trial/<feature> — trial status for a paywalled feature."""
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, remaining = db.check_trial(broker_id, feature)
    return {
        "feature": feature,
        "allowed": allowed,
        "remaining": remaining,  # -1 = unlimited (tier covers it)
        "limit": db.TRIAL_LIMITS[feature],
        "required_tier": db.TRIAL_TIER[feature],
    }, 200


def use_trial(broker_id, feature):
    """POST /api/trial/<feature>/use — consume one trial use."""
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, remaining = db.check_trial(broker_id, feature)
    if not allowed:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    if remaining == -1:
        # Tier covers it — no trial consumed.
        return {"feature": feature, "used": db.get_trial_usage(broker_id, feature),
                "remaining": -1, "limit": db.TRIAL_LIMITS[feature]}, 200
    # One UPDATE ... WHERE used < limit: two taps at once cannot both take
    # the last use (17/10: 12 parallel calls all got 200 with check-then-add)
    ok, used = db.consume_trial(broker_id, feature)
    if not ok:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    left = db.TRIAL_LIMITS[feature] - used
    # Proactive: warn when 1 trial left (Khanh 2026-10-16)
    if left == 1:
        try:
            db.queue_notification(
                "trial_expiring", None,
                {"broker_id": broker_id, "feature": feature, "remaining": 1})
        except Exception:
            pass
    return {"feature": feature, "used": used,
            "remaining": left,
            "limit": db.TRIAL_LIMITS[feature]}, 200


def require_trial(broker_id, feature):
    """Gate helper for paywalled endpoints.

    Returns None when the broker may proceed (tier covers it or trial
    available — the caller should then call use_trial after success).
    Returns (error_dict, 402) when trials are exhausted.
    """
    if feature not in db.TRIAL_FEATURES:
        return {"error": "unknown_feature"}, 404
    allowed, _ = db.check_trial(broker_id, feature)
    if not allowed:
        return {"error": "trial_exhausted",
                "required_tier": db.TRIAL_TIER[feature]}, 402
    return None


# ---------------------------------------------------------------- share pages

def create_share(broker_id, listing_ids, title="", client_id=None):
    """POST /api/share — create a public share page (trial-gated: send2client)."""
    gate = require_trial(broker_id, "send2client")
    if gate:
        return gate
    valid = []
    for lid in (listing_ids or []):
        row = db.get_listing(lid)
        if row and row.get("broker_id") == broker_id:
            valid.append(lid)
    if not valid:
        return {"error": "no_valid_listings"}, 400
    # Take the trial use first (atomic), then create the page; give the use
    # back if creating fails. Before 17/10 the page was created first and the
    # use counted after, so parallel taps made more pages than the limit.
    res, code = use_trial(broker_id, "send2client")
    if code != 200:
        return res, code
    consumed = res.get("remaining", -1) != -1
    try:
        token = db.create_share_page(broker_id, valid, title=title,
                                     client_id=client_id)
    except Exception:
        if consumed:
            db.refund_trial(broker_id, "send2client")
        raise
    import config  # noqa: E402
    url = f"{config.WEBAPP_URL.rstrip('/')}/s/{token}"
    return {"token": token, "url": url,
            "listing_count": len(valid)}, 200


def list_shares(broker_id, client_id=None):
    """GET /api/shares — broker's share pages with views + bookings."""
    if client_id:
        client = db.get_client(client_id)
        if not client or client.get("broker_id") != broker_id:
            return {"error": "not_found"}, 404
    out = []
    for p in db.share_pages_for_client(broker_id, client_id=client_id):
        bookings = db.list_share_bookings(token=p["token"])
        out.append({
            "token": p["token"],
            "title": p["title"],
            "client_id": p["client_id"],
            "listing_count": len(p["listing_ids"]),
            "view_count": p["view_count"],
            "booking_count": len(bookings),
            "client_name": p.get("client_name") or None,
            "created_at": p["created_at"],
            "expires_at": p["expires_at"],
        })
    return {"shares": out}, 200


def get_share(broker_id, token):
    page = db.share_detail(broker_id, token)
    if not page:
        return {"error": "not_found"}, 404
    listings = []
    for lid in page["listing_ids"]:
        row = db.get_listing(lid)
        if row and row.get("broker_id") == broker_id:
            listings.append(listing_summary(row))
    return {"token": token, "title": page.get("title") or "",
            "client": ({"id": page["client_id"], "name": page.get("client_name") or ""}
                       if page.get("client_id") else None),
            "listings": listings, "view_count": page.get("view_count") or 0,
            "created_at": page.get("created_at"), "expires_at": page.get("expires_at"),
            "active": not bool(page.get("cancelled_at")) and page.get("expires_at", 0) >= __import__('time').time(),
            "bookings": page["bookings"]}, 200


def list_share_bookings(broker_id):
    out = []
    for booking in db.broker_share_bookings(broker_id):
        p = booking.pop("listing_parsed")
        out.append({"id": booking["id"], "token": booking["token"],
                    "link": f"{config.WEBAPP_URL.rstrip('/')}/s/{booking['token']}",
                    "listing_id": booking.get("listing_id"), "listing_title": _title(p),
                    "name": booking.get("name") or "", "phone": booking.get("phone") or "",
                    "preferred_date": booking.get("preferred_date") or "", "note": booking.get("note") or "",
                    "created_at": booking.get("created_at"), "share_view_count": booking.get("view_count") or 0})
    return {"items": out}, 200


# ---------------------------------------------------------------- propose flow

# Freshness tiers for propose flow (Khanh 2026-10-16, revised):
# pushes brokers to keep listing status fresh. (max_age_days, emoji, label,
# score_multiplier). Listings older than the last tier are excluded like a
# hard filter and require re-verification.
# Market reality: listings can legitimately sit 2-3 months, so 30-60d only
# gets a 0.5 multiplier instead of being hidden.
FRESHNESS_TIERS = [
    (7, "🟢", "Mới", 1.0),
    (14, "🟡", "Cần cập nhật", 0.9),
    (30, "🟠", "Cũ", 0.7),
    (60, "🔴", "Rất cũ", 0.5),
]


def freshness_info(row, now=None):
    """(age_days, emoji, label, multiplier, tier) for a listing row.

    Age is measured from confirmed_at (the broker's last "still available"
    confirmation; a price or photo edit does not count), falling back to
    updated_at/created_at. Tier "stale" with multiplier 0 when age > 60 days.
    """
    import time
    now = now if now is not None else time.time()
    ts = db.confirmed_ts(row) or now
    age_days = max(0.0, (now - ts) / 86400)
    for max_age, emoji, label, mult in FRESHNESS_TIERS:
        if age_days < max_age:
            return age_days, emoji, label, mult, "fresh"
    return age_days, "⛔", "Quá cũ", 0.0, "stale"


def get_propose(broker_id, request_id):
    """GET /api/propose/<request_id> — broker's propose view data.

    Returns request info, slot status, and own inventory scored by match.
    """
    import time
    import feat_match

    req = db.get_propose_request(request_id)
    if not req:
        return {"error": "not_found"}, 404

    now = time.time()
    expires_at = req.get("expires_at")
    expired = bool(expires_at and expires_at < now)

    has_slot = db.check_broker_slot(request_id, broker_id)
    existing = db.get_propose_response(request_id, broker_id)
    already_submitted = existing["listing_ids"] if existing else []

    # Build client requirements dict for score_match
    client = {
        "budget_min": req.get("budget_min"),
        "budget_max": req.get("budget_max"),
        "bedrooms": req.get("bedrooms"),
        "district": req.get("district"),
        "property_type": req.get("property_type"),
    }

    # Score own inventory — hard-filtered FIRST by the lead's hard criteria
    # (Khanh 2026-10-16: no bypass, prevents irrelevant submissions).
    # Then freshness-filtered: >30-day listings are excluded like a hard
    # filter; 7-30 day listings get a match-score multiplier (Khanh 2026-10-16).
    rows = [row for row in db.list_broker_listings(broker_id, limit=200,
                                                    offset=0)
            if row.get("status") != "deleted"]
    eligible, failed_summary = feat_match.filter_hard_criteria(rows, client)
    fresh_rows, stale_ids = [], []
    for r in eligible:
        age_days, emoji, flabel, mult, tier = freshness_info(r, now)
        if tier == "stale":
            stale_ids.append(r["id"])
            continue
        fresh_rows.append((r, age_days, emoji, flabel, mult))
    if stale_ids:
        failed_summary["stale"] = {
            "count": len(stale_ids),
            "label": "Quá cũ (>60 ngày)",
        }
    scored = []
    for r, age_days, emoji, flabel, mult in fresh_rows:
        try:
            ms = feat_match.score_match(r, client)
        except Exception:
            ms = 0
        ms = round(ms * mult, 1)
        p = master_schema.normalize_parsed(r.get("parsed") or {})
        photo_count = len(r.get("photo_file_ids") or [])
        qs, missing_detailed, potential = master_schema.quality_breakdown(
            p, photo_count)
        item = listing_summary(r)
        item["match_score"] = ms
        item["quality_score"] = qs
        item["age_days"] = round(age_days, 1)
        item["freshness_emoji"] = emoji
        item["freshness_label"] = flabel
        item["freshness_mult"] = mult
        # Detailed quality info for improvement suggestions (Khanh 2026-10-16)
        item["quality_missing"] = [
            {"label": label, "weight": w} for label, w in missing_detailed
        ]
        item["potential_score"] = potential
        scored.append(item)
    scored.sort(key=lambda x: x["match_score"], reverse=True)

    # Releasing is an explicit POST action.  Keep slot_released for clients
    # that already consume this response shape; a GET never changes it.
    can_release = bool(has_slot and not already_submitted and not scored
                       and not expired)

    return {
        "request": {
            "id": request_id,
            "summary": req.get("requirements_summary") or "",
            "requirements": client,
            "requirements_raw": req.get("requirements_raw") or "",
            "urgency": req.get("urgency") or "normal",
            "expires_at": expires_at,
            "expired": expired,
            "status": req.get("status"),
        },
        "has_slot": has_slot,
        "slot_released": False,
        "can_release": can_release,
        "propose_cooldown_until": db.get_refresh_cooldown(broker_id),
        "already_submitted": already_submitted,
        "listings": scored,
        "failed_summary": failed_summary,
        "stale_count": len(stale_ids),
        "stale_ids": stale_ids,
        "max_listings": db.PROPOSE_MAX_LISTINGS,
    }, 200


def release_propose_slot(broker_id, request_id):
    """POST /api/propose/<request_id>/release — release an empty held slot."""
    data, code = get_propose(broker_id, request_id)
    if code != 200:
        return data, code
    if not data["can_release"]:
        return {"released": False}, 200

    if not db.release_empty_slot(request_id, broker_id):
        return {"released": False}, 200

    req = db.get_propose_request(request_id)
    db.queue_notification(
        "slot_reopened",
        request_id=request_id,
        payload={
            "summary": req.get("requirements_summary") or "",
            "released_broker_id": broker_id,
        },
    )
    return {"released": True}, 200


def get_xbroker_requests(broker_id):
    """GET /api/xbroker — open broadcast requests needing cross-broker help.

    Trial-gated: uses the existing xbroker_match trial (3 free → Max).
    """
    trial_ok, remaining = db.check_trial(broker_id, "xbroker_match")
    reqs = db.list_open_xbroker_requests(exclude_broker_id=broker_id)
    items = []
    for r in reqs:
        items.append({
            "id": r["id"],
            "summary": r.get("requirements_summary") or "",
            "urgency": r.get("urgency") or "normal",
            "response_count": r.get("response_count", 0),
            "max_responders": db.MAX_RESPONDERS,
            "created_at": r.get("created_at"),
            "budget_max": r.get("budget_max"),
            "bedrooms": r.get("bedrooms"),
            "district": r.get("district"),
        })
    return {
        "requests": items,
        "trial": {"allowed": trial_ok, "remaining": remaining,
                  "required_tier": "max"},
    }, 200


def submit_propose(broker_id, request_id, listing_ids):
    """POST /api/propose/<request_id> — save broker's proposed listings."""
    import time

    # Reputation cooldown (Khanh 2026-10-16): 3 false refresh claims ->
    # 7-day propose ban.
    cooldown_until = db.get_refresh_cooldown(broker_id)
    if cooldown_until:
        from db import vntime
        until = vntime.fmt(cooldown_until, "%d/%m/%Y")
        return {"error": "propose_cooldown",
                "error_vi": (
                    "Anh đang bị hạn chế đề xuất đến " + until +
                    " do báo sai trạng thái tin 3 lần.")}, 403

    req = db.get_propose_request(request_id)
    if not req:
        return {"error": "not_found"}, 404

    now = time.time()
    if req.get("expires_at") and req["expires_at"] < now:
        return {"error": "expired",
                "error_vi": "Hết giờ rồi ạ, slot đã chuyển cho người tiếp theo."}, 410

    if not db.check_broker_slot(request_id, broker_id):
        return {"error": "no_slot",
                "error_vi": "Anh chưa giữ slot cho yêu cầu này."}, 403

    if not isinstance(listing_ids, list):
        return {"error": "bad_request"}, 400
    # Deduplicate, preserve order, cap at max
    seen = set()
    listing_ids = [lid for lid in listing_ids
                   if not (lid in seen or seen.add(lid))]
    listing_ids = listing_ids[:db.PROPOSE_MAX_LISTINGS]

    # Validate ownership
    valid = []
    for lid in listing_ids:
        row = db.get_listing(lid)
        if row and row.get("broker_id") == broker_id:
            valid.append(lid)

    # Hard-filter server-side too — frontend filtering alone is bypassable
    # (Khanh 2026-10-16: hard criteria cannot be disabled).
    import feat_match
    client = {
        "budget_min": req.get("budget_min"),
        "budget_max": req.get("budget_max"),
        "bedrooms": req.get("bedrooms"),
        "district": req.get("district"),
        "property_type": req.get("property_type"),
    }
    rows_by_id = {lid: db.get_listing(lid) for lid in valid}
    eligible, _ = feat_match.filter_hard_criteria(
        [r for r in rows_by_id.values() if r], client)
    eligible_ids = {r["id"] for r in eligible}
    valid = [lid for lid in valid if lid in eligible_ids]
    if not valid:
        return {"error": "no_eligible",
                "error_vi": "Không có tin nào đạt tiêu chí cứng của lead."}, 422

    # Compute match scores for storage
    scores = {}
    for lid in valid:
        row = rows_by_id[lid]
        try:
            scores[lid] = round(feat_match.score_match(row, client), 1)
        except Exception:
            scores[lid] = 0

    db.save_propose_response(request_id, broker_id, valid, scores)
    return {"ok": True, "submitted_count": len(valid),
            "submitted_ids": valid}, 200


def admin_list_reports(broker_id):
    """GET /api/admin/reports — Khanh only. Unreviewed client reports."""
    if broker_id != config.ADMIN_TELEGRAM_ID or not broker_id:
        return {"error": "forbidden"}, 403
    reports = db.list_unreviewed_reports()
    # Enrich with reason labels
    for r in reports:
        r["reason_vi"] = db.REPORT_REASON_VI.get(r["reason"], r["reason"])
    return {"reports": reports, "count": len(reports)}, 200


# ---------------------------------------------------------------- today
FOLLOWUP_QUIET_DAYS = 5
FOLLOWUP_MAX = 10


def get_today(broker_id):
    """GET /api/today — the mini app's home screen in one call.

    "date" and the viewings window follow the Vietnam day (db.vntime), not
    the host's (the host runs in Calgary). Every viewing of that day is
    listed, including ones whose time has passed, earliest first.
    "counts" reuse the exact db calls of the single APIs (/api/listings,
    /api/clients, /api/viewings, /api/xbroker) so the numbers always agree
    with what those screens show.
    """
    import datetime as _dt
    import time as _time
    from db import vntime
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import api_clients_deals as api2

    now_vn = vntime.now()
    day = _dt.datetime(now_vn.year, now_vn.month, now_vn.day)
    start = vntime.to_ts(day)
    end = vntime.to_ts(day + _dt.timedelta(days=1))

    # -- viewings of the Vietnam day
    viewings = []
    client_names = {}
    for v in db.list_viewings_between(broker_id, start, end):
        ids = v.get("listing_ids") or []
        lid = ids[0] if ids else v.get("listing_id")
        title = ""
        if lid:
            row = db.get_listing(lid)
            if row and row.get("broker_id") == broker_id:
                title = _title(master_schema.normalize_parsed(
                    row.get("parsed") or {}))
            else:
                lid = None      # never leak another broker's listing
        name = v.get("client_name") or ""
        cid = v.get("client_id")
        if not name and cid:
            if cid not in client_names:
                c = db.get_client(cid)
                client_names[cid] = (c.get("name") or "") if (
                    c and c.get("broker_id") == broker_id) else ""
            name = client_names[cid]
        viewings.append({
            "id": v["id"],
            "scheduled_at": v.get("scheduled_at"),
            "time": vntime.fmt(v["scheduled_at"], "%H:%M"),
            "client_id": cid,
            "client_name": name,
            "listing_id": lid,
            "listing_title": title,
            "status": v.get("status"),
        })

    # -- clients to follow up: open + (urgent or quiet > 5 days)
    now = _time.time()
    followups = []
    for c in db.followup_clients(broker_id, quiet_days=FOLLOWUP_QUIET_DAYS,
                                 limit=FOLLOWUP_MAX):
        followups.append({
            "id": c["id"],
            "name": c.get("name") or "—",
            "summary": api2._client_summary(c)["req_summary"],
            "urgency": c.get("urgency"),
            "days_since_update": int(max(0, now - (c.get("updated_at")
                                                   or now)) // 86400),
        })

    # -- active listings not refreshed within the freshness window
    window = utils.FRESHNESS_WINDOW_DAYS
    cutoff = now - window * 86400
    active = db.list_broker_listings(
        broker_id, limit=10000, offset=0,
        statuses=utils.PROFILE_ACTIVE_STATUSES)
    stale = sum(1 for l in active if (db.confirmed_ts(l) or 0) < cutoff)

    # -- counts: same db calls (and limits) as the single APIs
    status_counts = db.listing_status_counts(broker_id)
    counts = {
        "listings": sum(status_counts.values()),
        "clients": sum(db.client_status_counts(broker_id).values()),
        "viewings_upcoming": len(db.list_viewings(
            broker_id, upcoming_only=True, limit=10000)),
        "xbroker_pending": len(db.list_open_xbroker_requests(
            exclude_broker_id=broker_id)),
    }
    return {
        "date": now_vn.strftime("%Y-%m-%d"),
        "viewings": viewings,
        "followups": followups,
        "stale_listings": {"count": stale, "window_days": window},
        "status_counts": status_counts,
        "counts": counts,
    }, 200
