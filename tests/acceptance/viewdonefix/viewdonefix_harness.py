"""VIEWDONEFIX acceptance harness (07/11/2026). Spec: .coord/viewdonefix/spec.md

ACCEPTANCE FILES (rule R21): written before any code. Do not edit, rename, skip or xfail anything in this folder; make
the tests pass by changing product code only.

Reuses the VIEWDONE world unchanged (tests/acceptance/viewdone/viewdone_harness.py): one fixed clock, broker Linh L,
booked() = the renter's day 1 09:00 viewing with two of Linh's homes, answer() = the renter's S9 answers on the web.

Defect (owner's phone, run11 part A): a viewing the renter answered in S9 ("Ưng") stays in the "awaiting feedback"
group of /api/viewings and of the mini app /v2/viewings, where the row says "đã qua giờ hẹn" / "Chưa có kết quả" and
offers "Khách không đến", while the shared state says done ("Đã xem").
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_VD = str(_HERE.parent / "viewdone")
if _VD not in sys.path:
    sys.path.insert(0, _VD)

from viewdone_harness import *  # noqa: E402,F401,F403
from viewdone_harness import (BROKER_TOKEN, HOUR, L, SLOTS, after, answer, app, booked,  # noqa: E402,F401
                              bot_viewings_text, broker_viewing, label_of, phone, prod, rw)
from cb3_harness import vn_ts  # noqa: E402,F401

DONE = "Đã xem"
AWAIT_SECTION = "Chưa ghi kết quả"


def past_scope(app, uid=L):
    """GET /api/viewings?scope=past -> (viewings[], awaiting_feedback[])."""
    status, body = app.call("GET", "/api/viewings?scope=past", uid=uid, token=BROKER_TOKEN)
    assert status == 200, (status, body)
    return body["viewings"], body["awaiting_feedback"]


def all_scope(app, uid=L):
    status, body = app.call("GET", "/api/viewings?scope=all", uid=uid, token=BROKER_TOKEN)
    assert status == 200, (status, body)
    return body["viewings"], body["awaiting_feedback"]


def ids(items):
    return [v.get("id") for v in items]


def one(items, vid):
    found = [v for v in items if v.get("id") == vid]
    assert len(found) == 1, f"listed once: {vid} in {ids(items)}"
    return found[0]


def bot_key(ts):
    """The part of a bot /viewings line that names this hour: 'd/m lúc HH:MM' (feat_viewings._fmt_sched)."""
    d = prod("db.vntime").from_ts(ts)
    return f"{d.day}/{d.month} lúc {d.strftime('%H:%M')}"


def bot_lines(rw, uid=L):
    """Numbered viewing lines of the bot /viewings list."""
    text = bot_viewings_text(rw, uid)
    return [x for x in text.splitlines() if x[:1].isdigit() and ". " in x[:4]]


def three_viewings(app, rw):
    """A = renter-bot viewing day 1 09:00, answered by the renter ("liked" + "not_viewed");
    B = booked by hand day 1 14:00, over, never answered; C = booked by hand day 2 11:00, still ahead.
    Clock ends at day 1 15:01. Returns (s, a_id, b_id, c_id)."""
    s = booked(app, rw)
    rw.at(0, 12)
    b = broker_viewing(rw, s, SLOTS[2])
    c = broker_viewing(rw, s, vn_ts(2, 11))
    answer(app, s, ["liked", "not_viewed"])
    rw.clock.t = SLOTS[2] + HOUR + 60
    return s, s.viewing_id, b, c
