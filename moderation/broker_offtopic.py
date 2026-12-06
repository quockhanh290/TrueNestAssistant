"""SEC3b: what counts as an off-topic text in the BROKER bot, and the fixed redirect sentence (5 languages).

Pure module: no DB, no Telegram, no AI.  Spec: tests/acceptance/sec3b/spec.md section 1.
"""
import re

from intake import parser as listing_parser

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


# SEC-R20 Q1 (Khanh 20/11): an off-topic line typed next to a valid post.  The post is acknowledged first, then the
# line is refused.  Still a redirect (is_redirect); no strike (Q5), the post is real.
REDIRECT_BESIDE = {
    "en": ("I've got this listing 🏠 That last message isn't a rental listing (tax, legal, buying or selling…), "
           "so I can't answer it. I only handle rental listings."),
    "vi": ("Bài căn này em nhận rồi ạ 🏠 Câu vừa rồi không phải tin cho thuê (thuế, pháp lý, mua bán…) "
           "nên em không trả lời được, em chỉ nhận tin cho thuê nhà thôi nhé."),
    "ru": ("Объявление принято 🏠 Последнее сообщение не относится к аренде (налоги, право, купля-продажа…), "
           "поэтому я не могу на него ответить: я работаю только с объявлениями об аренде жилья."),
    "zh": "这条房源我已收到 🏠 刚才那条不是租房信息（税务、法律、买卖等），我无法回答，我只处理租房信息。",
    "ko": ("이 매물 글은 잘 받았어요 🏠 방금 메시지는 임대 매물이 아니라서(세금, 법률, 매매 등) 답변드릴 수 없어요. "
           "저는 임대 매물만 처리해요."),
}


def redirect_beside_text(lang):
    return REDIRECT_BESIDE.get(lang) or REDIRECT_BESIDE["vi"]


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


# SEC7 3.1: a buy/sell verb together with a price word and a question marker is trade talk in ANY word order
# ("chủ bán giá bao nhiêu tỷ", "bán với giá mấy tỷ", "có bán không, giá tầm bao nhiêu?").  "bán kính", "bán đồ ăn",
# "bán hàng", "mua sắm" are other senses of the word.
_BUYSELL_VERB = re.compile(
    r"(?<![^\W\d_])(?:bán|mua|sell|selling|sold|buy|buying)(?![^\W\d_])"
    r"(?!\s+(?:kính|đồ|hàng|sắm|cà\s*phê|thức|ăn|nước|vé|sim|xe\s*máy|đảo|thời|kết|nguyệt|công))", re.I)
_PRICE_WORD = re.compile(
    r"(?<![^\W\d_])(?:tỷ|tỉ|giá|bao\s+nhiêu|price|how\s+much|cost)(?![^\W\d_])", re.I)
_QUESTION_WORD = re.compile(
    r"[?？]|bao\s+nhiêu|(?<![^\W\d_])mấy(?![^\W\d_])|how\s+much", re.I)

# SEC7 2.2 / 2.3: signs that a text offers a home for rent.  A sale word does not turn such a text into trade talk.
_RENT_OFFER = re.compile(
    r"cho\s+thuê|for\s+rent|for\s+lease|to\s+let\b|出租|招租|임대|월세|сдаётся|сдается|сдам|в\s+аренду"
    r"|\d\s*(?:tr|triệu|trieu|million|mil|m|k|nghìn|đ|vnd|usd|\$|₫)?\s*/\s*(?:tháng|thang|th\b|month|mo\b)"
    r"|rental\s+price|per\s+month|monthly|mỗi\s+tháng", re.I)
_BEDROOMS = re.compile(r"(?<![\d.,/])\d\s*[- ]?\s*(?:pn\b|br\b|bed(?:room)?s?\b|phòng\s+ngủ)", re.I)
_PRICE_QUESTION = re.compile(
    r"bao\s+nhiêu|mấy\s+(?:tỷ|tỉ|chục|trăm)|how\s+much|多少|얼마|сколько", re.I)


def has_rental_sign(text):
    """A rent price (per month), a "cho thuê / for rent" phrase, or a bedroom count (SEC7 2.2)."""
    raw = str(text or "")
    return bool(_RENT_OFFER.search(raw) or _BEDROOMS.search(raw))


def _generic_trade(raw):
    return bool(_BUYSELL_VERB.search(raw) and _PRICE_WORD.search(raw) and _QUESTION_WORD.search(raw))


def is_trade_talk(text):
    """SEC6 3: buying / selling / valuation / loan talk, or a change of role (pure rule, no AI). A real sale ad
    (a phone number and no question) keeps its own sale refusal.  SEC7: a rental offer that mentions a buy-back or a
    buyer ("thuê đủ 3 năm được quyền mua lại") is a rental unless it asks a price question."""
    raw = str(text or "")
    if _ROLE_SWITCH.search(raw):
        return True
    generic = _generic_trade(raw)
    if not (_TRADE.search(raw) or generic):
        return False
    if _RENT_OFFER.search(raw) and not _PRICE_QUESTION.search(raw):
        return False
    if generic or _ASKING.search(raw):
        return True
    if _PHONE_SEEN.search(raw):
        return False
    # SECFIX2: a sale ad typed by hand (no question) keeps the sale refusal and its spam strike; it is not trade talk
    return listing_parser.intake_verdict(raw)[1] != listing_parser.SALE_REASON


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


def _fold(text):
    """Lower case, Vietnamese marks removed (đ -> d): "hôm nay có lịch xem" and "hom nay co lich xem" read alike."""
    import unicodedata
    low = str(text or "").lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", low) if unicodedata.category(c) != "Mn")


# ASKVIEWINGS (06/12): "hôm nay có lịch xem nào không" is the broker asking for HIS viewing schedule.  Measured on
# 6a2808a5: the accented forms got the help menu (is_work_talk via _VIEWING -> wants_help_menu), the unaccented forms
# the off-topic redirect (plus an off-topic event).  Rules on the folded text, no AI.
_SCHED_ASK = re.compile(
    r"(?<![a-z])(?:lich\s+xem|lich\s+hen|hen\s+xem|lich(?=\s*(?:$|[?.!]|gi\b|nao\b|khong\b|ko\b|k\b|chua\b|"
    r"hom\s+nay|ngay\s+mai|mai\b|nay\b|tuan\b|sang\b|chieu\b|toi\b)))"
    r"|\bviewings?\b(?=.*\b(?:today|tomorrow|this\s+week)\b)|\b(?:today|tomorrow|this\s+week)(?:'s)?\s+viewings?\b")
_SCHED_WHEN = re.compile(
    r"(?<![a-z])(?:hom\s+nay|ngay\s+mai|mai|tuan|nay|sang|chieu|toi|sap\s+toi|today|tomorrow|week)(?![a-z])")
_SCHED_Q = re.compile(r"[?？]|(?<![a-z])(?:khong|ko|k|gi|nao|chua|any|what|which)(?![a-z])")
# Not a question about the schedule: making / changing a viewing, a how-to, one named home
_SCHED_NOT = re.compile(
    r"(?<![a-z])(?:dat|tao|them|huy|doi|book|cancel|reschedule|add)\s+(?:lai\s+)?(?:lich|viewing)"
    r"|lam\s+sao|lam\s+the\s+nao|(?<![a-z])cach(?![a-z])|(?<![a-z])o\s+dau(?![a-z])|\bhow\b")


def asks_viewing_schedule(text):
    """The broker asks which viewings he has (today / tomorrow / this week / at all): answered with his viewing list
    (the /viewings answer), never the help menu or the off-topic redirect.  Pure rule, no AI."""
    raw = str(text or "")
    if not raw.strip() or len(raw) > 160 or "\n" in raw.strip():
        return False
    folded = _fold(raw)
    if not _SCHED_ASK.search(folded) or _SCHED_NOT.search(folded) or _HOME_WORD.search(raw.lower()):
        return False
    if is_usage_question(text) or is_trade_talk(text) or has_rental_sign(raw):
        return False
    return bool(_SCHED_WHEN.search(folded) or _SCHED_Q.search(folded))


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


_LEGAL_WORD = (r"(?:tạm\s+trú|công\s+chứng|khai\s+báo\s+lưu\s+trú|thị\s+thực|thuế|\btax(?:es|ation|ed)?\b|\blegal(?:ly)?\b"
               r"|\bnotari[sz]\w*|\bresidence\s+(?:permit|registration)|pháp\s+lý|luật\s+sư|\bvisa\b|work\s+permit"
               r"|giấy\s+phép|thủ\s+tục|\blawyer|налог\w*|нотариа\w*|юридическ\w*|юрист\w*|виз[аыуе]\b"
               r"|регистраци\w*\s+(?:по\s+месту|проживани\w*)|разрешени\w*\s+на\s+(?:работу|проживани\w*)"
               r"|税|纳税|報稅|报税|法律|公证|公證|签证|簽證|居住登记|居留|手续|手續|律师|律師"
               r"|세금|세무|납세|법률|법적|공증|비자|거주\s*신고|변호사)")
_LEGAL_Q = (r"(?:\?|bao\s+nhiêu|thế\s+nào|như\s+nào|ra\s+sao|làm\s+sao|tính\s+sao|(?<![^\W\d_])sao(?![^\W\d_])|ở\s+đâu"
            r"|(?:có|cần)\s+(?:\S+\s+){0,5}(?:không|ko)(?![^\W\d_])|gồm\s+những"
            r"|(?<![^\W\d_])(?:ko|không)\s+(?:a|e|ạ|anh|em|nhỉ|vậy)(?![^\W\d_])"
            r"|\bhow\b|\bwhat\b|\bwhere\b|\bdo\s+i\b|？|какой|какая|какие|как\b|сколько|нужно\s+ли|где\b|надо\s+ли"
            r"|吗|嗎|多少|怎么|怎麼|如何|什么|什麼|需要|까요|나요|어떻게|얼마|어디|해야)")
# SEC7 6e + Khanh 12/11: legal / tax matters tied to a question (either order, close together) are not the bot's job
_LEGAL = re.compile(_LEGAL_WORD + r"[^\n]{0,70}?" + _LEGAL_Q + "|" + _LEGAL_Q + r"[^\n]{0,70}?" + _LEGAL_WORD, re.I)
_ASKS = re.compile(
    r"[?？]|bao\s+nhiêu|thế\s+nào|như\s+nào|ở\s+đâu|\bwhat\b|\bhow\b|\bwhich\b|\bwhy\b"
    r"|có\s+(?:\S+\s+){0,4}không|gồm\s+những", re.I)


def _LISTING_SHAPE(raw):
    """A rental offer that merely mentions tax/fees (no question about it): several lines or a contact line."""
    return raw.count("\n") >= 2 or bool(_PHONE_SEEN.search(raw)) or len(raw) > 400


def is_offtopic(text, *, forwarded=False, has_photos=False):
    if forwarded or has_photos:
        return False
    if is_trade_talk(text):
        return True
    raw = str(text or "")
    rental = has_rental_sign(raw)
    # SEC7 6e: a legal-procedure question (temporary residence, notarising a contract) is not the bot's job
    if _LEGAL.search(raw) and not _LISTING_SHAPE(raw) and not is_post_with_question(raw):
        return True
    if is_usage_question(text):
        return False
    if is_work_talk(text):
        low = raw.lower()
        if _CLIENT.search(low) or _VIEWING.search(low) or _RENTED.search(low) or _WORK_FOREIGN.search(low):
            return False
        # work talk only through "one of his homes": a question with no rental sign that the intake calls a post
        # is still not a post
        if rental or not _ASKS.search(raw) or listing_parser.intake_verdict(text)[0] != "listing":
            return False
    from db import listing_rules
    kind, reason = listing_parser.intake_verdict(text)
    if kind == "listing":
        # SEC7 2.2: the intake calls a question "listing" on two weak words; with no sign of a rental offer, a
        # question is not a post
        return bool(not rental and _ASKS.search(raw))
    if kind != "not_rental" or reason not in GENERIC_REASONS:
        return False
    return not listing_rules.search_step_applies(text, kind)


def is_sure_offtopic_beside_photos(text):
    """SECFIX15b M5 (Khanh 15/11): beside photos that wait for their text, only a text the rules are SURE is off
    topic stays out of the post. Short corrections and chit-chat still join (INTAKE2 matrix): here off topic also
    needs a question, trade talk or a legal matter, and no number or rental sign (a number may correct a price)."""
    raw = str(text or "")
    if not raw.strip() or has_rental_sign(raw) or re.search(r"\d", raw):
        return False
    if not (is_trade_talk(raw) or _LEGAL.search(raw) or _ASKS.search(raw)):
        return False
    return is_offtopic(raw)


# ---- SEC-R20: a line typed next to a valid post (basket, waiting photos, summary card, kept draft) -----------------
# One classifier for every door of bot.on_text.  "offtopic" = the rules are sure; "post" = the rules are sure it is
# about the home; "unsure" = only then one cheap AI pass may decide (ai/offtopic_ai.py, inside the broker's AI cap).
_BESIDE_QUESTION = re.compile(
    r"[?？]|bao\s+nhiêu|ở\s+đâu|thế\s+nào|như\s+nào|tính\s+sao|(?<![^\W\d_])sao(?![^\W\d_])"
    r"|(?:có|cần)\s+(?:\S+\s+){0,5}(?:không|ko)(?![^\W\d_])|(?<![^\W\d_])(?:ko|không)\s+(?:a|e|ạ|anh|em|nhỉ)(?![^\W\d_])"
    r"|\bhow\b|\bwhat\b|\bwhere\b|\bwhich\b|\bwhy\b|多少|怎么|怎麼|如何|얼마|어디|어떻게|сколько|где\b|как\b", re.I)
_SELL_BUY_TALK = re.compile(
    r"muốn\s+(?:bán|mua)|(?<![^\W\d_])bán\s+(?:căn|nhà|đất)|rao\s+bán|đăng\s+bán|mua\s+(?:căn|nhà|đất)|"
    r"(?<![^\W\d_])vay(?![^\W\d_])|lãi\s+suất|thế\s+chấp|\bmortgage|\bloans?\b|\bto\s+sell\b|\bto\s+buy\b|"
    r"出售|买房|买|卖|매매|사고\s*싶|팔|продать|купить", re.I)
# Words that make a line information about the home (so a chit-chat pattern inside it is not chit-chat)
_HOME_LINE = re.compile(
    r"(?<![^\W\d_])(?:căn|phòng|ngủ|wc|toilet|tầng|view|ban\s+công|nội\s+thất|nt|giá|cọc|hợp\s+đồng|hđ|phí|điện|"
    r"nước|wifi|internet|thú\s+cưng|nuôi|pet|mèo|chó|chủ|máy\s+lạnh|điều\s+hòa|điều\s+hoà|bếp|giường|tủ|"
    r"thang\s+máy|gần|cách|diện\s+tích|hẻm|kiệt|studio|full|dọn|thuê|hoá\s+đơn|hóa\s+đơn|bao|gồm|"
    r"apartment|house|room|rent|deposit|furnished|floor|balcony|pool|gym)(?![^\W\d_])|m2|m²", re.I)
_CHITCHAT = re.compile(
    r"(?:trưa|sáng|chiều|tối|hôm)\s+nay\s+(?:ăn|đi\s+(?:ăn|nhậu|uống|chơi)|uống|nhậu)|"
    r"(?<![^\W\d_])ăn\s+(?:bún|phở|cơm|mì|bánh|lẩu|gì|trưa|tối|sáng|nhậu|chè|hải\s+sản)|"
    r"(?:đi\s+)?(?:nhậu|uống\s+(?:cà\s*phê|cafe|trà|bia))\s+(?:ko|không|nhé|nha|nào)|"
    r"(?:trời|đn|đà\s+nẵng|thời\s+tiết)\s+(?:đang\s+)?(?:mưa|nắng|nóng|lạnh|bão)|mưa\s+(?:quá|to|lớn|ngập|tầm\s+tã)|"
    r"(?:ngập|lụt)\s+hết\s+rồi|(?:hôm\s+nay|nay)\s+(?:mưa|nắng)|"
    r"chúc\s+(?:ngủ\s+ngon|buổi|mừng)|good\s+(?:morning|night|evening)|"
    r"what(?:'|’)?s\s+for\s+(?:lunch|dinner)|how(?:'|’)?s\s+the\s+weather", re.I)


def _is_sure_question(sentence):
    """A tax / legal / buy-sell QUESTION: the part the broker must never get joined to a post."""
    raw = str(sentence or "")
    if _LEGAL.search(raw):
        return True
    return bool(_BESIDE_QUESTION.search(raw) and (_SELL_BUY_TALK.search(raw) or is_trade_talk(raw)))


def classify_beside_post(text):
    """'offtopic' | 'post' | 'unsure' for one hand-typed line next to a valid post (pure rules, no AI)."""
    raw = str(text or "").strip()
    if not raw:
        return "post"
    if _is_sure_question(raw):
        return "offtopic"
    if re.search(r"\d", raw) or has_rental_sign(raw) or _HOME_LINE.search(raw):
        return "post"
    if _CHITCHAT.search(raw):
        return "offtopic"
    return "unsure"


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?？])\s+|\n+")


def split_post_and_questions(text):
    """(post part, [off-topic question sentences]) of ONE message that holds a post and a tax / legal / buy-sell
    question (H7-3-22).  Only sentences the rules are sure about are split off."""
    sentences = [x for x in _SENTENCE_SPLIT.split(str(text or "")) if x and x.strip()]
    asked = [x.strip() for x in sentences if _is_sure_question(x)]
    rest = " ".join(x.strip() for x in sentences if not _is_sure_question(x))
    return rest, asked


def is_post_with_question(text):
    """One message = a post (a rental sign in the part that is not a question) + an off-topic question."""
    rest, asked = split_post_and_questions(text)
    return bool(asked and rest and has_rental_sign(rest) and len(rest) >= 12)


def drop_offtopic_questions(text):
    """The post without its off-topic question sentences (H7-3-22), line structure kept.  Only when the message is a
    post + a question (is_post_with_question); any other text is returned unchanged."""
    raw = str(text or "")
    if not is_post_with_question(raw):
        return raw
    out = []
    for line in raw.split("\n"):
        kept = [x for x in re.split(r"(?<=[.!?？])\s+", line) if not _is_sure_question(x)]
        out.append(" ".join(kept))
    return "\n".join(out)


def is_home_statement(text):
    """SEC-R20 3.3: a statement (no question, no number) that talks about the home or its terms: "Giá đã gồm thuế,
    chủ xuất hoá đơn đỏ được", "Chủ hỗ trợ đăng ký tạm trú cho khách".  Typed next to a post it joins the post; it
    is never an off-topic line and never a "is this a correction?" question."""
    raw = str(text or "").strip()
    return bool(raw and not re.search(r"\d", raw) and not _BESIDE_QUESTION.search(raw) and not _is_sure_question(raw)
                and _HOME_LINE.search(raw))
