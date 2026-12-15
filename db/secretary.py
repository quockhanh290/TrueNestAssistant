"""SECRETARY 29/11 (Khanh): Telegram Business "Secretary Mode" for the broker bot - the rules, no Telegram.

The bot reads the chats the broker chose, prepares a card for the broker and NEVER sends to a customer by itself:
every message to a customer goes out only after the broker taps its button (one tap, one send, locked after).

Privacy: a customer message is kept only when it is a rental request (or a follow-up of one in the last minute);
greetings and private talk are dropped on arrival (nothing stored, nothing logged).  Switching the secretary off
deletes every row of the connection.  Cards and waiting texts are purged after CARD_KEEP_SECONDS.

SECEMBER 14/12 (Khanh): the whole secretary is Premium (db.gate feature "secretary"; a Free broker's customer
messages are dropped on arrival), and a broker may switch on "tự hỏi khách" (db.secretary_auto): only then, and only
for a new customer or one silent for 30 days, the bot asks the customer itself after the broker stayed silent.

Logic only (R24): no telegram import; the Telegram calls are in broker_clients.feat_tg_business, the handlers in
broker_clients.feat_secretary.
"""
import json
import logging
import re
import uuid
from contextlib import closing

from core import config

from . import vntime
from .core import connect

log = logging.getLogger(__name__)

BUFFER_SECONDS = 60            # gather a customer's messages until 60 s of quiet, then one card
BUFFER_MAX_SECONDS = 300       # ... but never wait more than 5 minutes after the first one
WINDOW_SECONDS = 24 * 3600     # Telegram: a business bot may answer only within 24 h of the customer's last message
CARD_KEEP_SECONDS = 3 * 86400
READ_TRIES = 3                 # a customer's messages that cannot be read are kept for this many sweeps, then dropped
CARD_SEND_TRIES = 5            # a card the broker's chat refused is offered again this many sweeps, then dropped
MAX_SENT_LISTINGS = 5               # Khanh 15/12: the «Gửi căn» button and the auto-send both send at most 5
KINDS = ("ask", "match", "save")
_LOCK_COLUMN = {"ask": "ask_sent_at", "match": "match_sent_at", "save": "saved_at"}

# Text for the CUSTOMER (R13): only from this map, keyed by reason kind; never a broker-typed text.
CLIENT_LANGS = ("vi", "en")   # the two languages the secretary has customer text for
CLIENT_TEXT = {
    "ask_intro": {
        "vi": "Chào {pronoun}, để tìm căn phù hợp với nhu cầu của {pronoun}, {pronoun} cho em xin thêm vài thông tin nhé:",
        "en": "Hi{name}! To find the right place for you, could you tell me a bit more:",
    },
    "ask_budget": {"vi": "- Ngân sách tối đa mỗi tháng khoảng bao nhiêu ạ?",
                   "en": "- What is your maximum monthly budget?"},
    "ask_area": {"vi": "- {Pronoun} muốn ở khu vực nào ạ?", "en": "- Which area would you like to live in?"},
    "ask_bedrooms": {"vi": "- {Pronoun} cần mấy phòng ngủ ạ?", "en": "- How many bedrooms do you need?"},
    "ask_move_in": {"vi": "- {Pronoun} dự định chuyển vào ngày nào ạ?", "en": "- When would you like to move in?"},
}
MISSING_ORDER = ("budget", "area", "bedrooms", "move_in")
MISSING_LABEL_VI = {"budget": "ngân sách", "area": "khu vực", "bedrooms": "số phòng ngủ", "move_in": "ngày dọn vào"}


def _client_pronoun():
    """How the broker addresses a customer of unknown gender: the shared rule (db.send_message.client_pronoun)."""
    from .send_message import client_pronoun
    return client_pronoun({})


def _fill_pronoun(text):
    return text.replace("{pronoun}", _client_pronoun()).replace("{Pronoun}", _client_pronoun().capitalize())


def _broker_pn(broker_id):
    from .brokers import broker_pronoun
    return broker_pronoun(broker_id)


def _now():
    return vntime.to_ts(vntime.now())


def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS business_connections ("
                 " connection_id TEXT PRIMARY KEY, broker_id INTEGER NOT NULL, user_chat_id INTEGER NOT NULL,"
                 " can_reply INTEGER NOT NULL DEFAULT 0, rights_json TEXT NOT NULL DEFAULT '{}',"
                 " is_enabled INTEGER NOT NULL DEFAULT 1, created_at REAL NOT NULL, updated_at REAL NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS business_inbox ("
                 " id INTEGER PRIMARY KEY AUTOINCREMENT, connection_id TEXT NOT NULL, chat_id INTEGER NOT NULL,"
                 " customer_id INTEGER NOT NULL, customer_name TEXT NOT NULL DEFAULT '',"
                 " message_id INTEGER, text TEXT NOT NULL, sent_at REAL NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS business_cards ("
                 " card_id TEXT PRIMARY KEY, connection_id TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                 " chat_id INTEGER NOT NULL, customer_name TEXT NOT NULL DEFAULT '', lang TEXT NOT NULL DEFAULT 'vi',"
                 " request_text TEXT NOT NULL, req_json TEXT NOT NULL, missing_json TEXT NOT NULL,"
                 " last_customer_at REAL NOT NULL, created_at REAL NOT NULL, message_id INTEGER,"
                 " ask_sent_at REAL, match_sent_at REAL, saved_at REAL, saved_client_id TEXT,"
                 " message_ids_json TEXT NOT NULL DEFAULT '[]', send_tries INTEGER NOT NULL DEFAULT 0,"
                 " failed_json TEXT NOT NULL DEFAULT '[]')")
    # the broker's own "off" switch (kept after the connection data is deleted; the last connection is kept
    # only as ids + rights so the broker can switch on again without removing and re-adding the bot)
    conn.execute("CREATE TABLE IF NOT EXISTS business_optout ("
                 " broker_id INTEGER PRIMARY KEY, off_at REAL NOT NULL, connection_id TEXT, user_chat_id INTEGER,"
                 " can_reply INTEGER NOT NULL DEFAULT 0, rights_json TEXT NOT NULL DEFAULT '{}')")
    for table, column, ddl in (("business_inbox", "tries", "INTEGER NOT NULL DEFAULT 0"),
                               ("business_cards", "message_ids_json", "TEXT NOT NULL DEFAULT '[]'"),
                               ("business_cards", "send_tries", "INTEGER NOT NULL DEFAULT 0"),
                               ("business_cards", "failed_json", "TEXT NOT NULL DEFAULT '[]'"),
                               # SECEMBER 14/12: cards from the auto-ask flow ('confirmed' / 'unconfirmed')
                               ("business_cards", "auto_state", "TEXT NOT NULL DEFAULT ''"),
                               ("business_cards", "free_text", "TEXT NOT NULL DEFAULT ''"),
                               # SECEMBER 15/12: auto-send of matches: NULL = not tried, 0 = none fit, n = sent
                               ("business_cards", "auto_sent_n", "INTEGER"),
                               ("business_cards", "auto_note", "TEXT NOT NULL DEFAULT ''")):
        if column not in {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
    from . import secretary_auto
    secretary_auto.ensure(conn)


def _rows(sql, args=(), path=None):
    with closing(connect(path)) as conn:
        ensure(conn)
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _run(sql, args=(), path=None):
    with closing(connect(path)) as conn:
        ensure(conn)
        cur = conn.execute(sql, args)
        conn.commit()
        return cur.rowcount


# ------------------------------------------------------------------ connections
def _is_registered(broker_id, path=None):
    from .brokers import get_broker
    row = get_broker(broker_id, path=path)
    return bool(row) and row.get("status") != "virtual"


def _is_allowed(broker_id):
    """Read the live config so staged config changes take effect immediately."""
    return broker_id in config.SECRETARY_TEST_IDS


def get_connection(connection_id, path=None):
    rows = _rows("SELECT * FROM business_connections WHERE connection_id=?", (connection_id,), path)
    return rows[0] if rows else None


def register_connection(info, path=None):
    """A business_connection update.  -> {"result": not_broker|enabled|updated|disabled|unknown, "chat_id", ...}.

    not_broker: the person who connected is not a registered broker (nothing stored).
    enabled: first time, or switched on again (the caller sends the explanation).
    updated: rights changed on a connection that was already on (silent).
    disabled: switched off or removed in Telegram (all data of the connection deleted)."""
    chat_id = info["user_chat_id"]
    existing = get_connection(info["id"], path)
    if not info["is_enabled"]:
        if not existing:
            return {"result": "unknown", "chat_id": chat_id}
        purge_connection(info["id"], path)
        return {"result": "disabled", "chat_id": existing["user_chat_id"], "broker_id": existing["broker_id"]}
    if not _is_registered(info["user_id"], path):
        return {"result": "not_broker", "chat_id": chat_id}
    if not _is_allowed(info["user_id"]):
        return {"result": "not_allowed", "chat_id": chat_id, "broker_id": info["user_id"]}
    now = _now()
    rights = json.dumps(info.get("rights") or {}, sort_keys=True)
    if _opted_out(info["user_id"], path):
        # The broker switched the secretary off: a new connection never switches it on by itself.
        _run("UPDATE business_optout SET connection_id=?, user_chat_id=?, can_reply=?, rights_json=? WHERE broker_id=?",
             (info["id"], chat_id, 1 if info.get("can_reply") else 0, rights, info["user_id"]), path)
        return {"result": "opted_out", "chat_id": chat_id, "broker_id": info["user_id"]}
    with closing(connect(path)) as conn:
        ensure(conn)
        conn.execute(
            "INSERT INTO business_connections (connection_id, broker_id, user_chat_id, can_reply, rights_json,"
            " is_enabled, created_at, updated_at) VALUES (?,?,?,?,?,1,?,?) "
            "ON CONFLICT(connection_id) DO UPDATE SET user_chat_id=excluded.user_chat_id, can_reply=excluded.can_reply,"
            " rights_json=excluded.rights_json, is_enabled=1, updated_at=excluded.updated_at",
            (info["id"], info["user_id"], chat_id, 1 if info.get("can_reply") else 0, rights, now, now))
        conn.commit()
    from . import secretary_auto
    return {"result": "updated" if existing else "enabled", "chat_id": chat_id, "broker_id": info["user_id"],
            "can_reply": bool(info.get("can_reply")), "premium": secretary_auto.is_premium(info["user_id"], path)}


def purge_connection(connection_id, path=None):
    """Delete everything kept for one connection (waiting texts, cards, the connection row)."""
    with closing(connect(path)) as conn:
        ensure(conn)
        for table in ("business_inbox", "business_cards", "business_auto_flows", "business_auto_seen",
                      "business_connections"):
            conn.execute(f"DELETE FROM {table} WHERE connection_id=?", (connection_id,))
        conn.commit()


def _opted_out(broker_id, path=None):
    return bool(_rows("SELECT 1 FROM business_optout WHERE broker_id=?", (broker_id,), path))


def turn_off(broker_id, path=None):
    """The broker's "Tắt thư ký": delete every connection of this broker and remember the broker's choice, so no new
    business_connection switches it on again.  -> number of connections removed."""
    rows = _rows("SELECT * FROM business_connections WHERE broker_id=?", (broker_id,), path)
    last = rows[-1] if rows else {}
    with closing(connect(path)) as conn:
        ensure(conn)
        conn.execute("INSERT OR IGNORE INTO business_optout (broker_id, off_at) VALUES (?,?)", (broker_id, _now()))
        if last:
            conn.execute("UPDATE business_optout SET connection_id=?, user_chat_id=?, can_reply=?, rights_json=?"
                         " WHERE broker_id=?", (last["connection_id"], last["user_chat_id"], last["can_reply"],
                                                last["rights_json"], broker_id))
        conn.commit()
    for row in rows:
        purge_connection(row["connection_id"], path)
    return len(rows)


def turn_on(broker_id, path=None):
    """The broker's own "Bật thư ký".  -> {"result": "enabled", "chat_id", "can_reply"} when the last connection could be
    put back, "no_connection" when the broker must add the bot in Telegram Business, "already_on" otherwise."""
    if not _is_allowed(broker_id):
        return {"result": "not_allowed"}
    rows = _rows("SELECT * FROM business_optout WHERE broker_id=?", (broker_id,), path)
    if not rows:
        return {"result": "already_on"}
    off = rows[0]
    _run("DELETE FROM business_optout WHERE broker_id=?", (broker_id,), path)
    if not off["connection_id"]:
        return {"result": "no_connection"}
    now = _now()
    _run("INSERT INTO business_connections (connection_id, broker_id, user_chat_id, can_reply, rights_json, is_enabled,"
         " created_at, updated_at) VALUES (?,?,?,?,?,1,?,?) ON CONFLICT(connection_id) DO UPDATE SET is_enabled=1,"
         " updated_at=excluded.updated_at",
         (off["connection_id"], broker_id, off["user_chat_id"], off["can_reply"], off["rights_json"], now, now), path)
    return {"result": "enabled", "chat_id": off["user_chat_id"], "can_reply": bool(off["can_reply"])}


# ------------------------------------------------------------------ reading a customer message
_UNACCENTED_VI = re.compile(r"\b(tim|thue|nha|can ho|phong ngu|pn|trieu|tr|gia|khu|ngan sach|dang)\b")


def detect_lang(text, language_code=None):
    """SECEMBER 14/12 (Khanh): vi/en/ru/zh/ko by the renter bot's rule, then Vietnamese typed without accents, then the
    customer's Telegram language, then vi (db.secretary_auto.detect_lang).  Customer texts exist in vi/en only:
    every caller maps another language to en (CLIENT_LANGS)."""
    from . import secretary_auto
    return secretary_auto.detect_lang(text, language_code)


def read_request(text):
    """(parsed, area, is_need) for one customer text.  Only parse_client_request / read_client_area / the shared
    renter-request test decide; greetings and private talk read as empty."""
    from broker_clients import client_request
    parsed = client_request.parse_client_request(text)
    area = client_request.read_client_area(text)
    has_area = bool(area.get("district") or area.get("ward") or area.get("accepted_areas"))
    signals = sum(1 for key in ("bedrooms", "max_price", "min_price") if parsed.get(key) is not None) + int(has_area)
    from . import secretary_intent
    is_need = (bool(client_request.is_renter_request(text)) or signals >= 2
               or secretary_intent.looks_like_rental_ask(text))   # SECFIX 14/12 (4): chat-line signals, secretary only
    return parsed, area, is_need, signals


def receive_message(info, *, edited=False, path=None):
    """One business_message.  -> {"action": ignored|silent|buffered}.  Stores the text ONLY when action is buffered.
    SECNOTIFY 15/12: every customer left unanswered queues one silent line for the broker (db.secretary_notice)."""
    from . import secretary_notice as notice
    row = get_connection(info.get("connection_id"), path)
    if not row or not row["is_enabled"]:
        return {"action": "ignored", "why": "unknown_connection"}
    if not _is_allowed(row["broker_id"]):
        return {"action": "ignored", "why": "not_allowed"}
    if info.get("chat_type") != "private":
        return {"action": "ignored", "why": "not_private"}
    customer = info.get("from_id")
    if info.get("sent_by_bot"):
        return {"action": "ignored", "why": "own_bot"}   # SECEMBER: a message this bot sent for the broker
    from . import secretary_auto as auto
    now_ts = info.get("date_ts") or _now()
    if (not info.get("from_is_bot") and customer is not None and customer != info["chat_id"]
            and customer in (row["broker_id"], row["user_chat_id"])):
        auto.drop_flow(row["connection_id"], info["chat_id"], path)   # SECEMBER: the broker writes -> the flow stops
        if auto.is_premium(row["broker_id"], path):
            auto.touch_seen(row["connection_id"], info["chat_id"], now_ts, path)
        # SECFIX 14/12: the broker answered the customer himself -> no card for what was waiting (a card already
        # shown stays).  Waiting texts and cards not yet shown (send still pending) of this chat are dropped.
        _run("DELETE FROM business_inbox WHERE connection_id=? AND chat_id=?",
             (row["connection_id"], info["chat_id"]), path)
        _run("DELETE FROM business_cards WHERE connection_id=? AND chat_id=? AND message_id IS NULL",
             (row["connection_id"], info["chat_id"]), path)
        return {"action": "ignored", "why": "broker_replied"}
    if (info.get("from_is_bot") or customer is None or customer != info["chat_id"]
            or customer in (row["broker_id"], row["user_chat_id"])):
        return {"action": "ignored", "why": "not_customer"}   # the broker's own message, a bot, anything not the customer
    if edited:
        if auto.is_premium(row["broker_id"], path):
            notice.note(row["broker_id"], info["chat_id"], info.get("name"), "edited", now_ts, path)
        return {"action": "ignored", "why": "edited"}
    text = (info.get("text") or "").strip()
    flow = auto.flow_for_chat(row["connection_id"], info["chat_id"], path)
    if flow is not None and flow["state"] != "pending":
        # SECEMBER: the customer answers the flow by typing (a flow already started runs to its end, Premium or not)
        if not text:
            notice.note(row["broker_id"], info["chat_id"], info.get("name"), "not_text", now_ts, path)
            return {"action": "silent"}
        reply = auto.on_text(flow, text, now_ts, path)
        return {"action": "auto", "flow_id": flow["flow_id"], "view": reply["send"]}
    if not auto.is_premium(row["broker_id"], path):
        # SECEMBER 14/12 (Khanh): no secretary on Free -- the message is dropped on arrival, nothing kept
        return {"action": "ignored", "why": "tier", "broker_id": row["broker_id"],
                "notify": auto.claim_tier_notice(row["broker_id"], now_ts, path=path)}
    previous = auto.touch_seen(row["connection_id"], info["chat_id"], now_ts, path)
    if not text:
        notice.note(row["broker_id"], info["chat_id"], info.get("name"), "not_text", now_ts, path)
        return {"action": "silent"}
    asking = flow is not None           # the auto-ask flow will speak to this customer: not a silence
    followup = open_followup_card(row["connection_id"], info["chat_id"], path) is not None
    waiting = _rows("SELECT 1 FROM business_inbox WHERE connection_id=? AND chat_id=? LIMIT 1",
                    (row["connection_id"], info["chat_id"]), path)
    # AIGATE 15/12: only the FIRST message of a conversation (no flow, nothing waiting, no follow-up) is read by the AI;
    # anything in the middle of a conversation goes on by its state, no AI call.  None = no verdict: the text reader.
    verdict = None
    if flow is None and not waiting and not followup:
        from . import secretary_aigate
        verdict = secretary_aigate.decide(row, info, text, now_ts, path)
    if flow is not None:
        auto.pending_message(flow, text, now_ts, path)
    elif verdict is not False and auto.eligible(row, previous, now_ts, path):
        auto.start_pending(row, info, text, now_ts, path, rental_confirmed=verdict is True)
        asking = True
    _parsed, _area, is_need, signals = read_request(text)
    if verdict is not None:
        is_need = verdict
    if not is_need and not (waiting and signals >= 1) and not followup:
        if not asking:
            notice.note(row["broker_id"], info["chat_id"], info.get("name"), "not_rental", now_ts, path)
        return {"action": "silent"}
    sent_at = info.get("date_ts") or _now()
    _run("INSERT INTO business_inbox (connection_id, chat_id, customer_id, customer_name, message_id, text, sent_at)"
         " VALUES (?,?,?,?,?,?,?)",
         (row["connection_id"], info["chat_id"], customer, (info.get("name") or "")[:80],
          info.get("message_id"), text, sent_at), path)
    return {"action": "buffered"}


def forget_deleted(connection_id, chat_id, message_ids, path=None):
    """deleted_business_messages: a deleted customer message leaves the waiting text too."""
    for message_id in message_ids or ():
        _run("DELETE FROM business_inbox WHERE connection_id=? AND chat_id=? AND message_id=?",
             (connection_id, chat_id, message_id), path)
    # ... and the text copied onto a card that was already built from it
    for card in _rows("SELECT card_id, message_ids_json FROM business_cards WHERE connection_id=? AND chat_id=?"
                      " AND request_text<>''", (connection_id, chat_id), path):
        if set(json.loads(card["message_ids_json"] or "[]")) & set(message_ids or ()):
            _run("UPDATE business_cards SET request_text='' WHERE card_id=?", (card["card_id"],), path)


# ------------------------------------------------------------------ requirement -> client-like dict
def missing_fields(parsed, area):
    out = []
    if parsed.get("max_price") is None and parsed.get("min_price") is None and not parsed.get("period_price"):
        out.append("budget")
    if not (area.get("district") or area.get("ward") or area.get("accepted_areas")):
        out.append("area")
    if parsed.get("bedrooms") is None and not parsed.get("bedroom_options"):
        out.append("bedrooms")
    if not parsed.get("move_in"):
        out.append("move_in")
    return out


def requirements_from(parsed, area):
    """create_client-style requirements, the same mapping as db.renter.sync_virtual_client."""
    req = {}
    for key in ("min_price", "max_price", "property_type", "pets", "lease_months", "want_lease_type"):
        if parsed.get(key) not in (None, ""):
            req[key] = parsed[key]
    if parsed.get("budget_approx"):
        req["budget_approx"] = True
    kinds = [k for k in parsed.get("property_types") or () if isinstance(k, str)]
    if len(kinds) > 1:      # PTYPE2 15/12: several home types the customer chose; the matcher keeps a home of ANY of them
        req["property_types"] = kinds
        req.pop("property_type", None)
    if parsed.get("kho_ptype_asked"):
        req["property_type_asked"] = True     # the customer answered the type question: "Nhà" then really means a house
    options = list(parsed.get("bedroom_options") or [])
    if options:
        req["accepted_bedrooms"] = options
        req["bedrooms"] = min(0 if v == "studio" else (int(v[:-1]) if isinstance(v, str) and v.endswith("+") else v) for v in options)
    elif parsed.get("bedrooms") is not None:
        req["bedrooms"] = parsed["bedrooms"]
    if area.get("district"):
        req["district"] = area["district"]
    if area.get("ward"):
        req["ward"] = area["ward"]
    if area.get("accepted_areas"):
        req["accepted_areas"] = list(area["accepted_areas"])
    if parsed.get("excluded_areas"):
        req["excluded_areas"] = parsed["excluded_areas"]
    if parsed.get("move_in"):
        req["move_in_date"] = parsed["move_in"]
    req["want_amenities"] = list(parsed.get("want_amenities") or [])
    req["want_views"] = list(parsed.get("want_views") or [])
    req["needs_foreigner_ok"] = bool(parsed.get("needs_foreigner_ok"))
    req["needs_ev"] = bool(parsed.get("needs_ev"))
    return req


def _matching_property_type(value):
    """"tìm nhà" is how most customers say "a place to rent"; the reader files it as 'house', and as a hard filter that
    would hide every apartment.  The card counts a broker's listing unless the customer named a more specific type."""
    return None if value in (None, "", "house") else value


def virtual_client(broker_id, req, path=None):
    """The unsaved customer as the shared matcher reads a client row."""
    from .core import broker_default_city
    with closing(connect(path)) as conn:
        city = broker_default_city(conn, broker_id)
    return {"id": "sec:virtual", "broker_id": broker_id, "status": "new", "city": city,
            "budget_min": req.get("min_price"), "budget_max": req.get("max_price"),
            "bedrooms": req.get("bedrooms"), "accepted_bedrooms": list(req.get("accepted_bedrooms") or []),
            "district": req.get("district"), "ward": req.get("ward"),
            "accepted_areas": list(req.get("accepted_areas") or []),
            "excluded_areas": list(req.get("excluded_areas") or []),
            "property_type": (req.get("property_type") if req.get("property_type_asked")
                              else _matching_property_type(req.get("property_type"))),
            "requirements_raw": (json.dumps({"property_types": list(req["property_types"])})
                                 if req.get("property_types") else None), "budget_approx": 1 if req.get("budget_approx") else 0,
            "pets": req.get("pets", ""), "move_in_date": req.get("move_in_date"),
            "lease_months": req.get("lease_months"), "want_amenities": list(req.get("want_amenities") or []),
            "want_views": list(req.get("want_views") or []), "want_lease_type": req.get("want_lease_type"),
            "needs_foreigner_ok": 1 if req.get("needs_foreigner_ok") else 0,
            "needs_ev": 1 if req.get("needs_ev") else 0, "name": ""}


def broker_matches(broker_id, req, path=None):
    """The broker's OWN sendable listings (status, price, photo, hard filters) for this request, best first.
    No other broker's listing can appear: the shared matcher reads only list_broker_listings(broker_id)."""
    from . import matching
    client = virtual_client(broker_id, req, path)
    return matching.client_matches(broker_id, client, limit=None)["items"]


# ------------------------------------------------------------------ cards
def open_followup_card(connection_id, chat_id, path=None, now=None):
    """SECFIX 14/12: the newest card of this chat that is still alive (kept, inside the 24 h window) and whose
    follow-up question was already sent.  The customer's next messages answer that question: they are kept and
    folded into this card.  None for any other chat (greetings and private talk are still never kept)."""
    now = _now() if now is None else now
    rows = _rows("SELECT card_id FROM business_cards WHERE connection_id=? AND chat_id=? AND ask_sent_at IS NOT NULL"
                 " AND created_at>=? AND last_customer_at>? ORDER BY created_at DESC, rowid DESC LIMIT 1",
                 (connection_id, chat_id, now - CARD_KEEP_SECONDS, now - WINDOW_SECONDS), path)
    return get_card(rows[0]["card_id"], path) if rows else None


def _fold_followup(card, items, now, path=None):
    """The customer's answer joins the old request: re-read the whole text, recompute missing fields, keep the
    card id and its sent marks.  A client already saved from this card gets the new requirements too."""
    text = card["request_text"] + "\n" + "\n".join(item["text"] for item in items)
    parsed, area, _need, _signals = read_request(text)
    req = requirements_from(parsed, area)
    missing = missing_fields(parsed, area)
    ids = json.loads(card.get("message_ids_json") or "[]") + [i["message_id"] for i in items if i["message_id"] is not None]
    old_message_id = card["message_id"]
    _run("UPDATE business_cards SET request_text=?, req_json=?, missing_json=?, last_customer_at=?, message_ids_json=?,"
         " message_id=NULL, send_tries=0 WHERE card_id=?",
         (text, json.dumps(req, ensure_ascii=False), json.dumps(missing), items[-1]["sent_at"], json.dumps(ids),
          card["card_id"]), path)
    if card.get("saved_client_id"):
        from .clients import update_client
        try:
            update_client(card["saved_client_id"], path=path, broker_id=card["broker_id"],
                          requirements_raw=text, requirements=req)
        except Exception:
            log.exception("secretary: updating the saved client failed (card %s)", card["card_id"])
    out = get_card(card["card_id"], path)
    out["old_message_id"] = old_message_id
    return out


def build_due_cards(path=None, now=None):
    """Turn every customer whose messages have been quiet for BUFFER_SECONDS into ONE card.  -> [card dict]."""
    now = _now() if now is None else now
    out = []
    rows = _rows("SELECT * FROM business_inbox ORDER BY sent_at, id", (), path)
    groups = {}
    for row in rows:
        groups.setdefault((row["connection_id"], row["chat_id"]), []).append(row)
    for (connection_id, chat_id), items in groups.items():
        quiet = now - items[-1]["sent_at"] >= BUFFER_SECONDS
        too_old = now - items[0]["sent_at"] >= BUFFER_MAX_SECONDS
        if not (quiet or too_old):
            continue
        ids = [item["id"] for item in items]
        marks = ",".join("?" * len(ids))
        try:
            conn_row = get_connection(connection_id, path)
            if not conn_row or not conn_row["is_enabled"]:
                _run("DELETE FROM business_inbox WHERE id IN (%s)" % marks, ids, path)
                continue
            from . import secretary_auto
            if secretary_auto.flow_for_chat(connection_id, chat_id, path) is not None:
                continue      # SECEMBER: the auto-ask flow builds this customer's card when it ends
            earlier = open_followup_card(connection_id, chat_id, path, now)
            if earlier is not None:       # the answer to the follow-up question: update that card
                out.append(_fold_followup(earlier, items, now, path))
                _run("DELETE FROM business_inbox WHERE id IN (%s)" % marks, ids, path)
                continue
            text = "\n".join(item["text"] for item in items)
            parsed, area, _need, _signals = read_request(text)
            req = requirements_from(parsed, area)
            missing = missing_fields(parsed, area)
            lang = detect_lang(text)
            card_id = uuid.uuid4().hex[:12]
            name = next((i["customer_name"] for i in reversed(items) if i["customer_name"]), "")
            _run("INSERT INTO business_cards (card_id, connection_id, broker_id, chat_id, customer_name, lang,"
                 " request_text, req_json, missing_json, last_customer_at, created_at, message_ids_json)"
                 " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (card_id, connection_id, conn_row["broker_id"], chat_id, name, lang, text,
                  json.dumps(req, ensure_ascii=False), json.dumps(missing), items[-1]["sent_at"], now,
                  json.dumps([i["message_id"] for i in items if i["message_id"] is not None])), path)
            _run("DELETE FROM business_inbox WHERE id IN (%s)" % marks, ids, path)
            out.append(get_card(card_id, path))
        except Exception:
            # One customer's unreadable text must not stop the other customers' cards: keep the messages for the
            # next sweep, and drop them after READ_TRIES failures (never the text in the log).
            log.exception("secretary: reading a customer's messages failed (connection %s)", connection_id)
            _run("UPDATE business_inbox SET tries=tries+1 WHERE id IN (%s)" % marks, ids, path)
            dropped = _run("DELETE FROM business_inbox WHERE id IN (%s) AND tries>=?" % marks, ids + [READ_TRIES], path)
            try:
                owner = get_connection(connection_id, path)
                if dropped and owner:          # SECNOTIFY: the broker hears that these messages could not be read
                    from . import secretary_notice
                    secretary_notice.note(owner["broker_id"], chat_id, items[-1]["customer_name"], "unreadable",
                                          now, path)
            except Exception:
                log.exception("secretary: queueing the unreadable notice failed")
    return out


def card_from_flow(flow, *, confirmed, now, path=None):
    """SECEMBER 14/12: the end of the auto-ask flow -> the broker's usual card (match only the broker's own listings,
    the same buttons), marked 'confirmed' / 'unconfirmed'.  The customer's waiting texts of the chat join the card."""
    items = _rows("SELECT * FROM business_inbox WHERE connection_id=? AND chat_id=? ORDER BY sent_at, id",
                  (flow["connection_id"], flow["chat_id"]), path)
    draft = dict(flow["parsed"])
    parsed = dict(draft)
    if draft.get("accepted_bedrooms"):
        parsed["bedroom_options"] = list(draft["accepted_bedrooms"])
    names = [a["district"] for a in draft.get("areas") or () if isinstance(a, dict) and a.get("district")]
    if len(names) > 1:
        area = {"district": None, "ward": None, "accepted_areas": names}
    else:
        area = {"district": names[0] if names else draft.get("district"), "ward": draft.get("ward"), "accepted_areas": []}
    req = requirements_from(parsed, area)
    missing = missing_fields(parsed, area)
    if "move_in" in draft and "move_in" in missing:
        missing.remove("move_in")      # asked; the customer said "not sure"
    card_id = uuid.uuid4().hex[:12]
    _run("INSERT INTO business_cards (card_id, connection_id, broker_id, chat_id, customer_name, lang, request_text,"
         " req_json, missing_json, last_customer_at, created_at, message_ids_json, ask_sent_at, auto_state, free_text)"
         " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
         (card_id, flow["connection_id"], flow["broker_id"], flow["chat_id"], flow["customer_name"], flow["lang"],
          "\n".join(i["text"] for i in items), json.dumps(req, ensure_ascii=False), json.dumps(missing),
          flow["last_customer_at"], now, json.dumps([i["message_id"] for i in items if i["message_id"] is not None]),
          now, "confirmed" if confirmed else "unconfirmed", draft.get("free_text") or ""), path)
    if items:
        ids = [i["id"] for i in items]
        _run("DELETE FROM business_inbox WHERE id IN (%s)" % ",".join("?" * len(ids)), ids, path)
    return get_card(card_id, path)


def record_auto_match(card_id, n, note, path=None):
    _run("UPDATE business_cards SET auto_sent_n=?, auto_note=? WHERE card_id=?", (n, note or "", card_id), path)


def pending_cards(path=None):
    """Cards built but never shown to the broker (the send to the broker's chat failed), still within the retry cap."""
    return [get_card(r["card_id"], path) for r in _rows(
        "SELECT card_id FROM business_cards WHERE message_id IS NULL AND send_tries<? ORDER BY created_at, rowid",
        (CARD_SEND_TRIES,), path)]


def card_is_silent(card, path=None):
    """SECFIX 14/12: True when the customer wrote in the quiet hours (Vietnam time, the shared quiet-hours rule):
    the card still goes to the broker's chat at once, only without the sound."""
    from . import settings
    local = vntime.from_ts(card["last_customer_at"])
    return bool(settings.is_quiet_minute(local.hour * 60 + local.minute, path))


def card_send_failed(card_id, path=None):
    _run("UPDATE business_cards SET send_tries=send_tries+1 WHERE card_id=?", (card_id,), path)


def get_card(card_id, path=None):
    rows = _rows("SELECT * FROM business_cards WHERE card_id=?", (card_id,), path)
    if not rows:
        return None
    card = rows[0]
    card["req"] = json.loads(card["req_json"])
    card["missing"] = json.loads(card["missing_json"])
    return card


def set_card_message(card_id, message_id, path=None):
    _run("UPDATE business_cards SET message_id=? WHERE card_id=?", (message_id, card_id), path)


def manage_chat(broker_id, chat_id, path=None):
    """Choose the view for Telegram's ``/start bizChat<id>`` deep-link."""
    if not _is_registered(broker_id, path):
        return {"result": "not_broker"}
    if not _is_allowed(broker_id):
        return {"result": "not_allowed"}
    if _opted_out(broker_id, path):
        return {"result": "off"}
    connections = _rows("SELECT 1 FROM business_connections WHERE broker_id=? AND is_enabled=1 LIMIT 1",
                        (broker_id,), path)
    if not connections:
        return {"result": "not_connected"}
    rows = _rows("SELECT card_id FROM business_cards WHERE broker_id=? AND chat_id=? AND created_at>=? "
                 "ORDER BY created_at DESC, rowid DESC LIMIT 1",
                 (broker_id, chat_id, _now() - CARD_KEEP_SECONDS), path)
    return {"result": "card", "card": get_card(rows[0]["card_id"], path)} if rows else {"result": "empty"}


def card_view(card, path=None):
    """What the broker's card shows: need summary, missing fields, number of own listings that fit, deadline."""
    from . import client_rules
    client = virtual_client(card["broker_id"], card["req"], path)
    summary = client_rules.client_req_summary(client)
    move_in = card["req"].get("move_in_date")
    if move_in:
        summary = (summary + " · " if summary else "") + "dọn vào " + client_rules.move_in_text(move_in)
    return {"name": card["customer_name"], "summary": summary, "missing": list(card["missing"]),
            "missing_labels": [MISSING_LABEL_VI[m] for m in card["missing"]],
            "match_count": len(broker_matches(card["broker_id"], card["req"], path)),
            "deadline_ts": card["last_customer_at"] + WINDOW_SECONDS, "lang": card["lang"]}


def reply_status(card, path=None, now=None):
    """ok | expired (24 h since the customer's last message) | no_rights | off (connection gone)."""
    if not _is_allowed(card["broker_id"]):
        return "off"
    row = get_connection(card["connection_id"], path)
    if not row or not row["is_enabled"]:
        return "off"
    rights = json.loads(row["rights_json"] or "{}")
    if not row["can_reply"] or rights.get("can_reply") is False:
        return "no_rights"
    now = _now() if now is None else now
    if now - card["last_customer_at"] >= WINDOW_SECONDS:
        return "expired"
    return "ok"


def sent_state(card):
    return {kind: card.get(_LOCK_COLUMN[kind]) for kind in KINDS}


def failed_kinds(card):
    """Kinds whose tap was locked but Telegram refused the send (the broker got the text to copy instead)."""
    return set(json.loads(card.get("failed_json") or "[]"))


def mark_failed(card_id, kind, path=None):
    card = get_card(card_id, path)
    if card:
        kinds = sorted(failed_kinds(card) | {kind})
        _run("UPDATE business_cards SET failed_json=? WHERE card_id=?", (json.dumps(kinds), card_id), path)


# ------------------------------------------------------------------ texts for the customer
def question_text(card):
    """The question for the missing fields, in the customer's language, one line per field.  None when nothing is missing."""
    missing = [m for m in MISSING_ORDER if m in card["missing"]]
    if not missing:
        return None
    lang = card["lang"] if card["lang"] in CLIENT_LANGS else "en"
    first = (card.get("customer_name") or "").split(" ")[0]
    intro = CLIENT_TEXT["ask_intro"][lang].replace("{name}", (", " + first) if first and lang == "en" else "")
    lines = [CLIENT_TEXT["ask_" + m][lang] for m in missing]
    return _fill_pronoun(intro + "\n" + "\n".join(lines))


def matches_text(card, path=None, only=None):
    """The 'short' client message with up to MAX_SENT_LISTINGS of the broker's own listings and one /s/ link.
    -> {"ok": True, "text", "listing_ids"} or {"ok": False, "reason_vi"}."""
    from . import availability, send_rules
    items = broker_matches(card["broker_id"], card["req"], path)
    if only is not None:                       # AVAIL L3 / SECEMBER: only these listings (the confirmed or the fresh ones)
        items = [item for item in items if item["listing"]["id"] in set(only)]
    items = items[:MAX_SENT_LISTINGS]
    if not items:
        return {"ok": False, "reason_vi": "Hiện không còn căn nào của %s phù hợp với khách này." % _broker_pn(card["broker_id"])}
    ids = [item["listing"]["id"] for item in items]
    mode = availability.share_mode(card["broker_id"], path)
    if mode == "auto":
        try:
            availability.share_auto(card["broker_id"], ids, path)
        except Exception:
            log.exception("secretary availability auto-confirm failed")
    lang = card["lang"] if card["lang"] in CLIENT_LANGS else "en"
    result = send_rules.prepare_send(card["broker_id"], ids, None, lang=lang, pronoun=_client_pronoun(),
                                     template="short", path=path)
    if not result.get("ok"):
        return {"ok": False, "reason_vi": (result.get("refusal") or {}).get("text_vi") or "Em chưa soạn được tin nhắn."}
    return {"ok": True, "text": result["message"], "listing_ids": ids}


def compose(card, kind, path=None, only=None):
    if kind == "ask":
        text = question_text(card)
        return {"ok": True, "text": text} if text else {"ok": False, "reason_vi": "Khách đã cung cấp đủ thông tin cần thiết."}
    if kind == "match":
        return matches_text(card, path, only)
    return {"ok": False, "reason_vi": "Chưa có nội dung để gửi."}


# ------------------------------------------------------------------ one tap, one send
def claim(card_id, broker_id, kind, path=None, now=None):
    """Lock one button of one card for one broker.  True for the first caller only (atomic UPDATE)."""
    column = _LOCK_COLUMN[kind]
    now = _now() if now is None else now
    return _run(f"UPDATE business_cards SET {column}=? WHERE card_id=? AND broker_id=? AND {column} IS NULL",
                (now, card_id, broker_id), path) == 1


def release(card_id, kind, path=None):
    """Undo a claim when the action it guarded did not happen (a client that could not be saved)."""
    column = _LOCK_COLUMN[kind]
    _run(f"UPDATE business_cards SET {column}=NULL WHERE card_id=?", (card_id,), path)


def drop_card(card_id, broker_id, path=None):
    """'Bỏ qua': the card and the customer's request text are deleted."""
    return _run("DELETE FROM business_cards WHERE card_id=? AND broker_id=?", (card_id, broker_id), path)


def save_client(card, path=None):
    """'Lưu khách' through the existing client creation.  -> {"ok", "client_id"} / {"ok": False, "reason_vi"}."""
    from . import client_rules
    from .clients import create_client
    from .validate import FieldError
    if card["customer_name"] and client_rules.find_duplicate_clients(card["broker_id"], "", card["customer_name"]):
        return {"ok": False, "reason_vi": "%s đã có khách cùng tên trong mục Quản lý khách." % _broker_pn(card["broker_id"]).capitalize()}
    try:
        client_id = create_client(card["broker_id"], name=card["customer_name"] or "",
                                  requirements_raw=card["request_text"], requirements=card["req"],
                                  urgency="normal", language=card["lang"] if card["lang"] in CLIENT_LANGS else None,
                                  path=path, client_source="unknown")
    except FieldError:
        return {"ok": False, "reason_vi": "Em chưa lưu được khách này. %s có thể thêm khách trực tiếp trong mục Quản lý khách nhé." % _broker_pn(card["broker_id"])}
    _run("UPDATE business_cards SET saved_client_id=? WHERE card_id=?", (client_id, card["card_id"]), path)
    return {"ok": True, "client_id": client_id}


def purge_old(path=None, now=None):
    """Delete cards older than CARD_KEEP_SECONDS and old waiting texts.  -> [(broker_chat_id, message_id)] of the
    deleted cards that were shown, so the caller can remove those messages from the broker's chat too."""
    now = _now() if now is None else now
    cut = now - CARD_KEEP_SECONDS
    old = _rows("SELECT broker_id, message_id FROM business_cards WHERE created_at < ? AND message_id IS NOT NULL",
                (cut,), path)
    _run("DELETE FROM business_cards WHERE created_at < ?", (cut,), path)
    _run("DELETE FROM business_inbox WHERE sent_at < ?", (cut,), path)
    _run("DELETE FROM business_auto_flows WHERE touched_at < ?", (now - WINDOW_SECONDS,), path)   # SECEMBER safety net
    # cards the broker's chat never accepted: dropped once the retries are used up
    _run("DELETE FROM business_cards WHERE message_id IS NULL AND send_tries>=?", (CARD_SEND_TRIES,), path)
    from . import secretary_aigate, secretary_notice     # LEGALSEC 15/12: the two logs the privacy policy gives a term
    secretary_aigate.purge(now, path)
    secretary_notice.purge(now, path)
    return [(r["broker_id"], r["message_id"]) for r in old]
