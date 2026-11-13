"""Round 3 lease-reader regressions."""

from intake import parser


def test_bare_cho_thue_years_are_lease_length():
    # parser.py:420 reads a bare ``thue N nam`` as a lease duration unless
    # the phrase is explicitly ``da cho thue N nam``.
    assert parser.parse_deposit_lease("cho thuê 2 năm").get("min_lease_months", (None,))[0] == 24


def test_past_rental_years_stay_empty():
    # parser.py:420 excludes the past-rental marker ``da cho thue``.
    assert "min_lease_months" not in parser.parse_deposit_lease("đã cho thuê 3 năm")
