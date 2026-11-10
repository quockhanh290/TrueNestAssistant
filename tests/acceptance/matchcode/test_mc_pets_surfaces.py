"""MATCHCODE acceptance: pet rule C and the note surfaces, bot = web.

Written by the gate (round 0, base 7328549). The coder must not edit this file (R21).
Owner decision 09/11 (C): a pet owner meets small_only -> still matches, with the
note "chỉ nhận thú cưng nhỏ".  Decision 31/10 kept: a RENTER request with pets
drops not_allowed; a broker's client keeps it (ranked low + negotiation note,
db/matching.py PET_NOT_ALLOWED_NOTE); unknown policy still matches.
"""
import pytest

import db
import db.matching as matching
from db import renter
from mc_harness import (UID, BotSession, client, fold, fresh_db, listing,  # noqa: F401
                        ranked_items, web_call, web_match_ids)

PRE = pytest.mark.xfail(strict=True, reason="MATCHCODE pre-code")


def _note(item):
    return fold(item.get("pet_note_text") or "")


@PRE
def test_small_only_matches_with_small_pet_note(fresh_db):
    small = listing(photos=3, pet_policy="small_only")
    cid = client(pets="1 mèo")
    items = {i["listing"]["id"]: i for i in ranked_items(cid)}
    assert small in items
    assert "thu cung nho" in _note(items[small])
    assert "thuong luong" not in _note(items[small])   # not the ban note
    ids, body = web_match_ids(cid)
    web_item = next(i for i in body["items"] if i["id"] == small)
    assert "thu cung nho" in fold(web_item.get("pet_note"))


def test_small_only_still_matches_and_no_note_without_pets(fresh_db):
    small = listing(photos=3, pet_policy="small_only")
    cid = client()
    items = {i["listing"]["id"]: i for i in ranked_items(cid)}
    assert small in items
    assert not items[small].get("pet_note_text")


def test_broker_client_keeps_banned_listing_with_negotiation_note(fresh_db):
    banned = listing(photos=3, pet_policy="not_allowed")
    unknown = listing(photos=3)
    cid = client(pets="1 chó")
    items = {i["listing"]["id"]: i for i in ranked_items(cid)}
    assert set(items) == {banned, unknown}
    # db/matching.py PET_NOT_ALLOWED_NOTE
    assert items[banned]["pet_note_text"] == matching.PET_NOT_ALLOWED_NOTE
    assert [i["listing"]["id"] for i in ranked_items(cid)] == [unknown, banned]


def test_renter_request_with_pets_drops_banned_keeps_small_and_unknown(fresh_db):
    banned = listing(photos=3, pet_policy="not_allowed")
    small = listing(photos=3, pet_policy="small_only")
    unknown = listing(photos=3)
    request = {"broker_id": renter.PLATFORM_BROKER_ID, "budget_max": 15_000_000,
               "bedrooms": 2, "district": "Sơn Trà", "pets": "1 mèo", "status": "new"}
    got = {i["listing"]["id"] for i in matching.responder_candidates(UID, request)["items"]}
    assert got == {small, unknown}
    assert banned not in got


# ---------------------------------------------------------- fit note surfaces
@PRE
def test_bot_and_web_show_the_same_order_and_the_fit_note(fresh_db):
    plain = listing(photos=4, price_vnd=10_000_000)
    pool = listing(photos=3, price_vnd=11_000_000, amenities=["pool"], view=["sea"])
    cid = client(want_amenities=["pool"], want_views=["sea"])
    shared = [i["listing"]["id"] for i in ranked_items(cid)]
    assert shared == [pool, plain]
    ids, body = web_match_ids(cid)
    assert ids == shared
    first = body["items"][0]
    assert {"amenity:pool", "view:sea"} <= set(first.get("fit_matched") or [])
    assert "ho boi" in fold(first.get("fit_note")) and "bien" in fold(first.get("fit_note"))
    assert not body["items"][1].get("fit_note")
    text = BotSession(UID).tap(f"client:match:{cid}")
    # bot list order: 11tr (pool) before 10tr (plain); note line under it
    assert text.index("11tr") < text.index("10tr")
    block = text[text.index("11tr"):text.index("10tr")]
    assert "ho boi" in fold(block) and "bien" in fold(block)


@PRE
def test_fit_note_text_vi_and_en():
    fit_note_text = getattr(matching, "fit_note_text", None)   # spec 4.1
    assert fit_note_text is not None
    vi = fit_note_text(["amenity:pool", "view:sea", "foreigner_ok", "ev"], "vi")
    en = fit_note_text(["amenity:pool", "view:sea", "foreigner_ok", "ev"], "en")
    assert "ho boi" in fold(vi) and "bien" in fold(vi) and "nuoc ngoai" in fold(vi)
    assert "pool" in en.lower() and "sea" in en.lower() and "foreign" in en.lower()
    assert fit_note_text([], "vi") in (None, "")


@PRE
def test_listing_to_clients_direction_uses_the_same_soft_points(fresh_db):
    lid = listing(photos=3, amenities=["pool"], foreigner_ok="yes")
    plain = client()
    wants = client(want_amenities=["pool"], needs_foreigner_ok=True)
    result = matching.listing_clients(UID, {"id": lid}, limit=None)
    items = {i["client"]["id"]: i for i in result["items"]}
    assert set(items) == {plain, wants}
    assert items[wants]["raw_score"] > items[plain]["raw_score"]
    assert result["items"][0]["client"]["id"] == wants
    assert "amenity:pool" in (items[wants].get("fit_matched") or [])
