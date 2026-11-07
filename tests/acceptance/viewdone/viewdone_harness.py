"""VIEWDONE acceptance harness (07/11/2026). Spec: .coord/viewdone/spec.md

ACCEPTANCE FILES (rule R21): written by the coordinator before any code. Codex must not edit, rename, skip or xfail
anything in this folder; make the tests pass by changing product code only.

Builds on the S5S12 / S9 / CB3 / CONTACTLOG worlds: temporary SQLite file, fake bots, real threaded HTTP server, ONE fixed
clock (rw.clock.t, Tuesday 3/11/2026 08:00 Vietnam time at start), brokers Linh L, Tuan T, Mai M, Hung H. booked_at()
books broker L for SLOTS[0] = day 1 09:00 with L's two homes. Nothing sleeps; time moves with rw.at(days, hour, minute).

DATA CONTRACT the tests read (fixed here, spec section 4):
- GET /api/renter/contacts/{request}: every item gains "held": bool, and "state" is one of
  active | pending | cancelled | viewed | past | closed (spec section 2 says which wins).
- GET /api/client/{client} (broker): every viewings[] entry gains "state": scheduled | pending | done | cancelled | past;
  "status" stays the stored column; "status_label" is the label of "state". "viewed_listings" also lists the homes the
  renter answered in S9 with a verdict other than not_viewed (one entry per home, no duplicates).
- Bot client card (feat_clients._client_detail_text): the same state and the same seen count as the web card.
- Renter texts (GET /api/renter/schedule-texts/{lang}): new keys contacts_viewed, contacts_past, contacts_closed, five
  languages, no placeholder.
"""
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s5s12", "s9", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from s5s12_harness import (CONTACT, L, NAMES, RENTER_TG, SLOTS, T, app, booked_at, cancel_visit,  # noqa: E402,F401
                           client_row, confirm, contacts_ok, end_closed, end_expired, holds_number, homes, page_ok,
                           phone, post, prod, row_of, rw, sent_texts)
from cb3_harness import BROKER_TOKEN  # noqa: E402,F401

CLIENT = "/api/client/"
CONTACT_STATES = ("active", "pending", "cancelled", "viewed", "past", "closed")
VIEWING_STATES = ("scheduled", "pending", "done", "cancelled", "past")
NEW_KEYS = ("contacts_viewed", "contacts_past", "contacts_closed")
HOUR = 3600


# ---- the viewing -------------------------------------------------------------------------------------------------------

def booked(app, rw, **kw):
    """Linh confirmed the renter's day 1 09:00 hour; two homes of Linh in the viewing."""
    s = booked_at(app, rw, **kw)
    assert s.slot == SLOTS[0], "harness: the default viewing is day 1 09:00"
    return s


def after(s, seconds):
    """Put the clock this many seconds after the booked hour."""
    s.rw.clock.t = s.slot + seconds
    return s.rw.clock.t


def answer(app, s, verdicts):
    """The renter answers S9 on the web for the homes of the viewing, in page order. verdicts: list of verdict codes
    (None = leave that home unanswered). The S9 page opens one hour after the booked hour."""
    if s.rw.clock.t < s.slot + HOUR:
        after(s, HOUR + 60)
    keys = [h["key"] for h in homes(page_ok(app, s.rid))]
    assert len(keys) == len(verdicts), f"harness: {len(keys)} homes on the page, {len(verdicts)} answers given"
    for key, verdict in zip(keys, verdicts):
        if verdict is None:
            continue
        reason = "renter_busy" if verdict == "not_viewed" else None
        status, body = post(app, s.rid, key, verdict, reason=reason)
        assert status == 200, (status, body)


# ---- the renter's contacts page -----------------------------------------------------------------------------------------

def contact_row(app, s, uid=L):
    return row_of(contacts_ok(app, s.rid), NAMES[uid])


def texts(app, lang):
    status, body = app.call("GET", "/api/renter/schedule-texts/" + lang)
    assert status == 200, (status, body)
    return body["texts"]


# ---- the broker's client card ---------------------------------------------------------------------------------------------

def card_id(rw, s, uid=L):
    return client_row(rw, s.rid, uid)["id"]


def web_card(app, rw, s, uid=L):
    status, body = app.call("GET", CLIENT + card_id(rw, s, uid), uid=uid, token=BROKER_TOKEN)
    assert status == 200, (status, body)
    return body


def web_viewing(card, s):
    found = [v for v in card.get("viewings") or [] if v.get("id") == s.viewing_id]
    assert len(found) == 1, f"the card lists the viewing once: {[v.get('id') for v in card.get('viewings') or []]}"
    return found[0]


def seen_ids(card):
    return [x.get("id") if isinstance(x, dict) else x for x in card.get("viewed_listings") or []]


def bot_card(rw, s, uid=L):
    """The bot's client card text, read through the same function the bot screens use."""
    rw.bind()
    fc = prod("feat_clients")
    c = prod("db").get_client(card_id(rw, s, uid), broker_id=uid)
    assert c, "control: the card exists"
    return fc._client_detail_text(c, fc.get_pronoun(uid))


def bot_seen_numbers(text):
    """Numbers on the bot card lines that count homes sent/seen (the line names "xem" and is not the viewing line)."""
    out = []
    for line in text.splitlines():
        low = line.lower()
        if "xem" in low and "lịch" not in low:
            out += [int(n) for n in re.findall(r"\d+", line)]
    return out


def dumps(value):
    return json.dumps(value, ensure_ascii=False, default=str)
