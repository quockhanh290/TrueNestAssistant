"""XT5 (after XT2): the house-type quality row "street" (10 points) wants a house number and a street.
Since XT2 the number lives in parsed["house_number"] and ``street`` is the bare name, so the row must
read both. Measured before the fix: street "Đường Hà Bổng" + house_number "Số 45" earned 0/10."""
import pytest

from core import schema


def _street_row(parsed):
    rows = [r for r in schema.quality_rows(parsed) if r["field"] == "street"]
    assert len(rows) == 1
    return rows[0]


def test_house_number_plus_street_name_earns_the_points():
    row = _street_row({"property_type": "house", "street": "Đường Hà Bổng", "house_number": "Số 45"})
    assert row["ok"] and row["earned"] == row["max"] == 10


@pytest.mark.parametrize("number", ["Kiệt 368", "Số 45/3", "Hẻm 12A"])
def test_alley_and_compound_numbers_count(number):
    assert _street_row({"property_type": "house", "street": "Đường Trần Cao Vân",
                        "house_number": number})["ok"]


def test_street_name_alone_still_earns_nothing():
    row = _street_row({"property_type": "house", "street": "Đường Hà Bổng"})
    assert not row["ok"] and row["earned"] == 0


def test_number_alone_without_a_street_earns_nothing():
    assert not _street_row({"property_type": "house", "house_number": "Số 45"})["ok"]


def test_a_label_without_digits_is_not_a_number():
    assert not _street_row({"property_type": "house", "street": "Đường Hà Bổng",
                            "house_number": "Số"})["ok"]


def test_old_listings_with_the_number_inside_street_still_score():
    assert _street_row({"property_type": "house", "street": "45 Hà Bổng"})["ok"]


def test_a_street_made_only_of_digits_is_not_a_street_name():
    assert not _street_row({"property_type": "house", "street": "12345",
                            "house_number": "Số 45"})["ok"]


def test_apartment_scoring_is_not_affected_by_house_number():
    a = schema.quality_score({"property_type": "apartment", "street": "Đường Hà Bổng"})
    b = schema.quality_score({"property_type": "apartment", "street": "Đường Hà Bổng",
                              "house_number": "Số 45"})
    assert a == b


def test_total_score_rises_by_exactly_the_street_weight():
    base = {"property_type": "house", "street": "Đường Hà Bổng"}
    without, _ = schema.quality_score(base)
    with_number, _ = schema.quality_score(dict(base, house_number="Số 45"))
    assert round(with_number - without, 6) == 10
