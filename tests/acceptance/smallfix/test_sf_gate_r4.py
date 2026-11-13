"""SMALLFIX gate round 4 (Opus gate): pins the value behind the round 3 fix,
so the "[ \\t] instead of \\s" change in the three range patterns of
client_request._budgets is not hidden by the None guards (mutation N1, the
patterns back to \\s, survived every other test). Written by the gate
(R21): do not edit. Passes on the lane; main ceefb48 and 2ad27e8 raise
ValueError on this text.

Source (R8): _spec_smallfix.md section 2 (B): a line break always ends a
number, so "$700" + line break + "000" is 700 dollars followed by an
unrelated "000", and the range $500 - $700 stays.
"""
from broker_clients import client_request as cr


def test_a_line_break_ends_the_upper_dollar_amount_and_keeps_the_range():
    r = cr.parse_client_request("budget $500 - $700\n000")
    assert (r.get("min_price"), r.get("max_price")) == (500 * cr.USD_TO_VND, 700 * cr.USD_TO_VND), r
