"""MATCHFIX B2 acceptance: studio together with 2PN or more keeps both choices
and matches either type, one shared rule for bot and web (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 23/10 (Q5, relayed by the coordinator): studio plus 2PN or more =
    keep both, match either type. This replaces the 20/10 wording "changing
    bedrooms to 2 or more drops studio".
  owner 20/10 = memory project-match-fix-decisions-20-10: "studio cũng được"
    on a 2PN client and "studio hoặc 2PN" keep both choices; one rule for bot
    and web (db/client_rules).
  measured 23/10 on 45ad178 (probe, 4 listings: studio 0PN, studio 1PN,
    apartment 2PN, apartment 3PN): web create studio + 3PN, web PUT studio ->
    2PN, bot edit studio -> "2PN", bot "studio cũng được" on a 2PN client and
    bot paste "studio hoặc 2PN" ALL match only the two studio listings
    (db/matching.py:246-264 _passes_hard + _is_studio_client); the last two
    also lose the 2PN choice (bedrooms 0, accepted_bedrooms []).
  spec = _spec_matchfix_b2.md section 3.5.
"""
import pytest

import db
import db.matching as matching
from mf2_harness import OWNER, Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _four(h):
    return {
        "stu": h.listing(property_type="studio", bedrooms=0, building_name="StuA"),
        "2pn": h.listing(bedrooms=2, building_name="HaiB"),
        "3pn": h.listing(bedrooms=3, building_name="BaC"),
        "1pn": h.listing(bedrooms=1, building_name="MotD"),
    }


def _matched(cid, ls):
    c = db.get_client(cid)
    got = {i["listing"]["id"] for i in matching.client_matches(OWNER, c, limit=None)["items"]}
    return {k for k, lid in ls.items() if lid in got}


def _web_matched(h, cid, ls):
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    got = {i.get("id") for i in body.get("items") or []}
    return {k for k, lid in ls.items() if lid in got}


def test_web_create_studio_with_three_bedrooms_matches_studio_and_3pn(h):
    ls = _four(h)
    status, body = h.web("POST", "/api/clients",
                         {"name": "Studio Ba", "property_type": "studio",
                          "bedrooms": 3})
    assert status in (200, 201), body                    # kept, not refused
    cid = body["id"]
    # webapp/api_clients_deals.py:223-260 stores it; matcher drops the 3PN.
    assert _matched(cid, ls) == {"stu", "3pn"}, _matched(cid, ls)
    assert _web_matched(h, cid, ls) == {"stu", "3pn"}


def test_web_update_studio_client_to_two_bedrooms_matches_both(h):
    ls = _four(h)
    cid = h.client(name="Su", property_type="studio", bedrooms=0)
    assert _matched(cid, ls) == {"stu"}                   # guard: studio only
    # webapp/server.py:357-359 reads the body under "fields".
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"bedrooms": 2}})
    assert status == 200, body
    assert _matched(cid, ls) == {"stu", "2pn"}, _matched(cid, ls)
    assert _web_matched(h, cid, ls) == {"stu", "2pn"}


def test_bot_edit_studio_client_to_two_bedrooms_matches_both(h):
    ls = _four(h)
    cid = h.client(name="Su", property_type="studio", bedrooms=0)
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "2PN")
    # feat_clients.py:1392-1399 + db/client_rules.py:140-155
    text = h.texts(h.tap(OWNER, f"client:match:{cid}"))
    assert "StuA" in text and "HaiB" in text, text
    assert "BaC" not in text and "MotD" not in text, text


def test_bot_and_web_match_the_same_after_studio_to_two_bedrooms(h):
    ls = _four(h)
    bot_cid = h.client(name="SuBot", property_type="studio", bedrooms=0)
    web_cid = h.client(name="SuWeb", property_type="studio", bedrooms=0)
    h.tap(OWNER, f"client:editfield:{bot_cid}:requirements")
    h.text(OWNER, "2PN")
    h.web("PUT", f"/api/client/{web_cid}", {"fields": {"bedrooms": 2}})
    assert _matched(bot_cid, ls) == _matched(web_cid, ls) == {"stu", "2pn"}, (
        _matched(bot_cid, ls), _matched(web_cid, ls))


def test_studio_also_ok_on_two_bedroom_client_matches_both_on_bot(h):
    ls = _four(h)
    cid = h.client(name="Hai", bedrooms=2, district="Sơn Trà")
    assert _matched(cid, ls) == {"2pn"}                   # guard
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "studio cũng được")
    assert _matched(cid, ls) == {"stu", "2pn"}, (_matched(cid, ls), db.get_client(cid))


def test_studio_or_two_bedrooms_paste_matches_both_on_bot_and_web(h):
    ls = _four(h)
    text = "Khách Lan 0905111222 cần studio hoặc 2PN Sơn Trà dưới 15tr"
    saved = h.paste_client(OWNER, text)
    assert saved, "paste saved nothing"
    assert _matched(saved["id"], ls) == {"stu", "2pn"}, (_matched(saved["id"], ls), saved)
    status, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, body
    req = (body.get("fields") or {}).get("requirements") or {}
    web_choices = {str(x).lower() for x in (req.get("accepted_bedrooms") or [])}
    assert "studio" in web_choices and ("2" in web_choices or "2.0" in web_choices), req
    # must-stay-empty partner: plain "studio" is studio only, no 2PN
    only = h.paste_client(OWNER, "Khách Mai 0905333444 cần studio Sơn Trà dưới 15tr")
    assert _matched(only["id"], ls) == {"stu"}, _matched(only["id"], ls)
