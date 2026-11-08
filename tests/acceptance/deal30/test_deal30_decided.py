"""DEAL30 rules fixed by Khanh's answers 07/11 (spec .coord/deal30/spec.md section 5: Q1, Q3, Q4, Q5/D12).
ACCEPTANCE FILE: do not edit (R21).

Measured on 0ab7a90: pilot waivers are frozen per deal (db/gate.py:232 mark_deal_fee_waived, write_core.py:554);
there is no TrueNest source, no 90 day window, no review flag.
"""
import time

import db
import db.gate as gate
from deal30_harness import (ADMIN, OWNER, fee_on, h, need, record, renter_rows, setting,  # noqa: F401
                            truenest_renter)

DAY_S = 86400


def test_pilot_waives_truenest_fee_and_stays_waived(h):
    """Q1 = A: pilot on -> TrueNest deal recorded, fee 0, no debt, still free after pilot off; a later deal is charged."""
    lid1, lid2 = h.listing(building_name="Toà Pilot"), h.listing(building_name="Toà Sau Pilot")
    tn1 = truenest_renter(h, [lid1])
    tn2 = truenest_renter(h, [lid2], tg=88007301, name="Khoa Renter")
    fee_on()
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, pilot_deal = record(h, client_id=tn1["client_id"], listing_id=lid1)
    assert pilot_deal.get("source") == "truenest", pilot_deal
    assert (int(pilot_deal.get("fee_vnd") or 0), pilot_deal.get("fee_reason")) == (0, "pilot"), pilot_deal
    assert db.has_unpaid_debt(OWNER) is False
    gate.set_pilot_mode(ADMIN, False)
    assert db.has_unpaid_debt(OWNER) is False, "the pilot waiver is frozen on the deal"
    _r, later = record(h, client_id=tn2["client_id"], listing_id=lid2)
    assert (later.get("fee_reason"), int(later.get("fee_vnd") or 0)) == ("charged", 3_000_000), later
    assert [d["id"] for d in db.unpaid_deals(OWNER)] == [later["id"]]


def test_switch_off_keeps_existing_debt_and_lock(h):
    """Q3 = A: switching off only affects new deals; the old debt stays and keeps the lock (renter_schedule.py:251)."""
    lid1, lid2 = h.listing(building_name="Toà Nợ Cũ"), h.listing(building_name="Toà Mới Tắt")
    tn1 = truenest_renter(h, [lid1])
    tn2 = truenest_renter(h, [lid2], tg=88007302, name="Linh Renter")
    fee_on()
    _r, owed = record(h, client_id=tn1["client_id"], listing_id=lid1)
    assert int(owed.get("fee_vnd") or 0) == 3_000_000, owed
    setting("TRUENEST_FEE_ENABLED", False)
    assert db.has_unpaid_debt(OWNER) is True
    _r, new = record(h, client_id=tn2["client_id"], listing_id=lid2)
    assert (new.get("source"), new.get("fee_reason")) == ("truenest", "switch_off"), new
    assert [d["id"] for d in db.unpaid_deals(OWNER)] == [owed["id"]]


def test_attribution_window_is_90_days(h):
    """Q4 = A: contact released 89 days ago -> TrueNest; 91 days ago -> own."""
    now = time.time()
    lid_in, lid_out = h.listing(building_name="Toà 89 Ngày"), h.listing(building_name="Toà 91 Ngày")
    tn_in = truenest_renter(h, [lid_in], released_at=now - 89 * DAY_S)
    tn_out = truenest_renter(h, [lid_out], released_at=now - 91 * DAY_S, tg=88007303, name="Nam Renter")
    fee_on()
    _r, inside = record(h, client_id=tn_in["client_id"], listing_id=lid_in)
    _r, outside = record(h, client_id=tn_out["client_id"], listing_id=lid_out)
    assert (inside.get("source"), int(inside.get("fee_vnd") or 0)) == ("truenest", 3_000_000), inside
    assert (outside.get("source"), int(outside.get("fee_vnd") or 0)) == ("own", 0), outside


def _flags(reason=None):
    rows = need("db.deal_outcome", "review_flags")(0)
    return [r for r in rows if reason is None or r.get("reason") == reason]


def test_other_client_answer_is_flagged_and_renter_still_asked(h):
    """Q5/D12: "khách khác" on a home shown to a TrueNest renter -> one flag for Khanh, no fee, renter still asked."""
    lid = h.listing(building_name="Toà Khách Khác")
    tn = truenest_renter(h, [lid])
    fee_on()
    need("db.deal_outcome", "answer_rented_by")(OWNER, lid, None, "bot")
    need("db.deal_outcome", "answer_rented_by")(OWNER, lid, None, "webapp")     # second tap: still one flag
    flags = _flags("other_client")
    assert [(f["broker_id"], f["listing_id"], f["request_id"]) for f in flags] == \
        [(OWNER, lid, tn["request_id"])], flags
    assert [r["request_id"] for r in renter_rows("notice:deal_check")] == [tn["request_id"]]
    assert db.has_unpaid_debt(OWNER) is False


def test_deal_on_another_card_is_flagged_not_charged(h):
    """Q5/D12: deal on a new client card for a shortlisted home, no closed report -> own, fee 0, flagged, renter asked."""
    lid, lid_plain = h.listing(building_name="Toà Thẻ Mới"), h.listing(building_name="Toà Không Liên Quan")
    tn = truenest_renter(h, [lid])
    fee_on()
    card = db.create_client(OWNER, name="Khách Thẻ Mới", phone="0911333444")
    _r, deal = record(h, client_id=card, listing_id=lid)
    assert (deal.get("source"), int(deal.get("fee_vnd") or 0)) == ("own", 0), deal
    plain = db.create_client(OWNER, name="Khách Thường", phone="0911333555")
    record(h, client_id=plain, listing_id=lid_plain)
    flags = _flags("other_card")
    assert [(f["listing_id"], f["request_id"]) for f in flags] == [(lid, tn["request_id"])], flags
    assert [r["request_id"] for r in renter_rows("notice:deal_check")] == [tn["request_id"]]
    assert db.has_unpaid_debt(OWNER) is False


def test_pilot_on_switch_off_is_pilot_reason(h):
    """Q1 = A with the switch off: pilot is checked first; the deal is recorded, fee 0, reason pilot, never a debt."""
    lid = h.listing(building_name="Toà Pilot Tắt")
    tn = truenest_renter(h, [lid])
    fee_on()
    setting("TRUENEST_FEE_ENABLED", False)
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    result, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert (deal.get("source"), deal.get("fee_reason"), int(deal.get("fee_vnd") or 0)) == ("truenest", "pilot", 0), deal
    assert result["enqueue_deal_fee_instructions"] is False
    gate.set_pilot_mode(ADMIN, False)
    setting("TRUENEST_FEE_ENABLED", True)
    assert db.has_unpaid_debt(OWNER) is False
