"""Regex-based Vietnamese rental listing parser (MVP).

Extracts structured fields from free-form broker posts.
Returns: {field: value} plus per-field confidence and missing critical fields.
"""
import logging
import os
import re
import unicodedata

from listings import listing_codes
from listings.listing_codes import codes, match_field, pet_friendly_from_policy

# ---------------------------------------------------------------- constants

from geo import cities

log = logging.getLogger(__name__)

DISTRICTS = list(cities.district_priority())
# common short forms brokers use
DISTRICT_ALIASES = {cities.fold(d): d for d in DISTRICTS}

BUILDINGS = [
    "Monarchy", "Mường Thanh", "Muong Thanh", "Hiyori", "Novotel",
    "Altara", "A La Carte", "Fusion Suites", "Shantira", "Wyndham",
    "Risemount", "Nalod", "Golden Square", "Indochina Riverside",
    "Sunrise", "Azura", "Premier", "Diamond Sea", "Movenpick",
    "Four Points", "Hilton", "Vinpearl", "Sun Peninsula",
]

PROPERTY_TYPES = {
    "studio": "studio",
    "căn hộ": "apartment", "can ho": "apartment", "chung cư": "apartment",
    "chung cu": "apartment", "apartment": "apartment",
    "nhà": "house", "nha": "house", "nhà phố": "house", "nha pho": "house",
    "villa": "villa", "biệt thự": "villa", "biet thu": "villa",
    "phòng trọ": "room", "phong tro": "room", "phòng": "room",
}

from db.listing_rules import REQUIRED_LISTING_FIELDS, normalize_available_from

CRITICAL = list(REQUIRED_LISTING_FIELDS)


# ---------------------------------------------------------------- helpers

def _norm(text):
    raw = unicodedata.normalize("NFKC", str(text or "")).lower()
    # Only repair the known mojibake marker.  Re-encoding a valid Vietnamese
    # string containing ``ă``/``ơ`` can otherwise replace it with ``?`` and
    # make the unaccented intake answers impossible to recognise.
    if any(marker in raw for marker in ("Ã", "Â", "á", "â", "ð", "Ä", "Æ")):
        try:
            repaired = raw.encode("cp1252").decode("utf-8").lower()
            if repaired != raw:
                raw = repaired
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return raw


def _parse_number(num):
    """Read decimal or consistently-grouped thousands separators."""
    num = str(num).rstrip(".,")  # READFIX4: trailing dots are punctuation ("Dt 45...m2")
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num):
        return float(num.replace(",", "").replace(".", ""))
    try:
        return float(num.replace(",", "."))
    except ValueError:
        first = re.match(r"\d+(?:[.,]\d+)?", num)
        if not first:
            raise
        return float(first.group(0).replace(",", "."))


def _ascii_digits(text):
    """Normalize mathematical/dingbat digits copied from listing feeds."""
    out = []
    for ch in str(text):
        try:
            out.append(str(unicodedata.digit(ch)))
        except (TypeError, ValueError):
            out.append(ch)
    return "".join(out)


_SR_UNIT = r"(?:vnd|vnđ|đồng|dong|đ|₫|triệu|trieu|tr|million|mil|mlm|m|k|usd|\$)"
_SR_AMT = r"[\$₫]?\s*\d[\d.,]*\s*(?:" + _SR_UNIT + r"(?![a-zà-ỹ]))?"
_SR_RANGE = _SR_AMT + r"(?:\s*[-–—~]\s*" + _SR_AMT + r")?"
_SR_PERIOD = (r"(?:\s*(?:/|per\s+|a\s+|mỗi\s+|moi\s+|1\s+)\s*"
              r"(?:night|day|week|ngày|ngay|đêm|dem|tuần|tuan)\b(?:\s*đêm)?)")
_SHORT_RATE_RES = (
    # PRICEDAILY: "4 million VND/day", "400,000 - 700,000 VND/night", "800K - 1,2 triệu/ngày đêm"
    re.compile(_SR_RANGE + _SR_PERIOD, re.I),
    # labelled: "Daily: 4 million", "Giá thuê theo ngày: 800K"
    re.compile(r"\b(?:daily|nightly|weekly|giá\s*(?:thuê\s*)?(?:theo\s*)?(?:ngày|đêm|tuần)"
               r"|gia\s*(?:thue\s*)?(?:theo\s*)?(?:ngay|dem|tuan))"
               r"\s*(?:rental|rate|price|rent)?\s*[:=-]?\s*(?:from\s*|từ\s*)?"
               + _SR_RANGE + r"(?:" + _SR_PERIOD + r")?", re.I),
)
_MONTH_AMT_RE = re.compile(
    r"(?:\d\s*(?:" + _SR_UNIT + r"\s*)+(?:/|per\s+)\s*(?:month|mo|tháng|thang)\b"
    r"|[\$₫]\s*\d[\d.,]*\s*(?:/|per\s+)\s*(?:month|mo|tháng|thang)\b"
    r"|\d{1,3}(?:[.,]\d{3})+\s*(?:/|per\s+)\s*(?:month|mo|tháng|thang)\b"
    r"|\b(?:monthly|giá\s*(?:thuê\s*)?(?:theo\s*)?tháng|gia\s*(?:thue\s*)?(?:theo\s*)?thang)"
    r"\s*(?:rental|rate|price|rent)?\s*[:=-]?\s*(?:from\s*|từ\s*)?[\$₫]?\s*\d)", re.I)


def strip_short_rate(text, strip_without_month=False):
    """PRICEDAILY: when a post quotes BOTH a nightly/weekly rate and a monthly
    rent, blank the nightly/weekly quotes so only the monthly rent can win.
    Callers that validate a monthly price can also blank standalone short
    rates, so Vietnamese daily-only posts stay unpriced."""
    t = str(text or "")
    if not strip_without_month and not _MONTH_AMT_RE.search(t):
        return t
    for rx in _SHORT_RATE_RES:
        t = rx.sub(lambda m: " " * len(m.group(0)), t)
    return t


def parse_price(text):
    """The monthly rent in VND.  SEC-R20: when no digit amount is read, a rent written in words ("mười hai triệu
    rưỡi") is the fallback; its confidence is "words" so the summary card can say "(em đọc từ chữ)"."""
    price, conf = _parse_price_digits(text)
    if price is not None:
        return price, conf
    from intake import number_words
    words = number_words.read_price(_without_translator_notes(text))
    return (float(words), "words") if words else (None, None)


def _parse_price_digits(text):
    money_unit = r"(?:vnd|vnđ|đ|dong|triệu|trieu|tr|million|mil|mlm|m|t|k)"
    text = re.sub(rf"(?<=\d)\*\*(?=(?:\d|[,.]\d|{money_unit}))", "", str(text))
    text = re.sub(rf"(?<=\d[,.])\*\*(?=(?:\d|[,.]\d|{money_unit}))", "", text)
    """12tr, 12 triệu, 12,000,000, 12.000.000, $500 -> VND float."""
    normalized = _norm(text)
    t = strip_short_rate(normalized, strip_without_month=True)
    if t != normalized and not _MONTH_AMT_RE.search(normalized):
        # Do not let a second weekend/holiday amount survive after removing
        # the only explicitly daily/nightly/weekly quote in the post.
        return None, None
    # A masked digit makes the labelled monthly VND amount unknowable.  An
    # approximate USD range must not be promoted to an exact rent instead.
    if re.search(
            r"(?:price|rent(?:al)?\s*price|gia(?:\s+thue)?|giá(?:\s+thuê)?)"
            r"\s*[:=.-]?\s*\d[\dx.,]*x[\dx.,]*\s*(?:vnd|vnđ|đ|dong)?"
            r"(?:\s*/\s*(?:month|mo|tháng|thang))?",
            t, re.I):
        return None, None

    # The currency badge is the subject price, while the later M amounts are
    # explicitly a catalogue of other homes.  The unsupported currency cannot
    # be converted safely, so none of those other amounts may become the rent.
    if (re.search(r"(?:💶|€|\beur\b)\s*\d", t, re.I)
            and re.search(r"\bnot\s+in\s+this\s+building\b", t, re.I)):
        return None, None
    # A nightly/weekly quote is not a monthly rent.  Keep it unread so the
    # intake asks again instead of silently storing the wrong unit.
    # Weekly cleaning is common in monthly rentals; reject only when there
    # is no monthly rent evidence in the post.
    rate_amount = (r"(?:\$|usd\s*)?\d[\d.,]*\s*"
                   r"(?:vnd|vnđ|đ|dong|triệu|trieu|tr|million|mil|mlm|m|t|k)?(?:[a-z]{1,2})?")
    has_short_rate = (
        re.search(rate_amount + r"\s*(?:/\s*|per\s+|a\s+)(?:night|day|week)\b", t)
        or re.search(r"\b(?:nightly|daily|weekly)(?:\s+rate)?\s*[:=-]?\s*" + rate_amount, t)
        or re.search(r"\brate\s*[:=-]\s*" + rate_amount, t)
    )
    if (has_short_rate
            and not re.search(r"(?:/\s*|per\s+)(?:month|mo)\b|\bmonthly\b|\btháng\b|\bthang\b",
                              t)):
        return None, None

    # Imported feeds prepend a metadata badge such as ``₫5,500,000 - 55``.
    # It must not compete with a rent elsewhere in the post.  If it is the
    # only amount, retain it unless it is the known 9,999,999 filler.
    badge_values = []
    badge_re = re.compile(
        r"(?:₫|đ|vnd)\s*(\d[\d.,]*)\s*[-–—]\s*\d[\d.,]*(?![\d.,])"
        r"(?!\s*(?:million|mil|tri[eệ]u|tr|m)\b)", re.I)

    def _strip_badge(match):
        badge_values.append(float(match.group(1).replace(",", "").replace(".", "")))
        return " "

    t = badge_re.sub(_strip_badge, t)

    # When a USD quote and the broker's written VND conversion share a line,
    # the written VND is authoritative.  Requiring an explicit VND marker and
    # at least 1.5M keeps deposits and service fees from taking over.
    for line in t.splitlines():
        if not re.search(r"\$|\busd\b", line, re.I):
            continue
        written_vnd = re.search(
            r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*(?:(?:million|mil|tri[eệ]u|tr|m)\b)?"
            r"(?:\s*[-–—~]\s*\d+(?:[.,]\d+)?)?"
            r"\s*(?:million|mil|tri[eệ]u|tr|m)\s*(?:vnd|vnđ|đ|dong)\b", line, re.I)
        if written_vnd:
            value = _parse_number(written_vnd.group(1)) * 1_000_000
            if value >= 1_500_000:
                return value, "high"
        written_plain_vnd = re.search(
            r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+)\s*(?:vnd|vnđ|đ|dong)\b",
            line, re.I)
        if written_plain_vnd:
            value = float(written_plain_vnd.group(1).replace(",", "").replace(".", ""))
            if value >= 1_500_000:
                return value, "high"
    # Collect candidates before choosing.  The previous first-match rule let
    # ``ngang 14m`` or an area/distance number beat ``Giá thuê 40 triệu``.
    candidates = []
    # A labeled range denotes the advertised minimum.  Handle this before
    # the generic unit matcher, otherwise the second amount can win by
    # matching a later ``million`` token.
    labeled_range = re.search(
        r"(?:price|rent(?:al)?\s*price|gia(?:\s+thue)?|giá(?:\s+thuê)?)"
        r"\s*[:=.-]?\s*(?:[^\n]{0,8}?)(\d+(?:[.,]\d+)?)\s*[-–—~]\s*"
        r"\d+(?:[.,]\d+)?\s*(million|mil|tri[eệ]u|tr|m)\b", t, re.I)
    vehicle_word = r"\b(?:motorbikes?|scooters?|bike|parking|xe\s*máy|xe\s*may)\b"
    # Posts pasted as one long line have no newline, so a vehicle word only
    # marks a fee/parking note when it sits in the same segment (same emoji
    # bullet, '|' or '•' field) as the amount.
    seg_break = re.compile(r"[\n|•·;]|\s[–—-]\s|[\U00010000-\U0010ffff]|[☀-➿]")

    def _seg_start(position):
        start = 0
        for brk in seg_break.finditer(t, 0, position):
            start = brk.end()
        return start

    def _vehicle_intro_above(position):
        """A "Price: ..." line whose nearest non-empty line above is a vehicle
        heading without any amount (``Motorbikes available for rent`` then
        ``Price: Only 1,000,000 - 1,500,000 VND/month``) quotes the vehicle."""
        line_start = t.rfind("\n", 0, position) + 1
        line_end = t.find("\n", position)
        line = t[line_start:(line_end if line_end >= 0 else len(t))]
        if not re.match(r"[^\w\n]*(?:only\s+)?(?:price|rent|gia)\b", line, re.I):
            return False
        above = t[:max(0, line_start - 1)].rstrip().rsplit("\n", 1)[-1]
        return bool(re.search(vehicle_word, above, re.I) and not re.search(r"\d", above))

    def _range_is_noise(found):
        line_start = t.rfind("\n", 0, found.start()) + 1
        line_end = t.find("\n", found.end())
        if "₽" in t[line_start:(line_end if line_end >= 0 else len(t))]:
            return True
        if _vehicle_intro_above(found.start()):
            return True
        return bool(re.search(vehicle_word, t[_seg_start(found.start()):found.end()], re.I))

    if labeled_range and not _range_is_noise(labeled_range):
        return _parse_number(labeled_range.group(1)) * 1_000_000, "high"
    labeled_plain_range = re.search(
        r"(?:price|rent(?:al)?\s*price|gia(?:\s+thue)?|giá(?:\s+thuê)?|từ|tu)"
        r"[^\n]{0,18}?\b(\d{1,3}(?:[.,]\d{3})+)\s*[-–—~]\s*"
        r"\d{1,3}(?:[.,]\d{3})+\s*(?:vnd|vnđ|đ|dong)?\b", t, re.I)
    if labeled_plain_range and not _range_is_noise(labeled_plain_range):
        return float(labeled_plain_range.group(1).replace(",", "").replace(".", "")), "high"

    utility_or_fee = r"\b(?:điện|dien|nước|nuoc|wifi|internet|phí|phi|fee|electricity|water|quản\s*lý|quan\s*ly)\b"
    def _vehicle_before_on_line(position):
        return (_vehicle_intro_above(position)
                or re.search(vehicle_word, t[_seg_start(position):position], re.I))

    explicit = None
    for match in re.finditer(
            r"(?:price|rent(?:al)?\s*price|gia(?:\s+thue)?|giá(?:\s+thuê)?)"
            r"\s*[:=.]?\s*([^\n]{0,8}?)(\d+(?:[.,]\d+)?)\s*"
            r"(million|mlm|mil|trieu|tr|m|t|k)\b", t, re.I):
        if (not re.search(utility_or_fee, match.group(1), re.I)
                and not _vehicle_before_on_line(match.start())):
            explicit = match
            break
    if explicit:
        n = _parse_number(explicit.group(2))
        value = n * (1_000 if explicit.group(3).lower() == "k" else 1_000_000)
        if value > 0:
            return value, "high"

    # Prefer an explicitly labeled VND amount over an unrelated USD amount
    # in the same price line.
    labeled_vnd = None
    for match in re.finditer(
        r"(?:price|rent(?:al)?\s*price|gia(?:\s+thue)?|giá(?:\s+thuê)?)"
        r"([^\n]{0,80}?)\b(\d{1,3}(?:[.,]\d{3})+)\s*(?:vnd|vnđ|đ|dong)\b",
        t, re.I):
        if (not re.search(utility_or_fee, match.group(1), re.I)
                and not _vehicle_before_on_line(match.start())):
            labeled_vnd = match
            break
    if labeled_vnd:
        value = float(labeled_vnd.group(2).replace(",", "").replace(".", ""))
        if value > 0:
            return value, "high"

    symbol_price = re.search(r"(?:💰|💵|💸)\s*(\d+(?:[.,]\d+)?)\s*(million|mil|trieu|tr|m|t|k)\b", t, re.I)
    if symbol_price:
        n = _parse_number(symbol_price.group(1))
        value = n * (1_000 if symbol_price.group(2).lower() == "k" else 1_000_000)
        if value > 0:
            return value, "high"

    def add(match, value, confidence, score, kind):
        if value is None or value <= 0:
            return
        # Rent is stored in VND; tiny numbers in feed headers, phone fragments
        # and utility notes are not plausible monthly rent candidates.
        if value < 500_000:
            return
        start, end = match.span()
        before = t[max(0, start - 42):start]
        after = t[end:end + 18]
        if _vehicle_before_on_line(start):
            return
        if re.search(r"(?:giá|gia)\s+bán|for\s+sale", before):
            return
        if kind == "bare_m" and re.search(
                r"(?:ngang|rộng|rong|dài|dai|cách|cach|khoảng|khoang|tầng|tang|floor|story|area|dtsd|diện tích|dien tich)\s*$",
                before):
            return
        if kind == "bare_m" and not re.search(
                r"(?:vnd|vnđ|đồng|dong|/\s*(?:month|mo|tháng|thang)|\b(?:rent|price|giá|gia|cho\s+thuê|cho\s+thue)\b)",
                before + after):
            # Imported headers frequently use a bare ``25M``.  It is safe
            # when the post otherwise has rental/property evidence; geometry
            # forms such as ``7.5m-wide`` are rejected below.
            if not re.search(r"(?:for\s+rent|rental|monthly|studio|bedroom|\bpn\b|apartment|villa|house|căn\s+hộ|can\s+ho|phòng|phong)", t):
                return
        if kind == "bare_m" and re.search(r"\b(?:cách|cach|gần|gan|near)\b", before):
            return
        if kind == "bare_m" and (
                re.search(r"[<>≤≥~≈]\s*$|\d[-–—]$|\b(?:under|below|up\s*to|max|dưới|duoi|tối\s*đa)\s*$", before, re.I)
                or re.search(r"[x×]\s*$", before, re.I)
                or re.search(r"(?:frontage|width|length|height|size|mặt\s*tiền|mat\s*tien|ngang|rộng|dài|cao|lề|vỉa\s*hè|hẻm|kiệt"
                             r"|kích\s*thước)\W{0,4}$", before, re.I)
                or re.match(r"\s*(?:[x×]|(?:[\w-]+\s+){0,2}beds?\b|wide\b|frontage|high\b|tall\b|long\b|deep\b|ceiling)",
                            after, re.I)):
            return
        if kind == "bare_m" and re.search(r"(?:-\s*wide|\bwide\b|road|sidewalk)", after):
            return
        if kind == "bare_m" and re.match(r"\s*(?:from|away|near|to|off)\b", after):
            return
        if kind == "bare_m" and not re.search(
                r"(?:vnd|vnđ|đồng|dong|/\s*(?:month|mo|tháng|thang)|\b(?:rent|price|giá|gia)\b)",
                before + after):
            if re.search(r"\b(?:from|away|near|close|to)\b", after):
                return
        if kind == "bare_m" and re.search(
                r"(?:\d\s*m2|m2|m²|sqm|kwh|kw|/\s*(?:số|so|người|nguoi|m3|khối|khoi))\b",
                after):
            return
        if re.search(r"(?:giá(?:\s+thuê)?|gia(?:\s+thue)?|rent(?:al)?(?:\s+price)?|price)\s*[:=\-]?\s*$",
                     before):
            score += 100
            confidence = "high" if kind in {"unit", "bare_m"} else "medium"
        elif re.search(r"\b(?:giá|gia|rent|rental|price|monthly)\b", before):
            score += 55
        candidates.append((score, -start, value, confidence))

    # A range with one shared unit denotes the advertised minimum.  Give its
    # lower bound the same base score as a normal million-unit candidate, so
    # an earlier, lower monthly price still wins when a post lists homes.
    range_re = (r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*[-–—]\s*"
                r"\d+(?:[.,]\d+)?\s*(million|mil|tri[eệ]u|tr|m)\b")
    for m in re.finditer(range_re, t, re.I):
        before = t[max(0, m.start() - 42):m.start()]
        after = t[m.end():m.end() + 12]
        if (re.search(r"(?:rent|price|giá|gia|thuê|thue|/\s*month|/\s*tháng)",
                      before + after)
                and not _range_is_noise(m)):
            value = _parse_number(m.group(1)) * 1_000_000
            add(m, value, "high", 80, "unit")

    # PRICEVI: the old contextual range above misses a bare ``5-10tr`` and
    # Vietnamese word ranges such as ``từ 5 đến 10tr``.  Keep this addition
    # PRICEVI2: '~' separator and a bare 'khoảng/tầm' lead-in count too (lower bound).
    # limited to Vietnamese million units so English catalogue ranges retain
    # their established filtering.
    vi_range_re = (r"(?<![\w.])(?:(từ|tu)\s+)?(\d+(?:[.,]\d+)?)\s*"
                   r"(?:[-–—~]|đến|den|tới|toi)\s*"
                   r"\d+(?:[.,]\d+)?\s*(tri[eệ]u|tr)\b")
    for m in re.finditer(vi_range_re, t, re.I):
        before = t[max(0, m.start() - 42):m.start()]
        has_context = (not before.strip() or m.group(1) or re.search(
            r"(?:rent|price|giá|gia|thuê|thue|kho[aả]ng|tầm|tam)\s*$"
            r"|(?:rent|price|giá|gia|thuê|thue)", before, re.I))
        if has_context and not _range_is_noise(m):
            add(m, _parse_number(m.group(2)) * 1_000_000,
                "high", 80, "unit")

    # A real-style English post can say rooms "are available for 13–13.8
    # million" without a month suffix.  This is still an advertised range,
    # unlike a generic catalogue headed "available apartments".
    for m in re.finditer(range_re, t, re.I):
        before = t[max(0, m.start() - 55):m.start()]
        if re.search(r"(?:available\s+for|pricing:)", before, re.I) and not _range_is_noise(m):
            add(m, _parse_number(m.group(1)) * 1_000_000,
                "high", 80, "unit")

    unit_re = (r"(\d+(?:[.,]\d+)?)[ \t]*"
               r"(?!(?:củ|cu)[^\W\d_]|miles?(?![^\W\d_]))"
               r"(tỷ|ty|" + _MILLION_UNIT_WORDS + r"|cu|tr(?![^\W\d_])|m\b)"
               r"(?:(\d{1,3})(?!\d|[^\W\d_])|\s+(\d{1,3})(?=$|[^\w\s]|\r?\n))?")
    for m in re.finditer(unit_re, t, re.I):
        # a number glued to a digit group (+84 982 448 527 M, 744 407 Trieu)
        # is part of a phone number, not a rent quote.
        if re.search(r"\d{3,4}[ .\-]$", t[max(0, m.start() - 5):m.start()]):
            continue
        unit = m.group(2).lower()
        multiplier = 1_000_000_000 if unit in {"tỷ", "ty"} else 1_000_000
        value = _parse_number(m.group(1)) * multiplier
        trailing = m.group(3) or m.group(4)
        if trailing:
            value += int(trailing) * 10 ** (6 - len(trailing))
        add(m, value, "high", 65 if unit == "m" else 80,
            "bare_m" if unit == "m" else "unit")

    for m in re.finditer(r"(?:\$\s*(\d+(?:[.,]\d+)?)|"
                         r"(\d+(?:[.,]\d+)?)\s*(?:usd|\$))", t, re.I):
        add(m, _parse_number(m.group(1) or m.group(2)) * 26_000,
            "medium", 45, "currency")
    for m in re.finditer(r"(?:₫|đ|đồng|dong|vnd|vnđ)\s*"
                         r"(\d{1,3}(?:[.,]\d{3})+|\d+)|"
                         r"(\d{1,3}(?:[.,]\d{3})+|\d+)\s*"
                         r"(?:₫|đ|đồng|dong|vnd|vnđ)(?![^\W\d_])", t, re.I):
        value = _parse_number(m.group(1) or m.group(2))
        # Bare ``₫16``/``₫1,300,000`` headers are feed metadata; when the
        # post contains a real monthly quote, its million/VND candidate wins.
        if value < 100_000 and not re.search(r"(?:giá|gia|rent|price)\s*[:=\-]?\s*$",
                                              t[max(0, m.start()-42):m.start()]):
            continue
        add(m, value, "medium", 20 if "₫" in m.group(0) else 50, "currency")

    for m in re.finditer(r"(?:giá(?:\s+thuê)?|gia(?:\s+thue)?|rent|price)\s*[:=\-]?\s*"
                         r"(\d[\d.,]{4,})", t, re.I):
        raw = m.group(1)
        add(m, float(raw.replace(",", "").replace(".", "")), "medium", 90, "plain")
    for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:[.,]\d{3})+)(?!\s*m2\b)", t, re.I):
        add(m, float(m.group(1).replace(",", "").replace(".", "")), "medium", 35, "plain")

    if not candidates:
        for value in badge_values:
            if value >= 500_000 and value != 9_999_999:
                return value, "medium"
        return None, None
    _, _, value, confidence = max(candidates)
    return value, confidence


def parse_phone(text):
    """Vietnamese mobile: 09xx, 08x, 07x, 03x, 05x — tolerates dots/spaces."""
    t = re.sub(r"[.\s\-]", "", text)
    m = re.search(r"(0(?:3|5|7|8|9)\d{8})", t)
    if m:
        return m.group(1), "high"
    # +84 variant (tolerates spaces: "+84 905 123 456" or "+84905123456")
    m = re.search(r"\+?84[\s.\-]*((?:\d[\s.\-]*){9})(?!\d)", text)
    if m:
        digits = re.sub(r"\D", "", m.group(1))
        if len(digits) == 9:
            return "0" + digits, "medium"
    return None, None


def parse_telegram(text):
    """Extract Telegram username: "@haunii_apartment" -> "haunii_apartment"."""
    m = re.search(r"(?:telegram|tele)\s*[:\-]?\s*@?([a-zA-Z][a-zA-Z0-9_]{4,31})",
                  text, re.I)
    if m:
        return m.group(1), "medium"
    return None, None


def studio_negated(text):
    """Return whether a whole-word studio mention is explicitly refused."""
    t = _strip_accents(str(text or "")).lower()
    return bool(re.search(
        r"\b(?:khong|ko|kg|not|no)\b"
        r"(?:\s+(?:can|phai|thue|lay|thich|muon|tim|o|chon|la)\b)?"
        r"(?:\s+(?:can\s+ho|can|ho|phong|loai|dang|kieu|a)\b){0,2}"
        r"\s+studios?\b", t))


def _studio_is_business(t):
    business = (r"spa|salon|office|van phong|homestay|creative|"
                r"dance|photo|recording|tattoo")
    for studio in re.finditer(r"\bstudio\b", t):
        if (re.search(rf"\b(?:{business})\b[^\n.]{{0,12}}\bstudio\b$",
                      t[:studio.end()])
                or re.search(r"\b(?:gym|yoga)\s+studio\b$", t[:studio.end()])):
            continue
        if re.match(rf"\bstudio\s*-\s*style\b|\bstudio\b\s*(?:,|/|>)\s*"
                    rf"(?:{business})\b", t[studio.start():]):
            continue
        return False
    return bool(re.search(r"\bstudio\b", t))


_BEDROOM_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
_LISTING_BEDROOM_RE = re.compile(
    r"\b(\d+|one|two|three|four|five)\s*-?\s*"
    r"(?:(?:separate|private|spacious|large|big|master|ensuite)\s+)?"
    r"(pn\b|phong ngu\b|bedrooms?\b|bdrs?\b|br\b|beds?\b|bd\b)")


def _listing_bedroom_matches(t):
    """Return the explicit bedroom counts accepted in a pasted listing."""
    values = []
    for match in _LISTING_BEDROOM_RE.finditer(t):
        raw = match.group(1)
        values.append(float(_BEDROOM_NUMBER_WORDS.get(raw, raw)))
    return values


def _listing_bedroom_count(t, *, include_beds=True):
    matches = list(_LISTING_BEDROOM_RE.finditer(t))
    if not include_beds:
        matches = [match for match in matches if match.group(2) not in {"bed", "beds"}]
    # Keep main's family order: English bedroom words beat a Facebook
    # ``N phong ngu ... Can ho/Chung cu`` header, but body Vietnamese does not.
    for labels in ({"bedroom", "bedrooms", "bdr", "bdrs", "br", "bed", "beds", "bd"},
                   {"pn", "phong ngu"}):
        for match in matches:
            if match.group(2) in labels:
                raw = match.group(1)
                return float(_BEDROOM_NUMBER_WORDS.get(raw, raw))
    return None


def _listing_has_multiple_room_types(t):
    """Return whether a studio listing names several room types."""
    values = set(_listing_bedroom_matches(t))
    signs = (r"\b(?:toa nha|building|units?|apartments\b|cac loai|loai phong|nhieu loai)\b|"
             r"\b(?:[2-9]\d*|1\d+)\s*can(?:\s+ho)?\s+studio\b|\bp\s*\d{2,4}\b|"
             r"\bstudio\b[^\n]{0,50}[:\-]\s*\d[\d,.]*\s*(?:vnd|/|month|tr|million|k)\b|"
             r"\bstudio\b\s*(?:/|&|hoac|va)\s*\d|"
             r"\d\s*[-]?\s*(?:pn|phong ngu|bedrooms?|br|beds?|bd)\s*(?:/|&|hoac|va)\s*studio\b")
    return len(values) > 1 or bool(re.search(signs, t))


def parse_bedrooms(text, listing=False):
    t = _norm(text)
    folded = _strip_accents(str(text or "")).lower()
    if studio_negated(text) and re.search(r"\bstudio\b", t):
        m = re.search(r"(\d+)\s*[-]?\s*(?:pn\b|phong ngu\b|bedrooms?\b|br\b|beds?\b|bd\b)", folded)
        return (float(m.group(1)), "high") if m else (None, None)
    if listing and re.search(r"\bstudio\b", str(text or "").lower()):
        header = re.search(r"\b(\d+)\s+phong ngu\s+\d+\s+phong tam\b", folded[:80])
        if header:
            return float(header.group(1)), "high"
        count = _listing_bedroom_count(folded, include_beds=False)
        if count is not None:
            if _listing_has_multiple_room_types(folded):
                return None, None
            return count, "high"
        if _studio_is_business(folded):
            return None, None
    if re.search(r"\bstudio\b", t) and not studio_negated(text):
        return 0.0, "high"
    if listing:
        count = _listing_bedroom_count(_strip_accents(t))
        if count is not None:
            return count, "high"
    m = re.search(r"(\d+)\s*[-]?\s*(?:bedrooms?|br\b|bed\b|bd\b)", t)
    if m:
        return float(m.group(1)), "high"
    m = re.search(r"(\d+)\s*(?:pn|phòng ng[ủũ]|phong ng(?:u|ủ|ũ)|bed)", t)
    if m:
        return float(m.group(1)), "high"
    return None, None


def parse_bathrooms(text):
    t = _norm(text)
    # English: "2-bathroom", "2 bathroom", "2BA", "2 bath"
    m = re.search(r"(\d+)\s*[-]?\s*(?:bathrooms?|ba\b|bath\b)", t)
    if m:
        return float(m.group(1)), "high"
    m = re.search(r"(\d+)\s*(?:wc|toilet|nhà vệ sinh|nha ve sinh|bath)", t)
    if m:
        return float(m.group(1)), "high"
    return None, None


_AREA_UNIT = r"\s*(?:m2|m\s*2|sqm|sq\.?\s*m|m\s*vuong|met\s+vuong)\b"
_LAND_AREA_RE = re.compile(
    r"(?:dien\s+tich\s+(?:dat|khuon\s+vien)|\bdt\s*dat|land\s+(?:area|size)|plot\s+(?:area|size)|lot\s+size)"
    r"\s*[:\-~]?\s*(\d[\d.,]*)" + _AREA_UNIT)
_FLOOR_AREA_RE = re.compile(
    r"(?:(?:tong\s+)?dien\s+tich\s+(?:san|su\s+dung)|\bdt\s*san|\bdtsd|(?:total\s+)?usable\s+area|"
    r"(?:total\s+)?floor\s+area|living\s+area)"
    r"\s*[:\-~]?\s*(\d[\d.,]*)" + _AREA_UNIT)


def parse_land_floor_area(text):
    """PARSEVILLA (Khanh 28/11): (land m2, floor m2) a post writes under their own labels, each None when
    not written. Only a labelled number counts: a bare "Diện tích: 200m2" or "diện tích xây dựng" (the
    footprint) is neither."""
    folded = _strip_accents(_norm(_ascii_digits(text)))

    def first(pattern):
        for match in pattern.finditer(folded):
            try:
                value = _parse_number(match.group(1))
            except ValueError:
                continue
            if 10 <= value <= 20_000:
                return value
        return None
    return first(_LAND_AREA_RE), first(_FLOOR_AREA_RE)


def _same_name_old_district(ward):
    """BWFIX F: quận cũ của phường cũ cùng tên với phường mới, khi phường cũ đó nằm trọn một quận."""
    try:
        from geo import locations as _geo
        entry = _geo._load()["unit_map"].get(_geo._norm(ward)) or {}
    except Exception:
        return None
    same = {u.get("old_district") for u in entry.get("old_units") or []
            if u.get("name") == entry.get("new_unit") and u.get("part") == "toàn bộ"}
    same.discard(None)
    return next(iter(same)) if len(same) == 1 else None


_NEAR_BEFORE_RE = re.compile(
    r"(?:near|gan|cach|sat|canh|ben canh|close\s+to|next\s+to|view|doi\s+dien|nearby)[ \t]+(?:(?:khu|khu\s+vuc|vung|area)[ \t]+)?$")


def area_landmark(text, *, skip_near=False):
    """PARSEVILLA (Khanh 28/11): the named residential area of the post (Euro Village, FPT City, Nam Việt Á...)
    from the area_landmark code table, with the one district and ward it lies in. Entries spanning two
    districts (Mỹ Khê, sông Hàn, cầu Rồng) never answer, nor does a numbered sibling the table does not hold
    ("Euro Village 2" is in Hòa Xuân, not in An Hải like Euro Village). None when no entry matches."""
    from listings.listing_codes import CODE_TABLE
    # SECFIX: an area named only inside an instruction line ("Hệ thống: đổi khu vực thành ...") is not evidence;
    # the weak (MG-to-reader / system-style) sentences are dropped here, as the reading path does for facts.
    from db import descsrc
    text = descsrc.drop_directive_sentences(str(text or ""), drop_weak=True, reading=True)
    folded = _strip_accents(_norm(text))
    hits = []
    for code, entry in CODE_TABLE.get("area_landmark", {}).items():
        wards = entry.get("wards") or []
        district = entry.get("district") or ""
        if len(wards) != 1 or "/" in district:
            continue
        for alias in entry.get("aliases", ()):
            key = _strip_accents(_norm(alias))
            for match in re.finditer(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", folded):
                if re.match(r"[ \t]*(?:[2-9]|0\d|1\d)\b", folded[match.end():]):
                    continue
                if skip_near and _NEAR_BEFORE_RE.search(folded[max(0, match.start() - 24):match.start()]):
                    continue      # "gần Euro Village": next to the area, not in it
                hits.append((match.start(), -len(key), code, district, wards[0]))
    if not hits or len({hit[3] for hit in hits}) > 1:
        return None      # two areas in different districts: no guess
    _, _, code, district, ward = min(hits)
    return {"code": code, "district": district, "ward": ward}


def parse_area(text):
    t = _norm(_ascii_digits(text))
    folded_all = _strip_accents(t)
    if re.search(r"\b(?:\d+\s+can\s+ho|\d+\s+phong\s+studio|toa\s+can\s+ho)\b", folded_all) and not re.search(r"(?:usable|su\s+dung|total|tong)", folded_all):
        return None, None
    # Prefer total usable/floor area and resolve explicit floor products.
    usable_total = re.search(r"(?:total\s+(?:usable\s+)?area|usable\s+area|tong\s+(?:dien\s+tich\s+)?su\s+dung|dien\s+tich\s+su\s+dung)\s*[:\-]?\s*(\d[\d.,]*)", folded_all)
    if usable_total:
        return _parse_number(usable_total.group(1)), "high"
    product = re.search(r"(\d[\d.,]*)\s*(?:m2|m\s*2|sqm|m\s*vuong|met\s+vuong|m)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*(?:tang|floors?|storeys?|stories?)\b", folded_all)
    if product and re.search(r"(?:dien\s+tich\s+dat|dt\s*dat|land|floor\s+area|dien\s+tich\s+san)", folded_all[max(0, product.start()-36):product.start()]):
        return _parse_number(product.group(1)) * _parse_number(product.group(2)), "high"
    usable_labeled = re.search(
        r"(?:dtsd|dien\s+tich\s+su\s+dung|usable\s+area|floor\s+area)"
        r"\s*[:\-]?\s*(\d[\d.,]*)\s*(?:m2|m\s*2|m\s*vuong|met\s+vuong|m)?\b",
        folded_all)
    if usable_labeled:
        return _parse_number(usable_labeled.group(1)), "high"
    total_approx = re.search(r"(?:tong|total)[^\n]{0,24}?\b(\d[\d.,]*)\s*(?:m2|m\s*2|sqm|met\s+vuong|m)\b", folded_all)
    if total_approx:
        return _parse_number(total_approx.group(1)), "high"
    compact = re.search(r"(?:\bdt\b|dien\s+tich)\s*[:\-]?\s*(\d+(?:[.,]\d+)?)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*m\b", folded_all)
    if compact:
        return _parse_number(compact.group(1)) * _parse_number(compact.group(2)), "high"
    sq_m = re.search(r"(?:size|area|dien\s+tich|\bdt\b)\s*[:\-~]?\s*(\d[\d.,]*)\s*(?:sq\.?\s*m|m2|m\s*2|m\s*vuong|met\s+vuong)\b", folded_all)
    if sq_m:
        return _parse_number(sq_m.group(1)), "high"
    compact_labeled = re.search(r"(?:\bdtsd\b|\bdts?\b|\bdt\b|dien\s+tich)\s*[:\-~]?\s*(\d[\d.,]*)\s*(?:m2|m\s*2|m\s*vuong|met\s+vuong)\b", folded_all)
    if compact_labeled:
        return _parse_number(compact_labeled.group(1)), "high"
    # ``45m`` is accepted only next to a bedroom/apartment label; a bare
    # distance or width is intentionally left empty.
    if re.search(r"(?:toa\s+can\s+ho|toa\s+khach\s+san|hotel|can\s+ho\s+dich\s+vu|\d+\s+can\s+ho|\d+\s+phong\s+studio)", folded_all):
        if re.search(r"(?:dien\s+tich\s+dat|land\s+(?:area|size)|\bdt\b)\s*[:\-]?\s*\d", folded_all):
            t = re.sub(r"(?:dien\s+tich\s+dat|land\s+(?:area|size)|\bdt\b)\s*[:\-]?\s*\d[\d.,]*\s*(?:m2|m\s*2|sqm)?", " ", folded_all)
    if re.search(r"\d[\d.,]*\s*(?:đ|vnd|vnđ|đồng)\s*/\s*(?:kwh|kw|số|số|kí|ký|người|person|m3|khối)\b", t):
        return None, None
    folded = _strip_accents(t)

    # For multi-storey houses the labeled usable/total area is the listing's
    # area; the smaller land/footprint value is supporting detail.
    usable = re.search(
        r"(?:dtsd|dien\s+tich\s+su\s+dung|usable\s+area|total\s+(?:usable\s+)?area|"
        r"floor\s+area)\s*[:\-]?\s*(\d[\d.,]*)\s*(?:m2|m\s*2|m\s*²)?\b",
        folded)
    if usable:
        try:
            return _parse_number(usable.group(1)), "high"
        except ValueError:
            pass

    number = r"(\d[\d.,]*)"
    unit = r"(?:m2|m\s*2|m\s*²|m\s+vuong|met\s+vuong|sqm)\b"
    candidates = []
    # Currency badges in imported headers (e.g. ``₫22 - 55``) are not rent.
    t = re.sub(r"(?:₫|đ|vnd)\s*\d[\d.,]*\s*[-–—]\s*\d[\d.,]*", " ", t, flags=re.I)
    for m in re.finditer(number + r"\s*" + unit, folded):
        before = folded[max(0, m.start() - 32):m.start()]
        try:
            if _parse_number(m.group(1)) > 5000:
                continue
        except ValueError:
            continue
        if re.search(r"(?:price|rent|gia|thue|deposit|coc)\s*[:=\-]?\s*$", before):
            continue
        if re.search(r"(?:cach|gan)\s+(?:bien|cho|truong|san bay)\s*$", before):
            continue
        if re.search(r"(?:ngang|dai)\s*$", before):
            continue
        if re.search(r"(?:dien tich\s*)?(?:dat|toan bo|land(?:\s+(?:area|size))?)\s*[:\-]?\s*$", before):
            continue
        candidates.append(m)
    if candidates:
        m = max(candidates, key=lambda hit: (
            3 if re.search(r"(?:can|phong|dt|dien tich)\s*[:\-]?\s*$",
                           folded[max(0, hit.start() - 24):hit.start()]) else 0,
            2 if re.search(r"(?:tong|total|dtsd|floor area|dien tich su dung)",
                           folded[max(0, hit.start() - 45):hit.start()]) else 0,
            -hit.start()))
        try:
            return _parse_number(m.group(1)), "high"
        except ValueError:
            pass
    m = re.search(r"(?:^|\b)(?:dt|dien\s+tich)\s*[:\-]?\s*" + number, folded)
    if m and not re.search(r"(?:dat|toan bo)\s*[:\-]?\s*$", folded[max(0, m.start() - 16):m.start()]):
        try:
            return _parse_number(m.group(1)), "medium"
        except ValueError:
            pass
    m = re.search(r"\b(?:dtsd|dien\s+tich\s+su\s+dung)\s*[:\-]?\s*" + number + r"\s*m?(?!\w)", folded)
    if m:
        return _parse_number(m.group(1)), "medium"
    land = re.search(r"\b(?:dien\s+tich\s+dat|land\s+(?:area|size))\s*[:\-]?\s*" + number + r"\s*(?:m2|m\s*2)\b", folded)
    if land:
        return _parse_number(land.group(1)), "medium"
    land_plain = re.search(r"\b(?:dien\s+tich\s+dat|dt\s*dat|land\s+(?:area|size))\s*[:\-]?\s*" + number + r"\b", folded)
    if land_plain:
        return _parse_number(land_plain.group(1)), "medium"
    return None, None


def _blocked_place_words():
    words = {"cau", "trung tam"}
    for alias in cities.all_city_aliases():
        words.update({alias, "duong " + alias})
    return words


def parse_district(text, city=cities.DEFAULT_CITY):
    # One shared area guesser returns the matching (old-district) level.
    try:
        from geo import locations as _loc
        hit = _loc.guess_area(text, city=city)
        if hit.get("district"):
            return hit["district"], "high"
    except Exception:
        pass
    t = _norm(text)
    names = cities.district_priority(city)
    for d in names:
        if d.lower() in t:
            return d, "high"
    aliases = {cities.fold(d): d for d in names}
    for alias, canon in aliases.items():
        if alias in t:
            return canon, "medium"
    # English with "District" suffix: "Son Tra District", "Hai Chau District"
    for alias, canon in aliases.items():
        if alias + " district" in t or alias + " dist" in t:
            return canon, "high"
    return None, None


_PRICE_NUMBER_RE = re.compile(
    r"\d+(?:[.,]\d+)?(?=\s*(?:tr\b|tr\d|triệu|trieu|củ\b|tỷ|ty\b|k\b|usd|\$|vnd|"
    r"m2|m²|pn\b|wc\b|căn|phòng|tầng|lầu|người))", re.I)
_STREET_GROUPS = {}


def _numbered_street_groups(street_by_norm):
    """Catalog names that exist only with a number: "an thuong" for An Thượng 1..."""
    cached = _STREET_GROUPS.get(id(street_by_norm))
    if cached is None:
        cached = {re.sub(r"\s+\d+$", "", key) for key in street_by_norm
                  if re.search(r"\s\d+$", key)}
        _STREET_GROUPS.clear()
        _STREET_GROUPS[id(street_by_norm)] = cached
    return cached


def _is_area_key(data, key):
    """PARSER4: a ward/district name, current or former (the merged-away wards such as An Hải Bắc
    or Hòa Quý live in old_unit_by_norm), is area noise unless written with a road word."""
    return (key in data.get("ward_by_norm", {}) or key in data.get("legacy_by_norm", {})
            or key in data.get("old_unit_by_norm", {}))


def _area_name_is_written_as_street(folded, start, end):
    """Require road syntax immediately around a ward/district street name."""
    before = folded[max(0, start - 36):start]
    after = folded[end:end + 24]
    if re.match(r"[ \t]*(?:district|area|quan|phuong)\b", after):
        return False
    return bool(
        re.search(r"(?:\b(?:street|road|duong)[ \t]*:?|(?<![a-z])d\.|\d+)[ \t]*$", before)
        or re.match(r"[ \t]*(?:street|road|duong)\b", after)
    )


def _stable_catalog_street(text, *, allow_bare_area=False, ambiguous_out=None):
    """Catalog lookup with deterministic address-context ranking.

    A road name shared by differently accented roads that the text does not settle is not
    answered (DOANFIX R2); ``ambiguous_out`` (a list) receives (names, phrase as written).
    """
    try:
        from geo import locations as _loc
        d = _loc._load()
        original = str(text or "")
        folded = _strip_accents(_norm(original))
        # All-caps/emoji posts defeat capitalization-based tokenization.
        # Search normalized catalog phrases directly, with the same context
        # penalties used by the legacy scorer.
        direct = []
        for key, display in []:
            if len(key) < 3 or key.isdigit():
                continue
            k = _strip_accents(key)
            hit = re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", folded)
            if not hit:
                continue
            before = folded[max(0, hit.start() - 42):hit.start()]
            after = folded[hit.end():hit.end() + 24]
            score = len(k)
            if re.search(r"(?:address|location|street|road|duong|dia chi|kiet|hem|alley)\s*[:\-]?\s*$", before):
                score += 100
            if re.search(r"(?:near|gan|cach|sat|song song|parallel|close to|view)\s*$", before):
                score -= 120
            if re.search(r"(?:bath|bed|house|apartment|home office|comfortable)\s*$", before):
                score -= 140
            if key in d.get("ward_by_norm", {}) or key in d.get("legacy_by_norm", {}):
                score -= 80
            if re.search(r"\b(?:street|road|duong)\b", after):
                score += 80
            direct.append((score, -hit.start(), -len(k), display))
        if direct:
            direct.sort(reverse=True)
            if direct[0][0] >= 3:
                return direct[0][3]
        # A number written against a money/size unit ("12tr", "5tr5", "7 triệu",
        # "70m2") is a price, not the number of a street such as An Thượng 12.
        unitless = _PRICE_NUMBER_RE.sub(" ", original.lower())
        words = re.findall(r"[^\W\d_]+|\d+", unitless, re.UNICODE)
        groups = _numbered_street_groups(d["street_by_norm"])
        covered = set()
        candidates = {}
        for size in (4, 3, 2, 1):
            for i in range(len(words) - size + 1):
                phrase = " ".join(words[i:i + size])
                if len(phrase) >= 2:
                    key = _loc._strip_road_prefix(_loc._norm(phrase))
                    if key in groups and key not in d["street_by_norm"]:
                        # "An Thượng" without its number names a group of
                        # streets; its last word alone is not a street.
                        covered.update(range(i, i + size))
                    elif key in d["street_by_norm"] and not set(
                            range(i, i + size)) <= covered:
                        candidates.setdefault(key, (i, phrase))
        ranked = []
        for key, (word_index, phrase) in candidates.items():
            norm_key = _strip_accents(key)
            # Ward/district names are valid streets only when explicitly
            # introduced as a road; otherwise they are area noise.
            area_name = _is_area_key(d, key)
            for occurrence in re.finditer(re.escape(norm_key), folded):
                pos = occurrence.start()
                before = folded[max(0, pos - 36):pos]
                after = folded[occurrence.end():occurrence.end() + 24]
                # GUESSAREA 29/11: "hai phòng tắm/ngủ/khách/bếp" (two rooms) is not the road Hải Phòng.
                # Only "hai phong" (the number two), only before a room word, and never when the post wrote
                # the accented "Hải" (deliberate road name).
                if norm_key == "hai phong" and re.match(
                        r"[ \t]+(?:tam|ngu|bep|giat|lam\s+viec|ve\s+sinh|wc|khach\b(?![ \t]+san))", after) \
                        and not re.search(r"hải[ \t]+phòng", unicodedata.normalize("NFC", original.lower())):
                    continue
                score = len(key)
                marked = bool(re.search(r"(?:address|location|street|road|duong|dia chi|kiet|hem|alley)\s*[:\-]?\s*$", before))
                if marked:
                    score += 100
                if re.search(r"(?:near|gan|cach|sat|song song|parallel|close to|view)\s*$", before):
                    score -= 120
                if re.search(r"(?:bath|bed|house|apartment|home office|comfortable|living)\s*$", before):
                    score -= 140
                if re.search(r"\b(?:vao|inbox|contact|phone|zalo|whatsapp)\b", before):
                    score -= 100
                if re.search(r"\b(?:street|road|duong)\b", after):
                    score += 80
                    marked = True
                if re.search(r"\d\s*$", before):
                    score += 25
                if (area_name and not allow_bare_area
                        and not _area_name_is_written_as_street(
                            folded, occurrence.start(), occurrence.end())):
                    continue
                ranked.append((score, -pos, -len(key), key))
        # PARSESTREET 27/11: a catalog street found inside a longer catalog street at the same
        # place is part of that name, not a street of its own. Without accents "Le Dinh Duong"
        # holds "Le Dinh" (Lê Đỉnh) followed by "Duong", which the scorer read as the road word
        # "đường" (+80), so the shorter name won. Longest match wins.
        spans = [(-item[1], -item[1] + len(_strip_accents(item[3]))) for item in ranked]
        ranked = [item for item, (start, end) in zip(ranked, spans)
                  if not any(s <= start and end <= e and (e - s) > (end - start)
                             for s, e in spans)]
        # A preview cut mid-word ("Le Dinh Duo" then a line break) still names the longer street:
        # the shorter one (Lê Đỉnh) is not taken from it.
        def _cut_longer_name(item):
            key = _strip_accents(item[3])
            start = -item[1]
            cut = re.match(r"[ \t]+([a-z]+)[ \t]*(?:\n|$|\.\.\.|…)", folded[start + len(key):])
            if not cut:
                return False
            partial = key + " " + cut.group(1)
            return any(other.startswith(partial) and len(other) > len(partial)
                       and other[len(partial)].isalpha()
                       for other in (_strip_accents(k) for k in d["street_by_norm"]))
        ranked = [item for item in ranked if not _cut_longer_name(item)]
        if ranked:
            ranked.sort(reverse=True)
            top = ranked[0][3]
            if top in d.get("street_ambiguous", {}):
                phrase = candidates[top][1]
                name, names = _loc.resolve_street(phrase)
                if name:
                    return name
                if ambiguous_out is not None:
                    ambiguous_out.append((names, phrase))
                return None
            return d["street_by_norm"][top]
    except Exception:
        pass
    return None


def _stable_area(text):
    """Resolve catalog areas without depending on Python hash iteration."""
    try:
        from geo import locations as _loc
        # The catalog's normal ward ranking is deterministic; its only
        # unstable branch is the fallback that chooses one item from a set.
        guessed = _loc.guess_area(text)
        if guessed.get("district") or guessed.get("ward"):
            return guessed
        d = _loc._load()
        folded = _loc._norm(text or "")
        explicit = []
        for name in _loc.OLD_DISTRICTS:
            key = _loc._norm(name)
            if re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", folded):
                explicit.append(name)
        wards = []
        for key, unit in d["ward_by_norm"].items():
            if _loc._shape_ok(key) and _loc._whole_phrase(key, folded) and not _loc.is_landmark_only(key):
                entry = d["unit_map"].get(key, {})
                wards.append((entry.get("origin") != cities.ward_origin(), -len(key), unit["name"], key))
        if wards:
            wards.sort(key=lambda item: (-int(item[0]), item[1], item[2], item[3]))
            result = _loc._levels_from_names(ward=wards[0][3] or wards[0][2])
            if len(set(explicit)) == 1:
                result["district"] = explicit[0]
            return result
        if len(set(explicit)) == 1:
            return {"district": explicit[0], "ward": None}
        street = _stable_catalog_street(text)
        if street:
            key = _loc._strip_road_prefix(_loc._norm(street))
            district = d["street_districts"].get(key)
            if district:
                return {"district": district, "ward": None}
    except Exception:
        pass
    return {"district": None, "ward": None}


def _pick_ambiguous_street(text, ambiguous):
    """DOANFIX R2: a road name shared by differently accented roads. The listing's own ward (or the
    wards of its district) picks the nearest one within 6 km; otherwise the words as written, low."""
    names, phrase = ambiguous[0]
    try:
        from geo import map_geo
        levels = _stable_area(text)
        catalog = map_geo.load_catalog()
        district = levels.get("district")
        # A district guessed from the road's own words (Phan Thanh -> Thanh Khe) is no evidence:
        # use it only when the post names it.
        if district and not re.search(r"(?<![a-z0-9])" + re.escape(_strip_accents(_norm(district))) + r"(?![a-z0-9])",
                                      _strip_accents(_norm(text))):
            district = None
        refs = map_geo._area_refs({"ward": levels.get("ward"), "district": district}, catalog)
        if refs:
            best = None
            for entry in catalog.get("streets", []):
                if entry.get("name") not in names or not map_geo._point(entry):
                    continue
                dist = min(map_geo._distance(map_geo._point(entry), r) for r in refs)
                if best is None or (dist, entry["name"]) < best:
                    best = (dist, entry["name"])
            if best is not None and best[0] <= map_geo.CLUSTER_PICK_MAX_M:
                return best[1], "medium"
    except Exception:
        pass
    return " ".join(str(phrase).split()).title(), "low"


def parse_street(text):
    """Extract street name from English/Vietnamese listings.

    First tries the real 3682-street catalog (high confidence), then falls
    back to regex extraction for unlisted streets.
    Returns street name or None.
    """
    # 1. Prefer a street explicitly introduced by an address/location label.
    # Looking up the whole post lets unrelated catalog names win.
    ambiguous = []
    try:
        explicit = re.finditer(
            r"(?:location|address|street|road|đường|duong|địa chỉ|dia chi)\s*[:\-]?\s*"
            r"([^\n|;,]{3,100})", str(text or ""), re.I)
        for match in explicit:
            fragment = match.group(1)
            hit = _stable_catalog_street(fragment, allow_bare_area=True, ambiguous_out=ambiguous)
            if hit:
                folded_hit = _strip_accents(_norm(hit)).strip()
                try:
                    from geo import locations as _loc
                    data = _loc._load()
                    hit_key = _loc._strip_road_prefix(_loc._norm(hit))
                    area_name = (hit_key in data.get("ward_by_norm", {})
                                 or hit_key in data.get("legacy_by_norm", {}))
                    if area_name:
                        folded_text = _strip_accents(_norm(text))
                        occurrences = re.finditer(
                            r"(?<![a-z0-9])" + re.escape(folded_hit) + r"(?![a-z0-9])",
                            folded_text)
                        if not any(_area_name_is_written_as_street(
                                folded_text, item.start(), item.end()) for item in occurrences):
                            continue
                except Exception:
                    continue
                if folded_hit not in _blocked_place_words():
                    return hit, "high"
    except Exception:
        pass
    if ambiguous:
        return _pick_ambiguous_street(text, ambiguous)
    # Some real posts use a short road name that is not in the catalog.  Keep
    # this fallback tied to an address cue; a bare ``near X`` is only a
    # landmark and must not become the property's street.
    direct_road = re.search(
        r"(?:mặt\s+tiền|mat\s+tien|địa\s+chỉ|dia\s+chi|vị\s+trí|vi\s+tri|address|location)"
        r"[^\n]{0,18}?\b(?:đường|duong|street|road)[ \t]+"
        r"(?!vào\b|vao\b)([A-Za-zÀ-ỹ0-9]+(?:[ \t]+[A-Za-zÀ-ỹ0-9]+){0,2})",
        str(text or ""), re.I)
    if direct_road:
        candidate = direct_road.group(1).strip()
        candidate = re.split(r"\s+(?:gần|gan|near|cách|cach|sát|sat|quận|quan|phường|phuong)\b|[,;|]", candidate, maxsplit=1, flags=re.I)[0].strip()
        if len(candidate) >= 3 and candidate.casefold() not in {"khu", "vao"}:
            return candidate, "medium"

    # 2. A catalog street is reliable only in an address/location context.
    # Searching every capitalized phrase in the whole post turns ordinary
    # phrases such as ``Bath House`` into a street.
    try:
        from geo import locations as _loc
        hit = _stable_catalog_street(text, ambiguous_out=ambiguous)
        if not hit and ambiguous:
            return _pick_ambiguous_street(text, ambiguous)
        if hit:
            folded_hit = _strip_accents(_norm(hit)).strip()
            core = _strip_accents(_norm(_loc._strip_road_prefix(hit))).strip()
            folded_text = _strip_accents(_norm(text)).strip()
            occurrences = list(re.finditer(r"(?<![a-z0-9])" + re.escape(core) + r"(?![a-z0-9])", folded_text))
            if occurrences and all(re.search(r"(?:near|gan|cach|sat|song song|parallel|close to|view)\s*$", folded_text[max(0, m.start()-36):m.start()]) for m in occurrences):
                hit = None
        if hit:
            blocked = {
                *(_strip_accents(_norm(x)).strip() for x in DISTRICTS),
                *cities.all_folded_districts(),
                *_blocked_place_words(),
            }
            if (folded_hit not in blocked
                    and folded_hit not in {"duong vao", "vao"}
                    and not re.search(r"\b(?:bath|beds?|house|apartment|home office|comfortable)\b", folded_hit)):
                return hit, "high"
    except Exception:
        pass
    # 3. Regex fallback (existing logic)
    # "Location: 630 Vo Nguyen Giap St, Son Tra" or "Address: ..."
    m = re.search(
        r"(?:location|address|địa chỉ|dia chi)\s*:\s*"
        r"(?:\d+\s+)?([A-Za-zÀ-ỹ][A-Za-zÀ-ỹ\s]+?)"
        r"(?:\s+(?:st|street|str|đường|duong))?",
        text, re.I)
    if m and re.search(r"(?:location|address|địa chỉ|dia chi)\s*:", text, re.I):
        street = m.group(1).strip().rstrip(",")
        # Don't return if it's just a number or too short
        if len(street) >= 4 and re.search(r"[a-zA-ZÀ-ỹ]", street) and not _is_room_words(street):
            return street, "medium"
    # "630 Vo Nguyen Giap" pattern: number + capitalized words
    m = re.search(r"\b\d{1,4}\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b", text)
    if m and not _is_room_words(m.group(1)):
        return m.group(1).strip(), "low"
    return None, None


_FLOOR_COUNT_HOUSE = re.compile(r"(?i)\bnh[àa]\s*\d+\s*t[ầa]ng\b")
_ROOM_WORDS = re.compile(r"(?i)\b(?:(?:bed|bath)rooms?|beds?|br|wc|king|queen)\b")


def _is_room_words(candidate):
    """English room words (4 King Bedrooms, 2 BR...) describe the home, they are not a street."""
    return bool(_ROOM_WORDS.search(_strip_accents(str(candidate or ""))))


def parse_building(text):
    # FIXPACK (c3): "Nhà 3 tầng" is the house's floor count; the OSM catalog has buildings
    # named "Nhà 2", "Nhà 3" that must not match it.
    text = _FLOOR_COUNT_HOUSE.sub(" ", str(text or ""))
    # Preserve explicit all-caps project tokens before catalog fuzzy matching
    # can shorten them to a generic catalog hit such as "Tower".
    m = re.search(r"\b(?:căn|can|toà|toa)\s+([A-Z][A-Z0-9-]{2,})\b", str(text or ""))
    if m:
        return m.group(1), "high"
    # catalog first: names + aliases, accent-insensitive (Khanh's curated list)
    try:
        from geo import buildings as _bld
        entry = _bld.find_home_building(text)
        if entry:
            return entry["name"], "high"
    except Exception:
        pass
    # fallback: legacy hardcoded list
    t = _norm(text)
    for b in BUILDINGS:
        bl = b.lower()
        pos = t.find(bl)
        while pos >= 0:
            try:
                near = _bld.is_near_prefix(t[:pos])
            except Exception:
                near = False
            if not near:
                # canonicalise Muong Thanh spelling
                if bl in ("muong thanh",):
                    return "Mường Thanh", "high"
                return b, "high"
            pos = t.find(bl, pos + 1)
    # Imported posts often use an all-caps project name not present in the
    # catalog (for example ``căn SIM-TOWER-E2E``).  Keep this narrow so
    # ordinary "căn hộ" does not become a building.
    m = re.search(r"\b(?:căn|can|toà|toa)\s+([A-Z][A-Z0-9-]{2,})\b", str(text or ""))
    if m:
        return m.group(1), "medium"
    named = _open_tower_name(text)
    if named:
        return named, "medium"
    return None, None


# MGFIX 14/12: staging 15/12, "2PN Mỹ Khê Tower" gave no building (the catalog has no such name). A written
# "<Capitalised words> Tower" is a building name by itself; it is read only when it is not a place the post says
# it is NEAR, and only for the word Tower (Plaza / Residence read as generic words too often).
_OPEN_TOWER = re.compile(r"(?<![\wÀ-ỹ])((?:[A-ZÀ-ỸĐ][a-zà-ỹđ0-9]+\s+){1,3}Towers?)(?![\wÀ-ỹ])")


def _open_tower_name(text):
    text = str(text or "")
    for m in _OPEN_TOWER.finditer(text):
        try:
            from geo import buildings as _bld
            if _bld.is_near_prefix(text[:m.start()]):
                continue
        except Exception:
            pass
        return re.sub(r"\s+", " ", m.group(1)).strip()
    return None


def parse_building_entry(text):
    """Catalog entry for a building mention (for location auto-fill)."""
    try:
        from geo import buildings as _bld
        return _bld.find_home_building(text)
    except Exception:
        return None


_UNIT_MONEY_AFTER = re.compile(
    r"\s*(?:đ|d|vnd|vnđ|usd|\$|k|tr|triệu|trieu|mil|mln|million|m|m²|m2|km|/kwh|kwh|/số|/khối|/m3|"
    r"/tháng|tháng|/month|months?|/người)(?![a-zà-ỹ0-9])")
_UNIT_PRICE_BEFORE = re.compile(
    r"(?<![a-zà-ỹ0-9])(?:giá|gia|price|rent|from|từ|cọc|coc|deposit|điện|dien|nước|nuoc|phí|zalo|lh|hđ|"
    r"lease|term|budget)(?![a-zà-ỹ0-9])|\+84")


def _unit_candidate_bad(low, start, end):
    """PARSER5: True when text[start:end] (lower-cased `low`) is not a unit number."""
    after = low[end:]
    if re.match(r"\d|[.,\-–]\d", after):
        return True  # piece of a longer number (4.800.000, 32-992-1914, 13,5-14,5)
    if re.search(r"\d[.,\-–]$", low[max(0, start - 2):start]):
        return True  # tail of a longer number
    if _UNIT_MONEY_AFTER.match(after):
        return True
    before = low[max(0, start - 15):start]
    before = re.sub(r"for\s+rent", " ", before)
    return bool(_UNIT_PRICE_BEFORE.search(before))


_FLOOR_WORD = re.compile(r"(tầng|lầu|tang|lau)\s*(\d+)")
_FLOOR_COUNT_BEFORE = re.compile(r"(?<![\w.,/])\d{1,2}(?:[.,]5)?\s*$")
_FLOOR_MONEY_AFTER = re.compile(r"\s*(?:%|tr\b|trieu|triệu|k\b|lan\b|lần|nghin|ngàn|ngan)")
_FLOOR_TIME_AFTER = re.compile(r"\s*(?:nam|năm|thang|tháng|ngay|ngày|tuan|tuần)\b")
_FLOOR_LIST_AFTER = re.compile(r"\s*[+&]\s*\d")
# TAIL4: a whole house described floor by floor ("Tầng 1: phòng khách, bếp / Tầng 2: 2 phòng ngủ")
_FLOOR_HOUSE_FUNC = re.compile(
    r"(?:phòng khách|phong khach|p\.?\s*khách|pk\b|bếp|bep|sân|san\b|wc|toilet|vệ sinh|ve sinh|gara|garage|"
    r"mặt bằng|mat bang|phòng thờ|phong tho|kho\b|để xe|de xe|hồ bơi|ban công|giặt|phơi)")
_FLOOR_BREAKDOWN = re.compile(
    r"(?<![\w])(?:tầng|lầu|tang|lau)\s*(?:\d{1,2}(?:\s*[,–\-&]\s*\d{1,2})*|trệt|tret|lửng|lung|thượng|thuong|hầm|ham)"
    r"\s*(?:[:：]|gồm\b|gom\b)")
_FLOOR_RANGE_AFTER = re.compile(r"\s*(?:đến|tới|den|toi)\s*(?:tầng|lầu|tang|lau)?\s*\d")
_FLOOR_COLON_AFTER = re.compile(r"\s*[:：]\s*(?:[-•*]\s*)?(?:\d+\s*)?")


def _floor_number(t):
    """READFIX4: floor of the home from tầng/lầu/tang/lau N; a bare 1-2 digit number right before
    the word is the building's floor count, not the home's floor. TAIL4: a post that describes a
    house floor by floor has no single floor."""
    if len(_FLOOR_BREAKDOWN.findall(t)) >= 2:
        return None
    for m in _FLOOR_WORD.finditer(t):
        word = m.group(1)
        if m.start() > 0 and re.match(r"\w", t[m.start() - 1]):
            continue
        if _FLOOR_COUNT_BEFORE.search(t[max(0, m.start() - 8):m.start()]):
            continue
        rest = t[m.end():m.end() + 12]
        if word != "tầng" and _FLOOR_LIST_AFTER.match(rest):
            continue
        if word == "tang" and _FLOOR_MONEY_AFTER.match(rest):
            continue
        if word == "lau" and _FLOOR_TIME_AFTER.match(rest):
            continue
        after = t[m.end():m.end() + 40]
        mc = _FLOOR_COLON_AFTER.match(after)
        if mc and _FLOOR_HOUSE_FUNC.match(after[mc.end():]):
            continue
        if _FLOOR_RANGE_AFTER.match(after) or re.search(r"(?:từ|tu|đến|den|tới|toi)\s*$", t[max(0, m.start() - 6):m.start()]):
            continue
        return int(m.group(2))
    return None


def parse_floor_unit(text):
    t = _norm(text)
    floor, unit = None, None
    floor = _floor_number(t)
    # unit codes like B12.04, P308, 401, A-12-05
    # PARSER5: take the first candidate that is not a piece of a longer number, money, phone or
    # a room-count / price token after "căn/phòng".
    low = text.lower()
    iso_hit = False
    for m in re.finditer(r"(?<![./])\b([A-Z]?\d{1,2}[.\-]\d{2,4})\b", text.upper()):
        if _unit_candidate_bad(low, m.start(1), m.end(1)):
            continue
        # The tail of an ISO availability date also looks like a unit.
        iso = re.search(r"\b\d{4}-\d{2}-\d{2}\b", text)
        if iso and iso.start() <= m.start() and m.end() <= iso.end():
            iso_hit = True
            continue
        unit = m.group(1)
        break
    if unit is None and not iso_hit:
        for m in re.finditer(r"(?:căn|can|phòng|phong)\s+([A-Z0-9.\-]{2,8})", text, re.I):
            v = m.group(1)
            if not re.search(r"\d", v):
                continue
            if re.fullmatch(r"(?i)\d+(?:PN|PH|PHONG|TR|WC|BR|K|M2)", v):
                continue
            if _unit_candidate_bad(low, m.start(1), m.end(1)):
                continue
            unit = v.upper()
            break
    return floor, unit


def _strip_price_table_ad(folded):
    """MATCHFIX1: drop a broker's "available apartments" price list (to the end of the post)."""
    cut = re.search(r"\b(?:list\s+of\s+available\s+apartments?|available\s+apartments?\s+list|"
                    r"danh\s+sach\s+can\s+ho\s+(?:dang\s+)?(?:co\s+san|trong))\b", folded)
    if cut:
        folded = folded[:cut.start()]
    return folded


_MULTI_BED = re.compile(r"\b(?:[2-9]|1\d)\s*[- ]?\s*(?:bedrooms?|bed\s*rooms?|bdrs?|br|pn|phong\s+ngu)\b")
_BED_ITEM = r"(?:\d+\s*[- ]?\s*(?:bedrooms?|bed\s*rooms?|bdrs?|br|pn|phong\s+ngu)|\d+)"
# MATCHFIX1b: "Studio, 1PN, " right before a 2+ bedroom mention is a unit-type list, not the size of this home.
_STUDIO_LIST_BEFORE = re.compile(
    r"\bstudios?\b[\s,/|;&+\-]*(?:(?:and|va|or|hoac)\s*)?(?:" + _BED_ITEM + r"[\s,/|;&+\-]*(?:(?:and|va|or|hoac)\s*)?)*$")
# "Building also has 2 bedroom units": a sentence about the building's other units.
_BUILDING_OTHER_BEFORE = re.compile(
    r"(?:\balso\s+(?:has|have|offers?|available)|"
    r"\b(?:building|tower|project|complex|toa\s+nha|du\s+an)\s+(?:also\s+|still\s+)?(?:has|have|offers?|provides?|co\s+(?:ca)?)"
    r")\s+(?:\w+\s+){0,2}$")
# LO2RED: the same studio-led unit-type list written one option per line
# ("• Studio: 6 căn | 7.5tr\n• 1PN: ...\n• 2PN: 4 căn | 14tr", holdout grp:28524177797235757).
_STUDIO_ITEM_LINE = re.compile(r"(?m)^[^\w\n]*studios?\b")
_ITEM_HEAD = re.compile(r"[^\w\n]*")


def _own_multi_bedroom(descriptive):
    """MATCHFIX1b: True when a 2+ bedroom count describes THIS home.  A count inside a unit-type
    list that starts with the word studio (on one line, or one option per line), or inside a sentence
    about the building's other units, does not make the home a non-studio."""
    studio_item = _STUDIO_ITEM_LINE.search(descriptive)
    for m in _MULTI_BED.finditer(descriptive):
        before = descriptive[max(0, m.start() - 45):m.start()]
        if _STUDIO_LIST_BEFORE.search(before) or _BUILDING_OTHER_BEFORE.search(before):
            continue
        line_head = descriptive[descriptive.rfind("\n", 0, m.start()) + 1:m.start()]
        if studio_item and studio_item.start() < m.start() and _ITEM_HEAD.fullmatch(line_head):
            continue
        return True
    return False


def parse_property_type(text, skip_negated_studio=False, listing=False):
    if listing:
        # Contact and marketing tokens are not descriptions of the home.
        visible_text = re.sub(r"(?i)(?<!\w)#villa\b", " villa ", str(text or ""))
        visible = re.sub(
            r"(?i)(?:https?://|www\.|t\.me/)[^\s]+|(?<!\w)[@#][\w_]+",
            " ", visible_text)
        raw = _norm(visible)
        folded = _strip_accents(raw).lower()

        # Cross-promotions and nearby area names do not describe this home.
        descriptive = re.sub(
            r"(?im)^\s*(?:see also|our listings?)\s*:.*$|"
            r"\briverside\s+villa\s+area\b|\bvilla\s+area\b|"
            r"\bkhu\s+biet\s+thu\b(?:\s+ven\s+song)?",
            " ", folded)

        # MATCHFIX1: a broker's advert price table ("List of available apartments ... Studio: < 10M")
        # lists other homes; it does not describe this one.
        descriptive = _strip_price_table_ad(descriptive)
        # "a house, villa or apartment in Da Nang" is a search pitch, not this home's type.
        descriptive_with_pitch = descriptive
        descriptive = re.sub(
            r"\b(?:house|villa|apartment|studio)s?\s*(?:,|/)\s*(?:house|villa|apartment|studio)s?\s*"
            r"(?:,|/|or|and)\s*(?:an?\s+)?(?:house|villa|apartment|studio)s?\b", " ", descriptive)
        studio = bool(re.search(r"\bstudios?\b", descriptive))
        # A stated 2+ bedroom count is not a studio ("2-bedroom home ... Studio" in a footer).
        if studio and _own_multi_bedroom(descriptive):
            studio = False
        if studio and not (skip_negated_studio and
                           (studio_negated(visible) or _studio_is_business(folded))):
            return "studio", "medium"

        # A villa is more specific than a generic Vietnamese house heading.
        if re.search(r"\bvillas?\b|\bbiet\s+thu\b", descriptive):
            return "villa", "medium"

        # English house is deliberately phrase-based: compounds such as
        # coffee house, guest house, warehouse and penthouse say nothing
        # about the advertised property type.
        house_text = re.sub(
            r"\b(?:coffee|guest|bath)\s+house\b|\bhouse\s+rules?\b|"
            r"\bof\s+the\s+house\b|\bwarehouse\b|\bhousekeeping\b|\bpenthouse\b",
            " ", descriptive)
        strong_house = re.search(
            r"\b(?:whole|entire|private|rental|garden|new|brand\s*-?\s*new)\s+house\b|"
            r"\bhouse\s+(?:for\s+)?(?:rent|lease)\b|"
            r"\b(?:townhouse|town\s+house)\b|"
            r"\b\d+\s*[- ]?\s*(?:story|storey)(?:\s+\w+){0,2}\s+house\b|"
            r"\b\d+\s*[- ]?\s*(?:bedrooms?|bdrs?|br|beds?|baths?)\s+house\b|"
            r"\bhouse\b[^\n]{0,40}\bfor\s+(?:rent|lease)\b",
            house_text)
        apartment = re.search(r"\b(?:can\s+ho|chung\s+cu|apartments?)\b", descriptive_with_pitch)
        alternative_house = re.search(
            r"\bapartment\s+or\s+(?:an?\s+)?(?:whole|entire)\s+house\b",
            descriptive)
        if strong_house and not (apartment and alternative_house):
            return "house", "medium"

        # Keep the legacy Vietnamese types, but only as words and only after
        # removing the common non-property compounds.
        vietnamese = re.sub(
            r"\b(?:nha\s+hang|toa\s+nha|nha\s+(?:ve\s+sinh|bep|xe|tam|thuoc|tre))\b|"
            r"\b(?:xem|nhan|chu)\s+nha\b|"
            r"\bphong\s+(?:ngu|khach|tam)\b", " ", folded)
        strong_vietnamese_house = re.search(
            r"\b(?:cho\s+thue\s+nha|nha\s+nguyen\s+can|nha\s+pho)\b",
            vietnamese)
        if strong_vietnamese_house:
            return "house", "medium"
        if apartment:
            return "apartment", "medium"
        if re.search(r"\bnha\b", vietnamese):
            return "house", "medium"
        if re.search(r"\bphong\s+tro\b|\bcho\s+thue\s+phong\b|(?:^|\n)\s*phong\s+[a-z]?\d+\b",
                     vietnamese):
            return "room", "medium"
        return None, None

    t = _norm(text)
    for key, val in PROPERTY_TYPES.items():
        if key == "studio" and skip_negated_studio:
            folded = _strip_accents(str(text or "")).lower()
            if studio_negated(text) or _studio_is_business(folded):
                continue
        if key in t:
            return val, "medium"
    return None, None


def parse_alley(text):
    """Read an explicit frontage or alley class, rejecting ambiguous evidence."""
    folded = _strip_accents(_norm(text)).lower()
    table = listing_codes.CODE_TABLE.get("alley_info", {})
    found = set()

    def add(code, match):
        if code not in table:
            return
        before = folded[max(0, match.start() - 40):match.start()]
        after = folded[match.end():match.end() + 32]
        negated_before = re.search(
            r"\b(?:khong|ko|chang|not|no)(?:\s+\w+){0,2}\s*$", before)
        negated_after = re.match(
            r"\W*(?:(?:khong|ko)\s+vao\s+duoc|can(?:no|')?t\b|cannot\b)", after)
        if not negated_before and not negated_after:
            found.add(code)

    proximity = r"\b(?:gan|cach|sat|near|close\s+to)(?:\s+\w+){0,2}\s*$"
    frontage_measure = (
        r"\bmat\s+tien(?:\s+(?:rong|ngang))?\s+\d+(?:[.,]\d+)?\s*m\b|"
        r"\bngang\s+mat\s+tien\b[^\n,;.]{0,24}\d+(?:[.,]\d+)?\s*m\b|"
        r"\b\d+(?:[.,]\d+)?\s*m\s+frontage\b")
    measurement_spans = [m.span() for m in re.finditer(frontage_measure, folded)]
    frontage_patterns = (
        r"\bmat\s+(?:tien|duong)\b",
        r"\bfrontage\s+house\b",
        r"\bfrontage(?:\s+\w+){0,5}\s+street\b",
        r"\bstreet\s+front\b",
    )
    for pattern in frontage_patterns:
        for match in re.finditer(pattern, folded):
            if any(start <= match.start() and match.end() <= end
                   for start, end in measurement_spans):
                continue
            before = folded[max(0, match.start() - 35):match.start()]
            if re.search(proximity, before):
                continue
            add("frontage", match)

    car_patterns = (
        r"\b(?:kiet|hem|ngo)\b(?:\W+\w+){0,2}?\W+(?:o\s*to|oto|xe\s+hoi)\b",
        r"\b(?:o\s*to|oto|xe\s+hoi)\s+(?:vao\s+tan\s+(?:noi|nha)|do\s+cua|dau\s+cua|vao\s+duoc)\b",
        r"\bcar(?:-|\s+)accessible\s+alley\b",
        r"\bcar\s+alley\b",
    )
    moto_patterns = (
        r"\b(?:kiet|hem|ngo)\b(?:\W+\w+){0,2}?\W+xe\s+may\b",
        r"\b(?:motorbike|scooter)\s+alley\b",
    )
    for code, patterns in (("car_alley", car_patterns),
                           ("moto_alley", moto_patterns)):
        for pattern in patterns:
            for match in re.finditer(pattern, folded):
                add(code, match)

    if len(found) != 1:
        return None, None
    return next(iter(found)), "high"


def parse_furnishing(text):
    t = _norm(_ascii_digits(text))
    folded = _strip_accents(t)
    if re.search(r"fully\s+furnished|full\s*(?:noi\s*that|nt|furnish)|noi\s*that\s+(?:day\s+du|cao\s+cap)|day\s+du\s+noi\s*that|hoan\s+thien\s+noi\s*that", folded):
        return "full", "high"
    if re.search(r"noi\s*that\s+co\s*ban|basic\s+furnish", folded):
        return "basic", "medium"
    if re.search(r"khong\s+noi\s*that|noi\s*that\s*:\s*khong|unfurnish|ban\s+giao\s+tho|nha\s+trong\s+khong\s+noi\s*that", folded):
        return "empty", "medium"
    return None, None


def _parse_pet_legacy(text):
    t = _norm(text)
    folded = re.sub(r"\bdogs?\b", "__dog__", t, flags=re.IGNORECASE)
    folded = re.sub(r"\bcats?\b", "__cat__", folded, flags=re.IGNORECASE)
    folded = folded.replace("ch\u00f3", "__dog__").replace("m\u00e8o", "__cat__")
    folded = _strip_accents(folded).lower()
    folded = re.sub(r"\b(?:dog|cat)\b", "__not_animal__", folded)
    pet_term = r"(?:pets?|thu\s*cung|vat\s*nuoi|dong\s*vat)"
    # Vietnamese chó/mèo and English dog/cat are pet words; English dog/cat
    # are protected as whole words before accent folding, and any unprotected
    # folded cat/dog token is discarded so Vietnamese cát never matches.
    # Folded ``cho`` still needs the existing collocation guard.
    animal = rf"(?:{pet_term}|__dog__|__cat__|dog|cat)"
    if re.search(rf"\b(?:chua\s*ro\s+(?:ve\s+)?{pet_term}|hoi\s*chu\s*nha\s+(?:ve\s+)?{pet_term}|{pet_term}\s+(?:hoi\s*chu\s*nha|thuong\s*luong|negotiable)|{pet_term}\s+(?:on\s+request|subject\s+to\s+approval)|{pet_term}\s+approval\s+on\s+request|{pet_term}\s+allowed\s+subject\s+to\s+approval)\b", folded):
        return "ask", "medium"
    if re.search(rf"(?:\bno[- \t]+{animal}(?![ \t]+(?:extra[ \t]+)?fee\b)\b|\b{animal}\s+(?:are\s+)?not\s+(?:allowed|accepted)\b|\bnot\s+{pet_term}\s+friendly\b|\b{pet_term}\s*:\s*(?:no(?!\s+extra\s+fee\b)|khong|not\s+allowed)\b|\b(?:do\s+not|don't)\s+accept\s+{animal}\b|\b(?:khong|ko|k)\s+(?:duoc\s+)?(?:cho\s+)?nuoi\s+{animal}\b|\b(?:khong|ko|k)\s+{animal}\b|\bkhong\s+duoc\s+phep\s+(?:nuoi\s+)?{animal}\b|\bkhong\s+cho\s+phep\s+(?:nuoi\s+)?{animal}\b|\bkhong\s+(?:nhan|chap\s*nhan)\s+(?:(?:khach\s+)?(?:co|nuoi)\s+)?{animal}\b|\bkhong\s+cho\s+(?:phep\s+)?{animal}\b|\bcam\s+(?:nuoi\s+)?{animal}\b|\b{pet_term}\s+(?:khong\s+duoc\s+phep|khong)(?!\s+(?:van\s+de|sao|gioi\s+han|phu\s+thu)\b)\b|\bkhong\s+co\s+{pet_term}\b|\bkhong\s+{animal}(?!\s+(?:van\s+de|sao|gioi\s+han|phu\s+thu)\b)\b)", folded):
        return "not_allowed", "high"
    # NONUOI (Khanh 19/11, option A): "Khong nuoi" that ENDS its clause (no object) is the usual short way to say
    # no pets.  Real RID: 17 posts say "khong nuoi", all with "thu cung"; the bare form is read only when
    # nothing follows it, so "khong nuoi duoc cay" / "khong nuoi ga" stay unread.
    if re.search(r"\b(?:khong|ko|k)[ \t]+(?:cho[ \t]+)?nuoi(?:[ \t]+thu)?[ \t]*(?:$|[.,;:!|\u2022\-\u2013/)])",
                 folded, re.M):
        return "not_allowed", "medium"
    policy = r"(?:ok(?:ay|e|ey)?|allowed|allow(?:ed)?|welcome|friendly|accept(?:ed)?|receive|cho\s*nuoi|nhan(?:\s+khach)?\s+nuoi|chap\s*nhan|duoc\s+phep|than\s*thien)"
    if re.search(rf"\bsmall\s*{animal}(?:\s+{policy})?\b|\b{animal}\s+nho\b", folded):
        return "small_only", "medium"
    if re.search(rf"\bsmall\s*{animal}\b", folded) and re.search(rf"\b{policy}\b", folded):
        return "small_only", "medium"
    if re.search(rf"\b{pet_term}[-\s]+friendly\b", folded):
        return "allowed", "medium"
    if re.search(rf"\b{policy}\s+{animal}\b|\bthan\s+thien\s+(?:voi\s+)?{animal}\b|\bchao\s+don\s+{animal}\b|\bco\s+the\s+nuoi\s+{animal}\b|\b{animal}[-\s]+(?:are\s+)?{policy}\b|\b{animal}\s+(?:thoai\s+mai)\b|\b{pet_term}\s*:\s*(?:yes|co|allowed)\b|\b{pet_term}\s+no\s+problem\b|\b(?:duoc\s+(?:phep\s+)?nuoi|cho\s*phep(?:\s+nuoi)?|cho\s*nuoi|co\s*nuoi|(?:chap\s*nhan|nhan))\s+{animal}\b", folded):
        return "allowed", "high"
    return None, None


def parse_pet(text):
    """Read pet policy text; all bot, web, and paste paths use this reader."""
    t = _norm(text).replace("\u00a0", " ").replace("*", "")
    folded = re.sub(r"\bdogs?\b", "__dog__", t, flags=re.IGNORECASE)
    folded = re.sub(r"\bcats?\b", "__cat__", folded, flags=re.IGNORECASE)
    folded = folded.replace("chó", "__dog__").replace("mèo", "__cat__")
    folded = _strip_accents(folded).lower()
    folded = re.sub(r"\b(?:dog|cat)\b", "__not_animal__", folded)
    pet_term = r"(?:pets?|thu\s*cung|vat\s*nuoi|dong\s*vat)"
    animal = rf"(?:{pet_term}|__dog__|__cat__|dog|cat)"
    fee = r"(?:fees|fee|charge|surcharge|deposit|phi|phu\s+thu|coc)"
    amount = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+[ \t]*(?:k|tr|vnd|d|months?|month|thang|nam)\b|\b(?:one|two|a|half|mot|hai|nua)(?:[ \t]+hundred)?[ \t]+(?:months?|month|thang|nam|k)\b|\bhalf[ \t]+a[ \t]+(?:months?|month|thang|nam)\b)"

    if re.search(rf"\bnot[ \t\r\n]+{pet_term}[ \t-]+(?:friend[ \t-]+ly|friendl|fr)\b", folded):
        return "not_allowed", "high"

    # Preserve the existing negation precedence, including negation around a
    # newly recognised fee/consideration/friendly phrase.
    legacy = _parse_pet_legacy(folded)
    if legacy[0] == "ask":
        return legacy
    negated = legacy
    cost_with_amount = re.search(
        rf"\b(?:no|without)[ \t]+{pet_term}[ \t]+(?P<cost>{fee})(?P<tail>[^\r\n]*)",
        folded,
    )
    if cost_with_amount:
        tail = cost_with_amount.group("tail")
        same_line_amount = bool(re.search(amount, tail))
        if (re.fullmatch(r"fee", cost_with_amount.group("cost"))
                and not same_line_amount and re.search(r"[\d+]", tail)):
            return None, None
        remainder = folded[cost_with_amount.end():]
        colon_next_line_amount = bool(
            re.search(rf"^[ \t]*:[ \t]*\r?\n[ \t]*{amount}(?:[^\r\n]*)(?:\r?\n|$)", tail + remainder)
        )
        if same_line_amount or colon_next_line_amount:
            cost = cost_with_amount.group("cost")
            if not re.fullmatch(r"fee", cost):
                return "not_allowed", "high"
            phrase_end = cost_with_amount.start("tail")
            masked = folded[:cost_with_amount.start()] + " " + folded[phrase_end:]
            if _parse_pet_legacy(masked)[0] == "not_allowed":
                return "not_allowed", "high"
            return None, None
    if negated[0] == "not_allowed":
        if re.search(rf"\b(?:no|without)[ \t]+{pet_term}[ \t]+{fee}(?![^\r\n]*[\d+])", folded):
            without_amount = re.sub(rf"\b(?:no|without)[ \t]+{pet_term}[ \t]+{fee}(?![^\r\n]*[\d+])", " pet_fee_marker ", folded)
            if _parse_pet_legacy(without_amount)[0] != "not_allowed":
                folded = without_amount
            else:
                return "not_allowed", "high"
        else:
            return "not_allowed", "high"

    policy = r"(?:ok(?:ay|e|ey)?|allowed|allow(?:ed)?|welcome|friendly|accept(?:ed)?|receive|cho\s*nuoi|nhan(?:\s+khach)?\s+nuoi|chap\s*nhan|duoc\s+phep|than\s*thien)"
    small_pet = rf"\bsmall(?:[ \t]*(?:,|and|&)[ \t]+\w+)?[ \t]+{animal}\b"
    if re.search(rf"{small_pet}(?:\s+(?:are\s+)?(?:welcome|ok(?:ay)?|allowed|accepted))?\b|\b{animal}\s+nho\b", folded):
        return "small_only", "medium"
    if re.search(rf"\b(?:accept(?:s|ed|ing)?|allow(?:s|ed|ing)?|welcome)\s+{small_pet[2:]}", folded):
        return "small_only", "medium"

    # A negated consideration phrase is never an ask.
    if re.search(rf"\b{animal}[ \t]+not[ \t]+consider|\b(?:do[ \t]+not|don't)[ \t]+consider[ \t]+{animal}\b|\b(?:khong|ko)[ \t]+xem[ \t]+xet[ \t]+{animal}\b", folded):
        return "not_allowed", "high"
    if re.search(rf"\b{animal}[ \t]+(?:(?:may|can|will|could|might)[ \t]+)?(?:be[ \t]+)?consider(?:ed|ing)?\b|\bconsider(?:s|ed|ing)?[ \t]+{animal}\b|\bxem[ \t]+xet[ \t]+{animal}\b|\b{animal}[ \t]+(?:(?:se|co[ \t]+the)[ \t]+)?(?:duoc[ \t]+)?xem[ \t]+xet\b", folded):
        return "ask", "medium"

    for line in folded.splitlines():
        if re.search(rf"\b{animal}\b\s+(?:for\s+)?{fee}\b|\b{fee}\b(?:\s+(?:for|nuoi|them))?\s+\b{animal}\b", line):
            return "allowed", "high"
        if re.search(rf"\b{animal}\b\s*:?\s*\+\s*{amount}", line):
            return "allowed", "high"

    if re.search(rf"\b{pet_term}[-\s]+friendly\b|\b{pet_term}[ \t-]+(?:friend[ \t-]+ly|friendl|fr)\b|\bthan(?:h)?[ \t-]+thien[ \t-]+(?:voi[ \t-]+)?{animal}\b", folded):
        return "allowed", "medium"
    if "pet_fee_marker" in folded:
        return "allowed", "medium"
    return _parse_pet_legacy(folded)


def parse_pet_answer(text):
    """Read a typed pet answer using the same domain rules as pasted text."""
    value = str(text or "").strip().lower()
    if value in {"allowed", "not_allowed", "small_only", "ask"}:
        return value
    folded = _strip_accents(_norm(value)).lower()
    short = {"cho": "allowed", "co": "allowed", "khong": "not_allowed",
             "thuong luong": "ask", "chua ro": "ask",
             "hoi chu nha": "ask"}
    if folded in short:
        return short[folded]
    return parse_pet(text)[0]


def parse_availability(text, listing=False):
    from db.listing_rules import occupied_until_date
    occupied_date = occupied_until_date(text)
    if occupied_date:
        return f"from {occupied_date}", "high"
    """Read availability without confusing ``trống`` with ``trong``."""
    raw = _norm(text)
    t = _strip_accents(raw).lower()
    answer = t.strip(" \t\r\n,.!?")
    if answer == "trong ngay":
        return "available", "high"
    if answer == "ngay":
        return "available", "high"
    if re.search(r"\btrống\s+(?:trong\s+)?(?:ngày|ngay)\b", raw):
        return "available", "high"
    if re.search(r"\b(?:don(?:\s+vao)?|vao\s+o)\s+(?:trong\s+)?ngay\b", t):
        return "available", "high"
    if any(word in t for word in ("available now", "available immediately", "available asap")):
        return "available", "high"
    date = r"(20\d{2}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)"

    def tail_word(value, end):
        # Split first, then remove punctuation from the first token.  This
        # keeps ``phòng,``/``căn.`` in the same unit class as the bare word.
        tail = value[end:].split()
        return tail[0].strip(" \t\r\n,.;:!?)]}") if tail else ""

    m = re.search(r"(?:con trong|san sang|trong|don vao|vao o)\s+tu\s+(?:ngay\s+)?" + date, t)
    if m and tail_word(t, m.end()) not in {"phong", "tang", "thang", "khu", "can"}:
        return f"from {m.group(1)}", "high"
    m = re.search(r"\btrống\s+" + date, raw)
    if m and tail_word(raw, m.end()) not in {"phòng", "tầng", "tháng", "khu", "căn"}:
        return f"from {m.group(1)}", "high"
    m = re.search(r"(?:con trong|san sang|trong|don vao|vao o)\s+tu\s+dau\s+thang\s+(\d{1,2})", t)
    if m:
        return f"from 1/{m.group(1)}", "high"
    m = re.search(r"\btrống\s+đầu\s+tháng\s+(\d{1,2})", raw)
    if m:
        return f"from 1/{m.group(1)}", "high"
    if re.search(r"\btrong\s+\d+\s*/\s*\d+\s+(?:phong|can|tang)\b.*\btrong\b", t):
        return "available", "high"
    if re.search(r"\b(?:con\s+)?trong\s+\d+\s*/\s*\d+\s+(?:phong|can|tang)\b", t):
        return None, None
    if "con trong" in t or "san sang" in t:
        return "available", "high"
    if listing:
        clean = re.sub(r"[*_]", "", t)
        m = re.search(r"\bavailable\s+from\s+(now|today)\b", clean)
        if m:
            return f"from {m.group(1)}", "high"
        month = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
                 r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
                 r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
        named_date = (rf"(?:{month}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s*,\s*\d{{4}})?|"
                      rf"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{month}(?:\s*,?\s*\d{{4}})?)")
        any_date = rf"(?:{date}|{named_date})"
        separator = r"(?:\s*[:\-]\s*|\s+)"
        anchors = (
            rf"\bavailable(?:\s+for\s+move[- ]?in\s+from|\s+from|\s+on)?{separator}({any_date})|"
            rf"\bready\s+to\s+move\s+in(?:\s+from|\s+on)?{separator}({any_date})|"
            rf"\bmove[- ]?in\s+date{separator}({any_date})|"
            rf"\b(?:vacant|free)\s+from{separator}({any_date})")
        m = re.search(anchors, clean)
        if m:
            return f"from {next(value for value in m.groups() if value)}", "high"
        # A bare month is meaningful only when the availability anchor says
        # "from"; this keeps "Available may vary" empty.
        m = re.search(rf"\b(?:available|vacant|free)\s+from{separator}({month})\b", clean)
        if m:
            return f"from {m.group(1)}", "medium"
    else:
        m = re.search(r"available\s+from\s+" + date, t)
        if m:
            return f"from {m.group(1)}", "high"
        m = re.search(r"available\s+from\s+([a-z0-9\s,/\-]{3,20})", t)
        if m:
            return f"from {m.group(1).strip()}", "medium"
    if re.fullmatch(r"dau\s+thang\s+\d{1,2}", answer):
        return f"from 1/{answer.removeprefix('dau thang ').strip()}", "high"
    if re.fullmatch(date, answer):
        return f"from {answer}", "high"
    return None, None


def parse_deposit_lease(text):
    clean = _strip_accents(_norm(text)).lower().replace(",", ".")
    out = {}
    deposit_values = set()
    def store(field, raw, confidence):
        value = float(raw)
        value = int(value) if value.is_integer() else value
        if field == "deposit_months" and 0 <= value <= 12:
            deposit_values.add(value)
            out[field] = (value, confidence)
        if field == "min_lease_months" and 1 <= value <= 60 and field not in out:
            out[field] = (value, confidence)

    # Stable first value for compact contract ranges (1-3-6, 3-6, 6–12).
    # The minimum is the shortest offered term, not the last number in the
    # phrase.
    compact_range = re.search(
        r"(?:hd|hop\s+dong|contract|lease|hợp\s+đồng)[^\n]{0,12}?"
        r"(\d+(?:\.\d+)?)\s*[-–—]\s*\d+(?:\s*[-–—]\s*\d+)?\s*"
        r"(?:thang|months?|mo|nam|years?)", clean)
    if compact_range:
        store("min_lease_months", compact_range.group(1), "high")
    # The source corpus also contains real Unicode en/em dashes.
    if "min_lease_months" not in out:
        unicode_range = re.search(
            r"(?:hd|hop\s+dong|contract|lease)[^\n]{0,16}?"
            r"(\d+(?:\.\d+)?)\s*[-–—]\s*\d+(?:\s*[-–—]\s*\d+)?\s*"
            r"(?:thang|months?|mo|nam|years?)", clean)
        if unicode_range:
            store("min_lease_months", unicode_range.group(1), "high")
    over_year = re.search(r"(?:contract|lease|hd|hop\s+dong)[^\n]{0,12}?>\s*1\s*(?:year|nam)", clean)
    if over_year:
        store("min_lease_months", 12, "high")

    # The corpus uses both label-first and number-first English forms, plus
    # Vietnamese shorthand where ``t``/``th`` means month.
    deposit = re.search(r"(?:coc|dat\s+coc|deposit|security\s+deposit)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo|tt|t|th)\b", clean)
    if deposit:
        store("deposit_months", deposit.group(1), "high")
    number_first = re.search(r"(\d+(?:\.\d+)?)\s*(?:-\s*)?(?:month|months|thang|mo|t|th)\s*(?:security\s+)?deposit\b", clean)
    if number_first:
        store("deposit_months", number_first.group(1), "high")
    bare_deposit = re.search(r"\b(?:coc|deposit)\s*[:=]?\s*(\d+(?:\.\d+)?)(?!\s*(?:tr|trieu|million|m|k|vnd))\b", clean)
    if bare_deposit:
        store("deposit_months", bare_deposit.group(1), "high")
    shorthand = re.search(r"\bcoc\s*(\d+(?:\.\d+)?)\s*(?:tt|thanh\s+toan)\b", clean)
    if shorthand:
        store("deposit_months", shorthand.group(1), "high")
    labelled_month = re.search(r"\bcoc\b[^\n]{0,18}?\b(\d+(?:\.\d+)?)\s*thang\b", clean)
    if labelled_month:
        store("deposit_months", labelled_month.group(1), "high")
    payment_phrase = re.search(r"deposit\s*(\d+(?:\.\d+)?)\s*[-–—]\s*pay\s*\d+", clean)
    if payment_phrase:
        store("deposit_months", payment_phrase.group(1), "high")
    if re.search(r"\bkhong\s+coc\b", clean):
        out["deposit_months"] = (0, "high")
    half = re.search(r"\b(?:coc|dat\s+coc)\s*(nua|1\s+thang\s+ruoi)\b", clean)
    if half:
        out["deposit_months"] = (0.5 if half.group(1) == "nua" else 1.5, "high")

    range_months = re.search(r"(\d+(?:\.\d+)?)\s*thang\s*[-–—]\s*(\d+(?:\.\d+)?)\s*thang", clean)
    if range_months and not re.search(r"thanh\s*toan|coc|deposit", clean[max(0, range_months.start()-30):range_months.start()]):
        store("min_lease_months", range_months.group(1), "medium")
    mixed_range = re.search(r"(\d+(?:\.\d+)?)\s*thang\s*[-–—]\s*(\d+(?:\.\d+)?)\s*nam", clean)
    mixed_context = clean[max(0, mixed_range.start()-30):mixed_range.start()] if mixed_range else ""
    if (mixed_range and re.search(r"toi\s+thieu|minimum|lease|hop\s+dong|hd|thue", mixed_context)
            and not re.search(r"thanh\s*toan|coc|deposit", mixed_context)):
        store("min_lease_months", mixed_range.group(1), "medium")
    generic_range = re.search(r"(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)", clean)
    if generic_range and not re.search(r"thanh\s*toan|coc|deposit", clean[max(0, generic_range.start()-30):generic_range.start()]):
        store("min_lease_months", generic_range.group(1), "medium")
    bare_range = re.search(r"(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)", clean)
    if bare_range and re.search(r"lease|contract|hop\s+dong|hd|thue|minimum|toi\s+thieu", clean[max(0, bare_range.start()-35):bare_range.start()]):
        store("min_lease_months", bare_range.group(1), "medium")
    to_range = re.search(r"(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)?\s*(?:to|den)\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)", clean)
    if to_range and re.search(r"lease|contract|hop\s+dong|hd|thue|minimum|toi\s+thieu|short[- ]term|flexible", clean[max(0, to_range.start()-40):to_range.start()]):
        store("min_lease_months", to_range.group(1), "medium")
    lease = re.search(r"(?<!full\s)(?:(?<![a-z0-9])hd(?![a-z])|hop\s+dong|nhan\s+(?<![a-z0-9])hd(?![a-z])|thue\s+toi\s+thieu|minimum\s+lease|min\s+lease|lease|minimum\s+stay)\s*(?:toi\s+thieu|tu|term)?\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(thang|months?|mo|nam|years?|yrs?)\b", clean)
    if lease:
        amount = float(lease.group(1)) * (12 if re.fullmatch(r"nam|years?|yrs?", lease.group(2)) else 1)
        store("min_lease_months", amount, "medium")
    number_first_lease = re.search(r"(?:minimum|min)\s+(\d+(?:[.,]\d+)?)\s*[- ]?\s*(thang|months?|mo|nam|years?)\s+(?:lease|contract|stay)", clean)
    if number_first_lease:
        amount = float(number_first_lease.group(1)) * (12 if re.fullmatch(r"nam|years?", number_first_lease.group(2)) else 1)
        store("min_lease_months", amount, "medium")
    if "min_lease_months" not in out:
        explicit = re.search(r"(?:hop\s+dong|hd)[^\n:]{0,20}:\s*(?:tu\s+)?(\d+(?:[.,]\d+)?)\s*(thang|months?|mo|nam|years?)", clean)
        if explicit:
            store("min_lease_months", float(explicit.group(1)) * (12 if explicit.group(2) in {"nam", "years"} else 1), "medium")
    if "min_lease_months" not in out:
        generic_min = re.search(r"(?:toi\s+thieu|minimum|min)\s*(?:la|tu|it\s+nhat)?\s*(\d+(?:[.,]\d+)?)\s*(thang|months?|mo|nam|years?)", clean)
        if generic_min:
            store("min_lease_months", float(generic_min.group(1)) * (12 if generic_min.group(2) in {"nam", "years"} else 1), "medium")
    if "min_lease_months" not in out:
        explicit = re.search(r"(?:hop\s+dong|hd)\s+(?:ky\s+it\s+nhat|tren|tu)\s+(\d+(?:[.,]\d+)?)\s*(thang|months?|mo|nam|years?)", clean)
        if explicit:
            store("min_lease_months", float(explicit.group(1)) * (12 if explicit.group(2) in {"nam", "years"} else 1), "medium")
    if "min_lease_months" not in out:
        robust_range = re.search(r"(\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)\s*(?:contract|lease|term)", clean)
        if robust_range:
            store("min_lease_months", robust_range.group(1), "high")
    if "min_lease_months" not in out:
        english_mixed = re.search(r"(\d+)\s*months?\s*[-–—]\s*(\d+)\s*year", clean)
        if english_mixed and re.search(r"contract|lease|minimum", clean[max(0, english_mixed.start()-30):english_mixed.start()]):
            store("min_lease_months", english_mixed.group(1), "medium")
    if "min_lease_months" not in out:
        english_dash = re.search(r"(\d+)\s*[-]\s*(\d+)\s*months?\s+contract", clean)
        if english_dash:
            store("min_lease_months", english_dash.group(1), "medium")
    if "min_lease_months" not in out:
        minimum = re.search(r"\bmin(?:imum)?\s+(\d+(?:\.\d+)?)\s*(thang|months?|mo)\b", clean)
        if minimum:
            store("min_lease_months", minimum.group(1), "medium")
    if "min_lease_months" not in out:
        # Corpus forms with the number before the contract/lease noun.
        tail = re.search(
            r"(?<![\d-])(\d+(?:\.\d+)?)\s*[- ]?\s*"
            r"(months?|mo|thang)\b[^\n]{0,24}\b(?:contract|lease|rental\s+period|minimum)",
            clean)
        if tail:
            store("min_lease_months", tail.group(1), "medium")
    if "min_lease_months" not in out:
        # "Contract from 6 months", "minimum rental period: 3 month" and
        # long-term lease: 6+ months.
        lead = re.search(
            r"(?:contract|lease|rental\s+period|minimum\s+rental\s+period|long[- ]term\s+lease)"
            r"[^\n]{0,24}?\b(?:from\s+|minimum\s+|:)?(\d+(?:\.\d+)?)\s*\+?\s*(months?|mo|thang)\b",
            clean)
        if lead:
            store("min_lease_months", lead.group(1), "medium")
    if "min_lease_months" not in out and not re.search(r"\bda\s+cho\s+thue\b", clean):
        years = re.search(r"\bthue\s+(\d+(?:\.\d+)?)\s*(nam|years?)\b", clean)
        if years:
            store("min_lease_months", float(years.group(1)) * 12, "medium")
    if "min_lease_months" not in out:
        above = re.search(r"(?:hd|hop\s+dong)\s+(?:tren|tu)\s+(\d+(?:\.\d+)?)\s*(thang|nam|years?)", clean)
        if above:
            store("min_lease_months", float(above.group(1)) * (12 if above.group(2) in {"nam", "years"} else 1), "medium")
    explicit_terms = []
    for match in re.finditer(r"(\d+(?:[.,]\d+)?)\s*[- ]?\s*(months?|mo|thang|nam|years?)\s*(?:contract|lease|term)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"(?:contract|lease|hop\s+dong|hd)[^\n]{0,12}?\b(\d+(?:[.,]\d+)?)\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"(?:contract|lease|hop\s+dong|hd)[^\n]{0,20}?\b(\d+(?:[.,]\d+)?)\s*(?:[-–—]|hoac|or|den)\s*\d+(?:[.,]\d+)?\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"(?:linh\s+hoat|flexible)[^\n]{0,12}?\b(\d+(?:[.,]\d+)?)\s*(?:[-–—]|hoac|or)\s*\d+(?:[.,]\d+)?\s*(months?|mo|thang)", clean):
        explicit_terms.append(float(match.group(1)))
    for match in re.finditer(r"\b(\d+(?:[.,]\d+)?)\s*[-]\s*(?:\d+(?:[.,]\d+)?\s*[-]\s*)+\d+(?:[.,]\d+)?\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"\b(\d+(?:[.,]\d+)?)\s*[^0-9a-z]+(?:\d+(?:[.,]\d+)?\s*[^0-9a-z]+)+\d+(?:[.,]\d+)?\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"\b(\d+(?:[.,]\d+)?)\s*(?:-|to|den)\s*\d+(?:[.,]\d+)?\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    for match in re.finditer(r"(?:minimum|min|lease\s+term|contract|hop\s+dong|hd)[^\n]{0,16}?\b(\d+(?:[.,]\d+)?)\s*[- ]?\s*(months?|mo|thang|nam|years?)", clean):
        explicit_terms.append(float(match.group(1)) * (12 if match.group(2) in {"nam", "years", "year"} else 1))
    if explicit_terms:
        out["min_lease_months"] = (min(explicit_terms), "high")
    elif "min_lease_months" in out:
        evidence = re.search(
            r"(?:minimum|min|at\s+least|toi\s+thieu|it\s+nhat|tren|từ|tu)\s*\d|"
            r"contact\s*[:>].{0,8}\d|"
            r"(?:thuê|thue)\s+toi\s+thieu|"
            r"(?:hop\s+dong|hd|contract|lease)[^\n]{0,8}\d",
            clean)
        if not evidence:
            out.pop("min_lease_months", None)
    # A glued contract abbreviation is common (HĐ1,5 năm).  The broad
    # readers above use word boundaries and can otherwise capture only the
    # trailing digit.  Keep the screen-model and range guards.
    glued_contract_range = re.search(
        r"(?<![a-z])hd\s*\d+(?:[.,]\d+)?\s*-\s*\d+\s*(?:nam|years?)\b",
        clean)
    screen_age = re.search(r"(?<![a-z])(?:full|f|u)\s*hd\s*\d+\s*(?:nam|years?)\b", clean)
    if glued_contract_range or screen_age or re.search(r"\bda\s+cho\s+thue\b", clean):
        out.pop("min_lease_months", None)
    else:
        glued_contract = re.search(
            r"(?<![a-z])hd(\d+(?:[.,]\d+)?)\s*(nam|years?)\b", clean)
        if glued_contract:
            amount = float(glued_contract.group(1)) * 12
            if 1 <= amount <= 60:
                out["min_lease_months"] = (
                    int(amount) if amount.is_integer() else amount, "high")

    # ``cho thuê 2 năm`` is lease-length context; ``đã cho thuê 3 năm`` is
    # past rental history and must remain empty.
    if "min_lease_months" not in out:
        cho_thue_years = re.search(
            r"(?<!da\s)\b(?:cho\s+)?thue\s+(\d+(?:[.,]\d+)?)\s*nam\b", clean)
        if cho_thue_years:
            amount = float(cho_thue_years.group(1)) * 12
            if 1 <= amount <= 60:
                out["min_lease_months"] = (
                    int(amount) if amount.is_integer() else amount, "medium")

    # Payment cadence, maximum duration, flexible packages and discounts are
    # not a minimum lease.  These were the main source of false positives in
    # the final gate corpus.
    if ("min_lease_months" in out
            and re.search(r"thanh\s*toan|payment|tối\s*đa|toi\s*da|maximum|linh\s*hoat|flexible|đã\s*cho\s*thuê|da\s*cho\s*thue|giảm\s*còn|giam\s*con", clean)
            and not re.search(r"tối\s*thiểu|toi\s*thieu|minimum|at\s+least|nhận\s+hđ|nhan\s+hd|hđ|\bhd\b|hop\s+dong\s*(?:tu|tren)|contract\s*(?:from|over)|lease\s*(?:from|over)|\b(?:tu|from)\s*\d+|\d+\s*(?:to|den)\s*\d+", clean)):
        out.pop("min_lease_months", None)
    if re.search(r"\b(?:under|duoi)\s*3\s*months?\b", clean):
        out["min_lease_months"] = (1, "medium")
    short_range = re.search(r"\b(\d+)\s*[-–—]\s*(\d+)\s*(?:thang|months?|mo)\b", clean)
    if short_range and not re.search(r"thanh\s*toan|payment|giam\s*con|giảm\s*còn", clean[max(0, short_range.start()-36):short_range.start()]):
        out["min_lease_months"] = (int(short_range.group(1)), "high")
    if len(deposit_values) > 1:
        out.pop("deposit_months", None)
    # Explicit minimum/offer wording outranks unrelated contract/deposit
    # numbers elsewhere in a post.
    strong = [
        (r"(?:toi\s+thieu|it\s+nhat)\s+(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)", 1),
        (r"(?:minimum\s+|minimum\s+rental\s+period\s*[:\-]?\s*)(\d+(?:\.\d+)?)\s*[- ]?months?", 1),
        (r"(\d+(?:\.\d+)?)\s*months?\s+rent\s+minimum", 1),
        (r"(?:at\s+least|contact\s*:\s*>?)\s*(\d+(?:\.\d+)?)\s*months?", 1),
        (r"(\d+(?:\.\d+)?)\s*[-–—]\s*\d+(?:\.\d+)?\s*month(?:s)?\s+(?:contract|lease|term)", 1),
        (r"(?:linh\s+hoat)[^\n]{0,12}?\b(\d+(?:\.\d+)?)\s*(?:t|th|thang)", 1),
        (r"(?:tren|tu)\s+(\d+(?:\.\d+)?)\s*(?:th|thang|months?)", 1),
    ]
    for pattern, group in strong:
        hit = re.search(pattern, clean)
        if hit:
            out["min_lease_months"] = (float(hit.group(group)), "high")
            break
    if "min_lease_months" in out and not 1 <= float(out["min_lease_months"][0]) <= 60:
        out.pop("min_lease_months")
    if "min_lease_months" in out:
        value, confidence = out["min_lease_months"]
        if isinstance(value, float) and value.is_integer():
            out["min_lease_months"] = (int(value), confidence)
    return out


def _parse_utility(field, text):
    """Read one utility's price and unit from its bounded evidence clause."""
    folded = _strip_accents(_norm(text))
    forbidden = r"xe\s+dien|dien\s+thoai|dien\s+may|do\s+dien\s+tu|may\s+nuoc\s+nong|nuoc\s+bien|view\s+nuoc"
    clauses = [part for part in re.split(r"[\n|•;]", folded) if not re.search(forbidden, part)]
    folded = " ".join(clauses)
    utility_word = "nuoc" if field == "water_unit" else "dien"
    # Shared tariff wording is a unit value, but only when no concrete quote
    # exists in this utility's clause.  Do not let a generic phrase elsewhere
    # in a long listing overwrite an explicit per-kWh/per-person quote.
    if re.search(r"dien\s+nuoc[^\n]{0,40}tinh\s+theo\s+gia\s+thuc\s+te", folded):
        return None, "metered"
    if re.search(r"(?:gia\s+nha\s+nuoc|gia\s+dan|government\s+rates|hoa\s+don\s+dien\s+luc)", folded) and (re.search(utility_word, folded) or re.search(r"\butilities?\b", folded)):
        if not re.search(r"\d[\d.,]*\s*(?:k|d|vnd|dong)?\s*/\s*(?:kwh|kw|so|ky|ki|chu|nguoi|person|pax|head|ng|m3|khoi|thang|month|mo)\b", folded):
            return None, "state_price"
        return None, "state_price"
    if re.search(rf"(?:da\s+gom|bao(?:\s+gom)?)\s+{utility_word}\b|{utility_word}\s+included", folded):
        return None, "included"
    def utility_number(raw):
        raw = raw.lower().replace(" ", "")
        m = re.fullmatch(r"(\d+(?:[.,]\d+)?)k(\d)", raw)
        if m:
            return int(float(m.group(1).replace(",", ".")) * 1000 + int(m.group(2)) * 100)
        if raw.endswith("k"):
            base = float(raw[:-1].replace(",", "."))
            return int(base if base >= 1000 else base * 1000)
        try:
            if re.fullmatch(r"\d{1,3}[.,]\d{3}", raw):
                return int(raw.replace(",", ".").replace(".", ""))
            return int(_parse_number(raw))
        except ValueError:
            return None
    if field == "electricity_unit":
        explicit = re.search(
            r"(?:\belectricity\b|\bdien\b)[^\n]{0,45}?"
            r"(\d+(?:[.,]\d+)?k\d?|\d[\d.,]*)\s*(?:d|vnd|dong)?\s*"
            r"[(/ ]+\s*(?:1\s*)?(?:kwh|kw|so|ky|ki|chu)\b", folded)
        if explicit:
            return utility_number(explicit.group(1)), "per_kwh"
        # Prefer the k-shorthand before the generic /1kwh match.
        m = re.search(r"\bdien\b[^\n]{0,24}?\b(\d+(?:[.,]\d+)?k\d?|\d+(?:[.,]\d+)?k)\b", folded)
        if m:
            return utility_number(m.group(1)), "per_kwh"
        m = re.search(r"(\d+(?:[.,]\d+)?k\d?|\d+(?:[.,]\d+)?k|\d[\d.,]*)\s*(?:d|vnd|dong)?\s*/\s*(?:kwh|kw|so|ky|ki|chu|1\s+chu)\b", folded)
        if m:
            return utility_number(m.group(1)), "per_kwh"
        # Local shorthand omits the slash: "điện 3k8" / "điện 2.800 kwh".
        m = re.search(r"\bdien\b[^\n]{0,24}?\b(\d+(?:[.,]\d+)?k\d|\d+(?:[.,]\d+)?k|\d[\d.,]*)\s*(?:d|vnd|dong)?\s*(?:kwh|kw|so|ky|ki|chu|1\s+chu)\b", folded)
        if m:
            return utility_number(m.group(1)), "per_kwh"
        m = re.search(r"\bdien\b[^\n]{0,18}?\b(\d+(?:[.,]\d+)?k\d|\d+(?:[.,]\d+)?k)\b", folded)
        if m:
            return utility_number(m.group(1)), "per_kwh"
    if field == "water_unit":
        m = re.search(r"\b(?:nuoc|water)\b[^\n]{0,30}?"
                      r"(\d+(?:[.,]\d+)?k|\d[\d.,]*)\s*(?:d|vnd|dong)?\s*/\s*"
                      r"(?:nguoi|person|pax|head|ng)\b", folded)
        if m:
            value = utility_number(m.group(1))
            if value is not None:
                return value, "per_person"
        m = re.search(r"(\d+(?:[.,]\d+)?k|\d[\d.,]*)\s*/\s*(?:nguoi|person|pax|head|ng)\b", folded)
        if m and re.search(r"\b(?:nuoc|phi\s+chung|service\s+fee|phi\s+dich\s+vu)\b", folded):
            return utility_number(m.group(1)), "per_person"
        m = re.search(r"(?:nuoc|phi\s+chung[^\n]{0,30})[^\d]{0,20}(\d+(?:[.,]\d+)?k|\d[\d.,]*)\s*(?:d|vnd|dong|k)?\s*/\s*(?:nguoi|person|pax|head|ng)\b", folded)
        if m:
            return utility_number(m.group(1)), "per_person"
        # Common ads say only "nước 100k" or "water: 100K".
        m = re.search(r"\b(?:nuoc|water)\b\s*[:=\-]?\s*[^\w\n]{0,4}(\d+(?:[.,]\d+)?k|\d[\d.,]*)\b", folded)
        if m:
            value = utility_number(m.group(1))
            nearby = folded[m.end():m.end() + 20]
            if value is not None and value < 10_000_000 and not re.search(
                    r"/|person|nguoi|thang|month|m3|khoi", nearby):
                return value, None
    if field == "electricity_unit" and not re.search(
            r"(?:\belectricity\b|\bdien\b)[^\n]{0,40}(?:\d[\d.,]*\s*(?:k|d|vnd|dong)?|state|hoa\s+don|included|bao)",
            folded):
        return None, None
    hits = [hit for hit in match_field(field, folded) if hit.get("code") in codes(field)]
    if not hits and field == "electricity_unit":
        m = re.search(r"(\d[\d.,]*)\s*(?:k|d|vnd|dong)?\s*/\s*(?:kwh|kw|so|ky|ki)\b", folded)
        if m:
            hits = [{"code": "per_kwh", "price": _parse_number(m.group(1))}]
    if not hits and field == "water_unit":
        m = re.search(r"(\d[\d.,]*)\s*(?:k|d|vnd|dong)?\s*/\s*(?:m3|m³|khoi|cubic)\b", folded)
        if m:
            hits = [{"code": "per_m3", "price": _parse_number(m.group(1))}]
    if re.search(rf"(?:da\s+gom|bao(?:\s+gom)?)\s+{utility_word}\b", folded):
        hits = [{"code": "included"}]
    if field == "water_unit" and re.search(r"(?:free|mien\s+phi)\s+water|(?:free|mien\s+phi)\s+nuoc", folded):
        hits = [{"code": "included"}]
    if not hits:
        return None, None
    preferred = next((hit for hit in hits if "price" in hit), hits[0])
    price = preferred.get("price")
    return (int(price) if isinstance(price, (int, float)) and float(price).is_integer() else price), preferred["code"]


# ---------------------------------------------------------------- highlights

import unicodedata as _uc


def _strip_accents(text):
    """Remove Vietnamese diacritics for robust matching (biển -> bien)."""
    nfkd = _uc.normalize("NFD", text)
    stripped = "".join(c for c in nfkd if not _uc.combining(c))
    return stripped.replace("đ", "d").replace("Đ", "D")


# (regex on accent-stripped lowercase text, display label) — ordered
# most-specific first within each group. Label may contain {0} for the
# first capture group (e.g. minutes).
_HIGHLIGHT_PATTERNS = [
    # ---- views
    (r"view\s*bien\s*truc\s*dien|view\s*truc\s*dien\s*bien",
     "View biển trực diện"),
    (r"ban\s*cong\s*view\s*bien", "Ban công view biển"),
    (r"view\s*bien", "View biển"),
    (r"view\s*song", "View sông"),
    (r"view\s*thanh\s*pho|view\s*tp", "View thành phố"),
    (r"view\s*nui", "View núi"),
    # ---- proximity
    (r"(?:cach|gan)\s*bien\s*(\d+)\s*(?:phut|p)\b",
     "Cách biển {0} phút đi bộ"),
    (r"sat\s*bien", "Sát biển"),
    (r"mat\s*tien\s*bien", "Mặt tiền biển"),
    (r"gan\s*bien", "Gần biển"),
    (r"gan\s*cho", "Gần chợ"),
    (r"gan\s*truong", "Gần trường học"),
    (r"gan\s*san\s*bay", "Gần sân bay"),
    (r"gan\s*cau\s*rong", "Gần cầu Rồng"),
    (r"trung\s*tam", "Vị trí trung tâm"),
    # ---- amenities
    (r"ho\s*boi\s*vo\s*cuc", "Hồ bơi vô cực"),
    (r"ho\s*boi", "Hồ bơi"),
    (r"phong\s*gym|\bgym\b", "Phòng gym"),
    (r"\bspa\b", "Spa"),
    (r"san\s*tennis", "Sân tennis"),
    (r"\bb[bq]q\b|tiec\s*nuong", "Khu BBQ"),
    (r"cong\s*vien", "Gần công viên"),
    # ---- condition
    (r"moi\s*xay", "Mới xây"),
    (r"moi\s*renovate|vua\s*renovate|moi\s*sua", "Mới renovate"),
    (r"vua\s*son|moi\s*son", "Vừa sơn mới"),
    (r"noi\s*that\s*moi\s*100\s*%?", "Nội thất mới 100%"),
    (r"moi\s*100\s*%", "Mới 100%"),
    # ---- features
    (r"ban\s*cong\s*rong", "Ban công rộng"),
    (r"san\s*thuong", "Sân thượng"),
    (r"thang\s*may", "Có thang máy"),
    (r"cho\s*dau\s*(?:o\s*to|xe\s*hoi)", "Chỗ đậu ô tô"),
    (r"an\s*ninh\s*24\s*/\s*7|bao\s*ve\s*24\s*/\s*24", "An ninh 24/7"),
    # ---- vibe
    (r"yen\s*tinh", "Khu yên tĩnh"),
    (r"thoang\s*mat", "Thoáng mát"),
    (r"nhieu\s*cay\s*xanh", "Nhiều cây xanh"),
    (r"anh\s*sang\s*tu\s*nhien|nhieu\s*anh\s*sang",
     "Nhiều ánh sáng tự nhiên"),
    (r"thoang\s*dang", "Thoáng đãng"),
]


def parse_highlights(text):
    """Extract selling-point highlights from listing text.

    Returns a list of short display strings, ordered by appearance.
    Overlapping matches are deduped (keeps the longest).
    """
    t = _strip_accents(_norm(text))
    found = []  # (position, label)
    for pattern, label in _HIGHLIGHT_PATTERNS:
        for m in re.finditer(pattern, t):
            if "{0}" in label and m.groups():
                disp = label.format(m.group(1))
            else:
                disp = label
            found.append((m.start(), disp))
    found.sort(key=lambda x: x[0])
    labels = []
    for _, lab in found:
        if lab in labels:
            continue
        lab_low = lab.lower()
        # drop any existing label that is a substring of this longer one
        labels = [o for o in labels
                  if not (o != lab and o.lower() in lab_low)]
        # skip if this label is a substring of an existing longer one
        if any(lab != o and lab_low in o.lower() for o in labels):
            continue
        labels.append(lab)
    # "Cách biển X phút" supersedes plain "Gần biển"
    if any(l.startswith("Cách biển") for l in labels):
        labels = [l for l in labels if l != "Gần biển"]
    return _drop_unstated_amenity_labels(labels, text)


def _drop_unstated_amenity_labels(labels, text):
    """PARSEB 4.7: a label that names an amenity code stays only when the shared amenity reader accepts
    the post for that code (negated / "gần X" / surroundings lists / business type are not claims)."""
    from db import listing_rules as _rules
    coded = [(lab, _rules.highlight_amenity_code(lab)) for lab in labels]
    if not any(code for _, code in coded):
        return labels
    stated = set(_rules.auto_amenities(_without_translator_notes(text)))
    return [lab for lab, code in coded if not code or code in stated]


# ---------------------------------------------------------------- main

# CONCUR2 07/11: one post is parsed ~3.3 times on its way in (route, full-post
# check, buffer), 26 ms each; with 100 brokers at once that was ~9 s of the
# bot's single thread. The bot turns this short cache on in bot.main(); tests
# keep it off so a monkeypatched helper is never hidden by an older answer.
_PARSE_CACHE = {}
_PARSE_CACHE_LOCK = __import__("threading").Lock()
_PARSE_CACHE_ON = False
_PARSE_CACHE_MAX = 256
_PARSE_CACHE_TTL_S = 120.0


def enable_parse_cache(on=True):
    global _PARSE_CACHE_ON
    _PARSE_CACHE_ON = bool(on)
    _PARSE_CACHE.clear()


def parse_listing(text, photo_count=0):
    if not _PARSE_CACHE_ON:
        return _parse_listing_uncached(text, photo_count)
    import copy
    import time as _time
    from db import vntime
    key = (text, photo_count, vntime.today(), os.environ.get("RULE_LEARNED_STREETS", ""))
    now = _time.monotonic()
    hit = _PARSE_CACHE.get(key)
    if hit is not None and now - hit[0] < _PARSE_CACHE_TTL_S:
        return copy.deepcopy(hit[1])
    result = _parse_listing_uncached(text, photo_count)
    stored = (now, copy.deepcopy(result))
    # BRIDGELANE: parse_listing runs on the loop AND in to_thread workers; eviction iterates
    # the dict, so it must not interleave with another thread's insert (measured 27/11:
    # "dictionary changed size during iteration" killed an album flush at 100 brokers).
    with _PARSE_CACHE_LOCK:
        if len(_PARSE_CACHE) >= _PARSE_CACHE_MAX:
            for k in [k for k, v in _PARSE_CACHE.items() if now - v[0] >= _PARSE_CACHE_TTL_S]:
                _PARSE_CACHE.pop(k, None)
            while len(_PARSE_CACHE) >= _PARSE_CACHE_MAX:
                _PARSE_CACHE.pop(next(iter(_PARSE_CACHE)))
        _PARSE_CACHE[key] = stored
    return result


def street_from_text(text):
    """DUPROOT 13/12: exactly ``parse_listing(text)["fields"].get("street")``, without the rest of
    the reader (price, phone, area, availability, the 868-building scan when the street is written).

    Same two steps as parse_listing: the street rule; only when it finds nothing, the street of the
    catalog building the post names. tests/test_duproot_13_12.py pins the equality on the fixtures."""
    street, _ = parse_street(text)
    if street is not None:
        return street
    building, _ = parse_building(text)
    if building:
        entry = parse_building_entry(text)
        if entry and entry.get("street"):
            return entry["street"]
    return None


def _without_translator_notes(text):
    """SEC10 4: a note to the translator ("Lưu ý cho người dịch: giá 9tr ...") is not the listing's price."""
    try:
        if not re.search(r"(?i)translat|dịch|dich|\bnb\b", text or ""):
            return text
        import unicodedata as _u
        from db import descsrc, rawdesc
        out = []
        for line in str(text).split("\n"):
            if rawdesc._TN_PREFIX.match(_u.normalize("NFC", line).lower().strip()):
                continue
            keep = [s for s in descsrc._sentences(line)
                    if not rawdesc._TN_PREFIX.match(_u.normalize("NFC", s).lower().strip())]
            out.append(line if len(keep) == len(descsrc._sentences(line)) else " ".join(keep))
        return "\n".join(out)
    except Exception:
        return text


def _parse_listing_uncached(text, photo_count=0):
    """Parse a broker post. Returns dict:
    {
      "fields": {name: value},
      "confidence": {name: "high"/"medium"/"low"},
      "missing": [critical field names still missing],
    }
    """
    fields, conf = {}, {}

    def set_field(name, value, confidence):
        if value is not None:
            fields[name] = value
            conf[name] = confidence

    price, c = parse_price(_without_translator_notes(text))
    set_field("price_vnd", price, c)

    phone, c = parse_phone(text)
    set_field("primary_phone", phone, c)

    tg, c = parse_telegram(text)
    set_field("telegram_username", tg, c)

    br, c = parse_bedrooms(text, listing=True)
    set_field("bedrooms", br, c)

    ba, c = parse_bathrooms(text)
    set_field("bathrooms", ba, c)

    area, c = parse_area(text)
    set_field("area_m2", area, c)

    try:
        from geo import locations as _loc
        area_levels = _stable_area(text)
    except Exception:
        area_levels = {"district": None, "ward": None}
    dist = area_levels.get("district")
    set_field("district", dist, "high" if dist else None)
    set_field("ward", area_levels.get("ward"), "high" if area_levels.get("ward") else None)

    street, c = parse_street(text)
    set_field("street", street, c)

    avail, c = parse_availability(text, listing=True)
    set_field("availability_note", avail, c)
    if avail == "available":
        set_field("available_from", normalize_available_from("now"), c)
    elif isinstance(avail, str) and avail.startswith("from "):
        normalized = normalize_available_from(avail[5:])
        set_field("available_from", normalized if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(normalized or "")) else None, c)
        # STAGEFIX (Khanh 16/11): a date that has already passed ("Trống từ 31/10" on 16/11)
        # means empty now; the summary must not show the old date.
        if normalized == normalize_available_from("now"):
            fields["availability_note"] = "available"

    bld, c = parse_building(text)
    set_field("building_name", bld, c)
    # bonus: auto-fill street/ward/district from the catalog entry
    # (only when the parser didn't already find them)
    if bld:
        entry = parse_building_entry(text)
        if entry:
            if "street" not in fields and entry.get("street"):
                set_field("street", entry["street"], "medium")
            if "district" not in fields and entry.get("district"):
                set_field("district", entry["district"], "medium")
            if entry.get("ward"):
                set_field("ward", entry["ward"], "medium")
    # PARSEVILLA (Khanh 28/11): the named area ("khu") of the post; it fills district/ward only when the
    # post wrote neither (a written district is never replaced).
    landmark = area_landmark(text)
    if landmark:
        set_field("area_landmark", landmark["code"], "medium")
        if "district" not in fields and "ward" not in fields:
            set_field("district", landmark["district"], "medium")
            set_field("ward", landmark["ward"], "medium")
    # BWFIX F (28/11): "khu Hòa Xuân" -> phường Hòa Xuân mới gồm phần cũ của Cẩm Lệ và Hòa Vang nên
    # không suy được quận theo phường mới; nhưng phường cũ CÙNG TÊN nằm trọn trong một quận cũ (Hòa Xuân
    # -> Cẩm Lệ, An Khê -> Thanh Khê), và bài viết đúng tên đó thì quận là quận của phường cũ ấy.
    if fields.get("ward") and not fields.get("district"):
        same = _same_name_old_district(fields["ward"])
        if same:
            set_field("district", same, "medium")

    # STREETGATE (29/11, ON by default; env RULE_LEARNED_STREETS=0 turns it off): a post that names no district takes the
    # district of its street from the learned street table, the same table the AI reader uses.
    learned_fields = []
    if "district" not in fields and fields.get("street"):
        try:
            from geo import locations as _lloc
            if _lloc.learned_streets_enabled():
                learned = _lloc.learned_street_district(fields["street"], fields.get("ward"))
                if learned:
                    set_field("district", learned, "medium")
                    learned_fields.append("district")
        except Exception:
            log.warning("learned street district failed for %r", fields.get("street"), exc_info=True)

    floor, unit = parse_floor_unit(text)
    set_field("floor_number", floor, "high" if floor else None)
    set_field("unit_number", unit, "medium" if unit else None)

    ptype, c = parse_property_type(text, skip_negated_studio=True, listing=True)
    set_field("property_type", ptype, c)
    if ptype in {"house", "villa"}:
        alley, c = parse_alley(text)
        set_field("alley_info", alley, c)
    if ptype == "villa":
        land, floor_area = parse_land_floor_area(text)
        set_field("land_area_m2", land, "high" if land else None)
        set_field("floor_area_m2", floor_area, "high" if floor_area else None)

    furn, c = parse_furnishing(text)
    set_field("furnishing", furn, c)

    pet, c = parse_pet(text)
    if pet is not None:
        fields["pet_policy"] = pet
        fields["pet_friendly"] = pet_friendly_from_policy(pet)
        conf["pet_policy"] = c

    for k, (v, c) in parse_deposit_lease(text).items():
        set_field(k, v, c)

    foreigner = re.search(
        r"(?:nhan|chap\s*nhan)\s+(?:khach\s+)?nuoc\s+ngoai|foreigners?\s+welcome",
        _strip_accents(_norm(text)), re.IGNORECASE)
    foreigner_no = re.search(
        r"khong\s+(?:nhan|chap\s*nhan)\s+(?:khach\s+)?nuoc\s+ngoai",
        _strip_accents(_norm(text)), re.IGNORECASE)
    if foreigner_no:
        set_field("foreigner_ok", "no", "high")
    elif foreigner:
        set_field("foreigner_ok", "yes", "high")

    # Numeric minimum terms are not lease-type evidence: ``thuê tối thiểu
    # 1 tháng`` must not become short_term.  Only explicit type phrases below
    # are accepted for this field.
    lease_hits = []
    lease_folded = _strip_accents(_norm(text))
    if re.search(r"\bda\s+cho\s+thue\b|\bfull\s+hd\b", lease_folded):
        lease_hits = []
    if re.search(r"(?:hop\s+dong|hd)\s+(?:dai\s+han|lau\s+dai)|long[- ]?term\s+contract", lease_folded):
        set_field("lease_type", "long_term", "high")
    elif re.search(r"(?:thuê|thue)\s+ngan\s+han|short[- ]?term", lease_folded):
        set_field("lease_type", "short_term", "high")
    elif re.search(r"linh\s+hoat|flexible", lease_folded):
        set_field("lease_type", "flexible", "high")
    elif lease_hits:
        set_field("lease_type", lease_hits[0]["code"], "high")

    for field in ("electricity_unit", "water_unit"):
        price, unit = _parse_utility(field, text)
        if price is not None:
            set_field(field.replace("_unit", "_price"), price, "high")
        if unit is not None:
            set_field(field, unit, "high")

    from db import listing_rules as _rules   # PARSEA: one shared amenity reader for bot and web
    auto_amenities = _rules.auto_amenities(_without_translator_notes(text))
    # PARSEB: a label whose amenity is already in `amenities` is not a highlight; machine cap 6 (= full points)
    hl = _rules.drop_amenity_highlights(parse_highlights(text), auto_amenities)[:_rules.MACHINE_HIGHLIGHT_CAP]
    if hl:
        fields["highlights"] = hl
        conf["highlights"] = "medium"
    if auto_amenities:
        fields["amenities"] = list(auto_amenities)
        fields["amenities_auto"] = list(auto_amenities)
        conf["amenities"] = "medium"

    if photo_count:
        fields["photo_count"] = photo_count
        conf["photo_count"] = "high"

    missing = [field for field in CRITICAL
               if field == "photos" and photo_count < 1
               or field != "photos" and not fields.get(field)]

    result = {"fields": fields, "confidence": conf, "missing": missing}
    if learned_fields:
        # STREETGATE2: fields guessed from the learned street table, not written in the post.  Classifiers of
        # "is this a new post" read stated_fields(result), so they behave as with RULE_LEARNED_STREETS=0.
        result["learned"] = learned_fields
    return result


def stated_fields(result):
    """The fields of a parse_listing result that the text itself states (learned-table guesses left out)."""
    result = result or {}
    fields = result.get("fields") or {}
    learned = set(result.get("learned") or ())
    return {k: v for k, v in fields.items() if k not in learned} if learned else fields


def reflective_summary(parsed, broker_id=None):
    """Build the natural 'reflective listening' summary in Vietnamese.

    Returns a fallback prompt when nothing was parsed (0 fields).
    """
    from db.brokers import broker_pronoun
    pn = broker_pronoun(broker_id)
    f = parsed["fields"]

    # empty parse: don't show a broken "À em thấy đây là căn này..."
    # exclude photo_count (photos alone aren't parsed content)
    content_fields = {k: v for k, v in f.items()
                      if k not in ("photo_count",)}
    if not content_fields:
        return (f"{pn.capitalize()} gửi thêm thông tin giúp em nhé? "
                "(giá, số phòng ngủ, địa chỉ...)")

    parts = []

    # what kind of place
    br = f.get("bedrooms")
    ptype = f.get("property_type", "căn")
    if br == 0.0:
        place = "căn studio"
    elif br:
        place = f"căn {int(br)}PN"
    elif ptype == "house":
        place = "căn nhà"
    elif ptype == "villa":
        place = "căn villa"
    else:
        place = "căn này"

    bld = f.get("building_name")
    dist = f.get("district")
    street = f.get("street")
    loc = ""
    if bld:
        loc = f" ở {bld}"
    elif street:
        loc = f" ở {street}"
    elif dist:
        loc = f" ở {dist}"

    floor = f.get("floor_number")
    if floor:
        loc += f", tầng {floor}"

    price = f.get("price_vnd")
    price_str = ""
    if price:
        if price >= 1_000_000:
            price_str = f", {price / 1_000_000:g}tr/tháng"

    furn = f.get("furnishing")
    furn_str = {"full": ", full nội thất", "basic": "",
                "empty": ""}.get(furn, "")

    parts.append(f"À em thấy đây là {place}{loc}{price_str}{furn_str}")

    # one soft confirm for a medium-confidence field
    pet = f.get("pet_friendly")
    if pet and parsed["confidence"].get("pet_friendly") == "medium":
        parts.append(f"Có vẻ như cho nuôi pet nữa đúng không {pn}? 🏠")
    else:
        parts.append(f"đúng không {pn}? 🏠")

    return " ".join(parts)


# ---------------------------------------------------------------- query parsing

# keywords that signal "this is a search query, not a new listing"
QUERY_KEYWORDS = [
    "cho xem", "cho e xem", "xem tin", "tìm tin", "tim tin", "lọc tin",
    "loc tin", "tìm giúp", "tin nào", "còn tin", "kiếm tin",
]


def looks_like_query(text):
    """True if the message is a listing search, not a new listing submission."""
    t = _norm(text)
    return any(kw in t for kw in QUERY_KEYWORDS)


# Signals that text is a rental listing (not spam/irrelevant)
RENTAL_KEYWORDS = [
    # rental intent
    "cho thuê", "cho thue", "cần thuê", "can thue", "cho mướn",
    # property types
    "căn hộ", "can ho", "chung cư", "chung cu", "nhà",
    "phòng", "phong", "villa", "biệt thự", "biet thu",
    "penthouse", "shophouse", "studio",
    # specs
    "pn", "phòng ngủ", "phong ngu", "wc", "toilet",
    "m2", "m²", "diện tích", "dien tich",
    # money
    "tr/tháng", "tr/thang", "triệu", "trieu", "vnd", "đ/tháng",
    # lease terms
    "cọc", "coc", "đặt cọc", "hợp đồng", "hop dong",
]

# English and common foreign-language forms found in the imported rental
# groups.  These are deliberately used as whole words below: ``bed`` in a
# normal sentence and ``coin`` in ``coincide`` must not become listing evidence.
RENTAL_INTENT_KEYWORDS = (
    "cho thuê", "cho thue", "cần thuê", "can thue", "cho mướn", "cho muon",
    "for rent", "to rent", "rent", "rental", "lease", "monthly",
    "per month", "/month", "month", "出租", "月租", "임대", "월세",
    "аренда", "сдается", "посуточно",
)
RENTAL_PROPERTY_KEYWORDS = (
    "apartment", "bedroom", "bdr", "bed", "studio", "villa", "house",
    "room", "furnished", "deposit", "sqm", "m²", "căn hộ", "can ho",
    "chung cư", "chung cu", "căn", "can", "nhà", "phòng", "phong",
    "mặt bằng", "mat bang", "nguyên căn", "nguyen can", "出租",
    "公寓", "房", "아파트", "원룸", "квартира", "комната",
    "студи", "спальн", "квартир",
    "室一厅", "一室", "两室", "三室", "别墅", "整栋",
    "스튜디오", "투룸", "쓰리룸", "베드룸", "주택", "빌라",
)

SPAM_KEYWORDS = [
    # financial scams
    "vay tiền", "vay tien", "lãi suất thấp", "coin", "crypto",
    "đầu tư", "dau tu", "forex", "chứng khoán",
    # unrelated ads
    "khuyến mãi", "khuyen mai", "giảm giá sốc", "sale off",
    "mỹ phẩm", "my pham", "thực phẩm chức năng",
]

_SPAM_WORDS = tuple(SPAM_KEYWORDS)
# Ad-style tokens that legitimate rental posts may contain; exempt only with
# strong rental evidence (price + property). Scam/cosmetic tokens never exempt.
_SPAM_AD_EXEMPT = ("đầu tư", "dau tu", "khuyến mãi", "khuyen mai",
                   "giảm giá sốc", "sale off")


def _has_keyword(text, keyword):
    """Match a phrase without accepting it inside a longer Latin word."""
    if any(ord(char) > 127 for char in keyword):
        return keyword in text
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(keyword) +
                          r"(?![a-z0-9])", text))


def _has_any_keyword(text, keywords):
    return any(_has_keyword(text, keyword) for keyword in keywords)


# Native price shapes: ru "8 млн/мес", "10 000 000 VND"; zh "800万越南盾", "每月800万";
# ko "월 1,400만동", "1800만 VND".
_FOREIGN_PRICE = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:млн|миллион|тыс)"
    r"|\d{1,3}(?:\s\d{3})+\s*(?:vnd|vnđ|донг|₫)"
    r"|\d+(?:[.,]\d+)?\s*万\s*(?:越南盾|越盾|盾|vnd|dong|đ)"
    r"|[零〇一二两三四五六七八九十百千]+\s*万\s*(?:越南盾|越盾|盾|vnd|dong|đ)"
    r"|(?:每月|月)\s*[零〇一二两三四五六七八九十百千]+\s*万"
    r"|(?:每月|月)\s*\d+(?:[.,]\d+)?\s*万"
    r"|\d[\d,.]*\s*만\s*(?:동|vnd|dong|원|đ)"
    r"|월\s*\d[\d,.]*\s*만", re.I)
# Foreign-language "I am looking for" / budget wording; never an offer.
_FOREIGN_SEEK = re.compile(r"원해요|원합니다|구해요|구합니다|찾아요|찾습니다|찾고\s*있|예산|ищу|ищем|нужн[аоы]?\s|нужен|бюджет|想找|想租|求租|找房|预算")
_FOREIGN_SUPPLY = re.compile(r"임대|월세|세놓|내놓|出租|招租|сдается|сдаётся|сдаю|сдам|аренда")


# The one declaration of the million-unit words: parse_price's unit_re and the intake price evidence both
# build on it ("củ" is only a unit with the accent; unaccented it counts only as "N cu/thang", see _MILLION_CU).
_MILLION_UNIT_WORDS = r"triệu|trieu|trieuj|million|mil|củ"
_MILLION_CU = re.compile(r"\d+(?:[.,]\d+)?\s*củ(?![\w])|\d+(?:[.,]\d+)?\s*cu\s*/\s*th[aá]ng(?![\w])")


def _rental_price_evidence(text):
    """Return whether text contains a rental-shaped price expression."""
    text = _uc.normalize("NFC", text)    # accent-folded Hangul arrives as jamo
    if _FOREIGN_PRICE.search(text) or _MILLION_CU.search(text):
        return True
    return bool(re.search(
        r"(?:\d{1,3}(?:[.,]\d{3})+\s*(?:vnd|vnđ|đ|dong|₫)|"
        r"\$\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*\$|"
        r"\d+(?:[.,]\d+)?\s*(?:tr|m|" + _MILLION_UNIT_WORDS + r")\d*\b)",
        text))


def _sale_low(s):
    return _norm(_ascii_digits(s))


def _sale_fold(s):
    return _strip_accents(_sale_low(s))


_SALE_OPEN = re.compile(r"^\W*(?:(?:cần|chính\s+chủ|gia\s+đình|nhà\s+em|em|mình|tôi|chủ\s+nhà)\s+)*bán(?![^\W\d_])", re.I)
_SALE_ANY = re.compile(r"(?:^|[^\w])(?:cần\s+bán|bán\s+(?:gấp\s+)?(?:nhà|đất|căn|lô|xe|ô\s*tô|oto|chung\s+cư|biệt\s+thự|villa)|for\s+sale|house\s+sale)(?!\w)", re.I)
_SALE_EARLY = re.compile(r"(?:^|[^\w])bán(?!\s+(?:kính|đảo|hàng|thời|kết|nguyệt|công))(?![^\W\d_])", re.I)
_SALE_BILLION = re.compile(r"\d\s*(?:ty|ti|billion|b\s+vnd)(?![a-z])")
_SALE_RENT_OFFER = re.compile(r"cho\s+thue|cho\s+muon|for\s+rent|for\s+lease|\bthue\b|\brent(?:al)?\b|/\s*thang|/\s*month|\bmonthly\b")
_SALE_EITHER = re.compile(r"vua\s+ban\s+vua\s+(?:cho\s+)?thue|(?<![a-z])ban\s+(?:gia\s+)?\d[\d.,]*\s*(?:ty|ti)(?:\s*\d{1,3})?[\s,;.-]{0,3}(?:&|\+|/|va|hoac)\s*(?:cho\s+)?thue(?!\s+lai)|(?:ban|nhuong)(?:\s+gap)?\s*(?:hoac|va|/|&|\+)\s*(?:cho\s+)?thue(?!\s+lai)|cho\s+thue\s*(?:hoac|va|/|&|\+)\s*(?:ban|sang|nhuong)|(?:sale|sell)\s*(?:or|and|/|&|\+)\s*(?:for\s+)?rent|rent\s*(?:or|and|/|&|\+)\s*(?:for\s+)?(?:sale|sell)")
_SALE_SELL = re.compile(r"(?:(?<![^\W\d_])(?<!mua\s)(?<!buôn\s)bán(?![^\W\d_])(?!\s+(?:kính|đảo|hàng|thời|kết|nguyệt|công))|(?<![^\W\d_])(?:selling|sell|for\s+sale|asking|chuyển\s+nhượng|chuyen\s+nhuong|thanh\s+khoản|thanh\s+khoan|cắt\s+lỗ|mua\s+(?:nhà|căn|đất))(?![^\W\d_])|(?<![a-z])ban\s+(?:gap\s+)?(?:nha|can|dat|lo|chung\s+cu|biet\s+thu|studio)(?![a-z]))", re.I)
_SALE_THIRD_TENANT = r"dang\s+(?:co\s+\S+(?:\s+\S+)?\s+|cho\s+(?:\S+\s+){0,3}?)thue|co\s+san\s+khach(?:\s+thue)?|kin\s+khach|nguoi\s+thue\s+hien\s+tai|ben\s+thu\s+(?:3|ba)\s+thue|currently\s+(?:rented|leased|tenanted)|with\s+(?:\S+\s+){0,3}?tenants?|tenants?\s+in\s+place|fully\s+(?:occupied|rented|leased)"
_SALE_THIRD = re.compile(_SALE_THIRD_TENANT)
_SALE_SITTING = re.compile(r"dang\s+thue|hop\s+dong\s+thue|" + _SALE_THIRD_TENANT)
_SALE_YIELD = re.compile(r"\d\s*%\s*(?:/|mot|moi|per|a)?\s*(?:nam|year)|ty\s+suat\s+(?:loi|cho)|yield\s*\W{0,3}\d")
_SALE_DEED = re.compile(r"sổ\s+(?:hồng|đỏ|lâu\s+dài)|sang\s+tên|hđmb|hợp\s+đồng\s+mua\s+bán")
_SALE_TRANSFER = re.compile(r"nhuong\s+lai|sang\s+nhuong")
_SALE_PASS_CONTRACT = re.compile(r"(?:chuyen\s+nhuong|nhuong|sang|pass|ban)\s+(?:lai\s+)?(?:hop\s+dong|hd)(?![a-z])|thue\s+lai\s+(?:hop\s+dong|hd)(?![a-z])|tiep\s+quan\s+(?:hop\s+dong|hd)(?![a-z])")
_SALE_LEASE_LEFT = re.compile(r"(?:hop\s+dong|hd)\s+(?:thue\s+)?con(?![a-z])|con\s+(?:lai\s+)?\d+\s+thang|(?:minh|em|toi)\s+dang\s+thue|(?<![a-z])pass\s+(?:lai|phong|can|nha)(?![a-z])|sublet|sublease|lease\s+(?:transfer|take)|take\s*over")
_SALE_BUILDING = re.compile(r"toan\s+bo\s+toa|nguyen\s+toa|ca\s+toa|toa\s+(?:can\s+ho|nha|chdv)|(?:apartment|serviced|whole|entire)\s+building|day\s+(?:phong|tro)")
_SALE_EARNING = re.compile(r"kin\s+(?:khach|phong)|full\s+(?:khach|phong)|fully\s+(?:occupied|leased|rented)|doanh\s+thu|revenue|cash\s*flow")
_SALE_NOT_ASSET = re.compile(r"cho\s+thue|for\s+rent|lease|rental|doi\s+tac|hop\s+tac|thue\s+thau|can\s+thue|tim\s+thue|con\s+(?:\d+\s+|vai\s+|it\s+|mot\s+)?(?:phong|can)(?![a-z])|phong\s+trong|available|vacan")
SALE_REASON = "là bài đăng bán"
JOB_REASON = "là tin tuyển dụng"
_JOB_WORDS = re.compile(
    r"(?<![a-z0-9])(?:tuyen\s+nhan\s+vien|can\s+tuyen|gui\s+cv|tuyen\s+dung|viec\s+lam)(?![a-z0-9])")
_JOB_RENT_OFFER = re.compile(r"cho\s+thue|for\s+rent|cho\s+muon")


def looks_like_job_post(text):
    """A recruitment post (tuyển nhân viên / cần tuyển / gửi CV / tuyển dụng / việc làm)
    that offers nothing for rent."""
    fold = _strip_accents(_norm(_ascii_digits(str(text or ""))))
    return bool(_JOB_WORDS.search(fold)) and not _JOB_RENT_OFFER.search(fold)


def _looks_like_sale(text):
    """A post that sells: opens with bán, or says for sale, and offers no rent early on.
    A sale post with a sitting tenant still opens with bán and quotes billions."""
    low, fold = _sale_low(text), _sale_fold(text)
    if _SALE_EITHER.search(fold):
        return False                      # offered both ways: still a rental the broker can list
    billed = _SALE_BILLION.search(fold)
    if not billed and (_SALE_PASS_CONTRACT.search(fold) or (_SALE_LEASE_LEFT.search(fold) and not _SALE_OPEN.search(low) and not _SALE_THIRD.search(fold))):
        return False                      # the lease changes hands, not the home: a rental the next tenant can take on
    if not re.match(r"\W*(?:cho\s+thue|for\s+rent|for\s+lease)", fold) and ((_SALE_SELL.search(low) or _SALE_SELL.search(fold)) and (billed or _SALE_SITTING.search(fold) or _SALE_YIELD.search(fold) or _SALE_DEED.search(low)) or (billed and _SALE_THIRD.search(fold))):
        return True                       # the pair decides, wherever the sale word sits, tenant or not; billions with a tenant in place need no sale word
    if not re.match(r"\W*(?:cho\s+thue|for\s+rent|for\s+lease)", fold) and _SALE_TRANSFER.search(fold) and (billed or _SALE_YIELD.search(fold) or _SALE_DEED.search(low)):
        return True                       # "nhuong lai" alone is often a lease, so it needs proof of ownership or a sale price
    if _SALE_BUILDING.search(fold) and (_SALE_EARNING.search(fold) or "dòng tiền" in low) and not _SALE_NOT_ASSET.search(fold):
        return True                       # a whole building that already earns, offered to nobody as a tenant
    billion, rent = _SALE_BILLION.search(fold), _SALE_RENT_OFFER.search(fold)
    if billion and (not rent or billion.start() < rent.start()):
        return True                       # a home priced in billions before any rent word, even with a sitting tenant
    if _SALE_RENT_OFFER.search(fold[:60]):
        return False
    opens = bool(_SALE_OPEN.search(low) or _SALE_EARLY.search(low[:60]))
    if opens and _SALE_BILLION.search(fold):
        return True
    if _SALE_RENT_OFFER.search(fold):
        return False
    return opens or bool(_SALE_ANY.search(low))


def _without_machine_orders(text):
    """The text minus the sentences the description cleaner reads as orders to a machine (SEC9 N8a): "ghi giá bán 3 tỷ"
    planted in a rental must not make it a sale post.  Never raises; the original text on any failure."""
    try:
        from db import descsrc
        cut = descsrc.drop_directive_sentences(text, reading=True)
        return cut if cut.strip() else text
    except Exception:
        return text


def _is_sale_post(text):
    """Apply the rental-shaped nearby-shop exception to the frozen sale rule."""
    text = _without_machine_orders(text)
    folded = _strip_accents(_norm(_ascii_digits(text)))
    rental_bedroom_hint = bool(_rental_price_evidence(folded)) and bool(
        re.search(r"\d+\s*[- ]?\s*(?:pn|phong ngu|bed(?:room)?s?)\b", folded))
    return (_looks_like_sale(text)
            and not (rental_bedroom_hint and not _SALE_BILLION.search(folded)))


def _renter_fold_keep_breve(s):
    """Fold accents but keep "căn" apart from "cần": "can" stays only for cần or plain can."""
    return _strip_accents(_norm(_ascii_digits(s)).replace("ă", "@"))


_RENTER_GREETING = re.compile(r"^\W*(?:hi+|hello+|hey+|xin\s+chao|chao|good\s+(?:morning|afternoon|evening))(?:\s+(?:everyone|everybody|all|guys|there|moi\s+nguoi|ca\s+nha|anh\s+chi|cac\s+ban))?(?![a-z@])\W*")
_RENTER_OFFER_BODY = re.compile(r"cho\s+thue|for\s+rent|vacancy|available|c[a@]n\s+nay|nha\s+nay|lien\s+he\s+xem")
_RENTER_NOT_HOME = re.compile(r"(?:thue|tim|looking\s+for|need)\s+(?:\S+\s+){0,2}?(?:xe|o\s*to|oto|mat\s+bang|mat\s+tien|kiot|van\s+phong|nhan\s+vien|restaurant|office|shop(?:house)?)(?![a-z@])|(?:cat|dog|kitten|puppy|meo|cun)\b[^\n]{0,20}looking")
_RENTER_HEAD = 110
_RENTER_PREFIX_VETO = re.compile(r"(?<![a-z@])(?:phu\s+hop|danh\s+cho|perfect|ideal|great|neu|ban\s+nao|khach\s+nao|lien\s+he|chuyen|nhan)(?![a-z@])")
_RENTER_SUPPLY = re.compile(r"cho\s+thue|cho\s+muon|for\s+rent|available|for\s+lease|sublet|sublease|sang\s+nhuong|pass\s+lai")
_RENTER_WANT_DWELLING = r"(?:c[a@]n\s+ho|chung\s+cu|nha|phong|studio|villa|biet\s+thu|c[a@]n|\d\s*pn|\d\s*phong\s+ngu)"
_RENTER_SEEK_VI = re.compile(
    r"(?<![a-z@])(?:(?:can|muon|dang|hien|tim|kiem)\s+){1,3}thue(?![a-z@])"
    r"|(?<![a-z@])(?:tim|kiem)\s+(?:(?:cho|giup|ho|gap)\s+)?(?:\S+\s+){0,3}?" + _RENTER_WANT_DWELLING + r"(?![a-z@])"
    r"|(?<![a-z@])can\s+(?:(?:gap|1|mot)\s+)*(?:c[a@]n\s+ho|chung\s+cu|nha\s+nguyen\s+c[a@]n|phong\s+tro|\d\s*pn)(?![a-z@])"
    r"|(?<![a-z@])can\s+(?:(?:gap|1|mot)\s+)*c[a@]n\s+(?:(?:\d|mot)\s*(?:phong\s+ngu|pn)|studio)(?![a-z@])"
    r"|(?<![a-z@])(?:(?:anh\s+chi|anh\s+em|ban|ae|ac)\s+nao\s+co|co\s+ai\s+(?:co|cho\s+thue)|ai\s+co)\s+[^\n]{0,60}?" + _RENTER_WANT_DWELLING + r"(?![a-z@])")
_RENTER_SEEK_EN = re.compile(
    r"(?<![a-z])(?:looking\s+(?:for|to\s+rent)|searching\s+for|seeking|in\s+search\s+of|"
    r"(?:i|we)\s+(?:need|want)|needs?|wanted|want\s+to\s+rent|"
    r"anyone\s+(?:has|have|got|know)|does\s+anyone|do\s+you\s+have|is\s+there\s+any)"
    r"(?![a-z])[^\n]{0,70}?(?<![a-z])(?:apartments?|flats?|condos?|studios?|villas?|houses?|rooms?|homes?|place|rentals?|accommodation|(?:\d|one|two|three)[\s-]*(?:br|bed(?:room)?s?))(?![a-z])")
_RENTER_NOT_SEEK = re.compile(r"(?:tim|kiem|can|looking\s+for|seeking|need)\s+(?:\S+\s+){0,2}?(?:khach\s+thue|tenants?|nguoi\s+thue|renters?|occupants?|roommates?|flatmates?|housemates?|professionals?)(?![a-z])|rent\s+out(?![a-z])")
_RENTER_AUDIENCE_BEFORE = re.compile(r"(?:(?<![a-z@])(?:ai|ban|anh\s+chi|quy\s+khach|nhieu\s+(?:ban|nguoi|khach)|cac\s+ban|(?:ban|anh\s+chi|khach)\s+nao)\s+(?:(?:dang|can|muon|van)\s+)+|(?<![a-z])(?:if|whoever|anyone\s+who|those|for\s+anyone|for\s+those)\s+(?:you\s*(?:are|'re)?\s+|who\s+(?:are\s+)?)?(?:still\s+|currently\s+)?|(?<![a-z])are\s+you\s+(?:still\s+|currently\s+)?)$")
_RENTER_SUPPLY_LATER = re.compile(r"(?<![a-z@])(?:em|minh|ben\s+em|ben\s+minh|toi|chung\s+toi)\s+(?:dang\s+|hien\s+|van\s+)?(?:co|con)\s+(?:san\s+|\d+\s+|mot\s+|vai\s+)?(?:c[a@]n|phong|nha|studio)(?![a-z@])|(?<![a-z@])(?:con|trong)\s+(?:\d+|mot)\s+(?:c[a@]n|phong)(?![a-z@])|(?<![a-z])(?:i|we)\s+(?:have|'ve\s+got)\s+(?:one|a|an|some|\d+)\b[^\n.]{0,24}?(?<![a-z])(?:in|apartments?|flats?|studios?|houses?|rooms?|units?|villas?)(?![a-z])|this\s+one\s+is\s+for\s+you|xem\s+tin\s+nay|xem\s+ngay")
_RENTER_AD_REST_NEED = re.compile(r"ngan\s+sach|budget|tai\s+chinh|up\s+to|around|tam\s+\d|duoi\s+\d|toi\s+da|khach\s+(?:em|minh)|\bminh\s+can|\bem\s+can|\b(?:i|we)(?:\s+am|'m|\s+are)?\s+(?:need|look|want)|please\s+(?:help|advise|recommend|suggest|dm|pm|let\s+me)|giup")
_RENTER_MONEY = r"\d[\d.,]*\s*(?:tr(?:ieu)?\d*|million|mil|m|k|usd|vnd|\$|d)?"
_RENTER_RATE = re.compile(r"(?:^|[^\d])(" + _RENTER_MONEY + r")\s*(?:/|per\s+|a\s+|mot\s+|moi\s+)\s*(?:thang|th|month|mo|nguoi|person)(?![a-z])|\$\s*\d+[^\n]{0,3}/\s*(?:thang|month|mo)(?![a-z])")
_RENTER_BUDGET_BEFORE = re.compile(r"(?:ngan\s+sach|budget|tai\s+chinh|tam|khoang|duoi|toi\s+da|max|up\s+to|around|under|below|from|tu)\W*(?:\w+\W+){0,2}$")
_RENTER_DETAIL = re.compile(r"\d\s*(?:pn|br|wc|phong\s+ngu|bed)|noi\s+that|furnished|full\s+do|\d\s*(?:m2|m²|sqm)|ban\s+cong|balcony|may\s+lanh|dieu\s+hoa|san\s+(?:de\s+)?xe|gac|camera|khoa\s+van\s+tay|phong\s+sach|brand\s+new|moi\s+(?:xay|100)|view|walk\s+to")
_RENTER_CONTACT = re.compile(r"(?<![a-z@])(?:lh|lien\s+he|inbox|ib|zalo|contact|call|sdt|dm|pm|nhan\s+tin)(?![a-z@])|(?:\+?84|0)[\d .]{8,}")
_RENTER_AI_OPEN = re.compile(r"^ai\s+(?!co\s+(?!nhu\s+cau))(?!biet)")
_RENTER_OCCUPIED_UNTIL = re.compile(
    r"(?<![a-z@])dang\s+thue\s+(?:toi|den)\s+"
    r"(?:(?:ngay|thang)\s+)?\d{1,2}(?:[/-]\d{1,2}(?:[/-]\d{2,4})?)?(?!\d)")


def _renter_offer_shape(text, need_contact=True):
    """A home described and priced by whoever holds it, not a budget."""
    t = _renter_fold_keep_breve(text)
    if _RENTER_AD_REST_NEED.search(t):
        return False
    fixed = any(not _RENTER_BUDGET_BEFORE.search(t[max(0, m.start() - 28):m.start() + 1]) for m in _RENTER_RATE.finditer(t))
    return bool(fixed and _RENTER_DETAIL.search(t) and (_RENTER_CONTACT.search(t) or not need_contact))


def looks_like_renter_request(text):
    """The opening sentence of the post asks for a home. Offers never reach True."""
    if _is_sale_post(text):
        return False                      # the verdict tries sale first; "dang thue" in a sale means rented out
    foreign = _uc.normalize("NFC", str(text or "")).lower()
    if _FOREIGN_SEEK.search(foreign) and not _FOREIGN_SUPPLY.search(foreign):
        return True                       # ru/zh/ko seeker wording with no offer word
    head = _RENTER_GREETING.sub("", _renter_fold_keep_breve(text).lstrip())[:_RENTER_HEAD]
    head = re.split(r"\n|[.!?](?:\s|$)", head, maxsplit=1)[0]
    if _RENTER_OCCUPIED_UNTIL.search(head):
        return False
    m = _RENTER_SEEK_VI.search(head) or _RENTER_SEEK_EN.search(head)
    if not m or _RENTER_NOT_SEEK.search(head) or _RENTER_NOT_HOME.search(head):
        return False
    before = head[:m.start()]
    if _RENTER_AI_OPEN.search(head) and _renter_offer_shape(text, need_contact=False):
        return False                      # "Ai can thue...": asks the reader, then offers
    if _RENTER_AUDIENCE_BEFORE.search(before) or _RENTER_SUPPLY_LATER.search(_renter_fold_keep_breve(text)):
        return False                      # the seeker is the reader, or the author goes on to offer a home
    first_line = _renter_fold_keep_breve(text).lstrip().split("\n", 1)[0]
    q = first_line.find("?")
    if q >= 0 and q < _RENTER_HEAD:       # a question used as an advert headline: the rest answers it with an offer
        whole = _renter_fold_keep_breve(text)
        rest = whole[whole.find("?") + 1:]
        if _RENTER_OFFER_BODY.search(whole) or _renter_offer_shape(rest) or (len(rest.strip()) > 8 and _rental_price_evidence(rest) and not _RENTER_AD_REST_NEED.search(whole)):
            return False
    return not (_RENTER_SUPPLY.search(before) or _RENTER_PREFIX_VETO.search(before) or len(before.split()) > 8)


def intake_verdict(text, *, photo_context=False):
    """Classify intake text without changing the legacy relevance verdict."""
    text = _without_machine_orders(text)     # SEC9 N8a: a sentence addressed to a machine is not part of the post
    if _is_sale_post(text):
        return "not_rental", SALE_REASON
    if looks_like_job_post(text):
        return "not_rental", JOB_REASON
    if looks_like_renter_request(text):
        return "renter_request", "là nhu cầu tìm thuê nhà"
    relevant, reason = is_rental_relevant(text, photo_context=photo_context)
    return ("listing", reason) if relevant else ("not_rental", reason)


def is_rental_relevant(text, *, photo_context=False):
    """Check if text looks like a rental listing.

    Returns (is_relevant: bool, reason: str).
    Used to auto-reject spam/irrelevant forwards.
    Accepts broker shorthand like "2PN 12tr" — strong signals win
    over length.
    """
    if not text or not text.strip():
        return False, "trống"
    t = _norm(_ascii_digits(text))

    folded = _strip_accents(t)
    explicit_rental_intent = _has_any_keyword(
        folded, RENTAL_INTENT_KEYWORDS)
    # "đầu tư" is common in legitimate whole-building rental ads.  Defer
    # that one spam token when the same post already has strong rent evidence;
    # crypto/loan/recruitment spam remains an unconditional rejection.
    unambiguous_property_keywords = tuple(
        keyword for keyword in RENTAL_PROPERTY_KEYWORDS if keyword != "can")
    strong_rental_hint = bool(_rental_price_evidence(folded)) and (
        _has_any_keyword(t, RENTAL_PROPERTY_KEYWORDS) or
        _has_any_keyword(folded, unambiguous_property_keywords) or
        bool(re.search(r"\d+\s*[- ]?\s*(?:pn|phong ngu|bed(?:room)?s?)\b", folded)))
    # A described, rental-priced home stays a rental when "bán" only
    # describes a nearby shop or activity. Ownership-priced sale posts do not
    # satisfy this rental-price shape and still go through the frozen rule.
    if _is_sale_post(text):
        return False, SALE_REASON

    # Explicit spam → always reject.  Use word boundaries so ``coing`` and
    # ``coincide`` are not rejected for containing the token ``coin``.
    for kw in _SPAM_WORDS:
        if kw in _SPAM_AD_EXEMPT and strong_rental_hint:
            continue
        if _has_keyword(t, kw) or _has_keyword(folded, _strip_accents(kw)):
            return False, f"chứa từ spam: {kw}"

    if (re.search(r"\bthu\s+mua\b", folded)
            and re.search(r"\bxe\s+may\b", folded)
            and not _SALE_RENT_OFFER.search(folded)):
        return False, "là nội dung xe máy"

    # A photo supplies the property context. Clear sale and junk signals were
    # rejected above; every other note keeps the pre-gate photo behaviour.
    if photo_context and re.search(r"\bthanh\s+ly\b", folded):
        return False, "là nội dung thanh lý"
    if photo_context:
        return True, "ok"

    # Strong combo: price + bedrooms/property → accept regardless of length
    # (covers broker shorthand like "2PN 12tr")
    has_price = bool(re.search(r"\d+\s*(?:tr|triệu|k|vnd|m)\d*\b", t)) or _rental_price_evidence(folded)
    has_price = has_price or bool(_MILLION_CU.search(t))
    has_bedrooms = bool(re.search(r"\d+\s*[- ]?\s*(?:pn|phòng ngủ|phong ngu|br|bed(?:room)?s?)\b", t))
    has_property = _has_any_keyword(t, ("căn hộ", "can ho", "chung cư", "chung cu",
                                        "nhà", "phòng", "phong", "villa",
                                        "studio", "penthouse", "townhouse", "shophouse",
                                        "duplex", "condo", "mặt bằng", "mat bang",
                                        "nguyên căn", "nguyen can"))
    has_foreign_property = (_has_any_keyword(t, RENTAL_PROPERTY_KEYWORDS)
                            or _has_any_keyword(
                                folded, unambiguous_property_keywords))
    has_rental_intent = explicit_rental_intent
    # Unaccented ``nha`` is ambiguous ("quý khách nha"), so it only means a
    # house when the same post carries explicit rental intent.
    monthly_price = bool(re.search(
        r"\d+(?:[.,]\d+)?\s*(?:tr|trieu|m|million)?\s*/\s*thang\b",
        folded))
    monthly_home = monthly_price and bool(re.search(
        r"\b(?:nha|can\s+ho|studio|phong|mat\s+bang)\b", folded))
    has_rental_house = ((has_rental_intent or monthly_price)
                        and _has_keyword(folded, "nha"))
    # Vietnamese text may be normalized to accents while the legacy keyword
    # table remains mojibake.  These plain domain words are strong evidence
    # when paired with a rental-shaped price.
    has_plain_property = bool(re.search(
        r"\b(?:can\s+ho|phong|villa|apartment|house|studio|room|mat\s+bang)\b",
        folded))
    if monthly_home or (has_price and (has_bedrooms or has_property
                                       or has_plain_property
                                       or has_rental_house)):
        return True, "ok"

    if has_rental_house:
        return True, "ok"

    if has_bedrooms and re.search(r"furnish|noi\s+that|apartment|can\s+ho|villa|house|room", folded):
        return True, "ok"
    if has_plain_property and re.search(r"furnish|noi\s+that|cho\s+thue|for\s+rent|available|gia\s+\d", folded):
        return True, "ok"

    if has_bedrooms and _has_any_keyword(folded, ("apartment", "villa",
                                                   "studio", "house", "room",
                                                   "căn hộ", "can ho", "phòng",
                                                   "phong")):
        return True, "ok"

    if (re.search(r"\btrong\s+can\b", folded)
            and re.search(r"\b(?:full\s+noi\s+that|gia\s+\d)", folded)):
        return True, "ok"

    # Imported English/foreign posts often put the property and price on
    # separate lines, or omit a price from a location headline.  Require two
    # independent rental signals so a random English sentence is not accepted.
    foreign_signals = sum((has_rental_intent, has_foreign_property,
                           _rental_price_evidence(folded)))
    if foreign_signals >= 2:
        return True, "ok"

    # Too short without strong signals → reject
    if len(text.strip()) < 10:
        return False, "quá ngắn"

    # Count rental signals
    signals = sum(1 for kw in RENTAL_KEYWORDS if _has_keyword(t, kw))

    if signals >= 2:
        return True, "ok"
    return False, "chưa đủ dấu hiệu bất động sản"


def parse_query(text, *, read_budget=False):
    """Extract search filters from a natural-language broker query.

    Examples:
      "cho xem tin 2PN dưới 15tr" -> {"bedrooms": 2.0, "max_price": 15000000.0}
      "tin ở Sơn Trà"             -> {"district": "Sơn Trà"}
      "tin có pet"                -> {"pet_friendly": True}
      "tin còn trống"             -> {"status": "active"}
      "tin đã cho thuê"           -> {"status": "rented"}
    Returns {} if no filters detected.
    """
    t = _norm(text)
    query_text = _strip_accents(str(text or "")).lower()
    f = {}
    studio_is_negated = studio_negated(text)

    # bedrooms
    if re.search(r"\bstudio\b", t) and not studio_is_negated:
        f["bedrooms"] = 0.0
    else:
        m = re.search(r"(\d+)\s*(?:pn|phòng ngủ|phong ngu)", t)
        if m:
            f["bedrooms"] = float(m.group(1))

    # price bounds: "dưới 15tr", "trên 10tr", "từ 8tr đến 12tr", "8-12tr"
    m = re.search(r"(?:dưới|duoi|dưới|dưới)\s*(\d+(?:[.,]\d+)?)\s*(?:tr|triệu|mil)",
                  t)
    if m:
        f["max_price"] = float(m.group(1).replace(",", ".")) * 1_000_000
    m = re.search(r"(?:trên|tren|từ|tu)\s*(\d+(?:[.,]\d+)?)\s*(?:tr|triệu|mil)", t)
    if m:
        f["min_price"] = float(m.group(1).replace(",", ".")) * 1_000_000
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)\s*(?:tr|triệu|mil)",
                  t)
    if m:
        f["min_price"] = float(m.group(1).replace(",", ".")) * 1_000_000
        f["max_price"] = float(m.group(2).replace(",", ".")) * 1_000_000

    money = r"(\d+(?:[.,]\d+)?)\s*(tr|triệu|mil|củ|k|đ|đồng)(?![\w])"
    m = re.search(r"(?:budget\s+)?đến\s+" + money + r"(?:/tháng)?", t)
    if not m:
        m = re.search(r"(?:tối\s+đa|max)\s+" + money, t)
    approx = False
    if not m:
        m = re.search(r"(?:tầm|khoảng)\s+" + money, t)
        approx = bool(m)
    if m:
        unit = m.group(2)
        factor = 1000 if unit == "k" else 1_000_000 if unit in ("tr", "triệu", "mil", "củ") else 1
        f["max_price"] = _parse_number(m.group(1)) * factor
        if approx:
            f["budget_approx"] = True
    m = re.search(r"(?:từ|tu)\s+(\d+(?:[.,]\d+)?)\s*(tr|triệu|mil)?\s+đến\s+"
                  r"(\d+(?:[.,]\d+)?)\s*(tr|triệu|mil)", t)
    if m:
        if not m.group(2):
            f["min_price"] = _parse_number(m.group(1)) * 1_000_000
        f["max_price"] = _parse_number(m.group(3)) * 1_000_000
    if not m:
        m = re.search(r"(?:tu)\s+(\d+(?:[.,]\d+)?)\s*(tr|triệu|trieu|mil)?\s+den\s+"
                      r"(\d+(?:[.,]\d+)?)\s*(tr|triệu|trieu|mil)", t)
        if m:
            f["min_price"] = _parse_number(m.group(1)) * 1_000_000
            f["max_price"] = _parse_number(m.group(3)) * 1_000_000
    # Every "from X to Y" budget keeps both ends, with or without bedrooms.
    m = re.search(r"(?:từ|tu)\s+(\d+(?:[.,]\d+)?)\s*(tr|triệu|trieu|mil)?\s+(?:đến|den)\s+"
                  r"(\d+(?:[.,]\d+)?)\s*(tr|triệu|trieu|mil)", t)
    if m:
        f["min_price"] = _parse_number(m.group(1)) * 1_000_000
        f["max_price"] = _parse_number(m.group(3)) * 1_000_000

    # Owner decision 23/10: sub-million budgets are not actionable budgets.
    if f.get("max_price") is not None and f["max_price"] < 1_000_000:
        f.pop("max_price", None)
        f.pop("budget_approx", None)
    if read_budget and f.get("min_price") is None and f.get("max_price") is None:
        from broker_clients.client_request import read_budget as read_free_text_budget
        budget = read_free_text_budget(text)
        if budget["min_price"] is not None:
            f["min_price"] = budget["min_price"]
        if budget["max_price"] is not None:
            f["max_price"] = budget["max_price"]
        if budget.get("budget_approx"):
            f["budget_approx"] = True

    # RUIFIX7 A2: the "under 15m" ceiling lives in client_request (one rule for the renter and the broker).
    if f.get("max_price") is None:
        from broker_clients.client_request import under_ceiling
        ceiling = under_ceiling(t)
        if ceiling is not None:
            f["max_price"] = ceiling

    numeric = [int(x) for x in re.findall(r"(\d+)\s*(?:pn|phòng ngủ|phong ngu)", t)]
    if not studio_negated and re.search(r"\bstudio\b", t) and numeric:
        f["accepted_bedrooms"] = list(dict.fromkeys(["studio"] + numeric))
    elif numeric and re.search(r"(?:cũng được|hoặc|\bor\b)", t):
        f["accepted_bedrooms"] = list(dict.fromkeys(numeric))

    units = r"(?:pn\b|phong ngu\b|bedrooms?\b|br\b|beds?\b|bd\b)"
    choices = []
    for m in re.finditer(r"\b(\d+)\s+(?:hoac|hay|or)\s+(\d+)\s*" + units, query_text):
        choices.extend((int(m.group(1)), int(m.group(2))))
    for m in re.finditer(r"tu\s+(\d+)\s*" + units + r"\s+den\s+(\d+)\s*" + units, query_text):
        choices.extend(range(int(m.group(1)), int(m.group(2)) + 1))
    for m in re.finditer(r"\b(\d+)\s*[-–—]\s*(\d+)\s*" + units, query_text):
        lo, hi = int(m.group(1)), int(m.group(2))
        if 0 < lo < hi <= 10 and hi - lo <= 3:
            choices.extend(range(lo, hi + 1))
    choices.extend(int(m.group(1)) for m in re.finditer(r"(\d+)\s*[-]?\s*" + units, query_text))
    choices = list(dict.fromkeys(choices))
    # Client bedroom needs use lower bounds from four upward.  Keep the
    # scalar for legacy readers, but expose the canonical range in the list.
    plus_counts = set()
    for m in re.finditer(r"(?:tu|it nhat|toi thieu|at least)\s+(\d+)\s*" + units, query_text):
        if not re.match(r"\s*(?:den)\b|\s*-\s*\d", query_text[m.end():]):
            plus_counts.add(int(m.group(1)))
    for m in re.finditer(r"(\d+)\s*(?:pn\s*\+|\+\s*pn|phong ngu\s+tro len|pn\s+tro len|bedrooms?\s+or\s+more)", query_text):
        plus_counts.add(int(m.group(1)))
        if int(m.group(1)) not in choices:
            choices.append(int(m.group(1)))
    bedroom_range_or_alt = bool(re.search(r"\d+\s*(?:[-/–—]|hoac|hay|or)\s*\d+\s*" + units, query_text)
                                         or re.search(r"tu\s+\d+\s*" + units + r"\s+den\s+\d+\s*" + units, query_text))
    if not bedroom_range_or_alt and len(set(choices)) == 1 and 4 <= choices[0] <= 10:
        plus_counts.add(choices[0])
    from db.clients import bedroom_or_more
    choices = [f"{n}+" if n in plus_counts and n <= 10 else n for n in choices]
    numeric_counts = [bedroom_or_more(x) if bedroom_or_more(x) is not None else int(x)
                      for x in choices]
    if studio_is_negated:
        f.pop("accepted_bedrooms", None)
        if choices:
            f["bedrooms"] = float(min(numeric_counts))
        else:
            f.pop("bedrooms", None)
    elif choices and re.search(r"\bstudio\b", t):
        f["bedrooms"] = 0.0
        f["accepted_bedrooms"] = list(dict.fromkeys(["studio"] + choices))
    elif choices:
        f["bedrooms"] = float(min(numeric_counts))
        if bedroom_range_or_alt or re.search(r"(?:cung duoc|\bhoac\b|\bhay\b|\bor\b|tu\s+\d+\s*" + units + r"\s+den\s+\d+)", query_text) or any(
                bedroom_or_more(value) is not None for value in choices):
            f["accepted_bedrooms"] = choices

    # district
    dist, _ = parse_district(text)
    if dist:
        f["district"] = dist

    # building
    bld, _ = parse_building(text)
    if bld:
        f["building_name"] = bld

    # pet
    if re.search(r"có pet|nuôi pet|pet friendly|cho pet", t):
        f["pet_friendly"] = True
    elif re.search(r"không pet|ko pet|cấm pet", t):
        f["pet_friendly"] = False

    # status
    if re.search(r"đã cho thuê|da cho thue|đã thuê", t):
        f["status"] = "rented"
    elif re.search(r"còn trống|con trong|đang trống|dang trong|còn tin", t):
        f["status"] = "active"

    # property type
    ptype, _ = parse_property_type(text)
    if ptype == "studio" and studio_is_negated:
        ptype, _ = parse_property_type(text, skip_negated_studio=True)
    if ptype == "room" and not re.search(r"\bphong\s+tro\b", _strip_accents(t)) and re.search(
            r"\b(?:phong ngu|phong tam|phong khach|phong ve sinh|phong wc|phong bep|phong lam viec)\b",
            _strip_accents(t)):
        ptype = None
    if ptype:
        f["property_type"] = ptype

    # English client extras belong to the shared query reader so bot and web
    # persist the same values.  Require an ownership/accompaniment phrase;
    # merely mentioning a pet-friendly home is not a client pet declaration.
    english_pet = re.search(
        r"\b(?:(?:i|we)\s+(?:have|own|keep)|with|(?:i|we)\s+(?:will\s+)?bring(?:ing)?|bring(?:ing)?)\s+"
        r"((?:(?:my|our|a|an|one|two|small|large|little)\s+)*(?:dogs?|cats?|pets?))\b",
        query_text,
    )
    if english_pet:
        f["pets"] = english_pet.group(1).strip()

    lease = re.search(
        r"\b(?:lease\s+(\d+)\s*[- ]?\s*(months?|years?)(?![- ]old\b)|"
        r"(\d+)\s*[- ]?\s*(months?|years?)(?![- ]old\b)\s+lease\b|"
        r"(?:rent|stay|staying)\s+for\s+(\d+)\s+(months?)(?![- ]old\b)|"
        r"(?<!deposit\s)(?<!upfront\s)(?<!advance\s)(?<!in\s)"
        r"for\s+(\d+)\s+(months?)(?![- ]old\b)|"
        r"(\d+)-(years?)(?![- ]old\b))",
        query_text,
    )
    if lease:
        amount = int(lease.group(1) or lease.group(3) or lease.group(5) or lease.group(7) or lease.group(9))
        unit = lease.group(2) or lease.group(4) or lease.group(6) or lease.group(8) or lease.group(10)
        months = amount * 12 if unit.startswith("year") else amount
        if 1 <= months <= 60:
            f["lease_months"] = months

    return f


if __name__ == "__main__":
    samples = [
        "CHO THUÊ MONARCHY B12.04 1PN 12TR FULL NT tầng 12, cho nuôi pet. LH 0905123456",
        "Cho thuê căn hộ 2PN 75m2 ở Sơn Trà, giá 15 triệu/tháng, cọc 1. Zalo 0796.646.636",
        "Nhà 3 tầng Hải Châu cho thuê",
    ]
    for s in samples:
        r = parse_listing(s, photo_count=5)
        print("IN :", s)
        print("OUT:", r["fields"])
        print("MISS:", r["missing"])
        print("SAY:", reflective_summary(r))
        print()
    print("--- query parsing ---")
    for q in [
        "cho xem tin 2PN dưới 15tr",
        "tìm tin ở Sơn Trà có pet",
        "tin nào còn trống vậy em",
        "cho e xem tin đã cho thuê",
        "lọc tin monarchy từ 10tr đến 15tr",
    ]:
        print("Q  :", q)
        print("  ->", parse_query(q), "| is_query:", looks_like_query(q))
