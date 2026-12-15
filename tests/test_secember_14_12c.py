"""SECEMBER 14/12 (part c): customer types the answers, Sua on the review card.  Split from
test_secember_14_12.py to keep each file < 20 s (same tests, unchanged)."""
import json
import pathlib

import pytest

import asyncio
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import db
from telegram.error import BadRequest
from core import config
from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, B, CONN, CUST1, CUST2, FULL, NO_BUDGET, NOTYPE, ROOT, VAGUE, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row,
    fresh_db, labels, no_ai, no_renter_writes, press, renter_rows, says, sql, start_full, sweep, tap, to_customer)




# ---------------------------------------------------------------- 5. typing instead of tapping
def test_customer_can_type_every_answer(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NO_BUDGET)
    assert "Ngân sách tối đa" in first["text"] and "12 triệu" not in first["text"]
    clock.advance(30)
    says(feat, bot, clock, "12 triệu")
    assert "dự định chuyển vào" in to_customer(bot)[-1]["text"]
    clock.advance(30)
    says(feat, bot, clock, "2026-12-20")
    assert "yêu cầu gì khác" in to_customer(bot)[-1]["text"]
    clock.advance(30)
    says(feat, bot, clock, "có ban công, cho nuôi mèo")
    review = to_customer(bot)[-1]
    assert "12 triệu" in review["text"] and "20/12/2026" in review["text"] and "có ban công, cho nuôi mèo" in review["text"]
    press(fa, bot, data_of(review["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["max_price"] == 12_000_000 and card["req"]["move_in_date"] == "2026-12-20"
    assert card["free_text"] == "có ban công, cho nuôi mèo" and "Yêu cầu khác của khách" in bot.to(A)[-1]["text"]


# ---------------------------------------------------------------- 6. Sửa on the review card
def reach_review(feat, fa, bot, clock):
    first = start_full(feat, bot, clock)
    press(fa, bot, data_of(first["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    return bot.edits[-1]


def test_edit_goes_back_to_one_step_and_returns_to_the_review(feat, fa, bot, clock, auto_on):
    review = reach_review(feat, fa, bot, clock)
    press(fa, bot, data_of(review["markup"], ":ed"))
    menu = bot.edits[-1]
    assert labels(menu["markup"]) == ["Ngân sách", "Loại nhà", "Phòng ngủ", "Khu vực", "Ngày vào ở", "Yêu cầu khác", "Xong"]
    assert menu["business_connection_id"] == CONN
    press(fa, bot, data_of(menu["markup"], ":e:budget"))
    question = bot.edits[-1]
    assert "Ngân sách tối đa" in question["text"]
    press(fa, bot, data_of(question["markup"], ":b:20"))
    again = bot.edits[-1]
    assert again["text"].startswith("Em ghi lại") and "20 triệu" in again["text"] and "15 triệu" not in again["text"]
    press(fa, bot, data_of(again["markup"], ":ed"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":x"))          # Xong = Đúng rồi
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["max_price"] == 20_000_000 and card["auto_state"] == "confirmed"


def test_edit_that_telegram_refuses_is_sent_as_a_new_message(feat, fa, bot, clock, auto_on):
    review = reach_review(feat, fa, bot, clock)
    bot.fail_edit = True
    sends = len(to_customer(bot))
    press(fa, bot, data_of(review["markup"], ":ed"))
    assert len(to_customer(bot)) == sends + 1 and to_customer(bot)[-1]["markup"] is not None

