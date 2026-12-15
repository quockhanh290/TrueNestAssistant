"""RENEWMG 14/12 (Khanh duyet 14/12): the broker is reminded 30 and 7 days before a rental deal's lease ends, also when
the renter has no Telegram. Buttons «Khach o tiep — gia han» (the existing months flow) and «Khach don di»."""
import datetime as dt
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_renewal, notify, vntime  # noqa: E402
from deal30_harness import (OTHER, OWNER, RENTER_TG, fee_on, h, record, setting,  # noqa: E402,F401
                            truenest_renter)

M = 1_000_000
NT = deal_renewal.REMIND_NTYPE


@pytest.fixture(autouse=True)
def _rent_basis(h):
    setting("TRUENEST_FEE_ON_RENT", True)          # an empty commission is accepted (NOCOMM 13/12)


def _ts(y, m, d, hour=9, minute=0):
    return vntime.to_ts(dt.datetime(y, m, d, hour, minute))


def _own(h, **kw):
    """A deal of a client WITHOUT Telegram (no renter_request_id): lease 12 months from 10/11/2026 by default."""
    cid = db.create_client(OWNER, name="Khach Rieng", phone="0911222333", status="new")
    kw.setdefault("move_in_date", "2026-11-10")
    kw.setdefault("lease_months", 12)
    kw.setdefault("rent_price_vnd", 9 * M)
    _r, deal = record(h, client_id=cid, listing_id=None, commission_vnd=None, **kw)
    assert deal["renter_request_id"] is None and deal["source"] == "own", deal
    return deal


def _rem(h, deal=None):
    rows = [dict(r, payload=json.loads(r["payload"])) for r in h.outbox_rows(NT)]
    return [r for r in rows if deal is None or r["payload"]["deal_id"] == deal["id"]]


def _unsent(h, deal=None):
    return [r for r in _rem(h, deal) if r["sent_at"] is None]


def _hex(deal):
    return deal["id"].split(":", 1)[1]


def _cbs(entry):
    return [b.callback_data for row in entry["markup"].inline_keyboard for b in row]


def _msgs(out, uid=OWNER):
    return [e for e in out if e.get("chat_id") == uid]


def _renewals(of):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return [r[0] for r in conn.execute("SELECT id FROM deals WHERE renewal_of=?", (of,))]


def _send_mark(h, ts):
    h.clock.set(ts)
    return _msgs(h.flush_outbox())


# ---------------------------------------------------------------- schedule

def test_30_and_7_day_marks_for_a_deal_without_telegram(h):
    deal = _own(h)
    rows = _unsent(h, deal)
    assert sorted((r["payload"]["days"], r["not_before"]) for r in rows) == [
        (7, _ts(2027, 11, 3)), (30, _ts(2027, 10, 11))]
    assert all(r["payload"]["broker_id"] == OWNER and r["payload"]["ends"] == "2027-11-10" for r in rows)


def test_truenest_deal_is_reminded_too(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toa Moi", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, commission_vnd=None)
    assert deal["source"] == "truenest"
    assert len(_unsent(h, deal)) == 2


def test_deal_without_any_lease_field_or_a_past_end_is_not_reminded(h):
    cid = db.create_client(OWNER, name="Khach Rieng", phone="0911222333", status="new")
    _r, deal = record(h, client_id=cid, listing_id=None, commission_vnd=None)
    assert _rem(h, deal) == []
    old = _own(h, move_in_date="2025-01-01", lease_months=6)       # ended 01/07/2025
    assert _rem(h, old) == []


def test_marks_already_past_are_not_queued(h):
    deal = _own(h, move_in_date="2026-11-01", lease_months=1)      # ends 01/12/2026: 30-day mark (01/11) is past
    assert [r["payload"]["days"] for r in _unsent(h, deal)] == [7]
    assert _unsent(h, deal)[0]["not_before"] == _ts(2026, 11, 24)


def test_editing_the_dates_moves_the_unsent_marks(h):
    deal = _own(h)
    db.deals.update_deal(deal["id"], OWNER, OWNER, "bot", lease_months=24)
    rows = _unsent(h, deal)
    assert len(rows) == 2 and len(_rem(h, deal)) == 2
    assert sorted((r["payload"]["days"], r["not_before"]) for r in rows) == [
        (7, _ts(2028, 11, 3)), (30, _ts(2028, 10, 11))]


def test_cancelling_or_deleting_the_deal_drops_the_marks(h):
    deal = _own(h)
    assert db.deals.cancel_deal(deal["id"], OWNER, OWNER, "bot") is True
    assert _unsent(h, deal) == []
    deal2 = _own(h, move_in_date="2026-11-11")
    assert len(_unsent(h, deal2)) == 2
    assert db.deals.delete_deal(deal2["id"]) is True
    assert _unsent(h, deal2) == []


def test_deleted_deal_sends_nothing_even_if_a_row_survived(h):
    deal = _own(h)
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("DELETE FROM deals WHERE id=?", (deal["id"],))
        conn.commit()
    assert _send_mark(h, _ts(2027, 10, 11, 10)) == []


def test_renewal_deal_is_reminded_by_its_own_end(h):
    deal = _own(h)
    h.tap(OWNER, f"rnw:{_hex(deal)}:y")
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    new_id = _renewals(deal["id"])[0]
    new = db.get_deal(new_id)
    assert (new["source"], new["fee_vnd"], new["move_in_date"], new["lease_months"]) == ("own", 0, "2027-11-10", 6)
    # ends 10/05/2028 -> marks 10/04 and 03/05/2028; the old deal keeps none
    assert sorted(r["not_before"] for r in _unsent(h, new)) == [_ts(2028, 4, 10), _ts(2028, 5, 3)]
    assert _unsent(h, deal) == []


# ---------------------------------------------------------------- sending

def test_reminder_goes_through_the_broker_bot_not_the_renter_bot(h):
    deal = _own(h)
    out = _send_mark(h, _ts(2027, 10, 11, 9, 5))
    assert len(out) == 1
    msg = out[0]
    assert msg["text"].startswith("⏰ Hợp đồng thuê của khách Khach Rieng sẽ hết hạn")
    assert "Khach Rieng" in msg["text"] and "10/11/2027" in msg["text"] and "còn 30 ngày" in msg["text"]
    assert _cbs(msg) == [f"rnw:{_hex(deal)}:y", f"rnw:{_hex(deal)}:o", f"rnw:{_hex(deal)}:u30"]
    assert [b.text for row in msg["markup"].inline_keyboard for b in row] == ["Khách ở tiếp — gia hạn", "Khách dọn đi", "Chưa chắc"]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:       # nothing for the renter lane
        try:
            n = conn.execute("SELECT COUNT(*) FROM renter_message_queue").fetchone()[0]
        except sqlite3.OperationalError:
            n = 0
    assert n == 0
    assert h.flush_outbox() == []                                 # the mark is consumed: no second send
    assert [r["payload"]["days"] for r in _unsent(h, deal)] == [7]


def test_a_mark_overtaken_by_the_next_one_is_not_sent_late(h):
    deal = _own(h)
    out = _send_mark(h, _ts(2027, 11, 3, 9, 5))            # the bot was down for the whole 30-day mark
    assert len(out) == 1 and "còn 7 ngày" in out[0]["text"]
    assert _unsent(h, deal) == []


def test_english_text(h):
    db.core.set_broker_ui_lang(OWNER, "en")
    _own(h)
    msg = _send_mark(h, _ts(2027, 11, 3, 9, 5))[0]
    assert msg["text"].endswith("ends around 10 Nov 2027 (7 days left). Is the client staying on? Tap below.")
    assert [b.text for row in msg["markup"].inline_keyboard for b in row] == [
        "Client is staying on — renew", "Client is moving out", "Not sure"]


def test_quiet_hours_push_the_reminder_to_06_00(h):
    deal = _own(h)
    # the broker keeps the default night preset 23:00-06:00; a mark that falls inside it waits until 06:00
    notify.set_quiet_hours(OWNER, {"mode": "night"})
    row = _unsent(h, deal)[0]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE outbox_notifications SET not_before=? WHERE id=?", (_ts(2027, 10, 11, 23, 30), row["id"]))
        conn.commit()
    assert _send_mark(h, _ts(2027, 10, 11, 23, 40)) == []
    held = [r for r in _unsent(h, deal) if r["id"] == row["id"]][0]
    assert held["not_before"] == _ts(2027, 10, 12, 6, 0)
    assert len(_send_mark(h, _ts(2027, 10, 12, 6, 1))) == 1


def test_quiet_hours_are_applied_when_the_row_is_queued(h):
    notify.set_quiet_hours(OWNER, {"mode": "custom", "start": "08:00", "end": "12:00"})
    deal = _own(h)
    assert min(r["not_before"] for r in _unsent(h, deal)) == _ts(2027, 10, 11, 12, 0)


# ---------------------------------------------------------------- buttons

def test_stay_button_opens_the_existing_months_flow_once(h):
    deal = _own(h)
    msg = _send_mark(h, _ts(2027, 10, 11, 9, 5))[0]
    out = _msgs(h.tap(OWNER, f"rnw:{_hex(deal)}:y"))
    asked = [e for e in out if e.get("markup") and any(c.startswith("rnw:") and c.endswith(":6") for c in _cbs(e))]
    assert len(asked) == 1 and "Gia hạn bao nhiêu tháng" in asked[0]["text"]
    h.tap(OWNER, f"rnw:{_hex(deal)}:y")                          # tapping again does not create anything
    assert _renewals(deal["id"]) == []
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")
    h.tap(OWNER, f"rnw:{_hex(deal)}:12")
    assert len(_renewals(deal["id"])) == 1
    again = _msgs(h.tap(OWNER, f"rnw:{_hex(deal)}:y"))            # after the renewal: status only
    assert "đã ghi gia hạn 6 tháng" in "\n".join(e.get("text") or "" for e in again)
    assert len(_renewals(deal["id"])) == 1


def test_stay_button_by_another_broker_is_refused(h):
    deal = _own(h)
    h.tap(OTHER, f"rnw:{_hex(deal)}:y")
    assert h.last_query.answers[-1]["show_alert"] is True
    h.tap(OTHER, f"rnw:{_hex(deal)}:o")
    assert h.last_query.answers[-1]["show_alert"] is True
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM deal_renewals").fetchone()[0] == 0
    assert len(_unsent(h, deal)) == 2


def test_moved_out_drops_the_remaining_marks(h):
    deal = _own(h)
    _send_mark(h, _ts(2027, 10, 11, 9, 5))
    out = _msgs(h.tap(OWNER, f"rnw:{_hex(deal)}:o"))
    assert "dọn đi" in "\n".join(e.get("text") or "" for e in out)
    assert _unsent(h, deal) == []
    assert _send_mark(h, _ts(2027, 11, 3, 9, 5)) == []
    h.tap(OWNER, f"rnw:{_hex(deal)}:6")                          # a later months tap does not renew it
    assert _renewals(deal["id"]) == []


def test_moved_out_after_renter_said_stay_is_a_mismatch(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toa Moi", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, commission_vnd=None)
    deal_renewal.record_renter_answer(RENTER_TG, deal["id"], "stay")
    h.tap(OWNER, f"rnw:{_hex(deal)}:o")
    assert [r["deal_id"] for r in deal_renewal.mismatches()] == [deal["id"]]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        kinds = [r[0] for r in conn.execute("SELECT kind FROM pair_events WHERE request_id=?", (tn["request_id"],))]
    assert "renewal_mismatch" in kinds


def test_renter_said_stay_and_broker_asked_means_no_7_day_reminder(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toa Moi", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, commission_vnd=None)
    assert len(_unsent(h, deal)) == 2
    deal_renewal.record_renter_answer(RENTER_TG, deal["id"], "stay")      # the months question is queued
    out = _send_mark(h, _ts(2027, 11, 3, 10))
    texts = "\n".join(e.get("text") or "" for e in out)
    assert "Gia hạn bao nhiêu tháng" in texts and "Khách dọn đi" not in texts
    assert not [e for e in out if e.get("markup") and any(c.endswith(":o") for c in _cbs(e))]


def test_renter_leaving_means_no_reminder(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toa Moi", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, commission_vnd=None)
    deal_renewal.record_renter_answer(RENTER_TG, deal["id"], "leave")
    assert _send_mark(h, _ts(2027, 11, 3, 10)) == []


def test_a_sent_mark_is_never_queued_again_by_a_later_edit(h):
    deal = _own(h)
    assert len(_send_mark(h, _ts(2027, 10, 11, 9, 5))) == 1
    db.deals.update_deal(deal["id"], OWNER, OWNER, "bot", notes="doi ghi chu")
    assert [r["payload"]["days"] for r in _unsent(h, deal)] == [7]
    assert len(_rem(h, deal)) == 2                                # one sent 30, one waiting 7


def _state(deal):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return conn.execute("SELECT COUNT(*) FROM deal_renewals WHERE deal_id=?", (deal["id"],)).fetchone()[0]


def test_not_sure_on_30_writes_nothing_and_7_still_comes(h):
    deal = _own(h)
    _send_mark(h, _ts(2027, 10, 11, 9, 5))
    out = _msgs(h.tap(OWNER, f"rnw:{_hex(deal)}:u30"))
    assert "em sẽ nhắc lại" in "\n".join(e.get("text") or "" for e in out)
    assert _state(deal) == 0 and _renewals(deal["id"]) == []
    assert [r["payload"]["days"] for r in _unsent(h, deal)] == [7]
    msg = _send_mark(h, _ts(2027, 11, 3, 9, 5))
    assert len(msg) == 1 and "còn 7 ngày" in msg[0]["text"]


def test_not_sure_on_7_queues_one_final_reminder_two_days_before(h):
    deal = _own(h)
    msg = _send_mark(h, _ts(2027, 11, 3, 9, 5))[0]
    assert _cbs(msg)[-1] == f"rnw:{_hex(deal)}:u7"
    h.tap(OWNER, f"rnw:{_hex(deal)}:u7")
    h.tap(OWNER, f"rnw:{_hex(deal)}:u7")                       # twice: still one
    assert _state(deal) == 0
    final = [r for r in _unsent(h, deal) if r["payload"]["days"] == 2]
    assert len(final) == 1 and final[0]["not_before"] == _ts(2027, 11, 8)
    last = _send_mark(h, _ts(2027, 11, 8, 9, 5))
    assert len(last) == 1 and "còn 2 ngày" in last[0]["text"]
    assert [b.text for row in last[0]["markup"].inline_keyboard for b in row] == ["Khách ở tiếp — gia hạn", "Khách dọn đi"]
    h.tap(OWNER, f"rnw:{_hex(deal)}:u7")                       # a late tap after the final one: no new reminder
    assert _unsent(h, deal) == []


def test_final_reminder_respects_quiet_hours_and_dropping(h):
    notify.set_quiet_hours(OWNER, {"mode": "custom", "start": "08:00", "end": "12:00"})
    deal = _own(h)
    h.clock.set(_ts(2027, 11, 3, 13))
    h.tap(OWNER, f"rnw:{_hex(deal)}:u7")
    final = [r for r in _unsent(h, deal) if r["payload"]["days"] == 2][0]
    assert final["not_before"] == _ts(2027, 11, 8, 12)
    h.tap(OWNER, f"rnw:{_hex(deal)}:o")                        # moved out: the final reminder goes too
    assert _unsent(h, deal) == []


def test_not_sure_by_another_broker_is_refused(h):
    deal = _own(h)
    h.tap(OTHER, f"rnw:{_hex(deal)}:u7")
    assert h.last_query.answers[-1]["show_alert"] is True
    assert [r for r in _unsent(h, deal) if r["payload"]["days"] == 2] == []
