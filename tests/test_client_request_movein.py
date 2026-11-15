import datetime as dt
from zoneinfo import ZoneInfo

from broker_clients import client_request


def test_move_in_phrases_are_iso_and_use_vietnam_date(monkeypatch):
    # Vietnam is already 2026-10-20 while Calgary is still 2026-10-19.
    calgary = dt.datetime(2026, 10, 19, 11, 30, tzinfo=ZoneInfo("America/Edmonton"))
    monkeypatch.setattr(client_request.vntime, "now", lambda: calgary.astimezone(client_request.vntime.VN_TZ))
    cases = {
        "Cần nhà từ ngày 1/11": "2026-11-01",
        "Dọn vào 01/11/2026": "2026-11-01",
        "Vào ở từ 1-11": "2026-11-01",
        "Chuyển vào đầu tháng 11": "2026-11-01",
        "Cần nhà giữa tháng 11": "2026-11-15",
        "Move in cuối tháng 11": "2026-11-30",
        "Starting early November": "2026-11-01",
        "Starting from November 19th": "2026-11-19",
        "Starting Saturday, August 1st": "2027-08-01",
        "Move in today or tomorrow": "2026-10-20",
        "Move in ngay": "2026-10-20",
        "Dọn vào ngay từ ngày mai": "2026-10-21",
        "Need a place asap": "2026-10-20",
        "Move in tuần sau": "2026-10-27",
        "Move in tháng sau": "2026-11-01",
        "Starting 1.11": "2026-11-01",
        "Move in tháng 9": "2027-09-01",
    }
    for sentence, expected in cases.items():
        assert client_request.parse_client_request(sentence)["move_in"] == expected, sentence


def test_reader_still_covers_obvious_lease_and_pet_variants():
    assert client_request.parse_client_request("Need a home for 7 weeks")['lease_note'] == "short_term"
    assert client_request.parse_client_request("Looking for a monthly lease")['lease_note'] == "long_term"
    assert "lease_note" not in client_request.parse_client_request("Giá thuê hàng tháng là 8 triệu")
    assert "lease_note" not in client_request.parse_client_request("Monthly rent is 8 million VND")
    assert client_request.parse_client_request("Short-term rental, monthly price")['lease_note'] == "short_term"
    assert client_request.parse_client_request("A lease for half a year")['lease_months'] == 6
    assert "lease_months" not in client_request.parse_client_request("My baby is half a year old")
    assert client_request.parse_client_request("I am bringing my dog")['pets'] == "allowed"
    assert client_request.parse_client_request("Without any animals")['pets'] == "none"
    assert client_request.parse_client_request("Không nuôi thú cưng, cần có chỗ để xe")['pets'] == "none"
    assert client_request.parse_client_request("Có một chú mèo, cần chỗ ở cho phép nuôi mèo")['pets'] == "allowed"


def test_lease_and_pet_guards_survive_narrow_rule_mutations():
    # Both labels are present; the explicit short stay wins.
    assert client_request.parse_client_request(
        "I need a short-term stay for 7 weeks, not a long-term lease"
    )["lease_note"] == "short_term"
    # Rental context alone is not enough: the duration belongs to the baby.
    assert "lease_months" not in client_request.parse_client_request(
        "I need a rental lease for my baby, who is half a year old"
    )
    # Unaccented "cho" in "co cho" is not the animal word "cho".
    assert "pets" not in client_request.parse_client_request(
        "Cần có chỗ để xe gần trường"
    )


def test_move_in_uses_vietnam_date_when_calgary_is_still_previous_day(monkeypatch):
    # At 23:00 in Calgary it is already 20 October in Vietnam.
    calgary = dt.datetime(2026, 10, 19, 23, 0,
                          tzinfo=ZoneInfo("America/Edmonton"))
    assert client_request.parse_client_request(
        "Move in ngay", reference_time=calgary
    )["move_in"] == "2026-10-20"


def test_dates_without_a_clear_move_in_intent_are_left_empty(monkeypatch):
    # Each case is a regression for a false positive in the part-1 reader.
    calgary = dt.datetime(2026, 10, 19, 11, 30, tzinfo=ZoneInfo("America/Edmonton"))
    monkeypatch.setattr(client_request.vntime, "now", lambda: calgary.astimezone(client_request.vntime.VN_TZ))
    cases = [
        "Renting out my apartment from 7 November until 11 December.",
        "Looking for a travel companion flying to Germany from August 20.",
        "The apartment is available to view on 5 May.",
        "My current lease ends on 15 November.",
        "Budget 1/11 million; call 0901234567.",
        "I will arrive from 19 October and can do viewings any day from then.",
        "Urgently seeking foster or forever homes for kittens from August 20.",
        "I am ready to stop by from September 1; please arrange a viewing.",
        "Availability starting mid September; please send available listings.",
        "Xem căn hộ ngày mai rồi quyết định.",
        "Cần thuê ngày, không cần thuê theo tháng.",
        "Budget from 5.5 to 7 million; need 1-2 bedrooms for 2-3 months.",
        "Cần căn hộ có thang máy, ngân sách 8 triệu.",
        "Looking at apartments tomorrow; I will decide after seeing them.",
        "Mai mới đi xem nhà, chưa quyết định thuê.",
    ]
    for sentence in cases:
        assert "move_in" not in client_request.parse_client_request(sentence), sentence
    assert client_request.parse_client_request("Cần nhà từ tháng 2 năm 2027")['move_in'] == "2027-02-01"
    assert client_request.parse_client_request("Cần nhà từ tháng 12 năm 2027")['move_in'] == "2027-12-01"
    assert client_request.parse_client_request("Move-in: September 2026")['move_in'] == "2026-09-01"
    assert client_request.parse_client_request(
        "Cần nhà từ ngày 10 tháng 8",
        reference_time=dt.date(2026, 7, 17),
    )['move_in'] == "2026-08-10"
    assert client_request.parse_client_request(
        "Cần thuê ngày; move in 15 November",
        reference_time=dt.date(2026, 10, 20),
    )['move_in'] == "2026-11-15"
    assert client_request.parse_client_request(
        "Cần chuyển vào từ ngày 22-24 tháng 7",
        reference_time=dt.date(2026, 7, 17),
    )['move_in'] == "2026-07-22"
