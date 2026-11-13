"""REQEDIT section 4: pets and excluded areas must really change who is matched (new and edited requests),
plus protection tests for the broker-to-broker flow that shares the sync code."""
import json

import pytest

from reqedit_harness import (B1, B2, B3, B4, B5, B6, DAY, OTHER_TG, REQ_OWNER, RENTER_TG, need, prod, rw)

SON_TRA = {"district": "Sơn Trà"}


def ward_name():
    from geo import locations
    ward = locations.area_levels(None, "an hai")["ward"]
    assert ward, "fixture: the catalog has no ward 'An Hải'"
    return ward


def pet_world(rw, **req):
    """A: only listing bans pets. B: pet friendly. C: policy unknown. All 12tr 2PN Hải Châu."""
    rw.lister(B1, pet_policy="not_allowed")
    rw.lister(B2, pet_friendly=True)
    rw.lister(B3)
    return rw.request(**req)


def queued(rw, rid):
    return sorted(r["broker_id"] for r in rw.lead_rows(rw.mr_of(rid)))


def test_precondition_without_pets_every_broker_is_queued(rw):
    rid = pet_world(rw)
    assert queued(rw, rid) == [B1, B2, B3], "fixture: all three must match a request with no pets"


def test_new_request_with_pets_does_not_queue_the_broker_whose_only_listing_bans_pets(rw):
    rid = pet_world(rw, fields={"pets": "allowed"})
    assert queued(rw, rid) == [B2, B3]


def test_pets_none_does_not_filter(rw):
    rid = pet_world(rw, fields={"pets": "none"})
    assert queued(rw, rid) == [B1, B2, B3]


def test_the_proposal_page_matcher_also_drops_the_banned_listing(rw):
    """The page behind the Send button uses request_matching_listings: a banned listing must not be offered."""
    rid = pet_world(rw, fields={"pets": "allowed"}, bridge=True)
    mr = rw.match.get_match_request(rw.mr_of(rid))
    assert rw.match.request_matching_listings(mr, responder_broker_id=B2, limit=None)["items"], "fixture"
    assert rw.match.request_matching_listings(mr, responder_broker_id=B1, limit=None)["items"] == []


def test_adding_pets_by_edit_cancels_the_unsent_lead_of_the_banned_broker_and_keeps_the_others(rw):
    rid = pet_world(rw)
    mr = rw.mr_of(rid)
    assert queued(rw, rid) == [B1, B2, B3]
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed"})["ok"]
    assert rw.lead_row(mr, B1)["status"] == "failed"
    assert rw.lead_row(mr, B2)["status"] == "queued" and rw.lead_row(mr, B3)["status"] == "queued"
    bot = rw.sent_to_all()
    assert not bot.to(B1), "the banned broker still got a lead"
    assert bot.to(B2) and bot.to(B3)


def test_removing_pets_by_edit_brings_the_banned_broker_back(rw):
    rid = pet_world(rw, fields={"pets": "allowed"})
    mr = rw.mr_of(rid)
    assert rw.lead_row(mr, B1) is None
    assert rw.edit(RENTER_TG, rid, {"pets": "none"})["ok"]
    rw.dispatch()
    assert rw.lead_row(mr, B1) is not None and rw.lead_row(mr, B1)["status"] == "queued"


def ward_world(rw, **req):
    """A: listing in the excluded ward. B: Sơn Trà listing without a ward. C: other district."""
    ward = ward_name()
    rw.lister(B1, district="Sơn Trà", ward=ward)
    rw.lister(B2, district="Sơn Trà")
    rw.lister(B3, district="Sơn Trà", ward=ward)
    return rw.request(fields=dict({"areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}],
                                   "district": "Sơn Trà"}, **req.pop("fields", {})), **req), ward


def test_precondition_without_exclusion_all_sơn_trà_brokers_match(rw):
    rid, _ = ward_world(rw)
    assert queued(rw, rid) == [B1, B2, B3]


def test_new_request_with_an_excluded_ward_does_not_match_a_listing_in_it(rw):
    ward = ward_name()
    rid, _ = ward_world(rw, fields={"excluded_areas": [{"ward": ward}]})
    assert queued(rw, rid) == [B2]


def test_excluding_a_ward_by_edit_cancels_and_the_form_accepts_the_catalog_name(rw):
    rid, ward = ward_world(rw)
    mr = rw.mr_of(rid)
    res = rw.edit(RENTER_TG, rid, {"excluded_areas": [ward]})
    assert res["ok"] is True, res
    assert rw.lead_row(mr, B1)["status"] == "failed" and rw.lead_row(mr, B3)["status"] == "failed"
    assert rw.lead_row(mr, B2)["status"] == "queued"
    row = rw.mrow(mr)
    assert "trừ" in (rw.match.request_summary_line(rw.match.get_match_request(mr)) or ""), \
        "the summary brokers read should say what is excluded"


def test_the_matching_input_is_live_right_after_an_edit_even_when_an_old_snapshot_exists(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert rw.edit(RENTER_TG, rid, {"max_price": 14_000_000})["ok"]
    rw.window(mr)                                           # the sync writes a requirements snapshot
    assert rw.mrow(mr)["requirements_snapshot"], "fixture: a snapshot must exist after the first sync"
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000, "pets": "allowed"})["ok"]
    criteria = rw.match.request_criteria(rw.match.get_match_request(mr))
    assert criteria["budget_max"] == 9_000_000 and criteria["pets"]


def test_new_broker_matching_only_the_new_content_is_queued_once_after_the_edit(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    rw.lister(B4, price=8_000_000, bedrooms=0, district="Liên Chiểu")
    rw.dispatch()
    assert rw.lead_row(mr, B4) is None, "fixture: B4 must not match the first version"
    assert rw.edit(RENTER_TG, rid, {"max_price": 9_000_000, "accepted_bedrooms": ["studio"],
                                    "areas": ["Liên Chiểu"]})["ok"]
    rw.dispatch()
    rw.dispatch()
    rows = [r for r in rw.lead_rows(mr) if r["broker_id"] == B4]
    assert len(rows) == 1 and rows[0]["status"] == "queued"


# ---- protection: the broker-to-broker flow keeps its behaviour (these are green today and must stay green) -------

def test_PROTECTION_broker_request_still_gets_the_change_limit_notice_on_the_fourth_edit(rw):
    mr = rw.real_request()
    client_id = rw.mrow(mr)["client_id"]
    notices = []
    for i in range(4):
        rw.match.mark_requirement_changed(client_id, ["budget_max"])
        rw.clock.advance(301)
        notices = rw.match.sync_requirement_change(mr, now=rw.clock.t)
    assert [n["kind"] for n in notices] == ["change_limit"]
    assert notices[0]["broker_id"] == REQ_OWNER


def test_PROTECTION_old_broker_request_first_edit_is_due_on_the_next_tick(rw):
    mr = rw.real_request()
    client_id = rw.mrow(mr)["client_id"]
    rw.clock.advance(600)
    rw.match.mark_requirement_changed(client_id, ["budget_max"])
    notices = rw.match.sync_requirement_change(mr, now=rw.clock.t)
    assert [n["kind"] for n in notices] == ["sync_owner"], "X4: the first edit of an old broker request is not delayed"


def test_PROTECTION_broker_holder_text_for_a_broker_request_is_unchanged(rw):
    """The '60 minutes' sentence belongs to broker-to-broker requests; only renter requests lose it."""
    mr = rw.real_request()
    rw.broker(B1)
    rw.propose(B1, mr)
    client_id = rw.mrow(mr)["client_id"]
    rw.match.mark_requirement_changed(client_id, ["budget_max"])
    rw.clock.advance(301)
    holder = [n for n in rw.match.sync_requirement_change(mr, now=rw.clock.t) if n["kind"] == "sync_holder"]
    assert holder and holder[0]["broker_id"] == B1


def test_broker_post_says_pets_only_when_the_renter_has_pets():
    """pets 'none' is truthy: the post used to print 'Có thú cưng' for a renter with no pets."""
    from renter import renter_post
    for value in ("none", "not_allowed", None, ""):
        text = renter_post.build_broker_post({"parsed_fields": {"pets": value, "max_price": 9_000_000}})
        assert "thú cưng" not in text, value
    assert "thú cưng" in renter_post.build_broker_post({"parsed_fields": {"pets": "allowed", "max_price": 9_000_000}})
