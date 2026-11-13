"""FILTER18 synthetic regressions; every sentence here is authored, not corpus text.

``F18_IMPL`` (a path to a client_request.py copy) lets the same tests run against an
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
    path = os.environ.get("F18_IMPL")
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


# Price period only when "for" follows the amount (brackets allowed) -------------

@pytest.mark.parametrize("text", [
    "Budget 15,000,000 VND (about $580) for one month",
    "Looking for a studio, budget ($200) (negotiable) for one month",
    "Cần studio, ngân sách 8 triệu cho một tháng",
])
def test_filter18_amount_then_for_one_month_is_a_price(text):
    assert "lease_months" not in parse(text)


@pytest.mark.parametrize("text, months", [
    ("Budget 7 million VND, looking for a studio near the beach for one month.", 1),
    ("My budget is 7 million and I need it for 1 month only.", 1),
    ("Looking for a studio (budget 5-6 million, no agency fee) for one month starting 1 Nov.", 1),
    ("Budget 7 million in total for one month, can extend later.", 1),
    ("Budget: 6 million VND per month. Need a studio for one month.", 1),
    ("Budget 6 million for one month, I plan to stay 3 months", 3),
    ("Need a studio. Budget 6-8mil (for all, deposit + month rent) for one month (with extension option)", 1),
    ("Need an apartment for one month", 1),
    ("Need a studio. Move-in date: October 14, for one month, with the possibility of extending the stay.", 1),
])
def test_filter18_a_real_one_month_request_stays_a_lease(text, months):
    assert parse(text)["lease_months"] == months