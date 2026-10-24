"""BELONGS TO MATCHFIX B2 (owner 23/10, round 0b): the coordinator moves this
file to tests/acceptance/matchfix_b2 (it needs sf_harness.py or mf2_harness);
it is not part of the SMALLFIX count and SMALLFIX Codex does not make it
pass. Former SMALLFIX A2 acceptance: on the live broker paste path, "studio hoặc 1PN" keeps both
choices and "không cần studio, 2 phòng ngủ" is a 2PN client, bot = web
(gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Real paths (rule R7): bot paste flow clients:new -> clients:addmode:paste ->
text -> clients:pasteok (feat_clients.py:437-848) and POST /api/clients/parse
through a real HTTP server.

Sources (rule R8), measured 23/10 on f01dfb2 with this harness:
  bot paste "Khách Lan 0905111222 cần studio hoặc 1PN Hải Châu dưới 7tr"
    saves bedrooms 0.0, accepted_bedrooms [], property_type studio: the 1PN
    choice is lost (parser.py:784-790 parse_query: studio -> bedrooms 0.0).
  bot paste "... không cần studio, 2 phòng ngủ ..." saves bedrooms 0.0,
    property_type studio (parser.py:138 and :829-834 negation lacks
    "khong can"); /api/clients/parse returns the same.
  RID corpus (read-only, 23/10): 87/85,925 pulse posts and 6/320 leads say
    "studio or 1PN"; parse_query keeps the 1PN in 0 of them.
  owner 23/10 (round 0b): for "studio hoặc 1PN" the 1PN choice matches every
    property type (an apartment 1PN and a house 1PN both match).
  owner 20/10 item 7: "studio hoặc 1PN" = each choice under its own rule,
    then merged; owner 23/10 Q5 (MATCHFIX B2) the same for 2PN or more.
"""
import pytest

import db
import db.matching as matching
from sf_harness import OWNER, Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _three(h):
    common = {"district": "Hải Châu", "price_vnd": 6_500_000}
    return {
        "stu": h.listing(property_type="studio", bedrooms=0, building_name="StuA", **common),
        "1pn": h.listing(bedrooms=1, building_name="MotD", **common),
        "1pnh": h.listing(bedrooms=1, property_type="house", building_name="NhaE", **common),
        "2pn": h.listing(bedrooms=2, building_name="HaiB", **common),
    }


def _matched(cid, ls):
    c = db.get_client(cid)
    got = {i["listing"]["id"] for i in matching.client_matches(OWNER, c, limit=None)["items"]}
    return {k for k, lid in ls.items() if lid in got}


def _web_req(h, text):
    status, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, body
    return (body.get("fields") or {}).get("requirements") or {}


def _choices(req):
    return {str(x).lower().replace(".0", "") for x in (req.get("accepted_bedrooms") or [])}


def test_bot_paste_studio_or_one_bedroom_matches_studio_and_1pn(h):
    ls = _three(h)
    # must-stay-empty partner (passes on main): plain studio is studio only
    only = h.paste_client(OWNER, "Khách Mai 0905333444 cần studio Hải Châu dưới 7tr")
    assert only, "paste saved nothing"
    assert _matched(only["id"], ls) == {"stu"}, _matched(only["id"], ls)
    saved = h.paste_client(OWNER, "Khách Lan 0905111222 cần studio hoặc 1PN Hải Châu dưới 7tr")
    assert saved, "paste saved nothing"
    # parser.py:784-790 keeps studio only: matches {"stu"}
    assert _matched(saved["id"], ls) == {"stu", "1pn", "1pnh"}, (_matched(saved["id"], ls), saved)


def test_web_parse_studio_or_one_bedroom_keeps_both_choices(h):
    req = _web_req(h, "Khách Lan 0905111222 cần 1PN hoặc studio Hải Châu dưới 7tr")
    # webapp parse -> parser.parse_query: bedrooms 0.0, no accepted_bedrooms
    assert {"studio", "1"} <= _choices(req), req
    assert "2" not in _choices(req), req


def test_bot_paste_khong_can_studio_is_a_two_bedroom_client(h):
    ls = _three(h)
    # must-stay partner (passes on main): "không phải studio" is understood
    ok = h.paste_client(OWNER, "Khách Hoa 0905444555 không phải studio, 2PN Hải Châu dưới 7tr")
    assert _matched(ok["id"], ls) == {"2pn"}, _matched(ok["id"], ls)
    saved = h.paste_client(OWNER, "Khách Lan 0905111223 không cần studio, 2 phòng ngủ, Hải Châu dưới 7tr")
    assert saved, "paste saved nothing"
    # parser.py:138 / :829-834: saved as studio 0PN, matches {"stu"}
    assert _matched(saved["id"], ls) == {"2pn"}, (_matched(saved["id"], ls), saved)
    assert saved.get("property_type") != "studio", saved


def test_web_parse_khong_can_studio_equals_bot(h):
    text = "Khách Lan 0905111223 không cần studio, 2 phòng ngủ, Hải Châu dưới 7tr"
    req = _web_req(h, text)
    saved = h.paste_client(OWNER, text)
    assert req.get("property_type") != "studio", req
    assert float(req.get("bedrooms") or -1) == 2.0, req
    assert float(saved.get("bedrooms") or -1) == float(req.get("bedrooms")), (saved, req)
