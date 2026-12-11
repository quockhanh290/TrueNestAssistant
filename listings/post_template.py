"""Pure REGEN-A post assembler and post-setting validation."""
import datetime as _dt
import hashlib
import inspect
import json

from core import ru_plural
from listings.listing_codes import codes as listing_codes, label as code_label
from geo.listing_address import format_listing_address

DEFAULT_POST_SETTINGS = {
    "location_level": "full",
    "show_deposit": True,
    "show_costs": True,
    "show_terms": True,
    "show_phone": True,
    # V3-API5 (23/11/2026): one default language, a closing signature, hashtags.
    "default_lang": "vi",
    "signature": "",
    "hashtags": False,
    "photo_namebar_style": "kem",
    "photo_namebar_brand": True,
}
# Keys that are part of the post text only when they differ from the default,
# so a post saved before V3-API5 keeps its fingerprint (default_lang never is).
_FINGERPRINT_OPTIONAL = ("signature", "hashtags")
POST_LANGS = ("vi", "en", "ko", "zh", "ru")
SIGNATURE_MAX_CHARS = 200
SIGNATURE_MAX_LINES = 3

# These are the only listing values read by build_post.  Keeping this list in
# the pure template module makes the saved-post fingerprint independent of DB
# columns that are deliberately not shown (photos, unit number, private note).
TEMPLATE_FIELDS = (
    "property_type", "bedrooms", "district", "ward", "ward_written", "street",
    "building_name", "floor_number", "price_vnd", "deposit_months",
    "min_lease_months", "bathrooms", "area_m2", "furnishing", "view",
    "balcony_direction", "amenities", "highlights", "description",
    "management_fee", "electricity_price", "water_price", "available_from",
    "lease_type", "pet_policy", "foreigner_ok", "ev_policy",
    "primary_phone",
)
LOCATION_LEVELS = ("district", "ward", "street", "full")
SWITCH_KEYS = ("show_deposit", "show_costs", "show_terms", "show_phone", "hashtags")

LANG_TABLES = {
    "vi": {"property_type": {"apartment": "căn hộ", "house": "nhà", "villa": "villa", "room": "phòng", "studio": "studio", "commercial": "mặt bằng"}, "furnishing": {"full": "nội thất đầy đủ", "basic": "nội thất cơ bản", "empty": "nội thất trống"}},
    "en": {"property_type": {"apartment": "apartment", "house": "house", "villa": "villa", "room": "room", "studio": "studio", "commercial": "commercial space"}, "furnishing": {"full": "Fully furnished", "basic": "Basic furnishing", "empty": "Unfurnished"}},
    "ko": {"property_type": {"apartment": "아파트", "house": "주택", "villa": "단독 빌라", "room": "방", "studio": "스튜디오", "commercial": "상가"}, "furnishing": {"full": "풀옵션", "basic": "기본옵션", "empty": "옵션없음"}},
    "zh": {"property_type": {"apartment": "公寓", "house": "整栋房屋", "villa": "别墅", "room": "房间", "studio": "单间", "commercial": "商业用房"}, "furnishing": {"full": "全配", "basic": "简配", "empty": "空房"}},
    "ru": {"property_type": {"apartment": "квартира", "house": "дом", "villa": "вилла", "room": "комната", "studio": "студия", "commercial": "коммерческое помещение"}, "furnishing": {"full": "с мебелью", "basic": "частично", "empty": "без мебели"}},
}
# Compatibility aliases are references to the one table, never copies.
PTYPE_VI = LANG_TABLES["vi"]["property_type"]
PTYPE_EN = LANG_TABLES["en"]["property_type"]
PTYPE_KO = LANG_TABLES["ko"]["property_type"]
PTYPE_ZH = LANG_TABLES["zh"]["property_type"]
PTYPE_RU = LANG_TABLES["ru"]["property_type"]
FURN_VI = LANG_TABLES["vi"]["furnishing"]
FURN_EN = LANG_TABLES["en"]["furnishing"]
FURN_KO = LANG_TABLES["ko"]["furnishing"]
FURN_ZH = LANG_TABLES["zh"]["furnishing"]
FURN_RU = LANG_TABLES["ru"]["furnishing"]
FRAME = {
    "vi": {"rent": "Cho thuê", "price": "đ/tháng", "floor": "tầng", "amenities": "Tiện ích", "highlights": "Nổi bật", "costs": "Chi phí", "terms": "Điều kiện", "inbox": "💬 Inbox để biết thêm", "deposit": "cọc", "minimum": "thuê tối thiểu", "bedrooms": "PN", "bathrooms": "WC", "balcony": "ban công hướng", "management": "quản lý", "electricity": "điện", "water": "nước", "available": "vào ở từ"},
    "en": {"rent": "", "price": " VND/month", "floor": "floor", "amenities": "Amenities", "highlights": "Highlights", "costs": "Costs", "terms": "Terms", "inbox": "💬 Message for details", "deposit": "-month deposit", "minimum": "minimum", "bedrooms": "BR", "bathrooms": "BA", "balcony": "balcony facing", "management": "management", "electricity": "electricity", "water": "water", "available": "available from"},
    "ko": {"rent": "임대", "price": " VND/월", "floor": "층", "amenities": "시설", "highlights": "특징", "costs": "비용", "terms": "조건", "inbox": "💬 문의해주세요", "deposit": "개월 보증금", "minimum": "최소 임대", "bedrooms": "침실", "bathrooms": "욕실", "balcony": "발코니 방향", "management": "관리비", "electricity": "전기", "water": "수도", "available": "입주 가능일", "month": "개월", "monthly": " VND/월", "water_unit": " VND/인/월", "phone_suffix": "전화"},
    "zh": {"rent": "出租", "price": " VND/月", "floor": "楼", "amenities": "设施", "highlights": "亮点", "costs": "费用", "terms": "条件", "inbox": "💬 请留言详询", "deposit": "个月押金", "minimum": "最低租期", "bedrooms": "卧室", "bathrooms": "浴室", "balcony": "阳台朝向", "management": "管理费", "electricity": "电费", "water": "水费", "available": "入住日期", "month": "个月", "monthly": " VND/月", "water_unit": " VND/人/月", "phone_suffix": "电话"},
    "ru": {"rent": "Сдаётся", "price": " VND/мес", "floor": "этаж", "amenities": "Удобства", "highlights": "Особенности", "costs": "Расходы", "terms": "Условия", "inbox": "💬 Пишите для подробностей", "deposit": "-месячный залог", "minimum": "минимальный срок", "bedrooms": "спальня", "bathrooms": "ванная", "balcony": "балкон на", "management": "управление", "electricity": "электричество", "water": "вода", "available": "доступно с", "month": "мес.", "monthly": " VND/мес", "water_unit": " VND/чел./мес.", "phone_suffix": "звонки", "bedroom_forms": ("спальней", "спальнями"), "bedroom_specs_forms": ("спальня", "спальни", "спален"), "bathroom_forms": ("ванная", "ванные", "ванных")},
}


class FieldError(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def validate_post_settings(values):
    if not isinstance(values, dict) or not values:
        raise FieldError("Cài đặt bài đăng phải là một đối tượng không rỗng.")
    unknown = set(values) - {"location_level", "default_lang", "signature",
                             "photo_namebar_style", "photo_namebar_brand", *SWITCH_KEYS}
    if unknown:
        raise FieldError("Có cài đặt bài đăng không hợp lệ.")
    if "location_level" in values and values["location_level"] not in LOCATION_LEVELS:
        raise FieldError("Mức địa chỉ không hợp lệ.")
    for key in SWITCH_KEYS:
        if key in values and type(values[key]) is not bool:
            raise FieldError("Công tắc bài đăng phải là đúng hoặc sai.")
    if "default_lang" in values and (not isinstance(values["default_lang"], str)
                                     or values["default_lang"] not in POST_LANGS):
        raise FieldError("Ngôn ngữ mặc định không hợp lệ.")
    if "photo_namebar_style" in values and values["photo_namebar_style"] not in ("kem", "trong"):
        raise FieldError("Kiểu thẻ tên trên ảnh không hợp lệ.")
    if "photo_namebar_brand" in values and type(values["photo_namebar_brand"]) is not bool:
        raise FieldError("Cài đặt logo TrueNest phải là đúng hoặc sai.")
    out = dict(values)
    if "signature" in values:
        sig = values["signature"]
        if not isinstance(sig, str):
            raise FieldError("Chữ ký phải là chữ.")
        sig = sig.strip()
        if len(sig) > SIGNATURE_MAX_CHARS or len(sig.splitlines()) > SIGNATURE_MAX_LINES:
            raise FieldError("Chữ ký tối đa 200 ký tự và 3 dòng.")
        out["signature"] = sig
    return out


def template_snapshot(listing_parsed, settings=None):
    """Return the stable input snapshot used by the assembler."""
    parsed = listing_parsed or {}
    merged = dict(DEFAULT_POST_SETTINGS)
    merged.update(settings or {})
    keys = [k for k in DEFAULT_POST_SETTINGS
            if k not in ("default_lang", "photo_namebar_style", "photo_namebar_brand")
            and (k not in _FINGERPRINT_OPTIONAL or merged[k] != DEFAULT_POST_SETTINGS[k])]
    return {"parsed": {key: parsed.get(key) for key in TEMPLATE_FIELDS},
            "settings": {key: merged[key] for key in keys}}


def template_fingerprint(listing_parsed, settings=None):
    payload = json.dumps(template_snapshot(listing_parsed, settings),
                         ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _hashtag_line(p, lang):
    from geo import cities
    from db.post_lang import fold_place_name
    tags = ["#chothue" if lang == "vi" else "#forrent",
            "#" + cities.clean_city(p.get("city"))]
    district = fold_place_name(p.get("district") or "")
    district = "".join(ch for ch in district.lower() if ch.isalnum())
    if district:
        tags.append("#" + district)
    return " ".join(tags)


def _fmt_money(value, lang):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return ""
    return f"{n:,}" if lang == "en" else f"{n:,}".replace(",", ".")


def _months(value):
    if value in (None, ""):
        return ""
    try:
        n = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(n)) if n.is_integer() else str(n)


def _values(value):
    if isinstance(value, list):
        return [str(v) for v in value if v not in (None, "")]
    return [str(value)] if value not in (None, "") else []


def _translated(text, lang, translator):
    if not text:
        return text
    from db.post_lang import (TranslationFailed, detect_language,
                              finish_translation)
    source_lang = detect_language(text)
    if source_lang is None or source_lang == lang or translator is None:
        return text
    try:
        parameters = inspect.signature(translator).parameters.values()
        supports_source = any(
            item.name == "source_lang" or item.kind == inspect.Parameter.VAR_KEYWORD
            for item in parameters)
        result = (translator(text, lang, source_lang=source_lang)
                  if supports_source else translator(text, lang))
    except Exception as exc:
        raise TranslationFailed from exc
    return finish_translation(text, result, lang)


def _ru_count_form(value, forms):
    """Return the Russian noun form for a validated 0..10 count."""
    return ru_plural.ru_form(int(value), forms)


def post_label(field, value, lang):
    """Return the post's label for one coded field at call time."""
    if field == "foreigner_ok" and isinstance(value, bool):
        value = "yes" if value else "no"
    raw = str(value)
    if lang in ("vi", "en"):
        result = LANG_TABLES.get(lang, {}).get(field, {}).get(raw)
        if result is None:
            result = code_label(field, value, lang)
    else:
        result = code_label(field, value, lang)
        if result == value:
            result = code_label(field, value, "en")
    return result.lower() if lang == "vi" and result != raw else result


def build_post(listing_parsed, lang, settings=None, translator=None):
    """Build exactly one post; no DB, Telegram, HTTP or DOM access."""
    p = dict(listing_parsed or {})
    s = dict(DEFAULT_POST_SETTINGS)
    s.update(settings or {})
    vi = lang == "vi"
    frame = FRAME.get(lang, FRAME["vi"])
    def lab(field, value):
        return post_label(field, value, lang)

    ptype = lab("property_type", p.get("property_type")) if p.get("property_type") else ""
    if lang == "en" and ptype:
        ptype = ptype[:1].upper() + ptype[1:]
    br = p.get("bedrooms")
    studio = br == 0 or br == 0.0 or p.get("property_type") == "studio"
    br_vi = "studio" if studio else (f"{int(br)}PN" if br not in (None, "") else "")
    br_en = "" if studio else (f"{int(br)}BR" if br not in (None, "") else "")
    br_local = "" if studio else (f"{int(br)} {frame['bedrooms']}" if br not in (None, "") else "")
    ru_title_br = br_local
    if lang == "ru" and br not in (None, "") and p.get("property_type") not in ("studio", "room", "commercial"):
        br_local = f"{int(br)} {_ru_count_form(br, frame['bedroom_forms'])}"
    elif lang == "ru":
        ru_title_br = ""
    level = s["location_level"]
    district, ward, street, building = (p.get(k) or "" for k in ("district", "ward", "street", "building_name"))
    if not vi:
        from db.post_lang import fold_place_name
        district = fold_place_name(district)
        ward = fold_place_name(ward)
        street = fold_place_name(street, street=True)
        building = fold_place_name(building)
    display = dict(p, district=district, ward=ward, street=street,
                   building_name=building)
    if not vi and display.get("ward_written"):
        display["ward_written"] = fold_place_name(display["ward_written"])
    title_fields = {"district": ("district",),
                    "ward": ("ward", "district"),
                    "street": ("ward", "district"),
                    "full": ("building_name", "ward", "district")}[level]
    address_fields = {"district": ("district",),
                      "ward": ("ward", "district"),
                      "street": ("street", "ward", "district"),
                      "full": ("street", "ward", "district")}[level]
    title_loc = format_listing_address(display, title_fields)
    address = format_listing_address(display, address_fields)
    floor = p.get("floor_number")
    if level == "full" and floor not in (None, "") and (isinstance(floor, (int, float)) and float(floor).is_integer() or (isinstance(floor, str) and floor.isdigit())):
        address += f" · {frame['floor']} {int(floor)}"
    if vi:
        title = " ".join(x for x in ["🏠", frame["rent"], ptype,
                                      "" if studio else br_vi] if x)
    elif lang == "ru":
        title = " ".join(x for x in ["🏠", frame["rent"], ptype] if x)
        if ru_title_br:
            title += " с " + br_local
    else:
        title = " ".join(x for x in ["🏠", br_en if lang == "en" else ("" if studio else br_local),
                                      ptype, "for Rent" if lang == "en" else frame["rent"]] if x)
    if title_loc:
        title += f" — {title_loc}"
    lines = [title]
    price = _fmt_money(p.get("price_vnd"), lang)
    from db import money
    rng = money.shown_range(p) if price else None
    if rng:
        price = f"{_fmt_money(rng[0], lang)}–{_fmt_money(rng[1], lang)}"
    if price:
        unit = frame["price"]
        bits = [f"{price}{unit}"]
        if s["show_deposit"] and p.get("deposit_months") not in (None, ""):
            n = _months(p["deposit_months"])
            bits.append(f"{frame['deposit']} {n} tháng" if vi else f"{n}{frame['deposit']}")
        if s["show_deposit"] and p.get("min_lease_months") not in (None, ""):
            n = _months(p["min_lease_months"])
            bits.append(f"{frame['minimum']} {n} tháng" if vi else f"{frame['minimum']} {n} {frame.get('month', 'months')}")
        if s["show_deposit"] or len(bits) == 1:
            lines.append("💰 " + " · ".join(bits))
    if address:
        lines.append("📍 " + address)
    specs = []
    if br_vi if vi else br_en:
        if lang == "ru" and br not in (None, ""):
            bedroom = f"{int(br)} {_ru_count_form(br, frame['bedroom_specs_forms'])}"
        else:
            bedroom = br_vi if vi else br_local if lang != "en" else br_en
        specs.append("🛏️ " + bedroom)
    if p.get("bathrooms") not in (None, ""):
        bathroom = frame['bathrooms'] if lang not in ('en', 'ru') else ('BA' if lang == 'en' else _ru_count_form(p['bathrooms'], frame['bathroom_forms']))
        specs.append(f"🛁 {int(p['bathrooms'])}{'WC' if vi else (' ' + bathroom if lang not in ('en',) else 'BA')}")
    if p.get("area_m2") not in (None, ""):
        specs.append(f"📐 {p['area_m2']:g}m²")
    furn = lab("furnishing", p.get("furnishing")) if p.get("furnishing") else ""
    if furn:
        specs.append(furn)
    if specs:
        lines.append(" · ".join(specs))
    views = [lab("view", x) for x in _values(p.get("view"))]
    balcony = lab("balcony_direction", p.get("balcony_direction")) if p.get("balcony_direction") else ""
    if views or balcony:
        lines.append("🌅 " + ", ".join(views) + (f" · {frame['balcony']} {balcony}" if balcony else ""))
    amenities = []
    for value in (p.get("amenities") or []):
        if not isinstance(value, str):
            continue
        labelled = lab("amenities", value)
        amenities.append(labelled if value.strip().lower() in listing_codes("amenities")
                         else _translated(value, lang, translator))
    if amenities:
        lines.append(f"✨ {frame['amenities']}: " + ", ".join(amenities))
    highlights = [str(x).strip() for x in _values(p.get("highlights"))]
    if highlights:
        # Highlights are separate structured fields; the translator receives
        # each highlight, never the stored description source.
        lines.append(f"⭐ {frame['highlights']}: " + ", ".join(_translated(x, lang, translator) for x in highlights))
    desc = _translated(str(p.get("description") or "").strip(), lang, translator)
    if desc:
        lines.extend(["", desc, ""])
    costs = []
    if s["show_costs"]:
        if p.get("management_fee") not in (None, ""):
            costs.append(f"{frame['management']} {_fmt_money(p['management_fee'], lang)}{'đ/tháng' if vi else frame.get('monthly', ' VND/month')}")
        if p.get("electricity_price") not in (None, ""):
            costs.append(f"{frame['electricity']} {_fmt_money(p['electricity_price'], lang)}{'đ/kWh' if vi else ' VND/kWh'}")
        if p.get("water_price") not in (None, ""):
            costs.append(f"{frame['water']} {_fmt_money(p['water_price'], lang)}{'đ/người/tháng' if vi else frame.get('water_unit', ' VND/person/month')}")
    if costs:
        lines.append(f"💡 {frame['costs']}: " + " · ".join(costs))
    terms = []
    if s["show_terms"]:
        if p.get("available_from"):
            try: date = _dt.date.fromisoformat(str(p["available_from"]))
            except ValueError: date = None
            if date: terms.append(frame['available'] + " " + date.strftime("%d/%m/%Y"))
        for field in ("lease_type", "pet_policy", "foreigner_ok", "ev_policy"):
            if p.get(field) not in (None, ""):
                terms.append(lab(field, p[field]))
    if terms:
        lines.append(f"📋 {frame['terms']}: " + " · ".join(terms))
    phone = str(p.get("primary_phone") or "")
    shown = f"{phone[:4]} {phone[4:7]} {phone[7:]}" if len(phone) == 10 else phone
    if s["show_phone"] and shown:
        lines.append(f"📞 {shown} (Zalo/{frame.get('phone_suffix', 'Call')})")
    else:
        lines.append(frame["inbox"])
    if s.get("hashtags"):
        lines.append(_hashtag_line(p, lang))
    signature = str(s.get("signature") or "").strip()
    if signature:
        lines.append(signature)
    return "\n".join(lines)
