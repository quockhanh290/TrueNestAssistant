"""HOIAN round 0b helpers for the owner decisions of 23/10/2026.

Written by the gate. Codex must not edit this file (R21).
Reuses hoian_harness (real bot router, real HTTP server). Adds only readers
for what the broker sees: the bot text without HTML tags, and every string
the mini app received, so the tests do not pin a JSON key name.
"""
import html
import re

import db
from hoian_harness import PHONE, bot_paste, fold
from parity_helpers import web_call

PRONOUN = "chị"


# Cập nhật 17/11 theo V6.5 981e8846: địa danh đứng riêng -> các phường trong 5 km (đo 17/11).
LANDMARK_5KM = {
    "An Thượng": ["Ngũ Hành Sơn", "Hòa Xuân"],
    "Bạch Đằng": ["Hải Châu", "Hòa Cường", "An Hải", "Thanh Khê", "An Khê", "Sơn Trà"],
}


def decided_text(place):
    # Client name "Anh Minh" on purpose: the broker's pronoun is "chị", so a
    # sentence saying "anh" is the hardcoded pronoun, not the broker's.
    return f"Anh Minh {PHONE} cần thuê 2PN ở {place} dưới 10tr"


def plain(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or ""))


def strings(value):
    """Every string inside a JSON body."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)


def uses_pronoun(sentence, pronoun=PRONOUN):
    low = sentence.lower()
    other = "anh" if pronoun == "chị" else "chị"
    return (re.search(r"(?<!\w)" + pronoun + r"(?!\w)", low) is not None
            and re.search(r"(?<!\w)" + other + r"(?!\w)", low) is None)


def note_lines(text, place):
    """Lines of a bot message that name the place."""
    return [line.strip() for line in plain(text).splitlines() if fold(place) in fold(line)]


def web_notes(bodies, place, typed_text):
    """Strings the mini app received that name the place, minus echoes of the input."""
    out = []
    for body in bodies:
        for s in strings(body):
            if s.strip() == typed_text.strip() or s.strip() == place:
                continue
            if fold(place) in fold(s):
                out.append(s.strip())
    return out


def set_pronoun(uid, pronoun=PRONOUN):
    db.get_or_create_broker(uid, "hd%d" % uid, "Hoi An Decided")
    db.update_broker(uid, pronoun=pronoun)


def bot_paste_decided(uid, text, monkeypatch):
    set_pronoun(uid)
    return bot_paste(uid, text, monkeypatch)


def web_paste_decided(uid, text):
    """Mini app paste box: parse route, then create with what it read.

    Returns (parse_body, create_status, create_body)."""
    set_pronoun(uid)
    status, parsed = web_call("POST", "/api/clients/parse", {"text": text}, uid)
    assert status == 200, parsed
    fields = parsed.get("fields") or {}
    req = fields.get("requirements") or {}
    payload = {"name": fields.get("name") or "Minh", "phone": fields.get("phone") or ""}
    for key in ("district", "ward"):   # the only area keys POST /api/clients takes
        if req.get(key):
            payload[key] = req[key]
    # Cập nhật 17/11 theo V6.1 8e5e6d7a / V6.5 981e8846: khách nhiều khu (accepted_areas) được form
    # mini app gửi kèm khi không có quận (webapp/static/v2/pages-forms.js:794); harness làm y như vậy.
    if req.get("accepted_areas") and not req.get("district"):
        payload["accepted_areas"] = list(req["accepted_areas"])
    # Gate round 1 (23/10 MATCHFIX B2, merged after round 0): a client with no
    # area, budget or bedroom count gets a criteria request instead of listings
    # (db/matching.client_is_matchable). Send the bedrooms and budget the parse
    # route read, as the bot paste saves them, so a client saved without an area
    # filter stays matchable. The criterion of every test is unchanged.
    if req.get("bedrooms") not in (None, ""):
        payload["bedrooms"] = req["bedrooms"]
    if req.get("max_price") not in (None, ""):
        payload["budget_max"] = req["max_price"]
    status, created = web_call("POST", "/api/clients", payload, uid)
    return parsed, status, created
