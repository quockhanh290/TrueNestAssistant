"""DEAL30 rule D7: marking a home the broker showed to a TrueNest renter as rented asks "is it {name}?", bot = web.

ACCEPTANCE FILE: do not edit (R21). Owner decision 07/11 point 2.
Measured on 0ab7a90: feat_listings.py:480 set_status_cb (callback setstatus:<id>:rented:<page>) and webapp/api.py:789
set_status both call listing_rules.change_listing_status then deals.offer_deal_after_status; neither knows the renter.
"""
import db
from deal30_harness import (OWNER, RENTER_NAME, callbacks, h, need, truenest_renter)  # noqa: F401


def _bot_rent(h, lid):
    out = h.tap(OWNER, f"setstatus:{lid}:rented:0")
    return [e for e in out if e.get("chat_id") == OWNER]


def _asks(entries):
    return [e for e in entries if any(c.startswith("dlr:") for c in callbacks(e))]


def test_bot_and_web_ask_the_same_renter(h):
    lid_bot, lid_web = h.listing(building_name="Toà Bot"), h.listing(building_name="Toà Web")
    tn_bot = truenest_renter(h, [lid_bot])
    tn_web = truenest_renter(h, [lid_web], tg=88007003, name="Lan Renter")
    shared = need("db.deal_outcome", "rented_by_candidates")
    assert [c["request_id"] for c in shared(OWNER, lid_bot)] == [tn_bot["request_id"]]

    bot_asks = _asks(_bot_rent(h, lid_bot))
    assert db.get_listing(lid_bot)["status"] == "rented"
    assert len(bot_asks) == 1, "bot: one question with the dlr: buttons"
    assert RENTER_NAME in (bot_asks[0].get("text") or ""), bot_asks[0].get("text")
    assert len(callbacks(bot_asks[0])) >= 2, "one 'yes, {name}' button and one 'another client' button"

    status, body = h.web("PUT", f"/api/listing/{lid_web}/status", {"status": "rented"})
    assert status == 200, body
    assert [(a.get("request_id"), a.get("name")) for a in body.get("ask_renter") or []] == \
        [(tn_web["request_id"], "Lan Renter")], body


def test_own_home_marked_rented_asks_nothing_on_both_sides(h):
    lid_bot, lid_web = h.listing(building_name="Toà Riêng Bot"), h.listing(building_name="Toà Riêng Web")
    truenest_renter(h, [h.listing(building_name="Toà Khách TrueNest")])
    assert not _asks(_bot_rent(h, lid_bot))
    status, body = h.web("PUT", f"/api/listing/{lid_web}/status", {"status": "rented"})
    assert status == 200 and body.get("ask_renter") == [], body


def test_yes_makes_the_deal_truenest_and_no_does_not(h):
    lid_yes, lid_no = h.listing(building_name="Toà Có"), h.listing(building_name="Toà Không")
    tn_yes = truenest_renter(h, [lid_yes])
    tn_no = truenest_renter(h, [lid_no], tg=88007004, name="Quan Renter")
    answer = need("db.deal_outcome", "answer_rented_by")
    outcomes = need("db.deal_outcome", "listing_outcomes")
    answer(OWNER, lid_yes, tn_yes["request_id"], "bot")
    answer(OWNER, lid_no, None, "webapp")
    assert outcomes(tn_yes["viewing_id"]).get(lid_yes) == "closed"
    assert outcomes(tn_no["viewing_id"]).get(lid_no) != "closed"
