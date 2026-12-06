"""Pure client-message and share-link rules shared by bot and web."""
from urllib.parse import urlparse
import re

from listings import post_template
from core import ru_plural

LANGS = ("vi", "en", "ko", "zh", "ru")
VI_MAIN_LABEL = "🔗 Xem ảnh và chi tiết:"
VI_COMPARE_LABEL = "📊 So sánh {n} căn:"
REMINDER_LINE = "Chưa có địa chỉ công khai nên tin này chưa kèm liên kết chia sẻ."

PTYPE_MAP = {
    "vi": {"apartment": "căn hộ", "house": "nhà", "villa": "villa", "room": "phòng", "studio": "studio", "commercial": "mặt bằng"},
    "en": {"apartment": "apartment", "house": "house", "villa": "villa", "room": "room", "studio": "studio", "commercial": "commercial space"},
    "ko": {"apartment": "아파트", "house": "주택", "villa": "단독 빌라", "room": "방", "studio": "스튜디오", "commercial": "상가"},
    "zh": {"apartment": "公寓", "house": "整栋房屋", "villa": "别墅", "room": "房间", "studio": "单间", "commercial": "商业用房"},
    "ru": {"apartment": "квартира", "house": "дом", "villa": "вилла", "room": "комната", "studio": "студия", "commercial": "коммерческое помещение"},
}


def property_type_label(value, lang="vi"):
    """Label for a stored property_type code, in the reader's language.

    Unknown codes fall back to the code itself (never raise) so a new type
    shows up in text instead of breaking the message; a scan test pins that
    every schema type has a label."""
    code = str(value or "").strip()
    table = PTYPE_MAP.get(lang) or PTYPE_MAP["vi"]
    return table.get(code.casefold(), code)
FURN_MAP = {lang: post_template.LANG_TABLES[lang]["furnishing"]
            for lang in LANGS}

TEMPLATE_KEYS = ("greet", "short", "viewing")
LINK_LABELS = {
    "vi": ("🔗 Ảnh và chi tiết: ", "🔗 Xem ảnh và chi tiết: ", "📊 So sánh {count} căn: "),
    "en": ("🔗 Photos and details: ", "🔗 View photos and details: ", "📊 Compare {count} properties: "),
    "ko": ("🔗 사진 및 상세 보기: ", "🔗 사진 및 상세 보기: ", "📊 {count}개 매물 비교: "),
    "zh": ("🔗 查看照片和详情：", "🔗 查看照片和详情：", "📊 比较{count}套房源："),
    "ru": ("🔗 Смотреть фото и детали: ", "🔗 Смотреть фото и детали: ", "📊 Сравнить варианты ({count}): "),
}
TEMPLATES = {
    "greet": {"vi": "Chào {client}! Em có {count} căn phù hợp với nhu cầu của {pronoun} đây ạ:\n\n{listings}\n{link}\n{compare_link}\n{pronoun} ưng căn nào để em sắp xếp đi xem ạ? 😊",
              "en": "Hi {client}! I found {count} {property_word} matching your needs:\n\n{listings}\n{link}\n{compare_link}\nWhich one would you like to view? 😊",
              "ko": "안녕하세요 {client}님! 요청하신 조건에 맞는 매물 {count}개를 찾았습니다:\n\n{listings}\n{link}\n{compare_link}\n어떤 매물을 보시겠어요? 😊",
              "zh": "您好{client}！我找到了{count}套符合您需求的房源：\n\n{listings}\n{link}\n{compare_link}\n您想看哪一套呢？😊",
              "ru": "Здравствуйте, {client}! Нашёл {count} варианта по вашему запросу:\n\n{listings}\n{link}\n{compare_link}\nКакой вариант хотите посмотреть? 😊"},
    "short": {"vi": "Chào {client}, em gửi {pronoun} {count} căn nhé:\n{listings}\n{link}\n{pronoun} xem rồi nhắn em nha!",
              "en": "Hi {client}, I am sending {pronoun} {count} {property_word}:\n{listings}\n{link}\n{pronoun}, message me after you view them!",
              "ko": "{client}님, {pronoun}께 매물 {count}개를 보내요:\n{listings}\n{link}\n{pronoun}, 보신 뒤 연락 주세요!",
              "zh": "{client}，我给{pronoun}发{count}套房源：\n{listings}\n{link}\n{pronoun}，看完请联系我！",
              "ru": "{client}, отправляю {pronoun} {count} варианта:\n{listings}\n{link}\n{pronoun}, напишите после просмотра!"},
    "viewing": {"vi": "Chào {client}! Em gửi lại {pronoun} {count} căn mình đã trao đổi:\n\n{listings}\n{link}\n{compare_link}\n{pronoun} muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
                 "en": "Hi {client}! Here are the {count} {property_word} we discussed:\n\n{listings}\n{link}\n{compare_link}\n{pronoun}, tell me which one and when you would like to view it. 📅",
                 "ko": "{client}님, 이야기한 매물 {count}개를 다시 보내요:\n\n{listings}\n{link}\n{compare_link}\n{pronoun}, 언제 어떤 집을 볼지 알려주세요. 📅",
                 "zh": "{client}，这是我们讨论过的{count}套房源：\n\n{listings}\n{link}\n{compare_link}\n{pronoun}想看哪套、什么时候看请告诉我。📅",
                 "ru": "{client}, вот {count} объекта, которые мы обсуждали:\n\n{listings}\n{link}\n{compare_link}\n{pronoun}, сообщите, что и когда посмотреть. 📅"},
}

# A nameless recipient needs a complete sentence, not a template with an
# empty name slot.  Keep these variants beside the named template table so
# both the bot and web use the same public wording.
NO_NAME_TEMPLATES = {
    "greet": {
        "en": "Hi! I found {count} {property_word} matching your needs:\n\n{listings}\n{link}\n{compare_link}\nWhich one would you like to view? 😊",
        "ko": "안녕하세요! 요청하신 조건에 맞는 매물 {count}개를 찾았습니다:\n\n{listings}\n{link}\n{compare_link}\n어떤 매물을 보시겠어요? 😊",
        "zh": "您好！我找到了{count}套符合您需求的房源：\n\n{listings}\n{link}\n{compare_link}\n您想看哪一套呢？😊",
        "ru": "Здравствуйте! Нашёл {count} варианта по вашему запросу:\n\n{listings}\n{link}\n{compare_link}\nКакой вариант хотите посмотреть? 😊",
    },
    "short": {
        "vi": "Chào {pronoun}! Em gửi {pronoun} {count} căn nhé:\n{listings}\n{link}\n{pronoun} xem rồi nhắn em nha!",
        "en": "Hi! I am sending you {count} {property_word}:\n{listings}\n{link}\nMessage me after you view them!",
        "ko": "안녕하세요! 요청하신 매물 {count}개를 보내요:\n{listings}\n{link}\n보신 뒤 연락 주세요!",
        "zh": "您好！给您发{count}套房源：\n{listings}\n{link}\n看完请联系我！",
        "ru": "Здравствуйте! Отправляю вам {count} варианта:\n{listings}\n{link}\nНапишите после просмотра!",
    },
    "viewing": {
        "vi": "Chào {pronoun}! Em gửi lại {pronoun} {count} căn mình đã trao đổi:\n\n{listings}\n{link}\n{compare_link}\n{pronoun} muốn đi xem căn nào, hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
        "en": "Hi! Here are the {count} {property_word} we discussed:\n\n{listings}\n{link}\n{compare_link}\nTell me which one and when you would like to view it. 📅",
        "ko": "안녕하세요! 이야기한 매물 {count}개를 다시 보내요:\n\n{listings}\n{link}\n{compare_link}\n언제 어떤 집을 볼지 알려주세요. 📅",
        "zh": "您好！这是我们讨论过的{count}套房源：\n\n{listings}\n{link}\n{compare_link}\n想看哪套、什么时候看请告诉我。📅",
        "ru": "Здравствуйте! Вот {count} объекта, которые мы обсуждали:\n\n{listings}\n{link}\n{compare_link}\nСообщите, что и когда посмотреть. 📅",
    },
}
ONE_HOME_CLOSINGS = {
    "greet": {
        "vi": "{pronoun} thấy ưng thì em sắp xếp đi xem nhé ạ? 😊",
        "en": "Would you like to view it? 😊",
        "ko": "이 매물이 마음에 드시면 방문 일정을 잡아 드릴까요? 😊",
        "zh": "您觉得合适的话，我来安排看房好吗？😊",
        "ru": "Хотите посмотреть этот вариант? 😊",
    },
    "short": {
        "en": "{pronoun}, message me after you view it!",
    },
    "viewing": {
        "vi": "{pronoun} muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅",
        "en": "{pronoun}, tell me when you would like to view it. 📅",
        "ko": "언제 이 집을 보고 싶으신지 알려주시면 집주인과 약속을 잡겠습니다. 📅",
        "zh": "您想哪天、什么时间看房，请告诉我，我来和房东预约。📅",
        "ru": "{pronoun}, сообщите, когда вам удобно посмотреть этот вариант. 📅",
    },
}
ONE_HOME_NO_NAME_CLOSINGS = {
    "short": {"en": "Message me after you view it!"},
    "viewing": {
        "en": "Tell me when you would like to view it. 📅",
        "ru": "Сообщите, когда вам удобно посмотреть этот вариант. 📅",
    },
}
_TEMPLATE_SLOT_RE = re.compile(r"\{([^{}]+)\}")
_TEMPLATE_SLOTS = frozenset(("client", "listings", "link", "compare_link", "count", "pronoun", "property_word"))


def client_pronoun(client):
    """Choose the tenant's address, independently of the broker."""
    gender = client.get("gender") if isinstance(client, dict) else None
    return {"male": "anh", "female": "chị"}.get(gender, "anh/chị")


def fill_template(key, lang, client, listings, pronoun, links=None):
    """Fill one approved template in one pass; unknown slots are refused."""
    if key not in TEMPLATE_KEYS:
        raise ValueError("unknown template")
    normalized_lang = normalize_lang(lang)
    raw = TEMPLATES[key].get(normalized_lang, TEMPLATES[key]["vi"])
    name = (client or {}).get("name") or ""
    if not name:
        raw = NO_NAME_TEMPLATES.get(key, {}).get(normalized_lang, raw)
    if len(listings) == 1:
        closing = ONE_HOME_CLOSINGS.get(key, {}).get(normalized_lang)
        if not name:
            closing = ONE_HOME_NO_NAME_CLOSINGS.get(key, {}).get(normalized_lang, closing)
        if closing:
            raw = raw.rsplit("\n", 1)[0] + "\n" + closing
    if normalized_lang == "ru":
        raw = raw.replace("варианта", _ru_variant(len(listings)))
        raw = raw.replace("объекта, которые", _ru_object_clause(len(listings)))
    unknown = [m.group(0) for m in _TEMPLATE_SLOT_RE.finditer(raw)
               if m.group(1) not in _TEMPLATE_SLOTS]
    if unknown:
        raise ValueError("unknown placeholders: " + ", ".join(unknown))
    links = links or {}
    brief = "\n".join(f"{i}. {_listing_brief(item, normalize_lang(lang))}"
                       for i, item in enumerate(listings, 1))
    if key == "short":
        brief = "\n".join(line for line in brief.splitlines()
                            if re.match(r"^\d+\. ", line))
        brief = re.sub(r"^(\d+\. )🏠 ", r"\1", brief, flags=re.M)
    url = links.get("url", "")
    compare_url = links.get("compare_url", "")
    link_label, compare_label = link_labels(key, lang, len(listings))
    tenant_word = client_pronoun(client)
    values = {"client": (name or (tenant_word if normalize_lang(lang) == "vi" else "")),
              "listings": brief, "link": (link_label.rstrip() + "\n" + url) if url else "",
              "compare_link": (compare_label.rstrip() + "\n" + compare_url) if compare_url else "",
              "count": len(listings),
              "property_word": "property" if len(listings) == 1 else "properties",
              "pronoun": (tenant_word if normalize_lang(lang) == "vi" else (name or ""))}
    matches = list(_TEMPLATE_SLOT_RE.finditer(raw))
    pronoun_slots = [m for m in matches if m.group(1) == "pronoun"]
    last_pronoun = pronoun_slots[-1].span() if pronoun_slots else None
    def render(m):
        value = values[m.group(1)]
        if m.span() == last_pronoun:
            value = str(value)[:1].upper() + str(value)[1:]
        return str(value)
    rendered = _TEMPLATE_SLOT_RE.sub(render, raw).replace("\n\n\n", "\n\n")
    if name:
        # SENDLINK's named-message layout, including indented listing details,
        # is an established public contract.
        return rendered.strip()
    rendered = re.sub(r"(?m)^[ \t]+", "", rendered)
    rendered = re.sub(r"[ \t]{2,}", " ", rendered)
    rendered = re.sub(r"\s+([,.!?])", r"\1", rendered)
    return rendered.strip()


def normalize_lang(lang):
    return lang if lang in LANGS else "vi"


def link_labels(template, lang, count):
    """Return the same localized link labels used by fill_template."""
    lang = normalize_lang(lang)
    labels = LINK_LABELS.get(lang, LINK_LABELS["vi"])
    main = labels[0 if template == "short" else 1]
    compare = labels[2].format(count=count)
    if lang == "en" and count == 1:
        compare = compare.replace("properties", "property")
    return main, compare


def link_room(template, lang, count, base_url=None, token_chars=32):
    """Characters reserved in editable text for the final share lines."""
    if not base_url:
        return 0
    root = base_url.rstrip("/") + "/s/" + ("x" * token_chars)
    main_label, compare_label = link_labels(template, lang, count)
    room = 2 + len(main_label.rstrip()) + len(root)
    if count >= 2 and template != "short":
        room += 2 + len(compare_label.rstrip()) + len(root + "#so-sanh")
    return room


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
    if lang == "vi":
        from .money import format_vnd
        return (format_vnd(v) + "/tháng") if format_vnd(v) else "?"
    if not v:
        return "?"
    if lang == "en":
        from .money import english_price
        return english_price(v) + "/month"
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
    bld, street, district = p.get("building_name"), p.get("street"), p.get("district")
    if lang != "vi":
        # Post-language rule (30/10): fold place names, drop the "Duong" prefix.
        from .post_lang import fold_place_name
        bld = fold_place_name(bld)
        street = fold_place_name(street, street=True)
        district = fold_place_name(district)
    addr_bits = [b for b in (bld, street, district) if b]
    price_s = _fmt_price_lang(p.get("price_vnd"), lang)
    if lang == "vi":
        lines = [f"🏠 {br_s} {', '.join(addr_bits)}, {price_s}".strip(" ,")]
        det = []
        if p.get("area_m2"):
            det.append(f"📐 {p['area_m2']:g}m²")
        furn = p.get("furnishing")
        if furn:
            det.append(post_template.post_label("furnishing", furn, lang))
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
        det.append(post_template.post_label("furnishing", furn, lang))
    if det:
        lines.append("   " + ", ".join(det))
    hls = p.get("highlights") or []
    if hls:
        from core.highlight_i18n import translate_highlight
        stored = {}
        if l.get("id"):
            from .translations import stored_highlight_map
            stored = stored_highlight_map(l["id"], lang)
        lines.append("   ✨ " + ", ".join(translate_highlight(h, lang, stored) for h in hls[:3]))
    return "\n".join(lines)


def _ru_variant(n):
    return ru_plural.ru_form(n, ("вариант", "варианта", "вариантов"))


def _ru_object_clause(n):
    """"объект, который" / "объекта, которые" / "объектов, которые" for a count n."""
    return ru_plural.ru_form(n, ("объект, который", "объекта, которые", "объектов, которые"))


def build_client_message(c, listings, pn, lang="vi", *, base_url=None, token=None,
                         template="greet", text=None):
    """Build the f01dfb2 client message and append share lines when available."""
    lang = normalize_lang(lang)
    if text is not None:
        links = share_links(base_url, token, len(listings))
        typed_placeholder = "{link}" in str(text) or "{compare_link}" in str(text)
        edited = str(text)
        for placeholder, url in (("link", links.get("main", "")),
                                 ("compare_link", links.get("compare_url", ""))):
            pattern = re.compile(r"(?m)^(?P<before>[^\r\n]*?)\{" + placeholder
                                 + r"\}(?P<after>[^\r\n]*)$")
            def replace_placeholder(match, replacement=url):
                if not replacement:
                    return match.group("before") + match.group("after")
                parts = []
                before = match.group("before").rstrip()
                after = match.group("after").lstrip()
                if before:
                    parts.append(before)
                parts.append(replacement)
                if after:
                    parts.append(after)
                return "\n".join(parts)
            edited = pattern.sub(replace_placeholder, edited)
        main_label, compare_label = link_labels(template, lang, len(listings))
        bare = {main_label.strip(), compare_label.strip()}
        lines = [line for line in edited.splitlines() if line.strip() not in bare]
        edited = "\n".join(lines).strip()
        additions = []
        if not typed_placeholder and links.get("main") and links["main"] not in edited:
            additions.extend((main_label.rstrip(), links["main"]))
        if (not typed_placeholder and template != "short" and len(listings) >= 2
                and links.get("compare_url")
                and links["compare_url"] not in edited):
            additions.extend((compare_label.rstrip(), links["compare_url"]))
        if additions:
            lines = edited.splitlines()
            nonempty = [i for i, line in enumerate(lines) if line.strip()]
            at = nonempty[-1] if len(nonempty) > 1 else len(lines)
            while at > 0 and not lines[at - 1].strip():
                del lines[at - 1]
                at -= 1
            lines[at:at] = additions
            edited = "\n".join(lines).strip()
        if len(edited) > 1000:
            lines = edited.splitlines()
            protected = tuple(value for value in
                              (links.get("main"), links.get("compare_url")) if value)
            overflow = len(edited) - 1000
            candidates = sorted(
                (i for i, line in enumerate(lines)
                 if not any(url in line for url in protected)),
                key=lambda i: len(lines[i]), reverse=True)
            for i in candidates:
                if overflow <= 0:
                    break
                cut = min(overflow, len(lines[i]))
                lines[i] = lines[i][:-cut] if cut else lines[i]
                overflow -= cut
            edited = "\n".join(lines)
        return edited
    if template in TEMPLATE_KEYS:
        raw_links = share_links(base_url, token, len(listings)) if base_url and token else {}
        links = {"url": raw_links.get("main", ""),
                 "compare_url": raw_links.get("compare_url", "")}
        return fill_template(template, lang, c, listings, pn, links)
    return fill_template("greet", lang, c, listings, pn,
                         {"url": share_links(base_url, token, len(listings)).get("main", "") if base_url and token else "",
                          "compare_url": share_links(base_url, token, len(listings)).get("compare_url", "") if base_url and token else ""})
