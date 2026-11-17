"""V6.5 (Khanh 17/11): (e) a lone place follows the 5 km rule; (f) a place not in the tables is said out loud."""
import asyncio

import db
from broker_clients import client_request
from broker_clients.feat_clients import (
    _paste_confirm_kb, _paste_confirm_text, parse_client_freetext)
from core import config
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser

UNKNOWN = "Khách Minh Thử Tám, cần căn 1PN 8tr, Sơn Trà hoặc Chợ Hàn, Zalo 0905222971"


def test_e_standalone_place_takes_the_5km_neighbours():
    p = parse_client_freetext("Khách Lan cần căn 1PN An Thượng 8tr Zalo 0905222972")
    assert p["requirements"]["accepted_areas"] == ["Ngũ Hành Sơn", "Hòa Xuân"]
    for t, d in (("Khách Hà cần 1PN Sơn Trà 8tr Zalo 0905222973", "Sơn Trà"),
                 ("Khách Hà cần 1PN Hải Châu 8tr Zalo 0905222974", "Hải Châu")):
        r = parse_client_freetext(t)["requirements"]
        assert r.get("district") == d and not r.get("accepted_areas"), t


def test_f_unknown_place_after_hoac_is_flagged_and_known_one_still_saved():
    p = parse_client_freetext(UNKNOWN)
    assert p["area_unknown"] == "Chợ Hàn"
    assert p["requirements"].get("district") == "Sơn Trà"
    txt = _paste_confirm_text(p, "anh")
    assert "Em chưa biết Chợ Hàn ở khu nào, anh chọn thêm khu nhé." in txt
    rows = _paste_confirm_kb(p).inline_keyboard
    assert len(rows) <= 6
    assert any(b.callback_data.startswith("clients:pastearea:") for r in rows for b in r)


def test_f_no_false_alarm_on_known_or_plain_requests():
    for t in ("Khách Hà cần 2PN Sơn Trà hoặc Hải Châu 9tr 0905222964",
              "Khách Hà cần 2PN Sơn Trà 9tr, dọn vào tháng 12 hoặc tháng 1, 0905222965",
              "Khách Hà cần 2PN Sơn Trà 9tr, nuôi mèo hoặc chó, 0905222966"):
        assert not parse_client_freetext(t).get("area_unknown"), t
    p = parse_client_freetext(UNKNOWN)
    assert not _paste_confirm_kb(parse_client_freetext("Khách Hà cần 2PN Sơn Trà 9tr 0905222964")).inline_keyboard[0][0].callback_data.startswith("clients:pastearea:")
    assert p["area_unknown"]


def test_f_tapping_a_district_adds_it_and_clears_the_warning(tmp_path, monkeypatch):
    from broker_clients import feat_clients
    from geo import locations
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "au.sqlite"))
    db.init_db()
    uid = 887001
    db.get_or_create_broker(uid, "au", "Anh au")
    outbox = []
    ctx = MockContext(outbox)
    ctx.user_data["adding_client"] = {"step": "paste_confirm", "parsed": parse_client_freetext(UNKNOWN)}
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text="x")
    q = MockCallbackQuery(outbox, "clients:pastearea:%d" % next(i for i, d in enumerate(locations.OLD_DISTRICTS) if d != "Sơn Trà"), MockUser(uid), msg)
    asyncio.run(feat_clients.client_paste_confirm_cb(MockUpdate(callback_query=q), ctx))
    parsed = ctx.user_data["adding_client"]["parsed"]
    assert parsed["area_unknown"] is None
    assert len(parsed["requirements"]["accepted_areas"]) == 2 and "Sơn Trà" in parsed["requirements"]["accepted_areas"]
    assert "chưa biết" not in [o for o in outbox if o.get("kind") == "edit"][-1]["text"]


def test_f_web_parse_gives_the_same_sentence_as_the_bot(tmp_path, monkeypatch):
    from webapp import api_clients_deals
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "au2.sqlite"))
    db.init_db()
    uid = 887002
    db.get_or_create_broker(uid, "au2", "Anh au2")
    db.update_broker(uid, pronoun="anh")
    out, code = api_clients_deals.parse_text_api("client", UNKNOWN, uid)
    assert code == 200 and "Em chưa biết Chợ Hàn ở khu nào, anh chọn thêm khu nhé." in out["notice_vi"]


def test_g_client_name_with_four_words_is_not_cut():
    from db.client_rules import extract_client_name as name
    assert name("Khách Minh Thử Mười Một, cần căn 1PN 8tr, Sơn Trà, Zalo 0905222981", "0905222981") == "Minh Thử Mười Một"
    assert name("Khách Minh Thử Sáu, cần căn 1PN 0905222982", "0905222982") == "Minh Thử Sáu"
    assert name("Khách Lan, Sơn Trà 0905222983", "0905222983") == "Lan"
    assert name("Khách John Smith cần 2PN 0905222984", "0905222984") == "John Smith"
    assert parse_client_freetext("Khách Minh Thử Mười Một, cần căn 1PN 8tr, Sơn Trà, Zalo 0905222985")["name"] == "Minh Thử Mười Một"
