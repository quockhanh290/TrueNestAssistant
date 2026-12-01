"""DEALGAP spec section 0 (Khanh 01/12): the two signals count only from the moment they were switched on.

The first scan stores the switch-on moment (db.ops_act.signal_mark, ops_counters row "deal_signals_since" / "mark").
deal_gap ignores a renter's word said before it; deal_trace ignores a status change made before it.
These tests do NOT pre-set the mark, unlike the rest of the folder.
"""
import pytest

from dealgap_harness import BROKER, DAY, MARK, NOW, THREE, TRACE, Gap


@pytest.fixture
def fresh(w, monkeypatch):
    return Gap(w, monkeypatch, mark=False)


def _lids(g, rows):
    return sorted(g.data(x).get("listing_id") for x in rows)


def test_a_deposited_word_before_the_switch_on_is_not_reported_and_one_after_is(fresh):
    g = fresh
    old, new = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    r_old, r_new = g.renter("Hoa", BROKER, old), g.renter("Lan", BROKER, new)
    g.answer(r_old, "deposited", 5 * DAY)          # said before the signals existed
    assert g.gaps() == []
    from db import ops_act
    assert ops_act.signal_mark(MARK, NOW + 999, path=g.path) == int(NOW), "the first scan stored the moment"
    g.answer(r_new, "deposited", 0)                # said at the switch-on moment: counts
    g.after(THREE + 1)
    assert _lids(g, g.gaps()) == [new]


def test_a_rented_change_before_the_switch_on_is_not_traced(fresh):
    g = fresh
    old, new = g.listing(BROKER), g.listing(BROKER, building="Hiyori")
    g.booked("Hoa", BROKER, old, view_age=10 * DAY)
    g.booked("Lan", BROKER, new, view_age=10 * DAY)
    g.set_status(old, "rented", 3 * DAY)           # before the signals existed
    assert g.traces() == []
    g.set_status(new, "rented", 0)                 # after the switch-on
    g.after(DAY + 1)
    assert _lids(g, g.traces()) == [new]
    assert all(x["signal"] == TRACE for x in g.alerts(TRACE))
