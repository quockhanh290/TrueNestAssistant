#!/usr/bin/env python3
"""classifier_ml.py — multilingual housing-demand classifier for the
feed sweep (merged production + prototype, stdlib only).

Layers, in order:
  A. PRODUCTION (unchanged): demand_pulse_intent from sweep/legacy/
     (vendored 2026-10-31 from ~/workspace/rental-leads, byte-identical)
     — demand iff intent == QUESTION and
     topic includes HOUSING. Its positives are always kept.
  B. ML RESCUE (prototype classifier_ml_prototype.detect, ported and
     extended): an independent genuine-demand check that runs
     REGARDLESS of the production verdict (spec: "genuine demand
     check FIRST" — a LISTING verdict from production must not bury
     a real seeker). demand = rent_context AND seeking_signal AND
     NOT hard_supply_veto, plus a structural gate (weak seeking +
     concrete specs, no hard veto).
  Extensions over the prototype, per the KO/ZH/JA measurement spec:
    - seeking patterns for Korean / Chinese / Japanese, each gated
      on the text actually containing that script, and each pattern
      carrying its own housing noun so rent context stays mandatory;
    - script gates for Cyrillic (RU/UK patterns only fire on
      Cyrillic text) and for the CJK families;
    - tenant-seeking / tenant-recruiting vetoes for KO/ZH/JA
      (supply voice in those languages);
    - a reader-hook exclusion in the ML seeking check: a seeking
      verb whose subject is the reader / a third party ("khach dang
      tim...", "ban nao dang tim...", "anyone looking for...") is
      broker ad copy addressing demand, not expressing it, so hook
      spans are blanked before the EN/VI seeking checks run;
    - the structural weak-seeking + specs gate;
    - a HARD service-ad veto (>= 2 of: service words / booking or
      price-list offer / business hours) that overrides both layers —
      local service ads are never housing demand.

Public API:
    classify_ml(text, group_name=None, poster_name=None)
        -> {"is_demand": bool, "lang": str, "reasons": [str, ...]}

lang is one of: vi / en / ru / ko / zh / ja / other (dominant language
guess from script + Vietnamese diacritics / tone-less VI vocabulary).
Reasons are short machine codes; no post content is ever included.
"""
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy"))
try:
    import demand_pulse_intent as _dpi
    _HAVE_DPI = True
except Exception:  # noqa: BLE001
    _dpi = None
    _HAVE_DPI = False


# ------------------------------------------------------------- normalize
def _strip_tones(s):
    """Remove Vietnamese diacritics so tone-less typing still matches."""
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")


# ------------------------------------------------------------- scripts
_HANGUL_RE = re.compile(r"[가-힣ᄀ-ᇿ]")
_KANA_RE = re.compile(r"[぀-ヿ]")
_HAN_RE = re.compile(r"[一-鿿]")
_CYRILLIC_RE = re.compile(r"[Ѐ-ӿ]")
_LATIN_RE = re.compile(r"[a-z]")
_VI_DIACRITIC_RE = re.compile(
    r"[àáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợ"
    r"ùúủũụưứừửữựýỳỷỹỵ]")
# Tone-less Vietnamese function/content words (on the stripped copy).
_VI_PLAIN_MARKERS = [
    "can ho", "phong", "thue", "dang tim", "muon", "ngan sach",
    "khu vuc", "gan bien", "phong ngu", "noi that", "trieu",
    "quan ", "duong ", "minh ", "chung toi", "gia ", "thang ",
    "o dau", "can tim", "tim phong", "tim nha",
]


def _script_flags(t):
    return {
        "hangul": bool(_HANGUL_RE.search(t)),
        "kana": bool(_KANA_RE.search(t)),
        "han": bool(_HAN_RE.search(t)),
        "cyrillic": bool(_CYRILLIC_RE.search(t)),
        "latin": bool(_LATIN_RE.search(t)),
    }


def detect_lang(t, plain):
    """Dominant-language guess: vi/en/ru/ko/zh/ja/other."""
    if not t:
        return "other"
    n_hangul = len(_HANGUL_RE.findall(t))
    n_kana = len(_KANA_RE.findall(t))
    n_han = len(_HAN_RE.findall(t))
    n_cyr = len(_CYRILLIC_RE.findall(t))
    if n_kana > 0:
        return "ja"          # kana only occurs in Japanese text
    if n_hangul > 0 and n_hangul >= n_han:
        return "ko"
    if n_han > 0:
        return "zh"
    if n_cyr >= 10:
        return "ru"          # RU/UK share the label (verb forms cover both)
    if _VI_DIACRITIC_RE.search(t):
        return "vi"
    vi_hits = sum(1 for m in _VI_PLAIN_MARKERS if m in plain)
    if vi_hits >= 2:
        return "vi"          # tone-less Vietnamese
    if _LATIN_RE.search(t):
        return "en"
    if n_cyr > 0:
        return "ru"
    return "other"


# ------------------------------------------------------------- rent context
RENT_WORDS_EN = ["apartment", "apartments", "studio", "room", "rooms",
                 "bedroom", "bedrooms", "house", "houses", "villa",
                 "villas", "flat", "flats", "rent", "rental", "rentals",
                 "accommodation", "housing", "condo", "homestay",
                 "place to stay", "place to live"]
RENT_WORDS_VI_PLAIN = ["can ho", "phong", "nha", "thue", "studio", "villa",
                       "biet thu", "chung cu", "mat bang", "o ghep", "tro"]
RENT_WORDS_RU = ["квартир", "комнат", "дом", "вилл", "студи", "жиль",
                 "апартамент", "снять", "аренд", "оренд", "знім", "житл"]
RENT_WORDS_KO = ["임대", "월세", "전세", "원룸", "투룸", "쓰리룸", "아파트",
                 "빌라", "스튜디오", "숙소", "주거", "오피스텔"]
RENT_WORDS_ZH = ["租房", "求租", "找房", "公寓", "房间", "房源", "别墅",
                 "房子", "住房", "租金", "单间", "卧室", "套房"]
RENT_WORDS_JA = ["賃貸", "部屋", "アパート", "マンション", "家賃",
                 "住まい", "物件", "ワンルーム", "一軒家"]

_RENT_EN_RE = re.compile(r"\b(" + "|".join(RENT_WORDS_EN) + r")\b")
_RENT_VI_RE = re.compile(r"\b(" + "|".join(RENT_WORDS_VI_PLAIN) + r")\b")


def _rent_context(t, plain, flags):
    if _RENT_EN_RE.search(t) or _RENT_VI_RE.search(plain):
        return True
    if flags["cyrillic"] and any(w in t for w in RENT_WORDS_RU):
        return True
    if flags["hangul"] and any(w in t for w in RENT_WORDS_KO):
        return True
    if flags["han"] and any(w in t for w in RENT_WORDS_ZH):
        return True
    if (flags["kana"] or flags["han"]) and any(w in t for w in RENT_WORDS_JA):
        return True
    return False


# ------------------------------------------------------------- seeking signals
SEEK_EN = [
    r"looking for", r"searching for", r"in search of", r"\bseeking\b",
    r"i'?m looking", r"we'?re looking", r"we are looking", r"i am looking",
    r"\bi need\b", r"\bwe need\b", r"\bi want to rent\b", r"\bwant to rent\b",
    r"help me find", r"\biso\b.{0,30}(apartment|room|house|studio|villa|flat)",
    r"anyone (know|renting|have)", r"does anyone", r"any recommendations",
    r"looking to rent", r"need a place", r"looking for a place",
]
_SEEK_EN_RE = [re.compile(p) for p in SEEK_EN]

SEEK_VI_PLAIN = [
    r"dang tim", r"tim thue", r"can tim", r"muon thue", r"can thue",
    r"dang can tim", r"muon tim", r"tim gap", r"can gap.{0,20}(phong|nha|can ho)",
    r"(minh|toi|em|anh|chi|chung minh|chung toi)\s+(dang\s+)?tim\b",
    r"tim\s+(can ho|nha|phong|chung cu|biet thu|villa|studio)\b",
    r"can\s+(thue|tim)\s+(can ho|nha|phong|chung cu|biet thu|villa|studio)",
    r"muon\s+thue\s+(can ho|nha|phong|chung cu|biet thu|villa|studio)",
]
_SEEK_VI_RE = [re.compile(p) for p in SEEK_VI_PLAIN]

SEEK_RU = [
    r"\bищу\b", r"\bищем\b", r"\bшукаю\b", r"\bшукаємо\b",
    r"\bсниму\b", r"\bзніму\b", r"\bснимем\b",
    r"нужн[аы]\s+(квартир|комнат|дом|жиль)", r"потрібн[аи]\s+(квартир|кімнат|будин|житл)",
    r"в\s+поисках\s+(квартир|жиль|дома)", r"у\s+пошуках\s+(квартир|житл|будин)",
    r"хочу\s+(снять|арендовать|орендувати|зняти)", r"хочемо\s+зняти",
    r"подыскива", r"підшуку", r"ищу\s+вариант", r"шукаю\s+варіант",
]
_SEEK_RU_RE = [re.compile(p) for p in SEEK_RU]

# KO — housing noun must sit inside the pattern (rent context doubled),
# so a bare "looking for" verb can never fire on non-housing text.
_HOUSE_KO = r"(원룸|투룸|쓰리룸|아파트|빌라|스튜디오|오피스텔|방|집|숙소)"
_SEEK_KO_STRONG_RE = [
    re.compile(_HOUSE_KO + r".{0,12}(구해요|구합니다|구하고|찾아요|찾고|찾습니다)"),
    re.compile(r"(임대|월세).{0,10}(찾아요|찾고|구해요|구합니다)"),
    re.compile(r"살\s*곳(을|이)?\s*(찾고|구해|찾아)"),
    re.compile(r"(저는|저|제|저희|우리).{0,24}(찾고\s*있|구하|찾아)"),
]
_SEEK_KO_WEAK_RE = [
    re.compile(r"(찾고\s*있어요|찾고\s*있습니다|구해요|구합니다|찾아요)"),
    re.compile(_HOUSE_KO + r".{0,16}(있을까요|있나요|추천)"),
    re.compile(r"추천.{0,16}" + _HOUSE_KO),
]

# ZH — 求租 is intrinsically first-person demand; the others pin a
# housing noun or an explicit first-person subject to the seeking verb.
_HOUSE_ZH = r"(房|公寓|别墅|单间|套房|卧室)"
_SEEK_ZH_STRONG_RE = [
    re.compile(r"求租"),
    re.compile(r"(想租|要租|需要租|打算租).{0,8}" + _HOUSE_ZH),
    re.compile(r"(我|我们|本人).{0,10}(找|在找|正在找).{0,6}" + _HOUSE_ZH),
    re.compile(r"(找房|找房子|找公寓|找房间)"),
    re.compile(r"帮我找.{0,6}" + _HOUSE_ZH),
]
_SEEK_ZH_WEAK_RE = [
    re.compile(r"(在找|正在找|想找|找).{0,4}" + _HOUSE_ZH),
    re.compile(r"有没有.{0,10}" + _HOUSE_ZH),
    re.compile(r"推荐.{0,10}" + _HOUSE_ZH),
]

# JA — 借りたい (want to rent) / 探しています (am searching) pinned to
# a housing noun within a short window.
_HOUSE_JA = r"(部屋|家|アパート|マンション|ワンルーム|一軒家|住まい)"
_SEEK_JA_STRONG_RE = [
    re.compile(_HOUSE_JA + r".{0,10}(借りたい|探して|探し)"),
    re.compile(r"(賃貸|住まい).{0,8}探して"),
    re.compile(r"住むところ.{0,6}探"),
]
_SEEK_JA_WEAK_RE = [
    re.compile(r"(探しています|探してます|探している)"),
    re.compile(r"おすすめ.{0,12}" + _HOUSE_JA),
    re.compile(_HOUSE_JA + r".{0,10}(ありませんか|ないですか)"),
]

STRONG_FIRST_PERSON = [
    re.compile(r"\b(i'?m|i am|we'?re|we are)\b[^.!?\n]{0,30}?\b(looking|searching)\b"),
    re.compile(r"\b(i|we)\s+(need|want to rent)\b"),
    re.compile(r"\b(minh|toi|em|chung minh|chung toi)\b[^.!?\n]{0,30}\b(dang tim thue|dang tim|tim thue|muon thue|can thue)\b"),
    re.compile(r"\b(ищу|ищем|шукаю|шукаємо|сниму|зніму|снимем)\b"),
]

# Weak seeking (structural gate only — never sufficient on its own).
# NOTE: no bare "looking"/"searching" — "fuller-looking brows" in a
# beauty ad fired the old pattern. Weak EN seeking needs "looking
# for" / "searching for" or an explicit first-person subject.
_WEAK_EN_RE = [
    re.compile(r"\b(looking|searching)\s+for\b"),
    re.compile(r"\b(i'?m|i am|we'?re|we are)\b[^.!?\n]{0,30}?\b(looking|searching)\b"),
    re.compile(r"\b(hunting|on the hunt)\b"),
    re.compile(r"\b(any suggestions|any recommendations|does anyone know|where can i find)\b"),
]
_WEAK_VI_RE = [
    re.compile(r"\btim\b"), re.compile(r"\bco ai\b"),
    re.compile(r"\b(anh|chi|ban)\s+nao\s+biet\b"), re.compile(r"\bmong muon\b"),
]
_WEAK_RU_RE = [
    re.compile(r"\b(посоветуйте|подскажите)\b"), re.compile(r"\bесть ли\b"),
]


def _has_seeking(t, plain, flags):
    """(any_seeking, strong_first_person, weak_seeking, hits)."""
    hits = []
    any_seek = False
    # Reader-hook spans are blanked on the copies used for the EN/VI
    # seeking and weak checks: broker copy addresses seekers in the
    # third person ("khach dang tim...", "anyone looking for...") and
    # that must not count as the poster seeking. Strong first-person
    # evidence and the RU/CJK checks run on the originals.
    t_seek = _blank_reader_hooks(t)
    plain_seek = _blank_reader_hooks(plain)
    if flags["latin"]:
        if any(r.search(t_seek) for r in _SEEK_EN_RE):
            any_seek = True
            hits.append("en")
        if any(r.search(plain_seek) for r in _SEEK_VI_RE):
            any_seek = True
            hits.append("vi")
    if flags["cyrillic"] and any(r.search(t) for r in _SEEK_RU_RE):
        any_seek = True
        hits.append("ru")
    strong_cjk = False
    if flags["hangul"]:
        if any(r.search(t) for r in _SEEK_KO_STRONG_RE):
            any_seek = True
            strong_cjk = True
            hits.append("ko")
    if flags["han"] and not flags["kana"]:
        if any(r.search(t) for r in _SEEK_ZH_STRONG_RE):
            any_seek = True
            strong_cjk = True
            hits.append("zh")
    if flags["kana"] or (flags["han"] and flags["kana"]):
        if any(r.search(t) for r in _SEEK_JA_STRONG_RE):
            any_seek = True
            strong_cjk = True
            hits.append("ja")
    strong = strong_cjk \
        or any(r.search(t) for r in STRONG_FIRST_PERSON[:2]) \
        or bool(STRONG_FIRST_PERSON[2].search(plain)) \
        or (flags["cyrillic"] and bool(STRONG_FIRST_PERSON[3].search(t)))
    weak = False
    if flags["latin"]:
        weak = weak or any(r.search(t_seek) for r in _WEAK_EN_RE) \
            or any(r.search(plain_seek) for r in _WEAK_VI_RE)
    if flags["cyrillic"]:
        weak = weak or any(r.search(t) for r in _WEAK_RU_RE)
    if flags["hangul"]:
        weak = weak or any(r.search(t) for r in _SEEK_KO_WEAK_RE)
    if flags["han"] and not flags["kana"]:
        weak = weak or any(r.search(t) for r in _SEEK_ZH_WEAK_RE)
    if flags["kana"]:
        weak = weak or any(r.search(t) for r in _SEEK_JA_WEAK_RE)
    return any_seek, strong, weak, hits


# ------------------------------------------------------------- supply vetoes
SALE_WORDS = ["for sale", "selling", "cần bán", "can ban", "bán nhà", "ban nha",
              "chuyển nhượng", "chuyen nhuong", "cắt lỗ", "cat lo"]

AGENT_INVENTORY_MARKERS = ["listings for expats", "take a screenshot",
                           "send it to my", "available here:", "my personal zalo",
                           "my whatsapp", "all listings", "more listings",
                           "check my listings"]

_PRICE_RE = re.compile(
    r"(million|vnd|vnđ|triệu|trieu|\d+\s*tr\b|\d+\s*tr\d|/month|per month|"
    r"/tháng|/thang|\$\s?\d|\d+\s*m\b/month|\d{1,3}(?:[.,]\d{3}){2,}|"
    r"gia thue|giá thuê|rent\s*:|price\s*:)", re.I)
_CONTACT_RE = re.compile(
    r"(zalo|whatsapp|telegram|inbox|pm me|dm me|contact|send (me|us) a dm|"
    r"dm for more|inbox for more|message me|\+?84[\d.\s]{8,}|0\d{9,})")
_AVAIL_RE = re.compile(
    r"(for rent|available|cho thue|cho thuê|con trong|còn trống|move in today|"
    r"available now|sẵn sàng|san sang)")


def _is_supply_combo(t, plain):
    has_contact = bool(_CONTACT_RE.search(t))
    has_price = bool(_PRICE_RE.search(t))
    has_avail = bool(_AVAIL_RE.search(t)) or bool(_AVAIL_RE.search(plain))
    return has_contact and has_price and has_avail


_HEADLINE_RE = re.compile(r"(for rent|cho thuê|cho thue|for lease)\b", re.I)


def _headline_listing(t, plain, flags):
    head = t[:120]
    head_plain = plain[:120]
    if (_HEADLINE_RE.search(head) or _HEADLINE_RE.search(head_plain)) \
            and _PRICE_RE.search(t):
        return True
    # ZH supply headline: 出租 (out-for-rent) up front + a price anywhere.
    if flags["han"] and not flags["kana"] and "出租" in head \
            and _PRICE_RE.search(t):
        return True
    return False


# Reader-hook constructions: a seeking verb whose subject is the
# READER or another third party is the seller addressing demand, not
# a poster expressing it (broker template copy: "phu hop cho khach
# dang tim...", "ban nao dang tim... inbox minh", "suitable for
# anyone looking for more living space"). The subject patterns pin
# an explicit third-person subject and allow up to 3 intervening
# words ("ban nao dang tim" — the old pattern broke on "nao").
# They serve two places: _hard_veto (hook + price/contact = supply)
# and the ML seeking check, where subject-pattern spans are blanked
# out before the EN/VI seeking patterns run (see _blank_reader_hooks
# / _has_seeking). The bare "?" patterns stay veto-only: genuine
# seekers phrase headlines as questions too ("looking for a villa
# in da nang?"), so they must never blank seeking.
_READER_HOOK_SUBJECT_PLAIN = [
    re.compile(r"\b(nhung\s+ai|ban\s+nao|cac\s+ban|moi\s+nguoi|"
               r"quy\s+khach|khach|anh/chi|ban|anh|chi)"
               r"(\s+\S+){0,3}?\s+"
               r"(dang\s+(can\s+)?tim|tim\s+thue|can\s+tim|"
               r"muon\s+thue|can\s+thue)"),
    re.compile(r"\bphu\s+hop\s+cho\b[^.!?\n]{0,48}?\b"
               r"(dang\s+(can\s+)?tim|tim\s+thue|can\s+tim|"
               r"muon\s+thue|can\s+thue)"),
    re.compile(r"\b(anyone|anybody|someone|whoever|those|customers)\b"
               r"[^.!?\n]{0,30}?\b(looking|searching)\s+for\b"),
]
_READER_HOOK_PLAIN = _READER_HOOK_SUBJECT_PLAIN + [
    re.compile(r"neu\s.{0,40}dang\s+tim"),
    re.compile(r"dang\s+tim.{0,60}\?"),
    re.compile(r"looking for.{0,120}\?"),
]


def _blank_reader_hooks(s):
    """Blank reader-hook subject spans (length-preserving) so a
    seeking match inside one cannot count as the poster's demand."""
    for rx in _READER_HOOK_SUBJECT_PLAIN:
        s = rx.sub(lambda m: " " * len(m.group(0)), s)
    return s

TENANT_SEEKING_PLAIN = [
    re.compile(r"tim\s+khach\s+thue"), re.compile(r"tim\s+nguoi\s+thue"),
    re.compile(r"ho\s+tro\s+tim\s+(phong|nha|can ho)"),
    re.compile(r"tim\s+(phong|nha|can ho)\s+theo\s+yeu\s+cau"),
]
# Tenant-seeking / tenant-recruiting in KO/ZH/JA = supply voice.
_TENANT_SEEKING_CJK_RE = [
    re.compile(r"(세입자|임차인).{0,8}(구해요|구합니다|찾아요|찾습니다)"),
    re.compile(r"(找租客|招租|招租客)"),
    re.compile(r"(入居者|借り手).{0,6}(募集|募集中)"),
]

_FEATURES_RE = re.compile(
    r"(thong tin can ho|tien ich|amenities|features|noi that gom|bao gom|"
    r"thông tin căn hộ|tiện ích)", re.I)
_UTILITY_RE = re.compile(
    r"(dien nuoc|phi dich vu|kwh|coc\s+\d|dat coc|tien coc|điện nước|"
    r"phí dịch vụ|tiền cọc|đặt cọc)", re.I)
_SPEC_LINE_RE = re.compile(r"\d\s*(pn|br)\b|m²|m2\b.{0,10}(studio|can ho|phong)", re.I)
_EMOJI_BULLET_RE = re.compile(
    r"^\s*[✨🔥🏡🏠🌊🌿💕🏙️📍🛏️🏊❄️🍳✅☑️⭐💰]", re.M)


def _supply_score(t, plain):
    score = 0
    if _PRICE_RE.search(t):
        score += 1
    if _CONTACT_RE.search(t):
        score += 1
    if _FEATURES_RE.search(t) or _FEATURES_RE.search(plain):
        score += 1
    if _UTILITY_RE.search(t) or _UTILITY_RE.search(plain):
        score += 1
    first_line = t.split("\n", 1)[0]
    if _SPEC_LINE_RE.search(first_line) or _SPEC_LINE_RE.search(_strip_tones(first_line)):
        score += 1
    if len(_EMOJI_BULLET_RE.findall(t)) >= 3:
        score += 1
    return score


# ------------------------------------------------- service-ad veto
# Local service-business ads (beauty / spa / salon ...) are not
# housing demand even when they trip seeking/spec patterns ("PMU
# Studio" in An Thuong passed the structural gate on 2026-10-30).
# HARD veto, but it needs >= 2 of the 3 signal groups so a genuine
# renter post that merely mentions a nearby spa stays safe.
_SERVICE_WORDS_RE = re.compile(
    r"\b(beauty|spa|salon|nails?|lash|brow|makeup|massage|tattoo|"
    r"barber)\b")
_SERVICE_OFFER_RE = re.compile(
    r"(appointment|book\s+now|booking|price\s*list|menu giá|bảng giá|"
    r"đặt lịch|menu gia|bang gia|dat lich)")
_SERVICE_HOURS_RE = re.compile(
    r"(\d{1,2}[:h]\d{2}\s*(?:am|pm)?\s*[-–]\s*\d{1,2}[:h]\d{2}"
    r"(?:\s*(?:am|pm))?|open\s+daily|mở\s+cửa|mo cua)")


def _service_ad_veto(t, plain):
    """True when >= 2 distinct service-business signal groups hit."""
    groups = 0
    for rx in (_SERVICE_WORDS_RE, _SERVICE_OFFER_RE, _SERVICE_HOURS_RE):
        if rx.search(t) or rx.search(plain):
            groups += 1
    return groups >= 2


def _hard_veto(t, plain, strong_first, flags):
    if _service_ad_veto(t, plain):
        return True
    if any(w in t or w in plain for w in SALE_WORDS):
        return True
    if any(m in t for m in AGENT_INVENTORY_MARKERS):
        return True
    if any(r.search(plain) for r in TENANT_SEEKING_PLAIN):
        return True
    if (flags["hangul"] or flags["han"] or flags["kana"]) and \
            any(r.search(t) for r in _TENANT_SEEKING_CJK_RE):
        return True
    if re.search(r"(looking for|seeking).{0,25}tenants?\b", t):
        return True
    if _headline_listing(t, plain, flags):
        return True
    head = t[:120]
    if not strong_first and _HEADLINE_RE.search(head) and _CONTACT_RE.search(t):
        return True
    if not strong_first and any(r.search(plain) or r.search(t)
                                for r in _READER_HOOK_PLAIN):
        if _PRICE_RE.search(t) or _CONTACT_RE.search(t):
            return True
    if _is_supply_combo(t, plain) and not strong_first:
        return True
    score = _supply_score(t, plain)
    if score >= 3 and not strong_first:
        return True
    if score >= 5 and _PRICE_RE.search(t) and _CONTACT_RE.search(t):
        return True
    return False


# ------------------------------------------------------------- structural gate
_AREA_PLAIN = ["an thuong", "my an", "son tra", "hai chau", "thanh khe",
               "cam le", "lien chieu", "ngu hanh son", "hoa xuan",
               "man thai", "phuoc my", "my khe", "hoi an", "non nuoc",
               "da nang", "gan bien", "near the beach", "fpt"]
_AREA_CJK = ["다낭", "岘港", "ダナン"]
_ROOMS_RE = re.compile(
    r"(\d+\s*(pn|br|bedrooms?|phong ngu)|원룸|투룸|쓰리룸|"
    r"\d+\s*卧室|침실|ワンルーム|\d+\s*(ldk|dk|k)\b)", re.I)
# Bare "studio" is a rooms spec ONLY with housing context within
# ~40 chars — "PMU Studio" (a beauty business) fired the old rule.
_STUDIO_CTX_RE = re.compile(
    r"(rent|rental|apartment|flat|room|lease|per month|/month|bedroom|"
    r"cho thuê|thuê|cho thue|\bthue\b)", re.I)


def _studio_counts_as_rooms(t, plain):
    for src in (t, plain):
        for m in re.finditer(r"\bstudio\b", src):
            lo = max(0, m.start() - 40)
            hi = min(len(src), m.end() + 40)
            if _STUDIO_CTX_RE.search(src[lo:hi]):
                return True
    return False


def _spec_hits(t, plain):
    specs = []
    if _PRICE_RE.search(t):
        specs.append("price")
    if _ROOMS_RE.search(t) or _ROOMS_RE.search(plain) \
            or _studio_counts_as_rooms(t, plain):
        specs.append("rooms")
    if any(a in plain for a in _AREA_PLAIN) or any(a in t for a in _AREA_CJK):
        specs.append("area")
    return specs


# ------------------------------------------------------------- ML rescue layer
def _ml_detect(t, plain, flags):
    """(is_demand, reasons) — the merged prototype check."""
    if _service_ad_veto(t, plain):
        return False, ["ml:veto_service_ad"]
    reasons = []
    if not _rent_context(t, plain, flags):
        return False, ["ml:no_rent_context"]
    any_seek, strong, weak, hits = _has_seeking(t, plain, flags)
    veto = _hard_veto(t, plain, strong, flags)
    if any_seek:
        if veto:
            return False, ["ml:seeking_vetoed"]
        reasons.append("ml:seeking:" + ",".join(hits or ["?"]))
        if strong:
            reasons.append("ml:strong_first_person")
        return True, reasons
    # Structural gate: weak seeking + concrete specs, no hard veto.
    if weak:
        specs = _spec_hits(t, plain)
        if specs and not veto:
            return True, ["ml:structural:weak_seek+specs:" + ",".join(specs)]
        return False, ["ml:weak_seek_no_specs_or_vetoed"]
    return False, ["ml:no_seeking"]


# ------------------------------------------------------------- public API
def _production_demand(text, group_name, poster_name):
    if not _HAVE_DPI or not text:
        return False, []
    try:
        intent, _r = _dpi.detect_intent(text, group=group_name,
                                        author_name=poster_name)
        if intent == "QUESTION" and \
                "HOUSING" in _dpi.categorize_topic(text, intent):
            return True, ["prod:QUESTION+HOUSING"]
        return False, [f"prod:{intent}"]
    except Exception:  # noqa: BLE001 — never let the old layer crash the sweep
        return False, ["prod:error"]


def classify_ml(text, group_name=None, poster_name=None):
    """Merged classifier: production positives kept; the multilingual
    genuine-demand check runs independently and can only ADD demand."""
    if not text:
        return {"is_demand": False, "lang": "other", "reasons": ["empty"]}
    t = text.lower()
    plain = _strip_tones(t)
    flags = _script_flags(t)
    lang = detect_lang(t, plain)
    reasons = [f"lang:{lang}"]
    prod_demand, prod_reasons = _production_demand(text, group_name,
                                                   poster_name)
    reasons.extend(prod_reasons)
    ml_demand, ml_reasons = _ml_detect(t, plain, flags)
    reasons.extend(ml_reasons)
    is_demand = bool(prod_demand or ml_demand)
    # The service-ad veto is HARD: it overrides even a production
    # positive (a beauty ad can look like a housing QUESTION).
    if is_demand and _service_ad_veto(t, plain):
        is_demand = False
        if "ml:veto_service_ad" not in reasons:
            reasons.append("ml:veto_service_ad")
    return {"is_demand": is_demand,
            "lang": lang,
            "reasons": reasons}
