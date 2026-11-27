import time
from geo import locations

import pytest

import db
import db.client_rules as client_rules
import db.matching as matching
from broker_clients import feat_clients
from broker_clients import feat_sendclient
from webapp import api


BROKER = 9201


def _stock(area, bedrooms, property_type="apartment"):
    now = time.time()
    return {
        "id": f"{area}-{bedrooms}-{property_type}", "broker_id": BROKER,
        "status": "submitted", "created_at": now, "updated_at": now,
        "confirmed_at": now, "photo_file_ids": ["photo"],
        "view_count": 0, "inquiry_count": 0,
        "parsed": {"price_vnd": 12_000_000, "bedrooms": bedrooms,
                   "district": area, "property_type": property_type},
    }


def _client(**fields):
    value = {"id": "cli:r2", "broker_id": BROKER, "budget_max": 20_000_000,
             "budget_min": None, "bedrooms": None, "district": None,
             "ward": None, "property_type": None}
    value.update(fields)
    return value


def test_one_to_two_bedrooms_accepts_both_values(monkeypatch):
    rows = [_stock("Sơn Trà", 1), _stock("Sơn Trà", 2), _stock("Sơn Trà", 3)]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, _client(accepted_bedrooms=[1, 2]), 30, False)
    assert {item["listing"]["parsed"]["bedrooms"] for item in result["items"]} == {1, 2}
    assert all(item["score"] >= 40 for item in result["items"])


def test_studio_or_one_bedroom_does_not_force_studio_property_type(monkeypatch):
    rows = [_stock("Sơn Trà", 1), _stock("Sơn Trà", 1, "studio"),
            _stock("Sơn Trà", 2)]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, _client(bedrooms=2,
                                          accepted_bedrooms=["studio", 1]), 30, False)
    assert {item["listing"]["id"] for item in result["items"]} == {
        "Sơn Trà-1-apartment", "Sơn Trà-1-studio"}


def test_third_accepted_area_is_included_and_excluded_area_is_removed(monkeypatch):
    rows = [
        _stock("Cẩm Lệ", 1) | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1,
            "district": "Cẩm Lệ", "ward": "Hòa Xuân",
            "property_type": "apartment"}},
        _stock("Cẩm Lệ", 1) | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1,
            "district": "Cẩm Lệ", "ward": "An Khê",
            "property_type": "apartment"}},
    ]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    client = _client(accepted_bedrooms=[1],
                     accepted_areas=["Hải Châu", "Sơn Trà", "Hòa Xuân", "An Khê"],
                     excluded_areas=["An Khê"])
    result = matching._rank(rows, client, 30, False)
    assert [item["listing"]["parsed"]["ward"] for item in result["items"]] == ["Hòa Xuân"]


def test_bot_and_web_scores_and_find_path_are_equal(monkeypatch):
    client = _client(bedrooms=2, accepted_bedrooms=[1, 2],
                     accepted_areas=["Sơn Trà"])
    rows = [_stock("Sơn Trà", 1), _stock("Sơn Trà", 2)]
    monkeypatch.setattr(matching, "list_broker_listings", lambda broker_id, limit: rows)
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    monkeypatch.setattr(feat_sendclient.db, "get_client", lambda client_id: client)
    monkeypatch.setattr(feat_sendclient.db.gate, "requires_tier", lambda *args: True)
    # ACCEPT-REDS 27/11 (G5): d1b9d721 (spec ux-broker-rest 8b) made _match_hits_content read db.gate.real_tier
    # to offer the cross-broker post button; stub the Pro tier so this test never touches a DB.
    monkeypatch.setattr(feat_clients.db.gate, "real_tier", lambda *args, **kwargs: "pro")
    bot_items, automatic = feat_sendclient._candidates(BROKER, client["id"])
    monkeypatch.setattr(api.db, "get_client", lambda client_id: client)
    monkeypatch.setattr(api.gate, "feature_refusal", lambda *args: None)
    web_result, status = api.get_client_matches(BROKER, client["id"], limit=30)
    shared = matching.client_matches(BROKER, client, limit=30)
    assert automatic and status == 200
    expected_ids = {"Sơn Trà-1-apartment", "Sơn Trà-2-apartment"}
    assert {item["id"] for item in bot_items} == expected_ids
    assert {item["id"] for item in web_result["items"]} == expected_ids
    assert [item["id"] for item in bot_items] == [item["id"] for item in web_result["items"]]
    assert [item["score"] for item in shared["items"]] == [
        item["match_score"] for item in web_result["items"]]

    monkeypatch.setattr(feat_clients, "_enrichment_warnings", lambda *args: [])
    captured = []
    original = feat_clients.matching.client_matches
    monkeypatch.setattr(feat_clients.matching, "client_matches",
                        lambda *args, **kwargs: captured.append(
                            original(*args, **kwargs)) or captured[-1])
    _text, kb, _matches, _warnings = feat_clients._match_hits_content(BROKER, client["id"], client, "anh", 8, [])
    callbacks = [b.callback_data for row in kb.inline_keyboard for b in row]
    assert f"client:xpost:{client['id']}" in callbacks, callbacks   # Pro tier sees "Đăng tìm liên môi giới"
    assert captured and [item["listing"]["id"] for item in captured[-1]["items"]] == [
        item["id"] for item in web_result["items"]]


def test_client_lists_are_stored_and_returned_as_lists(tmp_path):
    path = str(tmp_path / "clients.db")
    db.init_db(path); db.init_db(path)
    db.get_or_create_broker(BROKER, path=path)
    client_id = db.create_client(
        BROKER, requirements={"accepted_bedrooms": ["studio", 1],
        "accepted_areas": ["Sơn Trà", "Hải Châu"],
        "excluded_areas": ["Ngũ Hành Sơn"]}, path=path)
    client = db.get_client(client_id, path=path)
    assert client["accepted_bedrooms"] == ["studio", 1]
    assert client["accepted_areas"] == ["Sơn Trà", "Hải Châu"]
    assert client["excluded_areas"] == ["Ngũ Hành Sơn"]


def test_studio_only_matches_studio_recorded_as_one_bedroom(monkeypatch):
    row = _stock("Sơn Trà", 1, "studio")
    distractor = _stock("Sơn Trà", 1, "apartment")
    monkeypatch.setattr(matching, "is_sendable", lambda item: True)
    result = matching._rank([row, distractor], _client(accepted_bedrooms=["studio"]), 30, False)
    assert [item["listing"]["id"] for item in result["items"]] == [row["id"]]


def test_area_and_bedroom_list_are_each_score_aware(monkeypatch):
    row = _stock("Ngũ Hành Sơn", 1)
    monkeypatch.setattr(matching, "is_sendable", lambda item: True)
    list_client = _client(bedrooms=None, accepted_bedrooms=[1],
                          accepted_areas=["Ngũ Hành Sơn"])
    scalar_client = _client(bedrooms=1, district="Ngũ Hành Sơn")
    assert matching.raw_score(row, list_client) == matching.raw_score(row, scalar_client)


def test_empty_excluded_area_does_not_remove_every_listing(monkeypatch):
    rows = [_stock("Sơn Trà", 1), _stock("Thanh Khê", 1)]
    monkeypatch.setattr(matching, "is_sendable", lambda item: True)
    result = matching._rank(rows, _client(
        accepted_areas=["Sơn Trà", "Thanh Khê"],
        excluded_areas=["", "Thanh Khê"]), 30, False)
    assert [item["listing"]["parsed"]["district"] for item in result["items"]] == ["Sơn Trà"]


@pytest.mark.parametrize("field,value,reason", [
    ("accepted_bedrooms", ["abc"], "not_a_number"),
    ("accepted_bedrooms", [99], "out_of_range"),
    ("accepted_areas", ["Not A Real Area"], "not_in_catalog"),
])
def test_invalid_choice_lists_are_rejected(field, value, reason, tmp_path):
    path = str(tmp_path / "invalid.db")
    db.init_db(path); db.get_or_create_broker(BROKER, path=path)
    with pytest.raises(db.FieldError) as exc:
        db.create_client(BROKER, requirements={field: value}, path=path)
    assert exc.value.field == field and exc.value.reason == reason


def test_bot_and_web_edits_preserve_or_replace_lists_consistently(tmp_path, monkeypatch):
    path = str(tmp_path / "edits.db")
    db.init_db(path); db.get_or_create_broker(BROKER, path=path)
    cid = db.create_client(BROKER, requirements={"bedrooms": 1,
        "accepted_bedrooms": [1, 2], "accepted_areas": ["Sơn Trà", "Hải Châu"],
        "excluded_areas": ["Thanh Khê"]}, path=path)
    db_path = path
    monkeypatch.setattr(client_rules.clients, "get_client",
                        lambda client_id, broker_id=None, path=None: db.get_client(
                            client_id, path=db_path, broker_id=broker_id))
    from intake import parser
    monkeypatch.setattr(parser, "parse_query", lambda text, **_kw: {"max_price": 12_000_000})
    merged = client_rules.merge_requirements(BROKER, cid, "ngân sách 12tr")
    db.update_client(cid, path=path, requirements=merged)
    kept = db.get_client(cid, path=path)
    assert kept["accepted_bedrooms"] == [1, 2]
    assert kept["accepted_areas"] and kept["excluded_areas"]
    monkeypatch.setattr(parser, "parse_query", lambda text, **_kw: {"bedrooms": 3})
    db.update_client(cid, path=path,
                     requirements=client_rules.merge_requirements(BROKER, cid, "3PN"))
    assert db.get_client(cid, path=path)["accepted_bedrooms"] == [3]
    db.update_client(cid, path=path, bedrooms=2)
    assert db.get_client(cid, path=path)["accepted_bedrooms"] == [2]


def test_single_district_edit_replaces_area_list_but_budget_keeps_it(tmp_path):
    path = str(tmp_path / "district-edit.db")
    db.init_db(path); db.get_or_create_broker(BROKER, path=path)
    cid = db.create_client(BROKER, requirements={
        "district": "Sơn Trà", "accepted_areas": ["Sơn Trà", "Hải Châu"],
        "accepted_bedrooms": [1]}, path=path)
    db.update_client(cid, path=path, budget_max=15_000_000)
    assert db.get_client(cid, path=path)["accepted_areas"] == ["Sơn Trà", "Hải Châu"]
    db.update_client(cid, path=path, district="Thanh Khê")
    changed = db.get_client(cid, path=path)
    assert changed["district"] == "Thanh Khê"
    assert changed["accepted_areas"] == ["Thanh Khê"]
    db.update_client(cid, path=path, requirements={"district": "Hải Châu"})
    assert db.get_client(cid, path=path)["accepted_areas"] == ["Hải Châu"]


def test_excluded_new_ward_matches_only_that_ward(tmp_path, monkeypatch):
    rows = [
        _stock("Cẩm Lệ", 1, "apartment") | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1,
            "district": "Cẩm Lệ", "ward": "Hòa Xuân",
            "property_type": "apartment"}},
        _stock("Cẩm Lệ", 1, "apartment") | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1,
            "district": "Cẩm Lệ", "property_type": "apartment"}},
    ]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, _client(
        accepted_areas=["Cẩm Lệ"], excluded_areas=["An Khê"]), 30, False)
    assert len(result["items"]) == 2


@pytest.mark.parametrize("district, excluded_ward, kept_ward", [
    ("Hải Châu", "Hòa Cường", "Hải Châu"),
    ("Sơn Trà", "An Hải", "Sơn Trà"),
])
def test_excluding_one_new_ward_keeps_district_only_and_other_ward(
        district, excluded_ward, kept_ward, monkeypatch):
    rows = [
        _stock(district, 1) | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1, "district": district,
            "property_type": "apartment"}},
        _stock(district, 1) | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1, "district": district,
            "ward": kept_ward, "property_type": "apartment"}},
        _stock(district, 1) | {"parsed": {
            "price_vnd": 12_000_000, "bedrooms": 1, "district": district,
            "ward": excluded_ward, "property_type": "apartment"}},
    ]
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    result = matching._rank(rows, _client(
        accepted_areas=[district], excluded_areas=[excluded_ward]), 30, False)
    assert [item["listing"]["parsed"].get("ward") for item in result["items"]] == [
        None, kept_ward]


def test_excluding_every_non_district_new_ward_never_drops_district_only_listing(
        monkeypatch):
    entries = list(locations._load()["unit_map"].values())
    assert len(entries) == 94
    old_districts = {matching._fold(name) for name in locations.OLD_DISTRICTS}
    wards = [entry for entry in entries
             if matching._fold(entry["new_unit"]) not in old_districts]
    assert wards
    monkeypatch.setattr(matching, "is_sendable", lambda row: True)
    for entry in wards:
        district = entry["old_districts"][0]
        row = _stock(district, 1)
        assert not matching._excluded_area_matches(
            row, entry["new_unit"]), entry["new_unit"]


def test_setting_bedroom_list_sets_display_scalar_and_scalar_replaces_list(tmp_path):
    path = str(tmp_path / "bedroom-consistency.db")
    db.init_db(path); db.get_or_create_broker(BROKER, path=path)
    cid = db.create_client(BROKER, requirements={
        "bedrooms": 2, "accepted_bedrooms": [1, 2]}, path=path)
    first = db.get_client(cid, path=path)
    assert first["bedrooms"] == 1
    assert first["accepted_bedrooms"] == [1, 2]
    db.update_client(cid, path=path, accepted_bedrooms=[2, "studio"])
    second = db.get_client(cid, path=path)
    assert second["bedrooms"] == 2
    assert second["accepted_bedrooms"] == [2, "studio"]
    db.update_client(cid, path=path, bedrooms=3)
    third = db.get_client(cid, path=path)
    assert third["bedrooms"] == 3
    assert third["accepted_bedrooms"] == [3]
