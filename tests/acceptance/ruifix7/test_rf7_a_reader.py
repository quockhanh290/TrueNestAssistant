"""RUIFIX7 A - the renter request reader (spec section A).

Meaning only (G10): which number becomes the budget, which date becomes the move-in day.
Renter path = renter_rules.read_request (bot and mini app both call it -> client_request.parse_client_request).
Broker path = db.client_rules.read_client_requirements (MATCHCODE 4d0a2e6).  One rule: both paths agree.
"""
import datetime as dt

import pytest

import rf7_harness  # noqa: F401  (sys.path)

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()


def renter(text):
    from renter import renter_rules
    return renter_rules.read_request(text, NOW)["parsed"]


def broker(text):
    from db import client_rules
    return client_rules.read_client_requirements(text)


# ---- A1: a deposit or a fee is not a budget ------------------------------------------------------------------------

DEPOSIT_ONLY = [
    "Need 2 bedrooms in Son Tra, cọc 1 triệu",
    "Cần 2PN Sơn Trà, đặt cọc 2tr",
    "2 bedrooms Son Tra, deposit 5m please",
    "Cần 1PN Hải Châu, tiền cọc 3 triệu",
]


@pytest.mark.parametrize("text", DEPOSIT_ONLY)
def test_a_deposit_alone_gives_no_budget(text):
    got = renter(text)
    assert got.get("max_price") is None and got.get("min_price") is None, (text, got)


DEPOSIT_AND_RENT = [
    ("2PN Sơn Trà ngân sách 8tr, cọc 16 triệu", 8_000_000),
    ("2 bedrooms Son Tra budget 8m, deposit 16m", 8_000_000),
    ("2PN Sơn Trà 9tr/tháng, phí dịch vụ 15tr", 9_000_000),
    ("Studio An Thượng 7tr, tiền cọc 7tr", 7_000_000),
    ("2PN Sơn Trà 12tr, đặt cọc 2tr", 12_000_000),
    ("2 bedrooms Son Tra 12m per month, deposit 1 month", 12_000_000),
]


@pytest.mark.parametrize("text,ceiling", DEPOSIT_AND_RENT)
def test_a_rent_stays_the_budget_when_a_deposit_or_fee_is_bigger_or_equal(text, ceiling):
    got = renter(text)
    assert got.get("max_price") == ceiling, (text, got)


@pytest.mark.parametrize("text", ["Cần 1PN Hải Châu, cọc 1 tháng", "Need 1 bedroom Hai Chau, deposit 2 months, budget 9m"])
def test_a_deposit_months_are_not_a_lease_length(text):
    assert renter(text).get("lease_months") is None, text


@pytest.mark.parametrize("text,ceiling", [
    ("Cần 2PN Sơn Trà, chi phí tối đa 10tr/tháng", 10_000_000),     # "chi phí" is the rent, not a fee
    ("2PN Sơn Trà giá 10tr, không cần cọc", 10_000_000),
])
def test_a_words_close_to_fee_still_read_the_rent(text, ceiling):
    assert renter(text).get("max_price") == ceiling, (text, renter(text))


@pytest.mark.parametrize("text", DEPOSIT_ONLY + [t for t, _ in DEPOSIT_AND_RENT])
def test_a_broker_paste_reads_the_same_budget_as_the_renter(text):
    r, b = renter(text), broker(text)
    assert (r.get("min_price"), r.get("max_price")) == (b.get("min_price"), b.get("max_price")), (text, r, b)


# ---- A2: "under 15m" ------------------------------------------------------------------------------------------------

UNDER = [
    "Need 2 bedrooms in Son Tra under 15m",
    "Chị Lan cần thuê 2PN Sơn Trà under 15m",
    "1 bedroom Hai Chau below 9m",
]


@pytest.mark.parametrize("text", UNDER)
def test_a_under_amount_m_is_a_ceiling_for_the_renter(text):
    got = renter(text)
    want = 9_000_000 if "9m" in text else 15_000_000
    assert got.get("max_price") == want and not got.get("min_price"), (text, got)


@pytest.mark.parametrize("text", UNDER)
def test_a_under_reads_the_same_on_both_paths(text):
    assert renter(text).get("max_price") == broker(text).get("max_price"), text


def test_a_under_a_distance_is_not_a_budget():
    got = renter("Need 2 bedrooms in Son Tra under 500m from the beach")
    assert got.get("max_price") is None, got


# ---- A3: ISO move-in date -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "2PN Sơn Trà dưới 15tr, dọn vào 2026-12-01",
    "2PN Sơn Trà dưới 15tr, dọn vào ngày 2026-12-01",
    "2 bedrooms Son Tra 12m, move in 2026-12-01",
    "2 bedrooms Son Tra 12m, move-in date: 2026-12-01",
])
def test_a_iso_move_in_is_read_for_the_renter(text):
    got = renter(text)
    assert got.get("move_in") == "2026-12-01" or got.get("move_in_date") == "2026-12-01", (text, got)


def test_a_iso_move_in_same_day_on_both_paths():
    text = "2 bedrooms Son Tra 12m, move in 2026-12-01"
    r = renter(text)
    assert (r.get("move_in") or r.get("move_in_date")) == broker(text).get("move_in_date") == "2026-12-01"


def test_a_impossible_iso_date_is_not_a_move_in():
    got = renter("2 bedrooms Son Tra 12m, move in 2026-02-30")
    assert not (got.get("move_in") or got.get("move_in_date")), got


def test_a_iso_move_in_reaches_the_matcher_row(tmp_path, monkeypatch):
    """The parsed day lands in the hidden client row the shared matcher reads (db/renter.py sync_virtual_client)."""
    from core import config
    import db
    from db import match, renter as rdb
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "rf7a.db"))
    db.init_db()
    text = "2 bedrooms Son Tra under 15m, move in 2026-12-01"
    rid = rdb.create_request(70001, "Lan", renter(text), text, language="en", now=NOW)
    crit = match.request_criteria({"client_id": rdb.VIRTUAL_CLIENT_PREFIX + rid})
    assert crit.get("move_in_date") == "2026-12-01" and crit.get("budget_max") == 15_000_000, crit
