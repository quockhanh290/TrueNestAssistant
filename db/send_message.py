"""Pure client-message and share-link rules shared by bot and web."""
from urllib.parse import urlparse

LANGS = ("vi", "en", "ko", "zh", "ru")
VI_MAIN_LABEL = "🔗 Xem ảnh và chi tiết:"
VI_COMPARE_LABEL = "📊 So sánh {n} căn:"
REMINDER_LINE = "Chưa có địa chỉ công khai nên tin này chưa kèm liên kết chia sẻ."

PTYPE_MAP = {
    "vi": {"apartment": "căn hộ", "house": "nhà", "villa": "villa", "room": "phòng", "studio": "studio"},
    "en": {"apartment": "apartment", "house": "house", "villa": "villa", "room": "room", "studio": "studio"},
    "ko": {"apartment": "아파트", "house": "주택", "villa": "단독 빌라", "room": "방", "studio": "스튜디오"},
    "zh": {"apartment": "公寓", "house": "整栋房屋", "villa": "别墅", "room": "房间", "studio": "单间"},
    "ru": {"apartment": "квартира", "house": "дом", "villa": "вилла", "room": "комната", "studio": "студия"},
}
FURN_MAP = {
    "vi": {"full": "Full", "basic": "Cơ bản", "empty": "Trống"},
    "en": {"full": "Fully furnished", "basic": "Basic furnishing", "empty": "Unfurnished"},
    "ko": {"full": "풀옵션", "basic": "기본옵션", "empty": "옵션없음"},
    "zh": {"full": "全配", "basic": "简配", "empty": "空房"},
    "ru": {"full": "с мебелью", "basic": "частично", "empty": "без мебели"},
}


def normalize_lang(lang):
    return lang if lang in LANGS else "vi"


def share_links(base, token, count):
    if not base or not token:
        return {}
    root = base.rstrip("/") + "/s/" + token
    out = {"url": root, "main": root}
    if count >= 2:
        out["compare_url"] = root + "#so-sanh"
    return out


def public_base_url(config_module):
    raw = (getattr(config_module, "WEBAPP_URL", "") or "").strip().rstrip("/")
    if not raw:
        return None
    try:
        parsed = urlparse(raw)
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    if parsed.hostname.lower() in ("localhost", "127.0.0.1"):
        return None
    return raw


def _fmt_price_lang(v, lang):
    """Price formatted for the client message language."""
    if not v:
        return "?"
    if lang == "vi":
        if v >= 1_000_000:
            return f"{v / 1_000_000:g}tr/tháng"
        return f"{int(v):,}".replace(",", ".") + "/tháng"
    if lang == "en":
        return f"{v / 1_000_000:g}M ₫/month"
    if lang == "ko":
        return f"월 {v / 10_000:.0f}만 VND"
    if lang == "zh":
        return f"{v / 10_000:.0f}万₫/月"
    if lang == "ru":
        return f"{v / 1_000_000:g} млн ₫/мес"
    return _fmt_price_lang(v, "vi")


def _br_label(br, lang):
    """Bedroom label per language: 2PN / 2BR / 2房 / 2-комн. / Studio."""
    if br == 0.0:
        return {"vi": "Studio", "en": "Studio", "ko": "스튜디오", "zh": "单间", "ru": "студия"}.get(lang, "Studio")
    if br:
        n = int(br)
        return {"vi": f"{n}PN", "en": f"{n}BR", "ko": f"{n}BR", "zh": f"{n}房", "ru": f"{n}-комн."}.get(lang, f"{n}PN")
    return ""


def _listing_brief(l, lang="vi"):
    """One listing as a numbered message block for the client."""
    p = l.get("parsed") or {}
    br_s = _br_label(p.get("bedrooms"), lang)
    addr_bits = [b for b in (p.get("building_name"), p.get("street"), p.get("district")) if b]
    price_s = _fmt_price_lang(p.get("price_vnd"), lang)
    if lang == "vi":
        lines = [f"🏠 {br_s} {', '.join(addr_bits)}, {price_s}".strip(" ,")]
        det = []
        if p.get("area_m2"):
            det.append(f"📐 {p['area_m2']:g}m²")
        furn = p.get("furnishing")
        if furn:
            det.append({"full": "full nội thất", "basic": "nội thất cơ bản", "empty": "nhà trống"}.get(furn, furn))
        if det:
            lines.append("   " + ", ".join(det))
        hls = p.get("highlights") or []
        if hls:
            lines.append("   ✨ " + ", ".join(hls[:3]))
        return "\n".join(lines)
    br = p.get("bedrooms")
    ptype = ""
    if br != 0.0:
        ptype = PTYPE_MAP.get(lang, {}).get(p.get("property_type") or "", p.get("property_type") or "")
    addr = ", ".join(addr_bits)
    head = f"🏠 {br_s} {ptype}".strip()
    if addr:
        head += f" — {addr}" if lang in ("en", "ru") else f", {addr}"
    lines = [f"{head}: {price_s}".strip(" ,:")]
    det = []
    if p.get("area_m2"):
        det.append(f"📐 {p['area_m2']:g}m²")
    furn = p.get("furnishing")
    if furn:
        det.append(FURN_MAP.get(lang, {}).get(furn, furn))
    if det:
        lines.append("   " + ", ".join(det))
    hls = p.get("highlights") or []
    if hls:
        lines.append("   ✨ " + ", ".join(hls[:3]))
    return "\n".join(lines)


def _ru_variant(n):
    if n % 10 == 1 and n % 100 != 11:
        return "вариант"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "варианта"
    return "вариантов"


def build_client_message(c, listings, pn, lang="vi", *, base_url=None, token=None):
    """Build the f01dfb2 client message and append share lines when available."""
    lang = normalize_lang(lang)
    c = c or {}
    n = len(listings)
    if lang == "vi":
        cname = c.get("name") or "anh/chị"
        tenant_pronoun = pn if pn in {"anh", "chị"} else "anh/chị"
        lines = [f"Chào {cname}! Em có {n} căn hợp với nhu cầu của {tenant_pronoun} đây ạ:\n"]
        for i, l in enumerate(listings, 1):
            lines.append(f"{i}. {_listing_brief(l, lang)}\n")
        closing = "Anh/chị ưng căn nào để em sắp xếp đi xem ạ? 😊"
        lines.append(closing)
    else:
        cname = c.get("name") or ""
        briefs = "\n".join(f"{i}. {_listing_brief(l, lang)}\n" for i, l in enumerate(listings, 1))
        if lang == "en":
            head = (f"Hi {cname}! I found {n} {'property' if n == 1 else 'properties'} matching your needs:\n" if cname else f"Hi! I found {n} {'property' if n == 1 else 'properties'} matching your needs:\n")
            closing = "Which one would you like to view? 😊"
        elif lang == "ko":
            head = (f"안녕하세요 {cname}님! 요청하신 조건에 맞는 매물 {n}개를 찾았습니다:\n" if cname else f"안녕하세요! 요청하신 조건에 맞는 매물 {n}개를 찾았습니다:\n")
            closing = "어떤 매물을 보시겠어요? 😊"
        elif lang == "zh":
            head = (f"您好{cname}！我找到了{n}套符合您需求的房源：\n" if cname else f"您好！我找到了{n}套符合您需求的房源：\n")
            closing = "您想看哪一套呢？😊"
        else:
            head = (f"Здравствуйте, {cname}! Нашёл {n} {_ru_variant(n)} по вашему запросу:\n" if cname else f"Здравствуйте! Нашёл {n} {_ru_variant(n)} по вашему запросу:\n")
            closing = "Какой вариант хотите посмотреть? 😊"
        lines = [head, briefs, closing]
    if base_url and token:
        links = share_links(base_url, token, n)
        labels = {"vi": (VI_MAIN_LABEL, VI_COMPARE_LABEL), "en": ("🔗 View photos and details:", "📊 Compare {n} properties:"), "ko": ("🔗 사진 및 상세 보기:", "📊 {n}개 매물 비교:"), "zh": ("🔗 查看照片和详情：", "📊 比较{n}套房源："), "ru": ("🔗 Смотреть фото и детали:", "📊 Сравнить варианты ({n}):")}[lang]
        lines.insert(-1, f"{labels[0]} {links['main']}")
        if n >= 2:
            lines.insert(-1, f"{labels[1].format(n=n)} {links['compare_url']}")
    return "\n".join(lines)
