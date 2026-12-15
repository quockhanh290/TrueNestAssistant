"""SECEMBER 14/12 lượt 2-3 (Khanh): hours = ask at once, the two-field rule for skipping "looking to rent?", auto-ask
on by default, and the first message leaving no trace.  Split from test_secember_14_12.py to keep each file < 30 s."""
import json

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, CUST1, CUST2, FULL, NO_BUDGET, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db, labels,
    no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer, make_free)


# ---------------------------------------------------------------- 2b. when to skip "looking to rent?" (lượt 3)
ONE_FIELD = "tháng này em chuyển 5tr rồi nha"      # reads as a need, one field (budget)


def check_direct_only_with_two_fields(feat, bot, clock):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, ONE_FIELD)
    says(feat, bot, clock, "nhà 2pn sơn trà 10tr", sender=CUST2, chat=CUST2)
    clock.advance(WAIT)
    sweep(feat, bot)
    assert labels(to_customer(bot, CUST1)[-1]["markup"]) == ["Có", "Không"]
    assert "dự định chuyển vào" in to_customer(bot, CUST2)[-1]["text"]


def test_only_two_fields_skip_the_yes_no_question(feat, bot, clock, auto_on):
    check_direct_only_with_two_fields(feat, bot, clock)


def test_mutation_old_rule_any_rental_line_skips_the_question(feat, bot, clock, auto_on, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "asks_directly", secretary_auto.reads_rental)
    with pytest.raises(AssertionError):
        check_direct_only_with_two_fields(feat, bot, clock)


# ---------------------------------------------------------------- 2c. the first message leaves no trace (lượt 3)
def traces(word="5tr"):
    tables = [r["name"] for r in sql("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'business_%'")]
    return [t for t in tables for row in sql(f"SELECT * FROM {t}") if word in json.dumps(row, ensure_ascii=False)]


@pytest.mark.parametrize("branch", ["no_tap", "silence", "broker_pending", "broker_question"])
def test_first_message_is_deleted_from_every_table(feat, fa, bot, clock, auto_on, branch):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, ONE_FIELD)
    assert traces() == ["business_inbox"]               # kept while the flow waits (at most 2 x wait_minutes)
    if branch == "broker_pending":
        says(feat, bot, clock, "Dạ chị cần gì ạ", sender=A, chat=CUST1)
    else:
        clock.advance(WAIT)
        sweep(feat, bot)
        if branch == "no_tap":
            press(fa, bot, data_of(to_customer(bot)[-1]["markup"], ":n"))
        elif branch == "silence":
            clock.advance(WAIT)
            sweep(feat, bot)
        else:
            says(feat, bot, clock, "Dạ chị cần gì ạ", sender=A, chat=CUST1)
    clock.advance(61)
    sweep(feat, bot)
    assert traces() == [] and flow_row() is None and sql("SELECT * FROM business_cards") == []


def test_default_is_on_for_a_premium_broker_without_a_row(feat, bot, clock):
    sql("DELETE FROM business_auto_settings WHERE broker_id=?", (A,))
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    assert flow_row()["state"] == "pending"


def check_inside_hours_asks_at_once(feat, bot, clock):
    """The test clock is 10:00 Vietnam time: a window 08:00-12:00 holds it."""
    from db import secretary_auto
    secretary_auto.set_settings(A, {"enabled": True, "hours": {"start": "08:00", "end": "12:00"}})
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, FULL)
    clock.advance(15)
    sweep(feat, bot)
    assert len(to_customer(bot)) == 1 and "dự định chuyển vào" in to_customer(bot)[0]["text"]


def test_inside_hours_asks_at_once_outside_hours_waits_for_the_broker(feat, bot, clock):
    from db import secretary_auto
    check_inside_hours_asks_at_once(feat, bot, clock)
    secretary_auto.set_settings(A, {"hours": {"start": "13:00", "end": "14:00"}})      # 10:00 is outside now
    says(feat, bot, clock, FULL, sender=CUST2, chat=CUST2)
    clock.advance(61)
    sweep(feat, bot)
    assert to_customer(bot, CUST2) == []
    clock.advance(WAIT)
    sweep(feat, bot)
    assert len(to_customer(bot, CUST2)) == 1


def test_mutation_without_the_at_once_branch_inside_hours_waits(feat, bot, clock, monkeypatch):
    from db import secretary_auto
    monkeypatch.setattr(secretary_auto, "ask_at", lambda settings, now: now + settings["wait_minutes"] * 60)
    with pytest.raises(AssertionError):
        check_inside_hours_asks_at_once(feat, bot, clock)




# ---------------------------------------------------------------- moved from test_secember_14_12.py (time budget)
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


