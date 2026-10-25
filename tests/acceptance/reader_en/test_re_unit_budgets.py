"""READER-EN acceptance, part A: a client budget written in English words or
with a bare unit ("12 mil", "around 15 million VND", "budget 10m", "15tr",
"between 10 and 12 million", "from 8 million") is read on the bot paste, the
same way on every paste (gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Why (measured 23/10 on 0f503be, read only, counts in _spec_reader_en.md
section 1): on the 988 RentInDanang tenant leads (979 after the 9 roommate
posts), 474 carry a money word and 338 of them get no budget from the shared
broker reader. parser.py:792-804 parse_query reads only "dưới N tr", "trên/từ
N tr" and "A-B tr/triệu/mil"; a bare "15tr", any English bound word and any
"million" without a dash are lost. The renter reader client_request.py:200-265
_budgets already reads these shapes (spec section 2).

These tests do not depend on owner question Q1 (USD); USD is in
test_re_usd.py. Q2 (a bare amount is a maximum) and Q3 (English "from X" is a
floor) carry the coordinator defaults named in the spec; the two tests that
encode them are named ..._bare_amount_... and ..._floor_word_....

Rule R17: every must-read text is paired in the same test with a
must-stay-empty text whose number is not money.
Real path (rule R7): the bot paste flow, see re_harness.py.
"""
import pytest

from re_harness import TR, Harness, row_budget, same


BASE = "Khách {name} {phone}: looking for 2PN in Sơn Trà, {tail}"

# (id, must-read tail, expected (min, max)), must-stay-empty tail
PAIRS = [
    (("mil", "budget 12 mil", (None, 12 * TR)), "for 2 people"),
    (("around_million_vnd", "around 15 million VND", (None, 15 * TR)), "stay 3 months"),
    (("budget_m", "budget 10m", (None, 10 * TR)), "50m2 is enough"),
    (("full_number_vnd", "budget 12,000,000 vnd/month", (None, 12 * TR)), "10 min to the beach"),
    (("up_to", "up to 9 million", (None, 9 * TR)), "50m from the beach"),
    (("less_than", "less than 10 million per month", (None, 10 * TR)), "floor 12 or higher"),
    (("range_m", "8-10m budget", (8 * TR, 10 * TR)), "2 bathrooms, 1 balcony"),
    (("between_and", "between 10 and 12 million", (10 * TR, 12 * TR)), "between 2 and 3 people"),
    (("to_million", "7 to 9 million a month", (7 * TR, 9 * TR)), "5 to 10 minutes to the market"),
    (("decimal_million", "budget 15.5 million", (None, 15_500_000)), "moving in on 15.11"),
    (("unit_on_both", "15M-25M VND monthly", (15 * TR, 25 * TR)), "open to a 3-12month lease"),
]
IDS = [p[0][0] for p in PAIRS]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _phone(n):
    return f"0905111{n:03d}"


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_bot_paste_reads_english_budget_and_ignores_non_money(h, pair):
    (_id, tail, expected), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Anna", phone=_phone(201), tail=tail))
    assert saved is not None, "paste flow saved nothing"
    # feat_clients.py:544 parse_client_freetext -> parser.parse_query:769
    assert same(row_budget(saved), expected), (tail, row_budget(saved))
    other = h.paste_client(BASE.format(name="Ben", phone=_phone(202), tail=empty_tail))
    assert other is not None
    assert row_budget(other) == (None, None), (empty_tail, row_budget(other))
    assert other.get("bedrooms") == 2                     # the rest is still read


def test_bot_paste_bare_amount_is_the_maximum(h):
    """Q2 default (spec section 6): an amount with a unit and no bound word is
    the most the client pays, as the renter reader already reads it
    (client_request.py:263 max of the single amounts). Vietnamese "15tr" and
    English "15 million" alike."""
    for n, tail in enumerate(("15tr", "15 million", "15 triệu/tháng")):
        saved = h.paste_client(BASE.format(name=f"Cara{n}", phone=_phone(210 + n), tail=tail))
        assert saved is not None, tail
        assert same(row_budget(saved), (None, 15 * TR)), (tail, row_budget(saved))
    guard = h.paste_client(BASE.format(name="Dan", phone=_phone(219), tail="tầng 15, 2 xe máy"))
    assert row_budget(guard) == (None, None), row_budget(guard)


def test_bot_paste_floor_word_sets_the_minimum_only(h):
    """Q3 default (spec section 6): "from / at least / over X million" alone is
    a floor, like the Vietnamese "từ / trên X tr" that parser.py:797-799
    already reads as min_price. "from X to Y" stays a range."""
    floor = h.paste_client(BASE.format(name="Eve", phone=_phone(220), tail="budget from 8 million"))
    assert same(row_budget(floor), (8 * TR, None)), row_budget(floor)
    least = h.paste_client(BASE.format(name="Fay", phone=_phone(221), tail="at least 9 million per month"))
    assert same(row_budget(least), (9 * TR, None)), row_budget(least)
    rng = h.paste_client(BASE.format(name="Gus", phone=_phone(222), tail="from 8 to 10 million"))
    assert same(row_budget(rng), (8 * TR, 10 * TR)), row_budget(rng)
    guard = h.paste_client(BASE.format(name="Hal", phone=_phone(223), tail="from 1 November, at least 6 months"))
    assert row_budget(guard) == (None, None), row_budget(guard)


def test_bot_paste_phone_numbers_never_become_a_budget(h):
    """A phone written with spaces or +84 next to a budget word is not money;
    the real budget in the same text is still read."""
    text = ("Khách Ivy 0905 111 231, zalo +84 905 111 232: looking for 2PN in "
            "Sơn Trà, budget 11 million")
    saved = h.paste_client(text)
    assert saved is not None
    assert same(row_budget(saved), (None, 11 * TR)), row_budget(saved)
    only_phone = h.paste_client("Khách Jo 0905 111 233, budget call +84 905 111 234, 2PN Sơn Trà")
    assert only_phone is not None
    assert row_budget(only_phone) == (None, None), row_budget(only_phone)


def test_bot_paste_keeps_the_vietnamese_reading_when_it_reads_a_budget(h):
    """Spec section 8: the English reader runs only when the Vietnamese rules
    (parser.py:792-804, and MATCHFIX B2's once merged) read nothing. At
    0f503be "10-12tr, max 15 million" reads 10-12tr on the bot paste; the
    renter reader alone would give 10-15 million. That Vietnamese reading must
    stay, while an English-only text is now read."""
    mixed = h.paste_client(BASE.format(name="Kim", phone=_phone(240), tail="10-12tr, max 15 million"))
    assert mixed is not None
    assert same(row_budget(mixed), (10 * TR, 12 * TR)), row_budget(mixed)
    english = h.paste_client(BASE.format(name="Lou", phone=_phone(241), tail="max 13 million"))
    assert english is not None
    assert same(row_budget(english), (None, 13 * TR)), row_budget(english)


def test_bot_paste_nightly_or_weekly_price_is_not_a_monthly_budget(h):
    """Owner Q6 (23/10/2026): an amount only per night, per day or per week is
    not stored as the monthly budget (no conversion of nights to months); the
    broker or the tenant bot asks. A per-month amount is still read."""
    monthly = h.paste_client(BASE.format(name="Max", phone=_phone(250), tail="12 million per month"))
    assert monthly is not None
    assert same(row_budget(monthly), (None, 12 * TR)), row_budget(monthly)
    for n, tail in enumerate(("1.2 million per night", "5 million per week",
                              "weekly rate 4 million", "800k a day")):
        saved = h.paste_client(BASE.format(name=f"Ned{n}", phone=_phone(251 + n), tail=tail))
        assert saved is not None, tail
        assert row_budget(saved) == (None, None), (tail, row_budget(saved))
        assert saved.get("bedrooms") == 2, tail
