"""AIGATE 15/12 (Khanh): the AI decides whether the FIRST message of a new conversation is a rental ask; the text
reader (secretary_intent.is_rental) only stands in when there is no AI verdict.  Logic only (R24).

Guards (Khanh 15/12 «Xét trần và guard để đảm bảo khách ko abuse»):
- reused: ai_budget.reserve / settle (system budget, AI lock, mute / ban, the ai_calls ledger), secretary_auto.ai_allowed
  (the secretary's pool of 1 USD a day and 15 USD a month; here also a ceiling of 200 sec_intent calls per broker per
  day that does NOT use up the 50 sec_free_text calls), secretary_notice (the broker's line).
- new: at most 5 AI calls per customer per broker per Vietnam day (over it: the text reader + one broker line);
  the same text from the same customer within 24 h reuses the old verdict; only the first 1,000 characters are sent;
  a message within BURST_SECONDS of the last call about the same customer is part of the same burst: no new call.
- only the first message: a customer whose messages already wait (or whose flow / follow-up exists) never reaches here.
Kept: ids, a hash, the verdict and a time -- never the customer's words.
"""
import hashlib
import logging

from . import secretary, vntime

log = logging.getLogger(__name__)

PER_CUSTOMER_DAILY = 5
PER_BROKER_DAILY = 200
CACHE_SECONDS = 24 * 3600
BURST_SECONDS = 60
KEEP_SECONDS = 2 * 86400


def ensure(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS business_intent_log ("
                 " id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL, chat_id INTEGER NOT NULL,"
                 " text_hash TEXT NOT NULL, verdict INTEGER, vn_day TEXT NOT NULL, at REAL NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS business_intent_log_chat ON business_intent_log(broker_id, chat_id, at)")


def purge(now, path=None):
    """LEGALSEC 15/12 (Khanh): the log is cleared after KEEP_SECONDS even when no new message comes (the privacy
    policy says 2 days).  Called by secretary.purge_old from the periodic sweep.  -> rows removed."""
    from contextlib import closing
    from .core import connect
    with closing(connect(path)) as conn:
        ensure(conn)
        n = conn.execute("DELETE FROM business_intent_log WHERE at<?", (now - KEEP_SECONDS,)).rowcount
        conn.commit()
    return n


def _hash(text):
    cut = " ".join(str(text or "").split()).lower()[:1000]
    return hashlib.sha256(cut.encode("utf-8")).hexdigest()[:32]


def _day(now):
    return vntime.from_ts(now).strftime("%Y-%m-%d")


def decide(row, info, text, now, path=None):
    """-> True (rental ask) / False (not) / None (no AI verdict: the caller uses the text reader).  Never raises."""
    try:
        return _decide(row, info, text, now, path)
    except Exception:
        log.exception("secretary aigate failed")      # never the text
        return None


def _decide(row, info, text, now, path):
    from . import secretary_auto, secretary_notice
    broker_id, chat_id = row["broker_id"], info["chat_id"]
    digest = _hash(text)
    day = _day(now)
    secretary._run("DELETE FROM business_intent_log WHERE at<?", (now - KEEP_SECONDS,), path)
    logs = secretary._rows("SELECT * FROM business_intent_log WHERE broker_id=? AND chat_id=? ORDER BY at DESC",
                           (broker_id, chat_id), path)
    for entry in logs:
        if entry["text_hash"] == digest and entry["verdict"] is not None and now - entry["at"] < CACHE_SECONDS:
            return bool(entry["verdict"])                       # the same words, the same customer: the old verdict
    if logs and now - logs[0]["at"] < BURST_SECONDS:
        last = logs[0]["verdict"]
        return True if last else None                           # one burst = one call; a "no" lets the rules look again
    if sum(1 for entry in logs if entry["vn_day"] == day) >= PER_CUSTOMER_DAILY:
        secretary_notice.note(broker_id, chat_id, info.get("name"), "too_many", now, path)
        return None
    if not secretary_auto.ai_allowed(broker_id, module=secretary_auto.INTENT_MODULE):
        secretary_notice.note_ai_cap(broker_id, now, path)
        return None
    from ai import ai_budget, sec_intent_ai
    with ai_budget.acting_as(broker_id, "broker"):
        verdict = sec_intent_ai.classify(text)
    secretary._run("INSERT INTO business_intent_log (broker_id, chat_id, text_hash, verdict, vn_day, at)"
                   " VALUES (?,?,?,?,?,?)",
                   (broker_id, chat_id, digest, None if verdict is None else int(verdict), day, now), path)
    return verdict
