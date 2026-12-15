"""Pure domain rules for the renter sale bot."""
import contextvars
import datetime as dt
import hashlib
import json
import re
from contextlib import closing
from zoneinfo import ZoneInfo

from broker_clients.client_request import parse_client_request
from db import client_rules, gate, matching, renter, request_fields, settings, softreq
from renter import free_text
from ai import demand_ai
from geo import locations
from geo import near as near_geo
from core import schema
from intake.normalize import normalize_phone

MINIAPP_EDIT_READY = True
LANGS = ("vi", "en", "ru", "zh", "ko")
_APP_LANG = contextvars.ContextVar("renter_app_language", default=None)


def set_app_language(value):
    """The mini app tells the server which language the renter picked (header X-App-Lang); it wins on
    every screen of that one web request. Set at the start of each request, so it never leaks to the next."""
    value = str(value or "").strip().lower().split("-")[0].split("_")[0]
    _APP_LANG.set(value if value in LANGS else None)


def save_chosen_language(tg_id, language, path=None):
    """Mini app Settings > Language: store the pick where the bot reads it. Returns the stored code or None."""
    value = str(language or "").strip().lower()
    if value not in LANGS:
        return None
    renter.set_renter_language(tg_id, value, path=path)
    return value


def place_label(value, lang):
    """A district/ward name as the screen language shows it: Vietnamese keeps its marks, other languages get the
    marks-free spelling, the same one the listing titles already use (LANGMIX 16/11)."""
    from db import post_lang
    return str(value) if lang == "vi" or not value else post_lang.fold_place_name(value)


def display_language(row_language, fallback="en"):
    """Language a renter screen shows: the renter's mini-app choice, else the request's own, else fallback."""
    forced = _APP_LANG.get()
    if forced:
        return forced
    return row_language if row_language in LANGS else (fallback if fallback in LANGS else "en")
STEPS = ("budget", "bedrooms", "area")
BUDGET_OPTIONS = (5, 8, 10, 15, 20, 30)
BEDROOM_OPTIONS = client_rules.BEDROOM_OPTIONS
AREA_KEYS = {
    "haichau": "Hải Châu", "thanhkhe": "Thanh Khê", "sontra": "Sơn Trà",
    "nguhanhson": "Ngũ Hành Sơn", "lienchieu": "Liên Chiểu", "camle": "Cẩm Lệ",
}


def move_in_choice(choice, now):
    """Translate a button choice to a Vietnam-calendar date."""
    if choice == "unsure":
        return None
    if choice not in ("this", "next", "later"):
        raise ValueError("unknown move-in choice")
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    today = dt.datetime.fromtimestamp(stamp, ZoneInfo("Asia/Ho_Chi_Minh")).date()
    if choice == "this":
        return today.isoformat()
    offset = 1 if choice == "next" else 2
    month_index = today.year * 12 + today.month - 1 + offset
    return dt.date(month_index // 12, month_index % 12 + 1, 1).isoformat()


def ptype_due(parsed):
    """EMBERSTEPS 15/12 (Khanh): the home-type question is asked once per draft, right after the budget, unless the first
    text already named a type (or the draft comes from a kho home)."""
    data = parsed or {}
    return not (data.get(PTYPE_ASKED_KEY) or data.get("property_type") or data.get("property_types")
                or data.get(KHO_HOME_KEY) or data.get("kho_mhand"))      # a home was already picked: no type question


def sponsored_due(parsed, tg_id):
    """EMBERSTEPS 15/12 (Khanh): the sponsored-homes question is asked only while the admin switch is on and this renter
    has never chosen (no renter_consent row of doc sponsored); once per draft."""
    from db import sponsor_offers
    data = parsed or {}
    if tg_id is None or data.get(SPONSORED_ASKED_KEY) or data.get(KHO_HOME_KEY):
        return False
    return bool(sponsor_offers.enabled()) and not sponsor_offers.has_chosen(tg_id)


def next_draft_step(parsed, original_text="", tg_id=None, channel="ember"):
    """Choose the next question. RENTERCOPY 07/12 (Khanh): the move-in date is asked in the typed road too, unless the
    text already gave it; "not sure" stores None, so it is asked once. ``original_text`` is kept for the callers.
    EMBERSTEPS 15/12: two Ember-only steps, ``ptype`` (after the budget) and ``sponsored`` (after ``free``); any other
    ``channel`` (the secretary) never gets them, and ``missing_steps`` (the secretary's list) does not hold them."""
    ember = channel == "ember"
    missing = missing_steps(parsed)
    if missing and missing[0] == "budget":
        return "budget"
    if ember and ptype_due(parsed):
        return "ptype"
    if missing:
        return missing[0]
    if (parsed or {}).get(KHO_HOME_KEY):
        return "kho_when"
    if "move_in" not in (parsed or {}):
        return "move_in"
    # RBOTFREE 14/12 (Khanh): one last question "anything else?" before the card, asked once per draft
    if not (parsed or {}).get(FREE_ASKED_KEY) and not (parsed or {}).get("free_text"):
        return "free"
    if ember and sponsored_due(parsed, tg_id):
        return "sponsored"
    return "confirm"


def preferred_language(renter_telegram_id=None, *, draft=None, request=None,
                       fallback="en", path=None):
    """Choose renter language for both Telegram and web presentation layers."""
    forced = _APP_LANG.get()
    if forced:
        return forced
    return stored_language(renter_telegram_id, draft=draft, request=request, fallback=fallback, path=path)


def known_language(renter_telegram_id, path=None):
    """The bot language when the renter has a request that says one, else None (the app then follows Telegram)."""
    latest = renter.get_latest_request(renter_telegram_id, path=path) if renter_telegram_id is not None else None
    language = latest.get("language") if latest else None
    return language if language in LANGS else None


def stored_language(renter_telegram_id=None, *, draft=None, request=None, fallback="en", path=None):
    """The language the BOT speaks to this renter: draft, request, newest request, then fallback. UXFIX 21/11: the app
    asks for it (me.server_lang) so, until the renter picks one in Settings, app and bot use this same language."""
    for source in (draft, request):
        language = dict(source).get("language") if source else None
        if language in LANGS:
            return language
    if renter_telegram_id is not None:
        latest = renter.get_latest_request(renter_telegram_id, path=path)
        if latest and latest.get("language") in LANGS:
            return latest["language"]
    return fallback if fallback in LANGS else "en"


def clean_contact(channel, value, username=None):
    """Return the canonical contact for one supported renter channel."""
    channel = str(channel or "").strip().lower()
    value = str(value or "").strip()
    if channel == "telegram":
        if value:
            return value if re.fullmatch(r"@[A-Za-z0-9_]{1,32}", value) else None
        account = str(username or "").strip().lstrip("@")
        return "@" + account if re.fullmatch(r"[A-Za-z0-9_]{1,32}", account) else None
    if channel not in ("phone", "zalo", "whatsapp"):
        return None
    if value.count("+") > 1 or ("+" in value and not value.lstrip().startswith("+")):
        return None
    phones = normalize_phone(value)
    if len(phones) == 1:
        return phones[0]
    compact = re.sub(r"\s+", "", value)
    return compact if re.fullmatch(r"\+[0-9]{8,15}", compact) else None


def language_from_code(code):
    value = str(code or "").lower()
    if value.startswith("en"):
        return "en"
    if value in ("vi", "ru", "ko"):
        return value
    if value in ("zh", "zh-hans", "zh-hant"):
        return "zh"
    return None


# LANGFIX (Khanh 17/11): English is recognised by common English words in text with no Vietnamese marks.
# Words that Vietnamese without marks also spells (can, my, to, in, room...) are not in these lists on purpose.
_LATIN_ONLY = re.compile(r"[ -~\s]+")  # printable ASCII: letters, digits and every ASCII punctuation mark
_EN_STRONG = frozenset((
    "i", "im", "we", "hello", "hi", "hey", "need", "needs", "want", "wanted", "looking", "searching", "apartment",
    "apartments", "bedroom", "bedrooms", "bathroom", "rent", "renting", "rental", "near", "nearby", "under", "below",
    "please", "thanks", "thank", "furnished", "available", "million", "monthly", "moving", "you", "for", "with"))
_EN_WEAK = frozenset(("the", "and", "is", "are", "have", "has", "from", "any", "some", "there", "this", "that",
                      "budget", "month", "week", "beach", "price", "flat", "around", "move"))
# Vietnamese typed without marks: one of these means Vietnamese, whatever English words ride along.
_VI_NOACCENT = frozenset((
    "can", "ho", "phong", "ngu", "thue", "chao", "ban", "minh", "toi", "muon", "tim", "cho", "cua", "nha", "gia",
    "tien", "trieu", "duoi", "khu", "quan", "gan", "xin", "dang", "va", "la", "co", "khong", "nhieu", "mot", "hai",
    "bon", "nam", "sau", "bay", "tam", "chin", "muoi", "tang", "hem", "duong", "phuong", "thang", "nguoi", "den",
    "voi", "tai", "trong", "ngoai", "dep", "moi", "day", "du", "noi", "may", "lanh", "giuong", "bep", "rieng",
    "chung", "cc", "dt", "pn", "wc", "tr", "m2", "lien", "he", "zalo"))


def _strip_symbols(value):
    """LANGFIX 14/12: curly quotes, dashes, bullets, emoji and other symbols become spaces; a non-ASCII LETTER stays
    (so it still fails the Latin-only test)."""
    return "".join(c if (ord(c) < 128 or c.isalpha()) else " " for c in value)


def looks_english(value):
    """Latin letters without marks that read as English rather than Vietnamese typed without marks."""
    value = _strip_symbols(str(value or ""))
    if not _LATIN_ONLY.fullmatch(value):
        return False
    words = re.findall(r"[a-z0-9]+", value.lower().replace("'", ""))
    strong = sum(1 for w in words if w in _EN_STRONG)
    weak = sum(1 for w in words if w in _EN_WEAK)
    # LANGFIX 14/12: 'can', 'may', 'ho', 'hai', 'ngu' also spell English words and place names (Ngu Hanh Son, Hai Chau):
    # Vietnamese without marks wins only when it has at least as many of its words as the English words around it.
    if sum(1 for w in words if w in _VI_NOACCENT) >= max(1, strong + weak):
        return False
    return strong >= 2 or (strong >= 1 and weak >= 1) or (strong == 1 and len(words) <= 3)


_UNSUPPORTED_SCRIPTS = (
    ("Japanese", re.compile(r"[\u3040-\u30ff\u31f0-\u31ff]")),
    ("Thai", re.compile(r"[\u0e00-\u0e7f]")),
    ("Arabic", re.compile(r"[\u0600-\u06ff]")),
    ("Hebrew", re.compile(r"[\u0590-\u05ff]")),
    ("Hindi", re.compile(r"[\u0900-\u097f]")),
)


def unsupported_language_name(text):
    """LANGFIX (Khanh 17/11): the language of a text written in none of en/vi/ko/zh/ru, or None. Han characters
    stay Chinese; the bot says the language is not supported yet and continues in English."""
    value = str(text or "")
    for name, pattern in _UNSUPPORTED_SCRIPTS:
        if pattern.search(value):
            return name
    return None


def unsupported_language_notice(text):
    name = unsupported_language_name(text)
    return f"Sorry, {name} isn't supported yet. I'll continue in English." if name else None


def detect_language(text):
    value = str(text or "")
    if re.search(r"[\uac00-\ud7af\u1100-\u11ff]", value):
        return "ko"
    if unsupported_language_name(value):
        return "en"  # LANGFIX: a language none of the five covers (kana = Japanese...): English is the fallback
    if re.search(r"[\u4e00-\u9fff]", value):
        return "zh"
    if re.search(r"[\u0400-\u04ff]", value):
        return "ru"
    if re.search(r"[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]", value):
        return "vi"
    if looks_english(value):
        return "en"
    return None


def redact_phones(text):
    return demand_ai.mask_contacts(text)


def read_request(text, now):
    # 03/12: same current-month clamp as the AI path (read_demand_ex), so both paths agree on move_in.
    return {"parsed": demand_ai._clamp_month_move_in(demand_ai._fallback(text, now), now),
            "clean_text": redact_phones(text)}


def read_anything(parsed):
    data = parsed or {}
    return (data.get("max_price") is not None
            or data.get("bedrooms") is not None
            or bool(data.get("accepted_bedrooms"))
            or bool(data.get("district")) or bool(data.get("areas")))


def future_booked_viewings(tg_id, request_id, now, path=None):
    """Return future confirmed viewings owned by one renter request."""
    stamp = _ts(now)
    with closing(renter.connect(path)) as conn:
        rows = conn.execute(
            "SELECT i.slot_at,b.display_name,b.name FROM renter_contact_intents i "
            "JOIN renter_requests r ON r.id=i.request_id "
            "JOIN brokers b ON b.user_id=i.broker_id "
            "WHERE i.request_id=? AND r.renter_telegram_id=? AND i.status='booked' AND i.slot_at>? "
            "ORDER BY i.slot_at,i.broker_id", (request_id, tg_id, stamp)).fetchall()
    return [{"slot_at": row["slot_at"],
             "broker_name": row["display_name"] or row["name"] or ""} for row in rows]


def missing_steps(parsed):
    data = parsed or {}
    missing = []
    if data.get("max_price") is None:
        missing.append("budget")
    if data.get("bedrooms") is None and not data.get("accepted_bedrooms"):
        missing.append("bedrooms")
    if not data.get("district") and not data.get("areas") and not data.get("near"):   # RENTMAP 08/12: a pin is an area
        missing.append("area")
    return missing


def _bedroom_scalar(choices):
    def number(value):
        return (0 if value == "studio"
                else int(value[:-1]) if isinstance(value, str) and value.endswith("+") else int(value))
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
        if value not in client_rules.BEDROOM_VALID:
            raise ValueError("bad_answer")
        choices = client_rules.toggle_bedroom_choice(result.get("accepted_bedrooms") or [], value)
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
    if step == "ptype":
        # EMBERSTEPS 15/12: several home types; one type keeps the old single field, several live in property_types
        if value == "any":
            result.pop("property_type", None)
            result.pop("property_types", None)
            result[PTYPE_ASKED_KEY] = True
            return result
        chosen = list(result.get("property_types") or ([result["property_type"]] if result.get("property_type") else []))
        if value == "done":
            if not chosen:
                raise ValueError("bad_answer")
            result[PTYPE_ASKED_KEY] = True
            return result
        if value not in PTYPES:
            raise ValueError("bad_answer")
        chosen = [item for item in chosen if item != value] if value in chosen else chosen + [value]
        set_property_types(result, chosen)
        return result
    raise ValueError("bad_answer")


def request_types(view):
    """The home types of an edit view / draft fields as a list: several, one, or [] = any type."""
    listed = [kind for kind in (view or {}).get("property_types") or () if kind in PTYPES]
    if len(listed) > 1:
        return listed
    single = (view or {}).get("property_type")
    return [single] if single else listed


def with_types(view):
    """PTYPE2 15/12: the page view always carries ``property_types`` (a list; [] = any), next to the single field."""
    return dict(view, property_types=request_types(view))


def apply_type_patch(fields, patch):
    """After ``fields.update(patch)``: a list sent from the app wins and is stored the bot's way (set_property_types);
    a single ``property_type`` alone replaces any list."""
    if "property_types" in patch:
        set_property_types(fields, patch["property_types"])
    elif "property_type" in patch:
        fields.pop("property_types", None)       # EMBERSTEPS 15/12: a single type sent from the app replaces the list


def set_property_types(fields, chosen):
    """Store the picked home types: one type = the old single ``property_type``; several = ``property_types`` and no
    single value (db.matching reads the list from requirements_raw); none = no filter."""
    ordered = [item for item in PTYPES if item in chosen]
    fields.pop("property_type", None)
    fields.pop("property_types", None)
    if len(ordered) == 1:
        fields["property_type"] = ordered[0]
    elif ordered:
        fields["property_types"] = ordered
    return fields


def answer_typed(parsed, step, text):
    value = str(text or "").strip()
    if step == "budget" and re.fullmatch(r"[1-9]\d{6,8}|[1-9]\d{0,2}(?:[.,]\d{3}){2,3}", value):
        full = int(re.sub(r"[.,]", "", value))      # RUIFIX14 round 0c: a full VND amount is that budget
        return apply_answer(parsed, step, full / 1_000_000) if 1_000_000 <= full <= 200_000_000 else None
    if step == "budget" and re.fullmatch(r"\d{1,3}(?:[,.]\d+)?", value):
        number = float(value.replace(",", "."))
        return apply_answer(parsed, step, number) if 1 <= number <= 200 else None
    if step == "bedrooms" and re.fullmatch(r"\d{1,2}", value):
        number = int(value)
        if not 0 <= number <= 10:
            return None
        choice = client_rules.bedroom_choice_from_count(number)
        result = dict(parsed or {})
        result["accepted_bedrooms"] = [choice]
        result["bedrooms"] = _bedroom_scalar([choice])
        return result
    return None


def _ts(now):
    return now.timestamp() if hasattr(now, "timestamp") else float(now)


def weekly_limit_reached(tg_id, now):
    """True when a new request would be refused for the weekly cap (ignores the open request itself)."""
    if gate.is_unlimited(tg_id):
        return False
    return renter.count_recent_requests(tg_id, _ts(now)) >= settings.get("RENTER_REQUESTS_PER_WEEK")


def start_gate(tg_id, now):
    if gate.is_unlimited(tg_id):
        return "ok"
    if renter.get_active_request(tg_id):
        return "already_open"
    if renter.count_recent_requests(tg_id, _ts(now)) >= settings.get("RENTER_REQUESTS_PER_WEEK"):
        return "limit_7d"
    return "ok"


def limit_7d_until(tg_id, now):
    """RENTERCOPY 07/12 (C1): the day (dd/mm, Vietnam time) a new request fits the weekly cap again: the request that
    has to leave the 7-day window (db.renter.count_recent_requests) plus 7 days."""
    stamp = _ts(now)
    cap = int(settings.get("RENTER_REQUESTS_PER_WEEK"))
    with closing(renter.connect()) as conn:
        rows = [row[0] for row in conn.execute(
            "SELECT created_at FROM renter_requests WHERE renter_telegram_id=? AND created_at>=? ORDER BY created_at",
            (tg_id, stamp - 7 * 86400))]
    if not rows or len(rows) < cap:
        return "—"
    free_at = float(rows[len(rows) - cap]) + 7 * 86400
    return dt.datetime.fromtimestamp(free_at, ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m")


def submit_draft(tg_id, token, name, now):
    stamp = _ts(now)
    draft = renter.get_draft(tg_id, stamp)
    if not draft or draft.get("token") != token:
        return {"ok": False, "reason": "stale"}
    if missing_steps(draft["parsed_fields"]):
        return {"ok": False, "reason": "incomplete"}
    fields = dict(draft["parsed_fields"])
    kho_home = fields.get(KHO_HOME_KEY)
    fields = {key: value for key, value in fields.items() if not str(key).startswith("kho_")}
    # KHO A1: draft-only schedule/contact/attach state never reaches the request.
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
    _save_draft_sponsored(tg_id, draft, stamp)
    if kho_home:
        try:
            from renter import renter_stock
            renter_stock.pin_home(rid, kho_home)
            from db import kho_metrics
            kho_metrics.link_request(rid, kho_home, "new")      # KHOREVIEW2 L3: this request came from the kho
        except Exception:   # the request is made; a failed pin must not undo it
            pass
    renter.delete_draft(tg_id)
    return {"ok": True, "request_id": rid}


KHO_HOME_KEY = "kho_home"
# RBOTFREE 14/12: "the free question was asked" mark of a draft; a "kho_" key never reaches the request (submit_draft)
FREE_ASKED_KEY = "kho_free_asked"
# EMBERSTEPS 15/12: the "already asked" marks of the two Ember-only steps (draft-only, never reach the request)
PTYPE_ASKED_KEY = "kho_ptype_asked"
SPONSORED_ASKED_KEY = "kho_sponsored_asked"
EMBER_ONLY_STEPS = ("ptype", "sponsored")
PTYPES = ("apartment", "house", "room", "studio", "villa", "commercial")    # = core.schema.PROPERTY_TYPES (pinned by a test)
# SPONSOR2 (07/12): the draft's own value of the "sponsored homes" box. A "kho_" key never reaches the request (submit_draft).
SPONSORED_DRAFT_KEY = "kho_sponsored"


def _draft_sponsored_value(tg_id, draft):
    """The box on the draft card: the draft's own value, else the renter's current choice (13: pre-filled)."""
    from db import sponsor_offers
    own = (draft or {}).get("parsed_fields", {}).get(SPONSORED_DRAFT_KEY)
    return sponsor_offers.opted_in(tg_id) if own is None else bool(own)


def draft_sponsored_button(tg_id, lang, now=None):
    """SPONSOR2 H5: the checkbox button under every draft card; None while the admin switch is off."""
    from db import sponsor_offers
    from renter import renter_text
    if not sponsor_offers.enabled():
        return None
    draft = renter.get_draft(tg_id, _ts(now) if now is not None else None)
    on = _draft_sponsored_value(tg_id, draft)
    label = ("☑ " if on else "☐ ") + renter_text.get("sponsored_optin", lang)
    return {"text": label, "callback_data": "rb:sp:%s" % ((draft or {}).get("token") or "0")}


def answer_sponsored(tg_id, token, yes, now=None):
    """EMBERSTEPS 15/12: the answer of the ``sponsored`` question goes where the card's box writes: the draft value
    (written to renter_consent when the request is sent), plus the draft-only "asked" mark."""
    from db import sponsor_offers
    stamp = _ts(now)
    draft = renter.get_draft(tg_id, stamp)
    if not draft or draft.get("token") != token or not sponsor_offers.enabled():
        return {"ok": False, "reason": "stale"}
    fields = dict(draft["parsed_fields"], **{SPONSORED_DRAFT_KEY: bool(yes), SPONSORED_ASKED_KEY: True})
    renter.save_draft(tg_id, draft["token"], draft["step"], fields, draft.get("original_text", ""),
                      language=draft.get("language", "en"), now=stamp)
    return {"ok": True, "on": bool(yes)}


def toggle_draft_sponsored(tg_id, token, now=None):
    """Flip the box on the draft only; nothing is written to renter_consent until the request is sent."""
    from db import sponsor_offers
    stamp = _ts(now)
    draft = renter.get_draft(tg_id, stamp)
    if not draft or draft.get("token") != token or not sponsor_offers.enabled():
        return {"ok": False, "reason": "stale"}
    on = not _draft_sponsored_value(tg_id, draft)
    fields = dict(draft["parsed_fields"], **{SPONSORED_DRAFT_KEY: on})
    renter.save_draft(tg_id, draft["token"], draft["step"], fields, draft.get("original_text", ""),
                      language=draft.get("language", "en"), now=stamp)
    return {"ok": True, "on": on}


def _save_draft_sponsored(tg_id, draft, stamp):
    """Sending the request writes the box once, only when the draft carries a value that differs from the choice."""
    from db import sponsor_offers
    own = draft.get("parsed_fields", {}).get(SPONSORED_DRAFT_KEY)
    answered = bool(draft.get("parsed_fields", {}).get(SPONSORED_ASKED_KEY))   # EMBERSTEPS: a "no" is a choice too
    if own is not None and sponsor_offers.enabled():
        try:
            sponsor_offers.set_opt_in(tg_id, bool(own), "renter_bot", draft.get("language", "vi"), stamp, record=answered)
        except Exception:      # the request is made; a failed consent write must not undo it
            pass


def draft_fields_from_home(entry):
    """Draft fields read from one public /kho entry: budget (rounded up to a whole million), bedrooms, area."""
    fields = {KHO_HOME_KEY: str(entry["id"])}
    price = entry.get("price_vnd")
    if isinstance(price, (int, float)) and price > 0:
        fields = apply_answer(fields, "budget", min(200, max(1, -(-int(price) // 1_000_000))))
    beds = entry.get("bedrooms")
    if entry.get("property_type") == "studio" or beds == 0:
        value = "studio"
    elif isinstance(beds, int) and beds >= 1:
        value = client_rules.bedroom_choice_from_count(beds)
    else:
        value = None
    if value is not None:
        try:
            fields = apply_answer(fields, "bedrooms", value)
        except ValueError:
            pass
    key = next((k for k, label in AREA_KEYS.items() if label == entry.get("district")), None)
    if key:
        fields = apply_answer(fields, "area", key)
    return fields


EDIT_FIELDS = frozenset(("min_price", "max_price", "accepted_bedrooms", "areas",
                         "property_type", "property_types", "move_in", "lease_months", "furnishing", "softreq_keys", "pets",
                         "excluded_areas", "near", "free_text"))        # RFREE 09/12: free_text = "Anything else?" (max 500); RENTMAP 08/12: near = pin + radius (rounded point)
REQUIREMENT_FIELDS = EDIT_FIELDS


def _edit_text(kind, lang, **slots):
    from renter import renter_text
    return renter_text.get(kind, lang if lang in LANGS else "en", **slots)


def _locked_kind(row, reason):
    """UXFIX 21/11: status 'chosen' is also set when the renter only SENT viewing times (no agent confirmed yet:
    chosen_broker_id is empty); that lock must not claim an agent was chosen."""
    if reason == "chosen" and not (row or {}).get("chosen_broker_id"):
        return "edit_locked_sent"
    return "edit_locked_" + reason


def _edit_error(field, code, lang):
    kinds = {"required": "edit_err_required", "out_of_range": "edit_err_out_of_range",
             "price_range": "edit_err_price_range", "unknown_area": "edit_err_unknown_area",
             "overlap_area": "edit_err_overlap_area", "past_date": "edit_err_past_date",
             "bad_date": "edit_err_bad_date", "unknown_field": "edit_err_unknown_field"}
    return {"field": field, "code": code,
            "text": _edit_text(kinds.get(code, "edit_err_bad_value"), lang, field=field)}


def free_text_verdict(text, tg_id, lang, judged=None):
    """RFREE: judge the "Anything else?" text.  {"error": {...}} when it is refused (off topic / an instruction to the
    system), else the reading to store.  The refusal speaks the language of the text (vi/en), else the request's."""
    if not text:
        return {"verdict": "ok", "keys": [], "fields": {}}
    result = judged if judged is not None else free_text.judge(text, tg_id, lang=lang)
    if result["verdict"] == "ok":
        if not result.get("ai"):       # RFREE 10/12: no AI reading today (cap / failure): say so after the save
            say = lang if lang in LANGS else "en"
            return dict(result, notice=_edit_text("edit_free_noai", say))
        return result
    typed = detect_language(text)
    say = typed if typed in ("vi", "en") else (lang if lang in ("vi", "en") else "en")
    message = _edit_text("edit_free_offtopic", say)
    if result.get("valid_part"):       # a refusal of the rules with a part about the home left: tell what to do
        message += "\n" + _edit_text("edit_free_partial", say)
    return dict(result, error={"field": "free_text", "code": "offtopic", "text": message})


def edit_view(row):
    fields = (row or {}).get("parsed_fields", row or {}) or {}
    areas = []
    for item in fields.get("areas") or []:
        value = item.get("district") if isinstance(item, dict) else item
        if value and value not in areas:
            areas.append(value)
    excluded = []
    for item in fields.get("excluded_areas") or []:
        value = (item.get("ward") or item.get("district")) if isinstance(item, dict) else item
        if value and value not in excluded:
            excluded.append(value)
    view = {"min_price": fields.get("min_price", fields.get("budget_min")),
            "max_price": fields.get("max_price", fields.get("budget_max")),
            "accepted_bedrooms": fields.get("accepted_bedrooms", fields.get("bedroom_options")) or [],
            "areas": areas, "property_type": fields.get("property_type"),
            "move_in": fields.get("move_in", fields.get("move_in_date")),
            "lease_months": fields.get("lease_months"),
            "furnishing": fields.get("furnishing"),
            "softreq_keys": softreq.renter_keys(fields, (row or {}).get("original_text"), include_free=False),
            "free_text": free_text.clean(fields.get("free_text")),
            "pets": ("allowed" if fields.get("pets") == "allowed" else
                     "none" if fields.get("pets") in ("none", "not_allowed") else None),
            "excluded_areas": excluded, "near": near_geo.client_near(fields)}
    chosen = [kind for kind in fields.get("property_types") or () if kind in PTYPES]
    if len(chosen) > 1:        # EMBERSTEPS 15/12: several home types picked in the bot; the key exists only then
        view["property_types"] = chosen
    return view


def _is_building_area(item):
    return isinstance(item, dict) and bool(item.get("building") or item.get("level") == "building")


def building_exclusions(row):
    """CLIENTREAD3 (Khanh 28/11): (building names, area names edit_view shows only because of a building).

    edit_view keeps showing a building's ward (its output feeds edit_fingerprint and validate_edit, both unchanged);
    the page hides those names, shows the buildings read-only, and edit_request puts the buildings back on save."""
    fields = (row or {}).get("parsed_fields", row or {}) or {}
    items = fields.get("excluded_areas") or []
    names, own, hidden = [], set(), []
    for item in items:
        if _is_building_area(item):
            name = item.get("building") or item.get("name") or item.get("alias")
            if name and name not in names:
                names.append(name)
        else:
            own.add((item.get("ward") or item.get("district")) if isinstance(item, dict) else item)
    for item in items:
        if _is_building_area(item):
            value = item.get("ward") or item.get("district")
            if value and value not in own and value not in hidden:
                hidden.append(value)
    return names, hidden


def display_view(row):
    """edit_view for the page: no area name that only stands for an excluded building."""
    view = edit_view(row)
    _names, hidden = building_exclusions(row)
    if hidden:
        view = dict(view, excluded_areas=[x for x in view["excluded_areas"] if x not in hidden])
    return with_types(view)


def edit_fingerprint(row):
    """Short stable identity for the renter fields used to build a lead."""
    view = edit_view(row)
    source = (row or {}).get("parsed_fields", row or {}) or {}
    for field in ("lease_months", "furnishing", "softreq_keys"):
        value = source.get(field)
        view.pop(field, None)
        if value not in (None, [], ""):
            view[field] = ([key for key in softreq.KEYS if key in value]
                           if field == "softreq_keys" and isinstance(value, list) else value)
    if view.get("pets") is None:
        view["pets"] = "none"
    for field in _EDIT_LIST_FIELDS:
        if field in view:
            view[field] = sorted(view[field], key=lambda value: json.dumps(
                value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    encoded = json.dumps(view, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


_EDIT_LIST_FIELDS = frozenset(("accepted_bedrooms", "areas", "excluded_areas", "softreq_keys"))


def _edit_value_equal(field, left, right):
    """Compare edit values as the form does; list selection order is not data."""
    if field not in _EDIT_LIST_FIELDS or not isinstance(left, list) or not isinstance(right, list):
        return left == right
    remaining = list(right)
    for value in left:
        for index, candidate in enumerate(remaining):
            if value == candidate:
                remaining.pop(index)
                break
        else:
            return False
    return not remaining


def validate_edit(changes, current_fields, now):
    changes = changes if isinstance(changes, dict) else {"changes": changes}
    current = edit_view(current_fields)
    lang = (current_fields or {}).get("_language", "en")
    errors, patch = [], {}
    for key in changes:
        if key not in EDIT_FIELDS:
            errors.append(_edit_error(key, "unknown_field", lang))
    def integer(value):
        return isinstance(value, int) and not isinstance(value, bool)
    for key, value in changes.items():
        if key not in EDIT_FIELDS:
            continue
        if _edit_value_equal(key, value, current.get(key)):
            continue
        if key == "min_price":
            if value is not None and (not integer(value) or value < 0 or value > 200_000_000):
                errors.append(_edit_error(key, "out_of_range", lang))
            else:
                patch[key] = value
        elif key == "max_price":
            if not integer(value) or not 1_000_000 <= value <= 200_000_000:
                errors.append(_edit_error(key, "out_of_range", lang))
            else:
                patch[key] = value
        elif key == "accepted_bedrooms":
            if not isinstance(value, list) or not value or any(v not in client_rules.BEDROOM_VALID for v in value):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = client_rules.normalize_bedroom_choices(value)
        elif key == "areas":
            allowed = set(AREA_KEYS.values())
            if (not isinstance(value, list) or not value
                    or any(not isinstance(v, str) or v not in allowed for v in value)):
                errors.append(_edit_error(key, "unknown_area" if isinstance(value, list) else "bad_value", lang))
            else:
                patch[key] = [{"name": v, "district": v, "ward": None} for v in dict.fromkeys(value)]
        elif key == "property_type":
            if value is not None and (not isinstance(value, str) or value not in schema.PROPERTY_TYPES):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = value
        elif key == "property_types":
            # PTYPE2 15/12: the mini app sends the picked home types as a list; [] = any type. Compared as a set
            # with the types the request holds today (one single type counts as a list of one).
            if (not isinstance(value, list) or any(not isinstance(v, str) or v not in schema.PROPERTY_TYPES for v in value)):
                errors.append(_edit_error(key, "bad_value", lang))
            elif set(value) != set(request_types(current)):
                patch[key] = [kind for kind in PTYPES if kind in value]
        elif key == "move_in":
            if value is None:
                patch[key] = None
            elif not isinstance(value, str):
                errors.append(_edit_error(key, "bad_date", lang))
            else:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                    errors.append(_edit_error(key, "bad_date", lang))
                    continue
                try:
                    chosen = dt.date.fromisoformat(value)
                except ValueError:
                    errors.append(_edit_error(key, "bad_date", lang))
                    continue
                stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
                today = dt.datetime.fromtimestamp(stamp, ZoneInfo("Asia/Ho_Chi_Minh")).date()
                if chosen < today:
                    errors.append(_edit_error(key, "past_date", lang))
                elif chosen > today + dt.timedelta(days=365):
                    errors.append(_edit_error(key, "out_of_range", lang))
                else:
                    patch[key] = value
        elif key == "lease_months":
            if value is not None and (not integer(value) or not 1 <= value <= 60):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = value
        elif key == "furnishing":
            if value is not None and value not in ("full", "basic", "empty"):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = value
        elif key == "softreq_keys":
            if (not isinstance(value, list)
                    or any(not isinstance(item, str) or item not in softreq.KEYS for item in value)):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = [item for item in softreq.KEYS if item in value]
        elif key == "free_text":
            if value is not None and not isinstance(value, str):
                errors.append(_edit_error(key, "bad_value", lang))
            elif free_text.clean(value) != current.get(key):
                patch[key] = free_text.clean(value)        # RFREE: cut at 500 here, never trusted from the page
        elif key == "pets":
            if value not in ("allowed", "none", None):
                errors.append(_edit_error(key, "bad_value", lang))
            else:
                patch[key] = value
        elif key == "near":
            if value is None:
                patch[key] = None
                continue
            try:
                km = float(value["radius_m"]) / 1000
                near_geo.parse_radius_km(str(km))
                if not near_geo.valid_point(value["lat"], value["lon"]) or not near_geo.in_service_area(
                        value["lat"], value["lon"]):
                    raise ValueError("bad_value")
            except (KeyError, TypeError, ValueError):
                errors.append(_edit_error(key, "out_of_range", lang))
                continue
            patch[key] = near_geo.make_near(value["lat"], value["lon"], km)      # rounded again on the server
        elif key == "excluded_areas":
            if not isinstance(value, list):
                errors.append(_edit_error(key, "bad_value", lang))
                continue
            normalized, seen, bad = [], set(), False
            districts = set(AREA_KEYS.values())
            for name in value:
                if not isinstance(name, str):
                    bad = True
                    break
                if name in districts:
                    if name not in seen:
                        normalized.append({"district": name})
                        seen.add(name)
                    continue
                level = locations.area_levels(None, name)
                known_wards = {item.get("name") for item in locations.get_wards()}
                if not level.get("ward") or level["ward"] not in known_wards:
                    bad = True
                    break
                if level["ward"] not in seen:
                    normalized.append({"ward": level["ward"]})
                    seen.add(level["ward"])
            if bad:
                errors.append(_edit_error(key, "unknown_area", lang))
            else:
                patch[key] = normalized
    merged = dict(current)
    for key, value in patch.items():
        merged[key] = ([x["district"] for x in value] if key == "areas" else
                       [x.get("ward") or x.get("district") for x in value]
                       if key == "excluded_areas" else value)
    changed_fields = {key for key in patch
                      if not _edit_value_equal(key, current.get(key), merged.get(key))}
    if ({"min_price", "max_price"} & changed_fields
            and merged.get("min_price") is not None and merged.get("max_price") is not None
            and merged["min_price"] > merged["max_price"]):
        errors.append(_edit_error("min_price", "price_range", lang))
    if ({"areas", "excluded_areas"} & changed_fields
            and set(merged.get("areas") or []) & set(merged.get("excluded_areas") or [])):
        errors.append(_edit_error("excluded_areas", "overlap_area", lang))
    return {"ok": False, "errors": errors} if errors else {"ok": True, "fields": patch}


def _match_state(row, path=None):
    ids = row.get("match_request_ids") or []
    if not ids:
        return 0, 0, 0
    with closing(renter.connect(path)) as conn:
        mr = conn.execute("SELECT change_count,pending_sync FROM match_requests WHERE id=?", (ids[0],)).fetchone()
        proposed = conn.execute(
            "SELECT COUNT(*) FROM match_responses WHERE request_id=? AND listing_ids!='[]'", (ids[0],)).fetchone()[0]
    return ((int(mr["change_count"] or 0), int(mr["pending_sync"] or 0), proposed)
            if mr else (0, 0, proposed))


def edit_status(row, now):
    row = row or {}
    used, pending, proposed = _match_state(row)
    stamp = _ts(now)
    state = row.get("status")
    unlimited = gate.is_unlimited(row.get("renter_telegram_id"))
    edits_max = settings.get("RENTER_EDITS_MAX")
    reason = ("closed" if state == "closed" else
              "expired" if state == "expired" or row.get("expires_at", stamp + 1) <= stamp else
              "chosen" if state == "chosen" else
              "limit" if not unlimited and used >= edits_max else None)    # SIMFIX 5: pending sync no longer lifts the limit
    result = {"editable": reason is None, "reason": reason, "edits_used": used,
              "edits_left": None if unlimited else max(0, edits_max - used)}
    if unlimited:
        result["unlimited"] = True
    return result


def edit_page(row, now):
    """Return the complete, language-safe view model consumed by the mini app."""
    status = edit_status(row, now)
    stamp = _ts(now)
    days_left = max(0, int(max(0, row.get("expires_at", stamp) - stamp + 86399) // 86400))
    language = display_language(row.get("language"), "en")
    texts = {
        kind: _edit_text(kind, language, n=0, min=0,
                         left=status["edits_left"], used=status["edits_used"],
                         days=days_left, field="")
        for kind in __import__("renter.renter_text", fromlist=["x"]).EDIT_KINDS
    }
    if status.get("unlimited"):
        texts["edit_edits_left"] = texts["edit_unlimited"]
    buildings = building_exclusions(row)[0]
    if buildings:
        texts["edit_excluded_buildings"] = _edit_text("edit_excluded_buildings", language,
                                                      buildings=", ".join(buildings))
    if status["reason"] == "chosen" and _locked_kind(row, "chosen") == "edit_locked_sent":
        texts["edit_locked_chosen"] = texts["edit_locked_sent"]
    wards = [item.get("name") for item in locations.get_wards() if item.get("name")]
    return {
        "lang": language,
        "request": {"id": row["id"], "language": language, "status": row.get("status"),
                    "days_left": days_left, "fields": display_view(row), **status,
                    "excluded_buildings": building_exclusions(row)[0]},
        "options": {"accepted_bedrooms": list(BEDROOM_OPTIONS), "bedrooms_more": list(client_rules.BEDROOM_MORE_OPTIONS),
                     "areas": list(AREA_KEYS.values()),
                     "excluded_areas": list(dict.fromkeys(list(AREA_KEYS.values()) + wards)),
                     "property_types": list(PTYPES),
                     "lease_months": [3, 6, 12],
                     "furnishing": ["full", "basic", "empty"],
                     "softreq_keys": list(softreq.KEYS)},
        "texts": texts,
    }


def read_pin(tg_id, lat, lon, radius_km, now, lang="vi"):
    """RENTMAP 08/12: a pinned point + radius from the app. Returns {"ok", "near", "sentence", "areas"} or
    {"ok": False, "reason"}. The point is rounded here (~110 m); `areas` are the districts from the geometry (PINGEO
    09/12, no AI). `tg_id`/`now` are kept for the callers; a typed free-text need still goes through the AI reader."""
    try:
        km = near_geo.parse_radius_km(str(radius_km))
        if km is None or not near_geo.valid_point(lat, lon):
            raise ValueError("bad_value")
    except (TypeError, ValueError):
        return {"ok": False, "reason": "out_of_range"}
    if not near_geo.in_service_area(lat, lon):
        return {"ok": False, "reason": "outside"}
    pin = near_geo.make_near(lat, lon, km)
    # PINGEO 09/12: the districts come from the geometry (wards whose centre is within radius + 1 km, else the nearest
    # ward; Khanh) - no AI call. The sentence still names the wards inside the plain radius.
    info = near_geo.describe_point(float(pin["lat"]), float(pin["lon"]), float(pin["radius_m"]))
    districts = near_geo.pin_districts(float(pin["lat"]), float(pin["lon"]), float(pin["radius_m"]))
    sentence = near_geo.describe(pin, lang if lang in ("vi", "en") else "en", info=info)
    named = []
    for name in districts:
        if name in AREA_KEYS.values() and name not in named:
            named.append(name)
    return {"ok": True, "near": pin, "sentence": sentence, "areas": named}


def owned_request(tg_id, request_id):
    row = renter.get_request(request_id)
    return row if row and row.get("renter_telegram_id") == tg_id else None


def _criteria_from_client(row):
    criteria = matching.client_criteria(row or {})
    criteria["pets"] = (row or {}).get("pets")
    criteria["status"] = (row or {}).get("status")
    return criteria


def _criteria_from_fields(request_id, fields):
    view = edit_view(fields)
    areas = fields.get("areas") or []
    first = areas[0] if areas else {}
    choices = view["accepted_bedrooms"] or (
        [] if fields.get("bedrooms") is None else [fields.get("bedrooms")])
    client = {
        "id": renter.VIRTUAL_CLIENT_PREFIX + request_id,
        "broker_id": renter.PLATFORM_BROKER_ID,
        "budget_min": view["min_price"],
        "budget_max": view["max_price"],
        "budget_approx": bool(fields.get("budget_approx")),
        "bedrooms": _bedroom_scalar(choices),
        "district": first.get("district") if isinstance(first, dict) else first,
        "ward": first.get("ward") if isinstance(first, dict) else None,
        "property_type": view["property_type"],
        "accepted_bedrooms": choices,
        "accepted_areas": [item.get("district") if isinstance(item, dict) else item
                           for item in areas],
        "excluded_areas": fields.get("excluded_areas") or [],
        "pets": "allowed" if view["pets"] == "allowed" else None,
        "status": "new",
        # RUIFIX7 B3: the soft wants, move-in day and stay take part in re-ranking after an edit.
        "move_in_date": view.get("move_in"),
        "lease_months": fields.get("lease_months"),
        "want_amenities": list(fields.get("want_amenities") or []),
        "want_views": list(fields.get("want_views") or []),
        "want_lease_type": fields.get("want_lease_type") or None,
        "needs_foreigner_ok": bool(fields.get("needs_foreigner_ok")),
        "needs_ev": bool(fields.get("needs_ev")),
        # RENTMAP 08/12: the pin travels in requirements_raw like the stored virtual client (matching reads it there).
        "requirements_raw": json.dumps({key: view[key] for key in ("near", "property_types") if view.get(key)}) or None,
    }
    if client["requirements_raw"] == "{}":
        client["requirements_raw"] = None
    # REQFIELDS: the listing-field wants read from the request take part in the preview too.
    client.update({key: fields.get(key) for key in request_fields.REQUEST_KEYS})
    return _criteria_from_client(client)


def _summary_from_criteria(criteria):
    bedrooms = criteria.get("accepted_bedrooms") or (
        [] if criteria.get("bedrooms") is None else [criteria.get("bedrooms")])
    bedroom_text = client_rules.bedroom_choices_label(bedrooms) if bedrooms else ""
    areas = criteria.get("accepted_areas") or []
    area_text = ", ".join(str(value) for value in areas)
    if area_text and criteria.get("ward"):
        ward_text = client_rules.client_area_label({"ward": criteria["ward"]})
        if ward_text:
            area_text += " · " + ward_text
    if not area_text:
        area_text = client_rules.client_area_label(criteria)
    parts = [value for value in (bedroom_text, area_text) if value]
    excluded = []
    for area in criteria.get("excluded_areas") or []:
        value = (area.get("ward") or area.get("district")) if isinstance(area, dict) else area
        if value:
            excluded.append(str(value))
    if excluded:
        parts.append("trừ " + ", ".join(excluded))
    if criteria.get("budget_min") is not None and criteria.get("budget_max") is not None:
        parts.append(f"{int(criteria['budget_min']) // 1_000_000}tr-"
                     f"{int(criteria['budget_max']) // 1_000_000}tr")
    elif criteria.get("budget_max") is not None:
        parts.append(("khoảng " if criteria.get("budget_approx") else "dưới ") + f"{int(criteria['budget_max']) // 1_000_000}tr")
    if criteria.get("property_type"):
        from db.send_message import property_type_label
        parts.append(property_type_label(criteria["property_type"]))
    elif criteria.get("requirements_raw"):
        from db import matching
        from db.send_message import property_type_label
        kinds = matching.wanted_property_types(criteria)
        if len(kinds) > 1:
            parts.append("/".join(property_type_label(kind) for kind in kinds))
    return " · ".join(parts)


def edit_summary(row):
    """Build the lead summary from the renter row, never its match mirror."""
    source = (row or {}).get("parsed_fields", row or {}) or {}
    return _summary_from_criteria(_criteria_from_fields((row or {}).get("id", ""), source))


def edit_request(tg_id, request_id, changes, now):
    row = renter.get_request(request_id)
    if not row or row.get("renter_telegram_id") != tg_id:
        return {"ok": False, "reason": "not_found", "text": ""}
    lang = display_language(row.get("language"), "en")
    status = edit_status(row, now)
    if status["reason"] in ("closed", "expired", "chosen"):
        return {"ok": False, "reason": "not_editable", "why": status["reason"],
                "text": _edit_text(_locked_kind(row, status["reason"]), lang)}
    building_names, building_wards = building_exclusions(row)
    if building_wards and isinstance(changes, dict) and isinstance(changes.get("excluded_areas"), list):
        # the page hid these names; send them back so an untouched field compares equal (CLIENTREAD3)
        sent = changes["excluded_areas"]
        changes = dict(changes, excluded_areas=sent + [w for w in building_wards if w not in sent])
    checked = validate_edit(changes, dict(row, _language=lang), now)
    if not checked["ok"]:
        return {"ok": False, "reason": "invalid", "errors": checked["errors"],
                "text": _edit_text("edit_invalid", lang)}
    current_view, final_view = edit_view(row), edit_view(row)
    for key, value in checked["fields"].items():
        final_view[key] = ([x["district"] for x in value] if key == "areas" else
                           [x.get("ward") or x.get("district") for x in value]
                           if key == "excluded_areas" else value)
    changed = sorted(k for k in changes
                     if not _edit_value_equal(k, current_view.get(k), final_view.get(k)))
    if not changed:
        return {"ok": True, "changed": [], "edits_used": status["edits_used"],
                "edits_left": status["edits_left"], "fields": display_view(row),
                "text": _edit_text("edit_no_change", lang)}
    requirement_changed = bool(set(changed) & REQUIREMENT_FIELDS)
    if requirement_changed and status["reason"] == "limit":
        return {"ok": False, "reason": "limit_reached",
                "text": _edit_text("edit_limit_reached", lang)}
    verdict = None
    if "free_text" in checked["fields"]:        # RFREE: judged once per save that changes the text (after the 3-edit check)
        verdict = free_text_verdict(checked["fields"]["free_text"], tg_id, lang)
        if verdict.get("error"):
            return {"ok": False, "reason": "invalid", "errors": [verdict["error"]],
                    "text": _edit_text("edit_invalid", lang)}
    fields = dict(row["parsed_fields"])
    aliases = []
    if "min_price" in changed:
        aliases += ["budget_min"]
    if "max_price" in changed:
        aliases += ["budget_max", "budget_approx"]
    if "accepted_bedrooms" in changed:
        aliases += ["bedroom_options"]
    for alias in aliases:
        fields.pop(alias, None)
    fields.update(checked["fields"])
    apply_type_patch(fields, checked["fields"])
    free_notice = (verdict or {}).get("notice")
    if verdict is not None:
        free_text.apply(fields, checked["fields"]["free_text"], verdict, chips_set=set(checked["fields"]))
    if "excluded_areas" in checked["fields"] and building_names:
        # CLIENTREAD3: buildings are read-only here; keep them, never as their whole ward
        kept = [x for x in (row.get("parsed_fields") or {}).get("excluded_areas") or [] if _is_building_area(x)]
        fields["excluded_areas"] = [x for x in checked["fields"]["excluded_areas"]
                                    if (x.get("ward") or x.get("district")) not in building_wards] + kept
    if "accepted_bedrooms" in checked["fields"]:
        fields["bedrooms"] = _bedroom_scalar(checked["fields"]["accepted_bedrooms"])
    if "areas" in checked["fields"]:
        fields["district"] = checked["fields"]["areas"][0]["district"]
        fields["ward"] = checked["fields"]["areas"][0].get("ward")
    stamp = _ts(now)
    ids = row.get("match_request_ids") or []
    criteria = _criteria_from_fields(request_id, fields)
    summary = _summary_from_criteria(criteria) if requirement_changed else None
    lead_plan = []
    if ids:
        from db import match, renter_scan
        request_for_leads = match.get_match_request(ids[0])
        if request_for_leads and summary is not None:
            request_for_leads = dict(request_for_leads, requirements_summary=summary,
                                     requirements_snapshot=None)
        lead_plan = renter_scan.refresh_leads(
            ids[0], now=stamp, request=request_for_leads, criteria=criteria,
            renter_request=dict(row, parsed_fields=fields), plan_only=True)
    with closing(renter.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        fresh_raw = conn.execute("SELECT * FROM renter_requests WHERE id=?", (request_id,)).fetchone()
        if not fresh_raw:
            conn.rollback()
            return {"ok": False, "reason": "not_found", "text": ""}
        fresh = dict(fresh_raw)
        fresh["parsed_fields"] = json.loads(fresh.get("parsed_fields") or "{}")
        fresh["match_request_ids"] = json.loads(fresh.get("match_request_ids") or "[]")
        if (fresh.get("renter_telegram_id") != tg_id
                or fresh.get("status") != row.get("status")
                or fresh["parsed_fields"] != row.get("parsed_fields")):
            conn.rollback()
            return edit_request(tg_id, request_id, changes, now)
        conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?",
                     (json.dumps(fields, ensure_ascii=False, sort_keys=True), request_id))
        client_id = renter.sync_virtual_client(conn, request_id, fields, now=stamp)
        if ids:
            if requirement_changed:
                column = {"min_price": "budget_min", "max_price": "budget_max",
                          "areas": "accepted_areas", "move_in": "move_in_date", "near": "requirements_raw",
                          "furnishing": "requirements_raw", "softreq_keys": "requirements_raw",
                          "free_text": "requirements_raw"}
                marked = match.mark_requirement_changed(
                    client_id, {column.get(k, k) for k in changed}, renter_batch=True,
                    now=stamp, conn=conn)
                if "free_text" in changed and not marked:
                    # RFREE: a text-only save still uses one of the three edits (no criteria changed: no broker re-sync)
                    conn.execute("UPDATE match_requests SET change_count = COALESCE(change_count, 0) + 1 WHERE id=?",
                                 (ids[0],))
                conn.execute(
                    "UPDATE match_requests SET requirements_snapshot=NULL, requirements_summary=? WHERE id=?",
                    (summary, ids[0]))
            renter_scan.refresh_leads(ids[0], now=stamp, conn=conn, planned=lead_plan)
        conn.commit()
    softreq.forget_renter(request_id)
    saved = renter.get_request(request_id)
    final_status = edit_status(saved, now)
    return {"ok": True, "changed": changed, "edits_used": final_status["edits_used"],
            "edits_left": final_status["edits_left"], "fields": display_view(saved),
            "text": _edit_text("edit_saved", lang), "free_text_notice": free_notice or ""}


def request_more(tg_id, request_id, now):
    """Open the next five-broker round when the owner's current round is full.

    OFFERBAL (Khanh 07/12, section 9): the tap also runs the other two steps of the automatic rule at once (one
    reminder to the agents told who did not answer, one invitation to the close agents, db.lead_more) and restarts
    the 2-hour clock of that rule (renter_notice_log more:tap)."""
    from db import lead_more, lead_priority
    stamp = _ts(now)
    eligible = lead_priority.can_request_more(tg_id, request_id, stamp)
    if not eligible.get("ok"):
        return {"ok": False, "reason": eligible.get("reason", "not_allowed")}
    match_request_id = eligible["match_request_id"]
    row = renter.get_request(request_id)
    plan = lead_more.plan_more(match_request_id, row or {}, stamp) if row else None
    with closing(renter.connect()) as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute(
            "SELECT * FROM lead_rounds WHERE match_request_id=? ORDER BY round DESC LIMIT 1",
            (match_request_id,)).fetchone()
        current_round = int(current["round"] if current else 1)
        held = conn.execute(
            "SELECT COUNT(*) FROM match_responses WHERE request_id=?",
            (match_request_id,)).fetchone()[0]
        if (not gate.is_unlimited(tg_id)
                and held < lead_priority.brokers_per_round() * current_round):
            conn.rollback()
            return {"ok": False, "reason": "not_full"}
        next_round = current_round + 1
        done = (lead_more.apply_more(conn, dict(plan, full=True, next_round=next_round), match_request_id, stamp,
                                     force_round=True)
                if plan and plan["round"] == current_round else {"round": None})
        if done.get("round") is None:
            conn.execute(
                "INSERT OR IGNORE INTO lead_rounds(match_request_id,round,opened_at) VALUES (?,?,?)",
                (match_request_id, next_round, stamp))
        lead_more.log(conn, request_id, lead_more.TAP_KIND, repr(stamp), stamp)
        conn.commit()
    state = lead_priority.round_state(match_request_id, stamp)
    return {"ok": True, "round": next_round, "cap": state["cap"]}


def invite_near(tg_id, request_id, now):
    """Invite the next close-match broker batch through the shared data rule."""
    from db import near_match
    return near_match.invite(tg_id, request_id, _ts(now))


def set_near_lock_label(chat_id, message_id, label):
    """Persist the count-bearing type-G label before the lock UI redraws it."""
    with closing(renter.connect()) as conn:
        conn.execute("UPDATE choice_locks SET chosen_label=? WHERE bot='renter' AND chat_id=? AND message_id=?",
                     (label, chat_id, message_id))
        conn.commit()


def close_request_for(tg_id, rid, now):
    row = renter.get_request(rid)
    if not row:
        return "not_found"
    if row["renter_telegram_id"] != tg_id:
        return "not_yours"
    if row["status"] in ("closed", "expired"):
        return "already_closed"
    stamp = _ts(now)
    from db.core import connect
    with closing(connect()) as conn:
        visits = conn.execute("SELECT broker_id,viewing_id,slot_at FROM renter_contact_intents"
                              " WHERE request_id=? AND status='booked' AND viewing_id IS NOT NULL AND slot_at>?",
                              (rid, stamp)).fetchall()
    from listings import write_core
    from db import renter_ended
    renter_ended.tell_closed_proposals(rid, row["name"], stamp)     # SMALLFIX 2: proposal-only brokers
    # (before the loop: cancelling a visit takes the broker out of 'booked', and he gets his own message)
    for visit in visits:
        write_core.close_viewing(visit["broker_id"], visit["viewing_id"], "cancelled", origin="renter",
                                 reopen=False)
    # PRODFIX 19/11 viec 8 (K7): each broker whose visit this close cancels gets ONE message "the renter closed".
    renter_ended.tell_closed_visits(rid, row["name"], visits, stamp)
    renter.close_request(rid, now=stamp)
    from db import renter_owner
    renter_owner.sync_closed(stamp)
    return "closed"


CLOSE_REASONS = ("found", "gone")


def record_close_reason(tg_id, rid, reason, now):
    """RENTERCLOSE: one optional tap after the close ("found a home" / "not needed"). Kept in renter_notice_log
    (kind close_reason), no new status or column. Only the owner, only on an ended request, first answer wins."""
    row = renter.get_request(rid)
    if not row or row["renter_telegram_id"] != tg_id:
        return "not_found"
    if reason not in CLOSE_REASONS:
        return "bad_reason"
    if row["status"] not in ("closed", "expired"):
        return "not_closed"
    from db.core import connect
    with closing(connect()) as conn:
        if conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind='close_reason'", (rid,)).fetchone():
            return "already"
        conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                     (rid, "close_reason", reason, _ts(now)))
        conn.commit()
    return "recorded"
