"""DEAL30 acceptance harness (07/11/2026). Spec: .coord/deal30/spec.md

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the GROUPB harness (temporary SQLite file per test, fake bot, real bot.on_callback, real threaded HTTP
server in demo mode, feat_reminders.reminder_tick with an explicit Vietnam clock).
New product functions are reached only through need()/prod(): a missing one is an AssertionError, not an ImportError.

What the harness writes directly (state that exists before DEAL30, rule R9): a TrueNest renter request, its booked
contact intent with contact_released_at, the client row the broker got, the viewing and the shortlist rows. These are
the rows renter_schedule.confirm (renter_schedule.py:378-438) leaves behind; going through the whole CB3 booking
would test CB3, not DEAL30.

DATA CONTRACT (fixed by the gate in spec.md section 1; owner approved the behaviour, not the names):
- db.settings.get(key) / db.settings.set(key, value, actor) (ADMINCFG). Keys: TRUENEST_FEE_ENABLED, TRUENEST_FEE_RATE,
  PAYMENT_BANK, PAYMENT_MOMO.
- Keys (ADMINCFG spec.md:47-49): TRUENEST_FEE_ENABLED, TRUENEST_FEE_RATE, PAYMENT_BANK, PAYMENT_MOMO.
- deal dict fields: source ("truenest"|"own"), renter_request_id, fee_rate, fee_vnd, fee_reason.
- write_core.record_deal(...)["enqueue_deal_fee_instructions"]; POST /api/deals -> "fee": null or
  {"platform_fee_vnd", "rate", ...}.
- PUT /api/listing/{id}/status -> "ask_renter": [{"request_id", "name"}].
- db.deal_outcome: rented_by_candidates, answer_rented_by, record_happened, record_listing_outcome,
  listing_outcomes, silence_flag, silence_events (items carry answered_late), review_flags. Callback data: dov:y:{viewing}, dol:{outcome}:{viewing}:{i}, deal:tn:{viewing}:{i}, dlr: (rented by).
- renter_text kinds deal_check_ask {home}, deal_check_deposited, deal_check_negotiating, deal_check_not_renting,
  deal_check_thanks; renter notice kind notice:deal_check; renter_deal_check.record_answer.
"""
import datetime as dt
import importlib
import json
import pathlib
import sqlite3
import sys
import time
import uuid
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "groupb"))

from core import config  # noqa: E402
import db  # noqa: E402
from db import vntime  # noqa: E402
from gb_harness import (OTHER, OWNER, Harness, buttons, labels, to_user)  # noqa: E402,F401

ADMIN = 7799
RENTER_TG = 88007001
RENTER_NAME = "Hoa Renter"
COMMISSION = 10_000_000
BANK = "DEAL30BANK 0011223344"
MOMO = "DEAL30MOMO 0909000111"
DAY = (2026, 11, 10)            # a fixed Tuesday: the fake clock starts here at 08:00 Vietnam time


def prod(name):
    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise AssertionError(f"product module {name} is not importable yet: {exc}")


def need(modname, attr):
    mod = prod(modname)
    if not hasattr(mod, attr):
        raise AssertionError(f"{modname}.{attr} does not exist yet")
    return getattr(mod, attr)


def at(hour, minute=0, day=DAY, plus_days=0):
    d = dt.date(*day) + dt.timedelta(days=plus_days)
    return dt.datetime(d.year, d.month, d.day, hour, minute, tzinfo=vntime.VN_TZ)


def setting(key, value):
    """Write one setting through the ADMINCFG store (coordinator note 07/11: no env var)."""
    result = need("db.settings", "set")(key, value, ADMIN)
    assert need("db.settings", "get")(key) == value, f"settings.set({key!r}) did not stick: {result!r}"


def fee_on(rate=0.30):
    setting("TRUENEST_FEE_ENABLED", True)
    setting("TRUENEST_FEE_RATE", rate)
    setting("PAYMENT_BANK", BANK)
    setting("PAYMENT_MOMO", MOMO)


class Clock:
    """ONE fake clock for the whole test (G10, R12): time.time (hence db.core._now and every module that imported
    _now) and db.vntime.now read it. Starts on DAY 08:00 Vietnam time; never the host date."""

    def __init__(self, start):
        self.ts = float(start.timestamp())

    def __call__(self):
        return self.ts

    def set(self, when):
        self.ts = float(when.timestamp() if hasattr(when, "timestamp") else when)

    def advance(self, seconds):
        self.ts += seconds


@pytest.fixture
def h(monkeypatch, tmp_path):
    clock = Clock(at(8, 0))
    monkeypatch.setattr(time, "time", clock)
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock(), vntime.VN_TZ))
    # VIEWFUTURE (02/12): results are refused before the appointment. Older DEAL30 tests answer a 10:00 viewing at the
    # 08:00 start of the fake clock, so the guard is off here; tests/test_viewfuture_02_12.py turns it back on.
    from db import viewings as _viewing_rules
    monkeypatch.setattr(_viewing_rules, "RESULT_EARLY_GRACE_S", 10 ** 9)
    harness = Harness(monkeypatch, tmp_path)
    harness.clock = clock
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    harness.broker(ADMIN, "anh", "pro")
    harness.broker(OTHER, "chị", "pro")
    yield harness
    harness.close()


def _conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def truenest_renter(h, listing_ids, *, broker=OWNER, released_at=None, viewing_at=None,
                    name=RENTER_NAME, tg=RENTER_TG, lang="en"):
    """A TrueNest renter whose contact the broker received (state after renter_schedule.confirm).
    released_at defaults to 3 days before the fake clock; the viewing defaults to one day after the release.

    Returns dict(request_id, client_id, viewing_id)."""
    import db.renter as renter
    renter.migrate()
    now = time.time()
    released_at = now - 3 * 86400 if released_at is None else released_at
    viewing_ts = int(viewing_at.timestamp()) if viewing_at is not None else int(released_at + 86400)
    rid = "rr:" + uuid.uuid4().hex[:12]
    cid = db.create_client(broker, name=name, phone="0977000111", status="new")
    vid = db.create_viewing(broker, client_id=cid, client_name=name, listing_id=listing_ids[0],
                            listing_ids=list(listing_ids), scheduled_at=viewing_ts)
    with closing(_conn()) as conn:
        conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                     " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                     (rid, tg, name, "0977000111", lang, "chosen", released_at - 3600,
                      released_at + 7 * 86400, "phone"))
        conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at, slot_at,"
                     " viewing_id, client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                     (rid, broker, "booked", released_at - 1800, viewing_ts, vid, cid, released_at, released_at))
        for lid in listing_ids:
            conn.execute("INSERT INTO renter_shortlist (request_id, broker_id, listing_id, created_at)"
                         " VALUES (?,?,?,?)", (rid, broker, lid, released_at - 2400))
        conn.commit()
    return {"request_id": rid, "client_id": cid, "viewing_id": vid}


def record(h, broker=OWNER, **kw):
    from listings import write_core
    kw.setdefault("commission_vnd", COMMISSION)
    result = write_core.record_deal(broker, **kw)
    assert result.get("ok"), f"setup: record_deal refused: {result!r}"
    return result, db.get_deal(result["deal_id"])


def tick(h, when):
    """One reminder tick at Vietnam time `when`; returns the messages sent to OWNER."""
    import asyncio
    from reminders import feat_reminders
    h.clock.set(when)
    cursor = len(h.outbox)
    asyncio.run(feat_reminders.reminder_tick(h.ctx(0), now=when))
    return to_user(h.outbox[cursor:])


def set_clock(h, when):
    h.clock.set(when)


def callbacks(entry):
    return [getattr(b, "callback_data", "") or "" for b in buttons(entry)]


def with_prefix(entries, prefix):
    return [e for e in entries if any(c.startswith(prefix) for c in callbacks(e))]


def renter_rows(kind=None):
    with closing(_conn()) as conn:
        rows = [dict(r) for r in conn.execute("SELECT * FROM renter_message_queue ORDER BY created_at, id")]
    return [r for r in rows if kind is None or r["kind"] == kind]
