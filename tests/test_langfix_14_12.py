"""LANGFIX 14/12: 38 of 94 real English posts read as Vietnamese (curly quote, dash, bullet, emoji; 'can/ngu/hai/ho')."""
import pytest

from db import secretary_auto
from renter import renter_rules

CASES = [
    ("Looking for a 2br apartment \u2013 near the beach", "en"),
    ("We\u2019re looking for a 2br apartment", "en"),
    ("Hi \U0001F44B looking for 2br", "en"),
    ("\U0001F3E0 LOOKING FOR A DOG-FRIENDLY APARTMENT IN DA NANG \U0001F436", "en"),
    ("Hello! I\u2019m looking for a newly renovated 2 bedroom apartment \u2014 pool", "en"),
    ("Looking for a 3BR apartment \u2022 1 month \u2022 family of 3", "en"),
    ("Looking for a room near Ngu Hanh Son, Hai Chau, budget 8 million", "en"),
    ("Can someone please recommend a good agent? I'm moving around the 20th", "en"),
    ("I need an apartment, may be Ho Chi Minh city, for 2 months", "en"),
    ("Looking for a **2-bedroom apartment** in Da Nang", "en"),
    ("Hello, I am looking for an apartment <5 million per month", "en"),
    ("Tôi cần tìm căn hộ 2 phòng ngủ gần biển", "vi"),
    ("Chào bạn, mình muốn thuê nhà – giá 8tr", "vi"),
    ("tim can ho 2 phong ngu gan bien gia 10 trieu", "vi"),
    ("xin chao, toi muon thue phong, lien he zalo", "vi"),
    ("tim can ho", "vi"),
    ("Ищу квартиру на два месяца", "ru"),
    ("我想租一套两居室的公寓", "zh"),
    ("2개월 동안 아파트를 찾고 있어요", "ko"),
    ("Looking for an apartment \u2013 Ngu Hanh Son \u2013 \U0001F3D6 beach", "en"),
]


@pytest.mark.parametrize("text, lang", CASES)
def test_secretary_language(text, lang):
    assert secretary_auto.detect_lang(text) == lang


@pytest.mark.parametrize("text, lang", [c for c in CASES if c[1] != "vi" or any(ord(ch) > 127 for ch in c[0])])
def test_renter_language(text, lang):
    assert renter_rules.detect_language(text) == lang


def test_symbols_do_not_hide_english_but_a_foreign_letter_does():
    assert renter_rules.looks_english("Hi \u2013 I need a flat \u2022 near the beach \U0001F600")
    assert not renter_rules.looks_english("I need a flat near the caf\u00e9 beach please")
