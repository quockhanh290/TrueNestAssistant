"""Canonical master schema and listing-quality score for TrueNest."""

# Field metadata: (type, required, weight, Vietnamese label).
# v5 has a 75-point common block and a 25-point property-type block.
QUALITY_TOTAL = 100

from db.listing_rules import REQUIRED_LISTING_FIELDS
from listings.listing_codes import availability, codes, label, pet_policy


def _common_field_required(field):
    rule_field = "pet_policy" if field == "pet_friendly" else field
    return rule_field in REQUIRED_LISTING_FIELDS

COMMON_SCHEMA = {
    "price_vnd":          ("number",  _common_field_required("price_vnd"), 8, "Giá thuê"),
    "photos":             ("array",   _common_field_required("photos"), 7, "Ảnh (nên có 3 ảnh)"),
    "bedrooms":           ("number",  _common_field_required("bedrooms"), 7, "Số phòng ngủ"),
    "area_m2":            ("number",  _common_field_required("area_m2"), 6, "Diện tích (nhà/căn hộ)"),
    "district":           ("string",  _common_field_required("district"), 9, "Khu vực"),
    "available_from":     ("string",  _common_field_required("available_from"), 5, "Ngày trống"),
    "property_type":      ("string",  _common_field_required("property_type"), 4, "Loại hình"),
    "bathrooms":          ("number",  _common_field_required("bathrooms"), 4, "Số WC"),
    "primary_phone":      ("string",  _common_field_required("primary_phone"), 4, "SĐT liên hệ"),
    "furnishing":         ("string",  _common_field_required("furnishing"), 3, "Nội thất"),
    "pet_friendly":       ("boolean", _common_field_required("pet_friendly"), 2, "Chính sách pet"),
    "min_lease_months":   ("number",  _common_field_required("min_lease_months"), 2, "Hợp đồng tối thiểu"),
    # The approved table combines these as "Giá điện nước" (2 points).
    "electricity_price":  ("scalar",  _common_field_required("electricity_price"), 1, "Giá điện"),
    "water_price":        ("scalar",  _common_field_required("water_price"), 1, "Giá nước"),
    "deposit_months":     ("number",  _common_field_required("deposit_months"), 2, "Đặt cọc (tháng)"),
    "description":        ("string",  _common_field_required("description"), 2, "Mô tả chi tiết"),
    "amenities":          ("array",   _common_field_required("amenities"), 5, "Tiện ích"),
    "highlights":         ("array",   _common_field_required("highlights"), 3, "Điểm nổi bật"),
}

TYPE_DETAIL_SCHEMAS = {
    "apartment": {
        "building_name":      ("string", False, 7, "Tên tòa nhà/dự án"),
        "unit_number":        ("string", False, 4, "Số căn (VD: A1502)"),
        "floor_number":       ("number", False, 4, "Số tầng"),
        "management_fee":     ("number", False, 4, "Phí quản lý"),
        "balcony_direction":  ("string", False, 3, "Hướng ban công"),
        "view":               ("string", False, 3, "View"),
    },
    "house": {
        "street":       ("string", False, 10, "Số nhà + tên đường"),
        "alley_info":   ("string", False, 9, "Hẻm/mặt tiền + độ rộng"),
        "house_floors": ("number", False, 6, "Số tầng của nhà"),
    },
}

# Canonical values emitted by the parser/bot.  Balcony direction had no writer
# before v5; stable English compass codes are used for the new plain-value API.
PROPERTY_TYPES = frozenset(codes("property_type"))
PROPERTY_SUBTYPES = frozenset(codes("property_subtype"))
FURNISHING_VALUES = frozenset({"full", "basic", "empty"})
BALCONY_DIRECTIONS = frozenset({
    "north", "northeast", "east", "southeast",
    "south", "southwest", "west", "northwest",
})

HOUSE_TYPES = {"house", "villa"}
APARTMENT_TYPES = {"apartment", "studio"}

# All canonical fields, used by DB type/value validation. Detail fields keep
# their v5 type-specific weight here; scoring never sums MASTER_SCHEMA itself.
MASTER_SCHEMA = dict(COMMON_SCHEMA)
for _detail_schema in TYPE_DETAIL_SCHEMAS.values():
    MASTER_SCHEMA.update(_detail_schema)
MASTER_SCHEMA.update({
    # Ward remains writable/filterable, but shares the district score row.
    "ward": ("string", False, 0, "Phường"),
    "guessed_fields": ("array", False, 0, "guessed fields"),
    "property_subtype": ("string", False, 0, "Phân loại phụ"),
    "pet_policy": ("string", False, 2, "Chính sách pet"),
    "lease_type": ("string", False, 0, "Loại hợp đồng"),
    "pay_months": ("number", False, 0, "Kỳ thanh toán (tháng)"),
    "electricity_unit": ("string", False, 0, "Đơn vị giá điện"),
    "water_unit": ("string", False, 0, "Đơn vị giá nước"),
    "foreigner_ok": ("string", False, 0, "Khách nước ngoài"),
    "ev_policy": ("string", False, 0, "Chính sách xe điện"),
    "area_landmark": ("string", False, 0, "Khu quen gọi"),
    # PARSEVILLA (Khanh 28/11): a villa post writes the land and the floor area apart; area_m2 keeps today's one
    # number, these two keep both so the card can show "Đất X m² · Sàn Y m²".
    "land_area_m2": ("number", False, 0, "Diện tích đất"),
    "floor_area_m2": ("number", False, 0, "Diện tích sàn"),
    "view_note": ("string", False, 0, "Ghi chú view"),
})

AMENITY_POINT_PER_ITEM = 0.5
HIGHLIGHT_POINT_PER_ITEM = 0.5


def get_detail_fields_for_type(property_type):
    """Return (field, label, weight) tuples for the selected property type."""
    schema = _detail_schema_for_type(property_type)
    return [(field, meta[3], meta[2]) for field, meta in schema.items()]


def _detail_schema_for_type(property_type):
    pt = str(property_type or "").lower().strip()
    if pt in HOUSE_TYPES:
        return TYPE_DETAIL_SCHEMAS["house"]
    if pt in APARTMENT_TYPES:
        return TYPE_DETAIL_SCHEMAS["apartment"]
    return {}


def _per_item_score(items, per_item, max_points, canonicalize=None):
    lst = items if isinstance(items, list) else []
    normalized = (canonicalize(a) if canonicalize else str(a).strip().lower()
                  for a in lst if str(a).strip())
    unique = {value for value in normalized if value is not None}
    return min(len(unique) * per_item, max_points)


def _amenity_code(value):
    """Return the catalog code represented by a code or its vi/en label."""
    needle = str(value or "").strip().casefold()
    for code in codes("amenities"):
        accepted = {code.casefold(), label("amenities", code, "vi").strip().casefold(),
                    label("amenities", code, "en").strip().casefold()}
        if needle in accepted:
            return code
    return None


FIELD_ALIASES = {
    "furnished": "furnishing",
    "deposit": "deposit_months",
}

# The database accepts every canonical/parser alias plus the four internal
# parser keys which are deliberately not exposed by the web listing form.
ALLOWED_PARSED_FIELDS = frozenset(MASTER_SCHEMA) | frozenset(FIELD_ALIASES) | {
    "telegram_username", "availability_note", "photo_count", "map",
    "ward_written", "landlord_phone", "amenities_auto", "amenities_rejected",
    # XT2: "Số 45" / "Kiệt 368" -- the owning broker's own detail; never printed anywhere else.
    "house_number",
    # IN-21: [low, high] of a written "10~12tr"; price_vnd stays the low end.
    "price_range",
    # SPLIT70: {"answer", "sibling", "siblings"} once the broker answered the several-home-types question.
    "bundle70",
    # BRIDGEQA2 M3: names of the terms filled from the broker's defaults (shown on the summary card).
    "defaulted_fields",
}


def normalize_parsed(parsed):
    """Map legacy keys to canonical schema keys without dropping unknown data."""
    out = {}
    for key, value in (parsed or {}).items():
        out[FIELD_ALIASES.get(key, key)] = value
    if "pet_policy" not in out and "pet_friendly" in out:
        out["pet_policy"] = pet_policy(out["pet_friendly"])
    if isinstance(out.get("amenities"), list):
        out["amenities"] = ["laundry_service" if str(v).lower() == "laundry" else v
                            for v in out["amenities"]]
    return out


def _passes_value_check(field, value, extra=None):
    """Use the same value gate as DB writes when awarding quality points."""
    if value is None or value == "":
        return False
    try:
        from db.listings import _check_parsed_value
        checked = _check_parsed_value(field, value)
    except (ValueError, TypeError):
        return False
    if checked is None or checked == "":
        return False
    if isinstance(checked, str) and checked.strip().lower() == "x":
        return False
    if field == "street":
        # The house block explicitly requires both a house number and street.
        # XT5: since XT2 the number is stored apart (parsed["house_number"]) and ``street`` is the
        # bare name, so a digit in either place counts; listings saved before XT2 keep it in street.
        import re
        text = str(checked).strip()
        number = str((extra or {}).get("house_number") or "")
        return bool(re.search(r"[^\W\d_]", text) and re.search(r"\d", text + " " + number))
    return True


def _field_score(p, field, ftype, weight, photo_count):
    if field == "available_from":
        state = availability(p, p.get("status"))
        return (weight if state["ok"] else 0), state["ok"]
    if field == "photos":
        ok = photo_count >= 3
        return (weight if ok else 0), ok
    if field == "amenities":
        pts = _per_item_score(p.get(field), AMENITY_POINT_PER_ITEM, weight,
                              canonicalize=_amenity_code)
        return pts, pts >= weight
    if field == "highlights":
        from db import listing_rules
        highlight_repeats_field = getattr(
            listing_rules, "highlight_repeats_field", lambda _item: None)
        pts = _per_item_score(
            p.get(field), HIGHLIGHT_POINT_PER_ITEM, weight,
            canonicalize=lambda item: (None if highlight_repeats_field(item)
                                       else str(item).strip().casefold()))
        return pts, pts >= weight
    if field == "description":
        ok = len(str(p.get(field) or "")) > 50
        return (weight if ok else 0), ok
    if field == "district":
        ok = (_passes_value_check("district", p.get("district")) or
              _passes_value_check("ward", p.get("ward")))
        return (weight if ok else 0), ok
    ok = _passes_value_check(field, p.get(field), p)
    return (weight if ok else 0), ok


def _score_rows(parsed):
    for field, meta in COMMON_SCHEMA.items():
        if field != "pet_friendly":
            yield field, meta
    yield "pet_policy", MASTER_SCHEMA["pet_policy"]
    yield from _detail_schema_for_type(parsed.get("property_type")).items()


def quality_rows(parsed, photo_count=0):
    """The single, client-safe explanation of every quality-score row.

    ``reason`` is deliberately short: it is shown in the Mini App score sheet.
    Keeping the earned point calculation here prevents the bot and web from
    silently drifting apart.
    """
    p = normalize_parsed(parsed)
    rows = []
    for field, (ftype, _required, weight, label) in _score_rows(p):
        earned, ok = _field_score(p, field, ftype, weight, photo_count)
        reason = ""
        if field == "highlights":
            from db import listing_rules
            highlight_repeat_notice = getattr(
                listing_rules, "highlight_repeat_notice", lambda _items: "")
            reason = highlight_repeat_notice(p.get(field))
        if not ok:
            if field == "photos": reason = "Nên có 3 ảnh"
            elif field == "amenities": reason = "Chỉ tiện ích trong danh sách được 0,5 điểm (tối đa 10 tiện ích)"
            elif field == "highlights":
                if not reason:
                    reason = "Mỗi điểm nổi bật khác nhau được 0,5 điểm (tối đa 6 điểm nổi bật)"
            elif field == "description": reason = "Viết mô tả trên 50 ký tự"
            else: reason = "Bổ sung thông tin này"
        rows.append({"field": field, "label": label, "earned": earned,
                     "max": weight, "ok": ok, "reason": reason})
    return rows


def quality_score(parsed, photo_count=0):
    """Return the v5 score and missing labels (common 75 + type block 25)."""
    score = 0
    missing = []
    for row in quality_rows(parsed, photo_count):
        score += row["earned"]
        if not row["ok"]:
            if row["field"] in ("amenities", "highlights") and row["earned"] > 0:
                missing.append(
                    f"{row['label']} (+{row['earned']:g}đ, thêm để đủ {row['max']}đ)")
            else:
                missing.append(row["label"])
    return min(score, QUALITY_TOTAL), missing


def quality_breakdown(parsed, photo_count=0):
    """Return score, remaining points by label, and achievable potential."""
    score = 0
    missing = []
    for row in quality_rows(parsed, photo_count):
        score += row["earned"]
        if not row["ok"]:
            missing.append((row["label"], row["max"] - row["earned"]))
    score = min(score, QUALITY_TOTAL)
    potential = min(score + sum(weight for _, weight in missing), QUALITY_TOTAL)
    return score, missing, potential
