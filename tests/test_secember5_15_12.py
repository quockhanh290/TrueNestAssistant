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



# ---------------------------------------------------------------- AUTOSTATUS 15/12: looking is not writing
def test_status_look_writes_nothing_on_an_empty_db(feat):
    sql("DELETE FROM business_auto_settings WHERE broker_id=?", (A,))      # the fixture seeds a row; start empty
    for args in ((), ("xyz",), ("bao",), ("chao",), ("0x",)):
        assert run_command(*args)
    assert sql("SELECT * FROM business_auto_settings WHERE broker_id=?", (A,)) == []


def test_status_look_leaves_an_existing_row_untouched(feat):
    from db import secretary_auto
    sql("DELETE FROM business_auto_settings WHERE broker_id=?", (A,))
    secretary_auto.set_settings(A, {"enabled": True})
    before = sql("SELECT * FROM business_auto_settings WHERE broker_id=?", (A,))
    assert len(before) == 1
    for args in ((), ("xyz",), ("bao",), ("chao",)):
        run_command(*args)
    assert sql("SELECT * FROM business_auto_settings WHERE broker_id=?", (A,)) == before
    run_command("off")                                                   # a real change still writes
    assert secretary_auto.get_settings(A)["enabled"] is False
