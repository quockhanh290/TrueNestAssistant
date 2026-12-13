"""Tin «👥 Khách … — tóm tắt» đọc được khách từ get_client (cột phẳng), không rơi về «nhu cầu phù hợp»."""
from db.listing_match_notice import _client_summary


def test_flat_client_columns():
    c = {"district": "Sơn Trà", "bedrooms": 2.0, "budget_max": 22000000}
    assert _client_summary(c) == "Sơn Trà, 2PN, tối đa 22.000.000đ"


def test_nested_requirements_still_work():
    c = {"requirements": {"district": "Hải Châu", "bedrooms": 1, "max_price": 9000000}}
    assert _client_summary(c) == "Hải Châu, 1PN, tối đa 9.000.000đ"


def test_empty_falls_back():
    assert _client_summary({}) == "nhu cầu phù hợp"
