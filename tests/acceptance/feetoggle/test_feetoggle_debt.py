"""FEETOGGLE spec 2 (Q1 «treo»): switch off -> no block, no reminder; the debt still shows and can still be paid.
Plus Q3 «bật không truy thu»: a TrueNest deal recorded while off stays at 0 after the switch comes on.

G1 write_core.submit_listing, G2 listing_rules.debt_refusal, G3 broker_terms.fee_overdue (-> can_receive_truenest_
clients, terms_payload.fee_overdue), G4 ops_signals_money.fee_overdue, G5 webapp.api.get_pay "enforced".
db.deals.overdue_fees / unpaid_deals do NOT change.
"""
import time

import pytest

from feetoggle_harness import A, need, submit, w  # noqa: F401


def _off_checks(w):
    """(a)-(d) with the switch off: nothing blocks, nothing reminds."""
    from db import broker_terms, listing_rules
    from account import ops_signals_money
    got = submit()
    assert got.get("kind") != "debt_overdue" and got.get("submitted") is True, \
        "G1: switch off, an overdue fee must not hold the post: %r" % (got,)
    assert w.held() == [], "G1: switch off, debtgate.hold must not be called"
    assert listing_rules.debt_refusal(A) is None, "G2: switch off -> None"
    assert broker_terms.can_receive_truenest_clients(A)[1] != "fee_overdue", "G3: switch off, no FEEBLOCK"
    assert broker_terms.fee_overdue(A)["count"] == 0, "G3: switch off -> empty summary"
    assert broker_terms.terms_payload(A)["fee_overdue"] is False, "G3 via terms_payload"
    assert ops_signals_money.fee_overdue(time.time()) == [], "G4: switch off -> []"


def _on_checks(w):
    from db import broker_terms, listing_rules
    from account import ops_signals_money
    got = submit(photo="b")
    assert got.get("kind") == "debt_overdue", got
    assert len(w.held()) == 1, "G1: switch on, the draft is held"
    refusal = listing_rules.debt_refusal(A)
    assert refusal and refusal["kind"] == "debt_overdue", refusal
    assert broker_terms.can_receive_truenest_clients(A) == (False, "fee_overdue")
    assert broker_terms.terms_payload(A)["fee_overdue"] is True
    sig = ops_signals_money.fee_overdue(time.time())
    assert [s["data"]["broker_id"] for s in sig] == [A], sig


def test_switch_off_an_overdue_fee_does_not_block_or_remind(w):
    w.overdue_deal()
    _off_checks(w)


def test_switch_off_the_debt_still_shows_in_overdue_fees_and_unpaid_deals(w):
    """Khoá hành vi có sẵn: (e) the numbers for display and payment stay."""
    import db
    did = w.overdue_deal()
    got = db.overdue_fees(A)
    assert got["count"] == 1 and got["total_vnd"] == 1_500_000 and got["deal_ids"] == [did], got
    assert [d["id"] for d in db.unpaid_deals(A)] == [did]


def test_switch_on_an_overdue_fee_blocks_and_reminds(w):
    """Khoá hành vi có sẵn (DEBTGATE/FEEBLOCK/OPSACT) with the switch on."""
    w.overdue_deal()
    w.fee(True)
    _on_checks(w)


def test_switch_off_then_on_again_blocks_again(w):
    w.overdue_deal()
    w.fee(True)
    w.fee(False)
    _off_checks(w)
    w.fee(True)
    _on_checks(w)


# --- G5: /api/pay ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("on", [False, True])
def test_api_pay_says_whether_the_fee_is_enforced(w, on):
    from webapp import api
    w.overdue_deal()
    if on:
        w.fee(True)
    body, status = api.get_pay(A)
    assert status == 200, body
    assert body.get("count") == 1, "the debt still shows on /v3/pay either way: %r" % (body,)
    assert "enforced" in body, "get_pay has no 'enforced' (spec G5)"
    assert body["enforced"] is on, body


def test_pay_page_shows_the_held_draft_clause_only_when_enforced(w):
    """KIỂM NGUỒN (not a browser run): every line of pages-pay.js that says the post stays a draft reads
    `enforced` on that same line (spec G5: drop the clause when enforced is false)."""
    from feetoggle_harness import static
    src = static("pages-pay.js")
    lines = [ln for ln in src.splitlines() if "giữ ở nháp" in ln]
    assert len(lines) >= 2, "premise: the two clauses exist (pages-pay.js:83, :90)"
    for ln in lines:
        assert "enforced" in ln, "clause shown without reading enforced: %s" % ln.strip()[:160]


# --- Q3: switching on does not charge old deals --------------------------------------------------------------------

def test_truenest_deal_recorded_while_off_stays_free_after_the_switch_comes_on(w):
    """Khoá hành vi có sẵn (DEAL30 D2: terms frozen on the deal)."""
    import db
    cid = w.truenest_client()
    did = db.create_deal(A, client_id=cid, client_name="Hoa", commission_vnd=10_000_000)
    deal = db.get_deal(did)
    assert deal["source"] == "truenest", "setup: the deal must be a TrueNest one: %r" % (deal,)
    assert deal["fee_vnd"] == 0 and deal["fee_reason"] == "switch_off", deal
    w.fee(True)
    deal = db.get_deal(did)
    assert deal["fee_vnd"] == 0 and deal["fee_reason"] == "switch_off", deal
    assert did not in [d["id"] for d in db.unpaid_deals(A)]
    # control: the same kind of deal recorded after the switch came on IS charged (the link works)
    cid2 = w.truenest_client(name="Minh")
    did2 = db.create_deal(A, client_id=cid2, client_name="Minh", commission_vnd=10_000_000)
    deal2 = db.get_deal(did2)
    assert deal2["fee_reason"] == "charged" and deal2["fee_vnd"] > 0, deal2
    assert [d["id"] for d in db.unpaid_deals(A)] == [did2]
