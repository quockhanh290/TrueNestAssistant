"""S5 + S12 acceptance harness (5/11/2026). Spec: .coord/clientbot/s5-s12-spec.md

ACCEPTANCE FILES (rule R21): written by the coordinator before any code. Codex must not edit, rename, skip or xfail
anything in this folder; make the tests pass by changing product code only.

Builds on the S9 / CB3 / CONTACTLOG worlds (temporary SQLite file, fake bot, fixed clock Tuesday 3/11/2026 08:00 Vietnam
time, brokers Linh L, Tuan T, Mai M, Hung H). Renter name in the world is "Nguyễn Thị Hoa": the broker sees only the
short name "Nguyễn" (first word, same rule as the S9 broker summary).

DATA CONTRACT the tests read (fixed here, spec section 4):
- GET /api/renter/contacts/{request}: body gains "ended": bool (request is closed or expired).
- GET /api/renter/kept/{request} (role renter) -> 200 {"request", "status": "open|proposed|chosen|closed|expired",
  "choice": null|"keep"|"drop", "homes": [{"title": str, "gone": bool, "verdict": null|liked|disliked|may_close|not_viewed}]}
  homes is [] when choice == "drop" or the request is not ended. 404 unknown or not yours, 401 no session.
- POST /api/renter/kept/{request} body {"choice": "keep"|"drop"} -> 200 {"choice": ...}; 409 while the request is open;
  400 for another word; the same function the bot buttons call.
- Renter notice kind "notice:keep_ask": two callback buttons, FIRST = keep, SECOND = drop.
- Broker notice: one text with the short renter name; closed says "đóng", expired says "hết hạn".
"""
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s9", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from s9_harness import (CONTACT, L, M, NAMES, PHONES, RENTER_TG, SLOTS, T, Tapper, answer_all, app,  # noqa: E402,F401
                        at_ask, booked_at, buttons, callbacks, confirm, homes, markup_buttons, need, page_ok, phone,
                        pick_homes, post, post_times, prod, rw, sent_texts, stage, vn_ts)
from cb3_harness import H, OTHER_TG, broker_key, page_of, leaks  # noqa: E402,F401
from contactlog_harness import cancel_visit, contacts_ok, rebook, row_of, rows  # noqa: E402,F401

KEPT = "/api/renter/kept/"
SHORT = "Nguyễn"                      # what a broker may see of the renter's name
FULL = "Thị Hoa"                      # what a broker may never see in these notices


def client_row(rw, rid, uid):
    """The broker's client card made when the broker confirmed (intent.client_id)."""
    cid = rw.intent(rid, uid)["client_id"]
    assert cid, "control: the confirm made a client card"
    found = rw.q("SELECT * FROM clients WHERE id=?", cid)
    assert len(found) == 1
    return found[0]


def holds_number(row, number=CONTACT):
    return number in json.dumps(dict(row), ensure_ascii=False, default=str)


def end_closed(rw, rid):
    assert rw.rules.close_request_for(RENTER_TG, rid, rw.clock.t) == "closed"


def end_expired(rw, rid, days=9):
    rw.at(days, 12)
    assert rw.renter.expire_requests(now=rw.clock.t) >= 1
    assert rw.rr(rid)["status"] == "expired"


def broker_texts(bot, uid):
    return sent_texts(bot, uid)


def about_renter(bot, uid):
    """Texts to a broker that name the renter (the S12 notice; no other broker text carries her name)."""
    return [t for t in broker_texts(bot, uid) if SHORT in t and "căn của" not in t]   # the S9 summary also names her


def run_all(rw):
    """One renter tick (plans and sends notices to the renter), then the broker sender; returns (renter bot, broker bot)."""
    rbot = rw.tick()
    bbot = rw.deliver()
    return rbot, bbot


def keep_asks(rw, rbot):
    """Delivered renter messages that carry exactly two callback buttons (the keep question)."""
    return [c for c in rw.told_calls(rbot) if len(callbacks(c)) == 2]


def get_kept(app, rid, uid=RENTER_TG):
    return app.call("GET", KEPT + rid, uid=uid)


def kept_ok(app, rid):
    status, body = get_kept(app, rid)
    assert status == 200, (status, body)
    return body


def answer_keep(app, rid, choice, uid=RENTER_TG):
    return app.call("POST", KEPT + rid, uid=uid, body={"choice": choice})


def titles(app, rid, uid_name):
    """Home titles of one broker as the contacts list shows them (read while the request is still open)."""
    return [h["title"] for h in row_of(contacts_ok(app, rid), uid_name)["homes"]]
