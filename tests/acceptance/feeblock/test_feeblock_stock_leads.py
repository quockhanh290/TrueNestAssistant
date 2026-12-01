"""FEEBLOCK, kho stock, public /kho and renter leads (spec sections 2.2, 2.4, 2.5, 4.2).

Measured on main 536daeb9: the renter stock (renter_stock.stock_units) and the lead scan (renter_scan._lead_refusal)
already drop a broker with ANY unpaid fee through db.match._broker_refusal; the public /kho list
(db.public_stock.public_stock) has no debt check, so a card whose only copies are an overdue broker's still shows and
its "Xin xem" ends in kho_a1_no_broker.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from feeblock_harness import (  # noqa: E402
    DAY, HOUR, L, M, accept_all, app, good, leads, owe, prod, rw, stock_prices,
)


def _stock(rw):
    accept_all(rw)
    ids = {"l": good(rw, L, 11_000_000), "m": good(rw, M, 10_400_000)}
    rid = rw.request()
    return rid, ids


def test_overdue_broker_leaves_the_renter_stock(rw, app):
    """2.2 (guard, green today): Linh's 11.0M card is hers alone; 8 days overdue it is not in the stock."""
    rid, _ = _stock(rw)
    assert stock_prices(app, rid) >= {11_000_000, 10_400_000}, "fixture: both cards in the stock while clean"
    owe(rw, L, 8)
    prices = stock_prices(app, rid)
    assert 11_000_000 not in prices and 10_400_000 in prices


def test_a_fee_inside_the_grace_keeps_the_broker_in_the_stock(rw, app):
    """4.2 (Khanh 01/12, Q1): 3 days after the deal the fee is owed but not overdue. Red today (any debt)."""
    rid, _ = _stock(rw)
    owe(rw, L, 3)
    assert 11_000_000 in stock_prices(app, rid)


def test_public_kho_hides_a_card_whose_only_copy_is_overdue(rw, app):
    """2.4 (Khanh 01/12, Q5): the visitor list must not offer a home nobody can take a viewing for. Red today."""
    _stock(rw)
    ps = prod("db.public_stock")
    before = {e["price_vnd"] for e in ps.public_stock(rw.path)}
    assert {11_000_000, 10_400_000} <= before, "fixture: both cards on the public kho while clean"
    owe(rw, L, 8)
    after = {e["price_vnd"] for e in ps.public_stock(rw.path)}
    assert 11_000_000 not in after and 10_400_000 in after


def _lead_world(rw):
    accept_all(rw)
    rw.lister(L)
    rw.lister(M, price=11_500_000)


def test_overdue_broker_gets_only_the_limited_lead(rw):
    """2.5 (guard, green today): the lead to an overdue broker carries no renter detail (limited = debt)."""
    _lead_world(rw)
    owe(rw, L, 8)
    rid = rw.request()
    got = leads(rw, rw.mr_of(rid))
    assert M in got and not got[M].get("limited"), f"fixture: the clean broker gets a full lead: {got}"
    assert got.get(L, {}).get("limited") == "debt"


def test_cross_broker_requests_use_the_same_grace(rw):
    """Q1 + Q4 (Khanh 01/12): the over-7-days mark applies to every path, cross-broker (liên MG) included. Liên MG
    proposals and slots go through db.match._broker_refusal (match.py:1398 hold_slot, :1464 propose_refusal), so the
    shared refusal itself is pinned: 7 days 23 hours -> no refusal; 8 days -> kind "debt". Red today (any debt)."""
    refuse = prod("db.match")._broker_refusal
    rw.named_broker(L)
    young = owe(rw, L, 7 + 23 * HOUR / DAY)
    assert refuse(L) is None
    rw.db.mark_deal_paid(young)
    owe(rw, L, 8)
    assert (refuse(L) or {}).get("kind") == "debt"


def test_a_fee_inside_the_grace_gets_the_full_lead(rw):
    """4.2 (Khanh 01/12, Q1): 7 days 23 hours after the deal, still inside the grace. Red today."""
    _lead_world(rw)
    owe(rw, L, 7 + 23 * HOUR / DAY)
    rid = rw.request()
    got = leads(rw, rw.mr_of(rid))
    assert L in got and not got[L].get("limited"), got
