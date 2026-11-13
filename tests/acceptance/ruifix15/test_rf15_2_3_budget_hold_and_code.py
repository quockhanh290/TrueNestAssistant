"""RUIFIX15 items 2 and 3 - the shared budget reader (client_request._budgets, used by renter and broker).
Item 2: "giữ chỗ" (holding money) + an amount is a deposit-like payment, never the budget; a rent written in the
same sentence is still the budget. Today (main 32860d4) client_request._DEPOSIT_OR_FEE_BEFORE (client_request.py:220)
knows coc / deposit / phi but not "giu cho", so "giữ chỗ 5.000.000" and "tiền giữ chỗ 5tr" become a 5tr budget, and
"giá 4tr, giữ chỗ 5tr" gives 5tr (the higher amount wins).
Item 3: a listing code written like a number ("mã căn 1.234.567", "căn số 1.234.567", "code 1,234,567") is not money.
Today the bare x.xxx.xxx rule of RUIFIX12 B6 (client_request._full_digit_cue, client_request.py:167) reads it as a
1,23tr budget.
Defaults (Opus, _spec_ruifix15.md sections 3-4). Guards: RUIFIX12 B6 full-digit budgets, RUIFIX7/7B deposits,
RUIFIX14 budget-step numbers stay as they are (their own files run beside this one).
Meaning only (G10): max_price in VND through each side's public reader."""
import datetime as dt

import pytest

NOW = dt.datetime(2026, 11, 11, 10, 0)


def renter_budget(text):
    from renter import renter_rules
    return (renter_rules.read_request(text, NOW).get("parsed") or {}).get("max_price")


def broker_query_budget(text):
    from intake import parser
    return parser.parse_query(text, read_budget=True).get("max_price")


def broker_client_budget(text):
    from db import client_rules
    return client_rules.read_client_requirements(text).get("max_price")


SIDES = {"renter": ("Cần thuê căn 2 phòng ngủ Sơn Trà, {}", renter_budget),
         "broker_query": ("Khách cần 2PN Sơn Trà, {}", broker_query_budget),
         "broker_client": ("Khách cần 2PN Sơn Trà, {}", broker_client_budget)}


def _read(side, tail):
    template, read = SIDES[side]
    text = template.format(tail)
    return text, read(text)


# ---- item 2: giữ chỗ (red on 32860d4) -------------------------------------------------------------------------------

@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["giữ chỗ 5.000.000", "tiền giữ chỗ 5tr", "đặt giữ chỗ 5.000.000đ",
                                  "giu cho 5tr", "tiền giữ chỗ: 5 triệu"])
def test_2_holding_money_is_not_the_budget(side, tail):
    text, got = _read(side, tail)
    assert got is None, (side, text, got)


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["giá 4tr, giữ chỗ 5tr", "ngân sách 4.000.000, tiền giữ chỗ 5.000.000"])
def test_2_rent_beside_holding_money_is_the_budget(side, tail):
    text, got = _read(side, tail)
    assert got == 4_000_000, (side, text, got)


# ---- item 2 guards (green on 32860d4) -------------------------------------------------------------------------------

@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail,want", [
    ("giữ chỗ 5tr, giá 12tr", 12_000_000),
    ("ngân sách 12tr, không cần giữ chỗ", 12_000_000),
    ("ngân sách 12.000.000, giữ chỗ trước", 12_000_000),
    ("giữ cho mình căn tầng cao, ngân sách 12tr", 12_000_000),
    ("phí giữ chỗ 5tr", None),
    ("cọc 12.000.000", None),
])
def test_2_guard_unchanged(side, tail, want):
    text, got = _read(side, tail)
    assert got == want, (side, text, got)


# ---- item 3: a listing code is not money (red on 32860d4) -----------------------------------------------------------

@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["mã căn 1.234.567", "căn số 1.234.567", "code 1,234,567", "mã số 2.345.678"])
def test_3_listing_code_is_not_the_budget(side, tail):
    text, got = _read(side, tail)
    assert got is None, (side, text, got)


@pytest.mark.parametrize("side", list(SIDES))
def test_3_code_beside_a_budget_keeps_only_the_budget(side):
    text, got = _read(side, "ngân sách 12tr, mã căn 13.456.789")
    assert got == 12_000_000, (side, text, got)


# ---- item 3 guards (green on 32860d4) -------------------------------------------------------------------------------

@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail,want", [
    ("12.000.000", 12_000_000),                      # RUIFIX12 B6 (c): a bare x.xxx.xxx is still rent
    ("ngân sách 12.000.000", 12_000_000),
    ("12,000,000 VND", 12_000_000),
    ("mã căn A12, ngân sách 12.000.000", 12_000_000),
    ("căn số 5, giá 12.000.000", 12_000_000),
    ("mã căn 1234567", None),                        # 7 bare digits without money words: not money today either
])
def test_3_guard_unchanged(side, tail, want):
    text, got = _read(side, tail)
    assert got == want, (side, text, got)
