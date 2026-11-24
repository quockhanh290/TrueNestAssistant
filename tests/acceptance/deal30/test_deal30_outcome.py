"""DEAL30 rule D6: the broker's viewing feedback message, for a TrueNest viewing, asks "did it happen?" and then one
question per home with four outcomes. ACCEPTANCE FILE: do not edit (R21). Owner decision 07/11 point 2.

Measured on 0ab7a90: feat_remind_viewings.py:55-80 sends the same message for every viewing ("Khách phản ứng thế
nào ạ?", vw:seen / vw:liked / vw:noshow / vw:cancelrem / off) 2 h after the viewing (db/remind_viewings.py:31).
Buttons are found by their callback data (spec D6), never by label.
"""
import db
from deal30_harness import (OTHER, OWNER, RENTER_NAME, at, callbacks, h, need, set_clock, tick,  # noqa: F401
                            truenest_renter, with_prefix)

OUTCOMES = {"closed", "closing", "considering", "dropped"}


def _outcome_codes(entry, vid):
    return {c.split(":")[1] for c in callbacks(entry) if c.startswith("dol:") and vid in c}


def test_truenest_viewing_asks_if_it_happened_own_viewing_unchanged(h):
    lid_tn, lid_own = h.listing(building_name="Toà TN"), h.listing(building_name="Toà Riêng")
    tn = truenest_renter(h, [lid_tn], viewing_at=at(10, 0))
    own_cid = h.client(name="Khách Riêng")
    own_vid = h.viewing(own_cid, lid_own, at=at(10, 0), client_name="Khách Riêng")
    out = tick(h, at(12, 5))
    # Khanh decision Q2 24/11 (UXFLOW B1): no separate "did it happen?" step; one message per home with the
    # outcomes (dol:) and the no-show button.
    asks = with_prefix(out, "dol:")
    assert len(asks) == 1, [callbacks(e) for e in out]
    assert not with_prefix(out, "dov:"), [callbacks(e) for e in out]
    assert "vw:noshow:" + tn["viewing_id"] in callbacks(asks[0]), "keep the no-show button"
    own = [e for e in out if any(own_vid in c for c in callbacks(e))]
    assert len(own) == 1, "the own viewing still gets its R2 question"
    assert [c.split(":")[1] for c in callbacks(own[0]) if c.startswith("vw:")] == \
        ["seen", "liked", "noshow", "cancelrem"], callbacks(own[0])          # R25: main's buttons, same order
    assert not with_prefix([own[0]], "dov:") and not with_prefix([own[0]], "dol:")


def test_after_yes_each_home_gets_four_outcomes_and_bot_equals_web(h):
    lid1, lid2 = h.listing(building_name="Toà Một"), h.listing(building_name="Toà Hai")
    tn = truenest_renter(h, [lid1, lid2], viewing_at=at(10, 0))
    vid = tn["viewing_id"]
    assert with_prefix(tick(h, at(12, 5)), "dol:"), "setup: no question (Khanh Q2 24/11: per-home, no dov:)"
    set_clock(h, at(12, 7))
    per_home = with_prefix(h.tap(OWNER, "dov:y:" + vid), "dol:")
    by_index = {}
    for entry in per_home:
        assert _outcome_codes(entry, vid) == OUTCOMES, callbacks(entry)
        for c in callbacks(entry):
            if c.startswith("dol:"):
                by_index.setdefault(c.rsplit(":", 1)[1], entry)
    assert sorted(by_index) == ["0", "1"], [callbacks(e) for e in per_home]
    assert "Toà Một" in (by_index["0"].get("text") or "") and "Toà Hai" in (by_index["1"].get("text") or "")

    after = h.tap(OWNER, f"dol:closed:{vid}:0")
    assert any(f"deal:tn:{vid}:0" in callbacks(e) for e in after), [callbacks(e) for e in after]
    start = h.tap(OWNER, f"deal:tn:{vid}:0")
    prompt = " ".join(e.get("text") or "" for e in start)
    assert RENTER_NAME in prompt and "Toà Một" in prompt, prompt       # client and home already chosen
    status, body = h.web("POST", f"/api/viewing/{vid}/outcome", {"listing_id": lid2, "outcome": "dropped"})
    assert status == 200, body
    assert need("db.deal_outcome", "listing_outcomes")(vid) == {lid1: "closed", lid2: "dropped"}


def test_another_broker_cannot_answer(h):
    lid = h.listing(building_name="Toà Riêng Tư")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    record = need("db.deal_outcome", "record_listing_outcome")
    try:
        record(OTHER, tn["viewing_id"], lid, "closed", "webapp")
    except (LookupError, PermissionError, ValueError):
        pass
    assert need("db.deal_outcome", "listing_outcomes")(tn["viewing_id"]).get(lid) is None
    status, _body = h.web("POST", f"/api/viewing/{tn['viewing_id']}/outcome",
                          {"listing_id": lid, "outcome": "closed"}, uid=OTHER)
    assert status in (403, 404)
    h.tap(OTHER, f"dol:closed:{tn['viewing_id']}:0")
    assert need("db.deal_outcome", "listing_outcomes")(tn["viewing_id"]).get(lid) is None
    assert db.get_viewing(tn["viewing_id"])["broker_id"] == OWNER
