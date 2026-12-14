"""BOTLANG (Khanh 09/12): the language the broker bot speaks to ONE broker.

Rule (Khanh 09/12, replaces TERMSLANG «the broker bot is Vietnamese only»):
- the source is brokers.ui_lang, written by the mini app (Cài đặt › Ngôn ngữ, PUT /api/profile {ui_lang});
- default Vietnamese; Telegram's language_code is never read here;
- a sentence goes out in English only when an APPROVED English text exists in BOT_EN; otherwise Vietnamese.

BOT_EN is keyed by the Vietnamese sentence, like webapp/broker_text.py. This round adds no new English: it is built
only from English texts that were already approved and already in the code (consent gate, group gate, off-topic
redirect). The four translation rounds add their own approved tables here.

Messages sent into a chat many people read (a broker group) must stay Vietnamese: call bt(None, ...) or pass the
Vietnamese text directly. bt() is for private messages to one broker.
"""
import threading
import time

TTL_SECONDS = 60.0

_cache = {}
_lock = threading.Lock()


def _approved_pairs():
    """(vi, en) pairs already approved and present in the code; nothing new is written here."""
    pairs = []
    from account.consent_text import TEXTS as CONSENT
    for item in CONSENT.values():
        if item.get("vi") and item.get("en"):
            pairs.append((item["vi"], item["en"]))
    from account import groupgate_text
    for key, item in groupgate_text.TEXTS.items():
        if key.startswith("SET_") or key == "OPS_NO_GROUP":   # admin settings / ops: not broker messages
            continue
        if item.get("vi") and item.get("en"):
            pairs.append((item["vi"], item["en"]))
    from moderation import broker_offtopic
    for table in (broker_offtopic.REDIRECT, broker_offtopic.REDIRECT_BESIDE):
        pairs.append((table["vi"], table["en"]))
    from core import bot_text_en_enall      # ENALL 12/12: Khanh duyệt trước câu en cho mọi phần còn thiếu
    pairs.extend(bot_text_en_enall.PAIRS)
    from core import bot_text_en_intake     # ENALL2 12/12: luồng nhập căn và các tệp bot môi giới còn lại
    pairs.extend(bot_text_en_intake.PAIRS)
    return pairs


BOT_EN = {}                      # filled on first use (lazy: the source modules import intake/db)
_loaded = []


def table():
    """BOT_EN, filled once from _approved_pairs(). Entries added before the first use are kept."""
    if not _loaded:
        with _lock:
            if not _loaded:
                for vi, en in _approved_pairs():
                    BOT_EN.setdefault(vi, en)
                _loaded.append(True)
    return BOT_EN


def forget(broker_id=None):
    """Drop the cached language of one broker (None = everyone). db.core.set_broker_ui_lang calls this."""
    with _lock:
        if broker_id is None:
            _cache.clear()
            return
        try:
            bid = int(broker_id)
        except (TypeError, ValueError):
            return
        for key in [k for k in _cache if k[1] == bid]:      # every database (tests switch DB_PATH)
            _cache.pop(key, None)


def broker_lang(broker_id, path=None):
    """'vi' | 'en' for one broker, cached TTL_SECONDS. Unknown broker, None, DB error: 'vi'."""
    if broker_id is None:
        return "vi"
    try:
        bid = int(broker_id)
    except (TypeError, ValueError):
        return "vi"
    from core import config
    key = (str(getattr(config, "DB_PATH", "")), bid)        # per database: a test DB never sees another's value
    now = time.monotonic()
    if path is None:
        with _lock:
            hit = _cache.get(key)
        if hit is not None and now - hit[1] < TTL_SECONDS:
            return hit[0]
    try:
        from db.core import get_broker_ui_lang
        lang = get_broker_ui_lang(bid, path=path)
    except Exception:  # noqa: BLE001 - never break a reply over the language
        return "vi"
    if path is None:
        with _lock:
            _cache[key] = (lang, now)
    return lang


def _pronoun(broker_id, path=None):
    """The one pronoun rule: db.brokers.broker_pronoun (his choice, its own default when none)."""
    from db.brokers import broker_pronoun
    return broker_pronoun(broker_id, path=path) if path else broker_pronoun(broker_id)


_PN_SLOTS = ("{pn}", "{Pn}", "<<pn>>", "<<Pn>>")


def fill_pronoun(text, lang, broker_id=None, path=None):
    """The address slots the bot already uses ({pn} / {Pn} as in .format(pn=...) and group_gate.join_welcome,
    <<pn>> / <<Pn>> as in db.consent.fee_notice_text). Vietnamese: the broker's own pronoun (db.brokers.broker_pronoun).
    English: «you» / «You»."""
    if not any(slot in text for slot in _PN_SLOTS):
        return text
    word = "you" if lang == "en" else _pronoun(broker_id, path)
    cap = word[:1].upper() + word[1:]
    return (text.replace("{Pn}", cap).replace("<<Pn>>", cap)
            .replace("{pn}", word).replace("<<pn>>", word))


def text_for(lang, vi_text):
    """The approved English of vi_text when lang is 'en' and one exists; else vi_text unchanged."""
    if lang == "en":
        en = table().get(vi_text)
        if en:
            return en
    return vi_text


def lang_of_text(broker_id, vi_text, path=None):
    """The language the sentence will actually go out in: 'en' only when the broker chose English AND an approved
    English text exists. Use it to keep a message's buttons in the same language as its text."""
    lang = broker_lang(broker_id, path=path)
    return "en" if lang == "en" and table().get(vi_text) else "vi"


def bt(broker_id, vi_text, path=None, **fmt):
    """The sentence for one broker: approved English when he chose English, else the Vietnamese text.
    Then the pronoun slots, then {name} slots from fmt (plain replace, so other braces in the text are safe)."""
    lang = lang_of_text(broker_id, vi_text, path=path)
    out = fill_pronoun(text_for(lang, vi_text), lang, broker_id, path)
    for name, value in fmt.items():
        out = out.replace("{" + name + "}", str(value))
    return out
