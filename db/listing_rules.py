"""Shared listing-creation policy used by the bot and mini app."""
import config
import db


# These are publication requirements, not merely questions the Telegram
# intake happens to ask.  Both write paths consume this one definition.
REQUIRED_LISTING_FIELDS = ("price_vnd", "primary_phone", "district", "photos")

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
