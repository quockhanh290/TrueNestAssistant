"""Shared listing-creation policy used by the bot and mini app."""
import config
import db
from db.gate import usable_listing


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
    "private_note",
)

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
    tier = db.get_tier(broker_id)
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
        "location": "Địa chỉ", "highlights": "Điểm nổi bật",
    }
    label = labels.get(field, field)
    if reason == "required":
        return f"{label} là thông tin bắt buộc. Anh bổ sung giúp em nhé."
    if reason == "price_maybe_millions":
        amount = suggested if suggested is not None else "số đó"
        return (f"{label} chưa rõ: ý anh là {amount} triệu/tháng phải không? "
                "Anh nhập lại giúp em, VD: 8tr nhé.")
    return f"{label} chưa hợp lệ. Anh kiểm tra và nhập lại giúp em nhé."


def listing_quality(listing):
    """Return the one quality score shown by bot and web."""
    import schema
    return schema.quality_score((listing or {}).get("parsed") or {},
                                len((listing or {}).get("photo_file_ids") or []))[0]


def change_listing_status(broker_id, listing_id, new_status, *, source):
    """Apply one of the broker-facing state changes to an owned live listing."""
    listing = usable_listing(broker_id, listing_id)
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
    db.set_listing_status(listing_id, new_status, changed_by=source)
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
    return {"ok": True, "kind": "refreshed", "velocity_warning": warning}


def edit_listing_field(broker_id, listing_id, field, value, *, source):
    """Edit a permitted field on an owned live listing through shared rules."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "missing_fields": []}
    if field not in EDITABLE_LISTING_FIELDS:
        return {"ok": False, "kind": "bad_field", "missing_fields": []}
    if field in ("price_vnd", "primary_phone") and value in (None, ""):
        return {"ok": False, "kind": "missing_info", "missing_fields": [field]}
    db.update_listing_field(listing_id, field, value, changed_by=source)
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
