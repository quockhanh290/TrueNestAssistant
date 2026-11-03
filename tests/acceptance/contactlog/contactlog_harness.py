"""CONTACTLOG acceptance harness (3/11/2026). Spec: .coord/clientbot/spec-contactlog.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the CB3 world (temporary SQLite file, fake bot, real threaded HTTP server, ONE fixed clock Tuesday 3/11/2026
08:00 Vietnam time, sample D with brokers Linh L, Tuan T, Mai M, Hung H) and on its headless-Chromium Phone (390 px).
Browser waits take their timeout from tests/ui_timeout.py through tests/conftest.py (install_playwright_timeout).
New product functions are reached only through need()/prod(): a missing one is an AssertionError in that test.

DATA CONTRACT the tests read (fixed by the gate; the owner approved the picture, not the field names):
- GET /api/renter/contacts/{request} (role renter) -> 200
  {"request": id, "count": n, "contact": the renter's OWN number/name, full text, or null,
   "channel": phone|zalo|whatsapp|telegram|null,
   "items": [{"key": broker offer key, "broker_name": str, "homes": [{"title": str}, ...],
              "slot_at": ts|null, "released_at": ts|null, "channel": str|null,
              "state": "active"|"pending"|"cancelled", "reopen_count": int}]}
  items: newest released_at first (null last). Errors {"error": code}: 401 no/bad initData, 404 unknown or not yours.
- GET /api/renter/schedule/{request} gains "share_with": [broker name, ...] (shortlisted brokers, sorted by name).
- DOM CONTRACT: see test_contactlog_ui.py, top of file.
"""
import pathlib
import re
import sys
from zoneinfo import ZoneInfo

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "cb3"))

from cb3_harness import (  # noqa: E402,F401
    BROKER_TOKEN, CONTACT, H, L, M, N1, NAMES, OTHER_TG, PHONES, RENTER_NAME, RENTER_TG, ROOT, SCHED, SLOTS, SALE_TOKEN,
    T, T0, VN, Phone, app, booked, broker_key, confirm, decline, get_times, home_keys, leaks, need, page_of, phone,
    pick_homes, post_times, prod, run, rw, slot_states, stage, vn_ts,
)
from reqedit_harness import sign_init_data  # noqa: E402,F401

CONTACTS = "/api/renter/contacts/"
STATES = ("active", "pending", "cancelled")

# Interface words the new screens need, served by GET /api/renter/schedule-texts/{lang} (renter_text.SCHEDULE_KINDS)
# in all five languages. Placeholders each text must keep are listed beside it.
TEXT_KEYS = {
    "contacts_title": (), "contacts_head": (), "contacts_count": (), "contacts_phone_note": ("{phone}",),
    "contacts_newest": (), "contacts_received": ("{at}",), "contacts_viewing": ("{when}",),
    "contacts_active": (), "contacts_pending": (), "contacts_cancelled": (), "contacts_kept": (),
    "contacts_reopened": ("{n}",), "contacts_hint": (), "contacts_empty_title": (), "contacts_empty_body": (),
    "contacts_error_title": (), "contacts_error_body": (), "contacts_retry": (), "contacts_session_title": (),
    "contacts_session_body": (), "contacts_close": (), "contacts_link": (), "btn_contacts": (),
    "schedule_share_note": ("{names}", "{contact}"),
}


def get_contacts(app, rid, uid=RENTER_TG, **kw):
    return app.call("GET", CONTACTS + rid, uid=uid, **kw)


def contacts_ok(app, rid, uid=RENTER_TG):
    status, body = get_contacts(app, rid, uid)
    assert status == 200, (status, body)
    for key in ("request", "count", "contact", "channel", "items"):
        assert key in body, f"{key} missing from the contacts answer"
    return body


def rows(body):
    return body["items"]


def row_of(body, name):
    found = [r for r in body["items"] if r["broker_name"] == name]
    assert len(found) == 1, (name, [r["broker_name"] for r in body["items"]])
    return found[0]


def cancel_visit(app, s, uid=L):
    """The renter cancels one booked visit from the schedule page (the real route)."""
    page = page_of(app, s.rid)
    status, body = app.call("POST", SCHED + s.rid + "/cancel", uid=RENTER_TG, body={"key": broker_key(page, NAMES[uid])})
    assert status == 200, (status, body)


def rebook(app, s):
    """The renter sends her hours again after a cancel: the broker is asked once more (reopen)."""
    status, body = post_times(app, s.rid, s.slots)
    assert status == 200, (status, body)


def start_hex(rid):
    return rid.split(":", 1)[1]


def vn_clock(ts):
    import datetime as dt
    return dt.datetime.fromtimestamp(ts, VN).strftime("%H:%M")
