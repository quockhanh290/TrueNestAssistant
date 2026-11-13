"""DEAL30 fee rules D1-D5 (spec .coord/deal30/spec.md section 1). ACCEPTANCE FILE: do not edit (R21).

Owner decision 07/11 point 1: a fee only on deals whose renter came from TrueNest, rate 30%; no fee on the broker's
own clients; a switch (settings, ADMINCFG) turns charging off, then deals are only recorded.
Measured on 0ab7a90: feat_payment.py:75 charges config.PLATFORM_FEE_RATE (20%) on every deal; write_core.py:557 always
returns enqueue_deal_fee_instructions True. Pilot is off in every test here (no pilot_mode row), so the pilot row of
the spec table (open question Q1) is not encoded yet.
"""
from account import feat_payment
from core import utils

import db
from deal30_harness import (ADMIN, BANK, COMMISSION, MOMO, OWNER, fee_on, h, need, record, setting,  # noqa: F401
                            truenest_renter)


def _listing(h):
    return h.listing(building_name="Toà Deal Ba Mươi")


def test_truenest_client_deal_charges_30_percent(h):
    lid = _listing(h)
    tn = truenest_renter(h, [lid])
    fee_on()
    result, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    # spec D1/D2: source and the frozen terms live on the deal
    assert deal.get("source") == "truenest", deal
    assert deal.get("renter_request_id") == tn["request_id"], deal
    assert abs(float(deal.get("fee_rate") or 0) - 0.30) < 1e-9, deal
    assert int(deal.get("fee_vnd") or 0) == 3_000_000, deal
    assert result["enqueue_deal_fee_instructions"] is True
    # D4: the debt lock of renter_schedule.py:251 reads has_unpaid_debt
    assert db.has_unpaid_debt(OWNER) is True
    # D5: the bank text shows 30%, the stored amount and the settings bank/MoMo, not 20%
    text = feat_payment.payment_instructions_text(deal)
    assert "30%" in text and "20%" not in text, text
    assert utils.fmt_price(3_000_000) in text, text
    assert BANK in text and MOMO in text, text
    # admin taps [Đã nhận tiền] -> mark_deal_paid (feat_payment.py:250 pay_confirm_cb) -> lock released
    assert db.mark_deal_paid(deal["id"]) is True
    assert db.has_unpaid_debt(OWNER) is False


def test_closed_report_makes_another_card_truenest(h):
    """D1: after the broker said "closed" for the renter on this home, a deal on another client card is still TrueNest;
    a home that was only shortlisted (no closed report) is not."""
    lid_closed, lid_short = _listing(h), h.listing(building_name="Toà Chỉ Shortlist")
    tn = truenest_renter(h, [lid_closed, lid_short])
    fee_on()
    need("db.deal_outcome", "record_happened")(OWNER, tn["viewing_id"], True, "bot")
    need("db.deal_outcome", "record_listing_outcome")(OWNER, tn["viewing_id"], lid_closed, "closed", "bot")
    card1 = db.create_client(OWNER, name="Khách Tự Ghi", phone="0911222333")
    card2 = db.create_client(OWNER, name="Khách Khác", phone="0911222444")
    _r, deal = record(h, client_id=card1, listing_id=lid_closed)
    assert deal.get("source") == "truenest", deal
    assert int(deal.get("fee_vnd") or 0) == 3_000_000, deal
    _r, other = record(h, client_id=card2, listing_id=lid_short)
    assert other.get("source") == "own", other
    assert int(other.get("fee_vnd") or 0) == 0, other


def test_own_client_deal_has_no_fee(h):
    lid = _listing(h)
    truenest_renter(h, [h.listing(building_name="Toà Khác")])     # a TrueNest renter exists, on another home
    fee_on()
    own = db.create_client(OWNER, name="Khách Riêng", phone="0911000999")
    result, deal = record(h, client_id=own, listing_id=lid)
    assert deal.get("source") == "own", deal
    assert int(deal.get("fee_vnd") or 0) == 0, deal
    assert deal.get("fee_reason") == "own_client", deal
    assert result["enqueue_deal_fee_instructions"] is False
    assert db.has_unpaid_debt(OWNER) is False
    text = feat_payment.payment_instructions_text(deal)
    assert BANK not in text and MOMO not in text and "%" not in text, text


def test_switch_off_records_deal_without_asking_money(h):
    lid = _listing(h)
    tn = truenest_renter(h, [lid])
    fee_on()
    setting("TRUENEST_FEE_ENABLED", False)
    result, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert deal.get("source") == "truenest", "switch off still records the TrueNest source"
    assert int(deal.get("fee_vnd") or 0) == 0, deal
    assert deal.get("fee_reason") == "switch_off", deal
    assert result["enqueue_deal_fee_instructions"] is False
    assert db.has_unpaid_debt(OWNER) is False
    text = feat_payment.payment_instructions_text(deal)
    assert BANK not in text and utils.fmt_price(3_000_000) not in text, text


def test_switch_change_does_not_touch_old_deals(h):
    """D2: terms are frozen at creation, both ways."""
    lid1, lid2 = _listing(h), h.listing(building_name="Toà Hai")
    tn1 = truenest_renter(h, [lid1])
    tn2 = truenest_renter(h, [lid2], tg=88007002, name="Minh Renter")
    fee_on()
    setting("TRUENEST_FEE_ENABLED", False)
    _r, free_deal = record(h, client_id=tn1["client_id"], listing_id=lid1)
    setting("TRUENEST_FEE_ENABLED", True)
    assert db.has_unpaid_debt(OWNER) is False, "a deal made while the switch was off must not become a debt"
    _r, paid_deal = record(h, client_id=tn2["client_id"], listing_id=lid2)
    setting("TRUENEST_FEE_RATE", 0.10)
    assert int(db.get_deal(paid_deal["id"]).get("fee_vnd") or 0) == 3_000_000
    assert [d["id"] for d in db.unpaid_deals(OWNER)] == [paid_deal["id"]]
    assert int(db.get_deal(free_deal["id"]).get("fee_vnd") or 0) == 0


def test_rate_comes_from_settings(h):
    lid = _listing(h)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert int(deal.get("fee_vnd") or 0) == 2_500_000, deal
    assert "25%" in feat_payment.payment_instructions_text(deal)


def test_web_and_bot_record_the_same_terms(h):
    """D5 bot = web: POST /api/deals returns the same stored terms and only a charged deal gets a fee block."""
    lid_tn, lid_own = _listing(h), h.listing(building_name="Toà Riêng")
    tn = truenest_renter(h, [lid_tn])
    fee_on()
    own = db.create_client(OWNER, name="Khách Riêng Web", phone="0911000888")
    status, body = h.web("POST", "/api/deals", {"client_id": tn["client_id"], "listing_id": lid_tn,
                                                "commission_amount": COMMISSION})
    assert status == 201, body
    assert (body.get("fee") or {}).get("platform_fee_vnd") == 3_000_000, body
    assert abs(float((body.get("fee") or {}).get("rate") or 0) - 0.30) < 1e-9, body
    web_deal = db.get_deal(body["id"])
    assert web_deal.get("source") == "truenest" and int(web_deal.get("fee_vnd") or 0) == 3_000_000
    status, body = h.web("POST", "/api/deals", {"client_id": own, "listing_id": lid_own,
                                                "commission_amount": COMMISSION})
    assert status == 201, body
    assert body.get("fee") is None, body
    queued = [r for r in h.outbox_rows("deal_fee_instructions")]
    assert len(queued) == 1, "only the charged deal queues the bank text"


def test_month_summary_and_web_list_count_only_charged_fees(h):
    """D2/D4: month_summary (db/deals.py:199-206) and GET /api/deals count only the stored fee of charged deals: the
    own 20tr deal adds nothing (main adds 20% of every deal: 6tr here)."""
    lid_tn, lid_own = _listing(h), h.listing(building_name="Toà Tháng")
    tn = truenest_renter(h, [lid_tn])
    fee_on()
    own = db.create_client(OWNER, name="Khách Riêng Tháng", phone="0911000777")
    record(h, client_id=tn["client_id"], listing_id=lid_tn)
    record(h, client_id=own, listing_id=lid_own, commission_vnd=20_000_000)
    assert db.deals.month_summary(OWNER)["fee_owed_vnd"] == 3_000_000
    status, body = h.web("GET", "/api/deals")
    assert status == 200 and body.get("fee_owed_vnd") == 3_000_000, body


def test_commission_edit_uses_the_stored_rate(h):
    """D2/D3: editing a charged deal recomputes fee_vnd and the audit with the rate stored at creation, not today's."""
    lid = _listing(h)
    tn = truenest_renter(h, [lid])
    fee_on()
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    setting("TRUENEST_FEE_RATE", 0.10)
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=12_345_679)
    after = db.get_deal(deal["id"])
    assert int(after.get("fee_vnd") or 0) == 3_703_704, after          # round(12_345_679 * 0.30)
    log = [row for row in db.audit_for_admin(0, OWNER) if row["deal_id"] == deal["id"]]
    assert log and (log[0]["fee_old"], log[0]["fee_new"]) == (3_000_000, 3_703_704), log
    assert abs(float(log[0]["fee_rate"]) - 0.30) < 1e-9, log
    assert [int(d.get("fee_vnd") or 0) for d in db.unpaid_deals(OWNER)] == [3_703_704]


def test_odd_commission_rounds_to_whole_vnd(h):
    """D2 rounding: fee_vnd = round(commission * rate), whole VND, same on the deal and in the bank text."""
    lid = _listing(h)
    tn = truenest_renter(h, [lid])
    fee_on()
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, commission_vnd=7_777_777)
    assert deal.get("fee_vnd") == 2_333_333, deal                     # 2_333_333.1 -> 2_333_333
    assert utils.fmt_price(2_333_333) in feat_payment.payment_instructions_text(deal)
