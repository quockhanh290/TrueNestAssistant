import pytest

from db import post_lang


def _assert_language_rules():
    # db/post_lang.py:45-65 defines script detection and the Latin-only VI count.
    assert post_lang.detect_language("Căn góc thoáng, nội thất mới") == "vi"
    assert post_lang.detect_language("Светлая квартира, уютный район") == "ru"
    assert post_lang.vietnamese_word_count("Светлый район и уютный край") == 0
    # db/post_lang.py:68-73 pins the owner threshold: two VI words pass, three fail.
    assert post_lang.translation_succeeded("Near Sơn Trà beach", "en") is True
    assert post_lang.translation_succeeded("Near Mỹ Khê Sơn beach", "en") is False


def test_language_detection_and_leftover_rules_are_script_safe():
    _assert_language_rules()


def test_mutation_counting_cyrillic_breve_turns_language_rules_red(monkeypatch):
    original = post_lang._has_vietnamese_letter

    def bad_has_vietnamese_letter(word):
        return original(word) or "й" in word

    monkeypatch.setattr(post_lang, "_has_vietnamese_letter", bad_has_vietnamese_letter)
    with pytest.raises(AssertionError):
        _assert_language_rules()
