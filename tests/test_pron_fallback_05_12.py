"""Khanh 05/12 (quyết lại): a broker who has not chosen a pronoun keeps "bạn" (as main);
a broker who chose anh or chị keeps that word. with_pronoun swaps in one pass, so the template
form "Anh/chị" becomes "Bạn", never "Bạn/chị". The pronoun question is the approved sentence.
Pure functions, no database."""
import re
from pathlib import Path

import db.brokers as brokers

ROOT = Path(__file__).resolve().parents[1]


def test_unchosen_broker_is_ban():
    assert brokers.broker_pronoun(broker={}) == "bạn"
    assert brokers.broker_pronoun(broker={"pronoun": None}) == "bạn"
    assert brokers.broker_pronoun(broker={"pronoun": ""}) == "bạn"
    assert brokers.broker_pronoun(broker={"pronoun": "xyz"}) == "bạn"


def test_chosen_broker_keeps_the_word():
    assert brokers.broker_pronoun(broker={"pronoun": "chị"}) == "chị"
    assert brokers.broker_pronoun(broker={"pronoun": "anh"}) == "anh"


def test_choice_without_fallback_stays_empty():
    assert brokers.broker_pronoun_choice(broker={}) == ""


def test_with_pronoun_template_form_is_one_word_for_every_choice():
    src = "Anh/chị xem giúp em. Của anh/chị nhé. Anh gửi, anh xem."
    assert brokers.with_pronoun(src, broker={}) == "Bạn xem giúp em. Của bạn nhé. Bạn gửi, bạn xem."
    assert brokers.with_pronoun(src, broker={"pronoun": "chị"}) == "Chị xem giúp em. Của chị nhé. Chị gửi, chị xem."
    assert brokers.with_pronoun(src, broker={"pronoun": "anh"}) == "Anh xem giúp em. Của anh nhé. Anh gửi, anh xem."
    for b in ({}, {"pronoun": "chị"}, {"pronoun": "anh"}):
        assert "/chị" not in brokers.with_pronoun(src, broker=b)


def test_miniapp_first_paint_word_equals_server_fallback():
    src = (ROOT / "webapp/static/v2/ui2.js").read_text(encoding="utf-8-sig")
    m = re.search(r"var ADDRESS = '([^']*)';", src)
    assert m and m.group(1) == brokers.broker_pronoun(broker={})


def test_pronoun_question_is_the_approved_sentence_everywhere():
    src = (ROOT / "bot.py").read_text(encoding="utf-8-sig")
    assert 'PRONOUN_QUESTION = "Em gọi anh hay chị ạ?"' in src
    assert "xưng hô với em là" not in src and "muốn em gọi là anh hay chị" not in src
    assert src.count("PRONOUN_QUESTION") == 4        # definition + welcome + typed flow + skip-phone
    assert 'InlineKeyboardButton("Anh"' in src and 'InlineKeyboardButton("Chị"' in src
