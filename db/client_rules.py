"""Shared client rules used by the bot and Mini App.

This module deliberately imports ``db.clients`` directly: it must not add
exports to the busy package facade in ``db.__init__``.
"""
import json
import re
from datetime import date
from intake import parser as listing_parser

from intake.normalize import normalize_phone
from . import clients
from .money import format_vnd
from .validate import FieldError, choice


# One ordered client pipeline for every progress rule (bot, web, progress bar).
CLIENT_PIPELINE = [
    "new", "sent", "pending_viewing", "scheduled", "viewed",
    "negotiating", "deposited", "contracted", "rented",
]

BEDROOM_OPTIONS = ("studio", 1, 2, 3, "4+")
# BEDS4 (Khanh 09/12): "4+" opens a second row "at least N bedrooms"; the N+ choices exclude each other.
BEDROOM_MORE_OPTIONS = ("4+", "5+", "6+", "7+")
BEDROOM_VALID = ("studio", 1, 2, 3) + BEDROOM_MORE_OPTIONS
GENDERS = ("male", "female")
GENDER_LABELS = {"male": "Nam", "female": "Nữ"}

CLIENT_NAME_EMPTY_TEXT = "(chưa có tên)"
CLIENT_PHONE_EMPTY_TEXT = "chưa có SĐT"

_PHONE_ALLOWED = re.compile(r"[0-9 .\-()+]*")
_VN_MOBILE = re.compile(r"0[35789]\d{8}")
_VN_LANDLINE = re.compile(r"02\d{9}")


def mask_phone(value):
    """Hide all but the last three characters of a phone (shared by renter bot and broker views)."""
    value = str(value or "")
    return ("\u2022" * max(0, len(value) - 3) + value[-3:]) if value else None


def check_phone(raw):
    """Check a phone typed on the public /s/ form (UX-FIX 23/11, spec section 8).

    Returns (canonical, reason). canonical is "0..." for Vietnam, "+..." for
    abroad, else None; reason is None when valid, "missing_country_code" for
    a foreign-looking number typed without + or 00, else "invalid".
    """
    if not isinstance(raw, str):
        return None, "invalid"
    text = raw.strip()
    if not text or len(text) > 32 or not _PHONE_ALLOWED.fullmatch(text):
        return None, "invalid"
    if text.count("+") > 1 or ("+" in text and re.search(r"\d", text.split("+")[0])):
        return None, "invalid"
    digits = re.sub(r"\D", "", text)
    plus = "+" in text
    national = None          # Vietnamese number without the country code
    foreign = None           # digits after + / 00 for another country
    if plus or digits.startswith("00"):
        body = digits if plus else digits[2:]
        if body.startswith("84"):
            national = body[2:]
        elif body.startswith("0") or not 8 <= len(body) <= 15:
            return None, "invalid"
        else:
            foreign = body
    elif digits.startswith("84") and len(digits) in (11, 12):
        national = digits[2:]
    elif digits.startswith("0"):
        national = digits[1:]
    if foreign:
        return "+" + foreign, None
    if national is not None:
        if national.startswith("0"):
            national = national[1:]
        vn = "0" + national
        ok = _VN_MOBILE.fullmatch(vn) or _VN_LANDLINE.fullmatch(vn)
        if ok and len(set(national)) > 1:
            return vn, None
    if plus or digits.startswith("00"):
        return None, "invalid"
    if (8 <= len(digits) <= 15 and not digits.startswith(("1800", "1900"))
            and ((digits[:1] in "123456789" and not digits.startswith("84"))
                 or digits.startswith("01"))):
        return None, "missing_country_code"
    return None, "invalid"


def canonical_phone(raw):
    """Stored form of a /s/ phone (0... Vietnam, +... abroad) or None when not acceptable."""
    return check_phone(raw)[0]


def find_open_share_client_by_phone(broker_id, phone, path=None):
    """Return this broker's already-visible client matching a canonical /s/ phone.

    This is deliberately separate from ``find_duplicate_clients``: a returning
    /s/ renter may have a rented/cancelled profile, must match by number only,
    and a profile created by an unconfirmed booking is not an open contact yet.
    """
    needle = canonical_phone(phone)
    if not needle:
        return None
    for client in clients.list_clients(broker_id, limit=1000, path=path):
        if client.get("phone_hidden"):
            continue
        if canonical_phone(client.get("phone") or "") == needle:
            return client
    return None

def gender_label(value):
    return GENDER_LABELS.get(value, "(chưa rõ)")

def clean_gender(value):
    if value in (None, ""):
        return None
    return choice(value, "gender", GENDERS)

def read_client_gender(text):
    words = str(text or "")
    prefixes = (("male", "a" + "nh"), ("female", "ch" + "\u1ecb"))
    prefix_words = {word for _, word in prefixes}
    blocked = {"em", "gái", "trai", "ấy", "này", "kia", "ơi", "ạ", "và", "với", "cần", "tìm", "muốn", "thuê", "đang", "có", "ở", "mình", "chồng", "vợ", "b" + "ạn", "nhà", "ta", "họ", "làm"}
    found = []
    for gender, prefix in prefixes:
        for m in re.finditer(rf"(?i)(?:^|\s){prefix}\s+([^,\s]+)", words):
            name = m.group(1)
            if name.lower() in blocked or name.lower() in prefix_words:
                continue
            before = words[:m.start()]
            if name[:1].isupper() or not before.strip():
                found.append(gender)
    if "male" in found and "female" in found:
        return None
    return found[0] if found else None


_ENGLISH_LANGUAGE_WORDS = frozenset(
    "looking need budget near bedroom bedrooms br apartment house month per usd rent move from with the for and hi hello please beach".split()
)
_VIETNAMESE_PLAIN_WORDS = frozenset(
    "can thue tim phong pn tr trieu gan bien khach".split()
)


def read_client_language(text):
    """Infer one of the five client languages from pasted text."""
    value = str(text or "")
    if re.search(r"[\uac00-\ud7af]", value):
        return "ko"
    if re.search(r"[\u0400-\u04ff]", value):
        return "ru"
    if re.search(r"[\u4e00-\u9fff]", value):
        return "zh"
    if re.search(r"[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", value):
        return "vi"
    words = set(re.findall(r"[a-z]+", value.lower()))
    if len(words & _ENGLISH_LANGUAGE_WORDS) >= 2:
        return "en"
    if words & _VIETNAMESE_PLAIN_WORDS:
        return "vi"
    return None

def normalize_bedroom_choices(values):
    """Return canonical bedroom choices while preserving first-seen order."""
    clean = clients._validated_choice_lists({"accepted_bedrooms": values})[
        "accepted_bedrooms"]
    out = []
    for value in clean:
        if value == 0:
            value = "studio"
        if isinstance(value, str) and value.lower() == "studio":
            value = "studio"
        if value not in out:
            out.append(value)
    more = [v for v in out if clients.bedroom_or_more(v) is not None]
    if len(more) > 1:       # BEDS4: the N+ choices exclude each other; the lowest floor wins
        keep = min(more, key=clients.bedroom_or_more)
        out = [v for v in out if clients.bedroom_or_more(v) is None or v == keep]
    return out


def bedroom_choice_from_count(number):
    """BEDS4: a plain count from a person's words or an AI read -> a canonical choice (4 and up become N+, capped at 7+)."""
    if number == 0 or number == "studio":
        return "studio"
    number = int(number)
    return number if number <= 3 else f"{min(number, 7)}+"

def bedroom_choice_fields(values, current=None):
    """Build the shared bedroom write, including the studio-type cleanup."""
    choices = normalize_bedroom_choices(values)
    fields = {"accepted_bedrooms": choices,
              "bedrooms": clients._bedroom_scalar_from_choices(choices)}
    if current and current.get("property_type") == "studio" and "studio" not in choices:
        fields["property_type"] = None
    return fields

def toggle_bedroom_choice(choices, value):
    """Toggle one canonical choice, keeping the picker order."""
    current = normalize_bedroom_choices(choices or [])
    value = normalize_bedroom_choices([value])[0]
    if value in current:
        current.remove(value)
    else:
        if clients.bedroom_or_more(value) is not None:
            current = [v for v in current if clients.bedroom_or_more(v) is None]
        current.append(value)
    return current

def bedroom_choice_text(value):
    if isinstance(value, str) and value.lower() == "studio":
        return "Studio"
    if clients.bedroom_or_more(value) is not None:
        return f"{clients.bedroom_or_more(value)}PN+"
    return f"{int(value)}PN"


def bedroom_choice_labels(choices):
    normalized = normalize_bedroom_choices(choices or [])
    def order(value):
        if value == "studio":
            return (0, 0, 0)
        return (1, clients.bedroom_or_more(value) if clients.bedroom_or_more(value) is not None else int(value),
                1 if clients.bedroom_or_more(value) is not None else 0)
    ordered = sorted(normalized, key=order)
    return [bedroom_choice_text(value) for value in ordered]

def bedroom_choice_labels_for_values(choices):
    """Return server labels aligned with the supplied choice order for UIs."""
    return [bedroom_choice_text(value) for value in normalize_bedroom_choices(choices or [])]

def bedroom_choices_label(choices):
    labels = bedroom_choice_labels(choices)
    return "" if not labels else (" hoặc ".join(labels) if len(labels) == 2 else ", ".join(labels))

def client_bedroom_choices(client):
    """Read legacy and current client rows as canonical choices."""
    stored = client.get("accepted_bedrooms") or []
    if isinstance(stored, str):
        try:
            stored = json.loads(stored)
        except (TypeError, ValueError):
            stored = []
    if stored:
        return normalize_bedroom_choices(stored)
    bedrooms = client.get("bedrooms")
    if bedrooms is not None:
        return ["studio" if float(bedrooms) == 0 else int(float(bedrooms))]
    if client.get("property_type") == "studio":
        return ["studio"]
    return []


def client_status_rank(status):
    """Return the monotonic rank used by shared client progress rules."""
    if status == "cancelled":
        return len(CLIENT_PIPELINE) + 1
    if status == "viewing":
        return CLIENT_PIPELINE.index("scheduled")
    return CLIENT_PIPELINE.index(status) if status in CLIENT_PIPELINE else 0


CLIENT_STATUS_LABEL = {
    "new": "Mới", "sent": "Đã gửi tin", "pending_viewing": "Chờ chốt xem",
    "scheduled": "Đã chốt xem", "viewed": "Đã xem", "negotiating": "Đàm phán",
    "deposited": "Đã cọc", "contracted": "Đã kí HĐ", "rented": "Đã thuê",
    "cancelled": "Đã hủy",
    # Read old rows, but do not permit this status in new writes.
    "viewing": "Đang xem",
}

_WRITABLE_STATUSES = tuple(s for s in clients.CLIENT_STATUSES
                           if s not in ("viewing", "cancelled"))

_DUPLICATE_CLIENT_TEMPLATE = ("Em thấy có khách đang mở trùng thông tin. "
                              "{Pn} muốn dùng khách cũ hay vẫn tạo mới?")
_CANCEL_VIA_CANCEL_TEMPLATE = "{Pn} dùng nút Hủy khách để xác nhận nhé."
_CLIENT_CANCELLED_REFUSAL_TEMPLATE = (
    "Khách này đã hủy. {Pn} mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé.")


def _broker_text(template, broker_id=None, *, broker=None):
    from .brokers import broker_pronoun
    pn = broker_pronoun(broker_id, broker=broker)
    return template.format(Pn=pn.capitalize(), pn=pn)


def duplicate_client_text(broker_id=None, *, broker=None):
    return _broker_text(_DUPLICATE_CLIENT_TEMPLATE, broker_id, broker=broker)


def cancel_via_cancel_text(broker_id=None, *, broker=None):
    return _broker_text(_CANCEL_VIA_CANCEL_TEMPLATE, broker_id, broker=broker)


DUPLICATE_CLIENT_TEXT = duplicate_client_text()
CANCEL_VIA_CANCEL_TEXT = cancel_via_cancel_text()
CLIENT_CANCELLED_REFUSAL_TEXT = _broker_text(_CLIENT_CANCELLED_REFUSAL_TEMPLATE)


REQUIREMENTS_RAW_MAX = 4096


def validate_client_fields(fields, *, creating):
    """Return all client field errors without writing anything."""
    fields = fields or {}
    errors = []
    if "name" in fields or creating:
        name = fields.get("name", "")
        if not isinstance(name, str):
            errors.append(FieldError("name", "bad_type"))
        elif not name.strip():
            errors.append(FieldError("name", "required"))
        elif len(name.strip()) > 100:
            errors.append(FieldError("name", "out_of_range"))
    # CLIENTREAD3 (Khanh 28/11): needs text takes a whole Telegram message (4096), the most the bot can receive
    for field, maximum in (("requirements_raw", REQUIREMENTS_RAW_MAX), ("notes", 4000)):
        if field in fields:
            value = fields[field]
            if not isinstance(value, str):
                errors.append(FieldError(field, "bad_type"))
            elif len(value) > maximum:
                errors.append(FieldError(field, "out_of_range"))
    return errors


def _client_error_text_base(field, reason):
    """Vietnamese retry text tied to the field that actually failed."""
    labels = {
        "name": "Tên khách", "requirements_raw": "Phần nhu cầu", "notes": "Ghi chú",
        "budget_min": "Ngân sách", "budget_max": "Ngân sách", "bedrooms": "Số phòng ngủ",
        "district": "Khu vực", "ward": "Phường/xã", "phone": "SĐT", "move_in_date": "Ngày dọn vào",
        "pets": "Thông tin thú cưng", "lease_months": "Thời hạn thuê",
        "want_amenities": "Tiện ích cần có", "want_views": "View cần có",
        "want_lease_type": "Loại thuê", "needs_foreigner_ok": "Nhận khách nước ngoài",
        "needs_ev": "Xe điện",
    }
    label = "Ngôn ngữ" if field == "language" else labels.get(field, "Thông tin này")
    if reason == "required":
        return f"{label} là bắt buộc, {{pn}} nhập lại giúp em nhé."
    if reason == "out_of_range":
        limits = {"name": "tối đa 100 ký tự", "requirements_raw": "tối đa 4.096 ký tự",
                  "notes": "tối đa 4.000 ký tự", "bedrooms": "từ 0 đến 10 phòng"}
        return f"{label} {limits.get(field, 'ngoài khoảng cho phép')}, {{pn}} nhập lại giúp em nhé."
    if reason == "min_gt_max":
        return "Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. {Pn} nhập lại giúp em nhé."
    if reason == "price_maybe_millions":
        return "Ý {pn} là số tiền tính theo triệu phải không ạ?"
    if reason == "not_allowed":
        return f"{label} có giá trị chưa có trong danh mục, {{pn}} chọn lại giúp em nhé."
    if reason == "not_in_catalog" and field in ("district", "ward"):
        return f"{label} chưa có trong danh mục khu vực, {{pn}} nhập lại giúp em nhé."
    return f"{label} chưa đúng định dạng, {{pn}} nhập lại giúp em nhé."


def client_error_text(field, reason, broker_id=None, *, broker=None):
    return _broker_text(_client_error_text_base(field, reason), broker_id, broker=broker)


def client_area(text, parsed_area=None):
    """Return the client area and an optional recognized outside-catalog place."""
    from geo import locations
    from .validate import catalog_location
    area = locations.guess_client_area(text)
    parsed_area = parsed_area or {}
    # The listing parser reads any place name as an area; drop its district when
    # only a Bà Nà view (client scrub) produced it.
    area_text = locations.client_area_scrub(text)
    if (parsed_area.get("district")
            and not locations.guess_area(area_text).get("district")
            and locations.guess_area(text).get("district") == parsed_area["district"]):
        parsed_area = {}
    # The listing parser reads a street named like a commune ("đường Hóa Sơn 7")
    # as that commune; a known street's own district wins over it.
    street_district = locations.client_street_district(text)
    if (street_district and area.get("district") == street_district
            and parsed_area.get("district") not in (None, street_district)):
        parsed_area = {}
    if parsed_area.get("district") and area.get("district") != parsed_area["district"]:
        ward = area.get("ward")
        if (ward and locations.is_clashing_area_name(ward, parsed_area["district"])
                and not locations.explicit_ward_phrase(text, ward)):
            ward = None
        area = {"district": parsed_area["district"], "ward": ward}
    elif (parsed_area.get("district") and area.get("district") and area.get("ward")
          and locations.is_clashing_area_name(area["ward"], area["district"])
          and not locations.explicit_ward_phrase(text, area["ward"])):
        area["ward"] = None
    if parsed_area.get("district") and not area.get("ward"):
        original_ward = locations.guess_client_area(text).get("ward")
        if (original_ward and locations.is_clashing_area_name(original_ward, parsed_area["district"])
                and not locations.explicit_ward_phrase(text, original_ward)):
            scrubbed = re.sub(r"(?<![a-z0-9])" + re.escape(locations.normalize_location_name(original_ward))
                              + r"(?![a-z0-9])", " ", locations.normalize_location_name(text))
            reread = locations.guess_client_area(scrubbed)
            def is_catalogued(value, field):
                if not value:
                    return True
                try:
                    catalog_location(value, field)
                    return True
                except FieldError:
                    return False

            reread_is_catalogued = all(
                is_catalogued(reread.get(field), field)
                for field in ("district", "ward")
            )
            reread_districts = locations.old_districts_for_ward(reread.get("ward"))
            if (reread.get("ward")
                    and not locations.is_clashing_area_name(reread["ward"], parsed_area["district"])
                    and parsed_area["district"] in reread_districts
                    and reread_is_catalogued):
                area["ward"] = reread["ward"]
    outside = None
    for field in ("district", "ward"):
        value = area.get(field)
        if not value:
            continue
        try:
            area[field] = catalog_location(value, field)
        except FieldError:
            outside = value
            area = {"district": None, "ward": None}
            break
    if (not outside and not area.get("district") and not area.get("ward")
            and not locations.client_street_ambiguous(text)):
        from broker_clients.client_request import read_client_area
        area.update(read_client_area(area_text))
    if not outside:
        # V6 (Khanh 17/11): "A hoac B" keeps BOTH areas (matching accepts either), not just the first.
        from broker_clients.client_request import read_area_choices, read_area_hierarchy
        choices = read_area_choices(text)
        if choices:
            area = {"district": None, "ward": None, "accepted_areas": choices}
        else:
            # AREAFIX (Khanh 17/11): "Hoa Xuan, Cam Le" is one area: the ward in the district that holds it.
            inside = read_area_hierarchy(text)
            if inside:
                area = {"district": inside["district"], "ward": inside["ward"]}
    return area, outside


def apply_client_area(requirements, text, parsed_area=None):
    """Read and replace every client-area field, including outside notices."""
    area, outside = client_area(text, parsed_area)
    result = dict(requirements or {})
    for key in ("district", "ward", "accepted_areas"):
        result.pop(key, None)
    if area.get("accepted_areas"):
        result["accepted_areas"] = list(area["accepted_areas"])
    if area.get("district"):
        result["district"] = area["district"]
    if area.get("ward"):
        result["ward"] = area["ward"]
    elif outside:
        # Preserve the outside place through the parse/create handoff; the
        # write layer clears it and the API renders the shared notice.
        result["ward"] = outside
    return result, outside


def client_area_label(client_or_area):
    """Return the single public area label shared by bot and web."""
    from geo import locations
    area = client_or_area or {}
    district, ward = area.get("district"), area.get("ward")
    areas = clients._json_list(area.get("accepted_areas"))
    if not ward and len(areas) > 1:
        return ", ".join(areas)    # AREACHIPS 16/12: a client with several areas shows all of them, not only the first
    if not district and not ward:
        return ", ".join(clients._json_list(area.get("accepted_areas")))
    if ward:
        prefix = "X." if locations.client_unit_type(ward) == "commune" else "P."
        ward_text = f"{prefix} {ward}"
        return f"{district} · {ward_text}" if district else ward_text
    return str(district)


def client_req_summary(client):
    """Return the one compact requirement summary shared by bot and web."""
    client = client or {}
    parts = []
    bedroom_label = bedroom_choices_label(client_bedroom_choices(client))
    if bedroom_label:
        parts.append(bedroom_label)
    area = client_area_label(client)
    if area:
        parts.append(area)
    minimum, maximum = client.get("budget_min"), client.get("budget_max")
    if minimum and maximum:
        parts.append(f"{format_vnd(minimum)}-{format_vnd(maximum)}")
    elif maximum:
        # V6.2b (staging 17/11): ngân sách một số ("15 triệu") = khoảng, bot và web cùng chữ.
        parts.append(("khoảng " if client.get("budget_approx") else "<") + format_vnd(maximum))
    elif minimum:
        parts.append(f">{format_vnd(minimum)}")
    property_type = client.get("property_type")
    if (property_type
            and str(property_type).casefold() not in bedroom_label.casefold()):
        from db.send_message import property_type_label
        parts.append(property_type_label(property_type))
    return " ".join(parts)


def move_in_text(value):
    """Render an ISO move-in date for client-facing confirmation text."""
    if not value:
        return "(chưa rõ)"
    try:
        return date.fromisoformat(str(value)).strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return "(chưa rõ)"


def _fold_text(text):
    import unicodedata
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return text.replace("đ", "d")


def _read_iso_move_in(text):
    """"dọn vào 2026-12-01" is an explicit date; the rule lives in client_request (shared with the renter path)."""
    from broker_clients.client_request import read_iso_move_in
    return read_iso_move_in(text)


_NEGATION_BEFORE = re.compile(
    r"(?:\b(?:khong\s+can|khong\s+co|khong|ko|without|don'?t\s+need|do\s+not\s+need)\b[^,.;]{0,12}"
    r"|\bno\s+)$")
_NEGATION_AFTER = re.compile(r"^\W*(?:not\s+(?:needed|required)|khong\s+can)\b")


def _negated(text, start, end):
    before = _fold_text(text[:start])[-18:]
    after = _fold_text(text[end:end + 24])
    return bool(_NEGATION_BEFORE.search(before) or _NEGATION_AFTER.match(after))


_LEASE_TYPE_WORDS = (
    ("short_term", re.compile(r"\bngan\s+han\b|\bshort[- ]?term\b")),
    ("long_term", re.compile(r"\bdai\s+han\b|\blong[- ]?term\b")),
    ("flexible", re.compile(r"\blinh\s+hoat\b|\bflexible\b")),
)
_FOREIGNER_WORDS = re.compile(
    r"\b(?:nguoi|khach)\s+(?:nuoc\s+ngoai|tay|ngoai\s+quoc)\b|\bforeigners?\b|\bexpats?\b")
_EV_WORDS = re.compile(
    r"\bxe\s+dien\b|\bsac\s+xe\b|\bev\b"
    r"|\belectric\s+(?:car|vehicle|scooter|bike|motorbike)\b|\bcharging\b")


def _word_hits(pattern, text):
    """(start, end) of each match in ``text`` (matches run on the folded copy;
    folding keeps one character per character for precomposed Vietnamese)."""
    return [(m.start(), m.end()) for m in pattern.finditer(_fold_text(text))]


def read_client_wants(text):
    """MATCHCODE: the coded wants typed in a client request (bot = web).

    Returns only keys that have a value: want_amenities, want_views
    (codes), want_lease_type (only from explicit words), needs_foreigner_ok,
    needs_ev (True).  A negated mention ("không cần hồ bơi") is not a want."""
    from listings import listing_codes
    text = str(text or "")
    out = {}
    for key, field in (("want_amenities", "amenities"), ("want_views", "view")):
        codes_found = []
        for hit in listing_codes.match_field(field, text):
            start, end = hit["span"]
            if hit["code"] not in codes_found and not _negated(text, start, end):
                codes_found.append(hit["code"])
        if codes_found:
            out[key] = codes_found
    folded = _fold_text(text)
    for code, pattern in _LEASE_TYPE_WORDS:
        if pattern.search(folded):
            out["want_lease_type"] = code
            break
    if any(not _negated(text, a, b) for a, b in _word_hits(_FOREIGNER_WORDS, text)):
        out["needs_foreigner_ok"] = True
    if any(not _negated(text, a, b) for a, b in _word_hits(_EV_WORDS, text)):
        out["needs_ev"] = True
    return out


def client_wants_labels(client, lang="vi"):
    """Display labels of the coded wants, e.g. ["Hồ bơi", "View biển", ...]."""
    from listings import listing_codes
    client = client or {}
    labels = [listing_codes.label("amenities", code, lang)
              for code in client.get("want_amenities") or []]
    views = ("View {}" if lang == "vi" else "{} view")
    labels += [views.format(listing_codes.label("view", code, lang).lower()
                            if lang == "vi" else listing_codes.label("view", code, lang))
               for code in client.get("want_views") or []]
    # FIX4-2: the floor wants the shared reader finds in the need (db.request_fields), shown with the other wants
    from .request_fields import client_wants
    floor_wants = client_wants(client)
    if floor_wants.get("high_floor"):
        labels.append("Tầng cao" if lang == "vi" else "High floor")
    if floor_wants.get("min_floor"):
        labels.append(f"Từ tầng {int(floor_wants['min_floor'])} trở lên" if lang == "vi"
                      else f"Floor {int(floor_wants['min_floor'])} or higher")
    if client.get("needs_foreigner_ok"):
        labels.append("Nhận khách nước ngoài" if lang == "vi" else "Foreigners welcome")
    if client.get("needs_ev"):
        labels.append("Có xe điện" if lang == "vi" else "Has an EV")
    if client.get("want_lease_type"):
        labels.append(listing_codes.label("lease_type", client["want_lease_type"], lang))
    return labels


def _apply_shared_reads(parsed, text, shared):
    """CLIENTREAD (Khanh 28/11): the fields the renter reader already reads, read the same way here."""
    # Excluded places: districts/wards as catalog dicts, buildings by name (db.matching matches them by name).
    excluded = []
    for item in (shared.parse_client_request(text).get("excluded_areas") or []):
        if item.get("level") == "district" and item.get("district"):
            entry = {"district": item["district"]}
        elif item.get("level") in ("ward", "landmark") and item.get("ward"):
            entry = {"ward": item["ward"]}
        else:
            continue          # buildings come from read_building_preferences, as the renter wrote them
        try:
            from .validate import catalog_location
            entry = {k: catalog_location(v, k) for k, v in entry.items()}
        except FieldError:
            continue
        if entry not in excluded:
            excluded.append(entry)
    prefs = shared.read_building_preferences(text)
    excluded += [{"building": name} for name in prefs["excluded"]]
    if excluded:
        parsed["excluded_areas"] = excluded
    if prefs["preferred"]:
        parsed["preferred_buildings"] = prefs["preferred"]
    # A list of buildings in several districts is a choice of those districts (as the renter reader does).
    if len(prefs["districts"]) >= 2:
        parsed["accepted_areas"] = prefs["districts"]
        parsed.pop("district", None)
        parsed.pop("ward", None)
    # Budget: "15 triệu (tối đa 17 triệu)" keeps 15 as the floor.
    shared.apply_budget_target_cap(parsed, text)
    # Stay: the renter reader's rule (owner decision 20/10: of two options the shorter), range kept for display.
    months = shared._stay_months(shared._norm(text))
    if months is not None:
        parsed["lease_months"] = months
    lease_range = shared.read_lease_range(text)
    if lease_range:
        parsed["lease_range"] = list(lease_range)
    contacts = shared.read_client_contacts(text)
    if contacts:
        parsed["contacts"] = contacts
    soft = shared.read_soft_needs(text)
    if soft:
        parsed["soft_needs"] = soft
    if _bilingual(text):
        parsed["bilingual"] = True


def _bilingual(text):
    """Both a Vietnamese and an English part of real length (a translated post)."""
    langs = set()
    for block in re.split(r"\n\s*\n|_{3,}|-{3,}", str(text or "")):
        if len(re.findall(r"\w+", block)) >= 12:
            lang = read_client_language(block)
            if lang in ("vi", "en"):
                langs.add(lang)
    return langs == {"vi", "en"}


def excluded_labels(excluded):
    """Display names of excluded places: building names, wards, districts."""
    out = []
    for item in excluded or []:
        if isinstance(item, dict):
            label = item.get("building") or item.get("ward") or item.get("district")
        else:
            label = item
        if label and str(label) not in out:
            out.append(str(label))
    return out


def lease_text(req):
    rng = (req or {}).get("lease_range")
    if rng and len(rng) == 2:
        return f"{int(rng[0])}–{int(rng[1])} tháng"
    if (req or {}).get("lease_months") is not None:
        return f"{int(req['lease_months'])} tháng"
    return ""


def paste_note_text(req):
    """The client note saved with a pasted request: what no structured field holds (bot and web alike)."""
    req = req or {}
    # CLIENTREAD2: contacts, preferred and refused buildings have their own fields now, not repeated here.
    parts = []
    if req.get("lease_range"):
        parts.append("Thuê " + lease_text(req))
    if req.get("soft_needs"):
        parts.append("Yêu cầu thêm: " + ", ".join(req["soft_needs"]))
    if req.get("bilingual"):
        parts.append("Khách viết song ngữ Việt/Anh")
    return "\n".join(parts)


def read_client_requirements(text):
    """Parse typed client needs once, including both area levels."""
    from intake import parser as listing_parser
    from broker_clients import client_request as shared
    # CLIENTREAD (Khanh 28/11): excluded places are blanked before the listing parser and the area reader
    # look for a wanted area, so "Không quan tâm đến: Sam Towers" never becomes Hải Châu.
    area_text = shared.blank_excluded(text)
    parsed = listing_parser.parse_query(area_text, read_budget=True)
    full_read = listing_parser.parse_query(text, read_budget=True)
    for key in ("min_price", "max_price", "budget_approx"):
        parsed.pop(key, None)
        if key in full_read:
            parsed[key] = full_read[key]
    parsed["language"] = read_client_language(text)
    gender = read_client_gender(text)
    if gender:
        parsed["gender"] = gender
    area, outside = client_area(area_text, parsed)
    if area.get("district"):
        parsed["district"] = area["district"]
    else:
        parsed.pop("district", None)
    if area.get("ward"):
        parsed["ward"] = area["ward"]
    else:
        parsed.pop("ward", None)
    if area.get("accepted_areas"):
        parsed["accepted_areas"] = area["accepted_areas"]
        parsed.pop("district", None)
        parsed.pop("ward", None)
    from broker_clients.client_request import read_move_in
    move_in = read_move_in(text)
    if move_in:
        parsed["move_in_date"] = move_in
    iso_move_in = _read_iso_move_in(text)
    if iso_move_in:
        parsed["move_in_date"] = iso_move_in
    parsed.update(read_client_wants(text))
    extras = parse_client_extras(text)
    if extras.get("pets"):
        parsed["pets"] = extras["pets"]
    if extras.get("lease_months") is not None:
        parsed["lease_months"] = extras["lease_months"]
    _apply_shared_reads(parsed, text, shared)
    if outside:
        parsed["ward"] = outside
    if ("bedrooms" in parsed and "accepted_bedrooms" not in parsed
            and parsed["bedrooms"] is not None
            and 0 <= parsed["bedrooms"] <= 10):
        parsed["accepted_bedrooms"] = [int(parsed["bedrooms"])]
    return parsed


def extract_client_name(text, phone=""):
    """Extract the name after 'ten'/'tên', excluding requirement words."""
    value = str(text or "").strip()
    # BWFIX G (28/11): "Khách mới: chị Lan cần..." - "Khách mới:" là nhãn mở đầu, không phải tên
    # (trước đây ra tên "Mới"). Bỏ nhãn đó khi có dấu hai chấm/gạch ngay sau.
    value = re.sub(r"(?i)^(?:khách|khach)(?:\s+(?:hàng|hang))?(?:\s+(?:mới|moi))?\s*[:\-–]\s*", "", value)
    match = re.search(r"(?:\+?84|0)(?:[\s.\-]*\d){9}", value) if phone else None
    before = value[:match.start()] if match else value
    after = value[match.end():] if match else ""
    named = re.search(r"(?i)\b(?:tên|ten)\s+([^,\.\n]+)", before)
    stop = {"tên", "ten", "cần", "can", "tìm", "tim", "muốn", "muon",
            "thuê", "thue", "phòng", "phong", "pn", "tr", "triệu",
            "trieu", "ở", "o", "khu", "đường", "duong", "quận", "quan",
            "dưới", "duoi", "trên", "tren", "gấp", "gap", "người", "nguoi"}
    if named:
        words = re.findall(r"[A-Za-zÀ-ỹà-ỹ0-9]+", named.group(1))
        words = [w for w in words if not any(ch.isdigit() for ch in w)
                 and w.casefold() not in stop]
        if words:
            return " ".join(w.capitalize() for w in words[:3])
    for fragment in (before, after):
        words = re.findall(r"[A-Za-zÀ-ỹà-ỹ0-9]+", fragment)
        # "Khách John Smith" / "khách hàng ..." : "khách" là danh từ chung,
        # không thuộc tên (đi thử 16/11: tin gửi khách mở đầu "Chào Khách John").
        while words and words[0].casefold() in {"tên", "ten"}:
            words.pop(0)
        if words and words[0].casefold() in {"khách", "khach"}:
            words.pop(0)
            # "hàng" chỉ bỏ khi đi liền sau "khách" ("khách hàng"); đứng một
            # mình "Hằng/Hang" là tên người.
            if words and words[0].casefold() in {"hàng", "hang"}:
                words.pop(0)
        picked = []
        # V6.5 (g): "Khách Minh Thử Mười Một, cần..." - the name ends at the first comma, so the
        # cap of 3 words cut "Một"; up to 5 words are allowed while the name stays in its clause.
        clause = re.split(r"[,.;:\n]", fragment.strip(), maxsplit=1)[0]
        in_clause = len(re.findall(r"[A-Za-zÀ-ỹà-ỹ0-9]+", clause))
        cap = 5 if in_clause <= 6 and "".join(clause.split()) != "" else 3
        skipped = len(re.findall(r"[A-Za-zÀ-ỹà-ỹ0-9]+", fragment)) - len(words)
        for idx, word in enumerate(words):
            if any(ch.isdigit() for ch in word) or word.casefold() in stop:
                break
            if idx + skipped >= in_clause and cap == 5:
                break
            picked.append(word)
            if len(picked) >= cap:
                break
        if picked:
            return " ".join(w.capitalize() for w in picked)
    # Chỉ có chữ chung "Khách" (không có tên): giữ như trước, tên bắt buộc phải có.
    if re.match(r"(?i)\s*(?:khách|khach)\b", value):
        return "Khách"
    return ""


def merge_typed_requirements(existing, text, *, preserve_bedroom=False):
    """Merge typed fields while retaining a bedroom selected by button."""
    current = dict(existing or {})
    parsed = read_client_requirements(text)
    current.update(parsed)
    if preserve_bedroom:
        current.update({k: (existing or {})[k]
                        for k in ("bedrooms", "accepted_bedrooms")
                        if k in (existing or {})})
    return current


def outside_area_place(fields):
    """Recognize a structured client area rejected by the write catalogue."""
    from geo import locations
    from .validate import catalog_location
    for field in ("ward", "district"):
        value = (fields or {}).get(field)
        if not value:
            continue
        try:
            catalog_location(value, field)
        except FieldError:
            guessed = locations.guess_client_area(value)
            if guessed.get("district"):
                try:
                    catalog_location(guessed["district"], "district")
                    return None
                except FieldError:
                    pass
            if guessed.get("district") or guessed.get("ward"):
                return value
    return None


def _area_outside_text_future(place, pronoun=None, *, broker_id=None):
    """The one broker-facing sentence shared by bot and Mini App."""
    if broker_id is not None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun(broker_id)
    elif pronoun is None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun()
    return (f"{pronoun.capitalize()}, {place} chưa có trong danh mục khu vực; "
            "em sẽ lưu khách không lọc khu vực nhé.")


def area_unknown_text(place, pronoun=None, *, broker_id=None):
    """Khanh 17/11 (f): shared by the bot confirmation and the mini app parse notice."""
    if broker_id is not None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun(broker_id)
    elif pronoun is None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun()
    return f"Em chưa biết {place} ở khu nào, {pronoun} chọn thêm khu nhé."


def area_outside_text(place, pronoun=None, *, broker_id=None, saved=False):
    """Return the shared outside-area notice in future or past tense."""
    if broker_id is not None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun(broker_id)
    elif pronoun is None:
        from .brokers import broker_pronoun
        pronoun = broker_pronoun()
    action = ("em \u0111\u00e3 l\u01b0u kh\u00e1ch, kh\u00f4ng l\u1ecdc khu v\u1ef1c"
              if saved else
              "em s\u1ebd l\u01b0u kh\u00e1ch kh\u00f4ng l\u1ecdc khu v\u1ef1c nh\u00e9")
    return (f"{pronoun.capitalize()}, {place} ch\u01b0a c\u00f3 trong danh m\u1ee5c "
            f"khu v\u1ef1c; {action}.")


def set_client_status(broker_id, client_id, status):
    """Set a current status; touch contact time only for a real transition."""
    if status == "cancelled":
        return {"ok": False, "changed": False, "ask_commission": False,
                "kind": "use_cancel", "text_vi": cancel_via_cancel_text(broker_id)}
    if status not in _WRITABLE_STATUSES:
        return {"ok": False, "changed": False, "ask_commission": False,
                "kind": "invalid_status"}
    client = clients.get_client(client_id, broker_id=broker_id)
    if not client:
        return {"ok": False, "changed": False, "ask_commission": False,
                "kind": "not_found"}
    changed = client.get("status") != status
    if changed:
        clients.update_client(client_id, broker_id=broker_id, status=status)
        clients.touch_contact(client_id, broker_id=broker_id)
    return {"ok": True, "changed": changed,
            "ask_commission": changed and status in ("contracted", "rented")}


def cancel_client(broker_id, client_id):
    """Keep the client row and close it as cancelled."""
    client = clients.get_client(client_id, broker_id=broker_id)
    if not client:
        return {"ok": False, "changed": False, "kind": "not_found"}
    changed = client.get("status") != "cancelled"
    if changed:
        clients.update_client(client_id, broker_id=broker_id, status="cancelled")
        clients.touch_contact(client_id, broker_id=broker_id)
    return {"ok": True, "changed": changed, "kind": "cancelled"}


def reopen_client(broker_id, client_id, *, source):
    """Reopen an owned cancelled client as new without changing other fields."""
    client = clients.get_client(client_id, broker_id=broker_id)
    if not client:
        return {"ok": False, "kind": "not_found"}
    if client.get("status") != "cancelled":
        return {"ok": False, "kind": "not_cancelled"}
    clients.update_client(client_id, broker_id=broker_id, status="new")
    return {"ok": True, "kind": "reopened", "changed": True}


def client_closed_refusal(client, broker_id=None):
    """Return the common refusal for writes against a cancelled client."""
    if client and client.get("status") == "cancelled":
        return {"ok": False, "kind": "client_cancelled",
                "text_vi": _broker_text(_CLIENT_CANCELLED_REFUSAL_TEMPLATE, broker_id)}
    return None


def merge_requirements(broker_id, client_id, text):
    """Parse an edit and retain requirement fields absent from its sentence."""
    client = clients.get_client(client_id, broker_id=broker_id)
    if not client:
        return {}
    parsed = read_client_requirements(text)
    merged = {
        "min_price": client.get("budget_min"), "max_price": client.get("budget_max"),
        "bedrooms": client.get("bedrooms"), "district": client.get("district"),
        "ward": client.get("ward"),
        "accepted_areas": client.get("accepted_areas") or [],
        "move_in_date": client.get("move_in_date"),
        "property_type": client.get("property_type"),
        "budget_approx": bool(client.get("budget_approx")),
    }
    if not client.get("gender") and parsed.get("gender"):
        merged["gender"] = parsed["gender"]
    if client.get("accepted_bedrooms"):
        merged["accepted_bedrooms"] = client["accepted_bedrooms"]

    # "thêm <khu>" is additive.  Keep each old ward/district as one area,
    # then store the complete choice set in the shared matching format.
    addition = re.search(r"\bthêm\b", text or "", re.IGNORECASE)
    parsed_areas = list(parsed.get("accepted_areas") or [])
    if parsed.get("district"):
        parsed_areas.append(parsed["district"])
    if parsed.get("ward"):
        parsed_areas.append(parsed["ward"])
    if addition and parsed_areas:
        old_areas = list(client.get("accepted_areas") or [])
        if not old_areas:
            old_areas = [value for value in (client.get("district"), client.get("ward"))
                         if value]
        merged["district"] = None
        merged["ward"] = None
        merged["accepted_areas"] = list(dict.fromkeys(old_areas + parsed_areas))
        for key in ("district", "ward", "accepted_areas"):
            parsed.pop(key, None)
    for key in tuple(merged):
        if key in parsed:
            merged[key] = parsed[key]
    if "district" in parsed or "ward" in parsed:
        merged["district"] = parsed.get("district")
        merged["ward"] = parsed.get("ward")
        merged["accepted_areas"] = []
    if "accepted_areas" in parsed:
        merged["district"] = None
        merged["ward"] = None
        merged["accepted_areas"] = parsed["accepted_areas"]
    if "move_in_date" in parsed:
        merged["move_in_date"] = parsed["move_in_date"]
    for key in ("want_amenities", "want_views"):
        merged[key] = list(dict.fromkeys(list(client.get(key) or []) + list(parsed.get(key) or [])))
    merged["want_lease_type"] = parsed.get("want_lease_type") or client.get("want_lease_type")
    for key in ("needs_foreigner_ok", "needs_ev"):
        merged[key] = bool(parsed.get(key) or client.get(key))
    if "accepted_bedrooms" in parsed:
        merged["accepted_bedrooms"] = parsed["accepted_bedrooms"]
    if (listing_parser.studio_negated(text)
            and "bedrooms" not in parsed and "accepted_bedrooms" not in parsed):
        kept = [x for x in (merged.get("accepted_bedrooms") or [])
                if str(x).lower() != "studio"]
        if kept:
            merged["accepted_bedrooms"] = kept
            if len(kept) == 1 and merged.get("bedrooms") in (None, 0):
                value = kept[0]
                merged["bedrooms"] = (clients.bedroom_or_more(value)
                                       if clients.bedroom_or_more(value) is not None else int(value))
        else:
            merged.pop("accepted_bedrooms", None)
            merged["bedrooms"] = None
        if merged.get("property_type") == "studio":
            merged["property_type"] = None
    if (parsed.get("property_type") == "studio" and parsed.get("bedrooms") == 0
            and client.get("bedrooms") not in (None, 0)):
        merged["accepted_bedrooms"] = list(dict.fromkeys(client_bedroom_choices(client) + ["studio"]))
        merged["bedrooms"] = client["bedrooms"]
    elif "bedrooms" in parsed and "accepted_bedrooms" not in parsed:
        value = parsed["bedrooms"]
        merged["accepted_bedrooms"] = [int(value)]
    if parsed.get("accepted_bedrooms") == ["studio"] and client.get("bedrooms") not in (None, 0):
        merged["accepted_bedrooms"] = ["studio", int(client["bedrooms"])]
        merged["bedrooms"] = client["bedrooms"]
    if "max_price" in parsed or "min_price" in parsed:
        merged["budget_approx"] = bool(parsed.get("budget_approx"))
    return merged


def parse_client_extras(text):
    """Extract optional move-in, pets and lease duration from broker text."""
    text = text or ""
    lower = text.lower()
    out = {"move_in": None, "pets": None, "lease_months": None}
    date = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if date:
        out["move_in"] = date.group(1)
    elif re.search(r"\b(?:vào ở|dọn vào|move in)\s*(?:ngay|liền)\b", lower):
        out["move_in"] = "ngay"
    negated = re.search(r"\bkhông\s+(?:nuôi|có)|\bkhông\s+cho\s+nuôi", lower)
    pets = None if negated else re.search(
        r"\b(?:nuôi|có)\s+([^,.\n]*(?:mèo|chó|pet)[^,.\n]*)", lower)
    if pets:
        out["pets"] = pets.group(1).strip()
    lease = re.search(r"\b(?:hợp đồng|hđ|thuê)\s*(\d+)\s*(?:tháng|thang|th)\b", lower)
    if lease:
        out["lease_months"] = int(lease.group(1))
    return out


def duplicate_client_row(client):
    """Build the named duplicate choice shared by bot and web."""
    phone = str(client.get("phone") or "")
    tail = phone[-4:] if phone else "—"
    status = CLIENT_STATUS_LABEL.get(client.get("status"), client.get("status") or "—")
    return f"{client.get('name') or '—'} · …{tail} · {status}"


def find_duplicate_clients(broker_id, phone, name):
    """Find this broker's open clients by normalised phone, else by name."""
    phones = normalize_phone(phone or "")
    needle_phone = phones[0] if phones else ""
    needle_name = (name or "").strip().casefold()
    candidates = []
    for client in clients.list_clients(broker_id, limit=1000):
        if client.get("status") in ("rented", "cancelled"):
            continue
        if needle_phone:
            if needle_phone in normalize_phone(client.get("phone") or ""):
                candidates.append(client)
        elif needle_name and (client.get("name") or "").strip().casefold() == needle_name:
            candidates.append(client)
    return candidates


def match_clients_by_name(broker_id, text):
    """Return the broker's client profiles whose name matches typed text."""
    needle = (text or "").strip().casefold()
    if not needle:
        return []
    return [c for c in clients.list_clients(broker_id, limit=1000)
            if (c.get("name") or "").strip().casefold() == needle]
