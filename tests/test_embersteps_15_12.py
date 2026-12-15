"""EMBERSTEPS 15/12 (Khanh): two more steps in the renter bot's (Ember) draft flow.

1. "Loại nhà" (ptype), right after the budget: several of the six home types, "any type", Done. Skipped when the first
   text already named a type. Several types are stored so the matcher keeps a home of ANY chosen type.
2. "Căn tài trợ" (sponsored), after "anything else?": asked only while the admin switch is on and the renter never
   chose; the answer goes where the card's box writes (the draft value, written when the request is sent).
The secretary shares renter_rules but never gets either step."""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, FULL_VI, data_with, datas, env, prod  # noqa: E402,F401

NO_TYPE_VI = "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"
WITH_TYPE_VI = "Cần thuê căn hộ 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"


@pytest.fixture(autouse=True)
def _real_steps(env):
    env.auto_ptype = False
    env.auto_sponsored = False
    env.auto_move_in = False
    env.auto_free = False


@pytest.fixture
def switch(monkeypatch):
    from db import sponsor_offers
    state = {"on": True}
    monkeypatch.setattr(sponsor_offers, "enabled", lambda path=None: state["on"])
    return state


def _buttons_road(env):
    out = env.cmd(U1, "start")
    out = env.tap(U1, data_with(out, "rb:mode:").rsplit(":", 1)[0] + ":ask")
    token = env.draft(U1)["token"]
    return env.tap(U1, f"rb:bud:{token}:15"), token


def _to_free_skipped(env, text=NO_TYPE_VI, ptype=True):
    """A typed text, every earlier question answered, the free question skipped. Returns the output after the skip."""
    out = env.say(U1, text)
    if ptype:
        out = env.tap(U1, [d for d in datas(out, "rb:pt:") if d.endswith(":any")][0])
    out = env.tap(U1, [d for d in datas(out, "rb:mi:") if d.endswith(":unsure")][0])
    return env.tap(U1, [d for d in datas(out, "rb:fr:") if d.endswith(":skip")][0])


# ------------------------------------------------------------------ ptype
def test_the_type_question_comes_right_after_the_budget(env):
    out, token = _buttons_road(env)
    assert env.draft(U1)["step"] == "ptype"
    rules = prod("renter.renter_rules")
    for kind in rules.PTYPES:
        assert f"rb:pt:{token}:{kind}" in datas(out, "rb:pt:")
    assert f"rb:pt:{token}:any" in datas(out, "rb:pt:") and f"rb:pt:{token}:done" in datas(out, "rb:pt:")
    assert not datas(out, "rb:bed:"), "the bedroom question waits for the type"


def test_the_six_types_are_the_schema_types():
    rules = prod("renter.renter_rules")
    assert set(rules.PTYPES) == set(rules.schema.PROPERTY_TYPES) and len(rules.PTYPES) == 6


def test_several_types_can_be_chosen_and_are_stored(env):
    _, token = _buttons_road(env)
    for kind in ("apartment", "house"):
        env.tap(U1, f"rb:pt:{token}:{kind}")
    out = env.tap(U1, f"rb:pt:{token}:house")                 # a second tap un-picks
    out = env.tap(U1, f"rb:pt:{token}:villa")
    parsed = env.draft(U1)["parsed"]
    assert parsed["property_types"] == ["apartment", "villa"] and "property_type" not in parsed
    assert env.draft(U1)["step"] == "ptype"
    label = prod("renter.renter_text").get("edit_property_apartment", "vi")
    assert ("✓ " + label) in " ".join(b[0] for b in __import__("cb_harness").all_buttons(out))
    out = env.tap(U1, f"rb:pt:{token}:done")
    assert env.draft(U1)["step"] == "bedrooms" and datas(out, "rb:bed:")
    assert env.draft(U1)["parsed"]["kho_ptype_asked"] is True


def test_one_type_keeps_the_old_single_field(env):
    _, token = _buttons_road(env)
    env.tap(U1, f"rb:pt:{token}:house")
    parsed = env.draft(U1)["parsed"]
    assert parsed["property_type"] == "house" and "property_types" not in parsed


def test_done_with_nothing_chosen_is_refused(env):
    _, token = _buttons_road(env)
    env.tap(U1, f"rb:pt:{token}:done")
    assert env.draft(U1)["step"] == "ptype"


def test_any_type_means_no_filter_and_moves_on(env):
    _, token = _buttons_road(env)
    env.tap(U1, f"rb:pt:{token}:house")
    out = env.tap(U1, f"rb:pt:{token}:any")
    parsed = env.draft(U1)["parsed"]
    assert "property_type" not in parsed and "property_types" not in parsed and parsed["kho_ptype_asked"] is True
    assert env.draft(U1)["step"] == "bedrooms" and datas(out, "rb:bed:")


def test_a_type_already_in_the_first_text_skips_the_step(env):
    out = env.say(U1, WITH_TYPE_VI)
    assert env.draft(U1)["parsed"]["property_type"] == "apartment"
    assert env.draft(U1)["step"] == "move_in" and not datas(out, "rb:pt:")


def test_a_text_without_a_type_asks_for_it(env):
    out = env.say(U1, NO_TYPE_VI)
    assert env.draft(U1)["step"] == "ptype" and datas(out, "rb:pt:")


def test_the_question_is_asked_once_an_edit_does_not_ask_again(env):
    _to_free_skipped(env)
    assert env.draft(U1)["step"] == "confirm"
    token = env.draft(U1)["token"]
    env.tap(U1, f"rb:edit:{token}")
    out = env.say(U1, "Cần thuê căn 3 phòng ngủ ở Sơn Trà, giá dưới 15 triệu")
    assert not datas(out, "rb:pt:")


def test_the_card_shows_the_chosen_types(env):
    _, token = _buttons_road(env)
    env.tap(U1, f"rb:pt:{token}:apartment")
    env.tap(U1, f"rb:pt:{token}:house")
    env.tap(U1, f"rb:pt:{token}:done")
    feat = prod("renter.feat_renter")
    text = prod("renter.renter_text")
    parts = feat._extras_parts(env.draft(U1)["parsed"], "vi")
    assert text.get("edit_property_apartment", "vi") in parts and text.get("edit_property_house", "vi") in parts


def test_the_draft_mark_never_reaches_the_request(env, switch):
    out = _to_free_skipped(env)
    out = env.tap(U1, [d for d in datas(out, "rb:sq:") if d.endswith(":no")][0])
    env.tap(U1, data_with(out, "rb:ok:"))
    fields = env.reqs(U1)[-1]["parsed_fields"]
    assert "kho_ptype_asked" not in fields and "kho_sponsored_asked" not in fields


# ------------------------------------------------------------------ the matcher
def _listing(kind, bedrooms=2):
    return {"id": "L-" + str(kind), "broker_id": 1, "status": "active", "parsed": {
        "price_vnd": 10_000_000, "bedrooms": bedrooms, "district": "Sơn Trà", "property_type": kind}}


def _client(**extra):
    base = {"budget_max": 15_000_000, "bedrooms": 2, "accepted_bedrooms": [2], "district": "Sơn Trà",
            "accepted_areas": ["Sơn Trà"], "status": "new", "property_type": None}
    base.update(extra)
    return base


def _matcher():
    from db import matching
    return matching._passes_hard


def test_the_matcher_keeps_a_home_of_any_chosen_type():
    from db import matching
    raw = json.dumps({"property_types": ["apartment", "house"]})
    assert matching.wanted_property_types(_client(requirements_raw=raw)) == ["apartment", "house"]
    match = _matcher()
    client = _client(requirements_raw=raw)
    assert match(_listing("apartment"), client) and match(_listing("house"), client)
    assert not match(_listing("room"), client) and not match(_listing("commercial"), client)


def test_a_house_wish_still_takes_a_villa_but_not_a_room():
    from db import matching
    match = _matcher()
    client = _client(requirements_raw=json.dumps({"property_types": ["house", "room"]}))
    assert match(_listing("villa"), client) and match(_listing("room"), client)
    assert not match(_listing("apartment"), client)


def test_no_chosen_type_filters_nothing():
    from db import matching
    match = _matcher()
    assert matching.wanted_property_types(_client()) == []
    client = _client()
    assert all(match(_listing(kind), client) for kind in ("apartment", "house", "room", "villa"))


def test_a_single_type_works_as_before():
    match = _matcher()
    client = _client(property_type="apartment")
    assert match(_listing("apartment"), client) and not match(_listing("house"), client)


def test_a_broker_clients_free_text_is_not_read_as_a_type_list():
    from db import matching
    assert matching.wanted_property_types(_client(requirements_raw="{ property_types lọc nhà }", property_type="house")) == ["house"]


def test_the_request_row_the_matcher_reads_carries_the_list(env):
    out, token = _buttons_road(env)
    for kind in ("apartment", "house"):
        env.tap(U1, f"rb:pt:{token}:{kind}")
    env.tap(U1, f"rb:pt:{token}:done")
    env.tap(U1, f"rb:bed:{token}:2")
    env.tap(U1, f"rb:bed:{token}:done")
    env.tap(U1, f"rb:area:{token}:sontra")
    env.tap(U1, f"rb:area:{token}:done")
    env.tap(U1, f"rb:mi:{token}:unsure")
    env.tap(U1, f"rb:fr:{token}:skip")
    env.tap(U1, f"rb:ok:{token}")
    rid = env.reqs(U1)[-1]["id"]
    rows = env.q("SELECT property_type, requirements_raw FROM clients WHERE id=?", "renter-client:" + rid)
    assert rows and rows[0]["property_type"] is None
    from db import matching
    assert matching.wanted_property_types(rows[0]) == ["apartment", "house"]


# ------------------------------------------------------------------ sponsored
def test_sponsored_is_asked_after_free_when_the_switch_is_on_and_never_chosen(env, switch):
    out = _to_free_skipped(env)
    assert env.draft(U1)["step"] == "sponsored" and datas(out, "rb:sq:")
    assert not data_with(out, "rb:ok:"), "the card comes after the question"
    text = prod("renter.renter_text")
    assert "«Tài trợ»" in text.get("ask_sponsored", "vi")


def test_sponsored_is_not_asked_when_the_switch_is_off(env, switch):
    switch["on"] = False
    out = _to_free_skipped(env)
    assert env.draft(U1)["step"] == "confirm" and data_with(out, "rb:ok:") and not datas(out, "rb:sq:")


def test_sponsored_is_not_asked_when_the_renter_chose_before(env, switch):
    from db import sponsor_offers
    sponsor_offers.set_opt_in(U1, False, "renter_app", "vi", record=True)       # an earlier "no"
    assert sponsor_offers.has_chosen(U1) and not sponsor_offers.opted_in(U1)
    out = _to_free_skipped(env)
    assert env.draft(U1)["step"] == "confirm" and not datas(out, "rb:sq:")


def test_yes_is_written_when_the_request_is_sent(env, switch):
    from db import sponsor_offers
    out = _to_free_skipped(env)
    out = env.tap(U1, [d for d in datas(out, "rb:sq:") if d.endswith(":yes")][0])
    assert env.draft(U1)["step"] == "confirm" and env.draft(U1)["parsed"]["kho_sponsored"] is True
    assert not sponsor_offers.has_chosen(U1), "nothing is written before the request is sent"
    ok = data_with(out, "rb:ok:")
    assert ok and "☑" in " ".join(b[0] for b in __import__("cb_harness").all_buttons(out))
    env.tap(U1, ok)
    assert sponsor_offers.opted_in(U1) and sponsor_offers.has_chosen(U1)


def test_no_is_remembered_so_the_question_is_not_asked_again(env, switch):
    from db import sponsor_offers
    out = _to_free_skipped(env)
    out = env.tap(U1, [d for d in datas(out, "rb:sq:") if d.endswith(":no")][0])
    env.tap(U1, data_with(out, "rb:ok:"))
    assert sponsor_offers.has_chosen(U1) and not sponsor_offers.opted_in(U1)
    rules = prod("renter.renter_rules")
    assert rules.sponsored_due({}, U1) is False


def test_the_card_box_still_works_after_the_answer(env, switch):
    out = _to_free_skipped(env)
    out = env.tap(U1, [d for d in datas(out, "rb:sq:") if d.endswith(":no")][0])
    box = data_with(out, "rb:sp:")
    assert box
    out = env.tap(U1, box)
    assert env.draft(U1)["parsed"]["kho_sponsored"] is True


def test_a_stale_sponsored_tap_is_answered_stale(env, switch):
    out = _to_free_skipped(env)
    data = [d for d in datas(out, "rb:sq:") if d.endswith(":no")][0]
    env.tap(U1, data)
    again = env.tap(U1, data)
    assert env.draft(U1)["step"] == "confirm" and not datas(again, "rb:sq:")


# ------------------------------------------------------------------ the secretary never gets either step
def test_the_secretary_path_has_neither_new_step(switch):
    rules = prod("renter.renter_rules")
    bare = {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2, "district": "Sơn Trà", "move_in": None}
    assert rules.next_draft_step(bare, "", U1) == "ptype", "the Ember road does ask (the test is not vacuous)"
    for step in rules.EMBER_ONLY_STEPS:
        assert step not in rules.missing_steps({})
        assert step not in rules.missing_steps(bare)
    assert rules.next_draft_step(bare, "", U1, channel="secretary") == "free"
    done = dict(bare, kho_free_asked=True)
    assert rules.next_draft_step(done, "", U1, channel="secretary") == "confirm"
    assert rules.next_draft_step(done, "", U1) == "ptype"
    assert rules.next_draft_step(dict(done, property_type="house"), "", U1) == "sponsored"


def test_the_secretary_step_chooser_never_returns_sponsored(switch):
    """PTYPE2 15/12: the secretary now asks the home type (after the budget), but NEVER the sponsored question."""
    from db import secretary_auto
    for parsed in ({}, {"max_price": 1}, {"max_price": 1, "bedrooms": 1, "district": "Hải Châu", "move_in": None},
                   {"max_price": 1, "bedrooms": 1, "district": "Hải Châu", "move_in": None, "free_asked": True},
                   {"max_price": 1, "bedrooms": 1, "district": "Hải Châu", "move_in": None, "free_asked": True,
                    "property_type": "house"}):
        assert secretary_auto.next_step(parsed) != "sponsored"
    assert "sponsored" not in secretary_auto.FIELDS and "ptype" in secretary_auto.FIELDS


# ------------------------------------------------------------------ mutations (in-process)
def test_mutation_asking_sponsored_after_a_choice_goes_red(env, switch, monkeypatch):
    from db import sponsor_offers
    sponsor_offers.set_opt_in(U1, True, "renter_app", "vi")
    monkeypatch.setattr(sponsor_offers, "has_chosen", lambda tg_id, path=None: False)     # the guard removed
    with pytest.raises(AssertionError):
        test_sponsored_is_not_asked_when_the_renter_chose_before(env, switch)


def test_mutation_secretary_that_asks_sponsored_goes_red(switch, monkeypatch):
    rules = prod("renter.renter_rules")
    real = rules.next_draft_step
    monkeypatch.setattr(rules, "next_draft_step", lambda parsed, text="", tg_id=None, channel="ember": real(parsed, text, tg_id))
    done = {"max_price": 1, "bedrooms": 1, "accepted_bedrooms": [1], "district": "X", "move_in": None,
            "kho_free_asked": True, "property_type": "house"}
    with pytest.raises(AssertionError):
        assert rules.next_draft_step(done, "", U1, channel="secretary") == "confirm"


def test_mutation_skipping_the_type_step_wrongly_goes_red(env, monkeypatch):
    rules = prod("renter.renter_rules")
    monkeypatch.setattr(rules, "ptype_due", lambda parsed: False)
    with pytest.raises(AssertionError):
        test_a_text_without_a_type_asks_for_it(env)


def test_mutation_a_matcher_that_reads_only_the_single_field_goes_red(monkeypatch):
    from db import matching
    monkeypatch.setattr(matching, "wanted_property_types",
                        lambda client: [(client.get("property_type") or "").strip()] if client.get("property_type") else [])
    with pytest.raises(AssertionError):
        test_the_matcher_keeps_a_home_of_any_chosen_type()


# ------------------------------------------------------------------ the mini app side
def test_the_app_view_lists_the_types_only_when_there_are_several():
    rules = prod("renter.renter_rules")
    many = rules.edit_view({"parsed_fields": {"property_types": ["apartment", "house"]}})
    assert many["property_types"] == ["apartment", "house"] and many["property_type"] is None
    assert "property_types" not in rules.edit_view({"parsed_fields": {"property_type": "house"}})
    assert "property_types" not in rules.edit_view({"parsed_fields": {}})
    assert (rules.edit_fingerprint({"parsed_fields": {"property_types": ["apartment", "house"]}})
            != rules.edit_fingerprint({"parsed_fields": {"property_type": "apartment"}}))


def test_a_single_type_sent_from_the_app_replaces_the_list(env):
    _, token = _buttons_road(env)
    env.tap(U1, f"rb:pt:{token}:apartment")
    env.tap(U1, f"rb:pt:{token}:house")
    env.tap(U1, f"rb:pt:{token}:done")
    assert env.draft(U1)["parsed"]["property_types"] == ["apartment", "house"]
    create = prod("renter.renter_create")
    from db import vntime
    result = create.create_from_app(U1, {"property_type": "room", "accepted_bedrooms": [2], "areas": ["Sơn Trà"]}, vntime.now())
    assert result.get("ok"), result
    parsed = json.loads(env.reqs(U1)[-1]["parsed_fields"])     # the app sends the request
    assert parsed.get("property_type") == "room" and "property_types" not in parsed, result


def test_the_app_form_has_multi_type_chips_not_a_hint():
    source = (HERE.parent / "webapp" / "static" / "v3" / "pages-r3-request.js").read_text(encoding="utf-8")
    assert source.count("name: 'property_types'") == 2 and "typesHint(" not in source    # PTYPE2 15/12 replaced the hint


def test_the_broker_post_label_names_several_types():
    post = prod("renter.renter_post")
    summary = post._summary({"property_types": ["apartment", "house"], "max_price": 15_000_000})
    assert "căn hộ" in summary.lower() and "nhà" in summary.lower()
