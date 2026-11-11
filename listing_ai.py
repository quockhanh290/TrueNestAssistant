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

import locations
import location_fields
from listing_address import ward_written_for_storage
import cities
import parser
from db import vntime
from db.listing_rules import REQUIRED_LISTING_FIELDS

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
    path = os.path.join(os.path.dirname(__file__), "data", "listing_ai_prompt.txt")
    with open(path, encoding="utf-8") as fh:
        return fh.read().replace("2026-11-01", vntime.today().isoformat())


def _call_model(text, *, timeout=8):
    """Call Claude and return its JSON object, or None for every failure."""
    from db import settings
    if not settings.get("LISTING_AI"):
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


def _street_district(canonical):
    if not canonical:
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
    if not canonical:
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


def read_listing(text, photo_count=0):
    rule_result = parser.parse_listing(text, photo_count=photo_count)
    ai = _model_answer(text)
    if not isinstance(ai, dict):
        return rule_result
    fields = dict(rule_result.get("fields", {}))
    confidence = dict(rule_result.get("confidence", {}))
    for field in _AI_FIELDS:
        if field in _NEW_AI_FIELDS and field not in ai:
            continue
        value = ai.get(field)
        if field == "street":
            value = _complete_numbered_street(
                value, rule_result.get("fields", {}).get("street"))
        if not _valid(field, value, text):
            # Vòng 3: an unverified AI street is removed, never restored from
            # the rule parser. Other invalid non-null fields keep rule output.
            empty_new_field = field in _NEW_AI_FIELDS and value is None
            if (field == "street" or empty_new_field
                    or (value in (None, "") and field != "ward"
                        and field not in _NEW_AI_FIELDS)):
                fields.pop(field, None)
                confidence.pop(field, None)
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
            rule_district = rule_result.get("fields", {}).get("district")
            if rule_district and _fold(rule_district) != _fold(value):
                value = rule_district
            if (not rule_district and not _in_text(value, text)
                    and _street_district_contradicts(
                        fields.get("street") or ai.get("street"), value)):
                continue
        fields[field] = value
        confidence[field] = ("medium" if field not in ("district", "ward")
                             or _in_text(value, text) else "low")
    filled = set()
    if not fields.get("district"):
        district = _street_district(fields.get("street")) if fields.get("street") else None
        if not district:
            district = _district_for_ward(fields.get("ward")) if fields.get("ward") else None
        if not district:
            district = _legacy_unit_district(fields.get("street"), text)
        if district:
            fields["district"] = district
            confidence["district"] = "low"
            filled.add("district")
    if not fields.get("ward"):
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
            confidence["district"] = "low"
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
    result = dict(rule_result)
    result["fields"] = fields
    result["confidence"] = confidence
    result["missing"] = [name for name in REQUIRED_LISTING_FIELDS
                          if name == "photos" and photo_count < 1
                          or name != "photos" and not fields.get(name)]
    return result
