"""PTYPE2 15/12 (Khanh) part C: the secretary asks "Loại nhà" after the budget, like Ember (buttons sxa:..:t:<kind> / :t:any
/ :td); skipped when the first text already named a type; several types reach the broker's matcher; NEVER the sponsored step."""
import json

import pytest

import db
from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, CONN, CUST1, NOTYPE, NO_BUDGET, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db,
    labels, no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer)

TYPED = "Cần thuê căn hộ 2pn Sơn Trà dưới 15 triệu"                      # budget + bedrooms + area + a type
MANY = "Cần thuê biệt thự hoặc nhà phố 2pn Sơn Trà dưới 15 triệu"       # ... + two types
ASK_VI = "chấp nhận những loại nhà nào? Chọn một hoặc nhiều loại rồi bấm Xong."


def _ptype_card(first):
    assert ASK_VI in first["text"], first["text"]
    return first["markup"]


def _to_review(feat, fa, bot, clock, text):
    first = start_full(feat, bot, clock, text)
    return first


def test_the_type_question_comes_after_the_budget_with_the_approved_words_and_buttons(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, "Mình cần thuê 2 phòng ngủ ở Sơn Trà")           # no budget, no type
    assert "Ngân sách tối đa" in first["text"]
    clock.advance(30)
    says(feat, bot, clock, "12 triệu")
    asked = to_customer(bot)[-1]
    assert ASK_VI in asked["text"] and asked["text"].startswith("Anh/chị chấp nhận")
    names = labels(asked["markup"])
    assert names == ["Căn hộ", "Nhà", "Phòng", "Căn studio", "Biệt thự", "Mặt bằng", "Loại nào cũng được", "Xong"]
    assert data_of(asked["markup"], "Căn hộ").endswith(":t:apartment") and data_of(asked["markup"], "Xong").endswith(":td")
    assert "Phòng ngủ" not in asked["text"] and "bedrooms" not in asked["text"]


def test_a_full_text_without_a_type_asks_the_type_first(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NOTYPE)
    assert ASK_VI in first["text"]


def test_a_first_text_with_a_type_skips_the_question(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, TYPED)
    assert ASK_VI not in first["text"] and "dự định chuyển vào" in first["text"]


def test_a_first_text_with_several_types_skips_it_and_reaches_the_matcher(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, MANY)
    assert ASK_VI not in first["text"]
    press(fa, bot, data_of(first["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    review = bot.edits[-1]
    assert "Loại nhà: Nhà, Biệt thự" in review["text"]
    press(fa, bot, data_of(review["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["property_types"] == ["house", "villa"] and "property_type" not in card["req"]


def test_several_taps_then_done_and_the_review_shows_them(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NOTYPE)
    press(fa, bot, data_of(first["markup"], ":t:apartment"))
    assert "✓ Căn hộ" in labels(bot.edits[-1]["markup"])
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":t:villa"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":t:apartment"))          # a second tap un-picks
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":t:room"))
    shown = labels(bot.edits[-1]["markup"])
    assert "✓ Biệt thự" in shown and "✓ Phòng" in shown and "✓ Căn hộ" not in shown
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":td"))
    assert "dự định chuyển vào" in bot.edits[-1]["text"]
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    assert "Loại nhà: Phòng, Biệt thự" in bot.edits[-1]["text"]
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["property_types"] == ["room", "villa"]


def test_done_with_nothing_picked_asks_again_and_one_type_is_the_single_field(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NOTYPE)
    before = len(bot.edits)
    press(fa, bot, data_of(first["markup"], ":td"))
    assert len(bot.edits) == before                        # refused: the same question stays
    press(fa, bot, data_of(first["markup"], ":t:house"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":td"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert card["req"]["property_type"] == "house" and "property_types" not in card["req"]


def test_any_type_moves_on_without_a_filter(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, NOTYPE)
    press(fa, bot, data_of(first["markup"], ":t:any"))
    assert "dự định chuyển vào" in bot.edits[-1]["text"]
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    assert "Loại nhà: Bất kỳ loại nào" in bot.edits[-1]["text"]
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":ok"))
    sweep(feat, bot)
    card = db.secretary.get_card(sql("SELECT card_id FROM business_cards")[0]["card_id"])
    assert "property_type" not in card["req"] and "property_types" not in card["req"]
    client = db.secretary.virtual_client(A, card["req"])
    assert db.matching.wanted_property_types(client) == []


def test_the_edit_menu_has_the_type_and_changes_it(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, TYPED)
    press(fa, bot, data_of(first["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":ed"))
    menu = bot.edits[-1]
    assert labels(menu["markup"]) == ["Ngân sách", "Loại nhà", "Phòng ngủ", "Khu vực", "Ngày vào ở", "Yêu cầu khác", "Xong"]
    press(fa, bot, data_of(menu["markup"], ":e:ptype"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":t:house"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":td"))
    assert bot.edits[-1]["text"].startswith("Em ghi lại") and "Loại nhà: Căn hộ, Nhà" in bot.edits[-1]["text"]


def test_a_typed_answer_is_read_as_the_type(feat, fa, bot, clock, auto_on):
    start_full(feat, bot, clock, NOTYPE)
    clock.advance(30)
    says(feat, bot, clock, "căn hộ hoặc studio")
    assert "dự định chuyển vào" in to_customer(bot)[-1]["text"]
    assert db.secretary_auto.flow_for_chat(CONN, CUST1)["parsed"]["property_types"] == ["apartment", "studio"]


def test_english_customer_hears_the_approved_english_question(feat, fa, bot, clock, auto_on):
    first = start_full(feat, bot, clock, "Looking to rent a 2 bedroom in Son Tra under 15 million")
    assert "Which types of home are you open to? Pick one or more, then tap Done." in first["text"]
    assert labels(first["markup"])[-2:] == ["Any type is fine", "Done"]


