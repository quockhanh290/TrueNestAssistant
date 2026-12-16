"""AREACHIPS2 16/12 (Khanh duyet): chip loai tru «Khu nao cung duoc» o o Quan + form «Them khach» dung chung o Quan chip nhieu quan.
Chay: python -m pytest tests/test_areachips_16_12_b.py -q --timeout=120"""
import _layout  # noqa: F401
import json
import os

from test_areachips_16_12 import v3, rep, put_body, pressed, THREE
from test_v3_n4a import writes_to, R4, PRESS, needs_node, field, chip_group, text_of, last

ANY = "__any_area"


def post_body(r):
    ws = writes_to(r, "POST", "/api/clients")
    assert len(ws) == 1, ws
    return ws[0][2]


@needs_node
def test_any_area_chip_is_the_first_option_and_pressed_for_a_client_without_area(tmp_path):
    html = v3(tmp_path, "/clients/c1/edit", replies=rep(district="", accepted_areas=[]))["html"]
    assert ANY in chip_group(html, "accepted_areas") and pressed(html, "accepted_areas") == {ANY}


@needs_node
def test_picking_any_area_clears_every_district_and_sends_empty_list_and_empty_district(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="Hải Châu", accepted_areas=THREE),
           steps=[{"chip": ["accepted_areas", ANY]}, PRESS])
    b = put_body(r)
    assert b["accepted_areas"] == [] and b["district"] == ""
    assert ANY not in json.dumps(b)
    assert pressed(r["afters"][0]["html"], "accepted_areas") == {ANY}


@needs_node
def test_picking_a_district_turns_any_area_off_and_clearing_all_districts_turns_it_back_on(tmp_path):
    r = v3(tmp_path, "/clients/c1/edit", replies=rep(district="", accepted_areas=[]),
           steps=[{"chip": ["accepted_areas", "Sơn Trà"]}, {"chip": ["accepted_areas", "Sơn Trà"]}])
    assert pressed(r["afters"][0]["html"], "accepted_areas") == {"Sơn Trà"}
    assert pressed(r["afters"][1]["html"], "accepted_areas") == {ANY}


@needs_node
def test_add_form_opens_with_any_area_pressed_and_no_ward_choices(tmp_path):
    html = v3(tmp_path, "/clients/new", replies=R4)["html"]
    assert pressed(html, "accepted_areas") == {ANY} and field(html, "district") is None


@needs_node
def test_add_form_two_areas_creates_client_with_both_and_no_district(tmp_path):
    r = v3(tmp_path, "/clients/new", replies=R4, steps=[{"type": ["name", "Chị Lan"]}, {"chip": ["accepted_areas", "Sơn Trà"]},
                                                           {"chip": ["accepted_areas", "Hải Châu"]}, PRESS])
    b = post_body(r)
    assert sorted(b["accepted_areas"]) == ["Hải Châu", "Sơn Trà"] and len(b["accepted_areas"]) == 2 and not b.get("district")


@needs_node
def test_add_form_one_area_sets_district_to_it(tmp_path):
    r = v3(tmp_path, "/clients/new", replies=R4, steps=[{"type": ["name", "Chị Lan"]}, {"chip": ["accepted_areas", "Sơn Trà"]}, PRESS])
    b = post_body(r)
    assert b["accepted_areas"] == ["Sơn Trà"] and b["district"] == "Sơn Trà"


@needs_node
def test_add_form_default_any_area_sends_no_area_field_so_the_server_saves_no_limit(tmp_path):
    r = v3(tmp_path, "/clients/new", replies=R4, steps=[{"type": ["name", "Chị Lan"]}, PRESS])
    b = post_body(r)
    assert "accepted_areas" not in b and "district" not in b and ANY not in json.dumps(b)


@needs_node
def test_add_form_paste_fills_the_area_chips(tmp_path):
    parse = {"fields": {"name": "Chị Hoa", "phone": "0905777888",
                        "requirements": {"max_price": 12_000_000, "accepted_areas": ["Sơn Trà", "Hải Châu"]}}}
    r = v3(tmp_path, "/clients/new", replies=dict(R4, **{"POST /api/clients/parse": parse}),
           steps=[{"type": ["@[data-paste-text]", "can 2PN Son Tra Hai Chau"]}, {"click": "text:Đọc tin"}, PRESS])
    b = post_body(r)
    assert b["accepted_areas"] == ["Sơn Trà", "Hải Châu"] and not b.get("district")


# ---- server: create takes accepted_areas, owner checked, matching accepts every area when empty ----
def _db(tmp_path, monkeypatch, name):
    from core import config
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / name))
    db.init_db()
    return db


def test_server_create_saves_accepted_areas_and_district_like_the_form_sends(tmp_path, monkeypatch):
    db = _db(tmp_path, monkeypatch, "b1.sqlite")
    from webapp import api_clients_deals
    uid = 886031
    db.get_or_create_broker(uid, "acb", "Anh acb")
    out = api_clients_deals._create_client(uid, {"name": "Khach Hai Khu", "accepted_areas": ["Hải Châu", "Sơn Trà"], "district": ""})
    c = db.get_client(out[0]["id"])
    assert c["accepted_areas"] == ["Hải Châu", "Sơn Trà"] and not c.get("district") and c["broker_id"] == uid
    out = api_clients_deals._create_client(uid, {"name": "Khach Mot Khu", "accepted_areas": ["Sơn Trà"], "district": "Sơn Trà"})
    c = db.get_client(out[0]["id"])
    assert c["district"] == "Sơn Trà" and c["accepted_areas"] == ["Sơn Trà"]


def test_server_create_is_owned_by_the_caller_and_other_broker_cannot_edit_it(tmp_path, monkeypatch):
    db = _db(tmp_path, monkeypatch, "b2.sqlite")
    from webapp import api_clients_deals
    a, b = 886032, 886033
    db.get_or_create_broker(a, "a", "A"); db.get_or_create_broker(b, "b", "B")
    out = api_clients_deals._create_client(a, {"name": "Khach Cua A", "accepted_areas": ["Hải Châu"], "district": "Hải Châu"})
    cid = out[0]["id"]
    assert db.get_client(cid)["broker_id"] == a
    try:
        res = api_clients_deals._update_client(b, cid, {"accepted_areas": [], "district": ""})
    except Exception as exc:     # a missing/foreign client may raise or answer with an error status
        res = exc
    assert not (isinstance(res, tuple) and res[-1] == 200)
    assert db.get_client(cid)["accepted_areas"] == ["Hải Châu"]


def test_any_area_client_matches_every_district_in_matching(tmp_path, monkeypatch):
    db = _db(tmp_path, monkeypatch, "b3.sqlite")
    from webapp import api_clients_deals
    from db import matching
    uid = 886034
    db.get_or_create_broker(uid, "any", "Any")
    out = api_clients_deals._create_client(uid, {"name": "Khach Moi Khu", "accepted_areas": [], "district": ""})
    c = db.get_client(out[0]["id"])
    assert not c.get("accepted_areas") and not c.get("district")
    for d in ("Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"):
        listing = {"parsed": {"district": d, "price_vnd": 10_000_000, "bedrooms": 1}}
        assert matching._passes_hard(listing, dict(c, budget_max=None, bedrooms=None, accepted_bedrooms=[])) is True, d
    one = dict(c, accepted_areas=["Sơn Trà"], district="Sơn Trà", budget_max=None, bedrooms=None, accepted_bedrooms=[])
    assert matching._passes_hard({"parsed": {"district": "Hải Châu"}}, one) is False   # the rule is not vacuous


def test_i18n_has_any_area_and_generated_file_is_in_sync():
    from webapp import broker_text
    assert broker_text.EN["Khu nào cũng được"] == "Any area"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gen = open(os.path.join(root, "webapp", "static", "v3", "i18n-en.js"), encoding="utf-8").read()
    assert broker_text.js_source().replace("\r\n", "\n") == gen.replace("\r\n", "\n")
