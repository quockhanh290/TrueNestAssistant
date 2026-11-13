"""SMALLFIX1 price decisions from three RID posts (owner PRICEFIX 02/11)."""

import pytest

from intake import parser


def _mutation_remove_uncertainty_signals():
    real = parser._norm
    parser._norm = lambda text: real(text).replace("x", "0").replace(
        "not in this building", "in this building")


def _mutation_zero_decimal_number():
    parser._parse_number = lambda _text: 0.0


MUTATIONS = {
    "price_remove_uncertainty_signals": (
        _mutation_remove_uncertainty_signals, ["parser._norm"]),
    "price_zero_decimal_number": (_mutation_zero_decimal_number, ["parser._parse_number"]),
}


def price(text):
    return parser.parse_listing(text)["fields"].get("price_vnd")


@pytest.mark.parametrize("text", [
    # RID 28583779024608967: the leading VND digit is masked; USD is only approximate.
    "4BR Mini Villa For Rent\nPrice: 5x,000,000 VND / month (~$2,000 - $2,300 USD)",
    # RID 28774242985562569: 💶20 has no safely convertible unit; following prices are other homes.
    ("2 bedroom apartment near Han river 💶20 ❌List of available apartments in Da Nang "
     "(not in this building) Studio < 10M, 1 bedroom 8-15M, 15-20M, 2 bedroom 10M-20M"),
])
def test_uncertain_price_stays_empty(text):
    assert price(text) is None


def test_monthly_decimal_m_price_is_certain():
    # RID 28666237363029799: the listing headline itself gives 12.5M.
    text = "STUDIO – BÀ HUYỆN THANH QUAN | 12.5M | MY AN AREA"
    assert price(text) == 12_500_000
