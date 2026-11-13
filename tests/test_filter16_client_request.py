"""FILTER16 synthetic regressions; every sentence here is authored, not corpus text.

``F16_IMPL`` (a path to a client_request.py copy) lets the same tests run against an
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
    path = os.environ.get("F16_IMPL")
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


# 1. "trong" is not always a lease --------------------------------------------

@pytest.mark.parametrize("text", [
    "Cần chuyển vào trong 1 tháng",
    "Cần thuê căn hộ, cần chuyển vào trong 1 tháng",
    "Cần căn hộ, trong 2 tháng đầu trả trước",
    "Ngân sách 8 triệu trong 3 tháng đầu",
])
def test_filter16_trong_deadline_payment_and_price_are_not_a_lease(text):
    assert "lease_months" not in parse(text)


@pytest.mark.parametrize("text, months", [
    ("Tìm studio trong 3 tháng", 3),
    ("Cần thuê trong 3 tháng (có thể gia hạn 1 năm)", 3),
    ("Cần thuê trong vòng 6 tháng", 6),
    ("Tìm căn hộ trong vòng 6 tháng", 6),
])
def test_filter16_trong_with_a_renting_verb_is_a_lease(text, months):
    assert parse(text)["lease_months"] == months


# 2. A price for a period is not a lease ----------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê căn hộ, ngân sách 5 triệu cho 1 tháng",
    "Cần thuê căn hộ, ngân sách 5 triệu cho một tháng",
    "Need an apartment, budget 5 million per month",
    "Need an apartment, 5tr/1 tháng",
])
def test_filter16_money_per_period_is_not_a_lease(text):
    assert "lease_months" not in parse(text)


# 3. Two options -> the shorter one (owner decision 20/10/2026) ------------------

@pytest.mark.parametrize("text, months", [
    ("Cần thuê căn hộ 1 năm (hoặc 6 tháng)", 6),
    ("Cần thuê căn hộ 6 hoặc 12 tháng", 6),
    ("Need an apartment for 12 months or 6 months", 6),
    ("Need an apartment for 6 or 12 months", 6),
    ("Cần thuê căn hộ 1 tháng rồi gia hạn 2-3", 1),
    ("Need an apartment, 1 month first, then extend 2 to 3 months", 1),
    ("Cần thuê căn hộ 3 tháng, gia hạn 6-12 tháng", 3),
])
def test_filter16_shorter_of_two_options_and_initial_term(text, months):
    assert parse(text)["lease_months"] == months