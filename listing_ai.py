"""AI-assisted listing reader with a deterministic parser fallback."""
from collections import OrderedDict
import hashlib
import json
import logging
import os
import re
import time
import unicodedata
import urllib.error
import urllib.request

import locations
import parser
from db.listing_rules import REQUIRED_LISTING_FIELDS

log = logging.getLogger(__name__)

_MODEL = "claude-sonnet-5-5"
_URL = "https://api.anthropic.com/v1/messages"
_VERSION = "2023-06-01"
_AI_FIELDS = (
    "price_vnd", "district", "street",
    "deposit_months", "min_lease_months", "electricity_price",
    "electricity_unit", "water_price", "water_unit",
)
_CACHE = OrderedDict()
_CACHE_LIMIT = 256
_UNITS = {"per_kwh", "state_price", "per_person", "included"}
_FURNISHING = {"full", "basic", "none"}


def _fold(value):
    value = unicodedata.normalize("NFD", str(value or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in value if unicodedata.category(c) != "Mn").lower()


def _prompt():
    path = os.path.join(os.path.dirname(__file__), "data", "listing_ai_prompt.txt")
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _call_model(text, *, timeout=8):
    """Call Claude and return its JSON object, or None for every failure."""
    if os.environ.get("LISTING_AI", "1") == "0":
        return None
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return None
    started = time.monotonic()
    input_tokens = output_tokens = 0
    try:
        payload = json.dumps({
            "model": _MODEL,
            "max_tokens": 1500,
            "system": _prompt(),
            "messages": [{"role": "user", "content": text[:6000]}],
        }).encode("utf-8")
        headers = {"content-type": "application/json", "x-api-key": key,
                   "anthropic-version": _VERSION}
        workspace_id = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
        if workspace_id:
            headers["anthropic-workspace-id"] = workspace_id
        req = urllib.request.Request(
            _URL, data=payload, method="POST",
            headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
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
        return result
    except Exception:
        return None
    finally:
        elapsed = time.monotonic() - started
        cost = (float(input_tokens or 0) * 2 + float(output_tokens or 0) * 10) / 1_000_000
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


def _canonical_street(value):
    key = re.sub(r"^(duong|street|st)\s+", "", _fold(value)).strip()
    streets = locations._load()["street_by_norm"]
    direct = streets.get(key)
    if direct:
        return direct
    for catalog_key, display in streets.items():
        if catalog_key.replace("y", "i") == key.replace("y", "i"):
            return display
    numeric_aliases = {"2/9": "2 thang 9", "02/09": "2 thang 9"}
    return streets.get(numeric_aliases.get(key, ""))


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


def _street_district(canonical):
    if not canonical:
        return None
    key = locations._strip_road_prefix(_fold(canonical))
    return locations._load().get("street_districts", {}).get(key)


def _legacy_valid(field, value, text):
    if value is None:
        return False
    if field == "district":
        allowed = set(locations.OLD_DISTRICTS) | {"Hội An"}
        return any(_fold(value) == _fold(candidate) for candidate in allowed) and _in_text(value, text)
    if field == "street":
        return isinstance(value, str) and _in_text(value, text) and (
            _near_marker(value, text, r"duong|street|st\.?|vi tri|location|dia chi") or
            _canonical_street(value) is not None)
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
    if field == "street":
        if not isinstance(value, str):
            return False
        canonical = _canonical_street(value)
        if canonical:
            return _street_in_text(value, canonical, text)
        if re.fullmatch(r"[\d\s/.-]+", value):
            return False
        blocked = {"my an", "nam viet a", "ngu hanh son", "bath house", "bath house", "an hai dong"}
        return _street_in_text(value, value, text) and _fold(value) not in blocked
    if field.endswith("_unit"):
        return value in _UNITS
    if field in {"price_vnd", "electricity_price", "water_price"}:
        limit = 1_000_000_000 if field == "price_vnd" else 1_000_000
        return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= limit
    if field in {"deposit_months", "min_lease_months"}:
        limit = 24 if field == "deposit_months" else 120
        return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value <= limit
    return False


def read_listing(text, photo_count=0):
    rule_result = parser.parse_listing(text, photo_count=photo_count)
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()
    if digest in _CACHE:
        ai = _CACHE[digest]
        _CACHE.move_to_end(digest)
    else:
        ai = _call_model(text)
        _CACHE[digest] = ai
        _CACHE.move_to_end(digest)
        while len(_CACHE) > _CACHE_LIMIT:
            _CACHE.popitem(last=False)
    if not isinstance(ai, dict):
        return rule_result
    fields = dict(rule_result.get("fields", {}))
    confidence = dict(rule_result.get("confidence", {}))
    for field in _AI_FIELDS:
        value = ai.get(field)
        if not _valid(field, value, text):
            # Vòng 3: an unverified AI street is removed, never restored from
            # the rule parser. Other invalid non-null fields keep rule output.
            if field == "street" or value in (None, ""):
                fields.pop(field, None)
                confidence.pop(field, None)
            continue
        if field == "street":
            value = _canonical_street(value) or value
        elif field == "district":
            value = next((candidate for candidate in set(locations.OLD_DISTRICTS) | {"Hội An"}
                          if _fold(candidate) == _fold(value)), value)
            rule_district = rule_result.get("fields", {}).get("district")
            if rule_district and _fold(rule_district) != _fold(value):
                value = rule_district
        fields[field] = value
        confidence[field] = "medium"
    result = dict(rule_result)
    result["fields"] = fields
    result["confidence"] = confidence
    result["missing"] = [name for name in REQUIRED_LISTING_FIELDS
                          if name == "photos" and photo_count < 1
                          or name != "photos" and not fields.get(name)]
    return result
