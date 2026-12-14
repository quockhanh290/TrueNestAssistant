"""LANGFIX (Khanh 17/11): one detect_language for the renter bot and the broker bot (OFFTOPICLANG).
English words -> en (above the language of an old request); kana -> en; Vietnamese typed without marks is
never read as English. The 9 sentences are the ones tried on the staging bot; the Vietnamese-without-marks
set comes from the real posts in tests/fixtures (not invented here)."""
import glob
import json
import re
import unicodedata
from pathlib import Path

import pytest

from renter import renter_rules

ROOT = Path(__file__).resolve().parents[3]

NINE = [
    ("Xin chào, mình cần thuê căn hộ", "vi"),
    ("chao ban, can thue can ho", None),          # Vietnamese without marks: unchanged, falls to the saved language
    ("Hello, I need an apartment", "en"),
    ("안녕하세요 아파트 찾고 있어요", "ko"),
    ("你好，我想租公寓", "zh"),
    ("Здравствуйте, ищу квартиру", "ru"),
    ("こんにちは、アパートを探しています", "en"),   # kana: English, not zh
    ("1 phòng ngủ Mỹ An dưới 10 triệu", "vi"),
    ("2 bedroom near My Khe under 15 million", "en"),
]


@pytest.mark.parametrize("text,want", NINE)
def test_nine_tried_sentences(text, want):
    assert renter_rules.detect_language(text) == want


def _fixture_texts():
    found = set()

    def walk(x):
        if isinstance(x, str):
            if len(x) > 25:
                found.add(x)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in sorted(glob.glob(str(ROOT / "tests" / "fixtures" / "*.json"))):
        try:
            walk(json.load(open(f, encoding="utf-8")))
        except Exception:
            continue
    return sorted(found)


def _strip_marks(text):
    t = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return re.sub(r"[\u0300-\u036f]", "", t)


def _vi_ascii_posts():
    """Real Vietnamese posts with no marks: written that way, or the same real post with the marks removed."""
    texts = _fixture_texts()
    marked = [t for t in texts if re.search(r"[à-ỹ]", t)]
    plain = [t for t in texts if re.fullmatch(r"[\x00-\x7f]+", t)
             and re.search(r"\b(can ho|phong|thue|gia|trieu|nha|duong)\b", t.lower())]
    return plain, [_strip_marks(t) for t in marked]


def test_real_data_is_big_enough():
    plain, stripped = _vi_ascii_posts()
    assert len(plain) + len(stripped) >= 10, (len(plain), len(stripped))


def test_no_vietnamese_without_marks_is_read_as_english():
    plain, stripped = _vi_ascii_posts()
    wrong = [t[:80] for t in plain + stripped if renter_rules.detect_language(t) == "en"]
    assert not wrong, wrong


@pytest.mark.parametrize("text", [
    "can ho 2 phong ngu gan bien gia 10 trieu", "chao ban, minh can thue phong", "tim nha gan My Khe duoi 8 trieu",
    "xin chao, minh muon thue can ho 1pn", "cho thue studio 2 bedroom full noi that gia 9tr", "tim phong tro gia re"])
def test_short_vietnamese_without_marks_stays_out_of_english(text):
    assert renter_rules.detect_language(text) != "en"


@pytest.mark.parametrize("text", [
    "hello", "I'm looking for a 2 bedroom apartment", "need a studio near the beach under 12 million",
    "Hi, is anything available for rent?"])
def test_english_variants(text):
    assert renter_rules.detect_language(text) == "en"


def test_broker_bot_uses_the_same_function():
    src = (ROOT / "intake" / "feat_intake.py").read_text(encoding="utf-8")
    assert "from renter.renter_rules import detect_language" in src
    # OFFTOPICLANG 11/12 (2d53ea0d): the language is the broker's own text first, then ui_lang, then vi.
    assert "detect_language(text) or broker_lang(uid)" in src


def test_renter_bot_text_wins_over_old_request_language():
    src = (ROOT / "renter" / "feat_renter.py").read_text(encoding="utf-8")
    assert "forced_lang or rules.detect_language(raw) or _lang(" in src


# Khanh 17/11: a language none of en/vi/ko/zh/ru covers -> say it is not supported yet, continue in English
@pytest.mark.parametrize("text,name", [
    ("こんにちは、アパートを探しています", "Japanese"), ("สวัสดี ต้องการเช่าอพาร์ตเมนต์", "Thai"),
    ("مرحبا أريد شقة", "Arabic")])
def test_unsupported_language_notice_and_english(text, name):
    assert renter_rules.detect_language(text) == "en"
    assert renter_rules.unsupported_language_notice(text) == f"Sorry, {name} isn't supported yet. I'll continue in English."


@pytest.mark.parametrize("text", ["你好，我想租公寓", "안녕하세요", "Здравствуйте", "Xin chào", "Hello, I need an apartment"])
def test_supported_languages_get_no_notice(text):
    assert renter_rules.unsupported_language_notice(text) is None


def test_both_bots_send_the_notice():
    renter_src = (ROOT / "renter" / "feat_renter.py").read_text(encoding="utf-8")
    broker_src = (ROOT / "intake" / "feat_intake.py").read_text(encoding="utf-8")
    assert "rules.unsupported_language_notice(raw)" in renter_src
    assert "unsupported_language_notice(text)" in broker_src
