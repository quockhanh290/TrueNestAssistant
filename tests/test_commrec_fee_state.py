"""COMMREC 29/11: a deal that owes no platform fee is shown as owing nothing, the same on bot and mini app.

Rules (owner decisions): DEAL30 07/11 Đ1 - the 30% fee is charged only on a TrueNest renter, the broker's own
client owes nothing; the switch TRUENEST_FEE_ENABLED is off by default and freezes fee 0 on deals made while off.
21/10 trial mode - fee hidden, commission still recorded. Bot = mini app (parity 18/10).

Before COMMREC: (1) a fee-0 deal sat with the debts (bot 🔴, mini app "Chờ phí" under "Còn nợ phí sàn") whenever
another deal owed; (2) the mini app said "trial mode hides the fee" after recording a fee-0 deal with the trial off
(sandbox r11: POST /api/deals -> "fee": null on a TrueNest renter because the switch was off).
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE / "acceptance" / "deal30"))

import db  # noqa: E402
from db import gate  # noqa: E402
from deal30_harness import (OWNER, COMMISSION, fee_on, h, record, truenest_renter)  # noqa: E402,F401


def _bot_state(deal):
    from broker_clients import feat_deals
    return feat_deals._deal_line(OWNER, deal).split(" ", 1)[0]


def _web_rows(h):
    status, body = h.web("GET", "/api/deals")
    assert status == 200, body
    return body, {d["id"]: ("closed", d) for d in body["closed"]} | {d["id"]: ("negotiating", d)
                                                                      for d in body["negotiating"]}


def test_own_client_deal_is_settled_while_a_truenest_deal_owes(h):
    fee_on()
    lid_tn, lid_own = h.listing(), h.listing(building_name="Toà Riêng")
    tn = truenest_renter(h, [lid_tn])
    own = db.create_client(OWNER, name="Khách Riêng", phone="0911000777")
    _r, owed = record(h, client_id=tn["client_id"], listing_id=lid_tn)
    _r, free = record(h, client_id=own, listing_id=lid_own)
    assert int(owed["fee_vnd"]) == 3_000_000 and int(free["fee_vnd"]) == 0, (owed, free)
    # one rule: the shared predicate, the bot line and the mini app grouping agree
    assert gate.deal_counts_as_settled(free) is True
    assert gate.deal_counts_as_settled(owed) is False
    assert _bot_state(free) == "✅" and _bot_state(owed) == "🔴"
    body, rows = _web_rows(h)
    assert body["fee_owed_vnd"] == 3_000_000
    assert rows[free["id"]][0] == "closed" and rows[free["id"]][1]["platform_fee_vnd"] == 0, rows[free["id"]]
    assert rows[owed["id"]][0] == "negotiating" and rows[owed["id"]][1]["platform_fee_vnd"] == 3_000_000


def test_bill_pending_deal_still_owes(h):
    fee_on()
    lid = h.listing()
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    deal = dict(deal, bill_sent_at=deal["created_at"])
    assert gate.deal_counts_as_settled(deal) is False
    assert gate.deal_counts_as_settled(dict(deal, fee_vnd=0, bill_sent_at=None)) is True


def test_record_reply_says_no_fee_not_trial_when_trial_is_off(h):
    """Switch off (the default) on a TrueNest renter: fee frozen 0, the reply says "no fee", bot and web the same."""
    from account import feat_payment
    from db.deal_source import NO_FEE_NOTE_VI
    lid = h.listing()
    tn = truenest_renter(h, [lid])
    status, body = h.web("POST", "/api/deals", {"client_id": tn["client_id"], "listing_id": lid,
                                                "commission_amount": COMMISSION})
    assert status == 201, body
    deal = db.get_deal(body["id"])
    assert deal["source"] == "truenest" and deal["fee_reason"] == "switch_off" and int(deal["fee_vnd"]) == 0
    assert body["fee"] is None and body["fee_state"] == "none" and body["fee_note_vi"] == NO_FEE_NOTE_VI, body
    bot_text = feat_payment.payment_instructions_text(deal)
    assert NO_FEE_NOTE_VI[:-1] in bot_text and "dùng thử" not in bot_text, bot_text


def test_record_reply_is_hidden_in_trial_and_charged_when_on(h, monkeypatch):
    lid1, lid2 = h.listing(), h.listing(building_name="Toà Hai")
    tn1, tn2 = truenest_renter(h, [lid1]), truenest_renter(h, [lid2], tg=88007002, name="Renter Hai")
    fee_on()
    status, body = h.web("POST", "/api/deals", {"client_id": tn1["client_id"], "listing_id": lid1,
                                                "commission_amount": COMMISSION})
    assert status == 201 and body["fee_state"] == "charged" and body["fee_note_vi"] is None, body
    assert body["fee"]["platform_fee_vnd"] == 3_000_000
    monkeypatch.setattr(gate, "fee_is_shown", lambda broker_id, path=None: False)
    status, body = h.web("POST", "/api/deals", {"client_id": tn2["client_id"], "listing_id": lid2,
                                                "commission_amount": COMMISSION})
    assert status == 201 and body["fee"] is None and body["fee_state"] == "hidden", body


def test_done_card_and_deal_rows_follow_the_server_fee_state():
    """The mini app reads fee_state / platform_fee_vnd; it no longer writes "dùng thử" for every missing fee block."""
    root = _HERE.parent / "webapp" / "static" / "v3"
    form = (root / "pages-forms-more.js").read_text(encoding="utf-8")
    deals = (root / "pages-deals.js").read_text(encoding="utf-8")
    assert "res.fee_state === 'none'" in form and "res.fee_note_vi" in form
    assert "function noFee(d)" in deals and "!noFee(d)" in deals and "n0(d.platform_fee_vnd) <= 0" in deals
