"""Privacy-safe broker text built only from stored renter fields."""
import json
import re


_LINK = re.compile(r"(?i)\b(?:https?://|t\.me/|zalo\.me/|wa\.me/)\S+")
_EMAIL = re.compile(r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b")
_APP = re.compile(
    r"(?i)\b(?:zalo|viber|whatsapp|telegram|tele|facebook|fb)\b"
    r"\s*[:\-]?\s*(?:@?[\w.]+|(?:\+?\d[\d .,-]{7,}\d))?"
)
_HANDLE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{4,}")
_DIGITISH = re.compile(r"\+?\d(?:[\d\s.,-]*\d)?(?!\w)")
_MONEY_SUFFIX = re.compile(r"(?i)^\s*\d[\d.,]*(?:\s*)(?:tr|trieu|triệu|k|m|nghin|nghìn|ty|tỷ)\b")
_GROUPED_MONEY = re.compile(r"^([1-9]\d{0,2})([.,]\d{3}){2,}$")


def _mask_digitish(match):
    value = match.group(0)
    digits = re.sub(r"\D", "", value)
    if len(digits) < 9:
        return value
    compact = value.strip()
    if _MONEY_SUFFIX.match(compact):
        return value
    if (not compact.startswith(("+", "0")) and _GROUPED_MONEY.fullmatch(compact)
            and re.split(r"[.,]", compact)[-1] == "000"):
        return value
    return ""


def mask_contacts(text):
    """Remove contact channels while preserving accepted money spellings."""
    value = str(text or "")
    protected = []

    def protect_money(match):
        token = match.group(0)
        if (not token.startswith(("+", "0")) and _GROUPED_MONEY.fullmatch(token)
                and re.split(r"[.,]", token)[-1] == "000"):
            protected.append(token)
            return f"MONEYTOKEN{len(protected) - 1}X"
        return token

    value = re.sub(r"(?<!\d[.,])(?<![\w+])\d{1,3}(?:[.,]\d{3}){2,}(?!\w)", protect_money, value)
    value = _LINK.sub("", value)
    value = _EMAIL.sub("", value)
    value = _APP.sub("", value)
    value = _HANDLE.sub("", value)
    value = _DIGITISH.sub(_mask_digitish, value)
    value = re.sub(r"[ \t]{2,}", " ", value)
    value = re.sub(r"\s+([,.;:])", r"\1", value)
    for index, token in enumerate(protected):
        value = value.replace(f"MONEYTOKEN{index}X", token)
    return value.strip()


def _fields(row):
    value = (row or {}).get("parsed_fields") or {}
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            value = {}
    return value if isinstance(value, dict) else {}


def _summary(fields):
    from db.money import format_vnd

    bedrooms = fields.get("accepted_bedrooms") or fields.get("bedroom_options")
    if not bedrooms:
        bedrooms = fields.get("bedrooms")
        bedrooms = bedrooms if isinstance(bedrooms, list) else ([] if bedrooms is None else [bedrooms])
    labels = []
    if bedrooms:
        labels.append("/".join("Studio" if x in (0, "studio") else f"{x}PN" for x in bedrooms))
    areas = fields.get("areas", fields.get("accepted_areas", fields.get("district")))
    areas = areas if isinstance(areas, list) else ([areas] if areas else [])
    area_labels = []
    for area in areas:
        label = (area.get("ward") or area.get("district")) if isinstance(area, dict) else area
        if label:
            area_labels.append(str(label))
    if area_labels:
        labels.append(", ".join(area_labels))
    minimum = fields.get("budget_min", fields.get("min_price"))
    maximum = fields.get("budget_max", fields.get("max_price"))
    if minimum is not None and maximum is not None:
        labels.append(f"{format_vnd(minimum)}-{format_vnd(maximum)}")
    elif maximum is not None:
        labels.append(("khoảng " if fields.get("budget_approx") else "dưới ") + format_vnd(maximum))
    if fields.get("property_type"):
        from db.send_message import property_type_label
        labels.append(property_type_label(fields["property_type"]))
    elif isinstance(fields.get("property_types"), list) and len(fields["property_types"]) > 1:   # EMBERSTEPS 15/12
        from db.send_message import property_type_label
        labels.append("/".join(property_type_label(kind) for kind in fields["property_types"]))
    return " · ".join(labels)


def build_broker_post(request_row):
    """Build the common private/channel text without renter identity or raw text."""
    fields = _fields(request_row)
    summary = (request_row or {}).get("requirements_summary") or _summary(fields)
    lines = ["🎯 Có yêu cầu thuê mới", "", str(summary)]
    move_in = fields.get("move_in")
    if move_in:
        try:
            year, month, day = str(move_in).split("-")[:3]
            move_in = f"{int(day):02d}/{int(month):02d}/{year}"
        except (TypeError, ValueError):
            move_in = str(move_in)
        lines.append(f"Ngày dọn vào: {move_in}")
    if fields.get("pets") == "allowed" or fields.get("pets") is True:
        lines.append("Có thú cưng")
    lease = fields.get("lease_months")
    if isinstance(lease, int) and not isinstance(lease, bool) and lease > 0:
        lines.append(f"Thời hạn: {lease} tháng")
    furnishing = {"full": "đủ", "basic": "cơ bản", "empty": "không cần"}.get(fields.get("furnishing"))
    if furnishing:
        lines.append("Nội thất: " + furnishing)
    from db import softreq
    wishes = softreq.renter_keys(fields, (request_row or {}).get("original_text"))
    if wishes:
        lines.append("Khách cần thêm: " + ", ".join(softreq.LABEL_VI[key] for key in wishes))
    return mask_contacts("\n".join(lines))
