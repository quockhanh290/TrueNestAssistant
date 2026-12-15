"""SECEMBER 15/12 lượt 5 (part c): customer who walks away / broker writes first get no auto-send.  Split from
test_secember5_15_12.py to keep each file < 20 s (same tests, unchanged)."""
import asyncio
from types import SimpleNamespace

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, B, CONN, CUST1, FULL, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db, labels,
    no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer, make_free, VAGUE)
from test_secretary_29_11 import conn_update, dispatch, listing

from test_secember5_15_12b import card_row, confirm, match_on  # noqa: F401


def check_abandoned_sends_nothing(feat, fa, bot, clock):
    listing(A)
    start_full(feat, bot, clock)
    clock.advance(WAIT * 2)
    sweep(feat, bot)
    row = card_row()
    assert row["auto_state"] == "unconfirmed" and row["auto_sent_n"] is None and row["match_sent_at"] is None
    assert len(to_customer(bot)) == 1


def test_customer_who_walks_away_gets_no_listings(feat, fa, bot, clock, auto_on):
    match_on()
    check_abandoned_sends_nothing(feat, fa, bot, clock)


def test_mutation_sends_when_the_customer_has_not_confirmed(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary_auto
    original = secretary_auto.finish
    monkeypatch.setattr(secretary_auto, "finish",
                        lambda flow, confirmed, now, path=None: original(flow, confirmed=True, now=now, path=path))
    match_on()
    with pytest.raises(AssertionError):
        check_abandoned_sends_nothing(feat, fa, bot, clock)


def test_broker_writing_first_stops_the_auto_send(feat, fa, bot, clock, auto_on):
    match_on()
    listing(A)
    first = start_full(feat, bot, clock)
    says(feat, bot, clock, "Dạ em chào chị", sender=A, chat=CUST1)
    assert flow_row() is None
    press(fa, bot, data_of(first["markup"], ":m:next"))                  # the customer taps on: the flow is gone
    assert len(to_customer(bot)) == 1 and sql("SELECT * FROM business_cards") == []

