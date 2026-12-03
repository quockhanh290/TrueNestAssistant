"""REQFIELDS (Khanh 29/11): a client's need is read by the fields a standard listing post already carries.

One pure module (no telegram, no web, no DB): the reader (``read_request_fields``) and the one shared
matching rule (``hard_violation`` / ``soft_parts``).  ``broker_clients.client_request.parse_client_request``
calls the reader; ``db.matching`` calls the rule.  Rule for every field, one place:

* the listing states the opposite of the need            -> ``VIOLATES``  (the listing is dropped);
* the listing does not carry the value                    -> ``UNKNOWN``   (kept, ranked after a clear match);
* the listing states a value that meets the need          -> ``MATCH``     (earns points).

Keys read (same names as the listing fields they are checked against):
``pets_required`` (listing ``pet_policy``), ``high_floor`` / ``min_floor`` (``floor_number``, ``highlights``),
``furnishing`` = full | basic | empty (``furnishing``; ``basic`` means "at least basic"),
``min_bathrooms`` (``bathrooms``), ``min_area_m2`` (``area_m2``).  Measured 29/11 on 1256 distinct real demand
posts: deposit cap read in 0 of them, so it is not read (a field is read only when >= 1 % of clients state it)
and the listing field is kept for display only.
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

VIOLATES = "violates"
LOW = "low"      # FIX4 (Khanh 30/11): a known low floor for a "tang cao" want - a preference, never a drop
UNKNOWN = "unknown"
MATCH = "match"

REQUEST_KEYS = ("pets_required", "high_floor", "min_floor", "furnishing", "min_bathrooms", "min_area_m2")

# A floor at or below this is clearly not "high" (ground, 1st, 2nd); from HIGH_FLOOR_CLEAR it clearly is.
HIGH_FLOOR_LOW_MAX = 2
HIGH_FLOOR_CLEAR = 8
HOUSE_TYPES = ("house", "villa")       # whole-house listings: the floor wants are not checked against them

_ORDINALS = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4,
             "fifth": 5, "5th": 5, "sixth": 6, "6th": 6, "seventh": 7, "7th": 7, "eighth": 8, "8th": 8,
             "ninth": 9, "9th": 9, "tenth": 10, "10th": 10}
_ORD = "|".join(sorted(_ORDINALS, key=len, reverse=True))


def _prepare(text):
    """(accented, folded): lower case, equal length, one folded character per character.

    ``accented`` keeps the Vietnamese marks (chó != chỗ); ``folded`` drops them (đ -> d)."""
    acc = unicodedata.normalize("NFC", str(text or "")).lower()
    folded = []
    for ch in acc:
        base = unicodedata.normalize("NFD", ch)[0]
        folded.append("d" if ch == "đ" else base)
    return acc, "".join(folded)


def _mask(text, patterns):
    for pattern in patterns:
        text = pattern.sub(lambda m: " " * (m.end() - m.start()), text)
    return text


# ---------------------------------------------------------------- pets
_PET_NOISE = (
    re.compile(r"\bpet\s*(?:sitters?|sitting|shops?|stores?|grooming|care|hotels?|cafes?|clinics?)\b"),
    # tolerating other people's animals ("no problem with pets", "don't mind dogs") is not owning one
    re.compile(r"\b(?:no\s+problems?|not\s+(?:a\s+)?(?:problem|bothered)|fine|comfortable|(?:do\s+not|don'?t)\s+mind)\s+(?:with\s+)?"
               r"(?:\w+\s+)?(?:pets?|dogs?|cats?)\b"),
    re.compile(r"\bdog\s*(?:parks?|walk\w*|sitters?)\b|\bhot\s*dogs?\b|\bcat\s*(?:walk|cafe)\b"),
    re.compile(r"\bthu\s*y\b|\bcua\s*hang\s*thu\s*cung\b|\btrong\s*tom\b"),
)
# The landlord / house / neighbours keep animals: not a need of the client.
_PET_OTHERS = (
    re.compile(r"(?:\bchu\s*nha|\bben\s*nha|\bhang\s*xom|\bnha|\bchu)\s+(?:co\s+|dang\s+)?nuoi\b[^,.;\n]{0,25}"),
    re.compile(r"\b(?:landlord|owner|neighbo(?:u)?rs?|house|building|hosts?)\s+(?:has|have|keeps?|owns?)\s+"
               r"(?:an?\s+|\d+\s+|two\s+|some\s+)*(?:pets?|dogs?|cats?)\b"),
    re.compile(r"\b(?:landlord|owner|neighbo(?:u)?rs?)'?s?\s+(?:pets?|dogs?|cats?)\b"),
)
_PET_NEGATION = (
    re.compile(r"\b(?:ko|khong|k)\s+(?:co\s+|nuoi\s+|can\s+|dung\s+|yeu\s+cau\s+|duoc\s+)*"
               r"(?:pets?|thu\s*cung|vat\s*nuoi)(?:[- ]friendly)?\b"),
    re.compile(r"\b(?:ko|khong|k)\s+(?:co\s+|nuoi\s+|can\s+|dung\s+|yeu\s+cau\s+)*(?:con\s+)?(?:cho|meo)\b"),
    re.compile(r"\bno\s+(?:need\s+for\s+)?(?:pets?|dogs?|cats?|animals?)\b(?:\s+(?:or|and)\s+(?:pets?|dogs?|cats?))?"),
    re.compile(r"\bno\s+(?:children|kids)\s*(?:,|or|and)\s*(?:pets?|dogs?|cats?)\b"),
    re.compile(r"\b(?:do\s+not|don'?t|dont|never)\s+(?:have|keep|own|need|want|require)\s+(?:any\s+|a\s+)?"
               r"(?:pets?|dogs?|cats?|animals?)(?:[- ]friendly)?\b"),
    re.compile(r"\bwithout\s+(?:any\s+)?(?:pets?|dogs?|cats?|animals?)\b"),
    re.compile(r"\bnot\s+(?:need|require|looking\s+for)\w*\s+(?:a\s+)?pet[- ]friendly\b"),
    re.compile(r"\bpets?\s+(?:not\s+allowed|none|no)\b"),
)
_PET_HAS_FOLDED = (
    re.compile(r"\b(?:co|dang\s+nuoi|nuoi|ban\s+co)\s+(?:\d+\s+|mot\s+|hai\s+|ba\s+)?(?:con\s+)?"
               r"(?:thu\s*cung|vat\s*nuoi|pets?)\b"),
    re.compile(r"\bnuoi\s+(?:\d+\s+|mot\s+|hai\s+|ba\s+)?(?:con\s+)?(?:cho|meo)\b"),
    re.compile(r"\bcho\s+(?:phep\s+)?nuoi\b|\bco\s+the\s+nuoi\b|\bduoc\s+(?:phep\s+)?nuoi\b"),
    re.compile(r"\bthan\s+thien\s+(?:voi\s+)?(?:thu\s*cung|pets?)\b|\bpet[- ]friendly\b|\bpets?\s+(?:allowed|ok|okay|welcome|accepted)\b"),
    re.compile(r"\b(?:i|we)\s+(?:have|got|own|keep)\s+(?:(?!no\b|not\b|any\b|problems?\b|issues?\b|allerg|fear)[a-z0-9]+\s+){0,3}"
               r"(?:pets?|dogs?|cats?|puppy|puppies|kitten)s?\b(?!\s+allerg)"),
    re.compile(r"\b(?:our|my)\s+(?:[a-z]+\s+){0,2}(?:pets?|dogs?|cats?|puppy|kitten)\b"),
    re.compile(r"\b(?:pets?|dogs?|cats?)[- ](?:friendly|allowed|ok|okay|welcome)\b|\bpets?\s*:\s*(?:an?\s+|\d+\s+)?(?:small\s+|little\s+)?(?:dogs?|cats?|\d)"),
    re.compile(r"\b(?:and|with|plus|\+)\s+(?:an?\s+|1\s+|one\s+|2\s+|two\s+)(?:small\s+|little\s+|big\s+|well[- ]behaved\s+)?(?:dogs?|cats?)\b"),
    re.compile(r"\bwith\s+(?:my\s+|a\s+|an\s+|our\s+|\d+\s+|two\s+)*(?:small\s+|little\s+)?(?:pets?|dogs?|cats?|puppy|kitten)s?\b"),
    re.compile(r"\b(?:couple|family|me|we|i|girlfriend|wife|husband)\s+(?:and|\+|&|with)\s+(?:an?\s+|our\s+|my\s+)?(?:pets?|dogs?|cats?)\b"),
    re.compile(r"\bbring(?:ing)?\s+(?:my\s+|a\s+|an\s+|our\s+|\d+\s+|two\s+)*(?:small\s+)*(?:pets?|dogs?|cats?|puppy|kitten)"),
    re.compile(r"\bmy\s+(?:small\s+|little\s+)?(?:pets?|dogs?|cats?|puppy|kitten)\b"),
    re.compile(r"\ballow(?:s|ed)?\s+(?:pets|(?:large\s+|small\s+|big\s+)?(?:dogs?|cats?))\b"),
    re.compile(r"\b(?:1|one|2|two|mot|hai)\s+pets?\b"),
)
_PET_HAS_ACCENTED = (
    re.compile(r"\b(?:có|nuôi|đang\s+nuôi)\s+(?:\d+\s+|một\s+|hai\s+|ba\s+)?(?:con\s+)?(?:chó|mèo)\b"),
)


def read_pets_required(text):
    """True when the client has / brings a pet (so a no-pets listing is useless); else None.

    Not a need: a landlord or house that keeps animals, "pet sitter", and any negated mention."""
    acc, folded = _prepare(text)
    folded = _mask(folded, _PET_NOISE + _PET_OTHERS + _PET_NEGATION)
    acc = _mask(acc, _PET_NOISE + _PET_OTHERS)
    # The accented text is only used for chó/mèo; blank the spans the folded text already ruled out.
    acc = "".join(c if f != " " or a == " " else " " for a, f, c in zip(acc, folded, acc))
    if any(p.search(folded) for p in _PET_HAS_FOLDED) or any(p.search(acc) for p in _PET_HAS_ACCENTED):
        return True
    return None


# ---------------------------------------------------------------- floor
_HIGH_FLOOR_NEGATION = re.compile(
    r"(?:\b(?:ko|khong|k)\s+(?:can|yeu\s+cau|nhat\s+thiet|bat\s+buoc|quan\s+tam)\s+(?:phai\s+)?(?:o\s+)?"
    r"|\bkhong\s+(?:nhat\s+thiet\s+)?(?:o\s+)?"
    r"|\b(?:no\s+need\s+(?:for|to\s+be\s+on)|not\s+(?:need|require)\w*|not\s+necessarily|don'?t\s+need|do\s+not\s+need|dont\s+need|without)\s+(?:an?\s+|the\s+|on\s+(?:an?\s+|the\s+)?)?)"
    r"(?:tang\s+cao|lau\s+cao|high(?:er)?\s+floors?|top\s+floors?)")
_HIGH_FLOOR_NEGATED_AFTER = re.compile(
    r"(?:tang\s+cao|lau\s+cao|high(?:er)?\s+floors?)\s*(?:cung\s+duoc\s+)?(?:khong\s+(?:can|quan\s+trong|bat\s+buoc)|not\s+(?:needed|required|important|necessary))")
_HIGH_FLOOR = re.compile(r"\btang\s+cao\b|\blau\s+cao\b|\bhigh(?:er)?[- ]floors?\b|\bon\s+(?:a\s+)?high(?:er)?\s+floor\b"
                         r"|\btop\s+floors?\b|\bhigh\s+up\b|\btang\s+tren\s+cao\b|\bfloors?\s+(?:above|higher)\b")
_MIN_FLOOR_PATTERNS = (
    # "tu tang 5 tro len", "tang 5 tro len", "tang 5+", "from floor 5", "floor 5 and above"
    re.compile(r"\b(?:tu\s+)?tang\s+(\d{1,2})\s*(?:tro\s+len|\+|tro\s+len\s+nhe)"),
    re.compile(r"\b(?:tren|>=|tu)\s+tang\s+(\d{1,2})\b"),
    re.compile(r"\b(?:from|above|over)\s+(?:the\s+)?(?:floor\s+(\d{1,2})|(" + _ORD + r")\s+floor)\b"),
    re.compile(r"\bfloor\s+(\d{1,2})\s*(?:\+|and\s+(?:above|higher|up)|or\s+(?:above|higher))"),
    re.compile(r"\b(?:the\s+)?(" + _ORD + r")\s+floor\s+(?:or|and)\s+(?:higher|above|up)\b"),
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\s+floor\s+(?:or|and)\s+(?:higher|above|up)\b"),
)
_NOT_GROUND = re.compile(
    r"\b(?:khong|ko|k)\s+(?:o\s+|phai\s+|lay\s+)*tang\s+(?:1|tret|mot)\b|\btranh\s+tang\s+(?:1|tret)\b"
    r"|\bnot\s+(?:on\s+)?(?:the\s+)?(?:ground|first|1st)\s+floor\b|\bnot\s+(?:a\s+)?ground[- ]floor\b|\bno\s+ground\s+floor\b"
    r"|\bkhong\s+tang\s+tret\b")


def read_floor_wants(text):
    """{'high_floor': True} and / or {'min_floor': N}.  "Tầng 1 cũng được", "không cần tầng cao" read nothing."""
    _acc, folded = _prepare(text)
    out = {}
    folded = _mask(folded, (_HIGH_FLOOR_NEGATION, _HIGH_FLOOR_NEGATED_AFTER))
    if _HIGH_FLOOR.search(folded):
        out["high_floor"] = True
    floors = []
    for pattern in _MIN_FLOOR_PATTERNS:
        for m in pattern.finditer(folded):
            token = next((g for g in m.groups() if g), None)
            if token is None:
                continue
            number = _ORDINALS.get(token) if token in _ORDINALS else int(token)
            if number and 1 <= number <= 60:
                floors.append(number)
    if _NOT_GROUND.search(folded):
        floors.append(2)
    if floors:
        out["min_floor"] = max(floors)
    return out


# ---------------------------------------------------------------- furnishing
_FURN_NEGATION = re.compile(
    r"\b(?:ko|khong|k|chua)\s+(?:can|co|yeu\s+cau|dung)?\s*(?:day\s+du\s+)?noi\s*that\b|\bnoi\s*that\s*(?:khong\s+can|:\s*khong)\b"
    r"|\bun[- ]?furnished\b|\bnot\s+furnished\b|\bno\s+furniture\b|\bwithout\s+(?:any\s+)?furniture\b"
    r"|\bnha\s+trong\b|\bban\s+giao\s+tho\b|\bdon'?t\s+need\s+(?:any\s+)?furniture\b")
_FURN_NOISE = re.compile(r"\bfully\s+(?:equipped|functional|fitted)\b|\bwell[- ]furnished\s+kitchen\b|\bfurnished\s+kitchen\b")
_FURN_FULL = re.compile(
    r"\bfull(?:y)?[- ]?furnish\w*\b|\bfull\s*(?:noi\s*that|nt)\b|\bday\s+du\s+noi\s*that\b|\bdu\s+noi\s*that\b|\bnoi\s*that\s+day\s+du\b"
    r"|\bhoan\s+thien\s+noi\s*that\b|\bnoi\s*that\s+(?:cao\s+cap|full)\b|\bfully\s+furnished\b")
_FURN_BASIC = re.compile(
    r"\bnoi\s*that\s+co\s*ban\b|\bco\s*ban\s+noi\s*that\b|\bbasic\s+furnish\w*\b|\bsemi[- ]furnished\b|\bnt\s+co\s*ban\b"
    r"|\bpartly\s+furnished\b|\bpartially\s+furnished\b")
_FURN_ANY = re.compile(r"\bfurnished\b|\bco\s+noi\s*that\b|\bnoi\s*that\b")


def read_furnishing(text):
    """'full' | 'basic' (at least basic) | 'empty' (asked for an unfurnished place) | None."""
    _acc, folded = _prepare(text)
    folded = _mask(folded, (_FURN_NOISE,))
    empty = bool(_FURN_NEGATION.search(folded))
    folded = _mask(folded, (_FURN_NEGATION,))
    if _FURN_FULL.search(folded):
        return "full"
    if _FURN_BASIC.search(folded):
        return "basic"
    if _FURN_ANY.search(folded):
        return "basic"
    return "empty" if empty else None


# ---------------------------------------------------------------- bathrooms / deposit
_BATH_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "mot": 1, "hai": 2, "ba": 3, "bon": 4}
_BATHROOMS = re.compile(
    r"(?<![\d/.,x])(\d|one|two|three|four|mot|hai|ba|bon)\s*(?:wc|toilets?|bath(?:room)?s?|phong\s+tam|phong\s+ve\s+sinh|vs)\b")
_BATH_NOISE = re.compile(r"\bbath\s*tub\b|\bbathtub\b")


def read_min_bathrooms(text):
    _acc, folded = _prepare(text)
    folded = _mask(folded, (_BATH_NOISE,))
    best = None
    for m in _BATHROOMS.finditer(folded):
        # "1 WC" next to a bedroom count is a layout ("2PN 1WC"): only a stated number of 2+ is a need.
        raw = m.group(1)
        number = int(raw) if raw.isdigit() else _BATH_WORDS.get(raw)
        if number and number >= 2:
            best = max(best or 0, number)
    return best


_AREA_UNIT = r"(?:m2|m\^2|sqm|sq\.?\s*m|square\s+met(?:er|re)s?|met\s+vuong)"
_AREA_MIN = (
    re.compile(r"\b(?:at\s+least|min(?:imum)?(?:\s+of)?|bigger\s+than|larger\s+than|more\s+than|over|toi\s*thieu|it\s+nhat|tu|tren|>=)"
               r"\s*[:(]?\s*(\d{2,3})\s*(?:[-–]\s*\d{2,3}\s*)?" + _AREA_UNIT),
    re.compile(r"\b(\d{2,3})\s*" + _AREA_UNIT + r"\s*(?:tro\s+len|\+|or\s+(?:more|bigger|larger|above)|and\s+(?:up|above|more))"),
    re.compile(r"\bdien\s+tich\s+(?:toi\s*thieu\s+|tu\s+)(\d{2,3})\b"),
    re.compile(r"\b(\d{2,3})\s*" + _AREA_UNIT + r"\s*\+"),
)


def read_min_area_m2(text):
    """The floor area the client asks for as a minimum ("tối thiểu 60m²", "40 m² trở lên"); a bare size is no minimum."""
    acc, _f = _prepare(text)
    folded = _prepare(acc.replace("²", "2"))[1]
    values = [int(m.group(1)) for p in _AREA_MIN for m in p.finditer(folded)]
    values = [v for v in values if 10 <= v <= 500]
    return max(values) if values else None


# ---------------------------------------------------------------- public reader
def read_request_fields(text):
    """The request keys (REQUEST_KEYS) the text states; a key is present only when it was read."""
    out = {}
    if read_pets_required(text):
        out["pets_required"] = True
    out.update(read_floor_wants(text))
    furnishing = read_furnishing(text)
    if furnishing:
        out["furnishing"] = furnishing
    bathrooms = read_min_bathrooms(text)
    if bathrooms:
        out["min_bathrooms"] = bathrooms
    area = read_min_area_m2(text)
    if area:
        out["min_area_m2"] = area
    return out


@lru_cache(maxsize=2048)
def _read_cached(text):
    return tuple(sorted(read_request_fields(text).items()))


def client_wants(client):
    """The new wants of a client row / criteria dict: explicit keys win, else read from ``requirements_raw``."""
    client = client or {}
    explicit = {k: client[k] for k in REQUEST_KEYS if client.get(k) not in (None, False, "", 0)}
    if explicit:
        return explicit
    raw = client.get("requirements_raw")
    return dict(_read_cached(raw)) if raw else {}


# ---------------------------------------------------------------- the one rule
def _number(value):
    try:
        return None if value is None or value == "" else float(value)
    except (TypeError, ValueError):
        return None


def _folded_list(value):
    return [_prepare(v)[1] for v in value if isinstance(v, str)] if isinstance(value, (list, tuple)) else []


def check_pets(parsed):
    policy = (parsed.get("pet_policy") or "").strip().lower()
    if policy == "not_allowed" or parsed.get("pet_friendly") is False:
        return VIOLATES
    if policy == "allowed" or parsed.get("pet_friendly") is True:
        return MATCH
    return UNKNOWN          # "ask", "small_only" (the owner decides, a note is shown) and missing


def check_high_floor(parsed):
    floor = _number(parsed.get("floor_number"))
    marks = _folded_list(parsed.get("highlights"))
    if floor is not None:
        if floor <= HIGH_FLOOR_LOW_MAX:
            return LOW
        if floor >= HIGH_FLOOR_CLEAR:
            return MATCH
    if any(re.search(r"tang\s+cao|high\s+floor|lau\s+cao", m) for m in marks):
        return MATCH
    return UNKNOWN


def check_min_floor(parsed, minimum):
    floor = _number(parsed.get("floor_number"))
    if floor is None:
        return UNKNOWN
    return MATCH if floor >= minimum else VIOLATES


_FURN_LEVEL = {"empty": 0, "basic": 1, "full": 2}


def check_furnishing(parsed, wanted):
    have = _FURN_LEVEL.get((parsed.get("furnishing") or "").strip().lower())
    if have is None:
        return UNKNOWN
    if wanted == "empty":
        return MATCH if have == 0 else UNKNOWN       # asking for a bare place never drops a furnished one
    need = _FURN_LEVEL[wanted]
    if have < need:
        # a basic listing for "fully furnished" is not a clear contradiction, an empty one is
        return VIOLATES if have == 0 else UNKNOWN
    return MATCH


def check_bathrooms(parsed, minimum):
    have = _number(parsed.get("bathrooms"))
    if have is None:
        return UNKNOWN
    return MATCH if have >= minimum else VIOLATES


def check_area(parsed, minimum):
    have = _number(parsed.get("area_m2"))
    if have is None:
        return UNKNOWN
    return MATCH if have >= minimum else VIOLATES


def verdicts(listing, client):
    """{key: MATCH | UNKNOWN | VIOLATES} for each new want the client has."""
    wants = client_wants(client)
    if not wants:
        return {}
    parsed = (listing or {}).get("parsed") or {}
    # FIX4-2 (Khanh 30/11): a house / villa has no "floor of the building" to compare, so the floor wants do not apply.
    floor_applies = parsed.get("property_type") not in HOUSE_TYPES
    out = {}
    if wants.get("pets_required"):
        out["pets_required"] = check_pets(parsed)
    if wants.get("high_floor") and floor_applies:
        out["high_floor"] = check_high_floor(parsed)
    if wants.get("min_floor") and floor_applies:
        out["min_floor"] = check_min_floor(parsed, int(wants["min_floor"]))
    if wants.get("furnishing") in _FURN_LEVEL:
        out["furnishing"] = check_furnishing(parsed, wants["furnishing"])
    if wants.get("min_bathrooms"):
        out["min_bathrooms"] = check_bathrooms(parsed, int(wants["min_bathrooms"]))
    if wants.get("min_area_m2"):
        out["min_area_m2"] = check_area(parsed, int(wants["min_area_m2"]))
    return out


def violated_keys(listing, client):
    """Keys of the wants the listing clearly contradicts (empty = keep the listing)."""
    return [k for k, v in verdicts(listing, client).items() if v == VIOLATES]


FLOOR_LOW_NOTE = "Tầng thấp, khách muốn tầng cao"
FLOOR_LOW_NOTE_EN = "Low floor, client wants a high floor"


def floor_note_text(listing, client, lang="vi"):
    """Short warning beside a listing that stays in the results but is a low floor for a "tang cao" want."""
    if verdicts(listing, client).get("high_floor") != LOW:
        return None
    return FLOOR_LOW_NOTE_EN if lang == "en" else FLOOR_LOW_NOTE


def hard_violation(listing, client):
    return bool(violated_keys(listing, client))


# weight of each want in the soft score (db.matching SOFT_FIT_MAX scales the sum)
SOFT_WEIGHTS = {"pets_required": 2, "high_floor": 1, "min_floor": 1, "furnishing": 2,
                "min_bathrooms": 1, "min_area_m2": 1}


def soft_parts(listing, client):
    """{key: (weight, fit)} for db.matching.soft_fit: a clear match 1.0, a missing value 0.5,
    a known low floor 0.0 (a clear contradiction was already dropped by ``hard_violation``)."""
    return {k: (SOFT_WEIGHTS[k], 1.0 if v == MATCH else 0.0 if v == LOW else 0.5)
            for k, v in verdicts(listing, client).items() if v != VIOLATES}
