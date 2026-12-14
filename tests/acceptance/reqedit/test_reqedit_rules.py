"""REQEDIT sections 2, 3, 5, 9: one shared rule function, eight fields, three-edit limit, who may edit."""
import json

import pytest

from reqedit_harness import (B1, B2, B3, B4, B5, DAY, LANGS, OTHER_TG, RENTER_TG, REQ_OWNER, app, bot_fields,
                             need, prod, rw, vn_date)

# ---- the valid full edit used by several tests -------------------------------------------------------------


def full_change(rw):
    # LEADPRIO L6 (owner 2/11): the broker count is no longer an edit field (cap fixed at 5).
    return {"min_price": 5_000_000, "max_price": 9_000_000, "accepted_bedrooms": ["studio", 1],
            "areas": ["Sơn Trà", "Ngũ Hành Sơn"], "property_type": "apartment",
            "move_in": vn_date(rw, 40), "pets": "allowed",
            "excluded_areas": ["Thanh Khê"]}


def snap(rw, rid):
    """Everything an edit may touch, as data."""
    row = rw.rr(rid)
    vc = rw.vclient(rid)
    mr = rw.mrow(rw.mr_of(rid)) if row["match_request_ids"] else None
    return json.dumps({"fields": row["parsed_fields"], "client": {k: vc[k] for k in sorted(vc)
                                                                  if k not in ("updated_at",)},
                       "mr": None if mr is None else {k: mr[k] for k in ("change_count", "pending_sync",
                                                                         "requirements_summary")}},
                      sort_keys=True, default=str, ensure_ascii=False)


# ---- eight fields, one function ------------------------------------------------------------------------------

def test_all_eight_fields_are_saved_and_the_hidden_client_row_follows(rw):
    rid = rw.request(bridge=False)
    res = rw.edit(RENTER_TG, rid, full_change(rw))
    assert res["ok"] is True, res
    assert sorted(res["changed"]) == sorted(full_change(rw))
    f = rw.rr(rid)["parsed_fields"]
    assert f["max_price"] == 9_000_000 and f["min_price"] == 5_000_000
    assert f["pets"] == "allowed" and f["property_type"] == "apartment"
    assert [a["district"] for a in f["areas"]] == ["Sơn Trà", "Ngũ Hành Sơn"]
    vc = rw.vclient(rid)
    assert vc["budget_max"] == 9_000_000 and vc["budget_min"] == 5_000_000
    assert json.loads(vc["accepted_areas"]) == ["Sơn Trà", "Ngũ Hành Sơn"]
    assert sorted(json.loads(vc["accepted_bedrooms"]), key=str) == [1, "studio"]
    assert vc["bedrooms"] == 0                      # the smallest accepted count, as the bot stores it
    assert vc["property_type"] == "apartment" and vc["pets"] and vc["pets"] != "none"
    assert json.loads(vc["excluded_areas"]), "excluded areas never reached the row the matcher reads"
    assert vc["move_in_date"] == vn_date(rw, 40)


def test_legacy_alias_keys_cannot_hide_the_new_value(rw):
    """A row written in the older CB2b shape (budget_max alias) must still take the edit."""
    rid = rw.request(raw_fields={"budget_max": 15_000_000, "bedrooms": 2, "areas": ["Hải Châu"]},
                     bridge=False)
    assert rw.edit(RENTER_TG, rid, {"max_price": 8_000_000})["ok"] is True
    assert rw.vclient(rid)["budget_max"] == 8_000_000
    f = rw.rr(rid)["parsed_fields"]
    assert f.get("budget_max") in (None, 8_000_000)


def test_edit_gives_the_same_hidden_row_as_creating_the_request_with_the_final_values(rw):
    rid = rw.request(bridge=False)
    assert rw.edit(RENTER_TG, rid, full_change(rw))["ok"]
    final = dict(rw.rr(rid)["parsed_fields"])
    created = rw.request(tg=OTHER_TG, raw_fields=final, bridge=False)      # a fresh request from the final fields
    cols = ("budget_min", "budget_max", "bedrooms", "accepted_bedrooms", "district", "ward", "accepted_areas",
            "excluded_areas", "pets", "property_type", "move_in_date")
    edited, fresh = rw.vclient(rid), rw.vclient(created)
    for c in cols:
        assert edited[c] == fresh[c], c


def test_a_new_request_already_writes_pets_and_excluded_areas_to_the_matcher_row(rw):
    rid = rw.request(fields={"pets": "allowed", "excluded_areas": [{"district": "Thanh Khê"}]}, bridge=False)
    vc = rw.vclient(rid)
    assert vc["pets"] and vc["pets"] != "none"
    assert json.loads(vc["excluded_areas"]), "create_request still drops excluded_areas"


def test_pets_none_or_missing_writes_no_pet_owner_flag(rw):
    for n, pets in enumerate((None, "none")):
        tg = 9200000 + n
        rid = rw.request(fields={} if pets is None else {"pets": pets}, tg=tg, bridge=False)
        assert rw.vclient(rid)["pets"] in (None, ""), pets      # spec 5.2: the word none is never written


# ---- validation: every refusal saves nothing -------------------------------------------------------------------

INVALID = [
    ("max_price_none", {"max_price": None}, "max_price"),
    ("max_price_zero", {"max_price": 0}, "max_price"),
    ("max_price_negative", {"max_price": -5_000_000}, "max_price"),
    ("max_price_over_200m", {"max_price": 201_000_000}, "max_price"),
    ("max_price_text", {"max_price": "mười lăm triệu"}, "max_price"),
    ("max_price_bool", {"max_price": True}, "max_price"),
    ("max_price_float_noise", {"max_price": float("nan")}, "max_price"),
    ("min_over_max", {"min_price": 20_000_000, "max_price": 10_000_000}, None),
    ("min_over_stored_max", {"min_price": 16_000_000}, None),
    ("bedrooms_empty", {"accepted_bedrooms": []}, "accepted_bedrooms"),
    ("bedrooms_unknown", {"accepted_bedrooms": [7]}, "accepted_bedrooms"),
    ("bedrooms_not_list", {"accepted_bedrooms": 2}, "accepted_bedrooms"),
    ("areas_empty", {"areas": []}, "areas"),
    ("areas_unknown", {"areas": ["Atlantis"]}, "areas"),
    ("areas_not_list", {"areas": "Hải Châu"}, "areas"),
    ("areas_ward_not_allowed", {"areas": ["An Hải"]}, "areas"),
    ("property_type_unknown", {"property_type": "castle"}, "property_type"),
    ("move_in_bad_format", {"move_in": "31/12/2099"}, "move_in"),
    ("move_in_impossible", {"move_in": "2099-02-30"}, "move_in"),
    ("move_in_in_the_past", {"move_in": "PAST"}, "move_in"),
    ("move_in_far_future", {"move_in": "FAR"}, "move_in"),
    ("brokers_4", {"max_brokers": 4}, "max_brokers"),
    ("brokers_text", {"max_brokers": "5"}, "max_brokers"),
    ("brokers_bool", {"max_brokers": True}, "max_brokers"),
    ("pets_maybe", {"pets": "maybe"}, "pets"),
    ("excluded_unknown", {"excluded_areas": ["Atlantis"]}, "excluded_areas"),
    ("excluded_overlaps_areas", {"excluded_areas": ["Hải Châu"]}, "excluded_areas"),
    ("excluded_not_list", {"excluded_areas": "Thanh Khê"}, "excluded_areas"),
    ("unknown_field_phone", {"phone": "0905123456"}, "phone"),
    ("unknown_field_language", {"language": "en"}, "language"),
    ("unknown_field_status", {"status": "chosen"}, "status"),
]


@pytest.mark.parametrize("name,changes,field", INVALID, ids=[c[0] for c in INVALID])
def test_invalid_edit_is_refused_and_nothing_is_saved(rw, name, changes, field):
    rid = rw.request()
    changes = dict(changes)
    if changes.get("move_in") == "PAST":
        changes["move_in"] = vn_date(rw, -30)
    if changes.get("move_in") == "FAR":
        changes["move_in"] = vn_date(rw, 900)
    before = snap(rw, rid)
    res = rw.edit(RENTER_TG, rid, changes)
    assert res["ok"] is False and res["reason"] == "invalid", res
    errors = res["errors"]
    assert errors, "invalid needs at least one error"
    assert all(e.get("field") and e.get("code") and e.get("text") for e in errors), errors
    if field:
        assert field in {e["field"] for e in errors}, errors
    assert snap(rw, rid) == before, "a refused edit changed data"


def test_a_valid_field_next_to_an_invalid_one_is_not_applied(rw):
    rid = rw.request()
    before = snap(rw, rid)
    res = rw.edit(RENTER_TG, rid, {"pets": "allowed", "max_price": 999_000_000})
    assert res["ok"] is False
    assert snap(rw, rid) == before
    assert rw.rr(rid)["parsed_fields"].get("pets") is None


def test_empty_changes_and_same_values_are_not_edits(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    f = rw.rr(rid)["parsed_fields"]
    before = snap(rw, rid)
    for changes in ({}, {"max_price": f["max_price"]}, {"accepted_bedrooms": f["accepted_bedrooms"]}):
        res = rw.edit(RENTER_TG, rid, changes)
        assert res["ok"] is True and res["changed"] == [], res
    assert snap(rw, rid) == before
    row = rw.mrow(mr)
    assert row["pending_sync"] == 0 and row["change_count"] == 0


def test_optional_fields_can_be_cleared(rw):
    rid = rw.request(fields={"property_type": "apartment", "move_in": vn_date(rw, 20), "pets": "allowed",
                             "excluded_areas": [{"district": "Thanh Khê"}], "min_price": 5_000_000})
    res = rw.edit(RENTER_TG, rid, {"property_type": None, "move_in": None, "pets": "none",
                                   "excluded_areas": [], "min_price": None})
    assert res["ok"] is True, res
    f = rw.rr(rid)["parsed_fields"]
    assert not f.get("property_type") and not f.get("move_in") and not f.get("excluded_areas")
    assert f.get("pets") in (None, "none") and not f.get("min_price")
    vc = rw.vclient(rid)
    assert vc["pets"] in (None, "") and json.loads(vc["excluded_areas"]) == []      # spec 5.2
    assert vc["budget_min"] in (None, 0)


# ---- who may edit, and when ------------------------------------------------------------------------------------

def test_not_owner_and_missing_look_the_same_and_change_nothing(rw):
    rid = rw.request()
    before = snap(rw, rid)
    a = rw.edit(OTHER_TG, rid, {"pets": "allowed"})
    b = rw.edit(OTHER_TG, "rr:nosuchrequest", {"pets": "allowed"})
    assert a["ok"] is False and a["reason"] == "not_found"
    assert (a["ok"], a["reason"]) == (b["ok"], b["reason"])
    assert snap(rw, rid) == before


def _status_of(rw, rid, tg=RENTER_TG):
    return rw.edit(tg, rid, {"pets": "allowed"})


def test_closed_request_cannot_be_edited(rw):
    rid = rw.request()
    rw.renter.close_request(rid, now=rw.clock.t)
    res = _status_of(rw, rid)
    assert res["ok"] is False and res["reason"] == "not_editable" and res["why"] == "closed", res
    assert res["text"]
    assert rw.rr(rid)["parsed_fields"].get("pets") is None


def test_expired_status_cannot_be_edited(rw):
    rid = rw.request()
    rw.renter.expire_request(rid, now=rw.clock.t)
    res = _status_of(rw, rid)
    assert res["ok"] is False and res["reason"] == "not_editable" and res["why"] == "expired", res


def test_request_that_expired_a_second_ago_is_not_editable_even_before_the_expiry_job_ran(rw):
    rid = rw.request()
    expires = rw.rr(rid)["expires_at"]
    rw.clock.t = expires - 5
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed"})["ok"] is True       # five seconds before: still fine
    rw.clock.t = expires + 1
    assert rw.rr(rid)["status"] in ("open", "proposed"), "precondition: the expiry job has not run"
    res = rw.edit(RENTER_TG, rid, {"pets": "none"})
    assert res["ok"] is False and res["reason"] == "not_editable" and res["why"] == "expired", res


def test_request_with_a_chosen_broker_is_locked(rw):
    rid = rw.request()
    rw.renter.choose_broker(rid, B1)
    res = _status_of(rw, rid)
    assert res["ok"] is False and res["reason"] == "not_editable" and res["why"] == "chosen", res
    assert rw.status(rid)["editable"] is False and rw.status(rid)["reason"] == "chosen"


def test_edit_does_not_extend_the_seven_days(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    expires = rw.rr(rid)["expires_at"]
    mr_expires = rw.mrow(mr)["expires_at"]
    rw.clock.advance(days=6)
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed"})["ok"]
    assert rw.rr(rid)["expires_at"] == expires
    assert rw.mrow(mr)["expires_at"] == mr_expires
    rw.clock.t = expires + 1
    need("db.renter_owner", "sync_closed")(now=rw.clock.t)
    assert rw.rr(rid)["status"] == "expired"
    assert rw.edit(RENTER_TG, rid, {"pets": "none"})["reason"] == "not_editable"


# ---- the one function that answers "can this still be edited" (CB3 hooks in here) ---------------------------------

def test_edit_status_shape_and_counts(rw):
    rid = rw.request()
    s = rw.status(rid)
    # LEADPRIO L6 (owner 2/11): the broker count is no longer an edit field (cap fixed at 5). No min_brokers any more.
    assert s == {"editable": True, "reason": None, "edits_used": 0, "edits_left": 3} or (
        s["editable"] is True and s["reason"] is None and s["edits_used"] == 0 and s["edits_left"] == 3
        and "min_brokers" not in s), s
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed"})["ok"]
    s = rw.status(rid)
    assert s["edits_used"] == 1 and s["edits_left"] == 2 and s["editable"] is True


def test_edit_status_reasons(rw):
    rid = rw.request()
    row = dict(rw.rr(rid))
    fn = need("renter.renter_rules", "edit_status")
    assert fn(dict(row, status="closed"), rw.clock.t)["reason"] == "closed"
    assert fn(dict(row, status="expired"), rw.clock.t)["reason"] == "expired"
    assert fn(dict(row, status="chosen"), rw.clock.t)["reason"] == "chosen"
    assert fn(dict(row), row["expires_at"] + 1)["reason"] == "expired"
    assert all(fn(dict(row, status=s), rw.clock.t)["editable"] is False for s in ("closed", "expired", "chosen"))


# ---- three edits, and the five-minute window counts once ----------------------------------------------------------

def _windowed_edits(rw, rid, mr, values):
    results = []
    for v in values:
        results.append(rw.edit(RENTER_TG, rid, {"max_price": v}))
        rw.window(mr)
    return results


def test_three_edits_are_allowed_and_the_fourth_is_refused_out_loud(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    res = _windowed_edits(rw, rid, mr, [14_000_000, 13_000_000, 12_000_000])
    assert [r["ok"] for r in res] == [True, True, True], res
    assert [r["edits_used"] for r in res] == [1, 2, 3] and res[-1]["edits_left"] == 0
    assert rw.status(rid)["editable"] is False and rw.status(rid)["reason"] == "limit"
    before = snap(rw, rid)
    fourth = rw.edit(RENTER_TG, rid, {"max_price": 11_000_000})
    assert fourth["ok"] is False and fourth["reason"] == "limit_reached", fourth
    assert fourth["text"], "the renter must be told, in words"
    assert snap(rw, rid) == before, "the refused fourth edit changed something"
    row = rw.mrow(mr)
    assert row["change_count"] == 3 and row["pending_sync"] == 0
    # the matcher still reads the third edit, with no silent half-state
    assert rw.match.request_criteria(rw.match.get_match_request(mr))["budget_max"] == 12_000_000


def test_every_edit_counts_even_inside_one_five_minute_window(rw):
    # SIMFIX 5 (Khanh 28/11): replaces "edits inside one window count once"; the fourth quick edit is refused.
    rid = rw.request()
    mr = rw.mr_of(rid)
    oks = []
    for v in [14_000_000, 13_000_000, 12_000_000, 11_000_000, 10_000_000]:
        oks.append(rw.edit(RENTER_TG, rid, {"max_price": v})["ok"])
        rw.clock.advance(60)
    assert oks == [True, True, True, False, False]
    assert rw.mrow(mr)["change_count"] == 3
    assert rw.status(rid)["edits_used"] == 3 and rw.status(rid)["edits_left"] == 0


def test_the_window_restarts_after_the_sync_and_then_counts_again(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    assert rw.edit(RENTER_TG, rid, {"max_price": 14_000_000})["ok"]
    rw.window(mr)
    assert rw.edit(RENTER_TG, rid, {"max_price": 13_000_000})["ok"]
    assert rw.mrow(mr)["change_count"] == 2


def test_edit_before_the_request_is_bridged_does_not_use_a_count_and_is_what_the_bridge_sees(rw):
    rid = rw.request(bridge=False)
    res = rw.edit(RENTER_TG, rid, {"max_price": 9_000_000})
    assert res["ok"] is True and res["edits_used"] == 0 and res["edits_left"] == 3, res
    rw.dispatch()
    mr = rw.mr_of(rid)
    assert rw.match.request_criteria(rw.match.get_match_request(mr))["budget_max"] == 9_000_000
    assert rw.mrow(mr)["change_count"] == 0 and rw.mrow(mr)["pending_sync"] == 0


def test_changing_only_the_broker_count_is_not_a_requirement_edit(rw):
    # LEADPRIO L6 (owner 2/11): the broker count is no longer an edit field (cap fixed at 5). Now asking for a count is refused and the cap stays 5.
    rid = rw.request()
    mr = rw.mr_of(rid)
    res = rw.edit(RENTER_TG, rid, {"max_brokers": 10})
    assert res["ok"] is False and res["reason"] == "invalid", res
    row = rw.mrow(mr)
    assert row["change_count"] == 0 and row["pending_sync"] == 0
    assert need("db.renter_owner", "request_cap")(rw.match.get_match_request(mr)) == 5


def test_a_mixed_edit_after_the_limit_is_refused_whole(rw):
    rid = rw.request()
    mr = rw.mr_of(rid)
    _windowed_edits(rw, rid, mr, [14_000_000, 13_000_000, 12_000_000])
    before = snap(rw, rid)
    res = rw.edit(RENTER_TG, rid, {"max_price": 10_000_000, "pets": "allowed"})   # was price + broker count (L6)
    assert res["reason"] == "limit_reached" and snap(rw, rid) == before


# ---- five languages ------------------------------------------------------------------------------------------------

def test_refusal_texts_follow_the_request_language(rw):
    invalid, limit = {}, {}
    for n, lang in enumerate(LANGS):
        tg = 9300000 + n
        rid = rw.request(lang=lang, tg=tg)
        mr = rw.mr_of(rid)
        bad = rw.edit(tg, rid, {"max_price": -1})
        assert bad["reason"] == "invalid" and bad["text"] and all(e["text"] for e in bad["errors"]), lang
        invalid[lang] = bad["text"]
        for v in (14_000_000, 13_000_000, 12_000_000):
            assert rw.edit(tg, rid, {"max_price": v})["ok"]
            rw.window(mr)
        out = rw.edit(tg, rid, {"max_price": 7_000_000})
        assert out["reason"] == "limit_reached" and out["text"], lang
        limit[lang] = out["text"]
    assert len(set(invalid.values())) >= 4 and len(set(limit.values())) >= 4, "refusals are not translated"


def test_every_edit_text_kind_exists_in_all_five_languages(rw):
    text = prod("renter.renter_text")
    kinds = need("renter.renter_text", "EDIT_KINDS")
    assert len(kinds) >= 25, "the spec lists the screen and refusal texts; too few kinds"
    for kind in kinds:
        assert kind in text.KINDS, kind
        values = {lang: text.get(kind, lang, n=5, min=5, left=2, used=1, days=3, field="x") for lang in LANGS}
        assert all(v and v.strip() for v in values.values()), kind
        assert not any("{" in v or "}" in v for v in values.values()), f"unfilled slot in {kind}"
        if kind == "edit_bedroom_4plus":     # BEDS4 (Khanh 09/12): the chip is the sign "4+" in every language
            continue
        if kind.startswith("edit_free_"):    # RFREE (Khanh 09/12, 5151de5a): vi/en approved, ru/zh/ko use English until translated
            assert len(set(values.values())) >= 2, f"{kind}: vi must differ from en"
            continue
        assert len(set(values.values())) >= 3, f"{kind} is not really translated"


# ---- no AI, no tokens spent -----------------------------------------------------------------------------------------

def test_editing_never_calls_ai_and_never_counts_an_ai_use(rw, monkeypatch):
    from ai import demand_ai
    def boom(*a, **k):
        raise AssertionError("the edit form must not call the AI reader")
    for name in ("read_demand", "read", "parse", "extract", "analyze"):
        if hasattr(demand_ai, name):
            monkeypatch.setattr(demand_ai, name, boom)
    rid = rw.request()
    assert rw.edit(RENTER_TG, rid, {"pets": "allowed", "max_price": 9_000_000})["ok"]
    assert rw.q("SELECT COUNT(*) c FROM renter_ai_calls")[0]["c"] == 0
    assert rw.renter.count_ai_calls(RENTER_TG, rw.clock.t) == 0


def test_the_old_helper_still_exists_and_the_bot_button_for_broker_count_uses_the_rules(rw):
    """LEADPRIO L6 (owner 2/11): set_max_brokers and the edit field are gone; the cap stays 5."""
    rid = rw.request()
    assert not hasattr(rw.rules, "set_max_brokers")
    assert "max_brokers" not in rw.rules.EDIT_FIELDS
    assert rw.edit(RENTER_TG, rid, {"max_brokers": 10})["ok"] is False
    assert need("db.renter_owner", "request_cap")(rw.match.get_match_request(rw.mr_of(rid))) == 5
