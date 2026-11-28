"""Optional demand reader for renter text; networking is isolated here."""
import json
import os
import re
import time
import unicodedata
import urllib.request

from geo import locations
from broker_clients.client_request import _vn_date, not_budget, parse_client_request, roll_past_move_in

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
    return parse_client_request(text, reference_time=now)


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
        if clean:
            result["areas"] = [{"name": name, "district": name, "ward": None}
                               for name in clean]
            result["district"] = clean[0]
    move_in = raw.get("move_in")
    if isinstance(move_in, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", move_in):
        try:
            import datetime as dt
            dt.date.fromisoformat(move_in)
            result["move_in"] = move_in
        except ValueError:
            pass
    return result


# ---- TAIL4 2: an AI bedroom option must be supported by the renter's words ----------------------------------
_MORE_SIGNAL = re.compile(
    r"trở lên|tro len|or more|or above|\d\s*[a-zа-я]{0,4}\s*\+|以上|이상|и больше|и более|не менее|ít nhất|it nhat|at least",
    re.I)
_HAN_N = {"一": 1, "两": 2, "兩": 2, "二": 2, "三": 3, "四": 4, "五": 5}
_STUDIO_RES = re.compile(
    r"(?<![a-z])studio(?![a-z])|студи|单间|單間|开间|開間|원룸|스튜디오|single\s+room", re.I)
_RU_RES = ((re.compile(r"однушк|одн\w*\s+спальн|одной\s+спальн"), 1),
           (re.compile(r"двушк|двумя\s+спальн|двух\s*комнат"), 2),
           (re.compile(r"трёшк|трешк|тремя\s+спальн"), 3))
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
    if _STUDIO_RES.search(low):
        found.add(0)
    for rx, count in _RU_RES:
        if rx.search(low):
            found.add(count)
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


def read_demand(text, now):
    return read_demand_ex(text, now)["parsed"]


def read_demand_ex(text, now):
    """SEC4 2: {"parsed": fields, "off_topic": bool}; off_topic is True only when the model said exactly true."""
    flag = []
    parsed = _read_demand(text, now, flag)
    return {"parsed": parsed, "off_topic": bool(flag and flag[0] is True)}


def _read_demand(text, now, flag):
    raw_text = str(text or "")
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return _fallback(raw_text, now)
    clean = mask_contacts(raw_text)[:2000]
    payload = json.dumps({
        "model": _MODEL,
        "max_tokens": 1500,
        "system": ("Extract fields when the writer is looking for a place to rent. A terse text "
                   "that gives a place, room count, or price is a rental need. Only when a text is "
                   "clearly about something else, return every field as null. Do not invent a "
                   "value the text does not support. For a rental need, extract the maximum "
                   "monthly budget in VND, acceptable bedroom counts (0 means studio), Da Nang "
                   "districts, and move-in date. Today in Vietnam is "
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
                   "Return compact JSON only, with no markdown or explanation, using exactly "
                   "these keys: max_price_vnd, bedrooms, districts, move_in, off_topic. Use null when "
                   "a field is unknown. off_topic is true when the text is not about renting a "
                   "place to live (for example a question about food, money exchange, transport "
                   "or anything else), otherwise false."),
        "messages": [{"role": "user", "content": clean}],
    }).encode("utf-8")
    headers = {"content-type": "application/json", "x-api-key": key,
               "anthropic-version": _VERSION}
    workspace_id = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
    if workspace_id:
        headers["anthropic-workspace-id"] = workspace_id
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
        model_result = json.loads(answer[start:end + 1])
        ok = True
        if isinstance(model_result, dict):
            flag.append(model_result.get("off_topic"))
        parsed = _ground_bedrooms(_validated(model_result), raw_text)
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
        if (isinstance(model_result, dict) and expected <= set(model_result)
                and all(model_result[name] is None or model_result[name] == []
                        for name in expected)):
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

