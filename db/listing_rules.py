"""Shared listing-creation policy used by the bot and mini app."""
import config
import db
from db.gate import feature_refusal, usable_listing
from listing_codes import pet_friendly_from_policy


# A post is useful while a listing is being prepared, offered, or needs a
# broker's confirmation.  Both the Telegram picker and web post endpoints
# deliberately use this one set.
POST_TARGET_STATUSES = ("draft", "pending_info", "submitted", "uncertain")
POST_LANGUAGES = ("vi", "en", "ko", "zh", "ru")

POST_ERROR_TEXT = {
    "not_found": "Tin này không còn nữa.",
    "empty": "Anh gửi nội dung bài đăng cho em nhé.",
    "bad_lang": "Ngôn ngữ bài đăng không hợp lệ.",
    "generation_failed": "Không sinh được bài đăng (thiếu thông tin).",
}
REFRESH_VELOCITY_WARNING = (
    "Cập nhật mà không kiểm tra thực tế, nếu bị phát hiện sẽ bị trừ điểm uy tín.")

STATUS_REFUSAL_TEXT = {
    "bad_transition": "Không thể chuyển tin sang trạng thái này.",
    "missing_info": "Tin còn thiếu thông tin bắt buộc, anh bổ sung giúp em nhé.",
}


def listing_status_refusal_text(kind):
    """Vietnamese refusal text for a listing status change, if applicable."""
    return STATUS_REFUSAL_TEXT.get(kind)


# These are publication requirements, not merely questions the Telegram
# intake happens to ask.  Both write paths consume this one definition.
REQUIRED_LISTING_FIELDS = ("price_vnd", "primary_phone", "district", "photos")

# These are the fields exposed by the listing edit form.  The Telegram picker
# uses the same list (with ``location`` as its friendly district/street wrapper).
EDITABLE_LISTING_FIELDS = (
    "price_vnd", "primary_phone", "description", "bedrooms", "area_m2",
    "location", "furnishing", "pet_friendly", "property_type", "bathrooms",
    "deposit_months", "available_from", "district", "ward", "street",
    "building_name", "unit_number", "floor_number", "management_fee",
    "balcony_direction", "view", "alley_info", "house_floors", "furnished",
    "deposit", "min_lease_months", "electricity_price", "water_price",
    "private_note", "amenities", "highlights", "pet_policy", "lease_type",
    "electricity_unit", "water_unit", "foreigner_ok", "ev_policy",
)

LIST_TEXT_FIELDS = frozenset({"amenities", "highlights"})
LIST_TEXT_MAX_ITEMS = 20
LIST_TEXT_MAX_LENGTH = 40

# A listing offered to renters.  Draft/pending rows belong in the separate
# waiting-for-information filter, not under “Còn trống”.
AVAILABLE_LISTING_STATUSES = ("submitted", "uncertain", "active")
WAITING_LISTING_STATUSES = ("draft", "pending_info")

# Kept here so every entry point can describe the same pending state.
WAITING_FOR_PHOTOS_TEXT = (
    "Tin đã được lưu ở trạng thái chờ bổ sung ảnh. "
    "Anh có thể thêm ảnh sau bằng nút ➕ Thêm ảnh trong chi tiết tin."
)


def listing_create_gate(broker_id, *, source):
    """Return a refusal payload when a broker cannot start a listing."""
    blocked, text = db.is_muted_or_banned(broker_id)
    if blocked:
        return {"kind": "banned", "limit": 0, "text_vi": text}
    tier = db.gate.effective_tier(broker_id)
    limit = config.RATE_LIMITS_PER_HOUR.get(tier, config.RATE_LIMITS_PER_HOUR["free"])
    if db.count_recent_listings(broker_id, hours=1) >= limit:
        return {"kind": "rate_limited", "limit": limit,
                "text_vi": f"Anh đã gửi đủ {limit} tin trong giờ này rồi, nghỉ một chút rồi gửi tiếp nhé."}
    return None


def listing_error_text(field, reason, suggested=None):
    """One Vietnamese validation message for both listing entry points."""
    labels = {
        "price_vnd": "Giá thuê", "primary_phone": "Số điện thoại",
        "district": "Quận/khu vực", "photos": "Ảnh", "bedrooms": "Số phòng ngủ",
        "bathrooms": "Số phòng tắm", "area_m2": "Diện tích", "floor_number": "Số tầng",
        "house_floors": "Số tầng của nhà", "min_lease_months": "Thời hạn thuê tối thiểu",
        "deposit_months": "Tiền cọc", "management_fee": "Phí quản lý",
        "property_type": "Loại hình", "furnishing": "Nội thất",
        "balcony_direction": "Hướng ban công", "available_from": "Ngày trống",
        "electricity_price": "Giá điện", "water_price": "Giá nước",
        "ward": "Phường/xã", "street": "Đường", "building_name": "Tên tòa nhà",
        "location": "Địa chỉ", "amenities": "Tiện ích", "highlights": "Điểm nổi bật",
    }
    label = labels.get(field, field)
    if reason == "required":
        return f"{label} là thông tin bắt buộc. Anh bổ sung giúp em nhé."
    if reason == "price_maybe_millions":
        amount = suggested if suggested is not None else "số đó"
        return (f"{label} chưa rõ: ý anh là {amount} triệu/tháng phải không? "
                "Anh nhập lại giúp em, VD: 8tr nhé.")
    if field in LIST_TEXT_FIELDS and reason == "bad_type":
        return f"{label} phải là danh sách các mục bằng chữ. Anh nhập lại giúp em nhé."
    if field in LIST_TEXT_FIELDS and reason == "bad_text":
        return f"Mỗi {label.lower()} dài tối đa 40 ký tự. Anh nhập lại giúp em nhé."
    if field in LIST_TEXT_FIELDS and reason == "out_of_range":
        return f"{label} có tối đa 20 mục. Anh nhập lại giúp em nhé."
    return f"{label} chưa hợp lệ. Anh kiểm tra và nhập lại giúp em nhé."


def listing_quality(listing):
    """Return the one quality score shown by bot and web."""
    import schema
    listing = listing or {}
    parsed = dict(listing.get("parsed") or {})
    # availability() is the single rule for this row too; status lives beside
    # parsed in persisted listings, so carry it into the schema input.
    parsed.setdefault("status", listing.get("status"))
    return schema.quality_score(parsed, listing_photo_count(listing))[0]


def listing_photo_count(listing):
    """Count canonical photo entries through the shared photo boundary."""
    from listing_photos import photo_count
    return photo_count(listing or {})


def change_listing_status(broker_id, listing_id, new_status, *, source,
                          path=None):
    """Apply one of the broker-facing state changes to an owned live listing."""
    listing = (usable_listing(broker_id, listing_id, path=path)
               if path is not None else usable_listing(broker_id, listing_id))
    if not listing:
        return {"ok": False, "kind": "not_found"}
    if new_status not in ("submitted", "rented", "negotiating", "deposited",
                          "uncertain", "deleted"):
        return {"ok": False, "kind": "bad_transition"}
    if listing["status"] == new_status:
        return {"ok": True, "kind": "unchanged"}
    # Pending/draft publication must take the same final submit path as create.
    if new_status == "submitted" and listing["status"] in ("draft", "pending_info"):
        import write_core
        result = write_core.submit_listing(broker_id, listing_id, source=source,
                                           duplicate_action="new", check_missing=True)
        if result["kind"] == "pending_info":
            return {"ok": False, "kind": "missing_info",
                    "missing_fields": result.get("missing_fields", [])}
        return {"ok": bool(result.get("ok")), "kind": result["kind"]}
    db.set_listing_status(listing_id, new_status, changed_by=source, path=path)
    updated = db.get_listing(listing_id, path=path)
    if not updated or updated.get("status") != new_status:
        return {"ok": False, "kind": "write_failed"}
    return {"ok": True, "kind": "changed"}


def refresh_listing(broker_id, listing_id, claimed_status=None, *, source):
    """Confirm availability (or rental) and audit it without moving created_at."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "velocity_warning": False}
    if claimed_status == "rented":
        result = change_listing_status(broker_id, listing_id, "rented", source=source)
        if result["ok"]:
            db.log_refresh_claim(listing_id, broker_id, "rented")
        return {**result, "velocity_warning": False}
    if claimed_status not in (None, "available"):
        return {"ok": False, "kind": "bad_transition", "velocity_warning": False}
    warning = db.check_refresh_velocity(broker_id)
    recent = db.count_recent_refreshes(broker_id)
    db.refresh_listing(listing_id, broker_id=broker_id, claimed_status="available",
                       velocity_flag=warning)
    if warning:
        db.queue_notification("velocity_warning", None, {
            "broker_id": broker_id, "count": recent + 1,
            "window_min": db.VELOCITY_WINDOW_MIN})
    return {"ok": True, "kind": "refreshed", "velocity_warning": warning,
            "warning_vi": REFRESH_VELOCITY_WARNING if warning else None}


def edit_listing_field(broker_id, listing_id, field, value, *, source):
    """Edit a permitted field on an owned live listing through shared rules."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "missing_fields": []}
    if field not in EDITABLE_LISTING_FIELDS:
        return {"ok": False, "kind": "bad_field", "missing_fields": []}
    if field in LIST_TEXT_FIELDS:
        try:
            value = clean_listing_text_list(field, value)
        except db.FieldError as exc:
            return {"ok": False, "kind": "bad_value", "missing_fields": [],
                    "field": field, "reason": exc.reason,
                    "error_vi": listing_error_text(field, exc.reason)}
    if field in ("price_vnd", "primary_phone") and value in (None, ""):
        return {"ok": False, "kind": "missing_info", "missing_fields": [field]}
    db.update_listing_field(listing_id, field, value, changed_by=source)
    # Keep the legacy filter field in the same state as a newly parsed listing.
    if field == "pet_policy":
        db.update_listing_field(listing_id, "pet_friendly",
                                pet_friendly_from_policy(value),
                                changed_by=source)
    fresh = db.get_listing(listing_id)
    # update_listing_field no longer publishes implicitly; this finalises via
    # submit_listing so approved counts, post generation and referrals agree.
    if fresh and fresh["status"] == "pending_info":
        import write_core
        result = write_core.submit_listing(broker_id, listing_id, source=source,
                                           duplicate_action="new", check_missing=True)
        fresh = db.get_listing(listing_id)
        return {"ok": True, "kind": result["kind"],
                "missing_fields": result.get("missing_fields", fresh.get("missing_fields", []))}
    return {"ok": True, "kind": "changed",
            "missing_fields": (fresh or {}).get("missing_fields", [])}


def clean_listing_text_list(field, value):
    """Validate and normalize amenities/highlights before either writer stores them."""
    if not isinstance(value, list):
        raise db.FieldError(field, "bad_type")
    cleaned, seen = [], set()
    for item in value:
        if not isinstance(item, str):
            raise db.FieldError(field, "bad_type")
        text = item.strip()
        if not text:
            continue
        if len(text) > LIST_TEXT_MAX_LENGTH:
            raise db.FieldError(field, "bad_text")
        key = text.casefold()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    if len(cleaned) > LIST_TEXT_MAX_ITEMS:
        raise db.FieldError(field, "out_of_range")
    return cleaned


def save_post_edit(broker_id, listing_id, lang, text):
    """Save one post edit after the shared ownership, language and tier gates."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"],
                "retranslate": []}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"],
                "retranslate": []}
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "kind": "empty", "error_vi": POST_ERROR_TEXT["empty"],
                "retranslate": []}
    if lang in ("ko", "zh", "ru"):
        refusal = feature_refusal(broker_id, "fb_multilang")
        if refusal:
            return {"ok": False, **refusal, "error_vi": refusal["text_vi"],
                    "retranslate": []}
    db.save_post(listing_id, text.strip(), lang)
    retranslate = ([saved_lang for saved_lang in db.get_saved_post_langs(listing_id)
                    if saved_lang != "vi"] if lang == "vi" else [])
    return {"ok": True, "kind": "saved", "retranslate": retranslate}


def read_post(broker_id, listing_id, lang):
    """Read a post through exactly the same visibility and language policy."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"]}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"]}
    return {"ok": True, "kind": "read", "text": db.get_saved_post(listing_id, lang),
            "langs": db.get_saved_post_langs(listing_id)}


def generate_post_for(broker_id, listing_id, lang):
    """Idempotently generate and persist a single language post for a listing."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"]}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"]}
    if lang in ("ko", "zh", "ru"):
        refusal = feature_refusal(broker_id, "fb_multilang")
        if refusal:
            return {"ok": False, **refusal, "error_vi": refusal["text_vi"]}
    saved = db.get_saved_post(listing_id, lang)
    if saved:
        return {"ok": True, "kind": "existing", "text": saved,
                "langs": db.get_saved_post_langs(listing_id)}
    # The presentation formatter remains in feat_write; policy and storage do
    # not.  Lazy import avoids a db -> Telegram import cycle during startup.
    from feat_write import generate_post
    text = generate_post(listing, lang)
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "kind": "generation_failed",
                "error_vi": POST_ERROR_TEXT["generation_failed"]}
    db.save_post(listing_id, text.strip(), lang)
    return {"ok": True, "kind": "generated", "text": text.strip(),
            "langs": db.get_saved_post_langs(listing_id)}
