"""SECEMBER 14/12 (Khanh): the secretary asks the customer by itself, with the questions of the renter bot's intake.

When a customer writes to a broker whose secretary is on (Premium, test list) and whose "tự hỏi khách" setting is on,
and the broker has not answered after ``wait_minutes``, the secretary asks the customer -- only a NEW customer or one
silent for >= 30 days (Khanh 14/12 (2): inside the broker's hours the bot asks at once, without the wait):
- first message already a rental ask (secretary_intent.is_rental, or the renter reader finds >= 1 field): ask only
  what is missing (budget, bedrooms, area -> renter_rules.missing_steps; move-in; "anything else?");
- otherwise one question "looking to rent?" with Có / Không; Không or no tap = silence, nothing kept.
The end is a review card for the customer (Đúng rồi / Sửa).  Đúng rồi (or Xong in the edit menu) -> the broker gets
the usual secretary card; the customer silent for ``wait_minutes`` -> the broker gets the card marked
"khách chưa xác nhận".

Only the ASKING part of the renter bot is used: never submit_draft / create_request, no renter_requests row, no renter
table.  The draft lives here, keyed by (connection_id, chat_id), never by the customer's Telegram id (a customer who
also uses the renter bot keeps his own draft there).

The broker writing in the chat at any step stops the flow (db.secretary.receive_message).  Every message goes out
only inside Telegram's 24 h window, silently in the quiet hours.  Logic only: no telegram import; views are plain
dicts {"text", "buttons": [[(label, callback_data)]]} the handler layer (broker_clients.feat_secretary_auto) draws.
"""
import json
import logging
import re
import unicodedata
import uuid

from . import secretary, vntime

log = logging.getLogger(__name__)

FEATURE = "secretary"                 # db.gate.FEATURE_TIER: the whole secretary is Premium (Khanh 14/12)
NEW_CUSTOMER_DAYS = 30
TIER_NOTICE_SECONDS = 7 * 86400       # a Free broker still connected hears "Premium" at most once a week
CB = "sxa"                            # callback prefix (not used anywhere else, see tests)
SCOPES = ("greet", "ask", "match")
GREET_MAX = 300                       # Khanh 15/12: the broker's own greeting, at most 300 characters
# Khanh 14/12 «Chọn cả hai»: auto-ask is ON by default for a Premium / trial broker.  The default is applied when the
# settings are READ (no row = default); a broker's own row (on or off) is never overwritten.
# Khanh 15/12: greeting ON by default (a default line when the broker wrote none), auto-send of matches OFF.
DEFAULTS = {"enabled": True, "wait_minutes": 5, "hours": None, "notify_silent": "each", "greet_text": "",
            "scope": {"greet": True, "ask": True, "match": False}}
WAIT_MIN, WAIT_MAX = 1, 120

# AI ceilings of the secretary (in code, the shape of the market AI reader: a day and a month in USD) plus a count
# per broker per day.  Over any of them the "anything else?" answer is kept with the rule reading only.
AI_MODULE = "sec_free_text"
AI_PER_BROKER_DAILY = 50
AI_DAILY_USD = 1.0
AI_MONTHLY_USD = 15.0
# AIGATE 15/12: the AI that reads a customer's FIRST message ("is this a rental ask?") books as sec_intent.  Its own
# count per broker per day (it does NOT use up the 50 above), but the same pool of USD (both modules together).
INTENT_MODULE = "sec_intent"
INTENT_PER_BROKER_DAILY = 200
POOL_MODULES = (AI_MODULE, INTENT_MODULE)

# PTYPE2 15/12 (Khanh): "Loại nhà" (ptype) right after the budget, like Ember; the sponsored question is NEVER the secretary's
FIELDS = ("budget", "ptype", "bedrooms", "area", "move_in", "free")
ACTIVE = ("intent", "asking", "review", "menu", "editing")

# ------------------------------------------------------------------ text for the CUSTOMER (the broker's own voice)
# Questions reused verbatim from db.secretary.CLIENT_TEXT (approved): ask_intro, ask_budget, ask_bedrooms, ask_area,
# ask_move_in.  Buttons reused from renter.renter_text: btn_done, btn_studio, btn_mi_*, btn_free_skip; en "anything
# else?" = renter_text ask_free + edit_free_hint.  ru/zh/ko: the renter bot's own line when it has one, else English.
# KHANH DUYET 14/12 -- every line of AUTO_TEXT is new.
AUTO_TEXT = {
    "intent_q": {"vi": "Chào {pronoun}, {pronoun} đang tìm thuê nhà phải không ạ?",
                 "en": "Hi{name}! Are you looking for a place to rent?"},
    # Khanh 15/12: the greeting goes first, in the SAME message as the first question; the question then drops its own
    # "Chào" / "Hi".  KHANH DUYET 15/12
    "greet": {"vi": "Chào {pronoun}, em là {tên MG}, cảm ơn {pronoun} đã nhắn em ạ.",
              "en": "Hi{name}! Thanks for your message."},
    "intent_q_g": {"vi": "{Pronoun} đang tìm thuê nhà phải không ạ?", "en": "Are you looking for a place to rent?"},
    "ask_intro_g": {"vi": "Để tìm căn phù hợp với nhu cầu của {pronoun}, {pronoun} cho em xin thêm vài thông tin nhé:",
                    "en": "To find the right place for you, could you tell me a bit more:"},
    "btn_yes": {"vi": "Có", "en": "Yes"},
    "btn_no": {"vi": "Không", "en": "No"},
    "hint_one": {"vi": "({Pronoun} bấm chọn hoặc gõ trả lời đều được ạ.)",
                 "en": "(Tap an option or just type your answer.)"},
    "hint_many": {"vi": "({Pronoun} chọn một hoặc nhiều rồi bấm Xong, hoặc gõ trả lời ạ.)",
                  "en": "(Pick one or more, then tap Done, or just type your answer.)"},
    "ask_free": {"vi": "{Pronoun} còn yêu cầu gì khác không ạ? Ví dụ: có ban công, cho nuôi thú cưng, phòng nhiều nắng.",
                 "en": None},          # en: renter_text ask_free + edit_free_hint
    "review": {"vi": "Em ghi lại nhu cầu của {pronoun} như sau:\n{lines}\n{Pronoun} xem giúp em đúng chưa ạ?",
               "en": "Here's what I noted:\n{lines}\nIs that right?"},
    "menu": {"vi": "{Pronoun} muốn sửa mục nào ạ?", "en": "Which part would you like to change?"},
    "btn_ok": {"vi": "Đúng rồi", "en": "That's right"},
    "btn_edit": {"vi": "Sửa", "en": "Edit"},
    "thanks": {"vi": "Em cảm ơn {pronoun}, em sẽ gửi {pronoun} các căn phù hợp sớm nhất ạ.",
               "en": "Thank you! I'll send you matching places shortly."},
    "label_budget": {"vi": "Ngân sách", "en": "Budget"},
    "label_bedrooms": {"vi": "Phòng ngủ", "en": "Bedrooms"},
    "label_area": {"vi": "Khu vực", "en": "Area"},
    "label_move_in": {"vi": "Ngày vào ở", "en": "Move-in"},
    "label_free": {"vi": "Yêu cầu khác", "en": "Other requests"},
    "value_none": {"vi": "Không có", "en": "None"},
}
# The BROKER's toast when he taps a button meant for the customer.  KHANH DUYET 14/12
T_NOT_FOR_BROKER = {"vi": "Nút này để khách trả lời, {pn} không cần bấm ạ.",
                    "en": "This button is for your customer to answer; nothing was changed."}
_EMBER_QUESTION = {"budget": "ask_budget", "ptype": "ask_ptype", "bedrooms": "ask_bedrooms", "move_in": "ask_move_in", "free": "ask_free"}


def _now():
    return vntime.to_ts(vntime.now())


# ------------------------------------------------------------------ language
_UNACCENTED_VI_ANY = re.compile(r"(?<![a-z])(tim|thue|nha|can ho|phong ngu|pn|trieu|tr|gia|khu|ngan sach|dang)(?![a-z])")


def _fold(text):
    folded = unicodedata.normalize("NFD", str(text or "").lower()).replace("đ", "d")
    return "".join(c for c in folded if unicodedata.category(c) != "Mn")


def detect_lang(text, language_code=None):
    """Khanh 14/12: renter_rules.detect_language (vi/en/ru/zh/ko) -> Vietnamese typed without accents (the words of
    db.secretary._UNACCENTED_VI, also glued to a number: '3pn', '10tr') -> the customer's Telegram language_code -> vi."""
    from renter import renter_rules
    lang = renter_rules.detect_language(text)
    if lang:
        return lang
    if _UNACCENTED_VI_ANY.search(_fold(text)):
        return "vi"
    return renter_rules.language_from_code(language_code) or "vi"


def _say(lang):
    return "vi" if lang == "vi" else "en"


def _pronoun():
    return secretary._client_pronoun()


def _fill(text, lang, name=""):
    first = (name or "").split(" ")[0]
    text = text.replace("{name}", (", " + first) if first and lang != "vi" else "")
    return text.replace("{pronoun}", _pronoun()).replace("{Pronoun}", _pronoun().capitalize())


def auto_text(key, lang, name=""):
    say = _say(lang)
    value = AUTO_TEXT[key][say]
    return _fill(value, say, name)


def _broker_name(broker_id, path=None):
    from . import brokers
    try:
        return (brokers.broker_display_name(brokers.get_broker(broker_id, path=path)) or "").strip()
    except Exception:
        return ""


def greet_text(broker_id, lang, customer_name="", path=None):
    """The greeting line: the broker's own text, or the default; {tên MG} = the broker's display name (Khanh 15/12)."""
    say = _say(lang)
    custom = get_settings(broker_id, path)["greet_text"]
    text = custom or AUTO_TEXT["greet"][say]
    name = _broker_name(broker_id, path)
    if not name:
        text = text.replace(", em là {tên MG}", "")
    return _fill(text.replace("{tên MG}", name), say, customer_name)


def _ember(key, lang):
    from renter import renter_text
    value = renter_text.get(key, lang if lang in ("vi", "en", "ru", "zh", "ko") else "en")
    return None if ("TrueNest" in value or "Ember" in value) else value


def _secretary_line(key, lang):
    """An approved secretary customer line (vi/en), without its list dash."""
    return _fill(secretary.CLIENT_TEXT[key][_say(lang)], _say(lang)).lstrip("- ").strip()


def question_text(step, lang):
    """The question of one step in the customer's language."""
    if lang in ("ru", "zh", "ko") and step in _EMBER_QUESTION:
        own = _ember(_EMBER_QUESTION[step], lang)
        if own:
            return own
    if step == "ptype":      # the renter bot's approved question verbatim (KHANH DUYET 15/12); [[You]] = the broker's pronoun
        from renter import renter_text
        raw = (renter_text._EMBERSTEPS["vi"]["ask_ptype"] if lang == "vi"      # renter _TEXT["vi"] already says "bạn"; the placeholder stays here
               else _ember("ask_ptype", lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"))
        return raw.replace("[[You]]", _pronoun().capitalize()).replace("[[you]]", _pronoun())
    if step == "free":
        if _say(lang) == "vi":
            return auto_text("ask_free", "vi")
        return _ember("ask_free", "en") + "\n" + _ember("edit_free_hint", "en")
    return _secretary_line("ask_" + step, lang)


def _button_label(key, lang):
    return _ember(key, lang) or _ember(key, "en")


# ------------------------------------------------------------------ tables
def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS business_auto_settings ("
                 " broker_id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0,"
                 " wait_minutes INTEGER NOT NULL DEFAULT 5, hours_json TEXT NOT NULL DEFAULT 'null',"
                 " scope_json TEXT NOT NULL DEFAULT '{}', updated_at REAL NOT NULL)")
    if "notify_silent" not in {r[1] for r in conn.execute("PRAGMA table_info(business_auto_settings)").fetchall()}:
        conn.execute("ALTER TABLE business_auto_settings ADD COLUMN notify_silent TEXT")   # SECNOTIFY 15/12; NULL = default
    if "greet_text" not in {r[1] for r in conn.execute("PRAGMA table_info(business_auto_settings)").fetchall()}:
        conn.execute("ALTER TABLE business_auto_settings ADD COLUMN greet_text TEXT")    # SECEMBER 15/12; NULL = default
    from . import secretary_aigate, secretary_notice
    secretary_notice.ensure(conn)
    secretary_aigate.ensure(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS business_auto_flows ("
                 " flow_id TEXT PRIMARY KEY, connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,"
                 " broker_id INTEGER NOT NULL, customer_name TEXT NOT NULL DEFAULT '', lang TEXT NOT NULL DEFAULT 'vi',"
                 " state TEXT NOT NULL, step TEXT, parsed_json TEXT NOT NULL DEFAULT '{}', clear INTEGER NOT NULL DEFAULT 0,"
                 " due_at REAL NOT NULL, last_customer_at REAL NOT NULL, touched_at REAL NOT NULL,"
                 " message_id INTEGER, created_at REAL NOT NULL, UNIQUE(connection_id, chat_id))")
    # Only ids and a time (never text): "is this a new customer, or one silent for 30 days?"
    conn.execute("CREATE TABLE IF NOT EXISTS business_auto_seen ("
                 " connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL, last_at REAL NOT NULL,"
                 " PRIMARY KEY(connection_id, chat_id))")
    conn.execute("CREATE TABLE IF NOT EXISTS business_tier_notice (broker_id INTEGER PRIMARY KEY, sent_at REAL NOT NULL)")


_rows = secretary._rows
_run = secretary._run


# ------------------------------------------------------------------ the broker's settings
def get_settings(broker_id, path=None):
    rows = _rows("SELECT * FROM business_auto_settings WHERE broker_id=?", (broker_id,), path)
    out = json.loads(json.dumps(DEFAULTS))
    if rows:
        row = rows[0]
        out["enabled"] = bool(row["enabled"])
        out["wait_minutes"] = int(row["wait_minutes"])
        out["hours"] = json.loads(row["hours_json"] or "null")
        out["greet_text"] = row.get("greet_text") or ""
        if row.get("notify_silent"):
            out["notify_silent"] = row["notify_silent"]
        scope = json.loads(row["scope_json"] or "{}")
        out["scope"] = {key: bool(scope.get(key, DEFAULTS["scope"][key])) for key in SCOPES}
    return out


def _minute(value):
    match = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(value or ""))
    if not match:
        raise ValueError("bad_hours")
    return int(match.group(1)) * 60 + int(match.group(2))


def set_settings(broker_id, changes, path=None):
    """Write the broker's choices.  -> the new settings; ValueError(code) for a bad value or a locked scope."""
    current = get_settings(broker_id, path)
    changes = changes or {}
    if not isinstance(changes, dict):
        raise ValueError("bad_body")
    if "enabled" in changes:
        if not isinstance(changes["enabled"], bool):
            raise ValueError("bad_enabled")
        current["enabled"] = changes["enabled"]
    if "wait_minutes" in changes:
        value = changes["wait_minutes"]
        if isinstance(value, bool) or not isinstance(value, int) or not WAIT_MIN <= value <= WAIT_MAX:
            raise ValueError("bad_wait")
        current["wait_minutes"] = value
    if "hours" in changes:
        hours = changes["hours"]
        if hours is not None:
            if not isinstance(hours, dict):
                raise ValueError("bad_hours")
            start, end = _minute(hours.get("start")), _minute(hours.get("end"))
            hours = None if start == end else {"start": hours["start"], "end": hours["end"]}
        current["hours"] = hours
    if "notify_silent" in changes:
        from . import secretary_notice
        if changes["notify_silent"] not in secretary_notice.MODES:
            raise ValueError("bad_notify")
        current["notify_silent"] = changes["notify_silent"]
    if "greet_text" in changes:
        raw = changes["greet_text"]
        if raw is None:
            raw = ""
        if not isinstance(raw, str):
            raise ValueError("bad_greet")
        cleaned = re.sub(r"<[^>]*>", "", raw).replace("\r", "").strip()      # no HTML in what the customer reads
        if len(cleaned) > GREET_MAX:
            raise ValueError("bad_greet")
        current["greet_text"] = cleaned
    if "scope" in changes:
        scope = changes["scope"]
        if not isinstance(scope, dict) or any(k not in SCOPES or not isinstance(v, bool) for k, v in scope.items()):
            raise ValueError("bad_scope")
        current["scope"].update(scope)
    _run("INSERT INTO business_auto_settings (broker_id, enabled, wait_minutes, hours_json, scope_json, updated_at,"
         " notify_silent, greet_text) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(broker_id) DO UPDATE SET enabled=excluded.enabled,"
         " wait_minutes=excluded.wait_minutes, hours_json=excluded.hours_json, scope_json=excluded.scope_json,"
         " updated_at=excluded.updated_at, notify_silent=excluded.notify_silent,"
         " greet_text=excluded.greet_text",
         (broker_id, 1 if current["enabled"] else 0, current["wait_minutes"], json.dumps(current["hours"]),
          json.dumps(current["scope"]), _now(), current["notify_silent"], current["greet_text"] or None), path)
    return get_settings(broker_id, path)


def settings_view(broker_id, path=None):
    """What the mini app's Settings > Secretary screen needs (the screen itself waits for an approved 390px mock)."""
    out = get_settings(broker_id, path)
    premium = is_premium(broker_id, path)
    out.update({"premium": premium, "tier_locked": not premium, "greet_max": GREET_MAX,
                "greet_default": {"vi": AUTO_TEXT["greet"]["vi"], "en": AUTO_TEXT["greet"]["en"]},
                "wait_min": WAIT_MIN, "wait_max": WAIT_MAX, "notify_modes": ["each", "digest", "errors", "off"], "new_customer_days": NEW_CUSTOMER_DAYS,
                "test_account": secretary._is_allowed(broker_id)})
    return out


# Khanh 15/12 (lượt 6): after «Đã bật chế độ thư ký ✅» (+ the Off button) the broker gets up to three more SEPARATE messages,
# one idea each: scope, catalogue, availability.  KHANH DUYET 15/12
ACTIVATION_SCOPE = {
    "vi": "Thư ký chỉ trả lời khách hỏi thuê nhà. Tin không liên quan (chuyện riêng, mua bán, dịch vụ khác...) {ban} tự trả lời nhé.",
    "en": "The secretary only answers customers asking to rent a home. Please reply to anything unrelated (personal chat, "
          "sales, other services...) yourself."}
ACTIVATION_CATALOGUE = {
    "vi": "Thư ký dựa vào danh mục cho thuê của {Ban} để gửi căn cho khách, nên {ban} giữ thông tin các căn chính xác và "
          "đầy đủ giúp em nhé (giá, số phòng, khu vực, ảnh, còn trống hay đã thuê).",
    "en": "The secretary uses your rental catalogue to send customers listings, so please keep every listing accurate and "
          "complete (price, bedrooms, area, photos, available or rented)."}
ACTIVATION_MISSING = {"vi": "Hiện có {n} căn đang thiếu thông tin.", "en": "{n} listings are missing information right now."}
ACTIVATION_FRESH = {
    "vi": "Thư ký chỉ tự gửi những căn {ban} đã xác nhận còn trống trong 7 ngày gần nhất; căn lâu chưa xác nhận sẽ không được "
          "gửi tự động. {Ban} xác nhận nhiều căn cùng lúc ở mục «Căn sắp hết ưu tiên» nhé.",
    "en": "The secretary only auto-sends listings you confirmed as available in the last 7 days; listings not confirmed for "
          "longer are not sent automatically. You can confirm many listings at once under «Listings losing priority»."}
ACTIVATION_BUTTONS = {"catalogue": {"vi": "Mở Quản lý căn", "en": "Open Listings"},
                      "fresh": {"vi": "Xác nhận căn còn trống", "en": "Confirm available listings"}}


def availability_message_wanted(broker_id, path=None):
    """The availability message goes out ONLY when share_mode=ask AND scope match is on AND the fresh UI is on."""
    from . import availability, fresh_ui
    return bool(get_settings(broker_id, path)["scope"]["match"] and availability.share_mode(broker_id, path) == "ask"
                and fresh_ui.enabled(path))


def activation_messages(broker_id, path=None):
    """The messages that follow «Đã bật chế độ thư ký ✅»: [{"text", "button", "path"}] in order (scope, catalogue, and
    availability only when share_mode=ask AND scope match is on AND the fresh UI is on)."""
    from core.broker_lang import broker_lang
    from . import brokers, today
    lang = "en" if broker_lang(broker_id) == "en" else "vi"
    pn = brokers.broker_pronoun(broker_id, path=path)

    def fill(text):
        return text.replace("{Ban}", pn.capitalize()).replace("{ban}", pn)
    out = [{"text": fill(ACTIVATION_SCOPE[lang]), "button": None, "path": None}]
    catalogue = fill(ACTIVATION_CATALOGUE[lang])
    n = len(today.incomplete_listings_for(broker_id))
    if n > 0:
        catalogue += " " + ACTIVATION_MISSING[lang].format(n=n)
    out.append({"text": catalogue, "button": ACTIVATION_BUTTONS["catalogue"][lang], "path": "/listings", "n": n})
    if availability_message_wanted(broker_id, path):
        out.append({"text": fill(ACTIVATION_FRESH[lang]), "button": ACTIVATION_BUTTONS["fresh"][lang],
                    "path": "/listings/fresh"})
    return out


def is_premium(broker_id, path=None):
    from . import gate
    return gate.requires_tier(broker_id, FEATURE)


def ask_at(settings, now):
    """Khanh 14/12 (2): INSIDE the broker's hours the customer is asked at once (next sweep); outside them, or with no
    hours set, the bot waits ``wait_minutes`` for the broker first."""
    return now if _in_hours(settings["hours"], now) else now + settings["wait_minutes"] * 60


def _in_hours(hours, now):
    """True only inside a set window (no window = never "inside")."""
    if not hours:
        return False
    local = vntime.from_ts(now)
    minute = local.hour * 60 + local.minute
    start, end = _minute(hours["start"]), _minute(hours["end"])
    return (start <= minute < end) if start < end else (minute >= start or minute < end)


def claim_tier_notice(broker_id, now=None, force=False, path=None):
    """True when the Free broker should hear the Premium notice now (on connecting, then at most once in 7 days)."""
    now = _now() if now is None else now
    rows = _rows("SELECT sent_at FROM business_tier_notice WHERE broker_id=?", (broker_id,), path)
    if rows and not force and now - rows[0]["sent_at"] < TIER_NOTICE_SECONDS:
        return False
    _run("INSERT INTO business_tier_notice (broker_id, sent_at) VALUES (?,?) ON CONFLICT(broker_id) DO UPDATE SET"
         " sent_at=excluded.sent_at", (broker_id, now), path)
    return True


# ------------------------------------------------------------------ seen / flows
def touch_seen(connection_id, chat_id, now, path=None):
    """-> the previous time anyone wrote in this chat (None: never seen), and remember ``now``."""
    rows = _rows("SELECT last_at FROM business_auto_seen WHERE connection_id=? AND chat_id=?",
                 (connection_id, chat_id), path)
    _run("INSERT INTO business_auto_seen (connection_id, chat_id, last_at) VALUES (?,?,?) ON CONFLICT(connection_id,"
         " chat_id) DO UPDATE SET last_at=excluded.last_at", (connection_id, chat_id, now), path)
    return rows[0]["last_at"] if rows else None


def _load(row):
    if not row:
        return None
    flow = dict(row)
    flow["parsed"] = json.loads(flow.pop("parsed_json") or "{}")
    return flow


def get_flow(flow_id, path=None):
    rows = _rows("SELECT * FROM business_auto_flows WHERE flow_id=?", (flow_id,), path)
    return _load(rows[0]) if rows else None


def flow_for_chat(connection_id, chat_id, path=None):
    rows = _rows("SELECT * FROM business_auto_flows WHERE connection_id=? AND chat_id=?", (connection_id, chat_id), path)
    return _load(rows[0]) if rows else None


def _save(flow, path=None, **changes):
    flow.update(changes)
    _run("UPDATE business_auto_flows SET state=?, step=?, parsed_json=?, clear=?, lang=?, touched_at=?,"
         " last_customer_at=?, message_id=? WHERE flow_id=?",
         (flow["state"], flow.get("step"), json.dumps(flow["parsed"], ensure_ascii=False), int(bool(flow["clear"])),
          flow["lang"], flow["touched_at"], flow["last_customer_at"], flow.get("message_id"), flow["flow_id"]), path)
    return flow


def drop_flow(connection_id, chat_id, path=None):
    return _run("DELETE FROM business_auto_flows WHERE connection_id=? AND chat_id=?", (connection_id, chat_id), path)


def set_flow_message(flow_id, message_id, path=None):
    _run("UPDATE business_auto_flows SET message_id=? WHERE flow_id=?", (message_id, flow_id), path)


def read_text(text, now):
    """The renter bot's reader (rules only: demand_ai._fallback, no AI call) in the renter draft's shape."""
    from renter import renter_rules
    parsed = renter_rules.read_request(text, now if hasattr(now, "timestamp") else vntime.from_ts(now))["parsed"]
    parsed = dict(parsed or {})
    options = parsed.pop("bedroom_options", None)
    if options and not parsed.get("accepted_bedrooms"):
        from . import client_rules
        parsed["accepted_bedrooms"] = client_rules.normalize_bedroom_choices(
            [client_rules.bedroom_choice_from_count(v) if isinstance(v, int) else v for v in options])
    return parsed


_MERGE_GROUPS = (("max_price", "min_price", "budget_approx", "period_price"),
                 ("property_type", "property_types"),
                 ("bedrooms", "accepted_bedrooms"),
                 ("areas", "district", "ward"))


def merge(parsed, new):
    """Fields of a new reading replace the same fields of the draft (a customer correcting himself); others stay."""
    out = dict(parsed or {})
    for group in _MERGE_GROUPS:
        if any(new.get(k) not in (None, [], "") for k in group):
            for key in group:
                out.pop(key, None)
                if new.get(key) not in (None, [], ""):
                    out[key] = new[key]
    if new.get("move_in"):
        out["move_in"] = new["move_in"]
    for key, value in new.items():
        if key not in out and value not in (None, [], ""):
            out[key] = value
    return out


DIRECT_FIELDS = 2      # Khanh 14/12: ask straight away only when the first message gives >= 2 of the four fields


def known_fields(parsed):
    """Which of budget / bedrooms / area / move-in a reading gave."""
    p = parsed or {}
    out = []
    if p.get("max_price") is not None or p.get("min_price") is not None:
        out.append("budget")
    if p.get("bedrooms") is not None or p.get("accepted_bedrooms"):
        out.append("bedrooms")
    if p.get("district") or p.get("areas") or p.get("near"):
        out.append("area")
    if p.get("move_in"):
        out.append("move_in")
    return out


def asks_directly(text, parsed):
    """Skip "looking to rent?" only for >= 2 fields («2pn Sơn Trà», «10tr 2pn»); a rental-looking line with one field
    or none («tháng này em chuyển 5tr rồi nha») gets Có / Không first."""
    return len(known_fields(parsed)) >= DIRECT_FIELDS


def drop_flow_and_texts(connection_id, chat_id, path=None):
    """«Không», no tap, or the flow abandoned before any answer: the flow AND the customer's waiting texts of this chat
    go (the text the first message left in business_inbox when it read as a need)."""
    drop_flow(connection_id, chat_id, path)
    _run("DELETE FROM business_inbox WHERE connection_id=? AND chat_id=?", (connection_id, chat_id), path)


def reads_rental(text, parsed):
    from renter import renter_rules
    from . import secretary_intent
    return bool(secretary_intent.is_rental(text) or renter_rules.read_anything(parsed))


def start_pending(row, info, text, now, path=None, rental_confirmed=False):
    """The customer's first message (new, or silent >= 30 days) to a broker with auto-ask on: the flow waits
    ``wait_minutes`` for the broker.  Only the READ fields are kept, never the text.
    AIGATE 15/12: ``rental_confirmed`` (the AI said "a rental ask") skips the "looking to rent?" question."""
    parsed = read_text(text, now)
    settings = get_settings(row["broker_id"], path)
    flow_id = uuid.uuid4().hex[:10]
    _run("INSERT OR IGNORE INTO business_auto_flows (flow_id, connection_id, chat_id, broker_id, customer_name, lang,"
         " state, parsed_json, clear, due_at, last_customer_at, touched_at, created_at)"
         " VALUES (?,?,?,?,?,?,'pending',?,?,?,?,?,?)",
         (flow_id, row["connection_id"], info["chat_id"], row["broker_id"], (info.get("name") or "")[:80],
          detect_lang(text, info.get("language_code")), json.dumps(parsed, ensure_ascii=False),
          int(rental_confirmed or asks_directly(text, parsed)), ask_at(settings, now), now, now, now), path)
    return flow_id


def eligible(row, previous_seen, now, path=None):
    """Premium + auto-ask on (scope ask) + inside the broker's hours + a new customer or one silent 30 days."""
    settings = get_settings(row["broker_id"], path)
    if not (settings["enabled"] and settings["scope"]["ask"]):
        return False
    if previous_seen is not None and now - previous_seen < NEW_CUSTOMER_DAYS * 86400:
        return False
    return is_premium(row["broker_id"], path)


def pending_message(flow, text, now, path=None):
    """Another customer message while the flow waits for the broker: its fields join the draft."""
    new = read_text(text, now)
    parsed = merge(flow["parsed"], new)
    _save(flow, path, parsed=parsed, clear=flow["clear"] or asks_directly(text, parsed), last_customer_at=now)


# ------------------------------------------------------------------ steps
def next_step(parsed):
    """Budget, then the home type (unless the first text gave one), then bedrooms / area, move-in, anything else.
    NEVER ``sponsored`` (the renter bot's own step)."""
    from renter import renter_rules
    skipped = set(parsed.get("sec_skipped") or ())
    missing = [step for step in renter_rules.missing_steps(parsed) if step not in skipped]
    if missing and missing[0] == "budget":
        return "budget"
    if "ptype" not in skipped and renter_rules.ptype_due(parsed):
        return "ptype"
    if missing:
        return missing[0]
    if "move_in" not in parsed:
        return "move_in"
    if not parsed.get("free_asked") and not parsed.get("free_text"):
        return "free"
    return "review"


def _cb(flow, *parts):
    return ":".join((CB, flow["flow_id"]) + tuple(str(p) for p in parts))


def _area_buttons(flow, path=None):
    """District buttons only for a Da Nang broker (the renter bot's list); elsewhere the customer types the area."""
    from renter import renter_rules
    from .core import broker_default_city, connect
    from contextlib import closing
    with closing(connect(path)) as conn:
        city = broker_default_city(conn, flow["broker_id"])
    if city not in ("danang", "Đà Nẵng", "da-nang", "da_nang"):
        return []
    picked = {a.get("district") for a in flow["parsed"].get("areas") or () if isinstance(a, dict)}
    return [[(("✓ " if label in picked else "") + label, _cb(flow, "a", key))]
            for key, label in renter_rules.AREA_KEYS.items()]


def step_view(flow, step, path=None):
    from renter import renter_rules, renter_text
    from . import client_rules
    lang = flow["lang"]
    body = question_text(step, lang)
    rows = []
    if step == "budget":
        options = list(renter_rules.BUDGET_OPTIONS)
        rows = [[(renter_text.money(n, lang if lang in ("vi", "en", "ru", "zh", "ko") else "en", short=True),
                  _cb(flow, "b", n)) for n in options[i:i + 3]] for i in range(0, len(options), 3)]
        body += "\n" + auto_text("hint_one", lang)
    elif step == "bedrooms":
        picked = set(client_rules.normalize_bedroom_choices(flow["parsed"].get("accepted_bedrooms") or []))
        mark = lambda v, label: (("✓ " if v in picked else "") + label)
        rows = [[(mark("studio", _button_label("btn_studio", lang)), _cb(flow, "d", "studio")),
                 (mark(1, "1"), _cb(flow, "d", 1)), (mark(2, "2"), _cb(flow, "d", 2))],
                [(mark(3, "3"), _cb(flow, "d", 3)), (mark("4+", "4+"), _cb(flow, "d", "4+")),
                 (_button_label("btn_done", lang), _cb(flow, "dd"))]]
        body += "\n" + auto_text("hint_many", lang)
    elif step == "area":
        rows = _area_buttons(flow, path)
        rows.append([(_button_label("btn_done", lang), _cb(flow, "ad"))])
        body += "\n" + auto_text("hint_many" if len(rows) > 1 else "hint_one", lang)
    elif step == "ptype":
        picked = set(renter_rules.request_types(flow["parsed"]))
        buttons = [(("✓ " if kind in picked else "") + _button_label("edit_property_" + kind, lang), _cb(flow, "t", kind))
                   for kind in renter_rules.PTYPES]
        rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
        rows.append([(_button_label("btn_ptype_any", lang), _cb(flow, "t", "any")),
                     (_button_label("btn_done", lang), _cb(flow, "td"))])
        body += "\n" + auto_text("hint_many", lang)
    elif step == "move_in":
        choices = ("this", "next", "later", "unsure")
        rows = [[(_button_label("btn_mi_" + c, lang), _cb(flow, "m", c)) for c in choices[:2]],
                [(_button_label("btn_mi_" + c, lang), _cb(flow, "m", c)) for c in choices[2:]]]
        body += "\n" + auto_text("hint_one", lang)
    elif step == "free":
        rows = [[(_button_label("btn_free_skip", lang), _cb(flow, "fs"))]]
    return {"text": body, "buttons": rows}


def _value_lines(flow):
    from renter import renter_rules, renter_text
    lang = flow["lang"]
    say = _say(lang)
    p = flow["parsed"]
    price = p.get("max_price")
    budget = renter_text.money(price / 1_000_000, say) if isinstance(price, (int, float)) else "—"
    beds = ", ".join(_button_label("btn_studio", lang) if v in (0, "studio") else str(v)
                     for v in (p.get("accepted_bedrooms") or ([p["bedrooms"]] if p.get("bedrooms") is not None else [])))
    names = [a.get("district") for a in p.get("areas") or () if isinstance(a, dict) and a.get("district")]
    if not names and p.get("district"):
        names = [p["district"]]
    area = ", ".join(renter_rules.place_label(n, say) for n in names)
    if "move_in" not in p:
        move_in = "—"
    elif p.get("move_in"):
        try:
            y, m, d = str(p["move_in"])[:10].split("-")
            move_in = f"{d}/{m}/{y}"
        except ValueError:
            move_in = str(p["move_in"])
    else:
        move_in = _button_label("btn_mi_unsure", lang)
    free = p.get("free_text") or auto_text("value_none", lang)
    kinds = renter_rules.request_types(p)
    if kinds:
        ptype = ", ".join(_button_label("edit_property_" + kind, lang) for kind in kinds)
    else:
        ptype = _button_label("edit_property_any", lang) if p.get(renter_rules.PTYPE_ASKED_KEY) else "—"
    values = {"ptype": ptype, "budget": budget, "bedrooms": beds or "—", "area": area or "—", "move_in": move_in, "free": free}
    return [(field, _label(field, lang), values[field]) for field in FIELDS]


def _label(field, lang):
    if field == "ptype":       # the renter bot's own label ("Loại nhà" / "Property type"), no new text
        return _button_label("edit_field_property_type", lang)
    return auto_text("label_" + field, lang)


def review_view(flow, menu=False):
    lang = flow["lang"]
    lines = "\n".join(f"• {label}: {value}" for _f, label, value in _value_lines(flow))
    body = auto_text("review", lang).replace("{lines}", lines)
    if menu:
        rows = [[(_label(field, lang), _cb(flow, "e", field))] for field in FIELDS]
        rows.append([(_button_label("btn_done", lang), _cb(flow, "x"))])
        return {"text": body + "\n\n" + auto_text("menu", lang), "buttons": rows}
    return {"text": body, "buttons": [[(auto_text("btn_ok", lang), _cb(flow, "ok")),
                                       (auto_text("btn_edit", lang), _cb(flow, "ed"))]]}


def intent_view(flow, greeted=False):
    lang = flow["lang"]
    return {"text": auto_text("intent_q_g" if greeted else "intent_q", lang, flow["customer_name"]),
            "buttons": [[(auto_text("btn_yes", lang), _cb(flow, "y")), (auto_text("btn_no", lang), _cb(flow, "n"))]]}


def current_view(flow, path=None, intro=False, greeted=False):
    if flow["state"] == "intent":
        return intent_view(flow, greeted)
    if flow["state"] in ("review",):
        return review_view(flow)
    if flow["state"] == "menu":
        return review_view(flow, menu=True)
    view = step_view(flow, flow["step"], path)
    if intro:
        say = _say(flow["lang"])
        first = (flow["customer_name"] or "").split(" ")[0]
        head = (AUTO_TEXT["ask_intro_g"][say] if greeted else secretary.CLIENT_TEXT["ask_intro"][say]).replace(
            "{name}", (", " + first) if first and say == "en" else "")
        view["text"] = _fill(head, say) + "\n" + view["text"]
    return view


def _advance(flow, path=None):
    """After an answer: the next question, or the review card (an edit always goes back to the review card)."""
    if flow["state"] == "editing":
        return _save(flow, path, state="review", step=None)
    step = next_step(flow["parsed"])
    if step == "review":
        return _save(flow, path, state="review", step=None)
    return _save(flow, path, state="asking", step=step)


# ------------------------------------------------------------------ AI ceiling (the "anything else?" reading)
def _ai_counts(broker_id):
    """(this broker's sec_free_text calls today, the pool's USD today, the pool's USD this month); the pool is
    sec_free_text + sec_intent together."""
    from ai import ai_budget
    conn = ai_budget._db()
    try:
        ai_budget._migrate(conn)
        day = ai_budget._day()
        marks = ",".join("?" * len(POOL_MODULES))
        n = conn.execute("SELECT COUNT(*) FROM ai_calls WHERE actor_id=? AND module=? AND vn_day=?",
                         (broker_id, AI_MODULE, day)).fetchone()[0]
        day_usd = conn.execute("SELECT COALESCE(SUM(cost_usd),0) FROM ai_calls WHERE module IN (%s) AND vn_day=?" % marks,
                               POOL_MODULES + (day,)).fetchone()[0]
        month_usd = conn.execute("SELECT COALESCE(SUM(cost_usd),0) FROM ai_calls WHERE module IN (%s) AND vn_day LIKE ?"
                                 % marks, POOL_MODULES + (day[:7] + "-%",)).fetchone()[0]
        return int(n), float(day_usd or 0), float(month_usd or 0)
    finally:
        conn.close()


def _intent_count(broker_id):
    from ai import ai_budget
    conn = ai_budget._db()
    try:
        ai_budget._migrate(conn)
        return int(conn.execute("SELECT COUNT(*) FROM ai_calls WHERE actor_id=? AND module=? AND vn_day=?",
                                (broker_id, INTENT_MODULE, ai_budget._day())).fetchone()[0])
    finally:
        conn.close()


def ai_allowed(broker_id, module=AI_MODULE):
    """False once a ceiling is reached (or the ledger cannot be read): the reading falls back to the rules.
    module sec_intent has its own count per broker (200), sec_free_text its own (50); both share the USD pool."""
    try:
        n, day_usd, month_usd = _ai_counts(broker_id)
        if module == INTENT_MODULE:
            n, limit = _intent_count(broker_id), INTENT_PER_BROKER_DAILY
        else:
            limit = AI_PER_BROKER_DAILY
    except Exception:
        log.warning("secretary auto: AI ledger unreadable, rules only")
        return False
    return n < limit and day_usd < AI_DAILY_USD and month_usd < AI_MONTHLY_USD


def _ai_reader(broker_id, lang):
    def read(text):
        if not ai_allowed(broker_id):
            from . import secretary_notice
            secretary_notice.note_ai_cap(broker_id)      # SECNOTIFY: once a day per broker
            return None
        from ai import ai_budget, free_text_ai
        with ai_budget.acting_as(broker_id, "broker", lang):      # the broker's AI ledger and caps, not a renter's
            return free_text_ai.read(text, module=AI_MODULE)
    return read


def judge_free(flow, text):
    """renter_rules.free_text_verdict through the secretary's AI ceiling.  -> the text to keep, or "" when refused."""
    from renter import free_text, renter_rules
    judged = free_text.judge(text, flow["broker_id"], ai_read=_ai_reader(flow["broker_id"], flow["lang"]),
                             lang=flow["lang"])
    verdict = renter_rules.free_text_verdict(text, flow["broker_id"], flow["lang"], judged=judged)
    if verdict.get("error"):
        return "", verdict
    return free_text.clean(text), verdict


# ------------------------------------------------------------------ the customer's answers
_YES = re.compile(r"^(co|vang|da|dung|dung roi|u|uh|yes|yeah|yep|y|ok|okay|da vang|vang a|dung vay)\b")
_NO = re.compile(r"^(khong|ko|k|hong|no|nope|nah|khong a|khong phai)\b")


def on_tap(flow_id, from_id, action, value, now, path=None):
    """One button of the flow.  -> {"toast", "refused", "edit": view|None, "gone": bool}."""
    flow = get_flow(flow_id, path)
    if flow is None:
        return {"gone": True, "edit": None, "toast": None}
    if from_id != flow["chat_id"]:          # only the customer's own tap counts (the broker's is refused)
        return {"refused": True, "edit": None, "broker_id": flow["broker_id"], "toast": None}
    flow["touched_at"] = now
    parsed = dict(flow["parsed"])
    if flow["state"] == "intent":
        if action == "n":
            drop_flow_and_texts(flow["connection_id"], flow["chat_id"], path)
            _note(flow, "said_no", now, path)
            return {"edit": None, "clear_buttons": True}
        if action == "y":
            _save(flow, path, clear=1)
            _advance(flow, path)
            return {"edit": current_view(flow, path, intro=True)}
        return {"edit": None}
    if action == "ok" and flow["state"] in ("review", "menu") or action == "x" and flow["state"] == "menu":
        return finish(flow, confirmed=True, now=now, path=path)
    if action == "ed" and flow["state"] == "review":
        _save(flow, path, state="menu")
        return {"edit": review_view(flow, menu=True)}
    if action == "e" and flow["state"] == "menu" and value in FIELDS:
        _save(flow, path, state="editing", step=value)
        return {"edit": step_view(flow, value, path)}
    step = flow.get("step")
    if flow["state"] not in ("asking", "editing") or not step:
        return {"edit": None}
    from renter import renter_rules
    try:
        if action == "b" and step == "budget":
            parsed = renter_rules.apply_answer(parsed, "budget", int(value))
            parsed.pop("budget_approx", None)
        elif action == "d" and step == "bedrooms":
            choice = value if value in ("studio", "4+") else int(value)
            parsed = renter_rules.apply_answer(parsed, "bedrooms", choice)
            _save(flow, path, parsed=parsed)
            return {"edit": step_view(flow, step, path)}
        elif action == "a" and step == "area":
            parsed = renter_rules.apply_answer(parsed, "area", value)
            _save(flow, path, parsed=parsed)
            return {"edit": step_view(flow, step, path)}
        elif action in ("dd", "ad") and step == ("bedrooms" if action == "dd" else "area"):
            if step in renter_rules.missing_steps(parsed):
                parsed["sec_skipped"] = sorted(set(parsed.get("sec_skipped") or ()) | {step})
        elif action == "t" and step == "ptype":
            parsed = renter_rules.apply_answer(parsed, "ptype", value)
            if value != "any":                    # a kind toggles and the same question is drawn again
                _save(flow, path, parsed=parsed)
                return {"edit": step_view(flow, step, path)}
        elif action == "td" and step == "ptype":
            parsed = renter_rules.apply_answer(parsed, "ptype", "done")     # nothing picked: refused like the bot
        elif action == "m" and step == "move_in":
            parsed["move_in"] = renter_rules.move_in_choice(value, vntime.from_ts(now))
        elif action == "fs" and step == "free":
            parsed["free_asked"] = True
        else:
            return {"edit": None}
    except (ValueError, TypeError):
        return {"edit": None}
    _save(flow, path, parsed=parsed)
    _advance(flow, path)
    return {"edit": current_view(flow, path)}


_GROUP = {"budget": ("max_price", "min_price"), "bedrooms": ("bedrooms", "accepted_bedrooms"),
          "area": ("areas", "district", "ward"), "move_in": ("move_in",), "ptype": ("property_type", "property_types")}


def _answered(step, state, before, after):
    """The typed text answered the open question (in the edit mode: changed that field)."""
    if step in ("budget", "bedrooms", "area"):
        if flow_step_missing(step, after):
            return False
    elif step == "move_in":
        if not after.get("move_in"):
            return False
    elif step == "ptype":
        if not (after.get("property_type") or after.get("property_types")):
            return False
    else:
        return False
    return state == "asking" or any(before.get(k) != after.get(k) for k in _GROUP[step])


def flow_step_missing(step, parsed):
    from renter import renter_rules
    return step in renter_rules.missing_steps(parsed)


def on_text(flow, text, now, path=None):
    """The customer typed instead of tapping.  -> {"send": view|None} (a new message: the old one is above his text)."""
    from renter import renter_rules
    flow["touched_at"] = now
    flow["last_customer_at"] = now
    state, step = flow["state"], flow.get("step")
    if state == "intent":
        folded = _fold(text).strip()
        new = read_text(text, now)
        if _NO.match(folded) and not renter_rules.read_anything(new):
            drop_flow_and_texts(flow["connection_id"], flow["chat_id"], path)
            _note(flow, "said_no", now, path)
            return {"send": None}
        if _YES.match(folded) or reads_rental(text, new):
            _save(flow, path, parsed=merge(flow["parsed"], new), clear=1)
            _advance(flow, path)
            return {"send": current_view(flow, path, intro=True)}
        _save(flow, path)
        return {"send": None}
    parsed = dict(flow["parsed"])
    if state in ("asking", "editing") and step == "free":
        kept, _verdict = judge_free(flow, text)
        parsed["free_asked"] = True
        if kept:
            parsed["free_text"] = kept
        _save(flow, path, parsed=parsed)
        _advance(flow, path)
        return {"send": current_view(flow, path)}
    typed = renter_rules.answer_typed(parsed, step, text) if step in ("budget", "bedrooms") else None
    after = typed if typed is not None else merge(parsed, read_text(text, now))
    if step == "budget" and typed is not None:
        after.pop("budget_approx", None)
    if step == "move_in" and not after.get("move_in"):
        # a bare date ("20/12", "2026-12-20") answers the move-in question: read it as the reader's move-in phrase
        dated = read_text("dọn vào " + text, now).get("move_in")
        if dated:
            after["move_in"] = dated
    _save(flow, path, parsed=after)
    if state in ("review", "menu"):
        _save(flow, path, state="review")
        return {"send": review_view(flow)}
    if _answered(step, state, parsed, after):
        _advance(flow, path)
    return {"send": current_view(flow, path)}


# ------------------------------------------------------------------ end of the flow
def finish(flow, *, confirmed, now, path=None):
    """Đúng rồi / Xong (confirmed) or the customer silent (not confirmed): the broker's usual card is built from the
    draft (only the broker's own listings, the card's buttons as today); the flow row is removed."""
    card = secretary.card_from_flow(flow, confirmed=confirmed, now=now, path=path)
    drop_flow(flow["connection_id"], flow["chat_id"], path)
    if confirmed:
        out = {"edit": {"text": review_view(flow)["text"] + "\n\n" + auto_text("thanks", flow["lang"]), "buttons": []}}
        send = auto_match(card, now, path)      # Khanh 15/12: only a customer who tapped «Đúng rồi» / «Xong»
        if send:
            out["auto_match"] = send
        return out
    return {"edit": None}


def auto_match(card, now, path=None):
    """Khanh 15/12 (scope match, default OFF): a CONFIRMED need -> the broker's best own listings go to the customer
    through the very path of the card's «Gửi căn» button (secretary.compose -> broker_matches + send_rules.prepare_send).
    -> {"card_id", "connection_id", "chat_id", "text", "n"} for the Telegram layer to send; None when nothing is sent.
    No match at all: the card says so (always, whatever notify_silent is) and keeps its buttons."""
    broker_id = card["broker_id"]
    settings = get_settings(broker_id, path)
    if not (settings["enabled"] and settings["scope"]["match"] and is_premium(broker_id, path)):
        return None
    if secretary.reply_status(card, path, now) != "ok":
        return None                            # the 24 h window / rights: the broker's card does the rest
    from . import availability
    only = None
    if availability.share_mode(broker_id, path) == "ask":
        # Khanh 15/12: a broker who wants to confirm availability by hand -> only the listings he confirmed as available
        # in the last FRESH_DAYS days go out by themselves (the same mark as listings.stale_listings); none -> nothing
        # goes, the card keeps its «Gửi căn» button and says why.
        items = secretary.broker_matches(broker_id, card["req"], path)
        stale = fresh_stale_ids(broker_id, now, path)
        only = [item["listing"]["id"] for item in items if item["listing"]["id"] not in stale]
        if not only:
            secretary.record_auto_match(card["card_id"], 0, ("có %d căn khớp nhưng chưa xác nhận còn trống trong %d ngày"
                                                           % (len(items), FRESH_DAYS)) if items
                                        else no_match_reason(card, path), path)
            return None
    made = secretary.compose(card, "match", path, only)
    if not made["ok"]:
        secretary.record_auto_match(card["card_id"], 0, no_match_reason(card, path), path)
        return None
    if not secretary.claim(card["card_id"], broker_id, "match", now=now, path=path):
        return None
    n = len(made["listing_ids"])
    secretary.record_auto_match(card["card_id"], n, "", path)
    return {"card_id": card["card_id"], "connection_id": card["connection_id"], "chat_id": card["chat_id"],
            "text": made["text"], "n": n}


FRESH_DAYS = 7          # Khanh 15/12: «đã xác nhận còn trống trong 7 ngày gần nhất» (listings.stale_listings' own mark)


def fresh_stale_ids(broker_id, now, path=None):
    """Ids of the broker's listings NOT confirmed available in the last FRESH_DAYS days."""
    from . import listings
    return {row["id"] for row in listings.stale_listings(FRESH_DAYS, statuses=("submitted", "uncertain"), path=path,
                                                         now=now) if row.get("broker_id") == broker_id}


def no_match_reason(card, path=None):
    """Why no listing fits, from the shared matcher's own counters (Vietnamese, for the broker's card)."""
    from . import matching
    result = matching.client_matches(card["broker_id"], secretary.virtual_client(card["broker_id"], card["req"], path),
                                     limit=None)
    if result.get("hidden_stale_count"):
        return "có %d căn khớp nhưng chưa xác nhận còn trống" % result["hidden_stale_count"]
    if result.get("hidden_draft_count"):
        return "có %d căn khớp nhưng còn là bản nháp" % result["hidden_draft_count"]
    if result.get("reason"):
        return str(result["reason"])
    return "không có căn nào trong danh mục khớp ngân sách, khu vực và số phòng của khách"


def _note(flow, reason, now=None, path=None):
    from . import secretary_notice
    secretary_notice.note(flow["broker_id"], flow["chat_id"], flow.get("customer_name"), reason, now, path)


def send_failed(flow_id, now=None, path=None):
    """SECNOTIFY: Telegram refused a message of the flow.  Before any answer ("looking to rent?") the flow and the
    first message go; later the broker gets the card at once.  Either way the broker hears why."""
    now = _now() if now is None else now
    flow = get_flow(flow_id, path)
    if flow is None:
        return
    if flow["state"] == "intent":
        drop_flow_and_texts(flow["connection_id"], flow["chat_id"], path)
    else:
        finish(flow, confirmed=False, now=now, path=path)
    _note(flow, "cannot_send", now, path)


def due(now=None, path=None):
    """Sweep: flows whose wait ended.  -> [{"flow", "view"}] messages to send to customers (the caller sends)."""
    now = _now() if now is None else now
    out = []
    for row in _rows("SELECT * FROM business_auto_flows ORDER BY created_at", (), path):
        flow = _load(row)
        try:
            out.extend(_due_one(flow, now, path))
        except Exception:
            log.exception("secretary auto: flow %s failed", flow["flow_id"])    # never the text
    return out


def _can_send(flow, now, path=None):
    status = secretary.reply_status({"broker_id": flow["broker_id"], "connection_id": flow["connection_id"],
                                     "last_customer_at": flow["last_customer_at"]}, path, now)
    return status == "ok"


def _due_one(flow, now, path=None):
    wait = get_settings(flow["broker_id"], path)["wait_minutes"] * 60
    if flow["state"] == "pending":
        if now < flow["due_at"]:
            return []
        settings = get_settings(flow["broker_id"], path)
        sendable = _can_send(flow, now, path)
        if not (settings["enabled"] and settings["scope"]["ask"] and is_premium(flow["broker_id"], path) and sendable):
            drop_flow(flow["connection_id"], flow["chat_id"], path)    # waiting texts go to the usual card
            if not _rows("SELECT 1 FROM business_inbox WHERE connection_id=? AND chat_id=? LIMIT 1",
                         (flow["connection_id"], flow["chat_id"]), path):     # ... and with none, nobody answers
                _note(flow, "not_rental" if sendable else "cannot_send", now, path)
            return []
        flow["touched_at"] = now
        greeted = bool(settings["scope"]["greet"])
        if flow["clear"]:
            _save(flow, path)
            _advance(flow, path)
            if flow["state"] == "review":
                view = review_view(flow)
            else:
                view = current_view(flow, path, intro=True, greeted=greeted)
        else:
            _save(flow, path, state="intent")
            view = intent_view(flow, greeted)
        if greeted:       # Khanh 15/12: the greeting first, in the SAME message as the first question
            view = dict(view, text=greet_text(flow["broker_id"], flow["lang"], flow["customer_name"], path)
                        + "\n\n" + view["text"])
        return [{"flow": flow, "view": view}]
    if now - flow["last_customer_at"] >= secretary.WINDOW_SECONDS or now - flow["touched_at"] >= wait:
        if flow["state"] == "intent":
            drop_flow_and_texts(flow["connection_id"], flow["chat_id"], path)    # no tap: silence, nothing kept
            _note(flow, "abandoned", now, path)
        else:
            finish(flow, confirmed=False, now=now, path=path)
    return []


def is_quiet(now, path=None):
    from . import settings
    local = vntime.from_ts(now)
    return bool(settings.is_quiet_minute(local.hour * 60 + local.minute, path))


def broker_toast(broker_id):
    from core.broker_lang import broker_lang
    from .brokers import broker_pronoun
    lang = "en" if broker_lang(broker_id) == "en" else "vi"
    return T_NOT_FOR_BROKER[lang].replace("{pn}", broker_pronoun(broker_id))
