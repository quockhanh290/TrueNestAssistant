"""SMALLFIX gate round 3 (Opus gate, rules G1 and G2): deciding test for the
spec B gap the round 3 gate reproduced on main ceefb48 plus the lane. Strict
xfail until Codex fixes product code.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail this test. Make it pass by changing product code only.

Source (rule R8): _spec_smallfix.md section 2 (B): "a line break always ends a
number (only a space or tab may join thousand groups on one line)" and the
renter reader never raises on such text. Measured 24/10: the three range
patterns at the top of client_request._budgets (dollar sign range, usd word
range, range followed by vnd/usd) still join thousand groups with \\s, so
"budget $500 - $700" + line break + "000" raises (main ValueError, lane
TypeError when record() gets None from scaled()).
"""
import pytest

from broker_clients import client_request as cr


RATE = cr.USD_TO_VND


def _read(text):
    try:
        return cr.parse_client_request(text)
    except Exception as exc:  # a crash is a failure of the criterion, not an error
        return exc


def test_range_with_a_line_break_inside_a_number_never_raises():
    # must-stay partners (pass on main and lane)
    for text in ("budget $500 - $700", "budget usd 500 - usd 700", "budget 500 - 700 usd"):
        r = _read(text)
        assert not isinstance(r, Exception), (text, repr(r))
        assert (r.get("min_price"), r.get("max_price")) == (500 * RATE, 700 * RATE), (text, r)
    for text in ("budget $1\n000-$2000", "budget $500 - $700\n000",
                 "budget usd 500\n000 - usd 700", "budget 500\n000 - 700 usd"):
        r = _read(text)
        assert not isinstance(r, Exception), (text, repr(r))
        # no amount is built across the line break ("700\n000" is not 700,000 dollars)
        assert r.get("max_price") is None or r["max_price"] <= 2000 * RATE, (text, r)
