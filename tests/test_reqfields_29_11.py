"""REQFIELDS (Khanh 29/11): a client's need is read by the fields a standard listing post carries.

Entry points are the real ones: ``broker_clients.client_request.parse_client_request`` (the reader shared by
the match, inline @bot, guest mode and the secretary) and ``db.matching._rank`` (the one ranking path).
Rule under test (db/request_fields.py): a listing that states the opposite is dropped, a listing without the
value is kept and ranked after a clear match, a clear match earns points.
"""
import time

import pytest

import db.matching as matching
import db.request_fields as request_fields
from broker_clients.client_request import parse_client_request

BROKER = 9929


# ---------------------------------------------------------------- helpers
def read(text):
    return parse_client_request(text)


def listing(i, **parsed_extra):
    parsed = {"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment"}
    parsed.update(parsed_extra)
    return {"id": f"l{i}", "broker_id": BROKER, "status": "submitted", "created_at": time.time(),
            "confirmed_at": time.time(), "photo_file_ids": ["p1"], "parsed": parsed}


def client(text):
    return {"id": "c1", "broker_id": BROKER, "status": "new", "budget_min": None, "budget_max": 20_000_000,
            "bedrooms": 2, "district": "Sơn Trà", "ward": None, "property_type": None,
            "accepted_bedrooms": [], "accepted_areas": [], "excluded_areas": [], "pets": None,
            "requirements_raw": text}


def ranked(rows, text, monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, client(text), 30, False)
    return [item["listing"]["id"] for item in result["items"]]


# ---------------------------------------------------------------- the reported bug
def test_the_reported_sentence_reads_floor_and_pet():
    out = read("2pn sơn trà tầng cao nuôi pet")
    assert out["bedrooms"] == 2 and out["district"] == "Sơn Trà"
    assert out["high_floor"] is True and out["pets_required"] is True      # was missing before REQFIELDS


@pytest.mark.parametrize("text", ["2PN Sơn Trà có thú cưng", "2PN Sơn Trà, nuôi 2 con mèo", "2PN Sơn Trà couple and cat",
                                  "2BR Son Tra I have a dog", "2PN Sơn Trà cho nuôi pet", "2PN Sơn Trà nuôi chó nhỏ",
                                  "2BR Son Tra I have one elderly cat", "2BR Son Tra dog friendly"])
def test_pets_are_read_in_vietnamese_plain_and_english(text):
    assert read(text)["pets_required"] is True


# R17: as many must-stay-empty probes as must-read probes
@pytest.mark.parametrize("text", [
    "2PN Sơn Trà nhà có nuôi chó",                    # the house keeps a dog: not the client's need
    "2PN Sơn Trà chủ nhà nuôi mèo",                   # landlord's cat
    "2PN Sơn Trà no pets please",
    "2PN Sơn Trà không nuôi pet",
    "2BR Son Tra need a pet sitter for the week",     # pet sitter is a service
    "2BR Son Tra the landlord has a dog",
    "2BR Son Tra I have no problem with pets nearby",
    "2BR Son Tra close to a dog park",
])
def test_pet_traps_stay_empty(text):
    assert "pets_required" not in read(text)


@pytest.mark.parametrize("text, expected", [
    ("2PN Sơn Trà tầng cao", {"high_floor": True}),
    ("2PN Sơn Trà high floor", {"high_floor": True}),
    ("2PN Sơn Trà từ tầng 5 trở lên", {"min_floor": 5}),
    ("2BR Son Tra not ground floor", {"min_floor": 2}),
    ("2BR Son Tra third floor or higher", {"min_floor": 3}),
    ("2PN Sơn Trà không ở tầng 1", {"min_floor": 2}),
])
def test_floor_wants_are_read(text, expected):
    out = read(text)
    assert {k: out[k] for k in expected} == expected


@pytest.mark.parametrize("text", [
    "2PN Sơn Trà không cần tầng cao",
    "2BR Son Tra no need for a high floor",
    "2PN Sơn Trà tầng 1 cũng được",
    "2PN Sơn Trà tầng cao không quan trọng",
    "Tìm nhà 2PN Sơn Trà, tầng 1 lắp kho lạnh",
    "2BR Son Tra not necessarily high floor",
])
def test_floor_traps_stay_empty(text):
    out = read(text)
    assert "high_floor" not in out and "min_floor" not in out


@pytest.mark.parametrize("text, expected", [
    ("2PN Sơn Trà fully furnished", "full"),
    ("2PN Sơn Trà nội thất đầy đủ", "full"),
    ("2PN Sơn Trà nội thất cơ bản", "basic"),
    ("2BR Son Tra furnished", "basic"),
])
def test_furnishing_levels(text, expected):
    assert read(text)["furnishing"] == expected


@pytest.mark.parametrize("text", ["2PN Sơn Trà fully equipped kitchen", "2PN Sơn Trà không cần nội thất đầy đủ",
                                  "2BR Son Tra unfurnished is fine"])
def test_furnishing_traps_do_not_ask_for_furniture(text):
    assert read(text).get("furnishing") in (None, "empty")


def test_bathrooms_and_area_are_read_but_a_layout_or_a_bare_size_is_not():
    out = read("2PN 2WC Sơn Trà tối thiểu 60m²")
    assert out["min_bathrooms"] == 2 and out["min_area_m2"] == 60
    assert read("2PN Sơn Trà ít nhất 40-50 mét vuông")["min_area_m2"] == 40
    assert read("2BR Son Tra at least 50 m²")["min_area_m2"] == 50
    for text in ("2PN 1WC Sơn Trà", "2PN Sơn Trà 60m2 là đẹp", "2PN Sơn Trà phòng tắm riêng"):
        out = read(text)
        assert not {"min_bathrooms", "min_area_m2"} & set(out)


# ---------------------------------------------------------------- the one rule, through the ranking path
def test_a_listing_that_forbids_pets_is_dropped_unknown_is_kept_after_a_clear_match(monkeypatch):
    rows = [listing(1, pet_policy="not_allowed"), listing(2), listing(3, pet_policy="allowed")]
    assert ranked(rows, "2PN Sơn Trà nuôi pet", monkeypatch) == ["l3", "l2"]   # l1 dropped, clear match first


def test_without_the_want_nothing_changes(monkeypatch):
    rows = [listing(1, pet_policy="not_allowed"), listing(2)]
    assert sorted(ranked(rows, "2PN Sơn Trà", monkeypatch)) == ["l1", "l2"]
    assert sorted(ranked(rows, "2PN Sơn Trà nhà có nuôi chó", monkeypatch)) == ["l1", "l2"]
    assert sorted(ranked(rows, "2PN Sơn Trà no pets", monkeypatch)) == ["l1", "l2"]


def test_small_only_and_ask_are_not_a_ban(monkeypatch):
    rows = [listing(1, pet_policy="small_only"), listing(2, pet_policy="ask")]
    assert sorted(ranked(rows, "2PN Sơn Trà nuôi pet", monkeypatch)) == ["l1", "l2"]


def test_high_floor_keeps_a_low_listing_ranks_it_last_and_a_high_one_first(monkeypatch):
    # Khanh 30/11 replaced the 29/11 drop: a high floor is a preference only, a low floor is kept and ranked last
    rows = [listing(1, floor_number=1), listing(2), listing(3, floor_number=15), listing(4, floor_number=5)]
    order = ranked(rows, "2PN Sơn Trà tầng cao", monkeypatch)
    assert order[0] == "l3" and order[-1] == "l1" and set(order) == {"l1", "l2", "l3", "l4"}


def test_min_floor_uses_the_stated_floor_only(monkeypatch):
    rows = [listing(1, floor_number=3), listing(2, floor_number=9), listing(3)]
    assert sorted(ranked(rows, "2PN Sơn Trà từ tầng 5 trở lên", monkeypatch)) == ["l2", "l3"]


def test_full_furnishing_drops_an_empty_listing_but_not_a_basic_one(monkeypatch):
    rows = [listing(1, furnishing="empty"), listing(2, furnishing="basic"), listing(3, furnishing="full"), listing(4)]
    order = ranked(rows, "2PN Sơn Trà fully furnished", monkeypatch)
    assert "l1" not in order and order[0] == "l3" and set(order) == {"l2", "l3", "l4"}


def test_asking_for_an_empty_place_never_drops_a_furnished_one(monkeypatch):
    rows = [listing(1, furnishing="full"), listing(2, furnishing="empty")]
    assert sorted(ranked(rows, "2PN Sơn Trà nhà trống không nội thất", monkeypatch)) == ["l1", "l2"]


def test_bathrooms_and_area_use_the_stated_values(monkeypatch):
    rows = [listing(1, bathrooms=1, area_m2=70), listing(2, bathrooms=2, area_m2=70),
            listing(3, bathrooms=2, area_m2=45), listing(4)]
    order = ranked(rows, "2PN 2WC Sơn Trà tối thiểu 60m²", monkeypatch)
    assert set(order) == {"l2", "l4"} and order[0] == "l2"


def test_explicit_keys_on_the_client_row_are_used_before_the_raw_text(monkeypatch):
    c = client("")
    c["pets_required"] = True
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    out = matching._rank([listing(1, pet_policy="not_allowed"), listing(2)], c, 30, False)
    assert [i["listing"]["id"] for i in out["items"]] == ["l2"]


def test_the_listing_side_uses_the_same_rule(monkeypatch):
    # the reverse path (a listing -> its clients) runs the same hard filter
    assert matching._passes_hard(listing(1, pet_policy="not_allowed"), client("2PN Sơn Trà nuôi pet")) is False
    assert matching._passes_hard(listing(1, pet_policy="allowed"), client("2PN Sơn Trà nuôi pet")) is True


def test_criteria_dict_keeps_the_new_wants():
    c = client("x")
    c["pets_required"] = True
    criteria = matching.client_criteria(c)
    assert criteria["pets_required"] is True and criteria["requirements_raw"] == "x"


# ---------------------------------------------------------------- mutation proofs (R5): remove the rule, the drop is gone
def test_mutation_removing_the_drop_rule_changes_the_outcome(monkeypatch):
    rows = [listing(1, pet_policy="not_allowed"), listing(2, pet_policy="allowed")]
    assert ranked(rows, "2PN Sơn Trà nuôi pet", monkeypatch) == ["l2"]
    monkeypatch.setattr(request_fields, "hard_violation", lambda *_a, **_k: False)
    assert sorted(ranked(rows, "2PN Sơn Trà nuôi pet", monkeypatch)) == ["l1", "l2"]


def test_mutation_removing_the_soft_points_changes_the_order(monkeypatch):
    rows = [listing(1), listing(2, pet_policy="allowed")]
    assert ranked(rows, "2PN Sơn Trà nuôi pet", monkeypatch) == ["l2", "l1"]
    monkeypatch.setattr(request_fields, "soft_parts", lambda *_a, **_k: {})
    scored = matching._rank(rows, client("2PN Sơn Trà nuôi pet"), 30, False)["items"]
    assert scored[0]["score"] == scored[1]["score"]


# ---------------------------------------------------------------- FIX4 round 2 (Khanh 30/11): a high floor is a preference only
LOW_NOTE = "Tầng thấp, khách muốn tầng cao"


def test_a_low_floor_stays_in_the_results_with_a_short_note(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    rows = [listing(1, floor_number=1), listing(2, floor_number=15), listing(3)]
    items = {i["listing"]["id"]: i for i in matching._rank(rows, client("2PN Sơn Trà tầng cao"), 30, False)["items"]}
    assert set(items) == {"l1", "l2", "l3"}
    assert items["l1"]["floor_note_text"] == LOW_NOTE
    assert "floor_note_text" not in items["l2"] and "floor_note_text" not in items["l3"]   # high / unknown: no note
    assert items["l1"]["score"] < items["l3"]["score"] < items["l2"]["score"]


def test_the_note_is_shown_only_when_the_client_wants_a_high_floor(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    item = matching._rank([listing(1, floor_number=1)], client("2PN Sơn Trà"), 30, False)["items"][0]
    assert "floor_note_text" not in item
    house = matching._rank([listing(1, property_type="house", floor_number=1)], client("2PN Sơn Trà tầng cao"), 30, False)
    assert "floor_note_text" not in house["items"][0]


def test_listing_to_clients_keeps_the_client_who_wants_a_high_floor(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    row = listing(1, floor_number=1)
    wants, plain = client("2PN Sơn Trà tầng cao"), dict(client("2PN Sơn Trà"), id="c2")
    monkeypatch.setattr(matching.gate, "usable_listing", lambda broker_id, lid: row)
    monkeypatch.setattr(matching, "list_clients", lambda broker_id, limit=None: [wants, plain])
    items = {i["client"]["id"]: i for i in matching.listing_clients(BROKER, row, limit=None)["items"]}
    assert set(items) == {"c1", "c2"}
    assert items["c1"]["floor_note_text"] == LOW_NOTE and "floor_note_text" not in items["c2"]


def test_the_other_broker_direction_keeps_a_low_floor_too(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    rows = [listing(1, floor_number=1), listing(2, floor_number=15)]
    monkeypatch.setattr(matching, "list_broker_listings", lambda broker_id, limit=None: rows)
    items = matching.responder_candidates(BROKER, client("2PN Sơn Trà tầng cao"))["items"]
    assert [i["listing"]["id"] for i in items] == ["l2", "l1"]
    assert items[1]["floor_note_text"] == LOW_NOTE


def test_the_mini_app_payload_carries_the_note():
    from db import send_rules
    candidate = {"floor_note_text": LOW_NOTE, "listing": listing(1, floor_number=1), "score": 50, "raw_score": 50}
    src = open(send_rules.__file__, encoding="utf-8").read()
    assert '"floor_note": (candidate or {}).get("floor_note_text")' in src
    web = open(matching.__file__.replace("db\\matching.py", "webapp\\static\\v3\\pages-matches.js")
               .replace("db/matching.py", "webapp/static/v3/pages-matches.js"), encoding="utf-8").read()
    assert web.count("floor_note") == 2


def test_mutation_a_low_floor_back_to_a_violation_drops_it(monkeypatch):
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    rows = [listing(1, floor_number=1), listing(2, floor_number=15)]
    assert len(matching._rank(rows, client("2PN Sơn Trà tầng cao"), 30, False)["items"]) == 2
    monkeypatch.setattr(request_fields, "check_high_floor",
                        lambda parsed: request_fields.VIOLATES if (parsed.get("floor_number") or 99) <= 2 else request_fields.MATCH)
    assert [i["listing"]["id"] for i in matching._rank(rows, client("2PN Sơn Trà tầng cao"), 30, False)["items"]] == ["l2"]