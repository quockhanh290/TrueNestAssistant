"""SMALLFIX B acceptance: a line break ends a number in the renter reader; the
reader never raises on two numbers on separate lines (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Real path (rule R7): client_request.parse_client_request (no bot or web
caller on f01dfb2; the function is the reader's only entry).

Sources (rule R8), measured 23/10 on f01dfb2:
  client_request.py:143-149 _quantity strips spaces only; float("12\\n402")
    raises ValueError, and parse_client_request (:832-873) has no guard.
  client_request.py:203 amount = ...(?:\\s\\d{3})* and :238
    [.,\\s]\\d{3} let \\s match a line break, so "tầng 12\\n402" becomes one
    amount.
  RID corpus (read-only, 23/10): 10/85,925 pulse posts raise (shapes
    d\\nddd x5, dd\\nddd x5), 0/9,960 listings, 0/320 leads. In every one the
    line break separates two unrelated numbers (floor then room number, area
    then the next line, a link id then a phone), never one split amount.
  spec = _spec_smallfix.md section B.
"""
import pytest

from broker_clients import client_request as cr



def _price(text):
    r = cr.parse_client_request(text)
    return r.get("min_price"), r.get("max_price")


def test_quantity_does_not_raise_on_a_line_break():
    # must-stay partners (pass on main)
    assert cr._quantity("7.5") == 7.5
    assert cr._quantity("12.000.000") == 12_000_000
    try:
        got = cr._quantity("1\n2")
    except ValueError as exc:  # client_request.py:149 float("1\n2")
        got = exc
    assert not isinstance(got, Exception), repr(got)
    assert got != 12, got                                   # never joined


def test_floor_then_room_number_keeps_the_real_budget():
    # must-stay partners (pass on main): a same-line spaced amount still
    # reads, and a budget followed by a new line is untouched
    assert _price("Budget 5 500 000 vnd for a studio") == (None, 5_500_000)
    assert _price("Cần studio giá 6tr\n2 người ở") == (None, 6_000_000)
    try:
        got = _price("Cần studio Sơn Trà tầng 12\n402 giá 6tr")
    except ValueError as exc:  # client_request.py:149 via :238
        got = exc
    assert got == (None, 6_000_000), repr(got)


def test_numbers_split_by_a_line_break_are_never_one_amount():
    joined = {"Cần studio giá 5\n500.000 tháng": 5_500_000,
              "Budget 1\n234 vnd": 1_234,
              "gia 5\n000 000": 5_000_000}
    for text, glued in joined.items():
        try:
            got = _price(text)
        except ValueError as exc:  # client_request.py:149
            got = exc
        assert not isinstance(got, Exception), (text, repr(got))
        # must-stay-empty: the glued amount across the line break never appears
        assert glued not in got, (text, got)
