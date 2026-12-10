"""RFREE (Khanh 09/12): the renter's free "Anything else?" text.

Stored ONLY in parsed_fields["free_text"] (max 500 characters, cut here); the broker side never gets the text: the
virtual client row drops it (db.renter.sync_virtual_client), the brokers see only the fixed wish labels of
softreq (9 keys) that the reading found.  Never a hard filter: a field is taken only when the reader is sure
(pets "allowed", furnishing), a softreq wish adds/subtracts the same +3 / -8 as a chip (after the agent answers),
everything else is only stored.

judge() order: rules (override phrase, fixed off-topic classes) -> AI reading (one renter call; over the daily
cap or no key = no AI, the text is still saved and the rule extraction of softreq is used) -> verdict."""

from __future__ import annotations

import re

from db import softreq
from moderation import offtopic

MAX_CHARS = 500
FIELD = "free_text"
KEYS_FIELD = "free_text_keys"
MAPPED_FIELDS = ("pets", "furnishing")


def clean(value):
    """The text as stored: strings only, phone numbers removed, whitespace folded, cut at 500 characters."""
    if not isinstance(value, str):
        return ""
    text, _removed, _bare = offtopic.strip_phones(value)
    return " ".join(text.split())[:MAX_CHARS]


# "домашних животных" = pets; the shared off-topic rules read "домашн" as homework (measured 09/12: refused a relevant line)
_RU_PETS = re.compile(r"домашн\w*\s+(?:животн|питом)", re.I)


def rule_verdict(text):
    """'override' (an instruction to the system), 'offtopic', or None.  Pure rules, no AI."""
    if offtopic.has_override_phrase(text):
        return "override"
    if _RU_PETS.search(text):
        return None
    return "offtopic" if offtopic.classify(text) in ("offtopic", "others_data") else None


# words of a home wish that the shared rent words miss (the approved hint's own examples: balcony, pet, sunny)
_HOME_WORDS = re.compile(
    r"ban công|balcon|sân thượng|terrace|nắng|sunny|sunlight|ánh sáng|yên tĩnh|quiet|thoáng|view|hướng|"
    r"chó|mèo|thú cưng|dog|cat|pets?|nội thất|furnish|bếp|kitchen|máy giặt|washing|gara|parking|"
    r"thang máy|elevator|lift|tầng|floor|giá|price|budget|ngân sách|gần|near|an ninh|security", re.I)
_SPLIT = re.compile(r"[.!?;,\n]+")


def has_valid_part(text):
    """True when, after dropping every part the rules refuse, something about the home is left (a softreq wish or a
    word of the home / place / contract).  Rules only, no AI call: the AI path says offtopic only when NOTHING in the
    text is about the home, so a mixed text is always a rules refusal (RFREE 10/12)."""
    for part in _SPLIT.split(text or ""):
        part = part.strip()
        if len(part) < 3 or rule_verdict(part):
            continue
        if softreq.extract_keys(part) or offtopic._RENT_WORDS.search(part) or _HOME_WORDS.search(part):
            return True
    return False


def judge(text, tg_id, *, ai_read=None, lang=None):
    """{"verdict": "ok"|"offtopic", "reason", "keys": [...], "fields": {pets/furnishing}, "ai": bool}.

    `ai_read(text)` is the reader (default ai.free_text_ai.read); it runs as this renter so the daily cap counts."""
    text = clean(text)
    out = {"verdict": "ok", "reason": "", "keys": [], "fields": {}, "ai": False}
    if not text:
        return out
    rule = rule_verdict(text)
    if rule:
        return dict(out, verdict="offtopic", reason=rule,
                    valid_part=(rule == "offtopic" and has_valid_part(text)))
    answer = None
    try:
        from ai import ai_budget
        reader = ai_read
        if reader is None:
            from ai import free_text_ai
            reader = free_text_ai.read
        with ai_budget.acting_as(tg_id, "renter", lang):
            answer = reader(text)
    except Exception:
        answer = None
    if answer is None:                       # cap reached / no key / failure: save, rule extraction only
        return dict(out, keys=softreq.extract_keys(text))
    if answer.get("offtopic"):
        return dict(out, verdict="offtopic", reason="ai", ai=True)
    keys = [k for k in softreq.KEYS if k in set(answer.get("softreq_keys") or []) | set(softreq.extract_keys(text))]
    fields = {k: answer[k] for k in MAPPED_FIELDS if answer.get(k)}
    return dict(out, keys=keys, fields=fields, ai=True)


def apply(fields, text, verdict, *, chips_set=()):
    """Write the stored shape into the parsed_fields dict `fields` (in place) and return it.
    `chips_set` = field names the renter set himself in the same save: a reading never overrides those."""
    if not text:
        for name in (FIELD, KEYS_FIELD):
            fields.pop(name, None)
        return fields
    fields[FIELD] = text
    fields[KEYS_FIELD] = list(verdict.get("keys") or [])
    for name, value in (verdict.get("fields") or {}).items():
        if name not in chips_set and not fields.get(name):
            fields[name] = value
    return fields
