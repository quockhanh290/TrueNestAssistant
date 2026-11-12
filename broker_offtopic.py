"""SEC3b: what counts as an off-topic text in the BROKER bot, and the fixed redirect sentence (5 languages).

Pure module: no DB, no Telegram, no AI.  Spec: tests/acceptance/sec3b/spec.md section 1.
"""
import re

import parser as listing_parser

GENERIC_REASONS = ("quá ngắn", "chưa đủ dấu hiệu bất động sản")

REDIRECT = {
    "en": ("I only handle rental listings 🏠 Send me a listing (text or photos), "
           "or tap “☰ Trang chính” below to see what I can do."),
    "vi": ("Em chỉ nhận tin cho thuê nhà 🏠 Gửi bài cho thuê (chữ hoặc ảnh) cho em, "
           "hoặc bấm ☰ Trang chính bên dưới để xem các việc em làm được nhé."),
    "ru": ("Я работаю только с объявлениями об аренде жилья 🏠 Отправьте мне объявление (текстом или фото) "
           "или нажмите «☰ Trang chính» ниже, чтобы увидеть, что я умею."),
    "zh": "我只处理租房信息 🏠 请发给我租房帖子（文字或照片），或点击下方的「☰ Trang chính」，看看我能做什么。",
    "ko": ("저는 임대 매물만 처리해요 🏠 매물 글(텍스트 또는 사진)을 보내 주시거나, "
           "아래 ‘☰ Trang chính’ 버튼을 눌러 제가 할 수 있는 일을 확인해 보세요."),
}


def redirect_text(lang):
    return REDIRECT.get(lang) or REDIRECT["vi"]


_HOW = re.compile(r"làm sao|làm thế nào|cách|như nào|thế nào|ở đâu|\bhow (?:do|can|to|should)\b|\bwhere (?:do|can)\b")
_BOT_THING = re.compile(
    r"căn|bài đăng|ảnh|giá|khách|gửi|đã thuê|\blisting|\bphotos?\b|\bprice|\brenter|\bpost\b|\brented\b|\bbot\b|\bapartment")


def is_usage_question(text):
    """SEC4 7: a how-to marker plus a word for something the bot does -> a question about using the bot."""
    low = str(text or "").lower()
    return bool(_HOW.search(low) and _BOT_THING.search(low))


_CLIENT = re.compile(r"khách(?!\s+sạn)|\b(?:clients?|renters?|tenants?|customers?)\b")
_VIEWING = re.compile(r"hẹn xem|lịch xem|xem lại căn|\bviewings?\b|\bshortlist|\bbooked\b")
_HOME_WORD = re.compile(r"(?<![^\W\d_])(?:căn|units?|listings?|apartments?)(?![^\W\d_])")
_HOME_OWN = re.compile(r"(?<![\w])\d\s*(?:pn|br)\b|\bstudio\b|của mình|\bmy\b")
_HOME_NAMED = re.compile(r"(?i:(?<![^\W\d_])(?:căn|unit|listing|apartment))\s+(?:(?:\d\s*pn|studio|hộ)\s+)?[A-ZÀ-Ỹ]")
_RENTED = re.compile(r"cho thuê rồi|đã (?:cho )?thuê|chốt rồi|đã chốt|\brented\b")
_ADDRESS = re.compile(r"\W*[KkHh]?\d+[A-Za-z]?(?:/\d+[A-Za-z]?)*\s+[A-ZÀ-Ỹ][\wà-ỹ]*(?:\s+[A-ZÀ-Ỹ][\wà-ỹ]*)*[\W]*(?:,\s*[^\W\d_][\w\sà-ỹ]*)?")
_PRICE = re.compile(r"\W*\d+(?:[.,]\d+)?\s*(?:tr|triệu|trieu|m|million|k|nghìn)\d*\s*(?:/\s*(?:tháng|thang|month))?\W*")


def is_work_talk(text):
    """SEC5 2.1: a broker talking about his own work (a client, a viewing, one of his homes, a home now rented, a
    bare address or price) is not off topic.  Pure rule, no AI."""
    raw = str(text or "").strip()
    low = raw.lower()
    if not raw:
        return False
    if _CLIENT.search(low) or _VIEWING.search(low) or _RENTED.search(low):
        return True
    if _HOME_WORD.search(low) and (_HOME_OWN.search(low) or _HOME_NAMED.search(raw)):
        return True
    if len(raw.split()) <= 8 and (_PRICE.fullmatch(low) or _ADDRESS.fullmatch(raw)):
        return True
    return False


def wants_help_menu(text):
    """A how-to question (SEC4 7), or work talk (SEC5 2.2) that the intake would otherwise call generic
    not-rental (a sale ad, a job ad or a search request keeps its own answer), gets the help menu."""
    if is_usage_question(text):
        return True
    if not is_work_talk(text):
        return False
    from db import listing_rules
    kind, reason = listing_parser.intake_verdict(text)
    if kind != "not_rental" or reason not in GENERIC_REASONS:
        return False
    return not listing_rules.search_step_applies(text, kind)


def is_offtopic(text, *, forwarded=False, has_photos=False):
    if forwarded or has_photos:
        return False
    if is_usage_question(text) or is_work_talk(text):
        return False
    from db import listing_rules
    kind, reason = listing_parser.intake_verdict(text)
    if kind != "not_rental" or reason not in GENERIC_REASONS:
        return False
    return not listing_rules.search_step_applies(text, kind)
