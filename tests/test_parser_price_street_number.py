"""A price written after a numbered street group is not the street number (5/11).

Seen while writing the LATEPHOTO tests: "An Thượng 12tr/tháng" became "Đường An Thượng 12" and
"12tr/tháng An Thượng" became "Dương Thưởng" (the catalog street "Thưởng"). With STREETNUM
(4190cfd) the AI path adopts the parser's numbered street, so the wrong number reached the card.
"""
import os

os.environ.setdefault("LISTING_AI", "0")

import pytest  # noqa: E402

from intake import parser as listing_parser  # noqa: E402


def street(text):
    return listing_parser.parse_listing(text)["fields"].get("street")


@pytest.mark.parametrize("text", [
    "Cho thuê 2PN An Thượng 12tr/tháng",
    "Cho thuê 2PN An Thượng 12 triệu",
    "Studio Xuân Thiều 5tr5",
    "Cho thuê nhà Hòa Phú 7 triệu",
    "Cho thuê An Thượng 2 căn 2PN 12tr",
])
def test_price_or_count_is_not_a_street_number(text):
    assert street(text) is None


def test_group_name_alone_is_not_its_last_word():
    assert street("Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456") is None


@pytest.mark.parametrize("text, expected", [
    ("Cho thuê 2PN An Thượng 4 giá 12tr", "Đường An Thượng 4"),
    ("Cho thuê 2PN đường An Thượng 4, 12tr", "Đường An Thượng 4"),
    ("Nhà K18 Lý Thường Kiệt 15tr", "Lý Thường Kiệt"),
    ("Phòng trọ 2tr5 Hoàng Diệu", "Hoàng Diệu"),
    ("Nhà 3 tầng 30 Tháng 4 giá 10tr", "Đường 30 Tháng 4"),
])
def test_real_street_numbers_and_names_stay(text, expected):
    assert street(text) == expected
