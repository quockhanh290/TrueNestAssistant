"""V6.6 (Khanh 17/11 h): a place with a CLOSE context (gan / near / walking distance / di bo ...) uses 3 km, otherwise 5 km."""
from broker_clients import client_request as cr
from broker_clients.feat_clients import parse_client_freetext
from db import client_rules


def test_near_context_words_switch_to_3km():
    assert cr.NEAR_AREA_RADIUS_M == 3000 and cr.AREA_RADIUS_M == 5000
    assert cr.read_area_choices("Khách cần 2PN gần An Thượng hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hải Châu"]
    assert cr.read_area_choices("Khách cần 2PN An Thượng hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hòa Xuân", "Hải Châu"]
    got = cr.read_area_choices("Looking for 1PN near Mỹ Khê beach")
    assert "An Hải" in got and "Hải Châu" in got
    assert not {"Thanh Khê", "Sơn Trà", "Hòa Cường"} & set(got), got
    for t in ("1PN walking distance to Mỹ Khê", "1PN đi bộ 5-10 phút tới Mỹ Khê", "1PN sát Mỹ Khê", "1PN cách Mỹ Khê vài bước",
              "1PN nearby Mỹ Khê", "1PN gần khu Mỹ Khê"):
        assert cr.read_area_choices(t) == got, t
    assert len(cr.read_area_choices("1PN Mỹ Khê")) > len(got)    # no close word -> 5 km, more wards


def test_near_alone_gives_only_its_own_district():
    r = client_rules.client_area("Khách cần 1PN gần An Thượng 8tr")[0]
    assert r.get("district") == "Ngũ Hành Sơn" and not r.get("accepted_areas")
    far = client_rules.client_area("Khách cần 1PN An Thượng 8tr")[0]
    assert far.get("accepted_areas") == ["Ngũ Hành Sơn", "Hòa Xuân"]


def test_gan_without_a_place_changes_nothing():
    for t in ("gần đây", "gần nhất", "cần căn gần đây 8tr", "gọi trước gần nhất", "cách đây 2 ngày"):
        assert not cr.near_context(cr._norm(t)), t
    assert client_rules.client_area("cần căn gần đây 8tr Sơn Trà")[0].get("district") == "Sơn Trà"


def test_bot_and_web_agree(tmp_path, monkeypatch):
    from webapp import api_clients_deals
    for t in ("Khách Lan cần 1PN gần An Thượng hoặc Hải Châu 8tr 0905333001",
              "Khách Lan cần 1PN An Thượng 8tr 0905333002",
              "Khách Lan needs 1PN near Mỹ Khê beach 8tr 0905333003"):
        bot = (parse_client_freetext(t)["requirements"])
        web = api_clients_deals.parse_text_api("client", t, 1)[0]["fields"]["requirements"]
        assert bot.get("accepted_areas") == web.get("accepted_areas") and bot.get("district") == web.get("district"), t


def test_i_client_request_reply_logs_timing_marks(tmp_path, monkeypatch, caplog):
    import asyncio
    import logging
    import time
    import bot
    import db
    from core import config
    from core.utils import _buffers
    from intake import feat_intake
    from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.sqlite"))
    db.init_db()
    uid = 888001
    db.get_or_create_broker(uid, "tm", "Anh tm")
    db.update_broker(uid, pronoun="anh")
    outbox = []
    ctx = MockContext(outbox)
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid),
                      text="Khách Minh Thử Sáu, cần căn 1PN 8tr, Sơn Trà, Zalo 0905222982")

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)

    with caplog.at_level(logging.INFO):
        asyncio.run(go())
    lines = [r.getMessage() for r in caplog.records if "client-request reply sent" in r.getMessage()]
    assert len(lines) == 1 and "send_ms=" in lines[0], lines
