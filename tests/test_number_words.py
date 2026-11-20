"""SEC-R20 (spec 2): edge cases of the written-price reader (intake/number_words.py), written by the coder.
The acceptance tests live in tests/acceptance/sec_r20; these cover the boundaries the spec lists."""
import pytest

from intake import number_words, parser


@pytest.mark.parametrize("text, expected", [
    ("giá chục triệu/tháng", 10_000_000),
    ("giá mười lăm triệu", 15_000_000),
    ("giá hai mươi lăm triệu/tháng", 25_000_000),
    ("giá mười hai triệu năm/tháng", 12_500_000),
    ("giá hai triệu năm trăm nghìn/tháng", 2_500_000),
    ("rent twelve million/month", 12_000_000),
    ("rent twenty-five million per month", 25_000_000),
    ("rent six million and a half per month", 6_500_000),
])
def test_written_amounts(text, expected):
    assert number_words.read_price(text) == expected
    assert parser.parse_price(text)[0] == expected


@pytest.mark.parametrize("text", [
    "một trăm hai mươi triệu",                 # above the trust ceiling
    "tầng năm, view đẹp",                       # a number word with no money unit
    "xây năm nay, 5 phòng",                     # "năm nay" is a year, not an amount
    "không chín ba năm hai hai hai tám tám tám",  # a phone spelled in words
    "giá thuê bốn triệu/ngày",                  # nightly / daily rate: PRICEDAILY keeps it out of the monthly rent
    "cọc hai triệu",                            # a deposit is not the rent
    "four million VND/night",
])
def test_not_a_monthly_rent(text):
    assert number_words.read_price(text) is None
    assert parser.parse_price(text)[0] is None


def test_digit_price_wins_over_words():
    value, conf = parser.parse_price("Giá 9tr/tháng, cọc mười triệu")
    assert value == 9_000_000 and conf != "words"


def test_rent_not_the_deposit_when_both_are_words():
    assert number_words.read_price("cọc hai triệu, giá mười triệu/tháng") == 10_000_000


def test_confidence_marks_a_price_read_from_words():
    assert parser.parse_price("giá mười hai triệu rưỡi/tháng") == (12_500_000.0, "words")


def test_description_warning_reads_words(monkeypatch):
    from db import descsrc
    assert 10_000_000 in descsrc.extract_money("Giá thuê chỉ mười triệu/tháng thôi ạ")[0]


@pytest.mark.parametrize("raw", [
    "Cho thuê căn hộ 2PN Hiyori, giá mười hai triệu rưỡi/tháng, full nt",
    "nhà Hoà Xuân 3PN giá chín triệu/th",
    "2PN Monarchy giá tám triệu tám/tháng",
])
def test_bot_and_web_read_the_same_written_price(raw):
    """Bot and mini app both read a post through review_queue.read_intake, which runs the shared parser."""
    from intake import parser as listing_parser, review_queue
    direct = listing_parser.parse_listing(raw, photo_count=1)
    via_queue = review_queue.read_intake(raw, 1)
    price = direct["fields"].get("price_vnd")
    assert price and via_queue["fields"].get("price_vnd") == price
    assert via_queue["confidence"].get("price_vnd") == direct["confidence"].get("price_vnd") == "words"
