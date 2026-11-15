"""REQSPECS-CLEAN acceptance: 'ask the landlord' pet phrases read ask, not allowed.

Written by the gate (round 0). Codex must not edit this file (R21).
Synthetic phrases only.

Owner answer Q2 (23/10): these phrases read ask. Precedents in the code:
- parser.py:308 reads "hỏi chủ nhà về thú cưng" as ask (pinned by
  tests/test_required_listing_specs.py:511);
- feat_intake.py:1975-1984 maps the typed answers "thương lượng" and
  "hỏi chủ nhà" to ask.
"""
import pytest

from intake import parser

PAIRS = [
    ("thú cưng hỏi chủ nhà", "ask", "hỏi chủ nhà", None),
    ("thú cưng thương lượng", "ask", "giá thương lượng", None),
    ("pets negotiable", "ask", "price negotiable", None),
]


@pytest.mark.parametrize("read, expected, guard, guard_expected", PAIRS, ids=[p[0] for p in PAIRS])
def test_rc_ask_phrase_reads_ask(read, expected, guard, guard_expected):
    # parser.py:308-309 is the ask branch; on 4c61fa0 these fall through to
    # the bare pet-word fallback at parser.py:316-319 and read allowed.
    assert parser.parse_pet(read)[0] == expected  # PINNED: red on 4c61fa0
    assert parser.parse_pet(guard)[0] == guard_expected
