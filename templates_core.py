"""Shared message-template rules for the bot and mini app."""
import re

import db
from utils import fmt_price


BUILTINS = {
    "chao": {
        "label": "👋 Chào khách mới", "title": "Chào khách mới",
        "content": ("Chào {client_name}! Em là {broker_name}, môi giới nhà cho thuê ở Đà Nẵng. "
                    "{client_name} đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực "
                    "và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé."),
    },
    "baogia": {
        "label": "💰 Báo giá", "title": "Báo giá",
        "content": ("Dạ căn {bedrooms} ở {district} giá {price}/tháng ạ. "
                    "{client_name} muốn đi xem lúc nào để em hẹn chủ nhà ạ?"),
    },
    "hen": {
        "label": "📅 Hẹn xem nhà", "title": "Hẹn xem nhà",
        "content": ("Dạ em dẫn {client_name} đi xem căn ở {district} vào {time} ngày {date} được không ạ? "
                    "Nếu giờ này chưa tiện, {client_name} cho em xin giờ khác nhé."),
    },
    "thuongluong": {
        "label": "🤝 Thương lượng", "title": "Thương lượng",
        "content": ("Dạ giá chủ nhà đang đưa ra là {price}/tháng ạ. Em sẽ trao đổi lại với chủ để "
                    "xin mức tốt hơn cho {client_name}, có kết quả em báo ngay nhé."),
    },
    "sauxem": {
        "label": "🔎 Hỏi sau khi xem", "title": "Hỏi sau khi xem",
        "content": ("Dạ {client_name} thấy căn {bedrooms} ở {district} hôm trước thế nào ạ? "
                    "Nếu chưa ưng điểm nào, {client_name} nói em biết để em tìm căn sát hơn nhé."),
    },
    "chot": {
        "label": "🔐 Chốt / giữ chỗ", "title": "Chốt / giữ chỗ",
        "content": ("Dạ để giữ căn {bedrooms} ở {district} giá {price}/tháng, {client_name} đặt cọc "
                    "[tiền cọc] và cho em xin ngày dọn vào dự kiến ạ. Hôm ký hợp đồng {client_name} "
                    "mang theo CCCD/hộ chiếu giúp em nhé."),
    },
    "dathue": {
        "label": "🏠 Căn đã có người thuê", "title": "Căn đã có người thuê",
        "content": ("Dạ căn {bedrooms} ở {district} vừa có người thuê rồi ạ, em xin lỗi {client_name}. "
                    "Em đang có vài căn tương tự, em gửi {client_name} xem thử nhé?"),
    },
    "imlang": {
        "label": "🔔 Nhắn lại khách im lặng", "title": "Nhắn lại khách im lặng",
        "content": ("Dạ em chào {client_name}, {client_name} còn đang tìm căn không ạ? Nếu nhu cầu "
                    "có thay đổi (khu vực, ngân sách, ngày dọn vào), {client_name} nhắn em để em lọc "
                    "lại căn mới nhé."),
    },
}

_KNOWN = frozenset(("broker_name", "client_name", "bedrooms", "district",
                    "price", "time", "date"))
_PLACEHOLDER_RE = re.compile(r"\{([^{}]+)\}")
_RENDER_RE = re.compile(r"\{(broker_name|client_name|bedrooms|district|price|time|date)\}")


def find(broker_id, key):
    """Return a broker-visible template, or None."""
    builtin = BUILTINS.get(key)
    if builtin:
        return {"key": key, "name": builtin["label"], "title": builtin["title"],
                "content": builtin["content"], "builtin": True, "updated_at": None}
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
            "updated_at": template.get("updated_at")}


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
    return client, None, None


def render(content, broker, client=None, listing=None):
    """Fill known placeholders in one regex pass; output remains raw text."""
    parsed = (listing or {}).get("parsed") or {}
    bedrooms = parsed.get("bedrooms")
    broker_name = (broker or {}).get("display_name") or (broker or {}).get("username") or ""
    values = {
        "broker_name": broker_name,
        "client_name": (client or {}).get("name") or __import__("db.send_message", fromlist=["client_pronoun"]).client_pronoun(client),
        "time": "[giờ]", "date": "[ngày]",
        "bedrooms": "studio" if bedrooms == 0.0 else (f"{int(bedrooms)}PN" if bedrooms else "[số phòng]"),
        "district": parsed.get("district") or "[khu vực]",
        "price": fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else "[giá]",
    }
    source = str(content or "")
    if not broker_name:
        source = source.replace("Em là {broker_name}, ", "Em là ")
    text = _RENDER_RE.sub(lambda match: str(values[match.group(1)]), source)
    # The default Vietnamese pronoun begins a new sentence in the built-ins.
    return re.sub(r"(?<=[.!?]\s)(anh|chị|anh/chị)\b", lambda m: m.group(1).capitalize(), text)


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
