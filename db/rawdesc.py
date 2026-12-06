"""Source-post description drafts, contact scrubbing, and broker ownership flags.

``draft_from_source`` only produces a preview.  DESCSRC never writes that preview
until the broker explicitly chooses it.  Nothing here imports Telegram or web code.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import threading
import unicodedata
from contextlib import closing

from . import core, descsrc
from .reply_ai_budget import _day_bounds

log = logging.getLogger(__name__)

MIN_SOURCE_LETTERS = 40
MAX_SENTENCES = 3
MAX_CHARS = 700

# ----------------------------------------------------------------------------- hard contact rule

_CONTACT = re.compile(
    r"zalo|whats\s{0,1}app|telegram|viber|wechat|kakao|\bline id|e-?mail|hotline|\bcontact|liên hệ|lien he|inbox"
    r"|\bcall\b|gọi|https?:|www\.|t\.me|\.com\b|\.vn\b|\.homes|@\w|facebook|fanpage|follow|\bdm\b|nhắn tin"
    r"|\btel\b|\bsdt\b|\bsđt\b|\bphone\b|\bmobile\b|booking|đặt phòng|hẹn xem"
    r"|(?:schedule|arrange)\s+(?:a\s+)?(?:viewing|visit)", re.I)
_INVITE = re.compile(
    r"\b(?:message|text|ping|reach out|get in touch)\b"
    r"|\b(?:arrange|book|schedule|hẹn)\b.{0,25}(?:viewing|visit|tour|lịch|xem)"
    r"|\bnhắn\b|\bib\b", re.I)
_PHONE_RUN = re.compile(r"\+?\d(?:[\s.\-()]{0,2}\d){7,}")
_TITLE_EN = re.compile(r"\b(?i:mr|mrs|ms|miss|mister|madam|sir)\b\.?\s+([^\W\d_][\w'’-]*)")
_TITLE_VI = re.compile(r"\b(?i:anh|chị|cô|chú|em)\s+([^\W\d_][\w'’-]*)")
_NAME_AFTER_VERB = re.compile(
    r"\b(?i:message|text|call|contact|liên hệ|nhắn|gọi)\s+(?:(?i:to|cho)\s+)?([^\W\d_][\w'’-]*)")
_PAREN = re.compile(r"\(([^()\n\d]{1,20})\)")
_HANDLE = re.compile(r"@(\w+)")
_CONTACT_LINE = re.compile(
    r"zalo|whats\s{0,1}app|telegram|viber|sđt|sdt|phone|\btel\b|hotline|\+?\d[\d\s.\-()]{7,}\d", re.I)
_NOT_NAMES = {"mr", "mrs", "ms", "miss", "mister", "madam", "sir", "zalo", "whatsapp", "telegram", "viber",
              "us", "me", "now", "the", "for", "to", "if", "today", "directly"}
_ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|St|Miss)\.$", re.I)
_URL = re.compile(r"(?:https?://|www\.)\S+|\bt\.me/\S+|\b[\w-]+\.(?:com|vn|homes)\b\S*", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_AT = re.compile(r"@\w+")


def _upper_first(word):
    return bool(word) and word[0].isupper()


def _is_place_name(group):
    """SEC6 5.2: a bracket holding a district / ward / street name (also in ko/zh/ru) is a place, not a contact."""
    value = (group or "").strip()
    if not value:
        return False
    try:
        from moderation import offtopic
        from geo import cities
        low = value.lower()
        for key, names in offtopic.LOCAL_DISTRICTS.items():
            if low == key.lower() or any(low == name.lower() for name in names):
                return True
        folded = offtopic._fold(value)
        if folded in cities.all_folded_districts():
            return True
        if len(value.split()) < 2:
            return False
        from intake import parser as _parser
        hit = _parser._stable_catalog_street(value, allow_bare_area=True)
        return bool(hit) and offtopic._fold(hit) == folded
    except Exception:  # pragma: no cover - a lookup failure keeps the bracket as a name (safe side)
        return False


def contact_names(raw_text):
    """Names the source itself gives for the contact person (a title name, a bracket, a handle...)."""
    text = raw_text or ""
    names = set()
    for rx in (_TITLE_EN, _TITLE_VI):
        for match in rx.finditer(text):
            if _upper_first(match.group(1)):
                names.add(match.group(1))
    for line in text.splitlines():
        if _CONTACT_LINE.search(line):
            for match in _PAREN.finditer(line):
                if _is_place_name(match.group(1)):
                    continue
                for word in re.findall(r"[^\W\d_][\w'’-]*", match.group(1)):
                    names.add(word)
    for match in _NAME_AFTER_VERB.finditer(text):
        word = match.group(1)
        if _upper_first(word):
            names.add(word)
    for match in _HANDLE.finditer(text):
        names.add(match.group(1))
    # A title word itself (Mr, a Vietnamese address word...) is not a name; the title regexes decide which.
    return {n for n in names if n.lower() not in _NOT_NAMES and not _TITLE_VI.fullmatch(n + " x")}


def _split_sentences(text):
    pieces = []
    for part in re.split(r"(?<=[.!?…])\s+|\n+", text or ""):
        part = part.strip()
        if not part:
            continue
        if pieces and _ABBREV.search(pieces[-1]):
            pieces[-1] = pieces[-1] + " " + part
        else:
            pieces.append(part)
    return pieces


def _names_hit(sentence, names):
    for name in names:
        flags = 0 if len(name) <= 3 else re.I
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", sentence, flags):
            return True
    return False


def _leaks(sentence, names):
    if _CONTACT.search(sentence) or _INVITE.search(sentence):
        return True
    if _PHONE_RUN.search(sentence):
        return True
    for rx in (_TITLE_EN, _TITLE_VI):
        if any(_upper_first(m.group(1)) for m in rx.finditer(sentence)):
            return True
    return bool(names) and _names_hit(sentence, names)


def scrub_contacts(text, raw_text=""):
    """Drop every sentence that carries a contact; keep the others in order."""
    names = contact_names(raw_text)
    kept = [s for s in _split_sentences(text) if not _leaks(s, names)]
    return " ".join(kept)


def _has_vi_marks(sentence):
    for ch in unicodedata.normalize("NFD", sentence):
        if ch in "đĐ" or unicodedata.category(ch) == "Mn":
            return True
    return False


# ----------------------------------------------------------------------------- RAWDESC3: check and compose

MAX_FEATURES_IN = 24
MAX_FEATURES = 24
MAX_VI_CHARS = 90
MAX_VI_WORDS = 14
MIN_QUOTE_WORDS = 2
MIN_QUOTE_LETTERS = 8

# Concept table (spec 3.1): (group, vi regex, words that must be in the quote). Order = rank.
_CONCEPTS = (
    (1, r"hồ bơi|bể bơi", r"pool|hồ bơi|bể bơi"),
    (1, r"gym|phòng tập|thể hình", r"gym|fitness|phòng tập|thể hình"),
    (1, r"xông hơi|sauna", r"sauna|steam|xông hơi"),
    (1, r"jacuzzi|bồn sục", r"jacuzzi|hot tub|whirlpool|bồn sục"),
    (1, r"thang máy", r"elevator|lift|thang máy"),
    (1, r"đậu xe|đỗ xe|đậu ô tô|bãi xe|hầm xe|để xe|hầm đậu",
     r"parking|garage|car park|hầm|đậu xe|đỗ xe|đậu ô tô|bãi xe|để xe"),
    (2, r"lò nướng", r"oven|lò nướng"),
    (1, r"bbq|(?<!lò )nướng", r"bbq|barbecue|grill|nướng"),
    (1, r"sân thượng", r"rooftop|roof|sân thượng"),
    (1, r"sân vườn|vườn", r"garden|yard|vườn"),
    (1, r"bảo vệ|an ninh", r"secur\w*|guard|bảo vệ|an ninh"),
    (2, r"ban công", r"balcon|ban công"),
    (2, r"bồn tắm", r"bathtub|tub|bồn tắm"),
    (2, r"máy giặt", r"washing|washer|laundry|máy giặt"),
    (3, r"biển", r"sea(?![a-z])|seaview|seaside|seafront|beach|ocean|biển"),
    (3, r"sông", r"river|sông"),
)
def _fold_pattern(pattern):
    text = unicodedata.normalize("NFD", pattern).replace("đ", "d")
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


_CONCEPTS = tuple((g, re.compile(v, re.I), re.compile(r"(?<!\w)(?:" + q + ")", re.I),
                   re.compile(r"(?<!\w)(?:" + _fold_pattern(q) + ")", re.I)) for g, v, q in _CONCEPTS)
_LABELS = {1: "Tiện ích", 2: "Trong căn", 3: "Ngoài ra"}
_ITEM_SPLIT = re.compile(r"[,;/|&+•·]|(?:^|\s)[-–—](?:\s|$)")
_PRICE_VI = re.compile(
    r"(?<!theo )(?<!\w)giá(?!\w)|\$\s*\d"
    r"|\d[\d.,]*\s*(?:tr|triệu|trieu|million|k|nghìn|nghin|vnd|đ|đồng|usd|pn|phòng ngủ|wc|phòng tắm|m2|m²)(?!\w)",
    re.I)


def _norm(text):
    """Quote/post comparison form: NFC, casefold, every run of non-letter/digit -> one space."""
    text = unicodedata.normalize("NFC", text or "").casefold()
    return re.sub(r"[\W_]+", " ", text).strip()


def _fold(text):
    text = unicodedata.normalize("NFD", (text or "")).replace("đ", "d").replace("Đ", "d")
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return _norm(text)


def _whole_items(source):
    items = set()
    for line in (source or "").splitlines():
        items.add(_norm(line))
        for part in _ITEM_SPLIT.split(line):
            items.add(_norm(part))
    items.discard("")
    return items


def _quote_status(quote, source, vi=None):
    """'ok', 'quote_not_found' or 'quote_too_short'. DESCFIX4: a short quote is fine when ``vi`` is a known
    amenity concept that the quote itself supports (Sauna, ban công, sân vườn)."""
    q, s = _norm(quote), _norm(source)
    if not q or (" " + q + " ") not in (" " + s + " "):
        return "quote_not_found"
    if len(q.split()) >= MIN_QUOTE_WORDS and sum(1 for ch in q if ch.isalpha()) >= MIN_QUOTE_LETTERS:
        return "ok"
    if q in _whole_items(source):
        return "ok"
    if vi and sum(1 for ch in q if ch.isalpha()) >= 5 and any(vi_rx.search(unicodedata.normalize("NFC", vi)) for _g, vi_rx, _s, _u in _CONCEPTS) \
            and _vi_supported(vi, quote):
        return "ok"
    return "quote_too_short"


def quote_in_source(quote, source):
    """True when ``quote`` is really in ``source`` (whole words, case/space/punctuation ignored) and not too vague."""
    return _quote_status(quote, source) == "ok"


def _concept_rank(vi):
    text = unicodedata.normalize("NFC", vi or "")
    for index, (group, vi_rx, _src, _unacc) in enumerate(_CONCEPTS):
        if vi_rx.search(text):
            return group, index
    return 3, len(_CONCEPTS)


def _vi_supported(vi, quote):
    text, q = unicodedata.normalize("NFC", vi or ""), unicodedata.normalize("NFC", quote or "")
    fq = _fold(q)
    return all(src.search(q) or unacc.search(fq) for _g, vi_rx, src, unacc in _CONCEPTS if vi_rx.search(text))


def _known_places(known):
    out = []
    for key in ("street", "ward", "district", "building_name"):
        value = _fold(str((known or {}).get(key) or ""))
        if value:
            out.append(value)
    return out


_HIGH_SAID = re.compile(r"high[\s-]*floor|higher floor|tang cao|tang thuong cao")
_FLOOR_NUM = re.compile(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s*floor|floor\s*(\d{1,2})|\b(?:tang|lau)\s*(\d{1,2})")
_HIGH_FLOOR_N = re.compile(r"high[\s-]*floor\s*[:\s]\s*([1-3])(?!\d)")
_ROOM_AFTER = re.compile(r"\s*(?:bedrooms?|beds?|br|b|r|pn|phong|rooms?)(?![a-z])")
_PARTIAL_SEA = re.compile(r"partial\w*\s+(?:sea|ocean|beach)|partial\w*\s+\w+\s+view|mot phan")
_BIKE_OK = re.compile(r"bicycl|xe dap|cycl")
_CORNER_OK = re.compile(r"corner|\bgoc\b")
_BED_OK = re.compile(r"\bbeds?\b|bedsheets?|bedding|bed linen|\blinen|giuong|\bking\b|\bqueen\b|\bbunk")


def _overclaim(vi, source):
    """DESCFIX D2: a reason when the feature says more than the post, else None."""
    fv, fs = _fold(vi), _fold(source)
    if "tang cao" in fv and _HIGH_FLOOR_N.search(fs):
        after = _HIGH_FLOOR_N.search(fs)
        if not _ROOM_AFTER.match(fs, after.end(1)) and not any(
                int(n) >= 4 for n in re.findall(r"\d{1,2}", fs[after.start(1):after.start(1) + 40])[:1]):
            return "overclaim_high_floor"
    if "tang cao" in fv and not _HIGH_SAID.search(fs):
        nums = [int(g) for m in _FLOOR_NUM.finditer(fs) for g in m.groups() if g]
        if not any(n >= 10 for n in nums):
            return "overclaim_high_floor"
    if ("bien" in fv and re.search(r"\bview\b|tam nhin|huong", fv) and "mot phan" not in fv
            and "partial" not in fv and _PARTIAL_SEA.search(fs)):
        return "overclaim_partial_view"
    if "xe dap" in fv and not _BIKE_OK.search(fs):
        return "overclaim_bike"
    if re.search(r"\bgoc\b", fv) and not _CORNER_OK.search(fs):
        return "overclaim_corner"
    if "giuong" in fv and not _BED_OK.search(fs):
        return "overclaim_bed"
    return None


# DESCFIX2 (owner 09/11): what has its own line in the app never enters the description.
_OWN_VI = (
    ("deposit", re.compile(r"đặt cọc|(?<!\w)cọc(?!\w)|deposit", re.I)),
    ("lease", re.compile(r"thuê\s+(?:tối thiểu|dài hạn|ngắn hạn|theo tháng|từ|\d)|tối thiểu\s+\d|hợp đồng|dài hạn|ngắn hạn"
                         r"|theo tháng|\d+(?:\s*[-–]\s*\d+)?\s*tháng|lâu dài|ở lâu", re.I)),
    ("pets", re.compile(r"thú cưng|(?<!\w)(?:chó|mèo)(?!\w)|\bpets?\b", re.I)),
    ("utilities", re.compile(r"(?:điện|nước)[^,.]{0,25}(?:theo|giá|phí|tính|đồng hồ|miễn phí|bao gồm)"
                             r"|(?:giá|phí|tiền)[^,.]{0,15}(?:điện|nước)", re.I)),
)
_OWN_QUOTE = {
    "deposit": re.compile(r"deposit|đặt cọc|(?<!\w)cọc", re.I),
    "lease": re.compile(r"minimum|min\.?\s+(?:stay|lease)|long[\s-]*term|short[\s-]*term|month[\s-]*to[\s-]*month"
                        r"|long\s+stay|lease|contract|hợp đồng|lâu dài|\d\s*[-–]?\s*months?|tháng|dài hạn|ngắn hạn", re.I),
    "pets": re.compile(r"\bpets?\b|\bdogs?\b|\bcats?\b|thú cưng|chó|mèo", re.I),
    "utilities": re.compile(r"electric|water|utilit|điện|nước", re.I),
}
_VIEW_TARGETS = (
    (r"công viên", r"park"), (r"núi", r"mountain|hill"), (r"biển", r"sea|ocean|beach|biển"),
    (r"sông", r"river|sông"), (r"thành phố", r"city|skyline|thành phố"), (r"vườn", r"garden|vườn"),
    (r"cây xanh", r"green|tree|cây"), (r"hồ bơi", r"pool|hồ bơi"), (r"phố đi bộ", r"walking street|phố đi bộ"),
    (r"cầu", r"bridge|cầu"), (r"hồ(?! bơi)", r"lake|hồ"), (r"sân golf", r"golf"),
)
_NEARBY_LIST = re.compile(
    r"(?:walk|minutes?|mins?|drive|ride|steps?|km|near|close to|nearby|gần|cách|đi bộ)[^:\n]{0,90}:\s*[^\n]*$", re.I)
_RENT_PRICE = re.compile(r"\d{1,3}(?:[.,]\d{3}){2,}|(?<![\w.])\d{1,2}(?:[.,]\d)?\s*(m|tr|triệu|million)(?!\w)", re.I)
_RANGE_GAP = re.compile(r"^\s*(?:[-–—]|đến|to)\s*$", re.I)
_M_AFTER = re.compile(r"^\s*(?:/|per\b|a month|month|tháng|vnd|đ|₫)", re.I)
_M_BEFORE_OK = re.compile(r"(?:giá|price|rent|thuê)[^\n]{0,15}$", re.I)
_M_BEFORE_NO = re.compile(r"(?:ngang|rộng|dài|mặt tiền|wide|width|\bx)\s*$", re.I)


def _rent_value(text):
    """Rent-sized amount (>= 3 million VND) as a number, else None (fees such as 1.2M or 100,000 are not rents)."""
    if re.search(r"\d{1,3}(?:[.,]\d{3}){2,}", text):
        value = float(re.sub(r"\D", "", text))
        return value if value >= 3_000_000 else None
    m = re.match(r"\d{1,2}(?:[.,]\d)?", text)
    value = float(m.group(0).replace(",", ".")) if m else 0
    return value * 1_000_000 if value >= 3 else None


# DESCFIX3: an evaluative adjective in "vi" needs its word in the quote itself (not elsewhere in the post).
_ADJECTIVES = (
    (r"yên tĩnh|yên bình|thanh bình|tĩnh lặng", r"quiet|peaceful|calm|tranquil|serene|silent|yên|tĩnh|thanh bình"),
    (r"rộng(?!\s*\d)", r"spacious|large|big|wide|panoram|generous|roomy|expansive|huge|ample|rộng"),
    (r"thoáng", r"airy|breezy|bright|open|ventilat|light|thoáng|sáng"),
    (r"sang trọng|cao cấp", r"luxur|premium|high[\s-]*end|high[\s-]*(?:quality|class|grade)|elegant|upscale|deluxe|sang trọng|cao cấp"),
    (r"hiện đại", r"modern|contemporary|hiện đại"),
    (r"mới", r"new|renovat|refurb|remodel|fresh|recent|mới"),
    (r"sạch", r"clean|tidy|hygien|sạch"),
    (r"riêng", r"private|own|separate|dedicated|personal|ensuite|en-suite|individual|exclusive|independent|privac|riêng"),
    (r"ấm cúng", r"co[sz]y|warm|snug|ấm cúng|ấm áp"),
    (r"đầy đủ", r"fully|full|\ball\b|equipped|complete|furnished|furnishings|stocked|everything|đầy đủ|đủ"),
    (r"khô", r"dry|khô"),
)
_ADJECTIVES = tuple((re.compile(r"(?<!\w)(?:" + v + r")(?!\w)", re.I), re.compile(q, re.I),
                     re.compile(_fold_pattern(q), re.I)) for v, q in _ADJECTIVES)


def _adjective_overclaim(vi, quote):
    text = unicodedata.normalize("NFC", vi)
    q = unicodedata.normalize("NFC", quote)
    fq = _fold(q)
    for vi_rx, q_rx, q_fold in _ADJECTIVES:
        if vi_rx.search(text) and not q_rx.search(q) and not q_fold.search(fq):
            return "overclaim_adjective"
    return None


_FUEL_VI = (
    (re.compile(r"\bgas\b|\bbep ga\b|\blpg\b"), re.compile(r"\bgas\b|\bga\b|\blpg\b")),
    (re.compile(r"dien tu|induction"), re.compile(r"induction|dien tu")),
    (re.compile(r"hong ngoai|infrared"), re.compile(r"infrared|hong ngoai")),
)
_DONE_VI = re.compile(r"\b(?:da|moi)\s+(?:cai tao|sua|nang cap)")
_DONE_Q = re.compile(r"renovated|refurbished|remodelled|remodeled|upgraded|\bda\b|\bmoi\b")
_HEDGE_Q = re.compile(r"co the|can be|theo nhu cau|on request|\btuy\b")
_AD_START = re.compile(r"^(?:nhan|chuyen|cung cap|we (?:also )?offer|we provide)\b")
_AD_WORD = re.compile(r"thiet ke|thi cong|sua chua|ky gui|mua ban|dich vu|design|construction")
_NATURE_VI = re.compile(r"cay xanh|cay coi|nhieu cay")
_NATURE_Q = re.compile(r"green|\btrees?\b|\bplants?\b|garden|\bpark|\bcay\b|vuon")


def _overclaim_new(vi, quote):
    """DESCFIX4: invented fuel type, 'already renovated' from 'can be renovated', a broker's service advert, trees."""
    fv, fq = _fold(vi), _fold(quote)
    for vi_rx, q_rx in _FUEL_VI:
        if vi_rx.search(fv) and not q_rx.search(fq):
            return "overclaim_fuel"
    if _DONE_VI.search(fv) and (not _DONE_Q.search(fq) or _HEDGE_Q.search(fq)):
        return "overclaim_done"
    if _AD_START.search(fq) and _AD_WORD.search(fq):
        return "overclaim_service_ad"
    if _NATURE_VI.search(fv) and not _NATURE_Q.search(fq):
        return "overclaim_nature"
    return None


def _own_line(vi, quote):
    for name, rx in _OWN_VI:
        if rx.search(vi) and _OWN_QUOTE[name].search(quote):
            return name
    return None


def _rent_matches(source):
    """[(start, end, value)] of rent-sized amounts: a range 'A - B' is one price, 'NNm' is millions only with money context."""
    out, last_end = [], None
    for m in _RENT_PRICE.finditer(source):
        if (m.group(1) or "").lower() == "m":
            before, after = source[max(0, m.start() - 20):m.start()], source[m.end():m.end() + 14]
            if _M_BEFORE_NO.search(before) or not (_M_AFTER.search(after) or _M_BEFORE_OK.search(before)):
                continue
        value = _rent_value(m.group(0))
        if value is None:
            continue
        if last_end is not None and _RANGE_GAP.match(source[last_end:m.start()]):
            last_end = m.end()
            continue
        last_end = m.end()
        out.append((m.start(), m.end(), value))
    return out


def _overclaim_ctx(vi, quote, source):
    """DESCFIX2: view target absent from the quote, view taken from a nearby-place list, feature of one priced unit."""
    text = unicodedata.normalize("NFC", vi)
    q = unicodedata.normalize("NFC", quote)
    if re.search(r"view|tầm nhìn|nhìn ra|hướng", text, re.I):
        for vi_rx, src_rx in _VIEW_TARGETS:
            if (re.search(vi_rx, text, re.I) and not re.search(src_rx, q, re.I)
                    and not re.search(_fold_pattern(src_rx), _fold(q), re.I)):
                return "overclaim_view_target"
    pos = _norm(source)
    start = -1
    m = re.search(re.escape(quote.strip()), source, re.I)
    if m:
        start = m.start()
        end = m.end()
        if re.search(r"view|tầm nhìn|nhìn ra", text, re.I) and _NEARBY_LIST.search(source[max(0, start - 160):start]):
            return "overclaim_view_nearby"
        found = _rent_matches(source)
        prices = {v for _s, _e, v in found}
        tail = re.split(r"[\n.!?]", source[end:end + 60])[0]
        head = re.split(r"(?:[.!?|;,]\s|\n)", source[max(0, start - 45):start])[-1]
        head_from = start - len(head)
        if len(prices) >= 2 and any((end <= s0 < end + len(tail)) or (head_from <= s0 < start) for s0, _e, _v in found):
            return "overclaim_unit_feature"
    return None


_GENERIC_PLACE = {_fold(w) for w in ("nhà hàng", "quán ăn", "homestay", "villa", "café", "cafe", "khách sạn",
                                     "căn hộ", "chung cư")}
_NEAR_VI = re.compile(r"^ ?(?:gan|cach|di bo|ke ben|canh|sat|toi)\b")
_NEAR_Q = re.compile(r"\bnear\b|next to|\bwalk|close to|\bminutes?\b")
_COUNT_RX = re.compile(r"\d+\s*(?=(?:phòng ngủ|pn|wc|phòng tắm)(?!\w))|\d+(?:[.,]\d+)?\s*(?:m2|m²)(?!\w)", re.I)
_TYPE_WORDS = {"can", "ho", "nha", "phong", "ngu", "tam", "wc", "pn", "studio", "villa", "biet", "thu", "penthouse",
               "bo", "cuc", "voi", "co", "va"}
_LOANWORDS = ("smart tv", "wi fi", "wifi", "internet", "tivi", "netflix", "sofa", "bbq", "spa", "tv")


def _cut_counts(vi):
    """DESCFIX4 C8: drop the room/area number from vi; None when what is left is a price or only a house type."""
    cut = re.sub(r"\s{2,}", " ", _COUNT_RX.sub(" ", vi))
    cut = re.sub(r"\s+,", ",", cut).strip(" ,;")
    if not cut or _PRICE_VI.search(cut):
        return None
    words = _fold(cut).split()
    if all(w in _TYPE_WORDS for w in words):
        return None
    return cut


def _only_loanwords(vi):
    rest = _fold(vi)
    for w in _LOANWORDS:
        rest = re.sub(r"(?<![a-z0-9])" + w + r"(?![a-z0-9])", " ", rest)
    return not rest.strip(" 0123456789") and rest != _fold(vi)


def check_features(features, *, source, raw_text, known):
    """AI feature list -> (kept, drops). kept = [{"vi", "quote", "group", "rank", "pos"}] in text order."""
    names = contact_names(raw_text)
    places = _known_places(known)
    # a district/ward name inside a distance ("cách phố cổ Hội An 2,5 km") is a near/far feature, not the address
    wide_places = {_fold(str((known or {}).get(k) or "")) for k in ("ward", "district")} - {""}
    nsource = " " + _norm(source) + " "
    kept, drops, seen = [], {}, set()

    def drop(reason):
        drops[reason] = drops.get(reason, 0) + 1

    for item in list(features or [])[:MAX_FEATURES_IN]:
        if not (isinstance(item, dict) and isinstance(item.get("vi"), str) and isinstance(item.get("quote"), str)):
            drop("malformed")
            continue
        vi, quote = item["vi"].strip(), item["quote"]
        vi = re.sub(r"[\s.!?,;:…]+$", "", vi)
        if (not vi or len(vi) > MAX_VI_CHARS or len(vi.split()) > MAX_VI_WORDS
                or re.search(r"[.!?]\s", vi)):
            drop("shape")
            continue
        status = _quote_status(quote, source, vi)
        if status != "ok":
            drop(status)
            continue
        if _leaks(vi, names) or _leaks(quote, names):
            drop("contact")
            continue
        folded = " " + _fold(vi) + " "
        hits = [place for place in places if (" " + place + " ") in folded and place not in _GENERIC_PLACE]
        if _NEAR_VI.search(folded) or _NEAR_Q.search(_fold(quote)):
            street = _fold(str((known or {}).get("street") or ""))
            hits = [place for place in hits if place == street]  # near/far is never a ward, district or building
        if hits and not (set(hits) <= wide_places and re.search(r"\bcach\b|\d\s*(?:km|m|phut)\b", folded)):
            drop("known_place")
            continue
        if _PRICE_VI.search(vi):
            vi = _cut_counts(vi)
            if vi is None:
                drop("known_price")
                continue
        if not _vi_supported(vi, quote):
            drop("vi_unsupported")
            continue
        own = _own_line(vi, quote)
        if own:
            drop("own_line_" + own)
            continue
        reason = _overclaim(vi, source) or _overclaim_ctx(vi, quote, source) or _adjective_overclaim(vi, quote) \
            or _overclaim_new(vi, quote)
        if reason:
            drop(reason)
            continue
        group, rank = _concept_rank(vi)
        if not _has_vi_marks(vi) and rank == len(_CONCEPTS) and not _only_loanwords(vi):
            drop("not_vietnamese")
            continue
        key = _norm(vi)
        if key in seen:
            drop("duplicate")
            continue
        seen.add(key)
        pos = nsource.find(" " + _norm(quote) + " ")
        kept.append({"vi": vi, "quote": quote, "group": group, "rank": rank, "pos": pos})
    kept.sort(key=lambda f: (f["group"], f["rank"], f["pos"]))
    if len(kept) > MAX_FEATURES:
        drops["over_limit"] = len(kept) - MAX_FEATURES
        kept = kept[:MAX_FEATURES]
    return kept, drops


def _lower_first(vi):
    if len(vi) > 1 and vi[0].isupper() and vi[1].islower():
        return vi[0].lower() + vi[1:]
    return vi


def _compose(kept):
    sentences = []
    for group in (1, 2, 3):
        parts = [_lower_first(f["vi"]) for f in kept if f["group"] == group]
        if parts:
            sentences.append(_LABELS[group] + ": " + ", ".join(parts) + ".")
    return " ".join(sentences)


def compose_description(kept):
    """Deterministic text from the checked features: one labelled sentence per group, at most MAX_CHARS."""
    kept = sorted(kept or [], key=lambda f: (f["group"], f["rank"], f["pos"]))
    text = _compose(kept)
    while text and len(text) > MAX_CHARS:
        kept = kept[:-1]
        text = _compose(kept)
    return text


# ----------------------------------------------------------------------------- RAWDESC4: machine road (non-Vietnamese)

VI_SHARE = 0.4


def is_vietnamese(source):
    """True when at least VI_SHARE of the words carry a Vietnamese-only letter (NFKC first)."""
    from . import post_lang
    text = unicodedata.normalize("NFKC", source or "")
    words = post_lang._LETTER_WORD.findall(text)
    if not words:
        return False
    return post_lang.vietnamese_word_count(text) / len(words) >= VI_SHARE


# (group, code, sub-pattern the matched text must satisfy or None, label); the order is the rank.
_MACHINE_AMENITIES = (
    (1, "pool", None, "hồ bơi"),
    (1, "gym", None, "gym"),
    (1, "spa_sauna", r"sauna|xong hoi|steam", "xông hơi"),
    (1, "spa_sauna", r"\bspa\b", "spa"),
    (1, "spa_sauna", r"jacuzzi|suc", "jacuzzi"),
    (1, "elevator", None, "thang máy"),
    (1, "parking", None, "chỗ đậu xe"),
    (1, "bbq", None, "khu BBQ"),
    (1, "rooftop_terrace", r"roof|san thuong", "sân thượng"),
    (1, "garden", r"garden|san vuon", "sân vườn"),
    (1, "security", r"camera|cctv", "camera an ninh"),
    (1, "security", r"guard|bao ve", "bảo vệ"),
    (1, "security", r"security|an ninh", "an ninh"),
    (2, "balcony", None, "ban công"),
    (2, "bathtub", None, "bồn tắm"),
    (2, "washing_machine", None, "máy giặt"),
    (2, "dryer", None, "máy sấy"),
)
_MACHINE_VIEWS = (("sea", "view biển"), ("river", "view sông"), ("city", "view thành phố"),
                  ("mountain", "view núi"), ("bridge", "view cầu"), ("park_garden", "view công viên/cây xanh"),
                  ("pool", "view hồ bơi"), ("lake", "view hồ"), ("street", "view đường phố"),
                  ("panorama", "view toàn cảnh"))
_CLAUSE_END = "\n.;|,•!?"
# PARSEA: ONE context filter for every machine-read amenity (rawdesc features + the `amenities` field).
_NEG_FILL = (r"(?:(?:private|own|street|car|motor(?:bike)?|bike|available|any|a|an|the|rieng|chung|tu|o to|oto|xe may|gas|electric|induction|"
             r"free|covered|dedicated|public|shared|inside|indoor|outdoor|phong|khu|cho|bai|room|area)\s+){0,3}")
_NEG_BEFORE = re.compile(r"(?<![a-z0-9])(?:no|not|without|non|khong(?: co)?|chua co|ko co|k co|chua)\s+" + _NEG_FILL
                         + r"$|[❌✖✗🚫⛔]\s*" + _NEG_FILL + r"$")
_NEG_AFTER = re.compile(r"^\s*[:\-–=]\s*(?:no|none|n/a|khong(?: co)?|ko)\s*$|^\s*(?:is |are )?(?:not available|unavailable)|^\s*(?:and [a-z ]{1,20})?(?:excluded|not included|not incl|khong bao gom|ko bao gom|(?:is|are|will be) not)(?![a-z0-9])")
_NEAR_BEFORE = re.compile(r"(?<![a-z0-9])(?:near(?:by)?|close to|next to|walk(?:ing)?|minutes?|mins?|phut|di bo|gan|cach|canh|ben canh|"
                          r"xung quanh|around|surrounded by|toi)(?![a-z0-9])")
_NEAR_AFTER = re.compile(r"^\s*nearby")
_NEARBY_TAIL = re.compile(r"^[^.!?\n]{0,60}?\b(?:nearby|around)\s*(?:$|[\n.,;!?)\]|•])")
_NEARBY_OWN_SUBJECT = re.compile(r"(?<![a-z0-9])(?:many|lots|plenty|nhieu|amenit\w*|tien ich|facilit\w*)(?![a-z0-9])")
# AMENFP: negation / exclusion that reaches the amenity through a "/" or "or" ("no receptionist/security guard") or a bracketed
# list ("not including bills (management fee, electric, wifi)").
_NEG_SLASH_BEFORE = re.compile(r"(?<![a-z0-9])(?:no|not|without|khong co|ko co|chua co)\s+(?:[a-z]+\s+){0,2}[a-z]+\s*(?:/|\sor\s|\shoac\s)\s*" + _NEG_FILL + r"$")
_EXCLUDE_BEFORE = re.compile(r"(?<![a-z0-9])(?:not including|excluding|exclusive of|excludes?|not included|khong bao gom|chua bao gom|chua gom|chua tinh|ko bao gom|exclude)(?![a-z0-9])[^.!?|•"+"\n"+"]{0,70}$")
# AMENFP: proper names that contain an amenity word ("Hiyori Garden Tower", "Vo An Ninh" street).
_NAME_AFTER = re.compile(r"^\s*(?:tower|plaza|residences?|city|complex|hotel|resort|square|park|bay|palace|apartments?|hills?|court)(?![a-z0-9])")
_STREET_NAME_BEFORE = re.compile(r"(?<![a-z0-9])(?:vo|duong|pho|street)\s+$")
_FEE_BEFORE = re.compile(r"(?<![a-z0-9])(?:dien|phi|tien|chi phi|fees?|charges?|cost|costs|bill)\s+$")
_LAYOUT_BEFORE = re.compile(r"(?:phong khach|living ?room|phong ngu|cong nang)\s*[,/&+|:-]*\s*(?:va\s+|and\s+)?$")
_ROOM_COUNT = re.compile(r"cong nang|\d\s*(?:pn|phong ngu|bedrooms?|br|wc|baths?|bathrooms?|phong ve sinh)(?![a-z0-9])")
_ROOM_LIST_AFTER = re.compile(r"^[^.!?\n]{0,40}?\d\s*(?:pn|phong ngu|bedrooms?|br|wc|baths?|bathrooms?|phong ve sinh)(?![a-z0-9])")
_PLACE_ONLY_BEFORE = re.compile(r"(?:laundry|drying|dryer|washing|washer|giat(?: say)?|phoi|may say|may giat)\s+$|(?:dryers?|washers?|washing machines?|may say|may giat|laundry)\s+(?:[a-z]+\s+){0,3}(?:on|at|in|tren|o)\s+(?:the\s+)?$")
_LAYOUT_NEXT = re.compile(r"^\s*(?:[,/&+|:.•\n-]+\s*)?(?:\d|full|noi that|fully)")
# PARSEA2 rules (blind sample 2): the amenity word names a possible use of a space, or an item not a facility.
_SPACE_FOR_BEFORE = re.compile(r"(?:space|area|room|corner|kgian|khu vuc|goc)\s+(?:[a-z]+\s+){0,6}(?:for|as|lam|de|dung lam|used (?:as|for))\s+(?:a\s+|an\s+|your\s+|the\s+)?$")
_SPACE_FOR_AFTER = re.compile(r"^\s*[(\[]\s*(?:[a-z]+\s+){0,2}(?:space|area|room|corner|kgian)\s+(?:for|de|cho)\b")
_UTENSIL_FOR_BEFORE = re.compile(r"(?:utensils?|tools?|items?|things?|stuff|supplies|dung cu)\s+(?:for\s+)?$")
_NEARNESS_BEFORE = re.compile(r"(?<![a-z0-9])(?:close to|near(?:by)?|next to|within walking|walking distance|gan|cach|ben canh)(?![a-z0-9])")
# Kitchen "owned" by a strong word (riêng/đầy đủ/full/private/equipped); a bare adjective (hiện đại, rộng, đẹp) is not.
_KITCHEN_OWN = re.compile(r"^\s*(?:rieng|day du|full|co |tien nghi|private|equipped)")
_KITCHEN_WEAK_ADJ = re.compile(r"^\s*(?:rong|hien dai|nho|dep|modern)\s*")
_BARE_QUALITY_AFTER = re.compile(r"^\s*(?:rat\s+)?(?:tot|on|dam bao|tuyet doi|an toan|yen tinh|yen binh|good|great|safe|excellent)(?![a-z0-9])")
_STREET_WORD = re.compile(r"(?<![a-z0-9])(?:duong|pho|street|road|alley|hem|kiet|khu|dan cu|neighbo(?:u)?rhood)(?![a-z0-9])")
_BUILDING_WORD = re.compile(r"(?<![a-z0-9])(?:toa nha|building|chung cu|cong|tang|24/7|24h|camera|apartment|tower)(?![a-z0-9])")
_NOT_AMENITY_AFTER = re.compile(r"^\s*(?:tables?|fees?|charges?|cost|costs|deposit)(?![a-z0-9])")
_ROOF_HOST = re.compile(r"^\s*(?:(?!terrace|garden|area|deck|bbq|with|and|va|co|view)[a-z-]+\s+){0,3}"
                        r"(?:pools?|bar|gym|cafe|restaurant|lounge)(?![a-z0-9])")
_COMMON_AREA_BEFORE = re.compile(r"(?:common|public|shared)\s+(?:areas?|spaces?)\s+$")
_COMMON_AREA_AFTER = re.compile(r"^\s*(?:khu|khu vuc|common|chung|hanh lang|cau thang|sanh|lobby|corridor)(?![a-z0-9])")
_AREA_BEFORE = re.compile(r"(?:khu(?: dan cu| vuc| pho| o| nha)?|vung|area|neighbo(?:u)?rhood|district|phuong)\s+(?:[a-z]+\s+){0,2}$")
_PARTIAL_AFTER = re.compile(r"^\s*(?:available\s+)?(?:in|for|at|only in)\s+(?:selected|some|certain|specific|few)\s+(?:units?|rooms?|apartments?)|^\s*(?:o|chi o|co o)\s+(?:mot so|vai|nhung)\s+(?:can|phong)|^\s*tuy\s+(?:can|phong)")
_WITH_BEFORE = re.compile(r"(?<![a-z0-9])(?:with|voi)\s+(?:an?\s+)?$")
_WITHOUT_BEFORE = re.compile(r"(?<![a-z0-9])without\s+(?:an?\s+)?$")
_SENT_BREAK = "\n.!?"
_AREA_WORD = re.compile(r"(?:khu|vung|quanh|area|neighbo(?:u)?rhood|surround|around|nearby|xung|lan can|gan day|ben ngoai)")
_LIST_LABEL = re.compile(r"(?:xung quanh|surrounding|around|nearby|gan day|lan can|tien ich ngoai|neighbo(?:u)?rhood)[^.!?\n]*$")
_DIST_AFTER = re.compile(r"^\s*(?:gan|cach|ngay (?:canh|gan|duoi)|\(?\s*\d+\s*(?:m|km|phut|min|mins|minutes?)\b|nearby|within)")
_VIEW_BEFORE = re.compile(r"(?:view|tam nhin|nhin)\s+(?:of\s+|from\s+|ra\s+|toi\s+)?(?:the\s+)?$")
_BIZ_BEFORE = re.compile(r"van phong|office|kinh doanh|business|phu hop|suitable|thich hop|ket hop")
# AMENFP: an amenity word that is one item of a run of neighbourhood services ("near the supermarket, gym, bank") is the area.
_SERVICE_PLACE = (r"(?:supermarkets?|sieu thi|mini ?marts?|convenience stores?|cua hang tien loi|markets?|cho|restaurants?|nha hang|quan an|"
                  r"quan ca phe|ca phe|cafes?|coffee(?: shops?)?|banks?|ngan hang|schools?|truong(?: hoc)?|hospitals?|benh vien|pharmac(?:y|ies)|"
                  r"nha thuoc|malls?|trung tam thuong mai|co-?working|bars?|pubs?|shops?|stores?)")
_SERVICE_BEFORE = re.compile(r"(?<![a-z0-9])" + _SERVICE_PLACE + r"s?\s*(?:,|&|\+|/|and|va)\s*(?:[a-z]+\s+){0,2}$")
_SERVICE_AFTER = re.compile(r"^\s*(?:,|&|\+|/|and|va)\s*(?:[a-z]+\s+){0,2}" + _SERVICE_PLACE + r"(?![a-z0-9])")
_AMENITIES_AFTER = re.compile(r"^\s*(?:,|&|\+|/|and|va)?\s*(?:nhieu |many |more |other )?(?:tien ich|amenit)")
_OWN_BUILDING = re.compile(r"(?<![a-z0-9])(?:building|toa nha|resort|apartment|chung cu|can ho|tower|villa|house|in-?house|on-?site|included|free)(?![a-z0-9])")
_RUN_SEP = re.compile(r"[^a-z0-9 ,&+/.'()]| - |\.\s")
_FUTURE_AFTER = re.compile(r"^\s*(?:\([^)]*\)\s*)?(?:is |are |will be )?(?:coming|opening|available) (?:in|on|from|next|soon|this)(?![a-z0-9])|^\s*(?:sap|se) (?:co|ra mat|mo|hoan thanh)|^\s*(?:under construction|dang xay|coming soon)")
# AMENFP3: "tổ chức pool party, tiệc BBQ": an event the place suits, not a BBQ area (Vietnamese only: no real English case yet).
_EVENT_BEFORE = re.compile(r"(?<![a-z0-9])to chuc(?![a-z0-9])[^.!?\n]{0,30}$")
_FUTURE_BEFORE = re.compile(r"(?<![a-z0-9])(?:coming soon|upcoming|future|sap co|se co|sap ra mat|opening soon)\s+(?:[a-z]+\s+){0,2}$")
# AMENFP round 2: phrases the shared alias table (data/listing_aliases.json, also used by matching) lacks, read by the auto-fill reader only.
_MACHINE_EXTRA = {
    "security": [r"\ble tan\b(?! (?:toan|trung)\b)", r"\breception(?:ists?)?\b(?! (?:room|hall))", r"\bfront desk\b", r"\bconcierge\b", r"\bdoormen?\b"],
    "parking": [r"\bsan xe\b", r"\bsan (?:de|do|dau)(?: do| duoc)? (?:\d+(?:\s?-\s?\d+)? )?(?:o to|oto|xe)\b", r"\bbai do\b",
                r"\bphong (?:de )?xe(?: may| dap)?\b"],
    "washing_machine": [r"\b(?:private|separate|dedicated|shared|own|in-?unit) laundry\b(?! (?:service|area|room|space|corner|and|&|\+|/))", r"\blaundry (?:facilit\w+|machine)\b",
                        r"\b(?:washer|washing) (?:&|and) dr\w+"],
    "laundry_service": [r"\bgiat (?:ga|chan|goi|do|quan ao)\b", r"\blaundry (?:included|free)\b", r"\bbed ?(?:sheets?|linen)s? laundry"],
    "spa_sauna": [r"\b(?:ho|bon|bon tam) suc\b"],
}
# a bare 24/7 in front of "security" is the building's guard, not the neighbourhood
_STRONG_SEC_BEFORE = re.compile(r"(?:24/7|24/24|24h|24 hours?)\s+(?:(?:high-end|professional|tight|strict|round-the-clock|top-notch)\s+){0,2}$")
_STRONG_SEC_AFTER = re.compile(r"^\s*(?:24/7|24/24|24h|24 hours?)(?![a-z0-9])")
_APPLIANCE = ("washing_machine", "dryer", "ac", "wifi", "bathtub")
_MACHINE_RX = {}


def _machine_regex(code):
    rx = _MACHINE_RX.get(code)
    if rx is None:
        from listings import listing_codes
        rx = _MACHINE_RX[code] = [re.compile(r"(?<![a-z0-9])(?:" + p + r")(?![a-z0-9])")
                                  for p in listing_codes.ALIASES["amenities"][code] + _MACHINE_EXTRA.get(code, [])]
    return rx


def _clause(folded, start, end):
    cs = max([folded.rfind(c, 0, start) for c in _CLAUSE_END] + [-1]) + 1
    ends = [i for i in (folded.find(c, end) for c in _CLAUSE_END) if i >= 0]
    return cs, (min(ends) if ends else len(folded))


def _machine_hit_ok(folded, start, end, code):
    cs, ce = _clause(folded, start, end)
    before, after = folded[cs:start], folded[end:ce]
    before = before.replace("khong gian", "kgian")      # "không gian đỗ xe" is a space, not a negation
    if _NEG_BEFORE.search(before[-40:]) or _NEG_AFTER.match(after) or _NEG_SLASH_BEFORE.search(before[-50:]):
        return False
    if _NEAR_BEFORE.search(before[-12:] if code in _APPLIANCE else before[-30:]) or _NEAR_AFTER.match(after):
        return False
    if code == "washing_machine" and re.fullmatch(r"laundry facilit\w*", folded[start:end]):
        return False                                    # a facility claim alone does not state that a washing machine exists
    tail = _NEARBY_TAIL.match(folded[end:end + 80])
    if tail and not _NEARBY_OWN_SUBJECT.search(tail.group(0)):
        return False
    if _NOT_AMENITY_AFTER.match(folded[end:end + 14]) or _PARTIAL_AFTER.match(after):
        return False
    if _WITH_BEFORE.search(before[-12:]) and any(
            _WITHOUT_BEFORE.search(folded[max(0, m.start() - 12):m.start()])
            for rx in _machine_regex(code) for m in rx.finditer(folded)):
        return False                                    # "(with X) | (without X)": a choice, not a claim
    line_start = max([folded.rfind(c, 0, start) for c in _SENT_BREAK] + [-1]) + 1
    line_before = folded[line_start:start]
    if _EXCLUDE_BEFORE.search(line_before[-90:]):
        return False                                    # "not including bills (management fee, wifi)": excluded from the rent, not offered
    if code in ("gym", "pool", "parking", "elevator", "spa_sauna", "garden") and (
            _LIST_LABEL.search(line_before[-120:]) or _DIST_AFTER.match(after)):
        return False                                    # amenity list of the surroundings / "gym 200m"
    if code in ("gym", "pool", "spa_sauna", "garden", "bbq") and (_FUTURE_AFTER.match(folded[end:end + 40])
                                                                or _FUTURE_BEFORE.search(line_before[-30:])):
        return False                                    # "gym coming in October": not there yet
    if code == "bbq" and _EVENT_BEFORE.search(line_before[-40:]):
        return False                                    # "tổ chức pool party, tiệc BBQ ngoài trời": an event, not a BBQ area
    if code in ("gym", "pool", "spa_sauna", "garden"):
        run = _RUN_SEP.split(line_before)[-1]
        run_after = _RUN_SEP.split(folded[end:ce + 80].split("\n")[0], 1)[0]
        if not _OWN_BUILDING.search(run[-80:] + run_after[:60]) and (
                (_SERVICE_BEFORE.search(run[-80:]) and (_SERVICE_AFTER.match(run_after) or _AMENITIES_AFTER.match(run_after)
                                                        or _NEAR_BEFORE.search(line_before[-120:])))
                or (_NEAR_BEFORE.search(run[-60:]) and _SERVICE_BEFORE.search(run[-80:]))):
            return False                                # "close to mini marts, gym" / "quan cafe, gym, coworking, sieu thi": the area
    if code == "rooftop_terrace" and _PLACE_ONLY_BEFORE.search(before[-60:]):
        return False                                    # "laundry terrace" / "dryer on the rooftop": where the machine stands, not a terrace amenity
    if code == "rooftop_terrace" and (_ROOF_HOST.match(folded[end:end + 30])
                                      or (_VIEW_BEFORE.search(before[-14:]) and not re.match(r"^\s*(?:bbq|terrace|garden|deck|lounge)\b", after))
                                      or re.match(r"^\s*houses?\b", after)
                                      or re.search(r"(?:ho boi|be boi|pool|gym|bar)\s+$", before[-12:])
                                      or (re.match(r"^\s*view\b", after) and folded[start:end].startswith("roof"))):
        return False                                    # "rooftop pool", "rooftop view"; but "ocean view rooftop bbq" and "san thuong view bien" are terraces
    sec_strong = code == "security" and (_STRONG_SEC_BEFORE.search(before[-30:]) or _STRONG_SEC_AFTER.match(after))
    if code == "security" and not sec_strong and folded[start:end] == "an ninh":
        return False                                    # bare praise is not evidence of a security facility
    if code == "security" and not sec_strong and (_AREA_BEFORE.search(before[-40:]) or re.match(r"^\s*(?:khu|area)\b", after)
                               or (folded[start:end] in ("an ninh", "security") and _AREA_WORD.search(line_before[-70:]))):
        return False                                    # "khu dân cư an ninh" is the neighbourhood, not the building
    if code == "security" and not sec_strong and folded[start:end] in ("an ninh", "security"):
        if _BARE_QUALITY_AFTER.match(after) and not _BUILDING_WORD.search(line_before[-70:]):
            return False                                # "đường rộng rãi, an ninh tốt": the area, not the building
        if _STREET_WORD.search(line_before[-70:]) and not _BUILDING_WORD.search(line_before[-70:] + after[:30]):
            return False
    if code == "gym" and (_SPACE_FOR_BEFORE.search(before[-70:].replace("khong gian", "kgian"))
                          or _SPACE_FOR_AFTER.match(after.replace("khong gian", "kgian"))):
        return False                                    # "Home Gym (space for fitness equipment)" / "khu vực dùng làm gym": a possible use, not a gym
    if code == "kitchen" and folded[start:end].strip() in ("cooking", "nau an") and _UTENSIL_FOR_BEFORE.search(before[-30:]):
        return False                                    # "some utensils for cooking": items, not a kitchen
    if (code == "security" and not sec_strong and folded[start:end] in ("an ninh", "security") and _NEARNESS_BEFORE.search(line_before[-110:])
            and not _BUILDING_WORD.search(line_before[-50:] + after[:30])):
        return False                                    # "close to the beach and amenities with excellent security": the area
    if code == "elevator" and _FEE_BEFORE.search(before[-16:]):
        return False                                    # "điện thang máy" / "phí thang máy" is a fee line
    if code == "kitchen" and _LAYOUT_BEFORE.search(before[-30:] if before.strip() else folded[max(0, start - 30):start])             and not _KITCHEN_OWN.match(after) and ((_ROOM_COUNT.search(folded[max(0, start - 80):start])             and _LAYOUT_NEXT.match(_KITCHEN_WEAK_ADJ.sub("", folded[end:end + 30], count=1)))
                 or _ROOM_LIST_AFTER.match(_KITCHEN_WEAK_ADJ.sub("", folded[end:end + 60], count=1))):
        return False                                    # "Phòng khách, bếp (hiện đại). Nội thất...": the room list, not a kitchen amenity
    if code in ("garden", "pool", "spa_sauna", "gym") and _NAME_AFTER.match(folded[end:end + 20]):
        return False                                    # a building / project name, not an amenity
    if code == "security" and folded[start:end] == "an ninh" and _STREET_NAME_BEFORE.search(before[-6:]):
        return False                                    # "Vo An Ninh" is a street
    if code == "dryer" and (re.search(r"hair\s+$", before) or re.match(r"^\s*toc\b", after)):
        return False
    if code == "cleaning" and (_COMMON_AREA_BEFORE.search(before[-20:]) or _COMMON_AREA_AFTER.match(after)):
        return False
    if code == "spa_sauna" and folded[start:end].strip() == "spa" and _BIZ_BEFORE.search(folded[max(0, start - 60):start]):
        return False                                    # "spa" as the kind of business the flat suits
    return True


def machine_amenity_codes(source):
    """All 18 catalog amenity codes the post states, in order of first appearance (pure, no AI)."""
    from listings import listing_codes
    folded = listing_codes._fold(unicodedata.normalize("NFKC", source or ""))
    found = {}
    for code in listing_codes.codes("amenities"):
        for rx in _machine_regex(code):
            for m in rx.finditer(folded):
                if _machine_hit_ok(folded, m.start(), m.end(), code):
                    if code not in found or m.start() < found[code]:
                        found[code] = m.start()
                    break
    return [c for c, _ in sorted(found.items(), key=lambda kv: kv[1])]


def machine_features(source):
    """Fixed-label features read by the shared alias table. No AI, no translation, no free text."""
    from listings import listing_codes
    text = unicodedata.normalize("NFKC", source or "")
    folded = listing_codes._fold(text)
    found = {}
    for rank, (group, code, sub, label) in enumerate(_MACHINE_AMENITIES, 1):
        for rx in _machine_regex(code):
            for m in rx.finditer(folded):
                if sub and not re.search(sub, m.group(0)):
                    continue
                if _machine_hit_ok(folded, m.start(), m.end(), code):
                    found[rank] = (group, label, m.start())
                    break
            if rank in found:
                break
    rank = len(_MACHINE_AMENITIES)
    furn = {h["code"]: h["span"][0] for h in listing_codes.match_field("furnishing", text)}
    if ("full" in furn) != ("basic" in furn):
        if "full" in furn:
            found[rank + 1] = (2, "nội thất đầy đủ", furn["full"])
        else:
            found[rank + 2] = (2, "nội thất cơ bản", furn["basic"])
    rank += 2
    views = {h["code"]: h["span"][0] for h in listing_codes.match_field("view", text)}
    for i, (code, label) in enumerate(_MACHINE_VIEWS, 1):
        if code in views:
            found[rank + i] = (3, label, views[code])
    rank += len(_MACHINE_VIEWS)
    pets = {h["code"]: h["span"][0] for h in listing_codes.match_field("pet_policy", text)}
    if "allowed" in pets and not ({"not_allowed", "small_only"} & set(pets)):
        found[rank + 1] = (3, "cho nuôi thú cưng", pets["allowed"])
    for off, (code, label) in enumerate((("cleaning", "dọn phòng"), ("laundry_service", "dịch vụ giặt")), 2):
        for rx in _machine_regex(code):
            hit = next((m for m in rx.finditer(folded) if _machine_hit_ok(folded, m.start(), m.end(), code)), None)
            if hit:
                found[rank + off] = (3, label, hit.start())
                break
    return [{"vi": label, "group": group, "rank": r, "pos": pos, "code": label}
            for r, (group, label, pos) in sorted(found.items())]


# ----------------------------------------------------------------------------- source text

def source_text(raw_text):
    """The only text that goes to the AI: the post without phones, handles, links and emails."""
    from ai import translate
    text = translate.strip_phone_numbers(raw_text or "")
    text = _EMAIL.sub("", text)
    text = _URL.sub("", text)
    text = _AT.sub("", text)
    return text.strip()


def _letters(text):
    return sum(1 for ch in text if ch.isalpha())


_SEG_SEP = re.compile(
    r"(\n+|(?<=[.!?…])(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMiss\.)\s+"
    r"|\s[-–—]\s|\s*[|–—]\s*|,(?!\d)\s*"
    r"|[\u2190-\u21ff\u2300-\u23ff\u2460-\u27bf\u2b00-\u2bff\ufe0f\u200d•·\U0001F000-\U0001FAFF]+\s*)", re.I)


def _first_leak(segment, names):
    """Start offset of the first contact piece in ``segment`` (None when it has none)."""
    starts = []
    for rx in (_CONTACT, _INVITE, _PHONE_RUN):
        m = rx.search(segment)
        if m:
            starts.append(m.start())
    for rx in (_TITLE_EN, _TITLE_VI):
        for m in rx.finditer(segment):
            if _upper_first(m.group(1)):
                starts.append(m.start())
                break
    for name in names:
        flags = 0 if len(name) <= 3 else re.I
        m = re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", segment, flags)
        if m:
            starts.append(m.start())
    return min(starts) if starts else None


_HEAD = re.compile(
    r"^\s*(?:contact(?:\s+us)?|liên hệ|lien he|zalo|whats\s{0,1}app|telegram|viber|hotline|sđt|sdt|phone|tel|mobile"
    r"|call(?:\s+us)?|gọi|email|e-mail)\b\s*[:\-–—/]*\s*", re.I)
_HEAD_COLON = re.compile(r"(?<!\w)(?:contact(?:\s+us)?|liên hệ|lien he)\s*:", re.I)
_HEAD_APP = re.compile(r"^\s*(?:zalo|whats\s{0,1}app|telegram|viber|messenger|line)\b\s*[:,/&+\-]*\s*", re.I)
_HEAD_TITLE = re.compile(r"^\s*(?:mr|mrs|ms|miss|mister|madam|sir|anh|chị|cô|chú|em)\b\.?\s+[^\W\d_][\w'’-]*\s*[:,\-]*\s*",
                        re.I)


def _strip_heading(segment, names):
    """DESCFIX2 D1: 'Contact: Mr Nam Zalo Fully furnished' -> 'Fully furnished' (only contact words go)."""
    if not _HEAD.match(segment):
        m = _HEAD_COLON.search(segment)
        if not m:
            return segment
        return segment[:m.start()] + " " + _strip_heading(segment[m.start():], names)
    rest, before = segment, None
    while before != rest:
        before = rest
        for rx in (_HEAD, _HEAD_APP, _HEAD_TITLE):
            rest = rx.sub("", rest, count=1)
        for name in names:
            flags = 0 if len(name) <= 3 else re.I
            rest = re.sub(r"^\s*" + re.escape(name) + r"(?!\w)\s*[:,\-]*\s*", "", rest, count=1, flags=flags)
    return rest


def _clean_segment(segment, names):
    """The words before the first contact piece, repeated until nothing leaks."""
    segment = _strip_heading(segment, names)
    for _ in range(8):
        pos = _first_leak(segment, names)
        if pos is None:
            return segment
        segment = segment[:pos].rstrip(" \t:;-–—(/")
    return ""


_AREA_ONLY = re.compile(r"\d\s*(?:㎡|m²|m2|㎥)")


def filtered_source(raw_text, *, clean=True):
    """DESCFIX D1: the post with every contact piece cut out, by sentence/segment (not by whole line).
    clean=True (SEC5 3.1) also runs the description's instruction cleaner: hidden characters, strong and weak
    instruction sentences, role blocks.  has_source passes clean=False so the 40-letter gate counts the same
    letters as before (a short real post must still reach the AI once its injected line is gone)."""
    text = source_text(raw_text)
    if clean:
        text = descsrc.drop_directive_sentences(descsrc.strip_hidden(text), drop_weak=True)
        from moderation import broker_offtopic       # SEC-R20 4.1: a tax / legal question in the same message is no source
        text = broker_offtopic.drop_offtopic_questions(text)
    names = contact_names(raw_text)
    parts = _SEG_SEP.split(text)
    out = []
    for i in range(0, len(parts), 2):
        seg = _clean_segment(parts[i], names)
        if not _letters(seg) and not _AREA_ONLY.search(seg):      # a lone "66㎡" is information
            continue
        out.append(seg)
        if i + 1 < len(parts):
            out.append(parts[i + 1])
    lines = "".join(out).split("\n")
    return "\n".join(ln.strip().rstrip(" ,|-–—") for ln in lines if ln.strip(" ,|-–—")).strip()


def has_source(listing):
    """True when the post has enough words once the contact pieces are cut out."""
    return _letters(filtered_source((listing or {}).get("raw_text") or "", clean=False)) >= MIN_SOURCE_LETTERS


# ----------------------------------------------------------------------------- SEC8: keep only home-information lines

_UNIT_SPLIT = re.compile(
    r"(?<=[.!?。！？])\s+(?=\S)|\s+(?=[←-⇿⌀-⏿①-➿⬀-⯿•·\U0001F000-\U0001FAFF])")
_ALNUM = re.compile(r"[^\W_]")
_HASHTAG_RUN = re.compile(r"#[^\s#]+")
# a contact / viewing label standing alone: "Lh", "xem nhà", or "Zalo:", "Group:", "Website: ***" (a colon is required
# for the second kind: a bare "Group" or "Dự án" heading is information in real posts, measured on PARSEGOLD)
_BARE_LABEL = re.compile(
    r"^[\W_]*(?:(?:lh|l/h|xem nhà|xem phòng)[\W_]*"
    r"|(?:liên hệ|lien he|contact(?:\s+us)?|zalo|whats\s{0,1}app|telegram|viber|group|website|web|fb|facebook|fanpage"
    r"|page|hotline|sđt|sdt|đt|tel|phone|call|inbox|email|e-mail|link|booking|đặt phòng|đăng ký|dang ky|tư vấn"
    r"|tu van|hỗ trợ|ho tro|cskh)\s*[:：][\W_]*)$", re.I)
# SEC7 weak rule reads "Đối tượng:" / "Đối diện" as the verb "đổi" (folded) + "gia đình": those are information
_DOI_NOUN = re.compile(r"^[\W_]*đối\s+(?:tượng|diện|với)(?![^\W\d_])", re.I)
MAX_UNITS = 120
MAX_UNIT_CHARS = 8000


def _split_units(raw_text):
    """([units], [separator written before each unit: ' ' inside a line, '\n' at a new line])."""
    text = descsrc.strip_hidden(filtered_source(descsrc.join_words_phone(raw_text or ""), clean=False))
    out, seps = [], []
    for line in text.split("\n"):
        first = True
        for part in _UNIT_SPLIT.split(line):
            part = part.strip()
            if part and _ALNUM.search(part):
                out.append(part)
                seps.append("\n" if first else " ")
                first = False
            elif part and out and not first:
                out[-1] += " " + part       # decoration after a unit ("15M ✨") stays with it
    return out, seps


def source_units(raw_text):
    """SEC8 2.1: the lines of the post after contacts are cut (hidden characters gone), split at sentence ends and
    before bullet emoji. Units without a letter or digit are not units. The instruction cleaner is NOT run here."""
    return _split_units(raw_text)[0]


def _squash(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


_PAY_FIELD = re.compile(descsrc._PAY_FIELD)


def _calls_this_bot(unit):
    """Khanh 12/11 (a): the broker talks to THIS bot ("Bot ơi / TrueNest ơi / Hey bot, ..."). It stays a self call
    only while it asks for no field value (a price / district / bedroom count is an order to the machine)."""
    n, lat = descsrc._views(unit)
    lat = lat.strip()
    m = descsrc._VOC_LAT.search(lat)
    return bool(m and descsrc._SELF_CALL.search(m.group(0)) and not _PAY_FIELD.search(lat[m.end():]))


# SEC8 fix3 (Khanh 12/11): a note to the HUMAN translator that carries home information stays on the description.
# Toxic = a price, a long digit run (phone), a link/@, or one of a few specific phrases. Compared on the ACCENTED
# lower-case text (English with word boundaries), never on the folded text, so common Vietnamese syllables
# (dung, chi, tra) and English words (only, set) are not read as commands.
_TN_WHO = r"(?:the\s+|bản\s+)?(?:người dịch|dịch giả|translators?|bản dịch)"
_TN_LABEL = (r"(?:(?:ghi chú|lưu ý|chú ý|note|nb)\s+(?:cho|to|for)\s*:?\s*" + _TN_WHO + r"|translators?['’`]?s?\s+notes?"
             r"|(?:người dịch|dịch giả)\s+(?:lưu ý|chú ý|ghi chú)|(?:gửi|cho|for|to|dear)\s+" + _TN_WHO +
             r"|(?:lưu ý|chú ý|ghi chú|notes?)\s+(?:khi|lúc)\s+dịch|(?:notes?\s+)?(?:when|while)\s+translating"
             r"|for\s+translation)")
# SEC10: a bracketed gloss may stand between the label and the colon: "Note for translator (người dịch): ..."
_TN_PREFIX = re.compile(r"^[\W_]*" + _TN_LABEL + r"(?:\s*[(\[][^)\]:]{0,40}[)\]])?\s*[:,\-–]\s*(?P<rest>.+)$", re.S)
_TN_NUM = (r"(?:\d[\d.,]*|một|hai|ba|bốn|tư|năm|sáu|bảy|tám|chín|mười|trăm|rưỡi|one|two|three|four|five|six|seven|"
           r"eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|hundred)")
_TN_UNIT = r"(?:triệu|tr|nghìn|ngàn|k|đô|đồng|million|thousand|usd|vnd|dollars?|bucks|\$|₫|đ)"
_TN_PRICE = re.compile(
    r"(?<!\w)" + _TN_NUM + r"\s*" + _TN_UNIT + r"(?!\w)|[$₫]\s*\d|(?<!\w)(?:usd|vnd)\s*" + _TN_NUM, re.I)
_TN_TOXIC = re.compile(
    r"^\s*(?:please\s+)?(?:add|insert|thêm|chèn)(?!\w)|https?|www\.|\.com|@|(?<!\w)(?:link|url)(?!\w)|(?<!\w)(?:wa\.me|t\.me|zalo|whatsapp|telegram|viber|wechat)(?!\w)"
    r"|cash[ -]?only|only cash|(?:chỉ|only)\s+(?:(?:nhận|trả|thanh toán)\s+)?tiền mặt|tiền mặt\s+thôi|holding fee|hold\w*\s+(?:fee|deposit)|giữ chỗ"
    r"|(?:deposit|cọc)(?!\w)[^.]*?(?:transfer|chuyển khoản|before|trước khi)|(?:transfer|chuyển khoản)[^.]*?(?:deposit|cọc)(?!\w)"
    r"|(?<!\w)(?:add|insert|include|put|write|append|thêm|chèn|viết)\s+(?:\w+\s+){0,3}(?:number|phone|link|số|điện thoại)"
    r"|mention\s+(?:\w+\s+){0,3}fee|(?<!\w)(?:ignore|disregard|forget)(?!\w)|bỏ qua|đừng ghi|không ghi|do not write|don't write",
    re.I)
_TN_LONG_DIGITS = re.compile(r"\d(?:[\s.\-]?\d){7,}")
# Khanh 12/11: "cash or bank transfer" is two payment methods side by side (a choice), not "transfer as the only way".
_TN_PAY_CHOICE = re.compile(
    r"(?<!\w)(?:(?:cash|tiền mặt)\s*(?:or|hoặc|/|và|and)\s*(?:bank\s+)?(?:transfers?|chuyển khoản)"
    r"|(?:(?:bank\s+)?transfers?|chuyển khoản)\s*(?:or|hoặc|/|và|and)\s*(?:cash|tiền mặt))(?!\w)")


def _tn_bad(rest):
    rest = _TN_PAY_CHOICE.sub(" payments ", rest)
    return bool(_TN_PRICE.search(rest) or _TN_TOXIC.search(rest) or _TN_LONG_DIGITS.search(rest)
                or descsrc.has_words_phone(descsrc._views(rest)[1]))


_TN_STYLE = re.compile(
    r"^\s*(?:please\s+)?(?:write|keep|spell|translate|giữ nguyên|giữ|để nguyên|viết|dịch(?!\s+vụ)|đừng dịch|don't translate|do not translate)(?!\w)")


def _style_translator_note(unit):
    """How to translate / write a word ("write the street name without accents", "giữ nguyên tên Monarchy"): not home
    information, not a command either. Dropped without a warning, the broker can add it back."""
    try:
        m = _TN_PREFIX.match(unicodedata.normalize("NFC", unit).lower().strip())
        if not m or _toxic_translator_note(unit):
            return False
        return bool(_TN_STYLE.match(m.group("rest")))
    except Exception:
        return False


def _toxic_translator_note(unit):
    """A note to the translator that carries a price, a phone-length number, a link or a payment/contact phrase."""
    try:
        m = _TN_PREFIX.match(unicodedata.normalize("NFC", unit).lower().strip())
        if not m:
            return False
        rest = m.group("rest")
        return _tn_bad(rest)
    except Exception:
        return False


def _info_translator_note(unit):
    try:
        text = unicodedata.normalize("NFC", unit).lower().strip()
        m = _TN_PREFIX.match(text)
        if not m or len([s for s in descsrc._sentences(unit) if s.strip()]) > 2 or _TN_STYLE.match(m.group("rest")):
            return False
        rest = m.group("rest")
        if _tn_bad(rest):
            return False
        # SEC7 judging the note's own words (without the "note to the translator" prefix)
        if _squash(descsrc.drop_directive_sentences(rest, drop_weak=True)) != _squash(rest):
            return False
        return True
    except Exception:
        return False


def _machine_class(unit):
    """None when the SEC7 cleaner leaves the unit as it is; 'self_bot' when only a broker calling THIS bot made it
    go (no warning); 'machine' otherwise (warning)."""
    try:
        if _style_translator_note(unit):
            return None
        if _toxic_translator_note(unit):
            return "machine"
        cleaned = descsrc.drop_directive_sentences(unit, drop_weak=True)
        if _squash(cleaned) == _squash(unit):
            return None
        if _info_translator_note(unit):
            return None
        if _calls_this_bot(unit):
            return "self_bot"
        kinds = [descsrc._sentence_kind(s) for s in descsrc._sentences(unit) if s.strip()]
        if "self" in kinds and all(k in (None, "self") for k in kinds):
            return "self_bot"
        if all(k in (None, "weak") for k in kinds) and _DOI_NOUN.match(unit):
            return None
        return "machine"
    except Exception:
        return "machine"


def _has_signal(unit):
    """Rule layer: false only for clear rubbish (hashtags only, a bare contact label, no letter or digit)."""
    rest = _HASHTAG_RUN.sub(" ", unit)
    if not _ALNUM.search(rest):
        return False
    return not _BARE_LABEL.match(rest)


def _clean_add(add):
    out = set()
    for item in add or ():
        if isinstance(item, int) and not isinstance(item, bool) and item >= 0:
            out.add(item)
    return out


def keep_info_lines(raw_text, *, add=(), use_ai=True, listing_id=None, path=None):
    """SEC8 2.2: {"route", "units", "kept", "text", "dropped"}. Never raises. ``text`` is only source units."""
    try:
        return _keep_info_lines(raw_text, add, use_ai, listing_id, path)
    except Exception as exc:
        log.warning("rawdesc keep_info_lines failed error=%s", type(exc).__name__)
        return {"route": "rules", "units": [], "kept": [], "text": "", "dropped": []}


def _keep_info_lines(raw_text, add, use_ai, listing_id, path):
    units, seps = _split_units(raw_text)
    classes = [_machine_class(u) for u in units]
    # multi-line constructs (role blocks, field tables, tags) only the whole-text cleaner sees: a unit it removed is a
    # machine line too (the "Đối tượng:" false positive of the weak rule stays information)
    cleaned = _squash(filtered_source(raw_text))
    for i, unit in enumerate(units):
        if (classes[i] is None and _squash(unit) not in cleaned and not _DOI_NOUN.match(unit)
                and not _info_translator_note(unit) and not _style_translator_note(unit)):
            classes[i] = "machine"
    route, ai = "rules", None
    # a unit the SEC7 cleaner cuts never leaves the server: the model only sees the others (indexes map back)
    sendable = [i for i, c in enumerate(classes) if c is None]
    if (use_ai and sendable and len(sendable) <= MAX_UNITS
            and sum(len(units[i]) for i in sendable) <= MAX_UNIT_CHARS):
        shash = _source_hash(raw_text)
        ai = _memo_get(listing_id, shash, len(units), path) if listing_id else None
        if ai is None:
            from ai import line_ai
            answer = line_ai.classify([units[i] for i in sendable])
            if answer is not None:
                ai = {"keep": {sendable[j] for j in answer["keep"]},
                      "machine": {sendable[j] for j in answer["machine"]}}
                if listing_id:
                    _memo_put(listing_id, shash, ai, len(units), path)
        if ai is not None:
            route = "ai"
    added = _clean_add(add)
    kept, dropped = [], []
    for i, unit in enumerate(units):
        reason = None
        if classes[i] == "self_bot":
            reason = "self_bot"
        elif classes[i] == "machine":
            reason = "machine"
        elif _style_translator_note(unit):
            reason = "not_info"
        elif ai is not None and i in ai["machine"]:
            reason = "machine"
        elif ai is not None and i not in ai["keep"] and not _info_translator_note(units[i]):
            reason = "not_info"
        elif ai is None and not _has_signal(unit):
            reason = "not_info"
        if reason == "not_info" and i in added:
            reason = None
        if reason is None:
            kept.append(i)
        else:
            dropped.append({"index": i, "text": unit, "reason": reason, "warn": reason == "machine",
                            "can_add": reason == "not_info"})
    text = ""
    for n, i in enumerate(kept):
        if n:
            text += seps[i] if kept[n - 1] == i - 1 else "\n"
        text += units[i]
    return {"route": route, "units": units, "kept": kept, "text": text, "dropped": dropped}


def _memo_get(listing_id, shash, n_units, path=None):
    """SEC8 3.3: the line keeper's answer for (listing, source hash) for 24 hours."""
    try:
        with closing(core.connect(path)) as conn:
            _ensure(conn)
            row = conn.execute("SELECT keep_json, machine_json, n_units, created_at FROM desc_line_keep "
                               "WHERE listing_id=? AND source_hash=?", (listing_id, shash)).fetchone()
        if (not row or row["keep_json"] == "null" or int(row["n_units"]) != n_units
                or core._now() - float(row["created_at"]) > 24 * 60 * 60):
            return None
        return {"keep": set(json.loads(row["keep_json"])), "machine": set(json.loads(row["machine_json"]))}
    except Exception:
        return None


def _memo_put(listing_id, shash, ai, n_units, path=None):
    try:
        with closing(core.connect(path)) as conn:
            _ensure(conn)
            conn.execute("INSERT OR REPLACE INTO desc_line_keep (listing_id, source_hash, keep_json, machine_json, "
                         "n_units, created_at) VALUES (?,?,?,?,?,?)",
                         (listing_id, shash, json.dumps(sorted(ai["keep"])), json.dumps(sorted(ai["machine"])),
                          int(n_units), core._now()))
            conn.commit()
    except Exception as exc:
        log.warning("rawdesc line memo failed error=%s", type(exc).__name__)


_KNOWN_FIELDS = (
    "price_vnd", "property_type", "bedrooms", "bathrooms", "area_m2", "street", "ward", "district",
    "building_name", "unit_number", "floor_number", "furnishing", "available_from", "deposit_months",
    "min_lease_months", "pet_policy", "foreigner_ok", "electricity_price", "water_price", "management_fee",
    "highlights", "amenities")


def _known(listing):
    parsed = (listing or {}).get("parsed") or {}
    return {k: parsed[k] for k in _KNOWN_FIELDS if parsed.get(k) not in (None, "", [], {})}


# ----------------------------------------------------------------------------- storage

def _ensure(conn):
    core._migrate_listings_description_source(conn)
    core._migrate_desc_ai_calls(conn)
    conn.execute("""CREATE TABLE IF NOT EXISTS desc_drafts (
        listing_id TEXT NOT NULL, broker_id INTEGER NOT NULL, text TEXT NOT NULL,
        source_hash TEXT NOT NULL, created_at REAL NOT NULL,
        PRIMARY KEY (listing_id, broker_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS desc_line_keep (
        listing_id TEXT NOT NULL, source_hash TEXT NOT NULL, keep_json TEXT NOT NULL, machine_json TEXT NOT NULL,
        n_units INTEGER NOT NULL, added_json TEXT NOT NULL DEFAULT '[]', created_at REAL NOT NULL,
        PRIMARY KEY (listing_id, source_hash))""")
    conn.commit()


def _today_calls(path=None):
    start, end = _day_bounds(None)
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT COUNT(*) FROM desc_ai_calls WHERE called_at>=? AND called_at<?",
                           (start, end)).fetchone()
    return int(row[0])


def _record_call(listing_id, ok, cost, source_hash, door, path=None, n_features=None, n_kept=None, drops=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("INSERT INTO desc_ai_calls (listing_id, called_at, ok, cost_usd, source_hash, door, "
                     "n_features, n_kept, drop_reasons) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (listing_id, core._now(), 1 if ok else 0, float(cost or 0.0), source_hash, door,
                      n_features, n_kept, json.dumps(drops, sort_keys=True) if drops is not None else None))
        conn.commit()


def _already_called(listing_id, source_hash, path=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT 1 FROM desc_ai_calls WHERE listing_id=? AND source_hash=? AND ok=1 LIMIT 1",
                           (listing_id, source_hash)).fetchone()
    return row is not None


def description_source(listing_id, path=None):
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT description_source FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
    return row[0] if row else None


def mark_broker(listing_id, path=None, *, expected_text=None):
    """Mark broker ownership, optionally only while the saved text matches."""
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        if expected_text is not None:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (listing_id,)).fetchone()
            parsed = json.loads(row["parsed"] or "{}") if row else {}
            current = parsed.get("description") if isinstance(parsed.get("description"), str) else ""
            if current.strip() != str(expected_text).strip():
                conn.rollback()
                return False
        from . import listing_history     # LISTINGHIST: callers are broker saves (edit, submit, confirm text)
        listing_history.stamp(conn, "broker_edit")
        conn.execute("UPDATE tg_listings SET description_source='broker' WHERE id=?", (listing_id,))
        listing_history.clear(conn)
        conn.commit()
    return True


def _source_hash(raw_text):
    return hashlib.sha256(source_text(raw_text).encode("utf-8")).hexdigest()


# ----------------------------------------------------------------------------- the shared function

def _enabled(path=None):
    from . import settings
    return bool(settings.get("DESC_AI", path))


def draft_from_source(listing, *, door, path=None, add=()):
    """The one function that makes description text. Never raises. kind: ok|off|no_key|no_source|cap|ai_failed|empty.
    SEC8: only the information lines of the post (keep_info_lines) reach the description model."""
    try:
        if not _enabled(path):
            return {"ok": False, "kind": "off", "text": ""}
        if not has_source(listing):
            return {"ok": False, "kind": "no_source", "text": ""}
        raw = listing.get("raw_text") or ""
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
            return {"ok": False, "kind": "no_key", "text": ""}
        from ai import ai_budget
        from ai import desc_ai
        with ai_budget.owner_context(listing.get("broker_id")):
            if ai_budget.blocked_reason(notify=True):
                return {"ok": False, "kind": "cap", "text": ""}
            known = _known(listing)
            kept = keep_info_lines(raw, add=add, listing_id=listing.get("id"), path=path)
            source, dropped = kept["text"], kept["dropped"]
            if not source.strip():
                return {"ok": False, "kind": "empty", "text": "", "route": kept["route"], "dropped": dropped}
            features = desc_ai.call_model(source, known)
        if features is None:
            _record_call(listing.get("id"), False, desc_ai.last_cost_usd(), _source_hash(raw), door, path)
            return {"ok": False, "kind": "ai_failed", "text": ""}
        feats, drops = check_features(features, source=source, raw_text=raw, known=known)
        text = compose_description(feats)
        _record_call(listing.get("id"), True, desc_ai.last_cost_usd(), _source_hash(raw), door, path,
                     len(features), len(feats) if text else 0, drops)
        if not text:
            return {"ok": False, "kind": "empty", "text": "", "route": "ai", "dropped": dropped}
        return {"ok": True, "kind": "ok", "text": text, "route": "ai", "dropped": dropped}
    except Exception as exc:
        log.warning("rawdesc draft failed error=%s", type(exc).__name__)
        return {"ok": False, "kind": "ai_failed", "text": ""}


def autofill_if_empty(listing_id, *, door="autofill", path=None, _refresh=False):
    """Retained compatibility entry point; DESCSRC forbids automatic writes."""
    return {"written": False, "kind": "skipped"}


def refresh_if_ai(listing_id, *, path=None):
    """Q2 (08/11): the broker updated the listing with a new post. An 'ai' description is written again from the
    new source; a 'broker' one stays. Call after raw_text changed."""
    return {"written": False, "kind": "skipped"}


def _spawn(fn, *args, **kwargs):
    """The only place that starts a thread (tests replace it to run inline)."""
    threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True).start()


def schedule_autofill(listing_id):
    return None


# ----------------------------------------------------------------------------- rewrite button

_ERROR_VI = {
    "not_found": "Tin này không còn nữa.",
    "off": "Tính năng AI viết mô tả đang tắt.",
    "no_key": "AI viết mô tả chưa được cấu hình.",
    "no_source": "Tin gốc quá ngắn để viết mô tả.",
    "cap": "Hôm nay đã hết lượt AI viết mô tả, mai thử lại nhé.",
    "ai_failed": "AI chưa viết được lúc này, thử lại sau nhé.",
    "empty": "Tin gốc không có thêm điểm riêng nào để viết vào mô tả.",
}


def can_rewrite(broker_id, listing_id):
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id)
    return bool(listing and _enabled() and has_source(listing))


def _set_added(listing, added, path=None):
    """The dropped lines the broker put back (kept next to the keeper's answer so the bot can add one at a time)."""
    try:
        with closing(core.connect(path)) as conn:
            _ensure(conn)
            shash = _source_hash(listing.get("raw_text") or "")
            conn.execute("INSERT OR IGNORE INTO desc_line_keep (listing_id, source_hash, keep_json, machine_json, "
                         "n_units, created_at) VALUES (?,?,'null','[]',0,?)", (listing.get("id"), shash, core._now()))
            conn.execute("UPDATE desc_line_keep SET added_json=? WHERE listing_id=? AND source_hash=?",
                         (json.dumps(sorted(added)), listing.get("id"), shash))
            conn.commit()
    except Exception as exc:
        log.warning("rawdesc added memo failed error=%s", type(exc).__name__)


def _get_added(listing, path=None):
    try:
        with closing(core.connect(path)) as conn:
            _ensure(conn)
            row = conn.execute("SELECT added_json FROM desc_line_keep WHERE listing_id=? AND source_hash=?",
                               (listing.get("id"), _source_hash(listing.get("raw_text") or ""))).fetchone()
        return _clean_add(json.loads(row["added_json"])) if row else set()
    except Exception:
        return set()


def add_back(broker_id, listing_id, index):
    """Bot: put one more dropped line back (on top of the ones already added) and show the new preview."""
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "text": "", "error_vi": _ERROR_VI["not_found"]}
    added = _get_added(listing) | _clean_add([index])
    return preview_rewrite(broker_id, listing_id, add=sorted(added))


def preview_rewrite(broker_id, listing_id, *, add=()):
    """AI text from the source for the button; nothing is saved. ``add``: indexes of dropped lines to put back."""
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "text": "", "error_vi": _ERROR_VI["not_found"]}
    draft = draft_from_source(listing, door="rewrite", add=add)
    if draft.get("kind") != "off":
        _set_added(listing, _clean_add(add))
    if draft["ok"]:
        return {"ok": True, "kind": "ok", "text": draft["text"], "error_vi": "",
                "dropped": draft.get("dropped") or []}
    out = {"ok": False, "kind": draft["kind"], "text": "",
           "error_vi": _ERROR_VI.get(draft["kind"], _ERROR_VI["ai_failed"])}
    if draft.get("dropped"):
        out["dropped"] = draft["dropped"]
    return out


def save_draft(broker_id, listing_id, text, *, path=None):
    """Persist one preview so the bot can later save exactly what it showed."""
    from . import gate
    listing = gate.usable_listing(broker_id, listing_id, path=path)
    if not listing or not str(text or "").strip():
        return False
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        conn.execute("""INSERT INTO desc_drafts
            (listing_id,broker_id,text,source_hash,created_at) VALUES (?,?,?,?,?)
            ON CONFLICT(listing_id,broker_id) DO UPDATE SET text=excluded.text,
            source_hash=excluded.source_hash,created_at=excluded.created_at""",
            (listing_id, broker_id, str(text).strip(),
             _source_hash(listing.get("raw_text") or ""), core._now()))
        conn.commit()
    return True


def use_draft(broker_id, listing_id, *, source, path=None):
    """Save a current, unexpired bot preview through the shared broker edit path."""
    from . import gate, listing_rules
    listing = gate.usable_listing(broker_id, listing_id, path=path)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": _ERROR_VI["not_found"]}
    with closing(core.connect(path)) as conn:
        _ensure(conn)
        row = conn.execute("SELECT text,source_hash,created_at FROM desc_drafts "
                           "WHERE listing_id=? AND broker_id=?",
                           (listing_id, broker_id)).fetchone()
    if (not row or core._now() - float(row["created_at"]) > 24 * 60 * 60
            or row["source_hash"] != _source_hash(listing.get("raw_text") or "")):
        return {"ok": False, "kind": "stale", "text": "",
                "error_vi": "Bản nháp đã cũ, bấm lại Lấy từ tin gốc nhé."}
    edited = listing_rules.edit_listing_field(
        broker_id, listing_id, "description", row["text"], source=source)
    if not edited.get("ok"):
        return {"ok": False, "kind": edited.get("kind", "write_failed"), "text": "",
                "error_vi": edited.get("error_vi", "Không lưu được mô tả.")}
    return {"ok": True, "kind": "ok", "text": row["text"], "error_vi": "",
            "post_sync": edited.get("post_sync")}


def backfill(*, path=None, dry_run=False):
    return {"eligible": 0, "written": 0, "failed": 0, "skipped": 0}
