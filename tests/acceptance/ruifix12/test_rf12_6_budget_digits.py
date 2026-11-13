"""RUIFIX12 item 4 (backlog B6) - a budget written in full digits is read as the budget, on both sides.
Measured on main eb8c9ee (spec _spec_ruifix12.md section 4): "ngân sách 12.000.000", "12,000,000", "12.000.000đ",
"12.000.000 đồng" and a bare "12.000.000" at the end of a request give NO budget (renter and broker), because the
full-digit loop of client_request._budgets only counts an amount when client_request._money_context finds a word
from a fixed list (gia, vnd, thang, budget...) near it; "ngan sach", "duoi", a trailing đ/đồng are not in it.
Default (Opus): one fix in the shared reader (client_request), so renter (renter_rules.read_request) and broker
(parser.parse_query(read_budget=True)) change together.
Guards: a 10-digit phone, a deposit ("cọc 12.000.000") and an area ("120m2") never become the budget.
Meaning only (G10): the max budget in VND, read through each side's public reader."""
import datetime as dt

import pytest

M12 = 12_000_000
NOW = dt.datetime(2026, 11, 11, 10, 0)
FORMS = ["12.000.000", "12,000,000", "12.000.000đ", "12.000.000 VND", "12tr", "12 triệu", "12.000.000 đồng"]


def renter_budget(text):
    from renter import renter_rules
    return (renter_rules.read_request(text, NOW).get("parsed") or {}).get("max_price")


def broker_budget(text):
    from intake import parser
    return parser.parse_query(text, read_budget=True).get("max_price")


SIDES = {"renter": ("Cần thuê căn 2 phòng ngủ Sơn Trà, {}", renter_budget),
         "broker": ("Khách cần 2PN Sơn Trà, {}", broker_budget)}


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("form", FORMS)
@pytest.mark.parametrize("cue", ["ngân sách ", "dưới ", ""])
def test_6_full_digit_budget_is_read(side, form, cue):
    template, read = SIDES[side]
    text = template.format(cue + form)
    assert read(text) == M12, (side, text, read(text))


# ---- guards ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["sđt 0905123456", "liên hệ 0905 123 456", "cọc 12.000.000", "đặt cọc 12.000.000đ",
                                  "tiền cọc 12,000,000 VND", "diện tích 120m2", "120m2"])
def test_6_guard_not_a_budget(side, tail):
    template, read = SIDES[side]
    text = template.format(tail)
    assert read(text) is None, (side, text, read(text))


@pytest.mark.parametrize("side", list(SIDES))
@pytest.mark.parametrize("tail", ["ngân sách 12.000.000đ, cọc 24.000.000đ", "120m2, ngân sách 12.000.000đ",
                                  "sđt 0905123456, ngân sách 12.000.000", "12tr, cọc 24.000.000",
                                  "ngân sách 12.000.000đ, cọc 2 tháng"])
def test_6_guard_budget_beside_phone_deposit_area(side, tail):
    template, read = SIDES[side]
    text = template.format(tail)
    assert read(text) == M12, (side, text, read(text))


@pytest.mark.parametrize("side", list(SIDES))
def test_6_guard_out_of_range_full_digits_are_not_a_monthly_budget(side):
    """A sale price stays out (above the monthly ceiling client_request.MAX_MONTHLY_BUDGET)."""
    template, read = SIDES[side]
    text = template.format("ngân sách 2.500.000.000")
    assert read(text) is None, (side, text, read(text))
