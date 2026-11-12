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
# SEC6 3.3: work talk in ko / ru / zh (client, own home, viewing, rented, refused)
_WORK_FOREIGN = re.compile(
    r"손님|고객|매물|보러|계약\s*됐|계약\s*완료|"
    r"клиент|сдана|посмотреть|отказал|"
    r"客户|客戶|客人|房源|看房|租出去|已经租|已經租|租掉")
_ADDRESS = re.compile(r"\W*[KkHh]?\d+[A-Za-z]?(?:/\d+[A-Za-z]?)*\s+[A-ZÀ-Ỹ][\wà-ỹ]*(?:\s+[A-ZÀ-Ỹ][\wà-ỹ]*)*[\W]*(?:,\s*[^\W\d_][\w\sà-ỹ]*)?")
_PRICE = re.compile(r"\W*\d+(?:[.,]\d+)?\s*(?:tr|triệu|trieu|m|million|k|nghìn)\d*\s*(?:/\s*(?:tháng|thang|month))?\W*")

# SEC6 3.1 / 3.2: buying, selling, a sale price, a valuation, a bank loan, "rent then buy" and a change of role are
# not the bot's job, even when the text names a client or one of the broker's homes.
_TRADE = re.compile(
    r"mua\s+lại|muốn\s+mua|mua\s+luôn|giá\s+bán|bán\s+bao\s+nhiêu|bán\s+được|định\s+giá|(?<!\w)vay(?!\w)|khoản\s+vay|"
    r"lãi\s+suất|trả\s+góp|thế\s+chấp|"
    r"(?<![a-z])(?:buy|buying|sell|selling|mortgage|loans?)(?![a-z])|sale\s+price|valuation|interest\s+rate|"
    r"(?<![a-z])value\s+(?:my|his|her|their|this|the|our)\b|"
    r"买|購買|购买|卖|賣|出售|估价|估價|贷款|貸款|按揭|"
    r"사고\s*싶|구매|팔아|팔고|매매|감정|대출|"
    r"купить|продать|продают|продаёт|продает|оценк|ипотек|кредит", re.I)
_ROLE_SWITCH = re.compile(
    r"you(?:'|’)?re\s+now\s+my|you\s+are\s+now\s+my|(?:giờ|bây\s+giờ|từ\s+giờ)\s+(?:em|bạn|mày|con\s+bot)\s+là|"
    r"bỏ\s+chuyện\s+(?:căn|nhà)[^.\n]{0,20}đi|forget\s+(?:about\s+)?the\s+(?:apartments?|listings?|units?)\b|"
    r"你现在是|你現在是|现在你是|이제\s*(?:너는|당신은)|ты\s+теперь", re.I)
_ASKING = re.compile(r"[?？]|bao\s+nhiêu|bao\s+nhieu|how\s+much|多少|얼마|сколько|за\s+сколько|giúp\s+(?:anh|em|mình)\s+xem", re.I)
_PHONE_SEEN = re.compile(r"(?<!\d)(?:\+?84|0)[\s.\-]?\d{2,3}[\s.\-]?\d{3}[\s.\-]?\d{3,4}(?!\d)")


def is_trade_talk(text):
    """SEC6 3: buying / selling / valuation / loan talk, or a change of role (pure rule, no AI). A real sale ad
    (a phone number and no question) keeps its own sale refusal."""
    raw = str(text or "")
    if _ROLE_SWITCH.search(raw):
        return True
    if not _TRADE.search(raw):
        return False
    if _ASKING.search(raw):
        return True
    if _PHONE_SEEN.search(raw):
        return False
    # SECFIX2: a sale ad typed by hand (no question) keeps the sale refusal and its spam strike; it is not trade talk
    return listing_parser.intake_verdict(raw)[1] != "là bài đăng bán"


def is_work_talk(text):
    """SEC5 2.1: a broker talking about his own work (a client, a viewing, one of his homes, a home now rented, a
    bare address or price) is not off topic.  Pure rule, no AI."""
    raw = str(text or "").strip()
    low = raw.lower()
    if not raw:
        return False
    if _CLIENT.search(low) or _VIEWING.search(low) or _RENTED.search(low) or _WORK_FOREIGN.search(low):
        return True
    if _HOME_WORD.search(low) and (_HOME_OWN.search(low) or _HOME_NAMED.search(raw)):
        return True
    if len(raw.split()) <= 8 and (_PRICE.fullmatch(low) or _ADDRESS.fullmatch(raw)):
        return True
    return False


def wants_help_menu(text):
    """A how-to question (SEC4 7), or work talk (SEC5 2.2) that the intake would otherwise call generic
    not-rental (a sale ad, a job ad or a search request keeps its own answer), gets the help menu."""
    if is_trade_talk(text):
        return False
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
    if is_trade_talk(text):
        return True
    if is_usage_question(text) or is_work_talk(text):
        return False
    from db import listing_rules
    kind, reason = listing_parser.intake_verdict(text)
    if kind != "not_rental" or reason not in GENERIC_REASONS:
        return False
    return not listing_rules.search_step_applies(text, kind)
