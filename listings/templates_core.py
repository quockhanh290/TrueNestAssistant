"""Shared message-template rules for the bot and mini app."""
import re

from geo import cities
import db
from db.money import format_vnd
from db.post_lang import fold_place_name
from db.send_rules import send_language
from core.utils import fmt_price


_BUILTIN_SOURCE = {
    "chao": {
        "label": "👋 Chào khách mới", "title": "Chào khách mới",
        "content": ("Chào {client_name}! Em là {broker_name}, môi giới nhà cho thuê ở @@CITY_VI@@. "
                    "{client_name} đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực "
                    "và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé."),
        "content_en": ("Hi {client_name}! I'm {broker_name}, a rental agent in @@CITY_EN@@. "
                       "What kind of place are you looking for? Could you tell me the number of "
                       "bedrooms, the area and your approximate budget so I can shortlist "
                       "suitable apartments?"),
    },
    "baogia": {
        "label": "💰 Báo giá", "title": "Báo giá",
        "content": ("Dạ căn {bedrooms} ở {district} giá {price}/tháng ạ. "
                    "{client_name} muốn đi xem lúc nào để em hẹn chủ nhà ạ?"),
        "content_en": ("The {bedrooms} {property} in {district} is {price}/month. "
                       "When would you like to view it, {client_name}? I'll arrange it with the "
                       "landlord."),
    },
    "hen": {
        "label": "📅 Hẹn xem nhà", "title": "Hẹn xem nhà",
        "content": ("Dạ em dẫn {client_name} đi xem căn ở {district} vào {time} ngày {date} được không ạ? "
                    "Nếu giờ này chưa tiện, {client_name} cho em xin giờ khác nhé."),
        "content_en": ("Could I show you the {property} in {district} at {time} on {date}, "
                       "{client_name}? If that time isn't convenient, please let me know another "
                       "time."),
    },
    "thuongluong": {
        "label": "🤝 Thương lượng", "title": "Thương lượng",
        "content": ("Dạ giá chủ nhà đang đưa ra là {price}/tháng ạ. Em sẽ trao đổi lại với chủ để "
                    "xin mức tốt hơn cho {client_name}, có kết quả em báo ngay nhé."),
        "content_en": ("The landlord's current price is {price}/month. I'll talk to the landlord "
                       "to try for a better rate for you, {client_name}, and let you know as soon "
                       "as I hear back."),
    },
    "sauxem": {
        "label": "🔎 Hỏi sau khi xem", "title": "Hỏi sau khi xem",
        "content": ("Dạ {client_name} thấy căn {bedrooms} ở {district} hôm trước thế nào ạ? "
                    "Nếu chưa ưng điểm nào, {client_name} nói em biết để em tìm căn sát hơn nhé."),
        "content_en": ("How did you find the {bedrooms} {property} in {district} you viewed the "
                       "other day, {client_name}? If anything wasn't quite right, let me know and "
                       "I'll look for something closer to what you want."),
    },
    "chot": {
        "label": "🔐 Chốt / giữ chỗ", "title": "Chốt / giữ chỗ",
        "content": ("Dạ để giữ căn {bedrooms} ở {district} giá {price}/tháng, {client_name} đặt cọc "
                    "[tiền cọc] và cho em xin ngày dọn vào dự kiến ạ. Hôm ký hợp đồng {client_name} "
                    "mang theo CCCD/hộ chiếu giúp em nhé."),
        "content_en": ("To hold the {bedrooms} {property} in {district} at {price}/month, please "
                       "pay a deposit of [deposit amount] and tell me your expected move-in date, "
                       "{client_name}. On the day we sign the contract, please bring your "
                       "passport."),
    },
    "dathue": {
        "label": "🏠 Căn đã có người thuê", "title": "Căn đã có người thuê",
        "content": ("Dạ căn {bedrooms} ở {district} vừa có người thuê rồi ạ, em xin lỗi {client_name}. "
                    "Em đang có vài căn tương tự, em gửi {client_name} xem thử nhé?"),
        "content_en": ("I'm sorry {client_name}, the {bedrooms} {property} in {district} has just "
                       "been rented. I have a few similar ones - shall I send them over for you "
                       "to look at?"),
    },
    "imlang": {
        "label": "🔔 Nhắn lại khách im lặng", "title": "Nhắn lại khách im lặng",
        "content": ("Dạ em chào {client_name}, {client_name} còn đang tìm căn không ạ? Nếu nhu cầu "
                    "có thay đổi (khu vực, ngân sách, ngày dọn vào), {client_name} nhắn em để em lọc "
                    "lại căn mới nhé."),
        "content_en": ("Hi {client_name}, are you still looking for a place? If your needs have "
                       "changed (area, budget, move-in date), message me and I'll find you new "
                       "options."),
    },
}


def builtin_templates(city=cities.DEFAULT_CITY):
    """The built-in templates with the city's name (vi / en) filled in."""
    info = cities.city_info(city)
    out = {}
    for key, tpl in _BUILTIN_SOURCE.items():
        out[key] = dict(tpl)
        out[key]["content"] = tpl["content"].replace("@@CITY_VI@@", info["name_vi"])
        out[key]["content_en"] = tpl["content_en"].replace("@@CITY_EN@@", info["name_en"])
    return out


BUILTINS = builtin_templates()

_KNOWN = frozenset(("broker_name", "client_name", "bedrooms", "district",
                    "price", "time", "date"))
_PLACEHOLDER_RE = re.compile(r"\{([^{}]+)\}")
_RENDER_RE = re.compile(
    r"\{(broker_name|client_name|bedrooms|property|district|price|time|date)\}")


def find(broker_id, key, lang="vi"):
    """Return a broker-visible template, or None."""
    builtin = BUILTINS.get(key)
    if builtin:
        actual_lang = "en" if lang == "en" else "vi"
        return {"key": key, "name": builtin["label"], "title": builtin["title"],
                "content": builtin["content_en" if actual_lang == "en" else "content"],
                "builtin": True, "updated_at": None, "lang": actual_lang,
                "langs": ["vi", "en"]}
    try:
        template = db.get_template(key, broker_id=broker_id)
    except TypeError:  # narrow compatibility with legacy test doubles
        template = db.get_template(key)
        if template and template.get("broker_id") != broker_id:
            template = None
    if not template:
        return None
    return {"key": template.get("id", key), "name": template["name"], "title": template["name"],
            "content": template["content"], "builtin": False,
            "updated_at": template.get("updated_at"), "lang": "vi", "langs": ["vi"]}


def resolve_context(broker_id, client_id=None, listing_id=None):
    """Resolve only usable records owned by the broker.

    An invalid explicit listing deliberately falls back to the client's last
    usable viewed listing, so bot and mini app make the same choice.
    """
    client = db.get_client(client_id) if client_id else None
    if client and client.get("broker_id") != broker_id:
        client = None

    def usable(ident):
        listing = db.get_listing(ident) if ident else None
        if (listing and listing.get("broker_id") == broker_id
                and listing.get("status") != "deleted"):
            return listing
        return None

    listing = usable(listing_id)
    if listing:
        return client, listing, "provided"
    if client:
        for ident in reversed(client.get("viewed_listings") or []):
            listing = usable(ident)
            if listing:
                return client, listing, "last_viewed"
        # BWFIX2 E (28/11): a home only sent (not yet viewed) still fills [số phòng] [khu vực].
        sent = [s for s in client.get("sent_listings") or [] if isinstance(s, dict)]
        for item in sorted(sent, key=lambda s: -float(s.get("sent_at") or 0)):
            listing = usable(item.get("id"))
            if listing:
                return client, listing, "last_sent"
    return client, None, None


def _english_price(value):
    from db.money import english_price
    return english_price(value)


def _english_listing_values(parsed):
    bedrooms = parsed.get("bedrooms")
    property_type = parsed.get("property_type")
    if bedrooms == 0 or property_type == "studio":
        return "", "studio"
    if property_type == "room":
        return "", "room"
    property_name = property_type if property_type in {"apartment", "house", "villa"} else "place"
    bedroom_text = f"{int(bedrooms)}-bedroom" if bedrooms is not None else "[bedrooms]"
    return bedroom_text, property_name


def render(content, broker, client=None, listing=None, lang="vi"):
    """Fill known placeholders in one regex pass; output remains raw text."""
    parsed = (listing or {}).get("parsed") or {}
    bedrooms = parsed.get("bedrooms")
    broker_name = (broker or {}).get("display_name") or (broker or {}).get("username") or ""
    if lang == "en":
        bedroom_text, property_name = _english_listing_values(parsed)
        client_name = (client or {}).get("name") or ""
        values = {
            "broker_name": broker_name,
            "client_name": client_name,
            "time": "[time]", "date": "[date]",
            "bedrooms": bedroom_text,
            "property": property_name,
            "district": fold_place_name(parsed.get("district")) or "[area]",
            "price": _english_price(parsed.get("price_vnd")),
        }
        source = str(content or "")
        if not broker_name:
            source = source.replace("I'm {broker_name}, ", "I'm ")
        if not client_name:
            source = source.replace(" {client_name}!", "!")
            source = source.replace(", {client_name}?", "?")
            source = source.replace(", {client_name},", ",")
            source = source.replace(", {client_name}.", ".")
            source = source.replace(" {client_name},", ",")
        text = _RENDER_RE.sub(lambda match: str(values[match.group(1)]), source)
        return re.sub(r"\s+([,.?!])", r"\1", re.sub(r" {2,}", " ", text))
    values = {
        "broker_name": broker_name,
        "client_name": (client or {}).get("name") or __import__("db.send_message", fromlist=["client_pronoun"]).client_pronoun(client),
        "time": "[giờ]", "date": "[ngày]",
        "bedrooms": "studio" if bedrooms == 0.0 else (f"{int(bedrooms)}PN" if bedrooms else "[số phòng]"),
        "property": "",
        "district": parsed.get("district") or "[khu vực]",
        "price": fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else "[giá]",
    }
    source = str(content or "")
    if not broker_name:
        source = source.replace("Em là {broker_name}, ", "Em là ")
    text = _RENDER_RE.sub(lambda match: str(values[match.group(1)]), source)
    # The default Vietnamese pronoun begins a new sentence in the built-ins.
    return re.sub(r"(?<=[.!?]\s)(anh|chị|anh/chị)\b", lambda m: m.group(1).capitalize(), text)


def default_lang(client):
    """The one default-language rule for bot, API and fill(): en/ko/zh/ru -> en, else vi."""
    return "en" if send_language(client) in ("en", "ko", "zh", "ru") else "vi"


def fill(broker_id, key, client_id=None, listing_id=None, lang=None):
    """Resolve context, language and rendering once for bot and HTTP callers."""
    client, listing, _ = resolve_context(broker_id, client_id, listing_id)
    requested = lang if lang in ("vi", "en") else None
    if requested is None:
        requested = default_lang(client)
    template = find(broker_id, key, requested)
    if not template:
        return None
    broker = db.get_broker(broker_id) or {}
    filled = render(template["content"], broker, client, listing, lang=template["lang"])
    return {"template": template, "lang": template["lang"], "langs": template["langs"],
            "filled": filled, "blanks": blanks(filled)}


def blanks(text):
    return re.findall(r"\[[^\]]+\]", str(text or ""))


def unknown_placeholders(content):
    return [match.group(0) for match in _PLACEHOLDER_RE.finditer(str(content or ""))
            if match.group(1) not in _KNOWN]


def validate(name, content, existing_count):
    errors = []
    if not str(name or "").strip():
        errors.append(("name", "Không được để trống."))
    elif len(str(name)) > 60:
        errors.append(("name", "Tối đa 60 ký tự."))
    if not str(content or "").strip():
        errors.append(("content", "Không được để trống."))
    elif len(str(content)) > 2000:
        errors.append(("content", "Tối đa 2.000 ký tự."))
    unknown = unknown_placeholders(content)
    if unknown:
        errors.append(("content", "Chỗ trống không hợp lệ: " + ", ".join(unknown)))
    if existing_count >= 50:
        errors.append(("templates", "Tối đa 50 mẫu riêng."))
    return errors
