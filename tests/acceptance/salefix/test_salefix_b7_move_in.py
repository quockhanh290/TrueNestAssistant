"""B7 — "dọn vào giữa tháng 11" is read as move-in 15/11 (early month = 1st, mid = 15th, end = last day).

Spec: .coord/clientbot/salefix-spec.md B7. Cause measured on main: the rule parser (client_request) already reads
the Vietnamese phrases below (green guards), but when the AI reader answers with budget/rooms/area and move_in
null, demand_ai.read_demand (demand_ai.py, the `if parsed: return parsed` branch) returns that without asking the
rule parser, so the summary shows "—" for the date. The fix: a move_in the AI left empty is filled by the rule
parser (the same function the no-AI path uses). Clock of the tests: Tuesday 3/11/2026.
"""
import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import env, prod
from cb_harness import T0

# Khanh quyết 03/12 (RENTERINTAKE A mục 2): the current month never reads as a day already past; on 3/11
# "đầu tháng 11" is today (was 01/11). See tests/test_ruleread_fix_03_12.py. Other months keep the 1st/15th/last.
CASES = [("dọn vào đầu tháng 11", "2026-11-03"),
         ("dọn vào giữa tháng 11", "2026-11-15"),
         ("dọn vào cuối tháng 11", "2026-11-30"),
         ("dọn vào giữa tháng 12", "2026-12-15"),
         ("dọn vào cuối tháng 2", "2027-02-28")]
BASE = "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu, "
AI_NO_DATE = {"max_price_vnd": 15000000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None}


@pytest.mark.parametrize("phrase,want", CASES)
def test_rule_parser_reads_the_phrase(phrase, want):
    got = prod("renter.renter_rules").read_request(BASE + phrase, T0)["parsed"].get("move_in")
    assert got == want, f"{phrase!r}: {got!r} != {want!r}"


@pytest.mark.parametrize("phrase,want", CASES)
def test_ai_reader_that_leaves_the_date_empty_still_gets_it(env, phrase, want):
    env.ai(dict(AI_NO_DATE))
    got = prod("ai.demand_ai").read_demand(BASE + phrase, T0)
    assert got.get("move_in") == want, f"AI path lost the date for {phrase!r}: {got}"


def test_the_bot_draft_keeps_the_date_through_the_ai_path(env):
    env.ai(dict(AI_NO_DATE))
    uid = 88007001
    env.say(uid, BASE + "dọn vào giữa tháng 11")
    draft = env.draft(uid)
    assert draft, "no draft was saved"
    assert draft["parsed"].get("move_in") == "2026-11-15", draft["parsed"]


def test_a_date_the_ai_did_give_is_kept(env):
    env.ai(dict(AI_NO_DATE, move_in="2026-11-20"))
    got = prod("ai.demand_ai").read_demand(BASE + "dọn vào giữa tháng 11", T0)
    assert got.get("move_in") == "2026-11-20", "the AI's own date must win over the rule parser"
