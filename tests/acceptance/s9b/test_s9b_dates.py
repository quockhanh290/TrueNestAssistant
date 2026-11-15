"""S9B spec 6: T2 maps one tap to an approximate move-in date in Vietnam time. Weeks run Monday to Sunday;
this_week = Sunday of this week, next_week = Sunday of next week, this_month = last day of this month, unsure = None;
the date is always AFTER the answer day (owner Q3 08/11): a date equal to the answer day moves to the next day.
Pure domain function renter_followup.move_in_date(choice, answered_at) -> datetime.date | None (R24).
Includes an answer where the host (UTC) date and the Vietnam date differ (R12). ACCEPTANCE FILE: do not edit (R21)."""
import datetime as dt

import pytest

from s9b_harness import VN, need


def _ts(y, m, d, hh, mm=0):
    return dt.datetime(y, m, d, hh, mm, tzinfo=VN).timestamp()


CASES = [
    # answered (VN)                 choice         expected
    ((2026, 11, 4, 10), "this_week", dt.date(2026, 11, 8)),     # Wed -> Sun of the same week
    ((2026, 11, 4, 10), "next_week", dt.date(2026, 11, 15)),
    ((2026, 11, 4, 10), "this_month", dt.date(2026, 11, 30)),
    ((2026, 11, 8, 20), "this_week", dt.date(2026, 11, 9)),     # owner Q3 08/11: always after the answer day -> Mon
    ((2026, 11, 9, 6), "this_week", dt.date(2026, 11, 15)),     # Mon 06:00 VN = Sun 23:00 UTC: the VN week counts
    ((2026, 11, 30, 9), "this_week", dt.date(2026, 12, 6)),     # the week runs past the end of the month
    ((2026, 11, 30, 9), "this_month", dt.date(2026, 12, 1)),     # last day of the month: the next day (Q3)
    ((2026, 11, 29, 9), "this_week", dt.date(2026, 11, 30)),     # Sunday 29/11 this week -> Monday 30/11
    ((2026, 12, 31, 12), "next_week", dt.date(2027, 1, 10)),    # across the year
    ((2027, 2, 3, 12), "this_month", dt.date(2027, 2, 28)),
]


@pytest.mark.parametrize("answered,choice,expected", CASES)
def test_move_in_choice_maps_to_an_approximate_date(answered, choice, expected):
    fn = need("renter.renter_followup", "move_in_date")
    got = fn(choice, _ts(*answered))
    assert got == expected, (answered, choice, got)


def test_unsure_has_no_date_and_a_bad_choice_is_refused():
    fn = need("renter.renter_followup", "move_in_date")
    assert fn("unsure", _ts(2026, 11, 4, 10)) is None
    with pytest.raises(ValueError):
        fn("tomorrow", _ts(2026, 11, 4, 10))
