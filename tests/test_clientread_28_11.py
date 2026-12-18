"""CLIENTREAD (Khanh 28/11): the broker paste of a renter post keeps contact, exclusions, every preferred
building, the budget floor, the stay range and the soft needs; the renter reader agrees on the shared fields;
an excluded building removes only listings in that building.

Sample: the couple's bilingual post Khanh forwarded on staging (tests/fixtures/clientread_vallisa.txt).
"""
import datetime as dt
from pathlib import Path

import pytest

from core import config
import db
from db import client_rules, matching
from broker_clients import client_request
from broker_clients.feat_clients import parse_client_freetext, _paste_confirm_text

SAMPLE = (Path(__file__).parent / "fixtures" / "clientread_vallisa.txt").read_text(encoding="utf-8")
NOW = dt.datetime(2026, 11, 28, 10, 0)


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    path = str(tmp_path / "clientread.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(7281, "cr", "Clientread")
    return path


@pytest.fixture(scope="module")
def broker():
    return parse_client_freetext(SAMPLE)


@pytest.fixture(scope="module")
def renter():
    return client_request.parse_client_request(SAMPLE, reference_time=NOW)


# ---- 1. contact -----------------------------------------------------------------------------------------

def test_broker_reads_telegram_and_facebook_contact(broker):
    assert broker["requirements"]["contacts"] == ["Telegram @VallisaYoung", "Facebook Messenger"]


@pytest.mark.parametrize("text,expected", [
    ("Cần căn 1PN Sơn Trà 10tr, nhắn t.me/lan_anh88 nhé", ["Telegram @lan_anh88"]),
    ("Need studio 8m, contact Zalo 0905 123 456", ["Zalo 0905123456"]),
    ("Looking for 2BR, WhatsApp +79149012861", ["WhatsApp +79149012861"]),
    ("Cần thuê căn 2PN Hải Châu 12tr", []),
])
def test_contact_kinds(text, expected):
    assert client_request.read_client_contacts(text) == expected


def test_renter_bot_still_masks_handles_before_ai():
    from ai import demand_ai
    assert "@VallisaYoung" not in demand_ai.mask_contacts(SAMPLE)


# ---- 2. exclusions --------------------------------------------------------------------------------------

def test_broker_excludes_both_buildings_by_name(broker):
    req = broker["requirements"]
    assert req["excluded_areas"] == [{"building": "Sam Towers"}, {"building": "Hiyori"}]
    # the excluded names never become a wanted area
    assert "Sam Towers" not in req.get("preferred_buildings", [])
    assert req.get("district") is None


def test_renter_reader_excludes_both_buildings(renter):
    names = [x.get("alias") for x in renter["excluded_areas"] if x.get("level") == "building"]
    assert "hiyori" in names and "sam towers" in names


@pytest.mark.parametrize("text", [
    "Cần căn 2PN, 12tr. Không quan tâm đến: Sam Towers, Hiyori.",
    "Need a 2BR, 12m. Not interested in: Sam Towers, Hiyori.",
    "Cần căn 2PN 12tr, trừ các tòa Sam Towers, Hiyori nhé",
    "Cần căn 2PN 12tr, vui lòng không giới thiệu Sam Towers và Hiyori",
])
def test_exclusion_phrasings(text):
    excluded = client_rules.excluded_labels(client_rules.read_client_requirements(text).get("excluded_areas"))
    assert excluded == ["Sam Towers", "Hiyori"]


def test_list_exclusion_stops_at_its_line():
    req = client_rules.read_client_requirements(
        "Cần căn 1PN 10tr.\nKhông quan tâm: Hiyori\nỞ Hải Châu thì tốt")
    assert client_rules.excluded_labels(req.get("excluded_areas")) == ["Hiyori"]
    assert req.get("district") == "Hải Châu"


def test_excluded_building_removes_only_that_building():
    client = {"excluded_areas": [{"building": "Sam Towers"}, {"building": "Hiyori"}]}
    def listing(building, district="Hải Châu", ward=None):
        return {"parsed": {"building_name": building, "district": district, "ward": ward}}
    hit = lambda l: any(matching._excluded_area_matches(l, a) for a in client["excluded_areas"])
    assert hit(listing("SAM Tower"))
    assert hit(listing("SAM Towers"))
    assert hit(listing("Hiyori Aqua Tower", "Sơn Trà"))
    assert not hit(listing("The Filmore"))
    assert not hit(listing(None))


def test_renter_building_exclusion_does_not_exclude_its_ward(renter):
    hiyori = next(x for x in renter["excluded_areas"] if x.get("alias") == "hiyori")
    same_ward = {"parsed": {"building_name": "Sun Ponte Residence", "district": "Sơn Trà", "ward": hiyori["ward"]}}
    assert not matching._excluded_area_matches(same_ward, hiyori)


def test_create_client_keeps_building_exclusion(fresh_db, broker):
    cid = db.create_client(7281, name="Vallisa", requirements=broker["requirements"])
    assert db.get_client(cid)["excluded_areas"] == [{"building": "Sam Towers"}, {"building": "Hiyori"}]


# ---- 3. preferred buildings -----------------------------------------------------------------------------

def test_broker_keeps_every_preferred_building(broker):
    req = broker["requirements"]
    assert req["preferred_buildings"] == ["Panoma", "Sun Ponte", "Masteri Rivera", "The Filmore", "Monarchy",
                                          "Bach Dang"]
    assert req["accepted_areas"] == ["Hải Châu", "Sơn Trà", "Ngũ Hành Sơn"]


def test_renter_reader_keeps_monarchy_beside_sun_ponte(renter):
    names = [x["name"] for x in renter["areas"]]
    assert "Sun Ponte Residence" in names and "The Monarchy" in names
    assert sorted({x["district"] for x in renter["areas"]}) == sorted(["Hải Châu", "Sơn Trà", "Ngũ Hành Sơn"])


def test_panoma_is_the_sun_cosmo_project():
    # data/buildings.json lists "Panoma - Sun Cosmo Residence Da Nang": same project, same district.
    assert client_request.known_building("panoma") in ("Sun Cosmo Residence", "Panoma")
    entry = client_request.BUILDING_AREAS["panoma"][0]
    assert entry["name"] == "Sun Cosmo Residence" and entry["district"] == "Ngũ Hành Sơn"


# ---- 4. budget floor and stay range, same on both readers ----------------------------------------------

def test_budget_floor_kept_on_both_readers(broker, renter):
    assert (broker["requirements"]["min_price"], broker["requirements"]["max_price"]) == (15_000_000, 17_000_000)
    assert (renter["min_price"], renter["max_price"]) == (15_000_000, 17_000_000)


def test_stay_range_same_on_both_readers(broker, renter):
    assert broker["requirements"]["lease_months"] == renter["lease_months"] == 2
    assert broker["requirements"]["lease_range"] == [2, 3]
    assert client_rules.lease_text(broker["requirements"]) == "2–3 tháng"


def test_single_budget_unchanged():
    req = client_rules.read_client_requirements("Cần căn 1PN Hải Châu, ngân sách 15 triệu")
    assert req.get("min_price") is None and req.get("max_price") == 15_000_000


# ---- 5. soft needs into the client note ----------------------------------------------------------------

def test_soft_needs_and_note(broker):
    req = broker["requirements"]
    for label in ("Yên tĩnh", "Không ẩm mốc, không mùi", "Có phòng làm việc riêng", "Phòng tắm vách kính",
                  "Nội thất đẹp, hoàn thiện tốt"):
        assert label in req["soft_needs"]
    assert req.get("bilingual") is True
    assert not req.get("needs_foreigner_ok")
    note = client_rules.paste_note_text(req)
    # CLIENTREAD2: contacts and buildings live in their own fields, the note keeps the rest
    assert "Telegram" not in note and "Hiyori" not in note
    assert "Thuê 2–3 tháng" in note
    assert "Khách viết song ngữ Việt/Anh" in note


def test_note_saved_with_client(fresh_db, broker):
    cid = db.create_client(7281, name="Vallisa", requirements=broker["requirements"])
    db.add_note(cid, client_rules.paste_note_text(broker["requirements"]), broker_id=7281)
    assert "Yêu cầu thêm: Yên tĩnh" in db.get_client(cid)["notes"]


# ---- the confirmation card -----------------------------------------------------------------------------

def test_confirm_card_lines(broker):
    card = _paste_confirm_text(broker)
    assert "💬 Liên hệ: <b>Telegram @VallisaYoung, Facebook Messenger</b>" in card
    assert "💰 Ngân sách: <b>15tr-17tr</b>" in card
    assert "📍 Khu vực: <b>Hải Châu, Sơn Trà, Ngũ Hành Sơn</b>" in card
    assert "🚫 Không nhận: <b>Sam Towers, Hiyori</b>" in card
    assert "📆 Thuê: <b>2–3 tháng</b>" in card
    assert "🏢 Tòa nhà ưu tiên:" in card and "Monarchy" in card and "Masteri Rivera" in card
    assert "📝 Ghi chú:" in card
    assert "bạn" not in card.lower()
