"""L6FIX2 (Khanh 30/11, popup): two stored rows whose prices differ by more than 5% are two homes in the
SMALLFIX2 same-home count (10% chained 10/11/12/13tr into one home; 5% chosen); a missing price keeps the
old behaviour.

Run: python -m pytest tests/test_l6fix2_price_gap.py -q --timeout=120
"""
import pytest

from db import listings


@pytest.mark.parametrize("a,b,differ", [
    (10_000_000, 10_500_000, False),     # exactly 5% of the lower price: still one home
    (10_500_000, 10_000_000, False),     # order does not matter
    (10_000_000, 10_500_001, True),      # just over 5%: two homes
    (10_000_000, 11_000_000, True),      # the 1tr step of the kho_rule a73 control: two homes
    (10_000_000, 10_200_000, False),
    (None, 30_000_000, False),           # missing price says nothing
    (0, 30_000_000, False),
    ("abc", 30_000_000, False),          # unreadable price says nothing
])
def test_price_gap_boundary(a, b, differ):
    # db/listings.py SAME_HOME_PRICE_GAP = 0.05, _same_home_prices_differ
    assert listings.SAME_HOME_PRICE_GAP == 0.05
    assert listings._same_home_prices_differ({"price_vnd": a}, {"price_vnd": b}) is differ
