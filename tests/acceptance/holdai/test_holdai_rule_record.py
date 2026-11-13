"""HOLDAI round 0 (Opus, 12/11/2026): record of the RULE path for the coordinator's sentence
"Khách muốn giữ chỗ: 10.000.000 tháng" on all three readers (renter, broker query, broker client), all sharing
client_request._budgets. Expected green on 4fd471b (RUIFIX15 2 already covers "giữ chỗ:" with a colon,
client_request.py:225-227). Guard file: it must stay green after HOLDAI.
"""
import datetime as dt

import pytest

NOW = dt.datetime(2026, 11, 12, 10, 0)


def renter_budget(text):
    from renter import renter_rules
    return (renter_rules.read_request(text, NOW).get("parsed") or {}).get("max_price")


def broker_query_budget(text):
    from intake import parser
    return parser.parse_query(text, read_budget=True).get("max_price")


def broker_client_budget(text):
    from db import client_rules
    return client_rules.read_client_requirements(text).get("max_price")


READERS = {"renter": renter_budget, "broker_query": broker_query_budget, "broker_client": broker_client_budget}


@pytest.mark.parametrize("side", list(READERS))
@pytest.mark.parametrize("text,want", [
    ("Khách muốn giữ chỗ: 10.000.000 tháng", None),
    ("Khách muốn giữ chỗ: 10.000.000/tháng", None),
    ("Khách muốn giữ chỗ: 10.000.000 tháng, ngân sách 12tr", 12_000_000),
    ("Khách ngân sách 12.000.000 tháng, muốn giữ chỗ: 10.000.000", 12_000_000),
])
def test_rule_path_holding_with_month_word(side, text, want):
    got = READERS[side](text)
    assert got == want, (side, text, got)
