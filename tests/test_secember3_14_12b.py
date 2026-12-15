"""SECEMBER 14/12 lượt 2-3 (part b): quiet hours, setting off, known customer, language, premium ending.  Split from
test_secember3_14_12.py to keep each file < 20 s (same tests, unchanged)."""
import json

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, CUST1, CUST2, FULL, NO_BUDGET, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db, labels,
    no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer, make_free)


# ---------------------------------------------------------------- 2b. when to skip "looking to rent?" (lượt 3)


def test_quiet_hours_send_without_sound(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import settings
    monkeypatch.setattr(settings, "is_quiet_minute", lambda minute, path=None: True)
    first = start_full(feat, bot, clock)
    assert first["silent"] is True


def test_setting_off_keeps_the_bot_silent(feat, fa, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    clock.advance(61)
    sweep(feat, bot)
    clock.advance(WAIT)
    sweep(feat, bot)
    assert to_customer(bot) == [] and flow_row() is None
    assert len(bot.to(A)) == ACT + 1           # the explanation + the usual card, as before


def test_known_customer_within_30_days_is_not_asked(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "chào anh")
    for _ in range(2):                    # "looking to rent?" then no tap: the flow is dropped
        clock.advance(WAIT)
        sweep(feat, bot)
    assert flow_row() is None and sql("SELECT * FROM business_cards") == []      # no tap: nothing kept
    clock.advance(10 * 86400)
    says(feat, bot, clock, FULL)
    assert flow_row() is None
    clock.advance(31 * 86400)
    says(feat, bot, clock, FULL)
    assert flow_row()["state"] == "pending"


def test_english_customer_hears_english_and_russian_gets_the_renter_bot_line(feat, fa, bot, clock, auto_on):
    from renter import renter_text
    first = start_full(feat, bot, clock, "Hi, I'm looking for a 2 bedroom apartment in Son Tra, max 15 million")
    assert first["text"].startswith("Hi, Anna! Thanks for your message.") and "To find the right place" in first["text"] and "When would you like to move in?" in first["text"]
    from db import secretary_auto
    flow = {"flow_id": "x", "lang": "ru", "parsed": {}, "broker_id": A}
    assert secretary_auto.step_view(flow, "budget")["text"].startswith(renter_text.get("ask_budget", "ru"))


def test_premium_ending_mid_flow_finishes_the_flow_but_takes_no_new_message(feat, fa, bot, clock, auto_on):
    start_full(feat, bot, clock, NO_BUDGET)
    make_free(A)
    clock.advance(30)
    says(feat, bot, clock, "12 triệu")
    assert "dự định chuyển vào" in to_customer(bot)[-1]["text"]          # the started flow goes on
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2)
    assert [r["chat_id"] for r in sql("SELECT chat_id FROM business_inbox")] == [CUST1]   # the new customer is dropped
    clock.advance(WAIT)
    sweep(feat, bot)
    card = bot.to(A)[-1]
    assert "Khách chưa xác nhận" in card["text"]
    tap(feat, bot, [b.callback_data for row in card["markup"].inline_keyboard for b in row
                    if b.text == "Lưu khách"][0])
    assert sql("SELECT saved_client_id FROM business_cards")[0]["saved_client_id"]   # card buttons still work


