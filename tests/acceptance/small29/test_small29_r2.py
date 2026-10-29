"""SMALL29 round 2 (coordinator review): a number of months is a lease only when the
text says it is the lease/stay length. Deposit, prepayment and "available in N months"
are not the lease (measured on round 1: all three were read as lease_months)."""
import pytest

from db import client_rules


@pytest.fixture(autouse=True)
def no_ai(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")


@pytest.mark.parametrize("text", [
    "Looking for 1BR An Thuong, budget 10 million, deposit 2 months",
    "Need 2BR Son Tra, 12 million, pay 3 months upfront",
    "1BR, budget 9 million, available in 2 months",
    "Studio max 8 million, 1 month deposit, 2 months in advance",
])
def test_months_that_are_not_the_lease(text):
    assert client_rules.read_client_requirements(text).get("lease_months") is None


@pytest.mark.parametrize("text, months", [
    ("Looking for 1BR, budget 10 million, lease 1 year, deposit 1 month", 12),
    ("2BR Son Tra 15 million, deposit 2 months, 6 month lease", 6),
    ("Studio near beach, staying for 3 months, max 8 million", 3),
    ("1BR An Thuong 10 million, rent for 6 months, pay 2 months upfront", 6),
])
def test_lease_next_to_a_deposit(text, months):
    assert client_rules.read_client_requirements(text).get("lease_months") == months
