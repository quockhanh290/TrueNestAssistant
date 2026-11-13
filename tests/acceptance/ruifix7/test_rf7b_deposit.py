"""RUIFIX7B (Opus, 11/11/2026) - deposit phrases the shared budget reader still gets wrong.  R21: the coder must not edit this file.

Both paths read the budget through the shared reader: renter (renter_rules.read_request) and broker
(client_rules.read_client_requirements).  Meaning only (G10).
"""
import datetime as dt

import pytest

import rf7_harness  # noqa: F401  (sys.path)

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()


def renter(text):
    from renter import renter_rules
    return renter_rules.read_request(text, NOW)["parsed"].get("max_price")


def broker(text):
    from db import client_rules
    return client_rules.read_client_requirements(text).get("max_price")


# A negation a word or two before "cọc" still means "no deposit": the amount after it is the rent.
KEEPS = [
    ("Cần 2PN ko yêu cầu cọc 10tr", 10_000_000),
    ("Cần 2PN không cần phải cọc 10tr", 10_000_000),
    ("Cần 2PN không phải đặt cọc 10tr", 10_000_000),
    ("Cần 2PN khỏi cọc 10tr", 10_000_000),
    ("2 bedrooms, no deposit needed, 12m per month", 12_000_000),     # guard
    ("Cần 2PN không cần cọc trước 10tr", 10_000_000),                  # guard
    ("Cần 2PN Sơn Trà, giá 10tr, không cọc", 10_000_000),              # guard: "không cọc" after the rent
]

# An amount inside any bracket right after "cọc" is the deposit, never the budget.
DEPOSITS = [
    "Cần 2PN Sơn Trà, đặt cọc [2tr]",
    "Cần 2PN Sơn Trà, cọc {2tr}",
    "Cần 2PN Sơn Trà, cọc【2tr】",
    "Cần 2PN Sơn Trà, cọc (2tr)",                                       # guard
    "Cần 2PN Sơn Trà, không ở tầng trệt, cọc 2tr",                      # guard: the negation is another clause
    # gate RUIFIX7B: a negated OTHER want just before "cọc" is not "no deposit" (only fixed filler words may sit between)
    "Cần 2PN Sơn Trà không ồn ào cọc 2tr",
    "Cần 2PN không thú cưng cọc 2tr",
    "Cần 2PN không nuôi chó đặt cọc 2tr",
    "Cần 2PN ko hút thuốc cọc 2tr",
    "Cần 2PN không gác lửng đặt cọc 2tr",
    "Cần 2PN không cần nội thất cọc 2tr",                               # "cần" is filler, "nội thất" is not
    "Cần 2PN no pets deposit 5m",
]


@pytest.mark.parametrize("text,rent", KEEPS)
@pytest.mark.parametrize("path", ["renter", "broker"])
def test_rf7b_negated_deposit_keeps_the_budget(path, text, rent):
    got = (renter if path == "renter" else broker)(text)
    assert got == rent, (path, text, got)


@pytest.mark.parametrize("text", DEPOSITS)
@pytest.mark.parametrize("path", ["renter", "broker"])
def test_rf7b_deposit_amount_is_never_the_budget(path, text):
    got = (renter if path == "renter" else broker)(text)
    assert got is None, (path, text, got)
