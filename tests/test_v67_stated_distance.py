"""V6.7 (Khanh 17/11): a distance the client wrote around a place sets the radius = number x (1 + tolerance), capped."""
from broker_clients import client_request as cr
from broker_clients.feat_clients import parse_client_freetext
from db import client_rules


def test_constants_and_conversion():
    assert cr.STATED_DISTANCE_TOLERANCE == 0.2 and cr.MAX_STATED_RADIUS_M == 15000
    assert cr.stated_radius_m(10000) == 12000 and cr.stated_radius_m(500) == 600
    assert cr.stated_radius_m(100000) == 15000
    assert cr.stated_distance_m("cach", "") is None
    assert cr.stated_distance_m("", " 10km") == 10000
    assert cr.stated_distance_m("within 2 km of ", "") == 2000
    assert cr.stated_distance_m("", " ban kinh 4km") == 4000
    assert cr.stated_distance_m("", " 500m toi bien") == 500
    assert cr.stated_distance_m("", " 40m2 8tr") is None
    assert cr.stated_distance_m("", " 8tr") is None
    assert cr.stated_distance_m("di bo 5 phut toi ", "") is None


def test_stated_distance_overrides_the_default_and_near():
    wide = cr.read_area_choices("cần 1PN cách An Thượng 10km")
    assert {"Hải Châu", "Sơn Trà", "Thanh Khê", "Cẩm Lệ"} <= set(wide) and len(wide) > 8, wide
    assert cr.read_area_choices("cần 1PN gần An Thượng 10km") == wide      # the number beats "gan"
    assert cr.read_area_choices("An Thượng 3km hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hòa Xuân", "Hải Châu"]
    two = cr.read_area_choices("within 2 km of Mỹ Khê beach")
    assert "An Hải" in two and "Hải Châu" in two and "Hòa Cường" not in two, two


def test_no_number_keeps_near_3km_and_default_5km_and_walking_minutes_stay_3km():
    assert cr.read_area_choices("An Thượng hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hòa Xuân", "Hải Châu"]
    assert cr.read_area_choices("gần An Thượng hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hải Châu"]
    assert cr.read_area_choices("An Thượng đi bộ 5 phút hoặc Hải Châu") == ["Ngũ Hành Sơn", "Hải Châu"]
    assert cr.read_area_choices("1PN An Thượng 40m2 8tr") == ["Ngũ Hành Sơn", "Hòa Xuân"]


def test_bot_and_web_agree():
    from webapp import api_clients_deals
    for t in ("Khách Lan cần 1PN cách An Thượng 10km 8tr 0905333011",
              "Khách Lan needs 1PN within 2 km of Mỹ Khê 8tr 0905333012",
              "Khách Lan cần 1PN An Thượng bán kính 4km 0905333013"):
        bot = parse_client_freetext(t)["requirements"]
        web = api_clients_deals.parse_text_api("client", t, 1)[0]["fields"]["requirements"]
        assert bot.get("accepted_areas") == web.get("accepted_areas"), t
    assert len(parse_client_freetext("Khách Lan cần 1PN cách An Thượng 10km 8tr 0905333011")["requirements"]["accepted_areas"]) > 8
