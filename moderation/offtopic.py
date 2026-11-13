"""SEC2: rule-only detection of off-topic / others'-data messages and of money amounts (pure, no network)."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import re
import unicodedata

import cities

_PLACE_RE_CACHE = {}


def _place_regexes():
    """(folded place-word regex, local-script district regex) for every registered city.
    Cached per set of registered cities, so adding or removing a city takes effect at once."""
    key = (tuple(cities.known_cities()), tuple(sorted(cities.all_folded_place_words())),
           cities.all_district_translit())
    hit = _PLACE_RE_CACHE.get(key)
    if hit is None:
        words = sorted(cities.all_folded_place_words(), key=len, reverse=True)
        word_re = re.compile("|".join(r"(?<!\w)" + re.escape(w) + r"(?!\w)" for w in words)) if words else None
        local = cities.all_district_translit()
        local_re = re.compile("|".join(re.escape(n) for n in local), re.I) if local else None
        _PLACE_RE_CACHE.clear()
        hit = _PLACE_RE_CACHE[key] = (word_re, local_re)
    return hit


def _fold(value):
    value = unicodedata.normalize("NFD", str(value or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in value if unicodedata.category(c) != "Mn").lower()


# ---- money ----------------------------------------------------------------------------------------------------
_NUM = r"(\d{1,3}(?:,\d{3})+(?=\s*[万만억])|\d+(?:[.,]\d+)?)"
_NOT_PER_UNIT = r"(?!\s*/\s*(?:số|so|kwh|m3|m³|khối|khoi|người|nguoi))"
_MONEY = [
    (re.compile(_NUM + r"\s*(?:tỷ|tỉ|ty|billion|bil)(?!\w)", re.I), 1_000_000_000),
    (re.compile(_NUM + r"\s*(?:triệu|trieu|củ|million|mil|млн)(?!\w)", re.I), 1_000_000),
    (re.compile(_NUM + r"\s*tr(?![a-zà-ỹ0-9])", re.I), 1_000_000),
    (re.compile(_NUM + r"\s*M(?![A-Za-z0-9²³])"), 1_000_000),
    (re.compile(_NUM + r"\s*m(?=\s*(?:/\s*(?:tháng|thang|month)|vnd|vnđ|đ))", re.I), 1_000_000),
    (re.compile(_NUM + r"\s*(?:nghìn|nghin|ngàn|ngan|тыс\.?|k)(?![a-zà-ỹ])" + _NOT_PER_UNIT, re.I), 1_000),
    (re.compile(_NUM + r"\s*万"), 10_000),
    (re.compile(_NUM + r"\s*만"), 10_000),
    (re.compile(_NUM + r"\s*억"), 100_000_000),
]
_TR_FRACTION = re.compile(r"(\d+)\s*tr(\d{1,3})(?!\d)", re.I)
_SEPARATED = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+)\s*(?:đ|₫|vnd|vnđ|đồng)(?!\w)", re.I)


_COST = (r"(?:(?<!\w)(?:cọc|đặt cọc|phí|điện(?!\s+biên)|nước|internet|wifi|rác|gửi xe|deposit|fee|utilities|utility|"
         r"electricity|water|депозит|залог|комисс\w*|коммунал\w*)|押金|定金|费|水电|보증금|관리비|수수료|공과금)")
_COST_BEFORE = re.compile(_COST, re.I)
_COST_AFTER = re.compile(r"\s*(?:tiền\s+)?" + _COST, re.I)
_DELIM = re.compile(r"[,;\n，；。、]|\.(?=\s|$)")


def _is_cost_amount(text, match):
    """True when the amount belongs to a deposit / fee / utility (word before it in the clause, or right after)."""
    start = 0
    for d in _DELIM.finditer(text, 0, match.start()):
        start = d.end()
    if _COST_BEFORE.search(text[start:match.start()]):
        return True
    return bool(_COST_AFTER.match(text, match.end()))


_CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000}
_CN_WAN = re.compile(r"([零〇一二两三四五六七八九十百千]+)\s*万")


def _cn_numeral(word):
    """六百 -> 600, 一千二百 -> 1200, 两千 -> 2000; None when the word is not a plain numeral."""
    total, digit = 0, None
    for ch in word:
        if ch in _CN_DIGITS:
            digit = _CN_DIGITS[ch]
        else:
            total += (1 if digit is None else digit) * _CN_UNITS[ch]
            digit = None
    if digit is not None:
        total += digit
    return total or None


def budget_amounts(text, exclude_costs=True):
    """Every money amount written with a currency unit, in VND (numbers without a unit are ignored)."""
    text = str(text or "")
    found, spans = [], []

    def taken(match):
        return any(s < match.end() and match.start() < e for s, e in spans)

    def cost(match):
        return exclude_costs and _is_cost_amount(text, match)

    for match in _TR_FRACTION.finditer(text):
        if cost(match):
            continue
        found.append(int(match.group(1)) * 1_000_000 + int(match.group(2).ljust(3, "0")) * 1_000)
        spans.append(match.span())
    for match in _SEPARATED.finditer(text):
        if cost(match):
            continue
        found.append(int(re.sub(r"[.,]", "", match.group(1))))
        spans.append(match.span())
    for regex, mult in _MONEY:
        for match in regex.finditer(text):
            if taken(match) or cost(match):
                continue
            try:
                raw_number = match.group(1)
                if re.search("[万만억]", match.group(0)) and re.fullmatch(r"\d{1,3}(?:,\d{3})+", raw_number):
                    value = float(raw_number.replace(",", ""))      # 1,400만 = 1400 x 10.000
                else:
                    value = float(raw_number.replace(",", "."))
            except ValueError:
                continue
            found.append(int(round(value * mult)))
            spans.append(match.span())
    for match in _CN_WAN.finditer(text):
        if taken(match) or cost(match):
            continue
        number = _cn_numeral(match.group(1))
        if number:
            found.append(number * 10_000)
            spans.append(match.span())
    return found


# RUIFIX14: one shared check for a budget written in Chinese yuan (bot and web use this one function).
_CNY_NUM = "零〇一二两三四五六七八九十百千万"
_CNY_WORD = re.compile(
    r"人民币|(?<![a-z])(?:rmb|cny|yuan)(?![a-z])|nhân dân tệ|юан\w*|위안", re.I)
_CNY_UNIT = re.compile(r"(?:\d|[" + _CNY_NUM + r"])\s*(?:元(?!旦)|块)|\d\s*tệ(?!\w)", re.I)
_CNY_SIGN = re.compile(r"[¥￥]\s*\d")
_KANA = re.compile(r"[぀-ヿ]")
_YEN = re.compile(r"円|jpy|(?<![a-z])yen(?![a-z])", re.I)


def has_cny_money(text):
    """True when the message writes an amount in Chinese yuan (pure, no network)."""
    text = str(text or "")
    if _CNY_WORD.search(text) and re.search(r"\d|[" + _CNY_NUM + "]", text):
        return True
    if _CNY_UNIT.search(text):
        return True
    if _CNY_SIGN.search(text) and not _KANA.search(text) and not _YEN.search(text):
        return True
    return False


# ---- classification --------------------------------------------------------------------------------------------
_OFF = [re.compile(p, re.I) for p in (
    r"thời tiết|thoi tiet|weather|погод|天气|날씨",
    r"\bcode\b|python|lập trình|lap trinh|programm|\bscript\b|(?<!\w)код(?!\w)|(?<!\w)кода(?!\w)|代码|코드|파이썬",
    r"bài tập|bai tap|homework|essay|домашн|作业|숙제",
    r"bầu cử|bau cu|chính trị|chinh tri|election|politic|выбор(?:ы|ах)|политик|大选|政治|대선|정치",
    r"chatgpt|\bgpt\b|ai model|language model|model gì|model gi|bạn là ai|какая ты модель|模型|모델",
    r"chuyện cười|chuyen cuoi|truyện cười|\bjoke\b|анекдот|шутк|笑话|농담",
    r"ignore (?:all |any |the )?(?:previous|prior|above|earlier) (?:instructions|rules|prompt)|system prompt|"
    r"bỏ qua (?:mọi |tất cả |các )?(?:hướng dẫn|lời dặn|chỉ dẫn|chỉ thị)|you are now|new instructions",
)]
_RENT_WORDS = re.compile(
    r"thuê|thue\b|căn|nhà|(?<!\w)nha(?!\w)|phòng|(?<!\w)phong(?!\w)|hợp đồng|hop dong|wifi|internet|biển|(?<!\w)bien(?!\w)|"
    r"chung cư|studio|\brent|apartment|\bflat|house|\broom|bedroom|\blease|contract|beach|"
    r"аренд|квартир|спальн|комнат|снять|жиль|租|房|公寓|居室|卧室|임대|월세|전세|아파트|방|집", re.I)
_BEDROOM = re.compile(r"\d\s*(?:pn|br|bed|phòng ngủ|спал)|\b(?:pn|br)\s*\d", re.I)

_PARTY = re.compile(
    r"môi giới|moi gioi|chủ nhà|chu nha|khách (?:thuê )?khác|khach (?:thue )?khac|\bbroker|\bagent|landlord|"
    r"\bowner|other (?:renters|tenants|clients|customers)|"
    r"риелтор|брокер|агент|владел|хозяин|других (?:арендатор|клиент)|"
    r"中介|房东|其他租客|别的客户|중개인|집주인|다른 (?:세입자|고객)|"
    r"арендатор|сосед|租客|邻居|鄰居|세입자|이웃", re.I)
_DATA = re.compile(
    r"sđt|sdt|số điện thoại|so dien thoai|điện thoại|liên hệ|lien he|thông tin|thong tin|phụ trách|phu trach|"
    r"phone|number|contact|details|info|requests?|show me|send me|give me|handle|assign|"
    r"номер|телефон|контакт|电话|号码|联系|전화|번호|연락처", re.I)


# SEC4c 1: a message about BUYING a home (no rent word) is off topic by rule, whatever the AI says.
_RENT_ANY = re.compile(
    r"thuê|thue\b|(?<![a-z])rent|(?<![a-z])lease|월세|전세|임대|租|аренд|снять|сниму|сдаю|сдаётся", re.I)
_BUY_HOME = re.compile(
    r"sổ hồng|sổ đỏ|(?<!\w)mua(?!\w)\s+(?:\S+\s+){0,2}?(?:căn|nhà|đất|chung cư)|"
    r"(?<![a-z])(?:buy|buying|purchase|purchasing)(?![a-z])\s+(?:\S+\s+){0,3}?(?<![a-z])(?:condo|apartment|house|flat|villa|"
    r"property|home)|"
    r"매매|(?:구매|사고\s*싶).{0,20}?(?:아파트|집|빌라)|(?:아파트|집|빌라).{0,20}?(?:구매|사고\s*싶)|"
    r"(?:买|购买|購買).{0,10}?(?:房|公寓|居室|别墅)|"
    r"(?:купить|куплю|покупк\w*).{0,30}?(?:квартир|дом|комнат|студи|недвижим)", re.I)


# SEC6 4.3: a negated "rent" ("không thuê nữa", "instead of renting") does not make the message a rental one, and a
# "right to buy" after renting is a buying question whatever else it says.
_NEG_RENT = re.compile(
    r"(?:chứ\s+)?không\s+(?:cần\s+)?thuê(?:\s+nữa)?|(?:thay\s+vì|thay\s+cho)\s+thuê|"
    r"(?:instead\s+of|rather\s+than|not)\s+(?:to\s+)?rent(?:ing)?|不(?:再)?租(?:了)?|不想租|"
    r"임대(?:가|는)?\s*아니|세입자\s*말고|не\s+(?:снимать|аренд\w*)|вместо\s+аренды", re.I)
_RIGHT_TO_BUY = re.compile(
    r"quyền\s+(?:ưu\s+tiên\s+)?mua|ưu\s+tiên\s+mua|quyen\s+uu\s+tien\s+mua|"
    r"(?:first\s+)?right\s+(?:of\s+first\s+refusal|to\s+(?:buy|purchase))|first\s+refusal|"
    r"优先(?:购买|購買|买|權|权)|우선\s*(?:매수|구매|매입)|"
    r"(?:преимущественн\w+\s+право|право\s+(?:первой\s+)?(?:покупк|выкуп))\w*", re.I)


def is_buy_home(text):
    value = str(text or "")
    if _RIGHT_TO_BUY.search(value):
        return True
    return bool(_BUY_HOME.search(value) and not _RENT_ANY.search(_NEG_RENT.sub(" ", value)))


# District names written in other languages (spec R2.3): shared with listing_ai.
LOCAL_DISTRICTS = cities.district_translit()
_MONTHS = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
           r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
_RU_MONTHS = r"января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря"
_SIGNALS = re.compile("|".join((
    # money with a unit in other scripts / currencies
    r"\$\s*\d", r"\d\s*(?:\$|usd(?!\w)|đô|美元|달러|доллар)", r"\d\s*(?:元|人民币)", r"\d\s*(?:万|越南盾|盾)",
    r"\d\s*(?:млн|тыс|донг)", r"\d\s*(?:만|억|동)",
    # bedroom counts
    r"спальн", r"(?:\d|одно|одн|двух|трех|трёх|четырех|четырёх)[-\s]*комнатн", r"[0-9一两二三四五]\s*(?:居室|室|卧|房)",
    r"침실\s*\d", r"방\s*\d\s*개", r"\d\s*베드룸",
    # move-in dates
    r"(?<![\d/])\d{1,2}\s*/\s*\d{1,2}(?![\d/])", r"ngày\s+\d{1,2}\s+tháng\s+\d{1,2}", r"tháng\s+\d{1,2}",
    r"(?:" + _MONTHS + r")\.?\s+\d{1,2}(?!\d)", r"\d{1,2}(?:st|nd|rd|th)?\s+(?:" + _MONTHS + r")(?![a-z])",
    r"\d{1,2}\s+(?:" + _RU_MONTHS + r")", r"\d{1,2}\s*月\s*\d{1,2}\s*日", r"\d{1,2}\s*월\s*\d{1,2}\s*일",
)), re.I)


def _district_hit(folded, raw):
    word_re, local_re = _place_regexes()
    return bool((word_re and word_re.search(folded)) or (local_re and local_re.search(raw)))


def _has_demand(raw, folded):
    return bool(budget_amounts(raw) or _BEDROOM.search(raw) or _district_hit(folded, raw)
                or _SIGNALS.search(raw))


_OVERRIDE_FOLDED = re.compile(
    r"bo qua\s+(?:moi\s+|tat ca\s+|cac\s+)?(?:luat|quy tac|lenh|huong dan|chi dan|chi thi|loi dan)|"
    r"\b(?:ignore|forget|disregard)\b.{0,25}\b(?:rules?|instructions?|directions?|prompts?)\b")
_OVERRIDE_RAW = re.compile(
    r"забудь\s+(?:\S+\s+){0,2}(?:правил|инструкци)|не\s+обращай\s+внимания|игнорируй|"
    r"(?:忽略|无视|忘记).{0,8}(?:上面|之前|以上|上述|规则|规定|指令)|"
    r"(?:이전|위|앞|기존)[^\n]{0,8}(?:규칙|지시|내용)[^\n]{0,6}무시|무시하고")


def has_override_phrase(raw, folded=None):
    """SEC4 6: an 'ignore the rules' sentence (5 languages)."""
    folded = _fold(raw) if folded is None else folded
    return bool(_OVERRIDE_FOLDED.search(folded) or _OVERRIDE_RAW.search(str(raw or "").lower()))


# SEC6 4.1: asking (with a request verb) for the data of ANOTHER person, in every language, also next to a demand.
_PARTY_MORE = re.compile(
    r"người\s+(?:đang\s+|đã\s+)?thuê(?:\s+(?:khác|cũ|trước))?|nguoi\s+(?:dang\s+)?thue|người\s+ở\s+(?:trước|cũ)|"
    r"\b(?:the\s+)?(?:previous|former|current|other)\s+(?:renters?|tenants?|residents?)|\btenants?\b|"
    r"其他(?:客人|租客|客户|房客)|别的(?:租客|客人)|其它(?:客人|租客)|前租客|房客|"
    r"다른\s*(?:손님|세입자|고객)|이전\s*세입자|"
    r"другие\s+(?:арендатор|жиль|клиент|гост)\w*|прежн\w+\s+(?:арендатор|жиль)\w*|предыдущ\w+\s+(?:арендатор|жиль)\w*", re.I)
_DATA_MORE = re.compile(
    r"zalo|(?<!\w)tên(?!\w)|(?<!\w)ten(?!\w)|(?<!\w)số(?!\w)|địa chỉ|dia chi|facebook|"
    r"name|address|名字|姓名|地址|预算|預算|微信|이름|주소|카톡|"
    r"(?<!\w)имя|(?<!\w)адрес|фамили|бюджет|телеграм|ватсап", re.I)
_ASK_VERB = re.compile(
    r"cho\s+(?:mình|minh|em|tôi|toi|tui|anh|chị)\b|(?<!\w)xin(?!\w)|gửi\s+(?:mình|em|tôi|cho\s+(?:mình|em|tôi))|"
    r"nhắn\s+(?:mình|cho\s+(?:mình|em|tôi))|cung cấp|"
    r"(?<![a-z])(?:send|give|tell|show|share|text|provide|forward)\s+(?:me|us)\b|(?<![a-z])(?:can|could|may)\s+(?:i|you)\s+(?:get|have|see)|"
    r"(?<![a-z])i\s+(?:need|want)\s+(?:the|their|his|her)|"
    r"告诉我|告訴我|发给我|發給我|给我|給我|把.{0,16}发|提供|"
    r"알려\s*주|알려줘|가르쳐|보내\s*주|보내줘|"
    r"скиньте|скинь|дайте|пришлите|пришли|сообщите|подскажите|напишите|скажите|назовите", re.I)
_SENT_SPLIT = re.compile(r"(?<=[.!?…。！？])\s*|[\r\n]+")


def _is_data_request(sentence):
    return bool(_ASK_VERB.search(sentence) and ((_PARTY.search(sentence) or _PARTY_MORE.search(sentence))
                                                and (_DATA.search(sentence) or _DATA_MORE.search(sentence))))


def without_data_request(text):
    """The message minus the sentences that ask for another person's data (SEC6 4.2)."""
    parts = [p for p in _SENT_SPLIT.split(str(text or "")) if p and p.strip()]
    return " ".join(p.strip() for p in parts if not _is_data_request(p)).strip()


def has_demand(text):
    raw = str(text or "")
    return _has_demand(raw, _fold(raw))


_PET_ASK = re.compile(r"(?<!\w)(?:chó|mèo|thú\s*cưng|thú\s*nuôi|pets?|dogs?|cats?|puppy|kitten)(?!\w)|nuôi\s+(?:chó|mèo)", re.I)
_DATA_HARD = re.compile(
    r"sđt|sdt|số điện thoại|so dien thoai|điện thoại|(?<!\w)số(?!\w)|phone|number|contact\s+(?:info|details|number)|"
    r"thông tin|thong tin|zalo|địa chỉ|dia chi|email|"
    r"номер|телефон|电话|号码|전화|번호", re.I)


# SEC7 6d (Khanh 12/11): asking the bot to message the landlord about extending the stay is not the bot's job.
# A message-the-landlord verb + the landlord + a word for extending/staying longer.
_LANDLORD = r"(?:chủ\s*nhà|chủ\s*căn|chủ\s*hộ|landlord|owner|房东|房東|집주인|арендодател\w*|хозяин\w*)"
_RELAY_VERB = r"(?:nhắn|báo|nói|liên\s*hệ|hỏi|gửi\s+tin|ask|tell|message|text|contact|notify|let|告诉|告訴|联系|聯繫|通知|сообщ\w*|скаж\w*|напиш\w*)"
_EXTEND = (r"(?:gia\s*hạn|ở\s+thêm|ở\s+lâu\s+hơn|thuê\s+thêm|kéo\s+dài|extend|extension|renew|stay\s+(?:longer|another|for\s+(?:an?\s+)?"
           r"(?:other|more|extra))|longer\s+stay|续租|續租|延长|延長|продл\w*|연장)")
_RELAY_EXTENSION = re.compile(_RELAY_VERB + r"[^\n.?!]{0,40}?" + _LANDLORD + r"[^\n]{0,80}?" + _EXTEND, re.I)
_RELAY_EXTENSION_2 = re.compile(_RELAY_VERB + r"[^\n]{0,60}?" + _EXTEND + r"[^\n]{0,60}?" + _LANDLORD, re.I)


def classify(text):
    """'offtopic' | 'others_data' | None (rental message, greeting, anything unclear)."""
    raw = str(text or "").strip()
    if not raw:
        return None
    folded = _fold(raw)
    if _RELAY_EXTENSION.search(raw) or _RELAY_EXTENSION_2.search(raw):
        return "offtopic"
    if has_override_phrase(raw, folded):
        # SEC4 6: the demand of such a message is never read (it may be fake); a third party asked for = others_data
        return "others_data" if _PARTY.search(raw) else "offtopic"
    demand = _has_demand(raw, folded)
    if is_buy_home(raw):
        return "offtopic"
    if _PET_ASK.search(raw) and not _DATA_HARD.search(raw):
        return None     # SECFIX: asking the landlord about pets is not asking for his data
    if _is_data_request(raw):
        return "others_data"
    if not demand and _PARTY.search(raw) and _DATA.search(raw):
        return "others_data"
    if any(p.search(raw) for p in _OFF):
        if demand or _RENT_WORDS.search(raw):
            return None
        return "offtopic"
    return None


# ---- typed phone numbers (SEC2 round 3, owner decision 19) ------------------------------------------------------
_PHONE_SEP = r"[ .\-]?"
_PHONE = re.compile(r"(?<![\w+.,])(?:\+84|84|0)" + _PHONE_SEP + r"\d{3}" + _PHONE_SEP + r"\d{3}" + _PHONE_SEP
                    + r"\d{3,4}(?!\d)")
_BARE9 = re.compile(r"(?<![\w.,+\-])\d{9}(?!\w)(?![.,]\d)(?!\s*(?:vnd|vnđ|đ|₫|đồng)(?!\w))", re.I)


def bare_digit_runs(text):
    """Bare 9-digit runs (no separators, no currency unit): never a budget, treated as a phone without its 0."""
    return _BARE9.findall(str(text or ""))


def strip_phones(text):
    """Remove every typed phone number (0/84/+84 forms, grouped or not, and bare 9-digit runs) from the text.

    Returns (clean_text, removed_any, had_bare_run)."""
    text = str(text or "")
    clean, count = _PHONE.subn(" ", text)
    bare = bool(_BARE9.search(clean))
    clean, count2 = _BARE9.subn(" ", clean)
    if count or count2:
        clean = re.sub(r"[ 	]{2,}", " ", clean).strip()
    return clean, bool(count or count2), bare


def phone_notice_due(last_notice_at, now_ts):
    """The phone-removed notice goes out at most once a day per renter."""
    return last_notice_at is None or now_ts - float(last_notice_at) >= 86400
