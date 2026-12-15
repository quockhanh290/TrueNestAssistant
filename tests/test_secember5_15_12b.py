"""SECEMBER 15/12 lượt 5 (part b): auto-send of matching listings, 0-match line.  Split from test_secember5_15_12.py
to keep each file < 20 s (same tests, unchanged)."""
import asyncio
from types import SimpleNamespace

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, B, CONN, CUST1, FULL, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db, labels,
    no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer, make_free, VAGUE)
from test_secretary_29_11 import conn_update, dispatch, listing

DEFAULT_VI = "Chào anh/chị, em là {name}, cảm ơn anh/chị đã nhắn em ạ."


# ---------------------------------------------------------------- 2. auto-send of matches
def confirm(feat, fa, bot, clock, text=FULL):
    first = start_full(feat, bot, clock, text)
    press(fa, bot, data_of(first["markup"], ":m:next"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":ok"))
    sweep(feat, bot)


def card_row():
    return sql("SELECT * FROM business_cards")[0]


def match_on():
    from db import secretary_auto
    secretary_auto.set_settings(A, {"scope": {"match": True}})


def check_matches_sent_own_only(feat, fa, bot, clock):
    mine = [listing(A, price=9_000_000 + i * 100_000) for i in range(7)]
    others = [listing(B), listing(B, price=8_000_000)]
    confirm(feat, fa, bot, clock)
    sent = to_customer(bot)[-1]
    assert "/s/" in sent["text"] and sent["business_connection_id"] == CONN
    from db import share
    (page,) = share.list_share_pages(A)
    assert len(page["listing_ids"]) == 5 and set(page["listing_ids"]) <= set(mine)      # Khanh 15/12: at most 5
    assert not set(page["listing_ids"]) & set(others)
    card_message = bot.to(A)[-1]
    assert "Đã tự gửi 5 căn cho khách" in card_message["text"]
    assert any(label.startswith("✓ Đã gửi căn") for label in labels(card_message["markup"]))   # the button is locked
    assert card_row()["auto_sent_n"] == 5 and card_row()["match_sent_at"]


def test_confirmed_customer_gets_the_brokers_best_own_listings_and_the_card_says_so(feat, fa, bot, clock, auto_on):
    match_on()
    check_matches_sent_own_only(feat, fa, bot, clock)


def test_mutation_other_brokers_listings_are_not_filtered_out(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary
    original = secretary.broker_matches
    monkeypatch.setattr(secretary, "broker_matches",
                        lambda broker_id, req, path=None: original(B, req, path) + original(broker_id, req, path))
    match_on()
    with pytest.raises(AssertionError):
        check_matches_sent_own_only(feat, fa, bot, clock)


def test_auto_send_is_off_by_default(feat, fa, bot, clock, auto_on):
    listing(A)
    confirm(feat, fa, bot, clock)
    assert len(to_customer(bot)) == 1                                    # only the first question
    assert card_row()["auto_sent_n"] is None and card_row()["match_sent_at"] is None
    assert "Gửi căn phù hợp" in labels(bot.to(A)[-1]["markup"])           # the broker's button is still there


def check_zero_match_told(feat, fa, bot, clock):
    confirm(feat, fa, bot, clock)                                        # no listing at all; notify_silent is "off"
    assert len(to_customer(bot)) == 1                                    # nothing sent to the customer
    card = bot.to(A)[-1]
    assert "Khách: Anna" in card["text"] and "Nhu cầu:" in card["text"] and "Sơn Trà" in card["text"]
    assert "chưa có căn nào để gửi" in card["text"] and "không có căn nào trong danh mục" in card["text"]
    assert "Lưu khách" in labels(card["markup"])                         # the card's usual buttons stay
    assert card_row()["auto_sent_n"] == 0


@pytest.mark.parametrize("mode", ["off", "errors", "digest", "each"])
def test_zero_match_always_tells_the_broker_whatever_notify_silent_says(feat, fa, bot, clock, auto_on, mode):
    from db import secretary_auto
    secretary_auto.set_settings(A, {"scope": {"match": True}, "notify_silent": mode})
    check_zero_match_told(feat, fa, bot, clock)


def test_mutation_zero_match_line_depends_on_notify_silent(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary, secretary_auto
    original = secretary.record_auto_match

    def gated(card_id, n, note, path=None):
        if n == 0 and secretary_auto.get_settings(A)["notify_silent"] == "off":
            return
        return original(card_id, n, note, path)
    monkeypatch.setattr(secretary, "record_auto_match", gated)
    match_on()
    with pytest.raises(AssertionError):
        check_zero_match_told(feat, fa, bot, clock)
