"""SECEMBER 15/12 lượt 5 (Khanh): the greeting the broker writes (default ON), auto-send of matching listings after the
customer confirmed (default OFF), the 0-match line that never depends on notify_silent, the activation line.

Through the real handlers with the recording fake bot, the real DB and the moved clock (see test_secember_14_12)."""
import asyncio
from types import SimpleNamespace

import pytest

from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, B, CONN, CUST1, FULL, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db, labels,
    no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer, make_free, VAGUE)
from test_secretary_29_11 import conn_update, dispatch, listing

DEFAULT_VI = "Chào anh/chị, em là {name}, cảm ơn anh/chị đã nhắn em ạ."


def broker_name():
    from db import secretary_auto
    name = secretary_auto._broker_name(A)
    assert name
    return name


# ---------------------------------------------------------------- 1. the greeting
def test_default_greeting_goes_first_in_the_same_message_as_the_first_question(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock)
    assert len(to_customer(bot)) == 1                                   # ONE message: greeting + question
    assert first["text"].startswith(DEFAULT_VI.format(name=broker_name()) + "\n\n")
    assert "dự định chuyển vào" in first["text"]                        # the first question is in the same message
    assert "Chào anh/chị, để tìm căn" not in first["text"]               # no second "Chào"


def test_vague_first_message_gets_greeting_then_yes_no_in_one_message(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, VAGUE)
    clock.advance(WAIT)
    sweep(feat, bot)
    (ask,) = to_customer(bot)
    assert ask["text"].startswith(DEFAULT_VI.format(name=broker_name()) + "\n\n")
    assert ask["text"].endswith("Anh/chị đang tìm thuê nhà phải không ạ?")
    assert labels(ask["markup"]) == ["Có", "Không"]


def test_own_greeting_replaces_the_default_and_fills_the_broker_name(feat, fa, bot, clock, auto_on):
    from db import secretary_auto
    secretary_auto.set_settings(A, {"greet_text": "Dạ em là {tên MG} bên TrueNest đây ạ."})
    first = start_full(feat, bot, clock)
    assert first["text"].startswith(f"Dạ em là {broker_name()} bên TrueNest đây ạ.\n\n")
    assert "cảm ơn anh/chị đã nhắn em" not in first["text"]


def test_greeting_switched_off_sends_the_question_alone(feat, fa, bot, clock, auto_on):
    from db import secretary_auto
    secretary_auto.set_settings(A, {"scope": {"greet": False}})
    first = start_full(feat, bot, clock)
    assert "cảm ơn anh/chị đã nhắn em" not in first["text"] and "em là" not in first["text"]
    assert first["text"].startswith("Chào anh/chị, để tìm căn")


def test_english_customer_gets_the_english_default(feat, fa, bot, clock, auto_on):
    connect_broker(feat, bot, clock)
    says(feat, bot, clock, "Hi, I need a 2 bedroom apartment in Son Tra under 15 million")
    clock.advance(WAIT)
    sweep(feat, bot)
    assert to_customer(bot)[-1]["text"].startswith("Hi, Anna! Thanks for your message.\n\n")


def test_greeting_settings_length_html_and_api(feat):
    from db import secretary_auto
    from webapp import api
    assert secretary_auto.get_settings(A)["scope"]["greet"] is True and secretary_auto.get_settings(A)["greet_text"] == ""
    body, status = api.put_secretary_auto(A, {"greet_text": "  <b>Chào</b> anh <script>x</script>  "})
    assert status == 200 and body["greet_text"] == "Chào anh x"            # tags gone, trimmed
    assert api.put_secretary_auto(A, {"greet_text": "a" * 300})[1] == 200
    assert api.put_secretary_auto(A, {"greet_text": "a" * 301})[1] == 400
    assert api.put_secretary_auto(A, {"greet_text": 5})[1] == 400
    body, status = api.put_secretary_auto(A, {"greet_text": ""})
    assert status == 200 and body["greet_text"] == "" and body["greet_max"] == 300
    assert "{tên MG}" in body["greet_default"]["vi"]


def run_command(*args):
    from broker_clients import feat_secretary_auto
    said = []

    async def reply(text, **kw):
        said.append(text)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=A), message=SimpleNamespace(reply_text=reply))
    asyncio.run(feat_secretary_auto.cmd_auto(update, SimpleNamespace(args=list(args), bot=None)))
    return said


def test_command_sets_and_resets_the_greeting(feat):
    from db import secretary_auto
    (said,) = run_command("chao", "Dạ", "em", "là", "{tên MG}", "ạ")
    assert "Dạ em là {tên MG} ạ" in said and secretary_auto.get_settings(A)["greet_text"] == "Dạ em là {tên MG} ạ"
    (said,) = run_command("chao", "mac", "dinh")
    assert secretary_auto.get_settings(A)["greet_text"] == "" and "mặc định" in said
    (said,) = run_command("chao", "x" * 301)
    assert "300" in said and secretary_auto.get_settings(A)["greet_text"] == ""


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
    mine = [listing(A, price=9_000_000 + i * 100_000) for i in range(4)]
    others = [listing(B), listing(B, price=8_000_000)]
    confirm(feat, fa, bot, clock)
    sent = to_customer(bot)[-1]
    assert "/s/" in sent["text"] and sent["business_connection_id"] == CONN
    from db import share
    (page,) = share.list_share_pages(A)
    assert len(page["listing_ids"]) == 3 and set(page["listing_ids"]) <= set(mine)
    assert not set(page["listing_ids"]) & set(others)
    card_message = bot.to(A)[-1]
    assert "Đã tự gửi 3 căn cho khách" in card_message["text"]
    assert any(label.startswith("✓ Đã gửi căn") for label in labels(card_message["markup"]))   # the button is locked
    assert card_row()["auto_sent_n"] == 3 and card_row()["match_sent_at"]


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


def test_the_brokers_own_availability_question_is_not_skipped(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import availability
    monkeypatch.setattr(availability, "share_mode", lambda broker_id, path=None: "ask")
    match_on()
    listing(A)
    confirm(feat, fa, bot, clock)
    assert len(to_customer(bot)) == 1 and card_row()["auto_sent_n"] is None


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
