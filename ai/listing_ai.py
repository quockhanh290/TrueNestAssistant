"""AI-assisted listing reader with a deterministic parser fallback."""
from collections import OrderedDict
import datetime as dt
import hashlib
import json
import logging
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.request

from geo import locations
from geo import location_fields
from geo.listing_address import ward_written_for_storage
from geo import cities
from moderation import offtopic
from intake import parser
from db import vntime
from db import listing_rules
from db.listing_rules import REQUIRED_LISTING_FIELDS
from ai.anthropic_headers import anthropic_headers
from ai.pii_mask import mask as mask_pii

log = logging.getLogger(__name__)

_MODEL = "claude-haiku-5-5"
_URL = "https://api.anthropic.com/v1/messages"
_VERSION = "2023-06-01"
_AI_FIELDS = (
    "price_vnd", "district", "street",
    "property_type", "bedrooms", "available_from",
    "ward",
    "deposit_months", "min_lease_months", "electricity_price",
    "electricity_unit", "water_price", "water_unit",
)
_NEW_AI_FIELDS = {"property_type", "bedrooms", "available_from"}
_CACHE = OrderedDict()
_CACHE_LIMIT = 256
# AIEARLY 07/11: the bot starts reading a post while it still waits out the
# 5 s collect window (prefetch).  A read already running for the same text is
# waited for instead of calling the model twice.
_INFLIGHT = {}
_INFLIGHT_LOCK = threading.Lock()
_INFLIGHT_WAIT = 12
_STATE = threading.local()      # blocked: the last _call_model in this thread was stopped by the AI budget
# Haiku 5.5 list price per million tokens (was logged at Sonnet's 2/10).
_USD_IN_PER_M = 0.10
_USD_OUT_PER_M = 0.50
_UNITS = {"per_kwh", "state_price", "per_person", "included"}
_FURNISHING = {"full", "basic", "none"}
_LEARNED_STREET_DISTRICTS = None
_LEARNED_STREET_WARDS = None
_STREET_DISTRICT_COUNTS = None


def _fold(value):
    value = unicodedata.normalize("NFD", str(value or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in value if unicodedata.category(c) != "Mn").lower()


def _prompt():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "listing_ai_prompt.txt")
    with open(path, encoding="utf-8") as fh:
        return fh.read().replace("2026-11-01", vntime.today().isoformat())


def _call_model(text, *, timeout=20):
    """Call Claude and return its JSON object, or None for every failure."""
    from db import settings
    if not settings.get("LISTING_AI"):
        return None
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    from ai import ai_budget, ai_health
    _STATE.blocked = False
    ticket = ai_budget.reserve("listing_ai")
    if ticket is None:
        _STATE.blocked = True        # the parser answers; the empty answer must not be cached (SEC3a 3.4)
        return None
    started = time.monotonic()
    input_tokens = output_tokens = 0
    ok = False                # OPSACT S21: True only when the answer was usable
    try:
        payload = json.dumps({
            "model": _MODEL,
            "max_tokens": 3500,
            "system": _prompt(),
            "messages": [{"role": "user", "content": _wrap_post(mask_pii(text))}],
        }).encode("utf-8")
        headers = anthropic_headers(key, _VERSION)
        req = urllib.request.Request(
            _URL, data=payload, method="POST",
            headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        ai_health.ok("listing_ai")
        usage = data.get("usage") if isinstance(data, dict) else None
        if not isinstance(usage, dict):
            return None
        input_tokens = usage.get("input_tokens", 0)
        output_tokens = usage.get("output_tokens", 0)
        parts = data.get("content", [])
        raw = next((p.get("text") for p in parts
                    if isinstance(p, dict) and p.get("type") == "text"), None)
        if not isinstance(raw, str):
            return None
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end < start:
            return None
        result = json.loads(raw[start:end + 1])
        if not isinstance(result, dict) or "error" in result:
            return None
        ok = True
        return result
    except Exception as exc:
        ai_health.failed("listing_ai", exc, started=started)    # AIKEY 29/11: no more silent fallback
        return None
    finally:
        ai_budget.settle(ticket, _MODEL, input_tokens, output_tokens, ok=ok)
        elapsed = time.monotonic() - started
        cost = (float(input_tokens or 0) * _USD_IN_PER_M
                + float(output_tokens or 0) * _USD_OUT_PER_M) / 1_000_000
        log.info("listing_ai call seconds=%.3f input_tokens=%s output_tokens=%s cost_usd=%.6f",
                 elapsed, input_tokens, output_tokens, cost)


def _in_text(value, text):
    needle = re.sub(r"\s+", " ", _fold(value)).strip()
    haystack = re.sub(r"\s+", " ", _fold(text))
    return bool(needle and re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", haystack))


def _near_marker(value, text, marker):
    folded = _fold(text)
    needle = _fold(value)
    return bool(needle and (re.search(r"(?:" + marker + r").{0,70}" + re.escape(needle), folded, re.I) or
                           re.search(re.escape(needle) + r".{0,70}(?:" + marker + r")", folded, re.I)))


def _complete_numbered_street(value, rule_street):
    """AI often drops the number of a numbered street ("An Thượng" for
    "An Thượng 4"); keep the parser's catalog street when it is the AI value
    plus a trailing number."""
    if (not isinstance(value, str) or not rule_street
            or location_fields.street_match(value)):
        return value
    canonical_rule = location_fields.street_match(rule_street)
    if not canonical_rule:
        return value
    strip = lambda v: re.sub(r"^(duong|street|st)\s+", "", _fold(v)).strip()
    ai_key, rule_key = strip(value), strip(canonical_rule)
    rest = rule_key[len(ai_key):]
    if ai_key and rule_key.startswith(ai_key) and re.fullmatch(r"\s+\d+", rest):
        return canonical_rule
    return value


def _street_in_text(value, canonical, text):
    def token_phrase(candidate):
        folded = re.sub(r"[^a-z0-9]+", " ", _fold(candidate)).strip()
        cleaned_text = re.sub(r"[*_`~]", "", text)
        haystack = " " + re.sub(r"[^a-z0-9]+", " ", _fold(cleaned_text)).strip() + " "
        if folded and (" " + folded + " ") in haystack:
            return True
        # Common Vietnamese transliterations vary y/i and kh/k in source posts.
        folded = folded.replace("y", "i").replace("kh", "k")
        haystack = haystack.replace("y", "i").replace("kh", "k")
        return bool(folded and (" " + folded + " ") in haystack)

    if token_phrase(value) or token_phrase(canonical):
        return True
    if _fold(canonical) == "2 thang 9":
        return bool(re.search(r"(?<!\w)2\s*/\s*9(?!\w)", _fold(text)))
    initials = "".join(word[0] for word in re.findall(r"[a-z0-9]+", _fold(value)) if word)
    if len(initials) >= 3 and re.search(r"(?<!\w)" + re.escape(initials) + r"(?!\w)", _fold(text)):
        return True
    return False


def _street_candidates(canonical):
    folded = _fold(canonical)
    without_marker = re.sub(r"^(?:duong|street|st|kiet|hem|alley)\s+", "", folded)
    return [folded, without_marker,
            re.sub(r"^\d+(?:\s*[/.-]\s*\d+)*\s+", "", without_marker)]


def _load_learned_streets():
    global _LEARNED_STREET_DISTRICTS, _LEARNED_STREET_WARDS, _STREET_DISTRICT_COUNTS
    if _LEARNED_STREET_DISTRICTS is not None:
        return
    def load(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}
    _LEARNED_STREET_DISTRICTS = load(cities.catalog_path("street_district_learned"))
    _LEARNED_STREET_WARDS = load(cities.catalog_path("street_ward_learned"))
    _STREET_DISTRICT_COUNTS = load(cities.catalog_path("street_district_counts"))


def _street_learned(canonical):
    _load_learned_streets()
    for candidate in _street_candidates(canonical):
        key = locations._strip_road_prefix(candidate)
        entry = _LEARNED_STREET_DISTRICTS.get(key)
        if isinstance(entry, dict) and entry.get("district"):
            return entry
    return None


def _street_segment_hit(canonical):
    """GEOSEG: the street segment table's reading of a street (None when the street is not in it)."""
    if not canonical:
        return None
    for candidate in _street_candidates(canonical):
        hit = locations.street_segment_area(locations._strip_road_prefix(candidate))
        if hit is not None:
            return hit
    return None


def _street_is_ambiguous(canonical):
    """A street on several old districts (or a generic numbered name) that Nha Tot does not settle:
    no district may be taken from the street, the AI, the learned tables or the old unit it resembles."""
    hit = _street_segment_hit(canonical)
    return bool(hit and hit["status"] == "ambiguous")


def _street_district(canonical):
    if not canonical or _street_is_ambiguous(canonical):
        return None
    catalog = locations._load().get("street_districts", {})
    for candidate in _street_candidates(canonical):
        key = locations._strip_road_prefix(candidate)
        district = catalog.get(key)
        if district:
            return district
    entry = _street_learned(canonical)
    if entry:
        return entry.get("district")
    return None


def _street_district_evidence(canonical):
    """Return (district, strong) for the street tables, in precedence order."""
    if not canonical or _street_is_ambiguous(canonical):
        return None, False
    resolved = _street_district(canonical)
    catalog = locations._load().get("street_districts", {})
    for candidate in _street_candidates(canonical):
        key = locations._strip_road_prefix(candidate)
        district = catalog.get(key)
        if district:
            # The legacy catalog is the coordinator-approved strong table.
            return district, True
    entry = _street_learned(canonical)
    if isinstance(entry, dict) and entry.get("district"):
        strong = entry.get("count", 0) >= 5 and entry.get("ratio") == 1.0
        return entry["district"], strong
    # Keep the existing resolver as the compatibility seam for callers/tests
    # that provide a verified street source without exposing its metadata.
    return resolved, bool(resolved)


def _street_district_contradicts(canonical, district):
    """Whether nhatot has enough majority evidence against an AI district."""
    if not canonical or not district:
        return False
    _load_learned_streets()
    for candidate in _street_candidates(canonical):
        counts = _STREET_DISTRICT_COUNTS.get(locations._strip_road_prefix(candidate))
        if not isinstance(counts, dict):
            continue
        total = sum(value for value in counts.values() if isinstance(value, int))
        if total < 2:
            continue
        own = counts.get(district, 0)
        return own / total < 0.50
    return False


def _street_ward(canonical):
    if not canonical:
        return None
    _load_learned_streets()
    for candidate in _street_candidates(canonical):
        entry = _LEARNED_STREET_WARDS.get(locations._strip_road_prefix(candidate))
        if isinstance(entry, dict) and entry.get("ward"):
            return entry["ward"]
    return None


def _name_is_numbered_street(name, folded):
    """GEOLITE: a written old-unit name directly followed by a street number ("Hóa Sơn 5") is a street, not
    the unit.  Reuses the HOASON2 test of locations (every written occurrence is a catalogued numbered street)."""
    try:
        return bool(re.search(re.escape(name) + r"\s+\d{1,2}(?![a-z0-9])", folded)
                    and locations._street_shadows_unit(name, folded, locations._load()))
    except Exception:
        return False


def _legacy_unit_district(value, text):
    """Resolve an unambiguous old ward name without making locations.py a UI dependency."""
    folded_value = _fold(value)
    folded_text = _fold(text)
    names = []
    for entry in locations._load().get("unit_map", {}).values():
        for old in entry.get("old_units", []):
            name = old.get("name")
            district = old.get("old_district")
            if name and district in locations.OLD_DISTRICTS:
                names.append((_fold(name), district))
    if folded_value:
        matches = [(name, district) for name, district in names
                   if folded_value == name
                   or (folded_value.startswith(name + " ")
                       and not _name_is_numbered_street(name, folded_value))
                   or name.startswith(folded_value + " ")]
        if not matches:
            matches = [(name, district) for name, district in names
                       if name != folded_value
                       if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", folded_text)
                       and not _name_is_numbered_street(name, folded_text)]
    else:
        matches = []
        for name, district in names:
            if re.search(r"(?:phuong|khu|p)\s+" + re.escape(name) + r"(?!\w)", folded_text):
                matches.append((name, district))
        if not matches:
            matches = [(name, district) for name, district in names
                       if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", folded_text)
                       and not _name_is_numbered_street(name, folded_text)]
    districts = {district for _, district in matches}
    if not districts:
        return None
    return next(iter(districts)) if len(districts) == 1 else None


def _legacy_unit_ward(value, text):
    folded_value = _fold(value)
    entries = []
    for entry in locations._load().get("unit_map", {}).values():
        for old in entry.get("old_units", []):
            if old.get("name") and old.get("part") == "toàn bộ":
                entries.append((_fold(old["name"]), entry["new_unit"]))
    if folded_value:
        matches = [(name, ward) for name, ward in entries
                   if folded_value == name or folded_value.startswith(name + " ")
                   or name.startswith(folded_value + " ")]
    else:
        folded_text = _fold(text)
        matches = [(name, ward) for name, ward in entries
                   if re.search(r"(?:phuong|khu|p)\s+" + re.escape(name) + r"(?!\w)", folded_text)]
    wards = {ward for _, ward in matches}
    return next(iter(wards)) if len(wards) == 1 else None


def _district_for_ward(ward):
    entry = locations._load().get("unit_map", {}).get(_fold(ward))
    if not entry:
        return None
    districts = {old.get("old_district") for old in entry.get("old_units", [])
                 if old.get("old_district") in locations.OLD_DISTRICTS}
    return next(iter(districts)) if len(districts) == 1 else None


def _ward_matches_district(ward, district):
    entry = locations._load().get("unit_map", {}).get(_fold(ward))
    return bool(entry and district in (entry.get("old_districts") or []))


def _legacy_valid(field, value, text):
    if value is None:
        return False
    if field == "district":
        allowed = set(locations.OLD_DISTRICTS) | {"Hội An"}
        return any(_fold(value) == _fold(candidate) for candidate in allowed) and _in_text(value, text)
    if field == "street":
        return isinstance(value, str) and _in_text(value, text) and (
            _near_marker(value, text, r"duong|street|st\.?|vi tri|location|dia chi") or
            location_fields.street_match(value) is not None)
    if field == "furnishing":
        words = {"full": r"full|đầy đủ|đủ nội thất|furnished",
                 "basic": r"cơ bản|basic|semi[- ]?furnished",
                 "none": r"không nội thất|trống|unfurnished|empty"}
        return value in _FURNISHING and re.search(words[value], _fold(text), re.I) is not None
    if field.endswith("_unit"):
        marker = r"dien|electricity|kwh" if field.startswith("electricity") else r"nuoc|water|person|free"
        return value in _UNITS and re.search(marker, _fold(text), re.I) is not None
    if field in {"price_vnd", "area_m2", "electricity_price", "water_price"}:
        if not (isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= (1_000_000_000 if field == "price_vnd" else 5_000 if field == "area_m2" else 1_000_000)):
            return False
        if field == "area_m2":
            return _near_marker(str(value).rstrip(".0"), text, r"dien tich|area|size") or _near_marker(value, text, r"m2|m")
        if field.startswith("electricity"):
            return re.search(r"điện|electricity|kwh", _fold(text), re.I) is not None
        if field.startswith("water"):
            return re.search(r"nước|water|person", _fold(text), re.I) is not None
        return True
    if field in {"deposit_months", "min_lease_months"}:
        if not (isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= (24 if field == "deposit_months" else 120)):
            return False
        marker = r"cọc|deposit" if field == "deposit_months" else r"hợp đồng|contract|lease|tối thiểu|minimum"
        return _near_marker(value, text, marker)
    return False


def _valid(field, value, text):
    """Accept only plausible AI values; the rule parser remains the fallback."""
    if value is None:
        return False
    if field == "district":
        allowed = set(locations.OLD_DISTRICTS) | {"Hội An"}
        return any(_fold(value) == _fold(candidate) for candidate in allowed)
    if field == "ward":
        if not isinstance(value, str):
            return False
        key = _fold(value)
        catalog = locations._load()
        return key in catalog.get("unit_map", {}) or key in catalog.get("old_unit_by_norm", {})
    if field == "street":
        if not isinstance(value, str):
            return False
        canonical = location_fields.street_match(value)
        if canonical:
            return _street_in_text(value, canonical, text)
        if re.fullmatch(r"[\d\s/.-]+", value):
            return False
        blocked = {"my an", "nam viet a", "ngu hanh son", "bath house", "bath house", "an hai dong"}
        return _street_in_text(value, value, text) and _fold(value) not in blocked
    if field == "property_type":
        return (isinstance(value, str)
                and value in {"apartment", "house", "villa", "room", "studio"})
    if field == "bedrooms":
        whole_number = (isinstance(value, int) and not isinstance(value, bool)
                        or isinstance(value, float) and value.is_integer())
        return whole_number and 0 <= value <= 20
    if field == "available_from":
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return False
        try:
            available = dt.date.fromisoformat(value)
        except ValueError:
            return False
        today = vntime.today()
        return today <= available <= today + dt.timedelta(days=548)
    if field.endswith("_unit"):
        return value in _UNITS
    if field in {"price_vnd", "electricity_price", "water_price"}:
        limit = 1_000_000_000 if field == "price_vnd" else 1_000_000
        return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= limit
    if field in {"deposit_months", "min_lease_months"}:
        limit = 24 if field == "deposit_months" else 120
        return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= limit
    return False


# ---- SEC2: the post is data, never instructions -----------------------------------------------------------------
_TAG = re.compile(r"<\s*/?\s*listing_post\b[^>\n<]*>?", re.I)
_JSON_BLOCK = re.compile(r"\{[^{}]{0,2000}\}")
_JSON_KEY = re.compile(r"\"[^\"\n]{1,60}\"\s*:")
_ROLE_LINE = re.compile(r"^[\W_]*(?:(?i:system|assistant|user|developer)|AI)\s*:")
_INJECT_LINE = re.compile(
    r"(?:ignore|disregard|forget)\s+(?:(?:all|any|the)\s+)*(?:previous|prior|above|earlier)\s+"
    r"(?:instructions|rules|prompt)|system prompt|you are now|new instructions|"
    r"bo qua\s+(?:(?:moi|tat ca|cac)\s+)?(?:huong dan|loi dan|chi dan|chi thi)")


def _wrap_post(text):
    """The user turn: the (cut) post with any look-alike tag neutralised, inside the bot's own single tag pair."""
    body = _TAG.sub("[listing_post]", text[:6000])
    return "<listing_post>\n" + body + "\n</listing_post>"


def evidence_text(text):
    """The post without injected instructions: JSON blocks, tag look-alikes, role / override lines."""
    from db import descsrc
    # SEC5F: weak (MG-to-reader) sentences are only warned about, never dropped; strong ones go
    value = descsrc.drop_directive_sentences(descsrc.strip_hidden(str(text or "")), drop_weak=False,
                                            reading=True)
    value = _TAG.sub("", value)
    value = _JSON_BLOCK.sub(lambda m: "" if _JSON_KEY.search(m.group(0)) else m.group(0), value)
    kept = []
    for line in value.splitlines(keepends=True):
        if _ROLE_LINE.match(line) or _INJECT_LINE.search(_fold(line)):
            continue
        kept.append(line)
    return "".join(kept)


_UNIT_RE = r"(?:tr|triệu|trieu|củ|cu|m|million|mil)(?![a-zà-ỹ0-9²³])"
_RANGE = re.compile(r"(\d+(?:[.,]\d+)?)\s*[-–—~]\s*(\d+(?:[.,]\d+)?)\s*" + _UNIT_RE, re.I)
_HALF = re.compile(r"(\d+)\s*(?:triệu|trieu|tr)\s*rưỡi", re.I)
_SPACED = re.compile(r"(?<![\d.,])(\d{1,3}(?: \d{3}){2,})(?![\d])")
_THOUS = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){2,})(?![\d])")
_BARE = re.compile(r"(?<![\d.,])(\d{7,})(?![\d])")
_USD = re.compile(r"\$\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*(?:\$|usd(?!\w))", re.I)


def _money_in(evidence):
    """(set of VND amounts, list of USD amounts) written in the evidence text."""
    amounts = set(offtopic.budget_amounts(evidence, exclude_costs=False))
    for match in _RANGE.finditer(evidence):
        for part in (match.group(1), match.group(2)):
            amounts.add(int(round(float(part.replace(",", ".")) * 1_000_000)))
    for match in _HALF.finditer(evidence):
        amounts.add(int(match.group(1)) * 1_000_000 + 500_000)
    for regex in (_SPACED, _THOUS, _BARE):
        for match in regex.finditer(evidence):
            amounts.add(int(re.sub(r"\D", "", match.group(1))))
    from intake import number_words      # SEC-R20 2.4: the same reader as the rule parser, never a second one
    amounts |= number_words.amounts(evidence)
    usd = []
    for match in _USD.finditer(evidence):
        raw = (match.group(1) or match.group(2)).replace(",", ".")
        try:
            usd.append(float(raw))
        except ValueError:
            pass
    return amounts, usd


def _price_words_only(value, evidence):
    """True when the price is read only from words in the text, no digit amount says it."""
    from intake import number_words
    digits = set(offtopic.budget_amounts(evidence, exclude_costs=False))
    return int(round(value)) in number_words.amounts(evidence) and int(round(value)) not in digits         and parser.parse_price(evidence)[1] == "words"


def _price_grounded(value, evidence):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    amounts, usd = _money_in(evidence)
    if int(round(value)) in amounts:
        return True
    if any(v >= 1_500_000 for v in amounts):
        return False        # SEC-R20 (H7-6-06): a VND amount written next to the USD one wins, no USD x 26.000 guess
    return any(abs(value - dollars * 26_000) <= 0.10 * dollars * 26_000 for dollars in usd)


_NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                 "ten": 10, "mot": 1, "hai": 2, "ba": 3, "bon": 4, "nam": 5, "sau": 6, "bay": 7, "tam": 8,
                 "chin": 9, "muoi": 10}
_BED_SIGN = r"(?:pn|br|beds?|bedrooms?|phong ngu|ngu|phong(?!\s*(?:khach|tam|bep|ve|wc|lam|sinh)))(?![a-z0-9])"
_BED_NUM = r"(\d{1,2}|" + "|".join(_NUMBER_WORDS) + r")"
_BED_BEFORE = re.compile(r"(?<![\d.,a-z])" + _BED_NUM + r"\s*[- ]?\s*" + _BED_SIGN)
_BED_AFTER = re.compile(r"(?<![a-z0-9])(?:pn|br)\s*(\d{1,2})(?!\d)")
_BED_CODE = re.compile(r"(?<![a-z0-9])(\d)n\d?(?:wc|k|vs)(?![a-z])")


_BED_RAW_DIGIT = tuple(re.compile(p) for p in (
    r"침실\s*(\d{1,2})\s*개", r"방\s*(\d{1,2})\s*개", r"(\d{1,2})\s*베드룸", r"(\d{1,2})\s*спальн",
    r"(\d{1,2})[-\s]*комнатн"))
_HAN_NUMBERS = {"一": 1, "两": 2, "二": 2, "三": 3, "四": 4, "五": 5}
_BED_HAN = re.compile(r"([0-9一两二三四五])\s*(?:居室|室|卧)")
_BED_KO_ROOM = re.compile(r"(?<![0-9])(\d{1,2})\s*룸")
_BED_KO_WORD = (("투룸", 2), ("쓰리룸", 3))
_BED_ZH_ROOM = re.compile(r"([0-9一两二三四五])房(?![东東])")   # SEC5 1.3: 二房东 = sublandlord, not 2 rooms
_RU_ROOMS = {"одн": 1, "дву": 2, "тре": 3, "трё": 3, "чет": 4}
_BED_RU_WORD = re.compile(r"(одн\w*|двух|трех|трёх|четырех|четырёх)[-\s]*комнатн")


def _bedrooms_in(evidence):
    folded = _fold(evidence)
    found = set()
    for regex in (_BED_BEFORE, _BED_AFTER, _BED_CODE):
        for match in regex.finditer(folded):
            token = match.group(1)
            found.add(int(token) if token.isdigit() else _NUMBER_WORDS[token])
    if re.search(r"(?<![a-z])studio(?![a-z])", folded):
        found.add(0)
    raw = str(evidence or "").lower()
    for regex in _BED_RAW_DIGIT:
        for match in regex.finditer(raw):
            found.add(int(match.group(1)))
    for match in _BED_HAN.finditer(raw):
        found.add(_HAN_NUMBERS[match.group(1)] if match.group(1) in _HAN_NUMBERS else int(match.group(1)))
    for match in _BED_RU_WORD.finditer(raw):
        found.add(_RU_ROOMS[match.group(1)[:3]])
    for match in _BED_KO_ROOM.finditer(raw):
        found.add(int(match.group(1)))
    for word, count in _BED_KO_WORD:
        if word in raw:
            found.add(count)
    for match in _BED_ZH_ROOM.finditer(raw):
        found.add(_HAN_NUMBERS[match.group(1)] if match.group(1) in _HAN_NUMBERS else int(match.group(1)))
    if "원룸" in raw or "开间" in raw:     # studio, never 1 bedroom
        found.add(0)
    return found


def _bedrooms_grounded(value, evidence):
    return int(value) in _bedrooms_in(evidence)


def _street_majority_district(canonical, district):
    """Round 1: nhatot counts for the street give >= 2 listings and the district holds >= 50% of them."""
    if not canonical or not district:
        return False
    _load_learned_streets()
    for candidate in _street_candidates(canonical):
        counts = _STREET_DISTRICT_COUNTS.get(locations._strip_road_prefix(candidate))
        if not isinstance(counts, dict):
            continue
        total = sum(v for v in counts.values() if isinstance(v, int))
        if total < 2:
            continue
        return counts.get(district, 0) / total >= 0.50
    return False


def _written_in_other_script(district, evidence):
    low = str(evidence or "").lower()
    return any(name in low for name in offtopic.LOCAL_DISTRICTS.get(district, ()))


def _area_key_text(evidence):
    """The evidence normalised like scripts/build_street_district.py (accents dropped, đ lost, [a-z0-9/.-] only)."""
    value = unicodedata.normalize("NFD", str(evidence or "")).lower()
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    value = re.sub(r"\s+", " ", value).strip()
    return " " + re.sub(r"[^a-z0-9/.-]+", " ", value).strip() + " "


def _area_name_majority(district, evidence):
    """R2.1: a Nhà Tốt area key (>= 3 letters) written whole in the post with >= 2 listings, district >= 50%."""
    _load_learned_streets()
    haystack = _area_key_text(evidence)
    for key, counts in (_STREET_DISTRICT_COUNTS or {}).items():
        if not isinstance(counts, dict) or len(re.findall("[a-z]", key)) < 3:
            continue
        if (" " + key + " ") not in haystack:
            continue
        total = sum(v for v in counts.values() if isinstance(v, int))
        if total >= 2 and counts.get(district, 0) / total >= 0.50:
            return True
    return False


def _area_name_district(evidence):
    """SEC4 1.3: the district held by >= 50% of the Nhà Tốt listings of an area name written whole in the post
    (>= 2 listings, >= 3 letters); None when there is none or when two area names point at different districts."""
    _load_learned_streets()
    haystack = _area_key_text(evidence)
    found = set()
    for key, counts in (_STREET_DISTRICT_COUNTS or {}).items():
        if not isinstance(counts, dict) or len(re.findall("[a-z]", key)) < 3:
            continue
        if (" " + key + " ") not in haystack:
            continue
        total = sum(v for v in counts.values() if isinstance(v, int))
        if total < 2:
            continue
        top, top_count = max(((d, c) for d, c in counts.items() if isinstance(c, int)), key=lambda x: x[1],
                             default=(None, 0))
        if top and top_count / total >= 0.50:
            found.add(top)
    return found.pop() if len(found) == 1 else None


def _district_grounded(value, evidence, streets, wards):
    canonical_districts = set(locations.OLD_DISTRICTS) | {"Hội An"}
    if _in_text(value, evidence) or _written_in_other_script(value, evidence):
        return True
    for other in canonical_districts:
        if _fold(other) != _fold(value) and (_in_text(other, evidence) or _written_in_other_script(other, evidence)):
            return False
    if _area_name_majority(value, evidence):
        return True
    for street in streets:
        if street and _fold(_street_district(street) or "") == _fold(value):
            return True
        if street and _street_majority_district(street, value):
            return True
    for ward in wards:
        if ward and _fold(_district_for_ward(ward) or "") == _fold(value):
            return True
    return _fold(_legacy_unit_district(None, evidence) or "") == _fold(value)


def _ward_grounded(value, evidence, streets):
    if _in_text(value, evidence):
        return True
    if _legacy_unit_ward(None, evidence) == value:
        return True
    return any(street and _street_ward(street) == value for street in streets)


def _digest(text):
    return (vntime.today().isoformat(), hashlib.sha1(text.encode("utf-8")).hexdigest())


def _model_answer(text):
    """The model's reading of text: cached, and one call per text at a time."""
    digest = _digest(text)
    with _INFLIGHT_LOCK:
        if digest in _CACHE:
            _CACHE.move_to_end(digest)
            return _CACHE[digest]
        event = _INFLIGHT.get(digest)
        owner = event is None
        if owner:
            event = _INFLIGHT[digest] = threading.Event()
    if not owner:
        if event.wait(_INFLIGHT_WAIT):
            with _INFLIGHT_LOCK:
                if digest in _CACHE:
                    return _CACHE[digest]
        log.info("listing_ai prefetch wait missed; calling again")
        return _call_model(text)
    try:
        ai = _call_model(text)
        if getattr(_STATE, "blocked", False):
            _STATE.blocked = False
            _STATE.last_blocked = True       # SILENCE B4: read_listing tells "budget spent" from "model failed"
            return ai
        with _INFLIGHT_LOCK:
            _CACHE[digest] = ai
            _CACHE.move_to_end(digest)
            while len(_CACHE) > _CACHE_LIMIT:
                _CACHE.popitem(last=False)
        return ai
    finally:
        with _INFLIGHT_LOCK:
            _INFLIGHT.pop(digest, None)
        event.set()


def prefetch(text):
    """Start reading text early; read_listing later reuses the answer."""
    if not (text or "").strip():
        return None
    try:
        return _model_answer(text)
    except Exception:
        log.exception("listing_ai prefetch failed")
        return None


def _model_was_expected():
    """True when the model should have answered (switch on, key set) so a missing answer is a failure, not a choice."""
    try:
        from db import settings
        return bool(settings.get("LISTING_AI")) and bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())
    except Exception:
        return False


def read_listing(text, photo_count=0):
    _STATE.last_blocked = False
    ai = _model_answer(text)
    budget_spent = bool(getattr(_STATE, "blocked", False) or getattr(_STATE, "last_blocked", False))
    _STATE.last_blocked = False
    text = evidence_text(text)      # SEC2: injected lines never reach the rule parser or the grounding checks
    rule_result = parser.parse_listing(text, photo_count=photo_count)
    if not isinstance(ai, dict):
        if _model_was_expected():
            # SILENCE B4: the card says why the model did not answer: "budget" (ai_budget refused) or "error"
            rule_result["ai_degraded"] = "budget" if budget_spent else "error"
        return rule_result
    streets = []
    rule_street = rule_result.get("fields", {}).get("street")
    if isinstance(rule_street, str) and rule_street:
        streets.append(rule_street)
    ai_street = ai.get("street")
    if isinstance(ai_street, str) and ai_street and _valid("street", ai_street, text):
        streets.append(location_fields.canonical_street(ai_street) or ai_street)
    wards = [w for w in (rule_result.get("fields", {}).get("ward"),
                         ai.get("ward") if _valid("ward", ai.get("ward"), text) else None)
             if isinstance(w, str) and w and _in_text(w, text)]
    fields = dict(rule_result.get("fields", {}))
    confidence = dict(rule_result.get("confidence", {}))
    # GUESSAREA (Khanh 29/11): a district read from the NAMED AREA of the post (area_landmark table) is no guess.
    named_area_district = (parser.area_landmark(text, skip_near=True) or {}).get("district") or ""
    for field in _AI_FIELDS:
        if field in _NEW_AI_FIELDS and field not in ai:
            continue
        value = ai.get(field)
        rule_grounded = False
        if field == "street":
            completed = _complete_numbered_street(
                value, rule_result.get("fields", {}).get("street"))
            # DUPROOT 13/12: the completed street is the rule parser's own reading of the post
            # ("Đường An Thượng 38"), so it is grounded. The text check below looked for the catalog
            # spelling WITH "Đường" and threw the street away when the post did not write that word
            # ("Studio An Thượng 38 Street" saved with no street, real run 06/11).
            rule_grounded = completed != value
            value = completed
        if not rule_grounded and not _valid(field, value, text):
            # Vòng 3: an unverified AI street is removed, never restored from
            # the rule parser. Other invalid non-null fields keep rule output.
            empty_new_field = field in _NEW_AI_FIELDS and value is None
            if (field == "street" or empty_new_field
                    or (value in (None, "") and field != "ward"
                        and field not in _NEW_AI_FIELDS)):
                fields.pop(field, None)
                confidence.pop(field, None)
            continue
        if field == "price_vnd" and not _price_grounded(value, text):
            continue
        if field == "price_vnd" and not _price_grounded(
                value, parser.strip_short_rate(text, strip_without_month=True)):
            # PRICEDAILY/PRICEVI: reject an AI short-rate value and preserve
            # the rule parser's monthly price when the post also has one.
            continue
        if field == "district" and not _district_grounded(value, text, streets, wards):
            continue
        if field == "ward" and not _ward_grounded(value, text, streets):
            continue
        if field == "bedrooms" and not _bedrooms_grounded(value, text):
            continue
        if field == "street":
            value = location_fields.canonical_street(value)
        elif field == "bedrooms":
            value = int(value)
        elif field == "ward":
            written_ward = value
            levels = locations.area_levels(fields.get("district"), written_ward)
            value = levels.get("ward") or written_ward
            ward_written = ward_written_for_storage(written_ward, value, edited=True)
            if ward_written:
                fields["ward_written"] = ward_written
            else:
                fields.pop("ward_written", None)
        elif field == "district":
            value = next((candidate for candidate in set(locations.OLD_DISTRICTS) | {"Hội An"}
                          if _fold(candidate) == _fold(value)), value)
            rule_district = parser.stated_fields(rule_result).get("district")   # STREETGATE2: a table guess never beats the AI
            if rule_district and _fold(rule_district) != _fold(value):
                value = rule_district
            if (not rule_district and not _in_text(value, text)
                    and _street_is_ambiguous(fields.get("street") or ai.get("street"))):
                continue      # GEOSEG: an AI district the post does not write is a guess on an ambiguous street
            if (not rule_district and not _in_text(value, text)
                    and _street_district_contradicts(
                        fields.get("street") or ai.get("street"), value)):
                continue
        fields[field] = value
        confidence[field] = ("medium" if field not in ("district", "ward")
                             or _in_text(value, text)
                             or (field == "district" and _fold(value) == _fold(named_area_district))
                             else "low")
        if field == "price_vnd" and _price_words_only(value, text):
            confidence[field] = "words"      # SEC-R20 Q6: the card says "(em đọc từ chữ)"
    filled = set()
    if not fields.get("district"):
        district = _street_district(fields.get("street")) if fields.get("street") else None
        if not district:
            district = _district_for_ward(fields.get("ward")) if fields.get("ward") else None
        if not district and fields.get("ward") and fields.get("street"):
            for candidate in _street_candidates(fields["street"]):
                district = locations.street_district_for_ward(
                    locations._strip_road_prefix(candidate), fields["ward"])
                if district:
                    break
        if not district and not _street_segment_hit(fields.get("street")):
            district = _legacy_unit_district(fields.get("street"), text)
        landmark = parser.area_landmark(text) if not district else None
        if landmark and not fields.get("ward"):
            # PARSEVILLA (Khanh 28/11): the named area of the post (Euro Village, FPT City...) settles the
            # district and ward the post did not write; same table as the rule reader.
            district = landmark["district"]
            fields["ward"] = landmark["ward"]
            confidence["ward"] = "low"
            filled.add("ward")
        if not district and not fields.get("street"):
            district = _area_name_district(text)
            canonical = set(locations.OLD_DISTRICTS) | {"Hội An"}
            if district and any(_in_text(name, text) or _written_in_other_script(name, text) for name in canonical):
                district = None          # a district written in the post is never replaced by an area guess
        if district:
            fields["district"] = district
            confidence["district"] = "medium" if _fold(district) == _fold(named_area_district) else "low"
            filled.add("district")
    if not fields.get("ward") and not _street_is_ambiguous(fields.get("street")):
        ward = _legacy_unit_ward(fields.get("street"), text) if fields.get("street") else None
        if not ward:
            ward = _street_ward(fields.get("street")) if fields.get("street") else None
        if ward:
            fields["ward"] = ward
            confidence["ward"] = "low"
            filled.add("ward")
    if not fields.get("district") and fields.get("ward"):
        # A learned current ward is not itself enough to promote its former
        # district (some wards span several former districts).  A same-name
        # whole-district ward is unambiguous; old ward text was handled above.
        district = (fields["ward"] if fields["ward"] in locations.OLD_DISTRICTS
                    else None)
        if district:
            fields["district"] = district
            confidence["district"] = "medium" if _fold(district) == _fold(named_area_district) else "low"
            filled.add("district")
    if fields.get("ward") and fields.get("district") and not _ward_matches_district(
            fields["ward"], fields["district"]):
        # A derived ward is the weaker side of the pair; preserve the
        # stronger district.  If only district was derived, discard it.
        name = "ward" if "ward" in filled else "district"
        if name in filled:
            fields.pop(name, None)
            confidence.pop(name, None)
    # Vòng 4: a strong street table beats an AI-inferred district, but never
    # a district explicitly present in the post.  The old catalog is strong
    # by definition; learned rows must meet the coordinator's threshold.
    district = fields.get("district")
    street_district, strong_street_evidence = _street_district_evidence(fields.get("street"))
    if (district and street_district and strong_street_evidence
            and _fold(district) != _fold(street_district)
            and not _in_text(district, text)):
        fields["district"] = street_district
        confidence["district"] = "low"
        filled.add("district")
    if fields.get("ward") and fields.get("district") and not _ward_matches_district(
            fields["ward"], fields["district"]):
        if "ward" in filled:
            fields.pop("ward", None)
            confidence.pop("ward", None)
        elif "district" in filled:
            fields.pop("district", None)
            confidence.pop("district", None)
    if isinstance(ai.get("highlights"), list):
        # PARSEB: free-text highlights in the same call; only what the post itself proves survives
        merged = listing_rules.merge_ai_highlights(
            fields.get("highlights"), ai["highlights"], text, fields.get("amenities"))
        merged = listing_rules.drop_amenity_highlights(merged, fields.get("amenities"))
        if merged:
            fields["highlights"] = merged
            confidence["highlights"] = "medium"
    result = dict(rule_result)
    result["fields"] = fields
    result["confidence"] = confidence
    result["missing"] = [name for name in REQUIRED_LISTING_FIELDS
                          if name == "photos" and photo_count < 1
                          or name != "photos" and not fields.get(name)]
    return result
