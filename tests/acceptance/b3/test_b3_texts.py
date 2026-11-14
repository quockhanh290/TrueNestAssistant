"""B3 spec section 5: the new keys exist in all five languages, reach the web page texts, and are real translations."""
from renter import renter_text

KEYS = ("debrief_note_current", "debrief_note_clear", "debrief_note_clear_ask", "debrief_note_clear_yes",
        "debrief_note_clear_no", "debrief_note_cleared", "debrief_note_kept")
LANGS = ("vi", "en", "ko", "zh", "ru")


def test_every_key_in_every_language():
    for lang in LANGS:
        for key in KEYS:
            value = renter_text._TEXT[lang].get(key)
            assert isinstance(value, str) and value.strip(), (lang, key)
    for key in KEYS:
        assert key in renter_text.KINDS and key in renter_text.DEBRIEF_KINDS, key


def test_translations_are_not_copies_of_english():
    for lang in ("vi", "ko", "zh", "ru"):
        for key in KEYS:
            assert renter_text._TEXT[lang][key] != renter_text._TEXT["en"][key], (lang, key)


def test_the_current_note_line_carries_the_note():
    for lang in LANGS:
        assert "bếp nhỏ 7" in renter_text.get("debrief_note_current", lang, note="bếp nhỏ 7"), lang


def test_the_confirm_question_differs_from_the_button():
    for lang in LANGS:
        t = renter_text._TEXT[lang]
        assert t["debrief_note_clear_ask"] != t["debrief_note_clear"], lang
        assert t["debrief_note_clear_yes"] != t["debrief_note_clear_no"], lang
