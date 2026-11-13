"""Regression tests for Vietnamese listing-parser false positives."""
import test_flows  # noqa: F401  (selects a temp DB before app imports)

from intake.normalize import normalize_phone
from intake.parser import parse_listing


def test_million_unit_does_not_match_tret():
    fields = parse_listing("Nh\u00e0 1 tr\u1ec7t 2 l\u1ea7u gi\u00e1 15tr")["fields"]
    assert fields["price_vnd"] == 15_000_000


def test_million_unit_does_not_match_truong():
    fields = parse_listing("g\u1ea7n 2 tr\u01b0\u1eddng h\u1ecdc gi\u00e1 9tr")["fields"]
    assert fields["price_vnd"] == 9_000_000


def test_money_deposit_is_not_a_month_count():
    for text in ("c\u1ecdc 12tr", "c\u1ecdc 6tr"):
        assert "deposit_months" not in parse_listing(text)["fields"]


def test_phone_requires_an_exact_valid_length():
    assert normalize_phone("0905123456") == ["0905123456"]
    assert normalize_phone("02363888999") == ["02363888999"]
    assert normalize_phone("09051234567") == []


def test_usd_thousands_separators_are_not_decimals():
    assert parse_listing("$1,200/month")["fields"]["price_vnd"] == 31_200_000
    assert parse_listing("gi\u00e1 3.000 USD")["fields"]["price_vnd"] == 78_000_000


def test_area_thousands_separator_is_preserved():
    fields = parse_listing("2.000m2")["fields"]
    assert fields["area_m2"] == 2_000
    assert "price_vnd" not in fields


def test_existing_short_forms_still_parse():
    assert parse_listing("gi\u00e1 4tr5")["fields"]["price_vnd"] == 4_500_000
    assert parse_listing("gi\u00e1 15tr/thang")["fields"]["price_vnd"] == 15_000_000
    assert parse_listing("gi\u00e1 15 tri\u1ec7u")["fields"]["price_vnd"] == 15_000_000
    assert parse_listing("gi\u00e1 12 c\u1ee7")["fields"]["price_vnd"] == 12_000_000
    fields = parse_listing("3PN2WC studio c\u1ecdc 1 th\u00e1ng \u0111\u00f3ng 3")["fields"]
    assert fields["bedrooms"] == 0
    assert fields["bathrooms"] == 2
    assert fields["deposit_months"] == 1


def test_million_unit_no_diacritics_still_parses():
    for text, expected in (
        ("Cho thue 2PN 500 trieu/thang", 500_000_000),
        ("gia 15 trieu/thang", 15_000_000),
        ("gia 15trieu", 15_000_000),
    ):
        assert parse_listing(text)["fields"]["price_vnd"] == expected


def test_million_unit_does_not_match_unaccented_words_starting_with_tr():
    for word in ("tret", "truong", "truoc", "trong", "tren", "trien"):
        assert "price_vnd" not in parse_listing(f"12 {word}")["fields"]
