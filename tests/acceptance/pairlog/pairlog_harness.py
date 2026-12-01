"""PAIRLOG acceptance harness (01/12/2026). Spec: docs/design/pairlog-spec-2026-12-01.md

ACCEPTANCE FILE: written by the gate before any code exists. Do not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the CB3 / CONTACTLOG / S9 worlds (temporary SQLite file, real threaded webapp server, one fixed clock Tuesday
3/11/2026 08:00 Vietnam time, brokers Linh L, Tuan T, Mai M, Hung H). Every step goes through a real product function or
route. The tests READ pair_events with plain SELECTs; they never INSERT into it. New product functions are reached only
through need()/prod(), so a missing one is an AssertionError inside the test, not an import error.
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing
from types import SimpleNamespace

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("s9", "contactlog", "cb3", "clientbot", "compare", "reqedit"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from s9_harness import (  # noqa: E402,F401
    CONTACT, DAY, HOUR, L, M, NAMES, PHONES, RENTER_TG, SLOTS, T, app, confirm, homes, need, page_ok, pick_homes, post,
    post_times, prod, rw, stage, vn_ts)
from cb3_harness import BROKER_TOKEN, RENTER_PHONE  # noqa: E402,F401
from contactlog_harness import cancel_visit, rebook  # noqa: E402,F401

DEBRIEF = "/api/renter/debrief/"
ADMIN = 77000999                   # the admin of this world (config.ADMIN_TELEGRAM_ID is patched to it)
TIMELINE = "/api/admin/timeline"
SECRET_NOTE = "ghi chu rieng 7319"
KINDS = ("home_picked", "home_unpicked", "broker_chosen", "times_sent", "times_updated", "invite_reopened",
         "invite_reminded", "invite_expired", "invite_closed", "viewing_confirmed", "contact_opened", "viewing_declined",
         "viewing_rescheduled", "viewing_cancelled", "viewing_closed", "home_rated", "broker_rated", "followup_answered",
         "deal_check_answered", "deal_created", "deal_cancelled", "listing_status_changed")
ACTORS = ("renter", "broker", "admin", "system")


@pytest.fixture(autouse=True)
def admin_id(monkeypatch):
    monkeypatch.setattr(prod("core.config"), "ADMIN_TELEGRAM_ID", ADMIN)
    return ADMIN


# ---- reading pair_events (SELECT only) -------------------------------------------------------------------------------

def has_table(rw):
    return bool(rw.q("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pair_events'"))


def events(rw, rid=None, broker=None, after=0):
    """Rows of pair_events (oldest first), optionally for one request / broker, newer than id `after`."""
    assert has_table(rw), "table pair_events is missing"
    rows = rw.q("SELECT * FROM pair_events WHERE id>? ORDER BY created_at, id", after)
    out = []
    for r in rows:
        if rid is not None and r["request_id"] != rid:
            continue
        if broker is not None and int(r["broker_id"]) != int(broker):
            continue
        out.append(r)
    return out


def last_id(rw):
    assert has_table(rw), "table pair_events is missing"
    rows = rw.q("SELECT MAX(id) AS m FROM pair_events")
    return int(rows[0]["m"] or 0) if rows else 0


def kinds(rows):
    return [r["kind"] for r in rows]


def detail(row):
    value = row["detail"]
    data = json.loads(value) if isinstance(value, str) and value else (value or {})
    assert isinstance(data, dict), f"detail must be a JSON object: {value!r}"
    return data


def step(rw, fn):
    """Run one user step; return what it returned and the pair_events rows it added (all pairs)."""
    before = last_id(rw)
    out = fn()
    return out, events(rw, after=before)


def only_pair(rows, rid, broker):
    return [r for r in rows if r["request_id"] == rid and int(r["broker_id"]) == int(broker)]


def check(row, kind, actor, listing_id="any", viewing_id="any"):
    assert row["kind"] == kind, (row["kind"], kind)
    assert row["actor"] == actor, (kind, row["actor"], actor)
    if listing_id != "any":
        assert row["listing_id"] == listing_id, (kind, row["listing_id"], listing_id)
    if viewing_id != "any":
        assert row["viewing_id"] == viewing_id, (kind, row["viewing_id"], viewing_id)
    assert row["source"] == "live", (kind, row["source"])
    assert row["created_at"], kind
    detail(row)


def phone_like_secrets():
    return tuple(PHONES.values()) + (CONTACT, RENTER_PHONE, SECRET_NOTE)


def leaks(text):
    return [s for s in phone_like_secrets() if s and s in text]


# ---- the world ---------------------------------------------------------------------------------------------------------

def listings_of(rw, rid, broker):
    rows = rw.shortlist(rid)
    found = [r["listing_id"] for r in rows if int(r["broker_id"]) == int(broker)]
    assert found, f"broker {broker} has no home in the shortlist of {rid}"
    return found


def staged(app, rw, uids=(L, T)):
    """Sample D; the renter ticks every home of these brokers and sends her free hours."""
    s = stage(app, rw, uids=uids)
    s.rw = rw
    s.homes = {uid: listings_of(rw, s.rid, uid) for uid in uids}
    return s


def do_confirm(app, rw, s, uid=L, slot=None):
    slot = s.slots[0] if slot is None else slot
    status, body = confirm(app, s.rid, uid, slot)
    assert status == 200, (status, body)
    s.slot = slot
    s.viewing_id = rw.intent(s.rid, uid)["viewing_id"]
    assert s.viewing_id, "the intent does not point at the viewing"
    return body


def booked_pair(app, rw, uids=(L, T), uid=L):
    s = staged(app, rw, uids=uids)
    do_confirm(app, rw, s, uid)
    return s


def after_visit(rw, s, uid=L, hours=2):
    """Move the clock to `hours` after this broker's booked hour."""
    rw.clock.t = rw.intent(s.rid, uid)["slot_at"] + hours * HOUR
    rw.bind()
    return rw.clock.t


def reschedule(rw, s, new_time, uid=L):
    rw.bind()
    out = need("listings.write_core", "reschedule_viewing")(uid, s.viewing_id, new_time, source="bot")
    assert out.get("ok"), out
    return out


def rate_home(app, s, verdict="liked", note=None, index=0, finish=False):
    """The renter answers one home of the viewing page (S9 route); finish=True is the web [Xong]."""
    home = homes(page_ok(app, s.rid))[index]
    body = {"home": home["key"], "verdict": verdict, "tags": ["bright"]}
    if note is not None:
        body["note"] = note
    if finish:
        body["finish"] = True
    status, out = app.call("POST", DEBRIEF + s.rid, uid=RENTER_TG, body=body)
    assert status == 200, (status, out)
    return home


def rate_all_homes(app, s):
    """Every home answered, the last one with [Xong]: the star question becomes due (B8)."""
    n = len(homes(page_ok(app, s.rid)))
    for i in range(n):
        rate_home(app, s, index=i, finish=(i == n - 1))
    return n


def rate_broker(rw, s, stars=4):
    rw.bind()
    body, status = need("renter.broker_review", "record_stars")(RENTER_TG, s.rid, s.viewing_id, stars, "web",
                                                                rw.clock.t, tags=())
    assert status in (200, 201), (status, body)
    return body


def deal_check(rw, s, listing_id, answer):
    rw.bind()
    out = need("renter.renter_deal_check", "record_answer")(RENTER_TG, s.rid, listing_id, answer)
    assert out.get("changed", True) is not False, out
    return out


def make_deal(rw, s, listing_id, uid=L):
    rw.bind()
    client_id = rw.intent(s.rid, uid)["client_id"]
    assert client_id, "confirm did not link the renter to a client of the broker"
    deal_id = need("db.deals", "create_deal")(uid, client_id=client_id, listing_id=listing_id, commission_vnd=5_000_000)
    assert deal_id, "create_deal refused"
    return deal_id


def mark_rented(rw, listing_id, uid=L):
    rw.bind()
    out = need("db.listing_rules", "change_listing_status")(uid, listing_id, "rented", source="bot")
    assert out.get("ok"), out
    return out


def scene(app, rw):
    """Sample D before the renter picks anything: (request id, scene tuple)."""
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    rid, mr, ids = rw.scene()
    return rid


def full_story(app, rw):
    """Pick, send hours, confirm, move the hour, visit, rate every home (with a private note on the first), rate the
    broker, deposited then not renting, the broker marks the home rented, then records the deal."""
    s = booked_pair(app, rw)
    lid = s.homes[L][0]
    reschedule(rw, s, vn_ts(1, 14))
    after_visit(rw, s)
    n = len(homes(page_ok(app, s.rid)))
    for i in range(n):
        rate_home(app, s, note=SECRET_NOTE if i == 0 else None, index=i, finish=(i == n - 1))
    rate_broker(rw, s)
    deal_check(rw, s, lid, "deposited")
    deal_check(rw, s, lid, "not_renting")
    mark_rented(rw, lid)
    s.deal_id = make_deal(rw, s, lid)
    s.lid, s.n_homes = lid, n
    return s


def timeline(**kw):
    return need("db.pair_events", "timeline")(**kw)


def admin_get(app, query, uid=ADMIN, signed=True):
    path = TIMELINE + ("?" + query if query else "")
    if not signed:
        return app.call("GET", path)
    return app.call("GET", path, uid=uid, token=BROKER_TOKEN)


def raw_conn(rw):
    return closing(sqlite3.connect(rw.path))


__all__ = [n for n in dir() if not n.startswith("__")] + ["SimpleNamespace"]
