"""SECEMBER 15/12 lượt 6 (Khanh): at most 5 listings per send (button and auto-send); in ask mode (the broker confirms
availability) auto-send sends only the listings confirmed available in the last 7 days."""
import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, B, CUST1, auto_on, bot, clock, connect_broker, fa, feat, fresh_db, labels, no_ai, no_renter_writes, sql,
    start_full, sweep, tap, to_customer, press, data_of)
from test_secember5_15_12b import card_row, confirm, match_on
from test_secretary_29_11 import listing


def share_mode(monkeypatch, mode):
    from db import availability
    monkeypatch.setattr(availability, "share_mode", lambda broker_id, path=None: mode)


def confirmed_days_ago(clock, listing_id, days):
    sql("UPDATE tg_listings SET confirmed_at=? WHERE id=?", (clock.t - days * 86400, listing_id))


def sent_ids():
    from db import share
    pages = share.list_share_pages(A)
    return set(pages[0]["listing_ids"]) if pages else set()


def check_ask_mode_sends_only_fresh(feat, fa, bot, clock, monkeypatch):
    share_mode(monkeypatch, "ask")
    fresh = [listing(A, price=9_000_000 + i * 100_000) for i in range(2)]
    stale = [listing(A, price=9_500_000 + i * 100_000) for i in range(2)]
    for lid in fresh:
        confirmed_days_ago(clock, lid, 2)
    for lid in stale:
        confirmed_days_ago(clock, lid, 9)
    confirm(feat, fa, bot, clock)
    assert sent_ids() == set(fresh)
    assert "Đã tự gửi 2 căn cho khách" in bot.to(A)[-1]["text"]


def test_ask_mode_sends_only_listings_confirmed_in_the_last_7_days(feat, fa, bot, clock, auto_on, monkeypatch):
    match_on()
    check_ask_mode_sends_only_fresh(feat, fa, bot, clock, monkeypatch)


def test_mutation_ask_mode_sends_listings_older_than_7_days(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "fresh_stale_ids", lambda broker_id, now, path=None: set())
    match_on()
    with pytest.raises(AssertionError):
        check_ask_mode_sends_only_fresh(feat, fa, bot, clock, monkeypatch)


def test_ask_mode_without_a_fresh_listing_sends_nothing_keeps_the_button_and_says_why(feat, fa, bot, clock, auto_on,
                                                                                       monkeypatch):
    share_mode(monkeypatch, "ask")
    match_on()
    for i in range(2):
        confirmed_days_ago(clock, listing(A, price=9_000_000 + i * 100_000), 9)
    confirm(feat, fa, bot, clock)
    assert len(to_customer(bot)) == 1 and sent_ids() == set()
    row = card_row()
    assert row["auto_sent_n"] == 0 and row["match_sent_at"] is None
    card = bot.to(A)[-1]
    assert "có 2 căn khớp nhưng chưa xác nhận còn trống trong 7 ngày" in card["text"]
    assert "Gửi căn phù hợp" in labels(card["markup"])                  # the broker's own button is still there


def test_not_ask_mode_sends_as_before_whatever_the_age(feat, fa, bot, clock, auto_on, monkeypatch):
    share_mode(monkeypatch, "auto")
    match_on()
    old = [listing(A, price=9_000_000 + i * 100_000) for i in range(2)]
    for lid in old:
        confirmed_days_ago(clock, lid, 9)
    confirm(feat, fa, bot, clock)
    assert sent_ids() == set(old)


# ---------------------------------------------------------------- at most 5
def check_five(feat, fa, bot, clock):
    mine = [listing(A, price=9_000_000 + i * 100_000) for i in range(7)]
    confirm(feat, fa, bot, clock)
    assert len(sent_ids()) == 5 and sent_ids() <= set(mine)


def test_auto_send_sends_at_most_five(feat, fa, bot, clock, auto_on):
    match_on()
    check_five(feat, fa, bot, clock)


def test_mutation_max_is_three_again(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary
    monkeypatch.setattr(secretary, "MAX_SENT_LISTINGS", 3)
    match_on()
    with pytest.raises(AssertionError):
        check_five(feat, fa, bot, clock)
