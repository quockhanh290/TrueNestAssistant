"""Optional demand reader for renter text; networking is isolated here."""
import copy
import hashlib
import json
import os
import re
import time
import unicodedata
import urllib.request

from geo import locations
from broker_clients.client_request import _vn_date, not_budget, parse_client_request, roll_past_move_in
from ai.anthropic_headers import anthropic_headers
from core import schema
from db import softreq

_URL = "https://api.anthropic.com/v1/messages"
_MODEL = "claude-haiku-5-5"
_VERSION = "2023-06-01"
_DISTRICT_CATALOGUE = ", ".join(locations.OLD_DISTRICTS)


def mask_contacts(text):
    value = str(text or "")
    phone = re.compile(
        r"(?<!\d)(?:\+?84|0)(?:[ .-]?\d){8,11}(?!\d)", re.I)
    value = phone.sub("", value)
    value = re.sub(r"(?<![\w.])@[A-Za-z0-9_]{2,}", "", value)
    return value


def _fold(value):
    return "".join(ch for ch in unicodedata.normalize("NFD", str(value or "").lower())
                   if unicodedata.category(ch) != "Mn").replace("đ", "d")


def _fallback(text, now):
    return normalize_type_options(_with_softreq(parse_client_request(text, reference_time=now), text))


_TYPE_ORDER = ("apartment", "house", "room", "studio", "villa", "commercial")    # = renter_rules.PTYPES (pinned by a test)


def normalize_type_options(parsed):
    """PTYPE2 15/12 (Khanh): a first text that names several home types ("villa or house") becomes ``property_types``
    (a list, schema order) with no single ``property_type``; one type keeps the single field. Both the renter bot
    and the secretary read through here, and a first text with any type skips the type question."""
    result = dict(parsed or {})
    options = result.pop("property_type_options", None)
    if isinstance(options, (list, tuple)):
        kinds = [kind for kind in _TYPE_ORDER if kind in options and kind in schema.PROPERTY_TYPES]
        if len(kinds) > 1:
            result["property_types"] = kinds
            result.pop("property_type", None)
        elif kinds and not result.get("property_type"):
            result["property_type"] = kinds[0]
    if result.get("property_types"):       # the rules filled a list next to the model's single type: the list wins
        result.pop("property_type", None)
    return result


def _with_softreq(parsed, text):
    """Add rule-read renter wishes only when the message contains a readable rental field."""
    result = dict(parsed or {})
    keys = result.get("softreq_keys") or softreq.extract_keys(text)
    if keys and any(value not in (None, "", []) for key, value in result.items()
                    if key != "softreq_keys"):
        result["softreq_keys"] = [key for key in softreq.KEYS if key in keys]
    elif not any(value not in (None, "", []) for key, value in result.items()
                 if key != "softreq_keys"):
        result.pop("softreq_keys", None)
    return result


def fill_missing_from_rules(parsed, text, now):
    """Keep AI fields and fill only its empty fields with the shared rule reader."""
    result = dict(parsed or {})
    for name, value in _fallback(text, now).items():
        if result.get(name) in (None, "", []):
            result[name] = value
    return result


def _validated(raw):
    if not isinstance(raw, dict):
        return {}
    result = {}
    budget = raw.get("max_price_vnd")
    if isinstance(budget, (int, float)) and not isinstance(budget, bool) and 1_000_000 <= budget <= 200_000_000:
        result["max_price"] = int(budget)
    minimum = raw.get("min_price_vnd")
    if (isinstance(minimum, (int, float)) and not isinstance(minimum, bool)
            and 1_000_000 <= minimum <= 200_000_000
            and ("max_price" not in result or minimum <= result["max_price"])):
        result["min_price"] = int(minimum)
    bedrooms = raw.get("bedrooms")
    if isinstance(bedrooms, list):
        clean = []
        for item in bedrooms:
            if isinstance(item, int) and not isinstance(item, bool) and 0 <= item <= 10 and item not in clean:
                clean.append(item)
        if clean:
            clean.sort()
            result["bedrooms"] = clean[0]
            result["bedroom_options"] = clean
    districts = raw.get("districts")
    if isinstance(districts, list):
        catalogue = {_fold(name): name for name in locations.OLD_DISTRICTS}
        clean = []
        for item in districts:
            canonical = catalogue.get(_fold(item)) if isinstance(item, str) else None
            if canonical and canonical not in clean:
                clean.append(canonical)
        if len(clean) >= 6:
            clean = []      # RENTERINTAKEA 03/12: nearly every district = "any district", no area limit
        if clean:
            result["areas"] = [{"name": name, "district": name, "ward": None}
                               for name in clean]
            result["district"] = clean[0]
    move_in = raw.get("move_in")
    if isinstance(move_in, str) and re.fullmatch(r"\d{4}-\d{2}", move_in):
        move_in += "-01"      # RENTERINTAKEA 03/12: a month-only answer ("2027-01") is the 1st, as the rules read "đầu tháng 12"
    if isinstance(move_in, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", move_in):
        try:
            import datetime as dt
            dt.date.fromisoformat(move_in)
            result["move_in"] = move_in
        except ValueError:
            pass
    lease = raw.get("lease_months")
    if isinstance(lease, int) and not isinstance(lease, bool) and 1 <= lease <= 60:
        result["lease_months"] = lease
    furnishing = raw.get("furnishing")
    if furnishing in ("full", "basic", "empty"):
        result["furnishing"] = furnishing
    pets = raw.get("pets")
    if pets in ("allowed", "none"):
        result["pets"] = pets
    property_type = raw.get("property_type")
    if property_type in schema.PROPERTY_TYPES:
        result["property_type"] = property_type
    wishes = raw.get("softreq_keys")
    if isinstance(wishes, list):
        clean = [key for key in softreq.KEYS if key in wishes]
        if clean:
            result["softreq_keys"] = clean
    return result


# ---- TAIL4 2: an AI bedroom option must be supported by the renter's words ----------------------------------
_MORE_SIGNAL = re.compile(
    r"trở lên|tro len|or more|or above|\d\s*[a-zа-я]{0,4}\s*\+|以上|이상|и больше|и более|не менее|ít nhất|it nhat|at least",
    re.I)
_HAN_N = {"一": 1, "两": 2, "兩": 2, "二": 2, "三": 3, "四": 4, "五": 5}
_STUDIO_RES = re.compile(
    r"(?<![a-z])studio(?![a-z])|студи|单间|單間|开间|開間|원룸|스튜디오|single\s+room", re.I)
# RENTERINTAKEA 03/12: "одной или двумя спальнями" names 1 too (the noun follows the second number only)
_RU_RES = ((re.compile(r"однушк|одн\w*\s+(?:(?:или|и)\s+\w+\s+)?спальн|одной\s+спальн"), 1),
           (re.compile(r"двушк|двумя\s+спальн|двух\s*комнат"), 2),
           (re.compile(r"трёшк|трешк|тремя\s+спальн"), 3))
_RU_NUM_ROOM = re.compile(r"(?<![\d.,])(\d{1,2})\s+(?:[а-яё]+\s+)?спальн")   # "1 отдельная спальня"
_HAN_ROOM = re.compile(r"([一两兩二三四五])\s*个\s*(?:卧室|臥室|房间|房間|房)")
_SPAN = re.compile(
    r"(?<![\d.,])(\d{1,2})\s*(?:-|–|—|~|或|hoặc|hoac|or|или)\s*(\d{1,2})(?![\d.,])", re.I)


def bedroom_evidence(text):
    """Bedroom counts the renter's own words support (shared listing reader + client reader + renter vocabulary)."""
    from ai import listing_ai
    raw = unicodedata.normalize("NFC", str(text or ""))
    found = set(listing_ai._bedrooms_in(raw))
    try:
        parsed = parse_client_request(raw)
    except Exception:
        parsed = {}
    for item in (parsed.get("bedroom_options") or []):
        if isinstance(item, int):
            found.add(item)
    if isinstance(parsed.get("bedrooms"), int) and not isinstance(parsed.get("bedrooms"), bool):
        found.add(parsed["bedrooms"])
    low = raw.lower()
    if any(not re.search(r"(?<![а-яёa-z])не\s*[\"'(«]?\s*$", low[:m.start()]) for m in _STUDIO_RES.finditer(low)):
        found.add(0)
    for rx, count in _RU_RES:
        if rx.search(low):
            found.add(count)
    for m in _RU_NUM_ROOM.finditer(low):
        found.add(int(m.group(1)))
    for m in _HAN_ROOM.finditer(raw):
        found.add(_HAN_N[m.group(1)])
    for m in _SPAN.finditer(low):
        found.update((int(m.group(1)), int(m.group(2))))
    return found


def _ground_bedrooms(parsed, text):
    """Keep only AI bedroom options the text supports; none left -> drop both fields (rules refill)."""
    options = parsed.get("bedroom_options")
    if not options:
        return parsed
    evidence = bedroom_evidence(text)
    keep = [n for n in options if n in evidence]
    if evidence and _MORE_SIGNAL.search(str(text or "")):
        floor = min(evidence)
        keep = [n for n in options if n in evidence or n > floor]
    if keep:
        parsed["bedroom_options"] = keep
        parsed["bedrooms"] = keep[0]
    else:
        parsed.pop("bedroom_options", None)
        parsed.pop("bedrooms", None)
    return parsed


# PTYPEINFER 15/12 (Khanh): a home type counts only when the renter typed one. "2 phòng ngủ" / "căn" alone say nothing.
_TYPE_WORDS = {
    "apartment": r"căn\s*hộ|can\s*ho|chung\s*cư|chung\s*cu|(?<![a-z])(?:apartment|flat|condo)s?(?![a-z])|아파트|公寓|квартир",
    "house": r"(?<!\w)nhà(?!\s+(?:hàng|thuốc|sách|ga)(?!\w))(?!\w)|nha\s+(?:pho|nguyen\s+can)|(?<![a-z])(?:house|townhouse)s?(?![a-z])"
             r"|주택|整栋|(?<![药书厨])房子|(?<!\w)дом(?:а|у|е|ом|ы)?(?!\w)",
    "room": r"phòng\s+trọ|phong\s+tro|thuê\s+phòng(?!\s+ngủ)|(?<![a-z])rooms?\s+(?:for|to)\s+rent|(?<![a-z])(?:a|one|single)\s+room(?![a-z])|(?<![가-힣])방(?!\w)|房间|комнату",
    "studio": r"studio|원룸|单间|студи",
    "villa": r"villa|biệt\s+thự|biet\s+thu|빌라|别墅|вилл",
    "commercial": r"mặt\s+bằng|mat\s+bang|commercial|shophouse|상가|商业|коммерч",
}
_TYPE_WORD_RES = {kind: re.compile(rx, re.I) for kind, rx in _TYPE_WORDS.items()}


def _ground_property_type(parsed, text, now):
    """Keep a model-read home type only when the text names that type; the rule reader's type (single or several) wins.
    No type typed -> no type, so the bot asks "Loại nhà" (Ember) and the secretary leaves it open."""
    result = dict(parsed or {})
    model_kinds = list(result.get("property_types") or ([result["property_type"]] if result.get("property_type") else []))
    result.pop("property_type", None)
    result.pop("property_types", None)
    value = unicodedata.normalize("NFC", str(text or ""))
    kept = [kind for kind in model_kinds if kind in _TYPE_WORD_RES and _TYPE_WORD_RES[kind].search(value)]
    ruled = _fallback(text, now)
    if ruled.get("property_types") or ruled.get("property_type"):
        for name in ("property_type", "property_types"):
            if ruled.get(name):
                result[name] = ruled[name]
        return result
    if len(kept) == 1:
        result["property_type"] = kept[0]
    elif len(kept) > 1:
        result["property_types"] = [kind for kind in _TYPE_ORDER if kind in kept]
    return result


def _answer_object(answer, start, end):
    """The JSON object of the answer. RENTERINTAKEA 03/12: with thinking disabled the model sometimes writes an
    object, a prose self-correction, then a corrected object; the span from the first { to the last } is then
    not JSON (holdout 2, h2-02). Use the last whole object in that case; none -> the original JSON error."""
    try:
        return json.loads(answer[start:end + 1])
    except ValueError as exc:
        error = exc
    decoder, found, pos = json.JSONDecoder(), None, start
    while 0 <= pos <= end:
        try:
            value, stop = decoder.raw_decode(answer, pos)
        except ValueError:
            pos = answer.find("{", pos + 1)
            continue
        if isinstance(value, dict):
            found = value
        pos = answer.find("{", stop)
    if found is None:
        raise error
    return found


def read_demand(text, now):
    return read_demand_ex(text, now)["parsed"]


_REUSE = {}                 # (actor id, sha256 of the folded text) -> (stored at, result); in-process, 24 hours
_REUSE_MAX = 5000
_REUSE_SECONDS = 24 * 3600


def _reuse_key(text):
    from ai import ai_budget
    actor = ai_budget.current_actor()
    if not actor:
        return None
    folded = " ".join(str(text or "").split()).lower()
    from core import config
    # the ledger database is part of the key: a different database (another environment) shares no answers
    return (str(getattr(config, "DB_PATH", "")), actor[0], hashlib.sha256(folded.encode("utf-8")).hexdigest())


def read_demand_ex(text, now):
    """SEC4 2: {"parsed": fields, "off_topic": bool}; off_topic is True only when the model said exactly true.
    A9 03/12: the same actor sending the same text within 24 hours gets the earlier AI answer (no HTTP, no ledger row)."""
    from ai import ai_budget
    rkey = _reuse_key(text)
    if rkey is not None:
        hit = _REUSE.get(rkey)
        if hit is not None:
            if ai_budget._now() - hit[0] < _REUSE_SECONDS:
                return copy.deepcopy(hit[1])
            del _REUSE[rkey]
    flag, ok_box = [], []
    parsed = _read_demand(text, now, flag, ok_box)
    parsed = normalize_type_options(_clamp_month_move_in(parsed, now))
    result = {"parsed": parsed, "off_topic": bool(flag and flag[0] is True)}
    if rkey is not None and ok_box:
        _REUSE.pop(rkey, None)
        _REUSE[rkey] = (ai_budget._now(), copy.deepcopy(result))
        while len(_REUSE) > _REUSE_MAX:
            del _REUSE[next(iter(_REUSE))]
    return result


def _clamp_month_move_in(parsed, now):
    """03/12: a month-only move-in for the current month reads as the 1st, already past: use today instead."""
    import datetime as dt
    try:
        mi = (parsed or {}).get("move_in")
        if isinstance(mi, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", mi):
            today = now.date() if hasattr(now, "date") else now
            d = dt.date.fromisoformat(mi)
            if (d.year, d.month) == (today.year, today.month) and d < today:
                parsed = dict(parsed)
                parsed["move_in"] = today.isoformat()
    except Exception:
        pass
    return parsed


def _read_demand(text, now, flag, ok_box=None):
    raw_text = str(text or "")
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return _fallback(raw_text, now)
    clean = mask_contacts(raw_text)[:2000]
    payload = json.dumps({
        "model": _MODEL,
        "max_tokens": 400,
        "thinking": {"type": "disabled"},      # RENTERINTAKEA: the default thinking spent ~60% of the output tokens
        "system": ("Extract fields when the writer is looking for a place to rent. A terse text "
                   "that gives a place, room count, or price is a rental need. Only when a text is "
                   "clearly about something else, return every field as null. Do not invent a "
                   "value the text does not support. For a rental need, extract the maximum "
                   "monthly budget in VND, acceptable bedroom counts (0 means studio), Da Nang "
                   "districts, move-in date, minimum monthly budget, lease length, furnishing, "
                   "pets, property type, and explicitly stated extra wishes. Today in Vietnam is "
                   f"{_vn_date(now).isoformat()}; a move-in day or month without a year is its next "
                   "occurrence on or after today. The district catalogue is: "
                   f"{_DISTRICT_CATALOGUE}. Names, translations, and transliterations in any "
                   "script map to one of these districts; return the catalogue spelling. Apply "
                   "these reading rules in every language: "
                   "'about X' (including tầm, khoảng, around, 左右, 정도) means maximum budget X; "
                   "'N bedrooms or more' means every choice from N through the 4+ choice, so 2 or "
                   "more is [2,3,4], 4 or more is [4]; a Da Nang landmark, beach, or place near "
                   "the airport implies its "
                   "catalogue district, for example Mỹ Khê, My Khe, 美溪, 미케, or Миткхе means "
                   "Sơn Trà; convert foreign money approximately to VND using USD 25,000 and KRW "
                   "18.5, and read '12 000 тыс.' as 12 million; 单间 and 원룸 mean studio. "
                   "min_price_vnd is the minimum monthly budget in VND ('from 10 to 15 million' "
                   "means 10000000); use null when absent. lease_months is an integer number of "
                   "months (one year is 12, half a year is 6). furnishing is full, basic, or empty "
                   "for fully furnished, basic furniture, or an empty home. pets is allowed when "
                   "the renter has or brings a pet, none when they explicitly have no pets, and "
                   "null otherwise. property_type is one of: "
                   f"{', '.join(sorted(schema.PROPERTY_TYPES))}. softreq_keys contains only wishes "
                   "the renter explicitly asks for, using these codes: "
                   f"{'; '.join(key + ' = ' + softreq.LABEL_EN[key] for key in softreq.KEYS)}. "
                   "A code is added only when the text itself asks for that thing; a related, "
                   "implied, or merely mentioned detail (a bathroom count, a cleanliness word, a "
                   "listed facility) is not a code. When unsure, leave the code out. Not a code: "
                   "a kitchen that is large or simply present (bếp rộng, с кухней) is not "
                   "private_kitchen, which needs a kitchen of the renter's own; naming an area or "
                   "ward is not near_beach, which needs the beach or sea named; clean or new is "
                   "not no_mold; quiet and no_construction need those words in the text. "
                   "A text that says apartment, căn hộ, квартира, "
                   "公寓, or 아파트 means property_type apartment. "
                   "Write property_type only when the text itself names a type of home; a bedroom "
                   "count, 'căn', or 'phòng ngủ' alone is not a type, so leave it out. "
                   "Return one line of compact JSON only, with no markdown or explanation, using "
                   "only these keys: max_price_vnd, min_price_vnd, bedrooms, districts, move_in, "
                   "lease_months, furnishing, pets, property_type, softreq_keys, off_topic. "
                   "Write only the keys that have a value: leave out a field that is unknown, "
                   "never write null, an empty list, or an empty string. When nothing can be "
                   "read, return {}. off_topic is written only when it is true: the text is not "
                   "about renting a place to live (for example a question about food, money "
                   "exchange, transport or anything else)."),
        "messages": [{"role": "user", "content": clean}],
    }, separators=(",", ":")).encode("utf-8")
    headers = anthropic_headers(key, _VERSION)
    req = urllib.request.Request(
        _URL, data=payload, method="POST",
        headers=headers)
    from ai import ai_budget, ai_health
    ticket = ai_budget.reserve("demand_ai")
    if ticket is None:
        return _fallback(raw_text, now)
    input_tokens = output_tokens = 0
    ok = False                # OPSACT S21: True only when the answer was usable
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        ai_health.ok("demand_ai")
        usage = data.get("usage") if isinstance(data, dict) else None
        if isinstance(usage, dict):
            input_tokens, output_tokens = usage.get("input_tokens"), usage.get("output_tokens")
        parts = data.get("content", []) if isinstance(data, dict) else []
        answer = next((part.get("text") for part in parts
                       if isinstance(part, dict) and part.get("type") == "text"), None)
        if not isinstance(answer, str):
            return _fallback(raw_text, now)
        start, end = answer.find("{"), answer.rfind("}")
        if start < 0 or end < start:
            return _fallback(raw_text, now)
        model_result = _answer_object(answer, start, end)
        ok = True
        if ok_box is not None:
            ok_box.append(True)
        if isinstance(model_result, dict):
            flag.append(model_result.get("off_topic"))
        parsed = _with_softreq(_ground_property_type(_ground_bedrooms(_validated(model_result), raw_text), raw_text, now), raw_text)
        if parsed.get("move_in"):
            # PRODFIX 19/11: the model guesses a year it was never told; a past date without a written year
            # moves to the nearest day/month on or after today (staging stored 2024-12-01 for "đầu tháng 12").
            parsed["move_in"] = roll_past_move_in(parsed["move_in"], raw_text, now)
        if parsed.get("max_price") is not None and not_budget(parsed["max_price"], raw_text):
            del parsed["max_price"]       # HOLDAI: a deposit / holding fee / listing code is not the budget; the rules refill it
        if not parsed and flag and flag[-1] is True:
            return {}            # SEC4 2: the model says off topic and read nothing: the rules must not invent a field
        if parsed:
            return fill_missing_from_rules(parsed, raw_text, now)
        expected = {"max_price_vnd", "bedrooms", "districts", "move_in"}   # off_topic is optional
        if (isinstance(model_result, dict)
                and all(model_result.get(name) in (None, []) for name in expected)):   # an absent key reads as null
            return fill_missing_from_rules({}, raw_text, now)
        return _fallback(raw_text, now)
    except Exception as exc:
        ai_health.failed("demand_ai", exc, started=started)     # AIKEY 29/11
        return _fallback(raw_text, now)
    finally:
        ai_budget.settle(ticket, _MODEL, input_tokens, output_tokens, ok=ok)


# ---- SEC4b 2.1: a home word beats the AI's off_topic flag --------------------------------------------------
_HOME_WORD_RES = tuple(re.compile(x, re.I) for x in (
    # vi: nhà (not nhà hàng / thuốc / sách / ga), căn (căn hộ included), phòng
    r"(?<!\w)nhà(?!\s+(?:hàng|thuốc|sách|ga)(?!\w))(?!\w)",
    r"(?<!\w)(?:căn|phòng)(?!\w)",
    # en
    r"(?<![a-z])(?:house|home|apartment|flat|room|studio|condo|villa)s?(?![a-z])",
    # ko: 집 / 방 on their own (a Hangul letter right before = compound such as 맛집, 쌀국수집)
    r"(?<![가-힣])(?:집|방)",
    r"아파트|원룸|빌라",
    # zh
    r"(?<![药书厨])房|公寓|居室",
    # ru
    r"квартир|комнат|студи",
    r"(?<!\w)дом(?:а|у|е|ом|ы|ов|ам|ах|ами)?(?!\w)",
))


def has_home_word(text):
    """True when the message names a home (vi/en/ko/zh/ru); such a message is never off-topic by the AI flag."""
    value = unicodedata.normalize("NFC", str(text or ""))
    return any(rx.search(value) for rx in _HOME_WORD_RES)

