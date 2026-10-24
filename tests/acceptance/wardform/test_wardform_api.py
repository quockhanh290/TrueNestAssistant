"""WARDFORM acceptance, server side: the ward choices come from the server,
the client API stores and returns the ward with one shared area label, and an
unknown ward is refused with the shared sentence (gate round 0, rule G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 18/10 (memory project-ward-decisions-18-10): store the old district
    and the new ward, a listing matches when either one matches.
  owner 21/10 (memory project-xbroker-v1-decisions-21-10): a ward alone is
    enough in place of a district; the area reads district first, ward after.
  owner 23/10 (todo item 6): the client form defaults to the 7 old districts,
    the ward is optional.
  measured on 2d7f582: webapp/api_clients_deals.py:253-256 already accepts a
    scalar ward on create, db/clients.py stores district + ward through
    locations.area_levels, db/client_rules.py:72-77 has no ward label, and
    there is no route that lists ward choices (webapp/server.py).
  spec = _spec_wardform.md sections 4.1, 4.2, 4.3.
"""
import inspect

import pytest

import db
from db import client_rules
from wf_harness import NEW_WARDS, WEB_BROKER, Harness



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _shared_ward_error():
    fn = client_rules.client_error_text
    if "broker_id" in inspect.signature(fn).parameters:   # ERR1-CLEAN adds it
        return fn("ward", "not_in_catalog", broker_id=WEB_BROKER)
    return fn("ward", "not_in_catalog")


def test_area_options_route_lists_old_districts_and_new_wards(h):
    body = h.area_options()
    assert body["districts"] == ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn",
                                 "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]
    got = {w["name"]: sorted(w["districts"]) for w in body["wards"]}
    assert got == {name: sorted(ds) for name, ds in NEW_WARDS.items()}
    assert "Hoàng Sa" not in got and "Hội An" not in got


@pytest.mark.parametrize("sent, district, ward, label", [
    ({"district": "Sơn Trà", "ward": "An Hải"}, "Sơn Trà", "An Hải", "Sơn Trà · P. An Hải"),
    ({"ward": "Hòa Cường"}, "Hải Châu", "Hòa Cường", "Hải Châu · P. Hòa Cường"),
    ({"ward": "Hòa Khánh"}, None, "Hòa Khánh", "P. Hòa Khánh"),
    ({"district": "Sơn Trà"}, "Sơn Trà", None, "Sơn Trà"),
])
def test_create_stores_ward_and_returns_one_area_label(h, sent, district, ward, label):
    status, body = h.web("POST", "/api/clients", {"name": "Chị Lan", **sent})
    assert status in (200, 201), body
    cid = body["id"]
    row = db.get_client(cid)
    assert (row.get("district"), row.get("ward")) == (district, ward)
    got = h.web_client(cid)
    assert (got.get("district"), got.get("ward")) == (district, ward)
    assert got.get("area_label") == label, got.get("area_label")
    # The create answer carries the same label, so the done card never guesses.
    assert (body.get("client") or {}).get("area_label") == label, body


def test_update_sets_then_clears_the_ward(h):
    cid = db.create_client(WEB_BROKER, name="Anh Minh",
                           requirements={"district": "Sơn Trà"})
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"ward": "An Hải"}})
    assert status == 200, body
    assert db.get_client(cid)["ward"] == "An Hải"
    assert body["client"].get("area_label") == "Sơn Trà · P. An Hải", body["client"]
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"ward": ""}})
    assert status == 200, body
    row = db.get_client(cid)
    assert not row.get("ward") and row.get("district") == "Sơn Trà"
    assert body["client"].get("area_label") == "Sơn Trà"


def test_unknown_ward_is_refused_with_the_shared_sentence_and_nothing_is_saved(h):
    expected = _shared_ward_error()
    # The shared sentence names the ward field, not the generic fallback.
    assert "Phường" in expected, expected
    before = db.count_clients(WEB_BROKER)
    status, body = h.web("POST", "/api/clients", {"name": "Chị Hoa", "ward": "zzz"})
    assert status == 400, body
    assert (body.get("field"), body.get("reason")) == ("ward", "not_in_catalog"), body
    assert body.get("error_vi") == expected
    assert db.count_clients(WEB_BROKER) == before

    cid = db.create_client(WEB_BROKER, name="Anh Nam",
                           requirements={"district": "Sơn Trà", "ward": "An Hải"})
    status, body = h.web("PUT", f"/api/client/{cid}", {"fields": {"ward": "zzz"}})
    assert status == 400, body
    assert body.get("error_vi") == expected
    assert db.get_client(cid)["ward"] == "An Hải"


def test_matches_payload_carries_ward_and_area_label(h):
    cid = db.create_client(WEB_BROKER, name="Chị Mai",
                           requirements={"district": "Sơn Trà", "ward": "An Hải"})
    _, body = h.web_match_ids(cid)
    client = body.get("client") or {}
    assert client.get("ward") == "An Hải", client
    assert client.get("area_label") == "Sơn Trà · P. An Hải", client
