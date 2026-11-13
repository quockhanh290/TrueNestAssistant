"""AITRANS1-CLEAN3: phone detection must not rewrite broker text."""
import unicodedata

import pytest
from core import config
from ai import translate


def _round_trip(source, monkeypatch):
    sent = []

    def identity_provider(text, target_lang):
        sent.append(text)
        return text

    monkeypatch.setattr(config, "TRANSLATION_ENABLED", True)
    monkeypatch.setattr(translate, "_anthropic", identity_provider)
    translate.clear_cache()
    result = translate.translate_post(source, "en")
    return result, sent


def test_special_characters_and_fullwidth_phone_round_trip_unchanged(
        monkeypatch):
    cases = [
        "Di\u1ec7n t\u00edch 75m\u00b2, ph\u00f2ng ng\u1ee7 2.",
        "C\u1ecdc \u00bd th\u00e1ng, nh\u1eadn nh\u00e0 ngay.",
        "C\u0103n s\u1ed1 \uff11\uff12\uff13\uff14\uff15, gi\u00e1 t\u1ed1t.",
        "Li\u00ean h\u1ec7 \uff10\uff19\uff10\uff15\uff11\uff12\uff13\uff14\uff15\uff16 \u0111\u1ec3 xem nh\u00e0.",
    ]

    for source in cases:
        result, sent = _round_trip(source, monkeypatch)
        assert sent, "translate.py: the real translate provider path must be used"
        if "\uff10\uff19\uff10\uff15\uff11\uff12\uff13\uff14\uff15\uff16" in source:
            assert sent[0] == "Li\u00ean h\u1ec7 __PHONE_0__ \u0111\u1ec3 xem nh\u00e0."  # translate.py: phone is masked before provider I/O
            assert "\uff10\uff19\uff10\uff15\uff11\uff12\uff13\uff14\uff15\uff16" not in sent[0]  # translate.py: full-width phone must not leave for translation
        else:
            assert sent[0] == source  # translate.py: non-phone source characters are preserved
        assert result == source  # translate.py: post round trip restores the exact broker text


def test_nfkc_output_mutation_changes_the_m2_case(monkeypatch):
    original = translate._replace_phone_numbers

    def normalized_output(text, replacement):
        # In-process mutation of the product function: the old CLEAN2 bug.
        return original(unicodedata.normalize("NFKC", text), replacement)

    monkeypatch.setattr(translate, "_replace_phone_numbers", normalized_output)
    with pytest.raises(AssertionError):
        test_special_characters_and_fullwidth_phone_round_trip_unchanged(monkeypatch)
