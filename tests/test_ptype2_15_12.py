"""PTYPE2 15/12 (Khanh): (A) a first text naming several home types becomes several; (B) the mini app picks several
types (chips + "any type"), the API takes/gives a list; (C) the secretary asks the type too (in test_ptype2_sec_15_12)."""
import datetime as dt
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, datas, env, prod  # noqa: E402,F401

NOW = dt.datetime(2026, 12, 15, 10)
MANY_VI = "Cần thuê biệt thự hoặc nhà phố 3 phòng ngủ ở Sơn Trà, giá dưới 30 triệu"
ONE_VI = "Cần thuê căn hộ 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"
NONE_VI = "Cần thuê 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"


@pytest.fixture(autouse=True)
def _real_steps(env):
    env.auto_ptype = False
    env.auto_sponsored = False
    env.auto_move_in = False
    env.auto_free = False


# ------------------------------------------------------------------ (A) the first text
def test_a_first_text_with_two_types_becomes_a_list():
    rules = prod("renter.renter_rules")
    parsed = rules.read_request(MANY_VI, NOW)["parsed"]
    assert parsed["property_types"] == ["house", "villa"] and "property_type" not in parsed
    assert "property_type_options" not in parsed


def test_the_reader_order_is_the_bot_order():
    from ai import demand_ai
    assert demand_ai._TYPE_ORDER == prod("renter.renter_rules").PTYPES


def test_one_type_keeps_the_single_field_and_none_stays_empty():
    rules = prod("renter.renter_rules")
    one = rules.read_request(ONE_VI, NOW)["parsed"]
    assert one["property_type"] == "apartment" and "property_types" not in one
    none = rules.read_request(NONE_VI, NOW)["parsed"]
    assert "property_type" not in none and "property_types" not in none


def test_ember_skips_the_question_when_the_first_text_named_several(env):
    env.say(U1, MANY_VI)
    draft = env.draft(U1)
    assert draft["parsed"]["property_types"] == ["house", "villa"]
    assert draft["step"] != "ptype"


def test_ember_still_asks_when_the_first_text_named_none(env):
    env.say(U1, NONE_VI)
    assert env.draft(U1)["step"] == "ptype"


def test_the_ai_single_type_next_to_the_rules_list_gives_the_list():
    from ai import demand_ai
    out = demand_ai.normalize_type_options({"property_type": "house", "property_types": ["house", "villa"]})
    assert out["property_types"] == ["house", "villa"] and "property_type" not in out
    assert demand_ai.normalize_type_options({"property_type_options": ["villa"]})["property_type"] == "villa"


# ------------------------------------------------------------------ (B) the app
def _create(env, changes):
    create = prod("renter.renter_create")
    from db import vntime
    base = {"accepted_bedrooms": [2], "areas": ["Sơn Trà"], "max_price": 15_000_000}
    result = create.create_from_app(U1, dict(base, **changes), vntime.now())
    assert result.get("ok"), result
    return json.loads(env.reqs(U1)[-1]["parsed_fields"])


def test_the_app_sends_a_list_and_it_is_stored(env):
    parsed = _create(env, {"property_types": ["villa", "apartment", "house"]})
    assert parsed["property_types"] == ["apartment", "house", "villa"] and "property_type" not in parsed


def test_the_app_sends_one_type_in_a_list_and_gets_the_single_field(env):
    parsed = _create(env, {"property_types": ["villa"]})
    assert parsed["property_type"] == "villa" and "property_types" not in parsed


def test_the_app_sends_an_empty_list_for_any_type(env):
    parsed = _create(env, {"property_types": []})
    assert not parsed.get("property_type") and not parsed.get("property_types")


def test_the_old_single_field_still_works(env):
    parsed = _create(env, {"property_type": "room"})
    assert parsed["property_type"] == "room" and "property_types" not in parsed


def test_a_bad_type_in_the_list_is_refused(env):
    create = prod("renter.renter_create")
    from db import vntime
    result = create.create_from_app(U1, {"property_types": ["castle"], "accepted_bedrooms": [2],
                                         "areas": ["Sơn Trà"], "max_price": 15_000_000}, vntime.now())
    assert result["ok"] is False and result["reason"] == "invalid"


def test_the_page_gives_the_list_for_one_several_and_none():
    rules = prod("renter.renter_rules")
    assert rules.display_view({"parsed_fields": {"property_type": "house"}})["property_types"] == ["house"]
    assert rules.display_view({"parsed_fields": {"property_types": ["room", "house"]}})["property_types"] == ["room", "house"]
    assert rules.display_view({"parsed_fields": {}})["property_types"] == []
    assert rules.edit_view({"parsed_fields": {"property_type": "house"}}).get("property_types") is None   # the stored shape is unchanged


def test_the_draft_page_prefilled_by_the_bot_gives_the_list(env):
    env.say(U1, MANY_VI)
    create = prod("renter.renter_create")
    from db import vntime
    page = create.draft_page(U1, vntime.now())
    assert page["fields"]["property_types"] == ["house", "villa"]
    assert "property_types" in page["options"] and len(page["options"]["property_types"]) == 6


def test_an_edit_with_the_same_types_is_no_change_and_a_new_list_is_saved(env):
    parsed = _create(env, {"property_types": ["house", "villa"]})
    rules = prod("renter.renter_rules")
    from db import vntime
    rid = env.reqs(U1)[-1]["id"]
    same = rules.edit_request(U1, rid, {"property_types": ["villa", "house"]}, vntime.now())
    assert same["ok"] and same["changed"] == []
    one = rules.edit_request(U1, rid, {"property_types": ["room"]}, vntime.now())
    assert one["ok"] and one["changed"] == ["property_types"], one
    saved = json.loads(env.reqs(U1)[-1]["parsed_fields"])
    assert saved["property_type"] == "room" and "property_types" not in saved
    any_type = rules.edit_request(U1, rid, {"property_types": []}, vntime.now())
    assert any_type["ok"] and any_type["changed"] == ["property_types"]
    assert not json.loads(env.reqs(U1)[-1]["parsed_fields"]).get("property_type")


def test_the_form_source_uses_chips_through_the_api_layer():
    source = (HERE.parent / "webapp" / "static" / "v3" / "pages-r3-request.js").read_text(encoding="utf-8")
    assert source.count("multi: true, exclusive: ANY") == 2 and "fetch(" not in source
    forms = (HERE.parent / "webapp" / "static" / "v2" / "forms.js").read_text(encoding="utf-8")
    assert "fields[name].exclusive" in forms


# ------------------------------------------------------------------ mutations
def test_mutation_an_api_that_loses_the_list_goes_red(env, monkeypatch):
    rules = prod("renter.renter_rules")
    real = rules.set_property_types
    monkeypatch.setattr(rules, "set_property_types", lambda fields, chosen: real(fields, chosen[:1]))
    with pytest.raises((AssertionError, KeyError)):
        test_the_app_sends_a_list_and_it_is_stored(env)


def test_mutation_a_reader_that_keeps_only_the_first_type_goes_red(monkeypatch):
    from ai import demand_ai
    real = demand_ai.normalize_type_options
    monkeypatch.setattr(demand_ai, "normalize_type_options",
                        lambda parsed: real(dict(parsed or {}, property_type_options=(parsed or {}).get("property_type_options", [])[:1])))
    with pytest.raises((AssertionError, KeyError)):
        test_a_first_text_with_two_types_becomes_a_list()
