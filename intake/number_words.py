"""SEC-R20 (spec 2): a rent written in WORDS ("mười hai triệu rưỡi", "tám triệu tám", "six million five hundred
thousand") read as a VND amount.  Pure module: no DB, no AI, no Telegram.  One reader shared by the rule parser
(intake.parser.parse_price), the AI grounding check (ai.listing_ai._money_in) and the description price warning
(db.descsrc.extract_money): never written a second time.

Only amounts that carry a money unit ("triệu" / "million") are read, so a phone number spelled in words
("không chín ba năm ...") and a floor / year ("tầng năm", "năm nay") never become a price.
"""
import re
import unicodedata

MIN_VND = 1_000_000
MAX_VND = 100_000_000          # a rent above this written in words is not trusted ("một trăm hai mươi triệu")

_VI_DIGITS = {
    "không": 0, "khong": 0, "một": 1, "mot": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4, "bon": 4, "tư": 4, "tu": 4,
    "năm": 5, "nam": 5, "lăm": 5, "lam": 5, "sáu": 6, "sau": 6, "bảy": 7, "bay": 7, "tám": 8, "tam": 8,
    "chín": 9, "chin": 9,
}
_VI_TRAILING = ("một", "hai", "ba", "bốn", "năm", "lăm", "sáu", "bảy", "tám", "chín")
_VI_TENS_MARK = ("mươi", "muoi", "chục", "chuc")
_VI_TEN = ("mười", "muoi")
_VI_HUNDRED = ("trăm", "tram")
_VI_ODD = ("lẻ", "le", "linh")
_VI_NUMWORDS = sorted(set(_VI_DIGITS) | set(_VI_TENS_MARK) | set(_VI_TEN) | set(_VI_HUNDRED) | set(_VI_ODD),
                      key=len, reverse=True)
_VI_ANY = "(?:" + "|".join(_VI_NUMWORDS) + ")"
_VI_NUM_RUN = _VI_ANY + r"(?:\s+" + _VI_ANY + r")*"
_VI_MILLION = r"(?:triệu|trieu)"
_W_END = r"(?![^\W\d_])"
# what may follow "triệu": rưỡi | N trăm [nghìn] | one digit word (tám triệu tám = 8,8 triệu)
_VI_STOP_AFTER = (r"nay|ngoái|ngoai|qua|tới|toi|sau|trước|truoc|tháng|thang|người|nguoi|phòng|phong|pn|tầng|tang|"
                  r"tuổi|lần|lan|ngày|ngay|năm|nam|tuần|tuan|đêm|dem|chỗ|cho|xe")
_TRAIL = "|".join(_VI_TRAILING)
_VI_RE = re.compile(
    r"(?<![^\W\d_])(" + _VI_NUM_RUN + r")\s+" + _VI_MILLION + _W_END +
    r"(?:\s+(?:(rưỡi|ruoi)" + _W_END +
    r"|(" + _TRAIL + r")\s+(?:trăm|tram)(?:\s+(?:nghìn|nghin|ngàn|ngan|k)" + _W_END + r")?"
    r"|(" + _TRAIL + r")" + _W_END + r"(?!\s+(?:" + _VI_STOP_AFTER + r")" + _W_END + r")))?",
    re.I)

_EN_UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
             "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
             "seventeen": 17, "eighteen": 18, "nineteen": 19}
_EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80,
            "ninety": 90}
_EN_WORDS = sorted(set(_EN_UNITS) | set(_EN_TENS) | {"hundred", "and"}, key=len, reverse=True)
_EN_ANY = "(?:" + "|".join(_EN_WORDS) + ")"
_EN_RUN = _EN_ANY + r"(?:[\s-]+" + _EN_ANY + r")*"
_EN_RE = re.compile(
    r"(?<![^\W\d_])(" + _EN_RUN + r")\s+million" + _W_END +
    r"(?:\s+(?:and\s+)?(" + "|".join(sorted(_EN_UNITS, key=len, reverse=True)) + r")\s+hundred"
    r"(?:\s+thousand" + _W_END + r")?" + _W_END + r"|\s+(?:and\s+)?a\s+half" + _W_END + r")?", re.I)

_FEE_BEFORE = re.compile(
    r"(?:cọc|coc|deposit|phí|\bphi\b|\bfee|điện|dien|nước|nuoc|wifi|internet|quản\s+lý|quan\s+ly|"
    r"electricity|water|bán|sale|sell)\W{0,12}(?:\w+\W{0,3}){0,2}$", re.I)
_PERIOD_AFTER = re.compile(r"\s*(?:vnd|vnđ|đồng|dong|đ)?\s*(?:/|per\s+|a\s+|mỗi\s+|moi\s+|1\s+)\s*(?:night|day|week|ngày|ngay|đêm|dem|tuần|tuan)\b",
                           re.I)
_MONTH_AFTER = re.compile(r"[\s\w]{0,12}?(?:/|per\s+|a\s+|mỗi\s+|moi\s+)\s*(?:month|mo\b|tháng|thang|th\b)", re.I)
_PRICE_BEFORE = re.compile(r"(?:giá|gia|price|rent|thuê|thue|rental|only|chỉ)\W{0,12}(?:\w+\W{0,3}){0,2}$", re.I)


def _vi_int(words):
    """'mười hai' -> 12, 'hai mươi lăm' -> 25, 'chục' -> 10, 'chín' -> 9, 'một trăm hai mươi' -> 120; None if no number."""
    w = [x.lower() for x in words]
    n = len(w)
    i = 0
    val = 0
    if n >= 2 and w[0] in _VI_DIGITS and w[1] in _VI_HUNDRED:
        val += _VI_DIGITS[w[0]] * 100
        i = 2
        if i >= n:
            return val
    if i < n and w[i] in _VI_TEN:
        val += 10
        i += 1
        if i < n and _VI_DIGITS.get(w[i]):
            val += _VI_DIGITS[w[i]]
            i += 1
    elif i + 1 < n and _VI_DIGITS.get(w[i]) and w[i + 1] in _VI_TENS_MARK:
        val += _VI_DIGITS[w[i]] * 10
        i += 2
        if i < n and _VI_DIGITS.get(w[i]):
            val += _VI_DIGITS[w[i]]
            i += 1
    elif i + 1 < n and w[i] in _VI_ODD and w[i + 1] in _VI_DIGITS:
        val += _VI_DIGITS[w[i + 1]]
        i += 2
    elif i < n and w[i] in ("chục", "chuc"):
        val += 10
        i += 1
    elif i < n and w[i] in _VI_DIGITS:
        val += _VI_DIGITS[w[i]]
        i += 1
    return val if i == n and val > 0 else None


def _vi_million(run):
    """The longest valid suffix of the number words before 'triệu' (so 'tầng năm mười hai' reads 'mười hai')."""
    words = run.split()
    for start in range(len(words)):
        value = _vi_int(words[start:])
        if value:
            return value
    return None


def _en_int(run):
    cur = 0
    for tok in re.split(r"[\s-]+", run.lower()):
        if tok == "and":
            continue
        if tok in _EN_UNITS:
            cur += _EN_UNITS[tok]
        elif tok in _EN_TENS:
            cur += _EN_TENS[tok]
        elif tok == "hundred":
            cur = (cur or 1) * 100
        else:
            return None
        if cur > 999:
            return None
    return cur or None


def _scan(text):
    """[(value_vnd, start, end, text)] for every amount written in words, in text order (no context filter)."""
    text = unicodedata.normalize("NFC", str(text or ""))
    out = []
    for m in _VI_RE.finditer(text):
        millions = _vi_million(m.group(1))
        if not millions:
            continue
        value = millions * 1_000_000
        if m.group(2):
            value += 500_000
        elif m.group(3):
            value += _VI_DIGITS[m.group(3).lower()] * 100_000
        elif m.group(4):
            value += _VI_DIGITS[m.group(4).lower()] * 100_000
        out.append((value, m.start(1), m.end(), text))
    for m in _EN_RE.finditer(text):
        millions = _en_int(m.group(1))
        if not millions:
            continue
        value = millions * 1_000_000
        if m.group(2):
            value += _EN_UNITS[m.group(2).lower()] * 100_000
        elif re.search(r"half", m.group(0), re.I):
            value += 500_000
        out.append((value, m.start(1), m.end(), text))
    return [x for x in out if MIN_VND <= x[0] <= MAX_VND]


def amounts(text):
    """Set of VND amounts written in words anywhere in the text (AI grounding check, description warning)."""
    return {x[0] for x in _scan(text)}


def read_price(text):
    """The monthly rent written in words, or None.  A deposit / fee / nightly rate is never the rent; the amount
    next to a price word or '/tháng' wins; otherwise the first one."""
    best = None
    for value, start, end, full in _scan(text):
        before = full[max(0, start - 40):start].split("\n")[-1]
        after = full[end:end + 24]
        if _FEE_BEFORE.search(before) or _PERIOD_AFTER.match(after):
            continue
        score = (2 if _MONTH_AFTER.match(after) else 0) + (1 if _PRICE_BEFORE.search(before) else 0)
        if best is None or score > best[0]:
            best = (score, value)
    return best[1] if best else None
