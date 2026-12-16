"""AREACHIPS 16/12 (Khanh duyet): o Quan cua form «Sua khach» (mini app v3) chon NHIEU bang chip, gui accepted_areas day du + district nhat quan.
Chay: python -m pytest tests/test_areachips_16_12.py -q --timeout=120"""
import _layout  # noqa: F401
import json
import os
import pytest

import test_v3_n4a as n4
from test_v3_n4a import writes_to, client_reply, merged, R5, PRESS, needs_node, chip_group, field, tree

DISTRICTS = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]
STUB = ("(function(){var q=window.document.querySelector;window.document.querySelector=function(s){"
        "if(s==='meta[name=\"tn-districts\"]')return{getAttribute:function(){return %s;}};return q.apply(this,arguments);};})();"
        % json.dumps(json.dumps(DISTRICTS, ensure_ascii=False), ensure_ascii=False))


def v3(tmp_path, path, **kw):
    """Chay form v3 voi meta tn-districts (may chu dat that) de danh sach chip day du."""
    stub = tmp_path / "districts_stub.js"
    stub.write_text(STUB, encoding="utf-8")
    scripts = n4.v3_scripts()
    i = next(k for k, s in enumerate(scripts) if s.endswith("forms3.js"))
    scripts = scripts[:i] + [str(stub)] + scripts[i:]
    r = n4.run(tmp_path, scripts, path, **kw)
    assert "v3-page" in r["html"]
    return r

THREE = ["Hải Châu", "Sơn Trà", "Thanh Khê"]


def rep(**over):
    return merged(R5, client_reply(**over))


def put_body(r):
    ws = writes_to(r, "PUT", "/api/client/c1")
    assert len(ws) == 1, ws
    return ws[0][2]["fields"]


def pressed(html, name):
    gs = [n for n in tree(html).nodes if n.attrs.get("data-field") == name or n.attrs.get("data-chips") == name]
    return {b.attrs.get("data-v") for b in gs[0].walk() if b.tag == "button" and b.attrs.get("aria-pressed") == "true"} if gs else None


@needs_node
def test_three_areas_open_as_three_pressed_chips(tmp_path):
    html = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE))["html"]
    assert pressed(html, "accepted_areas") == set(THREE)
    assert field(html, "district") is None


@needs_node
def test_remove_one_then_save_sends_two_areas_and_no_district(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE),
           steps=[{"chip": ["accepted_areas", "Sơn Trà"]}, PRESS])
    b = put_body(r)
    assert b["accepted_areas"] == ["Hải Châu", "Thanh Khê"] and b["district"] == ""


@needs_node
def test_add_one_gives_four_areas(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE),
           steps=[{"chip": ["accepted_areas", "Ngũ Hành Sơn"]}, PRESS])
    b = put_body(r)
    assert sorted(b["accepted_areas"]) == sorted(THREE + ["Ngũ Hành Sơn"]) and len(b["accepted_areas"]) == 4 and b["district"] == ""


@needs_node
def test_single_district_client_adds_one_gets_two(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Ngũ Hành Sơn", accepted_areas=[]),
           steps=[{"chip": ["accepted_areas", "Sơn Trà"]}, PRESS])
    b = put_body(r)
    assert b["accepted_areas"] == ["Sơn Trà", "Ngũ Hành Sơn"] or sorted(b["accepted_areas"]) == ["Ngũ Hành Sơn", "Sơn Trà"]
    assert b["district"] == ""


@needs_node
def test_down_to_one_area_keeps_district_consistent(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=["Hải Châu", "Sơn Trà"]),
           steps=[{"chip": ["accepted_areas", "Sơn Trà"]}, PRESS])
    b = put_body(r)
    assert b["accepted_areas"] == ["Hải Châu"] and b["district"] == "Hải Châu"


@needs_node
def test_client_without_area_opens_with_only_the_any_area_chip_pressed(tmp_path):
    html = v3(tmp_path, "/clients/c1/edit", replies=rep(district="", accepted_areas=[]))["html"]
    assert pressed(html, "accepted_areas") == {"__any_area"}   # AREACHIPS2: «Khu nào cũng được»


@needs_node
def test_saving_without_touching_the_area_sends_no_area_field(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE),
           steps=[{"type": ["phone", "0905999888"]}, PRESS])
    b = put_body(r)
    assert b == {"phone": "0905999888"}


@needs_node
def test_toggle_off_and_on_again_is_not_a_change_of_areas(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE),
           steps=[{"chip": ["accepted_areas", "Sơn Trà"]}, {"chip": ["accepted_areas", "Sơn Trà"]}, {"type": ["phone", "0905999888"]}, PRESS])
    b = put_body(r)
    assert sorted(b.get("accepted_areas", THREE)) == sorted(THREE)


@needs_node
def test_area_outside_the_standard_list_stays_a_chip(tmp_path):
    html = v3(tmp_path, "/clients/c1/edit", replies=rep(district="", accepted_areas=["Hòa Vang", "Sơn Trà"]))["html"]
    assert pressed(html, "accepted_areas") == {"Hòa Vang", "Sơn Trà"}


def test_the_replace_the_list_hint_is_gone():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp", "static", "v3", "pages-forms-client.js"), encoding="utf-8").read()
    assert "Chọn một quận ở đây sẽ thay cả danh sách" not in src


# ---- server side: the saved body makes matching and labels agree ----
def test_server_saves_two_areas_and_matching_still_accepts_both(tmp_path, monkeypatch):
    from webapp import api_clients_deals
    from core import config
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "ac.sqlite"))
    db.init_db()
    uid = 886030
    db.get_or_create_broker(uid, "ac", "Anh ac")
    cid = db.create_client(uid, name="Khach Ba Khu", phone="0905222965")
    db.update_client(cid, broker_id=uid, accepted_areas=THREE, district="Hải Châu")
    api_clients_deals._update_client(uid, cid, {"accepted_areas": ["Hải Châu", "Thanh Khê"], "district": ""})
    c = db.get_client(cid)
    assert c["accepted_areas"] == ["Hải Châu", "Thanh Khê"] and not c.get("district")
    from db import matching, client_rules
    ok = lambda d: matching._area_matches_any({"parsed": {"district": d}}, c["accepted_areas"])
    assert ok("Hải Châu") and ok("Thanh Khê") and not ok("Sơn Trà")
    assert client_rules.client_area_label(c) == "Hải Châu, Thanh Khê"
    # the old single-district path (bot) still replaces the list
    api_clients_deals._update_client(uid, cid, {"district": "Sơn Trà"})
    assert db.get_client(cid)["accepted_areas"] == ["Sơn Trà"]


def test_label_shows_every_area_even_when_district_holds_only_the_first():
    from db import client_rules
    assert client_rules.client_area_label({"district": "Hải Châu", "ward": None, "accepted_areas": THREE}) == "Hải Châu, Sơn Trà, Thanh Khê"
    assert client_rules.client_area_label({"district": "Hải Châu", "ward": "Hải Châu 1", "accepted_areas": THREE}).startswith("Hải Châu ·")
    assert client_rules.client_area_label({"district": "Hải Châu", "ward": None, "accepted_areas": []}) == "Hải Châu"


@needs_node
def test_ward_is_cleared_when_a_second_area_makes_it_ambiguous_and_kept_when_still_valid(tmp_path):
    base = rep(district="Sơn Trà", ward="An Hải Bắc", accepted_areas=["Sơn Trà"])
    two = v3(tmp_path, "/clients/c1/edit", replies=base, steps=[{"chip": ["accepted_areas", "Hải Châu"]}, PRESS])
    b = put_body(two)
    assert b["ward"] == "" and b["district"] == "" and len(b["accepted_areas"]) == 2
    same = v3(tmp_path, "/clients/c1/edit", replies=base, steps=[{"type": ["phone", "0905999888"]}, PRESS])
    assert put_body(same) == {"phone": "0905999888"}
