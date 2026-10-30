"""Pure domain rules for the renter sale bot."""
import re

from client_request import parse_client_request
from db import client_rules, renter
import demand_ai

MINIAPP_EDIT_READY = False
LANGS = ("vi", "en", "ru", "zh", "ko")
STEPS = ("budget", "bedrooms", "area")
BUDGET_OPTIONS = (5, 8, 10, 15, 20, 30)
BEDROOM_OPTIONS = client_rules.BEDROOM_OPTIONS
AREA_KEYS = {
    "haichau": "Hải Châu", "thanhkhe": "Thanh Khê", "sontra": "Sơn Trà",
    "nguhanhson": "Ngũ Hành Sơn", "lienchieu": "Liên Chiểu", "camle": "Cẩm Lệ",
}


def language_from_code(code):
    value = str(code or "").lower()
    if value.startswith("en"):
        return "en"
    if value in ("vi", "ru", "ko"):
        return value
    if value in ("zh", "zh-hans", "zh-hant"):
        return "zh"
    return None


def detect_language(text):
    value = str(text or "")
    if re.search(r"[\uac00-\ud7af\u1100-\u11ff]", value):
        return "ko"
    if re.search(r"[\u4e00-\u9fff]", value):
        return "zh"
    if re.search(r"[\u0400-\u04ff]", value):
        return "ru"
    if re.search(r"[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", value):
        return "vi"
    return None


def redact_phones(text):
    return demand_ai.mask_contacts(text)


def read_request(text, now):
    return {"parsed": parse_client_request(text, reference_time=now),
            "clean_text": redact_phones(text)}


def read_anything(parsed):
    data = parsed or {}
    return (data.get("max_price") is not None
            or data.get("bedrooms") is not None
            or bool(data.get("accepted_bedrooms"))
            or bool(data.get("district")) or bool(data.get("areas")))


def missing_steps(parsed):
    data = parsed or {}
    missing = []
    if data.get("max_price") is None:
        missing.append("budget")
    if data.get("bedrooms") is None and not data.get("accepted_bedrooms"):
        missing.append("bedrooms")
    if not data.get("district") and not data.get("areas"):
        missing.append("area")
    return missing


def _bedroom_scalar(choices):
    def number(value):
        return 0 if value == "studio" else 4 if value == "4+" else int(value)
    return min((number(value) for value in choices), default=None)


def apply_answer(parsed, step, value):
    result = dict(parsed or {})
    if step == "budget":
        if (not isinstance(value, (int, float)) or isinstance(value, bool)
                or not 1 <= value <= 200):
            raise ValueError("bad_answer")
        result["max_price"] = int(value * 1_000_000)
        return result
    if step == "bedrooms":
        if value not in BEDROOM_OPTIONS:
            raise ValueError("bad_answer")
        choices = client_rules.normalize_bedroom_choices(result.get("accepted_bedrooms") or [])
        if value in choices:
            choices.remove(value)
        else:
            choices.append(value)
        result["accepted_bedrooms"] = choices
        result["bedrooms"] = _bedroom_scalar(choices)
        return result
    if step == "area":
        if value not in AREA_KEYS:
            raise ValueError("bad_answer")
        district = AREA_KEYS[value]
        areas = [dict(item) for item in (result.get("areas") or [])]
        match = next((item for item in areas if item.get("district") == district), None)
        if match:
            areas.remove(match)
        else:
            areas.append({"name": district, "district": district, "ward": None})
        result["areas"] = areas
        if areas:
            result["district"] = areas[0]["district"]
            result["ward"] = areas[0].get("ward")
        else:
            result.pop("district", None)
            result.pop("ward", None)
        return result
    raise ValueError("bad_answer")


def answer_typed(parsed, step, text):
    value = str(text or "").strip()
    if step == "budget" and re.fullmatch(r"\d{1,3}(?:[,.]\d+)?", value):
        number = float(value.replace(",", "."))
        return apply_answer(parsed, step, number) if 1 <= number <= 200 else None
    if step == "bedrooms" and re.fullmatch(r"\d{1,2}", value):
        number = int(value)
        if not 0 <= number <= 10:
            return None
        choice = "studio" if number == 0 else number if number <= 3 else "4+"
        result = dict(parsed or {})
        result["accepted_bedrooms"] = [choice]
        result["bedrooms"] = _bedroom_scalar([choice])
        return result
    return None


def _ts(now):
    return now.timestamp() if hasattr(now, "timestamp") else float(now)


def start_gate(tg_id, now):
    if renter.get_active_request(tg_id):
        return "already_open"
    if renter.count_recent_requests(tg_id, _ts(now)) >= 3:
        return "limit_7d"
    return "ok"


def ai_allowed(tg_id, now):
    return renter.count_ai_calls(tg_id, _ts(now)) < 5


def submit_draft(tg_id, token, name, now):
    stamp = _ts(now)
    draft = renter.get_draft(tg_id, stamp)
    if not draft or draft.get("token") != token:
        return {"ok": False, "reason": "stale"}
    if missing_steps(draft["parsed_fields"]):
        return {"ok": False, "reason": "incomplete"}
    fields = dict(draft["parsed_fields"])
    fields["max_brokers"] = 5
    try:
        rid = renter.create_request(tg_id, name or "", fields,
                                    draft.get("original_text", ""),
                                    language=draft.get("language", "en"), now=stamp)
    except ValueError as exc:
        reasons = {"renter_already_has_open_request": "already_open",
                   "renter_request_limit_7_days": "limit_7d"}
        return {"ok": False, "reason": reasons.get(str(exc), "stale")}
    renter.queue_message(tg_id, "renter_request_created",
                         {"request_id": rid, "language": draft.get("language", "en")},
                         request_id=rid)
    renter.delete_draft(tg_id)
    return {"ok": True, "request_id": rid}


def set_max_brokers(tg_id, rid, n, now):
    if n not in (3, 5, 10):
        return "bad_value"
    row = renter.get_request(rid)
    if not row:
        return "not_found"
    if row["renter_telegram_id"] != tg_id:
        return "not_yours"
    if row["status"] not in ("open", "proposed", "chosen"):
        return "closed"
    renter.update_request_fields(rid, {"max_brokers": n})
    return "ok"


def close_request_for(tg_id, rid, now):
    row = renter.get_request(rid)
    if not row:
        return "not_found"
    if row["renter_telegram_id"] != tg_id:
        return "not_yours"
    if row["status"] in ("closed", "expired"):
        return "already_closed"
    renter.close_request(rid, now=_ts(now))
    from db import renter_owner
    renter_owner.sync_closed(_ts(now))
    return "closed"
