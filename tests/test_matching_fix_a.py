"""MATCHFIX part A3: fixed main baselines and owner popup rules."""
import time

import pytest

import db.matching as matching


BROKER = 9911


def listing(i, *, bedrooms=1, property_type="apartment", price=12_000_000,
            pet_policy=None, photos=1):
    parsed = {"price_vnd": price, "bedrooms": bedrooms,
              "district": "Sơn Trà", "property_type": property_type}
    if pet_policy is not None:
        parsed["pet_policy"] = pet_policy
    return {"id": f"l{i}", "broker_id": BROKER, "status": "submitted",
            "created_at": time.time(), "confirmed_at": time.time(),
            "photo_file_ids": [f"p{x}" for x in range(photos)],
            "parsed": parsed}


def client(i, *, bedrooms=1, property_type=None, accepted=None,
           pets=None, status="new"):
    return {"id": f"c{i}", "broker_id": BROKER, "status": status,
            "budget_min": 10_000_000, "budget_max": 20_000_000,
            "bedrooms": bedrooms, "district": "Sơn Trà", "ward": None,
            "property_type": property_type,
            "accepted_bedrooms": accepted or [], "accepted_areas": [],
            "excluded_areas": [], "pets": pets}


def ids(result):
    return [item["listing"]["id"] for item in result["items"]]


def test_empty_and_whitespace_pet_values_keep_the_fixed_main_baseline(monkeypatch):
    rows = [listing(1, pet_policy="allowed"), listing(2, pet_policy="not_allowed")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    expected_ids = ["l1", "l2"]
    expected_scores = [81.0, 81.0]
    for value in (None, "", "   ", "no", "không", "không có", "ko",
                  "không nuôi", "không nuôi thú cưng", "none", "0"):
        result = matching._rank(rows, client(1, pets=value), 30, False)
        assert ids(result) == expected_ids
        assert [item["score"] for item in result["items"]] == expected_scores
        assert all("pet_note" not in item for item in result["items"])

    # Mutation proof: the A2 empty-string blocker must make this red.
    with pytest.raises(AssertionError):
        monkeypatch.setattr(matching, "_pet_note",
                            lambda row, c: matching.PET_NOT_ALLOWED_REASON
                            if row["parsed"].get("pet_policy") == "not_allowed"
                            and c.get("pets") is not None else None)
        result = matching._rank(rows, client(1, pets=""), 30, False)
        assert all("pet_note" not in item for item in result["items"])


def test_pet_ban_uses_five_point_displayed_score_rule(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    def ranked(allowed_score, banned_score):
        rows = [listing(1, pet_policy="allowed"),
                listing(2, pet_policy="not_allowed")]
        scores = {"l1": allowed_score, "l2": banned_score}
        monkeypatch.setattr(matching, "raw_score",
                            lambda row, c, now=None: scores[row["id"]])
        monkeypatch.setattr(matching, "score",
                            lambda row, c, now=None: scores[row["id"]])
        return matching._rank(rows, client(1, pets="có mèo"), 30, False)

    # Banned 83 vs allowed 80: the 3-point gap is within the pet rule.
    result = ranked(80.0, 83.0)
    assert ids(result) == ["l1", "l2"]
    assert result["items"][1]["pet_note"] == matching.PET_NOT_ALLOWED_REASON

    # Exactly 5 points: the rule no longer applies; score order wins.
    assert ids(ranked(80.0, 85.0)) == ["l2", "l1"]

    # Mutation proof: removing the 5-point rule reverses the 83/80 case.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(matching, "PET_RANK_THRESHOLD", 0.0)
            assert ids(ranked(80.0, 83.0)) == ["l1", "l2"]


def test_done_clients_are_empty_in_client_to_listing_and_listing_to_client(monkeypatch):
    rows = [listing(1)]
    clients = [client(1, status="new"), client(2, status="rented"),
               client(3, status="cancelled")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    monkeypatch.setattr(matching, "list_broker_listings", lambda broker_id, limit: rows)
    monkeypatch.setattr(matching, "list_clients", lambda broker_id, limit: clients)
    monkeypatch.setattr(matching.gate, "usable_listing", lambda broker_id, lid: rows[0])

    for done in clients[1:]:
        result = matching.client_matches(BROKER, done)
        assert result["items"] == []
        assert result["reason"] == "Khách đã đóng, mở lại để ghép"
    reverse = {item["client"]["id"] for item in matching.listing_clients(
        BROKER, {"id": "l1"}, limit=None)["items"]}
    assert reverse == {"c1"}

    # Mutation proof: removing the shared client status rule turns this red.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(matching, "client_is_matchable", lambda c: True)
            assert matching.client_matches(BROKER, clients[1])["items"] == []
    # Context restoration proves the fixed behavior is green again.
    assert matching.client_matches(BROKER, clients[1])["items"] == []


def test_studio_and_one_bedroom_choices_are_a_union(monkeypatch):
    rows = [listing(0, bedrooms=0, property_type="studio"),
            listing(1, bedrooms=1, property_type="studio"),
            listing(2, bedrooms=None, property_type="studio"),
            listing(3, bedrooms=3, property_type="studio"),
            listing(4, bedrooms=0, property_type="apartment"),
            listing(5, bedrooms=1, property_type="room"),
            listing(6, bedrooms=1, property_type="villa"),
            listing(7, bedrooms=1, property_type="house"),
            listing(8, bedrooms=0, property_type="room")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    expected = {"l0", "l1", "l2", "l4", "l5", "l6", "l7"}
    for accepted in (["studio", 1], [0, 1]):
        assert set(ids(matching._rank(rows, client(1, accepted=accepted), 30, False))) == expected

    # Mutation proof: applying only the studio branch loses all normal 1-bedroom types.
    with pytest.raises(AssertionError):
        monkeypatch.setattr(matching, "_accepts_bedroom",
                            lambda row, c: matching._is_studio_listing(row))
        assert set(ids(matching._rank(rows, client(1, accepted=["studio", 1]), 30, False))) == expected


def test_legacy_studio_scoring_and_studio_three_bedroom_exclusion(monkeypatch):
    zero = listing(0, bedrooms=0, property_type="studio")
    one = listing(1, bedrooms=1, property_type="studio")
    empty = listing(2, bedrooms=None, property_type="studio")
    three = listing(3, bedrooms=3, property_type="studio")
    rows = [zero, one, empty, three]
    legacy = client(1, bedrooms=0, property_type="studio")
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, legacy, 30, False)
    assert set(ids(result)) == {"l0", "l1", "l2"}
    assert matching.score(zero, legacy) == matching.score(one, legacy)
    assert matching.score(zero, legacy) == matching.score(empty, legacy)

    # Mutation proof: allowing every studio bedroom makes the 3-bedroom row leak in.
    with pytest.raises(AssertionError):
        monkeypatch.setattr(matching, "_studio_listing_matches", lambda row, c: matching._fold(
            (row.get("parsed") or {}).get("property_type")) == "studio")
        assert set(ids(matching._rank(rows, legacy, 30, False))) == {"l0", "l1", "l2"}


def test_typed_studio_union_keeps_the_client_property_type(monkeypatch):
    rows = [listing(0, bedrooms=0, property_type="studio"),
            listing(1, bedrooms=1, property_type="studio"),
            listing(2, bedrooms=None, property_type="studio"),
            listing(3, bedrooms=0, property_type="apartment"),
            listing(4, bedrooms=1, property_type="apartment"),
            listing(5, bedrooms=1, property_type="room"),
            listing(6, bedrooms=1, property_type="villa"),
            listing(7, bedrooms=0, property_type="room"),
            listing(8, bedrooms=None, property_type="apartment")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)

    typed = client(1, accepted=["studio", 1], property_type="apartment")
    expected = {"l0", "l1", "l2", "l3", "l4"}
    assert set(ids(matching._rank(rows, typed, 30, False))) == expected

    # A no-type client keeps the existing union across every normal 1-bedroom type.
    untyped = client(2, accepted=["studio", 1])
    assert set(ids(matching._rank(rows, untyped, 30, False))) == {
        "l0", "l1", "l2", "l3", "l4", "l5", "l6"}

    # Typed 0-bedroom clients retain their type on the studio branch.
    room_zero = client(3, bedrooms=0, property_type="room")
    assert set(ids(matching._rank(rows, room_zero, 30, False))) == {
        "l0", "l1", "l2", "l7"}

    apartment_zero = client(4, bedrooms=0, property_type="apartment")
    assert set(ids(matching._rank(rows, apartment_zero, 30, False))) == {
        "l0", "l1", "l2", "l3"}

    # Mutation proof: accepting same-type 1PN/empty rows as studio leaks them.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(
                matching, "_accepts_bedroom",
                lambda row, c: (
                    matching._fold((row.get("parsed") or {}).get("property_type")) == "studio"
                    and matching._parsed_number(row, "bedrooms") in (None, 0, 1)
                ) or matching._parsed_number(row, "bedrooms") in matching._bedroom_choices(c))
            assert set(ids(matching._rank(rows, typed, 30, False))) == expected

    # Mutation proof specifically for a typed 0-bedroom client.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(matching, "_studio_listing_matches",
                              lambda row, c: matching._fold(
                                  (row.get("parsed") or {}).get("property_type"))
                              in {"studio", matching._fold(c.get("property_type"))})
            assert set(ids(matching._rank(rows, apartment_zero, 30, False))) == {
                "l0", "l1", "l2", "l3"}


def test_studio_typed_client_matches_zero_bedroom_apartment(monkeypatch):
    rows = [listing(0, bedrooms=0, property_type="studio"),
            listing(1, bedrooms=0, property_type="apartment"),
            listing(2, bedrooms=1, property_type="apartment")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    studio_client = client(1, bedrooms=0, property_type="studio")

    assert set(ids(matching._rank(rows, studio_client, 30, False))) == {"l0", "l1"}

    # Mutation proof: requiring listing type studio drops the approved apartment-0 case.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(
                matching, "_studio_listing_matches",
                lambda row, c: matching._fold(
                    (row.get("parsed") or {}).get("property_type")) == "studio")
            assert set(ids(matching._rank(rows, studio_client, 30, False))) == {"l0", "l1"}


def test_typed_studio_numeric_choice_is_unrestricted_but_typed_apartment_is_not(monkeypatch):
    rows = [listing(0, bedrooms=0, property_type="studio"),
            listing(1, bedrooms=1, property_type="studio"),
            listing(2, bedrooms=1, property_type="apartment"),
            listing(3, bedrooms=1, property_type="villa")]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    studio_client = client(1, property_type="studio", accepted=["studio", 1])
    apartment_client = client(2, property_type="apartment", accepted=["studio", 1])

    assert set(ids(matching._rank(rows, studio_client, 30, False))) == {
        "l0", "l1", "l2", "l3"}
    assert set(ids(matching._rank(rows, apartment_client, 30, False))) == {
        "l0", "l1", "l2"}

    # Mutation proof: the old numeric branch loses apartment 1PN for studio clients.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(
                matching, "_accepts_bedroom",
                lambda row, c: (
                    matching._studio_listing_matches(row, c)
                    if matching._has_studio_choice(c.get("accepted_bedrooms") or [])
                    else False
                ) or (
                    matching._parsed_number(row, "bedrooms") in matching._bedroom_choices(c)
                    and matching._fold((row.get("parsed") or {}).get("property_type"))
                    == matching._fold(c.get("property_type"))
                ))
            assert set(ids(matching._rank(rows, studio_client, 30, False))) == {
                "l0", "l1", "l2", "l3"}

    # Mutation proof: dropping the stated non-studio type restriction admits the villa.
    with pytest.raises(AssertionError):
        with monkeypatch.context() as mutation:
            mutation.setattr(
                matching, "_accepts_bedroom",
                lambda row, c: matching._parsed_number(row, "bedrooms") in
                matching._bedroom_choices(c) or matching._studio_listing_matches(row, c))
            assert set(ids(matching._rank(rows, apartment_client, 30, False))) == {
                "l0", "l1", "l2"}
