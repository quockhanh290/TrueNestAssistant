"""B7b — a move-in given as a day ("vào ở 20/11", "vào 20/11", "từ ngày 20/11", "dọn vào 1/12", "move in 20 Nov")
is read as that date, and the bot's confirm card shows it (not "—").

Spec: .coord/clientbot/salefix-spec.md B7 + coordinator addendum 06/11 (run5 report, defect B). Measured on main with
the rule parser: "vào ở 20/11", "từ ngày 20/11", "dọn vào 1/12" are read (green guards); "vào 20/11" and
"move in 20 Nov" are not (red). With the AI reader answering move_in null every phrase loses the date (red; same
cause as B7). The card (renter_text "summary", slot {move_in}) must contain 20/11 or the ISO 2026-11-20.
Clock of the tests: Tuesday 3/11/2026.
"""
import re

import pytest

from salefix_harness import *  # noqa: F401,F403
from salefix_harness import env, prod
from cb_harness import T0, data_with  # noqa: F401

CASES = [("Tìm studio Hải Châu dưới 8 triệu, vào ở 20/11", "2026-11-20", r"20/11|2026-11-20"),
         ("Tìm studio Hải Châu dưới 8 triệu, vào 20/11", "2026-11-20", r"20/11|2026-11-20"),
         ("Tìm studio Hải Châu dưới 8 triệu, từ ngày 20/11", "2026-11-20", r"20/11|2026-11-20"),
         ("Tìm studio Hải Châu dưới 8 triệu, dọn vào 1/12", "2026-12-01", r"1/12|01/12|2026-12-01"),
         ("Looking for a studio in Hai Chau under 8 million, move in 20 Nov", "2026-11-20", r"20/11|2026-11-20")]
AI_NO_DATE = {"max_price_vnd": 8000000, "bedrooms": [0], "districts": ["Hải Châu"], "move_in": None}
IDS = [c[0][-18:] for c in CASES]


@pytest.mark.parametrize("text,want,_card", CASES, ids=IDS)
def test_rule_parser_reads_the_day(text, want, _card):
    got = prod("renter.renter_rules").read_request(text, T0)["parsed"].get("move_in")
    assert got == want, f"{text!r}: {got!r} != {want!r}"


@pytest.mark.parametrize("text,want,_card", CASES, ids=IDS)
def test_ai_reader_that_leaves_the_date_empty_still_gets_it(env, text, want, _card):
    env.ai(dict(AI_NO_DATE))
    got = prod("ai.demand_ai").read_demand(text, T0)
    assert got.get("move_in") == want, f"AI path lost the date: {got}"


@pytest.mark.parametrize("text,want,card", CASES, ids=IDS)
def test_the_confirm_card_shows_the_date(env, text, want, card):
    uid = 88007100 + CASES.index((text, want, card))
    out = env.say(uid, text, code="vi" if text.startswith("Tìm") else "en")
    body = "\n".join(e["text"] or "" for e in out)
    assert re.search(card, body), f"the card does not show the move-in date: {body!r}"
