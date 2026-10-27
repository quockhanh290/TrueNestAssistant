"""Regex-based Vietnamese rental listing parser (MVP).

Extracts structured fields from free-form broker posts.
Returns: {field: value} plus per-field confidence and missing critical fields.
"""
import re

from listing_codes import pet_friendly_from_policy

# ---------------------------------------------------------------- constants

DISTRICTS = [
    "Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Thanh Khê",
    "Hòa Vang",
]
# common short forms brokers use
DISTRICT_ALIASES = {
    "son tra": "Sơn Trà",
    "hai chau": "Hải Châu",
    "ngu hanh son": "Ngũ Hành Sơn",
    "lien chieu": "Liên Chiểu",
    "cam le": "Cẩm Lệ",
    "thanh khe": "Thanh Khê",
    "hoa vang": "Hòa Vang",
}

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
    raw = str(text or "").lower()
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
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num):
        return float(num.replace(",", "").replace(".", ""))
    return float(num.replace(",", "."))


def parse_price(text):
    """12tr, 12 triệu, 12,000,000, 12.000.000, $500 -> VND float."""
    t = _norm(text)
    # A nightly/weekly quote is not a monthly rent.  Keep it unread so the
    # intake asks again instead of silently storing the wrong unit.
    if re.search(r"(?:/|per\s+)(?:night|day|week)|\b(?:nightly|daily|weekly)\b",
                 t):
        return None, None
    # "12tr" / "12 tr" / "12triệu" / "12 triệu"
    m = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(?:triệu\b|trieu\b|trieuj\b|mil\b|củ\b|tr(?![^\W\d_]))"
        r"(?:(\d{1,3})(?!\d|[^\W\d_])| (\d{1,3})(?=$|[^\w\s]|\r?\n))?",
        t,
    )
    if m:
        value = _parse_number(m.group(1)) * 1_000_000
        trailing = m.group(2) or m.group(3)
        if trailing:
            value += int(trailing) * 10 ** (6 - len(trailing))
        return value, "high"
    # "$500" / "500$" / "500 usd"
    m = re.search(r"\$\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*(?:usd|\$)", t)
    if m:
        val = _parse_number(m.group(1) or m.group(2))
        return val * 26_000, "medium"
    # "Rent: 18,500,000" / "rent 18500000" (English prefix)
    m = re.search(r"(?:rent|price)\s*[:\-]?\s*(\d[\d.,]{5,})", t)
    if m:
        return float(m.group(1).replace(",", "").replace(".", "")), "medium"
    # "12,000,000" / "12.000.000" / "12000000" near price keywords
    m = re.search(r"(?:giá|gia|price)\s*[:\-]?\s*(\d[\d.,]{5,})", t)
    if m:
        return float(m.group(1).replace(",", "").replace(".", "")), "medium"
    # "18,500,000 VND/month" / "18,500,000 VND" / "18.5M VND"
    m = re.search(r"(\d{1,3}(?:[.,]\d{3})+)(?!\s*m2\b)\s*(?:vnd|vnđ|đồng)?\s*(?:/month|/mo|/tháng|/thang)?", t)
    if m:
        return float(m.group(1).replace(",", "").replace(".", "")), "medium"
    m = re.search(r"(\d{1,3}(?:[.,]\d{3})+)(?!\s*m2\b)\s*(?:đ|vnd|/tháng|/thang)?", t)
    if m:
        return float(m.group(1).replace(",", "").replace(".", "")), "medium"
    return None, None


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


def _listing_bedroom_count(t):
    m = re.search(r"(\d+)\s*[-]?\s*(?:pn\b|phong ngu\b|bedrooms?\b|br\b|bd\b)", t)
    return float(m.group(1)) if m else None


def _listing_has_multiple_room_types(t):
    """Return whether a studio listing names several room types."""
    count_re = r"(\d+)\s*[-]?\s*(?:pn\b|phong ngu\b|bedrooms?\b|br\b|beds?\b|bd\b)"
    values = {int(n) for n in re.findall(count_re, t)}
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
        count = _listing_bedroom_count(folded)
        if count is not None:
            if _listing_has_multiple_room_types(folded):
                return None, None
            return count, "high"
        if _studio_is_business(folded):
            return None, None
    if re.search(r"\bstudio\b", t) and not studio_negated(text):
        return 0.0, "high"
    m = re.search(r"(\d+)\s*[-]?\s*(?:bedrooms?|br\b|bed\b|bd\b)", t)
    if m:
        return float(m.group(1)), "high"
    m = re.search(r"(\d+)\s*(?:pn|phòng ngủ|phong ngu|bed)", t)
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


def parse_area(text):
    t = _norm(text)
    m = re.search(r"(\d[\d.,]*)\s*m2\b", t)
    if m:
        try:
            return _parse_number(m.group(1)), "high"
        except ValueError:
            pass
    return None, None


def parse_district(text):
    # One shared area guesser returns the matching (old-district) level.
    try:
        import locations as _loc
        hit = _loc.guess_area(text)
        if hit.get("district"):
            return hit["district"], "high"
    except Exception:
        pass
    t = _norm(text)
    for d in DISTRICTS:
        if d.lower() in t:
            return d, "high"
    for alias, canon in DISTRICT_ALIASES.items():
        if alias in t:
            return canon, "medium"
    # English with "District" suffix: "Son Tra District", "Hai Chau District"
    for alias, canon in DISTRICT_ALIASES.items():
        if alias + " district" in t or alias + " dist" in t:
            return canon, "high"
    return None, None


def parse_street(text):
    """Extract street name from English/Vietnamese listings.

    First tries the real 3682-street catalog (high confidence), then falls
    back to regex extraction for unlisted streets.
    Returns street name or None.
    """
    # 1. Real catalog street mentioned in text?
    try:
        import locations as _loc
        hit = _loc.find_street_in_text(text)
        if hit:
            return hit, "high"
    except Exception:
        pass
    # 2. Regex fallback (existing logic)
    # "Location: 630 Vo Nguyen Giap St, Son Tra" or "Address: ..."
    m = re.search(
        r"(?:location|address|địa chỉ|dia chi)\s*:\s*"
        r"(?:\d+\s+)?([A-Za-zÀ-ỹ][A-Za-zÀ-ỹ\s]+?)"
        r"(?:\s+(?:st|street|str|đường|duong))?",
        text, re.I)
    if m:
        street = m.group(1).strip().rstrip(",")
        # Don't return if it's just a number or too short
        if len(street) >= 4 and re.search(r"[a-zA-ZÀ-ỹ]", street):
            return street, "medium"
    # "630 Vo Nguyen Giap" pattern: number + capitalized words
    m = re.search(r"\b\d{1,4}\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\b", text)
    if m:
        return m.group(1).strip(), "low"
    return None, None


def parse_building(text):
    # Preserve explicit all-caps project tokens before catalog fuzzy matching
    # can shorten them to a generic catalog hit such as "Tower".
    m = re.search(r"\b(?:căn|can|toà|toa)\s+([A-Z][A-Z0-9-]{2,})\b", str(text or ""))
    if m:
        return m.group(1), "high"
    # catalog first: names + aliases, accent-insensitive (Khanh's curated list)
    try:
        import buildings as _bld
        entry = _bld.find_building(text)
        if entry:
            return entry["name"], "high"
    except Exception:
        pass
    # fallback: legacy hardcoded list
    t = _norm(text)
    for b in BUILDINGS:
        if b.lower() in t:
            # canonicalise Muong Thanh spelling
            if b.lower() in ("muong thanh",):
                return "Mường Thanh", "high"
            return b, "high"
    # Imported posts often use an all-caps project name not present in the
    # catalog (for example ``căn SIM-TOWER-E2E``).  Keep this narrow so
    # ordinary "căn hộ" does not become a building.
    m = re.search(r"\b(?:căn|can|toà|toa)\s+([A-Z][A-Z0-9-]{2,})\b", str(text or ""))
    if m:
        return m.group(1), "medium"
    return None, None


def parse_building_entry(text):
    """Catalog entry for a building mention (for location auto-fill)."""
    try:
        import buildings as _bld
        return _bld.find_building(text)
    except Exception:
        return None


def parse_floor_unit(text):
    t = _norm(text)
    floor, unit = None, None
    m = re.search(r"tầng\s*(\d+)", t)
    if m:
        floor = int(m.group(1))
    # unit codes like B12.04, P308, 401, A-12-05
    m = re.search(r"\b([A-Z]?\d{1,2}[.\-]\d{2,4})\b", text.upper())
    if m:
        unit = m.group(1)
    else:
        m = re.search(r"(?:căn|can|phòng|phong)\s+([A-Z0-9.\-]{2,8})", text, re.I)
        if m and re.search(r"\d", m.group(1)):
            unit = m.group(1).upper()
    return floor, unit


def parse_property_type(text, skip_negated_studio=False):
    t = _norm(text)
    for key, val in PROPERTY_TYPES.items():
        if key == "studio" and skip_negated_studio:
            folded = _strip_accents(str(text or "")).lower()
            if studio_negated(text) or _studio_is_business(folded):
                continue
        if key in t:
            return val, "medium"
    return None, None


def parse_furnishing(text):
    t = _norm(text)
    if re.search(r"fully?\s+furnished|full\s*(?:nội thất|noi that|nt|furnish)", t):
        return "full", "high"
    if re.search(r"nội thất cơ bản|noi that co ban|basic furnish", t):
        return "basic", "medium"
    if re.search(r"nhà trống|nha trong|trống|không nội thất|unfurnish", t):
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


def parse_availability(text):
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
    date = r"(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)"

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
    m = re.search(r"available\s+from\s+(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)", t)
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
    t = _norm(text)
    out = {}
    m = re.search(r"cọc\s*(\d+)\s*(?:tháng|thang|th)\b", t)
    if m:
        out["deposit_months"] = (int(m.group(1)), "high")
    m = re.search(r"(?:deposit|security\s+deposit)\s*(?:is|:)?\s*(\d+(?:\.\d+)?)\s*months?\b", t)
    if m:
        value = float(m.group(1))
        out["deposit_months"] = (int(value) if value.is_integer() else value, "high")
    m = re.search(r"(?:hđ|hợp đồng|hop dong)\s*(\d+)\s*(?:-\s*(\d+))?\s*tháng", t)
    if m:
        out["min_lease_months"] = (int(m.group(1)), "medium")
    m = re.search(r"(?:thuê tối thiểu|thue toi thieu|min(?:imum)?\s+(?:lease\s*)?)\s*(\d+(?:[.,]\d+)?)\s*(?:tháng|thang|months?|mo)\b", t)
    if m:
        value = float(m.group(1).replace(",", "."))
        if 1 <= value <= 60:
            out["min_lease_months"] = (int(value) if value.is_integer() else value, "medium")
    clean = _strip_accents(str(text or "")).lower().replace(",", ".")
    m = re.search(r"(?:coc|dat coc)\s*(\d+(?:\.\d+)?)\s*(?:thang|th)\b", clean)
    if m:
        out["deposit_months"] = (float(m.group(1)), "high")
    if re.search(r"(?:khong coc|coc\s*0(?:\.0+)?(?!\.\d))\b", clean):
        out["deposit_months"] = (0.0, "high")
    m = re.search(r"(?:coc|dat coc)\s*(?:nua|1\s*thang\s+ruoi)\b", clean)
    if m:
        out["deposit_months"] = (0.5 if "nua" in m.group(0) else 1.5, "high")
    # Canonical folded rules: years require a lease keyword and never
    # override an explicit minimum-month value.
    clean = _strip_accents(str(text or "")).lower().replace(",", ".")
    explicit = re.search(r"(?:thue toi thieu|min(?:imum)? lease|hop dong|hd)\s*(\d+(?:\.\d+)?)\s*(?:thang|months?|mo)\b", clean)
    if explicit:
        months = float(explicit.group(1))
        if 1 <= months <= 60:
            out["min_lease_months"] = (int(months) if months.is_integer() else months, "medium")
    range_months = re.search(r"(\d+(?:\.\d+)?)\s*thang(?:\s*[-–—]\s*\d+(?:\.\d+)?\s*thang)?\s*[-–—]\s*\d+(?:\.\d+)?\s*nam", clean)
    range_context = clean[max(0, range_months.start() - 32):range_months.start()] if range_months else ""
    payment_range = bool(range_months and re.search(r"thanh\s*toan\s*$", range_context))
    if range_months and not payment_range and "min_lease_months" not in out:
        value = float(range_months.group(1))
        out["min_lease_months"] = (int(value) if value.is_integer() else value, "medium")
    years = re.search(r"(?:(?<!full )(?<![a-z])hd|\b(?:hop dong|lease)\b|\bthue\s+toi\s+thieu\b|min(?:imum)?\s+lease|(?<!da cho )\bthue\b)\s*(?:tu\s+)?(\d+(?:\.\d+)?)\s*nam\b", clean)
    if years and "min_lease_months" not in out:
        months = float(years.group(1)) * 12
        if 1 <= months <= 60:
            out["min_lease_months"] = (int(months) if months.is_integer() else months, "medium")
    if "min_lease_months" in out and not 1 <= float(out["min_lease_months"][0]) <= 60:
        out.pop("min_lease_months")
    return out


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
    return labels


# ---------------------------------------------------------------- main

def parse_listing(text, photo_count=0):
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

    price, c = parse_price(text)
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
        import locations as _loc
        area_levels = _loc.guess_area(text)
    except Exception:
        area_levels = {"district": None, "ward": None}
    dist = area_levels.get("district")
    set_field("district", dist, "high" if dist else None)
    set_field("ward", area_levels.get("ward"), "high" if area_levels.get("ward") else None)

    street, c = parse_street(text)
    set_field("street", street, c)

    avail, c = parse_availability(text)
    set_field("availability_note", avail, c)
    if avail == "available":
        set_field("available_from", normalize_available_from("now"), c)
    elif isinstance(avail, str) and avail.startswith("from "):
        normalized = normalize_available_from(avail[5:])
        set_field("available_from", normalized if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(normalized or "")) else None, c)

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

    floor, unit = parse_floor_unit(text)
    set_field("floor_number", floor, "high" if floor else None)
    set_field("unit_number", unit, "medium" if unit else None)

    ptype, c = parse_property_type(text, skip_negated_studio=True)
    set_field("property_type", ptype, c)

    furn, c = parse_furnishing(text)
    set_field("furnishing", furn, c)

    pet, c = parse_pet(text)
    if pet is not None:
        fields["pet_policy"] = pet
        fields["pet_friendly"] = pet_friendly_from_policy(pet)
        conf["pet_policy"] = c

    for k, (v, c) in parse_deposit_lease(text).items():
        set_field(k, v, c)

    hl = parse_highlights(text)
    if hl:
        fields["highlights"] = hl
        conf["highlights"] = "medium"

    if photo_count:
        fields["photo_count"] = photo_count
        conf["photo_count"] = "high"

    missing = [field for field in CRITICAL
               if field == "photos" and photo_count < 1
               or field != "photos" and not fields.get(field)]

    return {"fields": fields, "confidence": conf, "missing": missing}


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
    "căn hộ", "can ho", "chung cư", "chung cu", "nhà", "nha",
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

SPAM_KEYWORDS = [
    # financial scams
    "vay tiền", "vay tien", "lãi suất thấp", "coin", "crypto",
    "đầu tư", "dau tu", "forex", "chứng khoán",
    # unrelated ads
    "khuyến mãi", "khuyen mai", "giảm giá sốc", "sale off",
    "mỹ phẩm", "my pham", "thực phẩm chức năng",
    # irrelevant
    "tuyển dụng", "tuyen dung", "việc làm", "viec lam",
]


def is_rental_relevant(text):
    """Check if text looks like a rental listing.

    Returns (is_relevant: bool, reason: str).
    Used to auto-reject spam/irrelevant forwards.
    Accepts broker shorthand like "2PN 12tr" — strong signals win
    over length.
    """
    if not text or not text.strip():
        return False, "trống"
    t = _norm(text)

    # Explicit spam → always reject
    for kw in SPAM_KEYWORDS:
        if kw in t:
            return False, f"chứa từ spam: {kw}"

    # Strong combo: price + bedrooms/property → accept regardless of length
    # (covers broker shorthand like "2PN 12tr")
    has_price = bool(re.search(r"\d+\s*(?:tr|triệu|k|vnd)", t))
    has_bedrooms = bool(re.search(r"\d+\s*(?:pn|phòng ngủ|phong ngu|br)\b", t))
    has_property = any(kw in t for kw in
                       ["căn hộ", "can ho", "chung cư", "nhà", "phòng",
                        "villa", "studio", "penthouse"])
    if has_price and (has_bedrooms or has_property):
        return True, "ok"

    # Too short without strong signals → reject
    if len(text.strip()) < 10:
        return False, "quá ngắn"

    # Count rental signals
    signals = sum(1 for kw in RENTAL_KEYWORDS if kw in t)

    if signals >= 2:
        return True, "ok"
    return False, "không giống tin cho thuê"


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
        from client_request import read_budget as read_free_text_budget
        budget = read_free_text_budget(text)
        if budget["min_price"] is not None:
            f["min_price"] = budget["min_price"]
        if budget["max_price"] is not None:
            f["max_price"] = budget["max_price"]
        if budget.get("budget_approx"):
            f["budget_approx"] = True

    numeric = [int(x) for x in re.findall(r"(\d+)\s*(?:pn|phòng ngủ|phong ngu)", t)]
    if not studio_negated and re.search(r"\bstudio\b", t) and numeric:
        f["accepted_bedrooms"] = list(dict.fromkeys(["studio"] + numeric))
    elif numeric and re.search(r"(?:cũng được|hoặc|\bor\b)", t):
        f["accepted_bedrooms"] = list(dict.fromkeys(numeric))

    query_text = _strip_accents(str(text or "")).lower()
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
