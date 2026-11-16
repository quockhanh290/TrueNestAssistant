"""AVAILDATE: a concrete availability date written after "trống/available/vacant".

One shared rule (db.listing_rules.stated_available_date) feeds occupied_until_date,
normalize_available_from and intake.parser.parse_availability.  Sentences below are
taken from real RID posts (scripts/e2e/fixtures/rid_texts.json and the dupfix /
readfix4 / sec8 / secfix fixtures).
"""
import datetime as dt

import pytest

from db import listing_rules
from intake import parser

TODAY = dt.date(2026, 11, 16)


@pytest.mark.parametrize("text,expected", [
    ("Trống từ 31/10 - Vào ở ngay!", "31/10"),
    ("📌 Trống từ 1-10 ( xem nhà trước ok) Giá thuê: 30 triệu/tháng", "1/10"),
    ("📅 **Trống từ ngày 7/10** 🏢 **Tầng 6 – Studio**", "7/10"),
    ("trống từ ngày 20/09/2026 Giá thuê: 12 triệu", "20/9/2026"),
    ("🍀🍀 (TRỐNG 29/9) HOÀNG BÍCH SƠN – CĂN HỘ 2PN", "29/9"),
    ("🗓 Ngày trống: 15/10 👀 Xem phòng", "15/10"),
    ("trống 15/12", "15/12"),
    ("Trống từ 5 tháng 12", "5/12"),
    ("trống từ ngày 5 tháng 12 năm 2027", "5/12/2027"),
    ("trong từ ngày 08/10 tại Sơn Trà", "8/10"),
    ("vacant 20/11", "20/11"),
    ("📅 Available from October 3rd", "october 3rd"),
    ("📅 Available from 14 October 2026", "14 october 2026"),
    ("Available from 1 Dec", "1 dec"),
    ("Available from Dec 1", "dec 1"),
    ("vacant from 1st December", "1st december"),
    ("✨ Available 29 September 📲 Zalo", "29 september"),
    ("[AVAILABLE OCT 9] Brand new house", "oct 9"),
    ("🗓 Available: October 5 📝 Minimum Lease: 3 months", "october 5"),
    ("Move-in date: October 17th", "october 17th"),
    ("Status: Available for move-in from Oct 7th", "oct 7th"),
])
def test_stated_date_is_read(text, expected):
    assert listing_rules.stated_available_date(text) == expected
    assert listing_rules.occupied_until_date(text) == expected


@pytest.mark.parametrize("text", [
    "Khai trương ngày 1/10, giảm giá",              # opening day, no availability anchor
    "Đăng ngày 15/11 lúc 10:30",                    # posting date
    "Liên hệ xem nhà 9/10",                         # a date without anchor
    "Available may vary",                           # month word without a day
    "trống 2 phòng, còn 1/2 tầng",                  # fraction after anchor words
    "trống 1/2 phòng",                              # fraction of rooms, not a date
    "Phòng trống 2/3 tầng",
    "trống 5/20",                                   # month 20 does not exist
    "trong 15/12",                                  # unaccented trong without "từ" is "inside"
    "Giá từ 9.5 triệu, trống ngay",                 # "trống ngay" is handled elsewhere
    "",
    None,
])
def test_no_anchor_or_not_a_date_is_ignored(text):
    assert listing_rules.stated_available_date(text) is None


@pytest.mark.parametrize("text,expected", [
    ("Trống từ 5 tháng 12", "2026-12-05"),
    ("trống 15/12", "2026-12-15"),
    ("vacant 20/11", "2026-11-20"),
    ("available from 1 Dec", "2026-12-01"),
    ("Available from Dec 1", "2026-12-01"),
    ("vacant from 1st December", "2026-12-01"),
    ("trống từ ngày 20-12", "2026-12-20"),
    ("trống từ ngày 5 tháng 12 năm 2027", "2027-12-05"),
    ("Available 1st December 2027", "2027-12-01"),
    # No year: the existing rule (unchanged) rolls a date more than 6 months in the past
    # to next year ...
    ("trống 15/1", "2027-01-15"),
    ("trống 15/5", "2027-05-15"),
    # ... and treats a date that has only just passed as "available now" (today).
    # NOTE: "Trống từ 31/10" on 16/11/2026 therefore gives today, not 31/10/2027.
    ("Trống từ 31/10", "2026-11-16"),
])
def test_normalize_available_from_takes_the_phrase(text, expected):
    assert listing_rules.normalize_available_from(text, today=TODAY) == expected


@pytest.mark.parametrize("text,expected", [
    ("Trống từ 31/10 - Vào ở ngay!", "from 31/10"),
    ("trống từ 5 tháng 12", "from 5/12"),
    ("vacant 20/11", "from 20/11"),
    ("Available from 1 Dec", "from 1 dec"),
])
def test_parse_availability_uses_the_same_rule(text, expected):
    assert parser.parse_availability(text, listing=True) == (expected, "high")


def test_parse_availability_still_ignores_fractions_and_dates_without_anchor():
    for text in ("trống 1/2 phòng", "Khai trương ngày 1/10", "Available may vary"):
        assert parser.parse_availability(text, listing=True) == (None, None)


def test_old_phrases_keep_working():
    assert listing_rules.occupied_until_date("đang thuê tới 31/12") == "31/12"
    assert listing_rules.occupied_until_date("hết hợp đồng ngày 15/1") == "15/1"
    assert listing_rules.occupied_until_date("trống từ tháng 12") == "1/12"
    assert listing_rules.occupied_until_date("30/11 hết hợp đồng") == "30/11"


def test_full_post_reaches_available_from_field():
    post = ("CĂN HỘ STUDIO AN THƯỢNG - Trống từ ngày 20-12\n"
            "Giá thuê: 8 triệu/tháng, full nội thất, 1 phòng ngủ, 35m2")
    fields = parser.parse_listing(post)["fields"]
    assert fields.get("availability_note") == "from 20/12"
    assert fields.get("available_from")
