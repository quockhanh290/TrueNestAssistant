"""A5: the mini app "Edit request" screen gets Lease length, Furnishing and the 9-wish chip group; pets has an
"unknown" state that a save never turns into "No pets".

Server rules through renter_rules.edit_view / edit_page / edit_request (the functions GET/PUT /api/renter/request/{id}
call, webapp/api_renter.py:20-56) on a temporary DB; the page through the real JS in node (tests/test_r3_renter.py
harness, no browser).
"""
import json
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import (EDIT_LABELS, FURN_CODES, KEYS, LEASE_BUCKETS, STORE_KEY, base_fields, env,  # noqa: E402,F401
                         make_request, prod)

from db import softreq  # noqa: E402

TG = 881900


def _rules():
    return prod("renter.renter_rules")


def _row(env, rid):
    return prod("db.renter").get_request(rid)


def test_a5_edit_view_has_the_new_fields_and_unknown_pets():
    rules = _rules()
    view = rules.edit_view({"parsed_fields": base_fields()})
    assert view.get("pets") is None, view                  # not given -> unknown, never "none" (renter_rules.py:429)
    assert rules.edit_view({"parsed_fields": base_fields(pets="none")})["pets"] == "none"
    assert rules.edit_view({"parsed_fields": base_fields(pets="allowed")})["pets"] == "allowed"
    full = rules.edit_view({"parsed_fields": base_fields(lease_months=7, furnishing="basic",
                                                         **{STORE_KEY: ["quiet", "near_beach"]})})
    assert full.get("lease_months") == 7 and full.get("furnishing") == "basic", full
    assert full.get(STORE_KEY) == ["near_beach", "quiet"], full          # KEYS order
    empty = rules.edit_view({"parsed_fields": base_fields()})
    assert empty.get(STORE_KEY) == [] and empty.get("lease_months") is None and empty.get("furnishing") is None


def test_a5_edit_page_carries_options_and_approved_words(env):
    rules = _rules()
    for n, lang in enumerate(("vi", "en")):
        rid = make_request(env, base_fields(), "", lang=lang, tg=TG + n)   # one open request per renter (db/renter.py:523)
        page = rules.edit_page(_row(env, rid), env.clock.now.timestamp())
        opts = page["options"]
        assert list(opts.get("lease_months") or []) == list(LEASE_BUCKETS), opts
        assert list(opts.get("furnishing") or []) == list(FURN_CODES), opts
        assert list(opts.get(STORE_KEY) or []) == list(KEYS), opts
        values = set(page["texts"].values())
        want = EDIT_LABELS[lang]
        for label in [want["lease"], want["furn"], want["wants"], want["wants_sub"]] + want["lease_opts"] + want["furn_opts"]:
            assert label in values, (lang, label)
        labels = softreq.LABEL_VI if lang == "vi" else softreq.LABEL_EN
        for key in KEYS:
            assert labels[key] in values, (lang, key)
    for n, lang in enumerate(("ru", "zh", "ko")):
        rid = make_request(env, base_fields(), "", lang=lang, tg=TG + 10 + 2 * n)   # one open request per renter
        texts = rules.edit_page(_row(env, rid), env.clock.now.timestamp())["texts"]
        en_rid = make_request(env, base_fields(), "", lang="en", tg=TG + 11 + 2 * n)
        en = rules.edit_page(_row(env, en_rid), env.clock.now.timestamp())["texts"]
        new = [k for k, v in en.items() if v in (EDIT_LABELS["en"]["lease"], EDIT_LABELS["en"]["wants"])]
        assert len(new) == 2, new
        for k in new:
            assert texts.get(k) and texts[k] != en[k], (lang, k)


def test_a5_save_lease_furnishing_and_wishes(env):
    rules = _rules()
    rid = make_request(env, base_fields(), "", tg=TG)
    res = rules.edit_request(TG, rid, {"lease_months": 12, "furnishing": "basic", STORE_KEY: ["car", "quiet"]},
                             env.clock.now.timestamp())
    assert res.get("ok"), res
    fields = _row(env, rid)["parsed_fields"]
    assert fields.get("lease_months") == 12 and fields.get("furnishing") == "basic", fields
    assert fields.get(STORE_KEY) == ["quiet", "car"], fields
    vclient = env.q("SELECT lease_months FROM clients WHERE id=?", "renter-client:" + rid)
    assert vclient and vclient[0]["lease_months"] == 12, vclient          # the matcher's row follows
    # removing every wish is a real choice: an empty list is stored, not "no change"
    res = rules.edit_request(TG, rid, {STORE_KEY: []}, env.clock.now.timestamp())
    assert res.get("ok") and STORE_KEY in res.get("changed", []), res
    assert _row(env, rid)["parsed_fields"].get(STORE_KEY) == []


def test_a5_unknown_pets_survives_a_save(env):
    rules = _rules()
    rid = make_request(env, base_fields(), "", tg=TG)
    # what the page sends when the renter changes only the budget and leaves pets untouched (no chip pressed)
    res = rules.edit_request(TG, rid, {"max_price": 18_000_000, "pets": None}, env.clock.now.timestamp())
    assert res.get("ok"), res
    fields = _row(env, rid)["parsed_fields"]
    assert fields.get("max_price") == 18_000_000 and fields.get("pets") not in ("none", "not_allowed"), fields


def test_a5_bad_values_are_400_reasons_not_crashes(env):
    rules = _rules()
    rid = make_request(env, base_fields(), "", tg=TG)
    for change in ({"lease_months": 0}, {"lease_months": "12"}, {"lease_months": 61}, {"furnishing": "luxury"},
                   {STORE_KEY: ["bogus"]}, {STORE_KEY: "car"}):
        res = rules.edit_request(TG, rid, change, env.clock.now.timestamp())
        assert res.get("reason") == "invalid", (change, res)
        assert [e["field"] for e in res["errors"]] == list(change), (change, res)
        assert all(e.get("text") for e in res["errors"]), res
        # the field is known and its VALUE is wrong (renter_rules._edit_error codes), not "cannot edit this field"
        assert all(e["code"] != "unknown_field" for e in res["errors"]), (change, res)
    # the same fields with good values are accepted (so the rejections above are about values)
    res = rules.edit_request(TG, rid, {"lease_months": 6, "furnishing": "empty", STORE_KEY: ["no_mold"]},
                             env.clock.now.timestamp())
    assert res.get("ok"), res


def _page(env, fields, lang="vi"):
    rid = make_request(env, fields, "", lang=lang, tg=TG)
    rules = _rules()
    page = rules.edit_page(_row(env, rid), env.clock.now.timestamp())
    page = dict(page, summary=None, stock=None, market=None)
    return rid, page


def _row_html(html, name):
    start = html.find('data-row="%s"' % name)
    if start < 0:
        return ""
    nxt = html.find('data-row="', start + 10)
    return html[start: nxt if nxt > 0 else len(html)]


def test_a5_page_renders_the_new_rows(env, tmp_path):
    from test_r3_renter import needs_node, run  # noqa: F401  (tests/test_r3_renter.py node driver)
    import shutil
    if not shutil.which("node"):
        import pytest
        pytest.skip("node is not installed")
    rid, page = _page(env, base_fields(lease_months=24, furnishing="full", **{STORE_KEY: ["near_beach", "quiet"]}))
    html = run(tmp_path, "/request/" + rid, {"GET /api/renter/request/" + rid: [200, page]})["html"]
    for name in ("lease_months", "furnishing", STORE_KEY):
        assert _row_html(html, name), (name, html[:500])
    lease = _row_html(html, "lease_months")
    assert EDIT_LABELS["vi"]["lease"] in lease and all(x in lease for x in EDIT_LABELS["vi"]["lease_opts"]), lease
    pressed = re.findall(r'aria-pressed="true"[^>]*>([^<]+)<', lease)
    assert pressed == [EDIT_LABELS["vi"]["lease_opts"][2]], pressed           # 24 months -> "Từ 12 tháng"
    furn = _row_html(html, "furnishing")
    assert re.findall(r'aria-pressed="true"[^>]*>([^<]+)<', furn) == [EDIT_LABELS["vi"]["furn_opts"][0]], furn
    wants = _row_html(html, STORE_KEY)
    on = re.findall(r'aria-pressed="true"[^>]*>([^<]+)<', wants)
    assert sorted(on) == sorted([softreq.LABEL_VI["near_beach"], softreq.LABEL_VI["quiet"]]), on
    assert len(re.findall(r'aria-pressed="(?:true|false)"', wants)) == len(KEYS), wants
    assert EDIT_LABELS["vi"]["wants"] in wants, wants
    pets = _row_html(html, "pets")
    assert pets and 'aria-pressed="true"' not in pets, pets          # pets unknown: no chip chosen
