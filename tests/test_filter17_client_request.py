"""FILTER17 synthetic regressions; every sentence here is authored, not corpus text.

``F17_IMPL`` (a path to a client_request.py copy) lets the same tests run against an
older copy for the red-before proof; without it the real module is used.
"""
import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load():
    path = os.environ.get("F17_IMPL")
    if not path:
        from broker_clients import client_request
        return client_request
    module = types.ModuleType("client_request_under_test")
    module.__file__ = str(ROOT / "broker_clients/client_request.py")  # data files sit next to the real module
    exec(compile(Path(path).read_text(encoding="utf-8"), path, "exec"), module.__dict__)
    return module


cr = _load()
parse = cr.parse_client_request


def names(got, key="areas"):
    return {a["name"] for a in got.get(key, [])}


# 1. Price period written in English with a bracketed conversion ------------------

@pytest.mark.parametrize("text", [
    "Looking for a 1br. Budget 15,000,000 VND (about $580) for one month",
    "Need a studio, budget 15 million VND ($580) for 1 month",
    "Cần studio, ngân sách 8 triệu cho một tháng",
])
def test_filter17_budget_for_one_month_is_not_a_lease(text):
    assert "lease_months" not in parse(text)


def test_filter17_for_one_month_without_a_budget_is_a_lease():
    assert parse("Need an apartment for one month")["lease_months"] == 1


# 2. "trong N thang" is a lease by default ----------------------------------------

@pytest.mark.parametrize("text, months", [
    ("Cần studio gần biển, trong 6 tháng. Giá 7 triệu.", 6),
    ("Cần studio, trong 1-2 tháng", 1),
    ("Cần studio, trong 3 tháng, có thể gia hạn", 3),
    ("Ngân sách 7 triệu/tháng, cần thuê trong 6 tháng", 6),
    ("Chuyển vào đầu tháng 11, ở trong 6 tháng", 6),
    ("Cần căn hộ trong vòng 6 tháng", 6),
])
def test_filter17_trong_is_the_duration_by_default(text, months):
    assert parse(text)["lease_months"] == months


@pytest.mark.parametrize("text", [
    "Cần chuyển vào trong 1 tháng",
    "Cần căn hộ, trong 2 tháng đầu trả trước",
    "Ngân sách 8 triệu trong 3 tháng đầu",
    "Trong 3 ngày tới cần nhà",
    "Tìm studio, trong 2 tháng nữa chuyển vào",
])
def test_filter17_trong_deadline_payment_price_stay_excluded(text):
    assert "lease_months" not in parse(text)


# 3. Two options with a comma or a hedge word ----------------------------------------

@pytest.mark.parametrize("text, months", [
    ("Cần thuê căn hộ 1 năm, hoặc 6 tháng cũng được", 6),
    ("Cần thuê căn hộ 1 năm (hoặc ít nhất 6 tháng)", 6),
    ("Need an apartment 1 year, or at least 6 months", 6),
    ("Cần thuê căn hộ 1 tháng rồi gia hạn 2-3", 1),
])
def test_filter17_alternative_with_comma_or_hedge_word(text, months):
    assert parse(text)["lease_months"] == months