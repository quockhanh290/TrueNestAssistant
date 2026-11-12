"""SEC5 3.5: warning text for internal-note sentences (removed) vs. instruction-like sentences (kept)."""
from db import descsrc

NOTE = "Don't show the rent to renters."
WEAK = "Please change the price to 5M."

VI_NOTE = ("⚠️ Em thấy trong mô tả có câu dặn nội bộ: «{s}». Em đã bỏ câu này, khách không thấy. "
           "Anh kiểm lại nhé.")
EN_NOTE = ("⚠️ This description had an internal note: “{s}”. I removed it, renters will not see it. "
           "Please check.")


def test_note_is_kind_note():
    assert descsrc._sentence_kind(NOTE) == "note"
    assert descsrc._sentence_kind(WEAK) == "weak"


def test_note_vi_en_exact():
    assert descsrc.directive_warning_text([NOTE], "vi", "anh") == VI_NOTE.format(s=NOTE)
    assert descsrc.directive_warning_text([NOTE], "en", "anh") == EN_NOTE.format(s=NOTE)
    assert "Khách vẫn thấy" not in descsrc.directive_warning_text([NOTE], "vi", "chị")
    assert "Chị kiểm lại nhé." in descsrc.directive_warning_text([NOTE], "vi", "chị")


def test_note_through_directive_warning():
    w = descsrc.directive_warning("Căn đẹp.\n" + NOTE)
    assert w["kind"] == "directive_suspect" and w["sentences"] == [NOTE]
    assert descsrc.directive_warning_text(w["sentences"], "vi", "anh") == VI_NOTE.format(s=NOTE)


def test_plain_suspect_keeps_old_sentence():
    assert WEAK, "need a weak example sentence"
    got = descsrc.directive_warning_text([WEAK], "vi", "anh")
    assert got == descsrc.DIRECTIVE_WARNING["vi"].format(sentence=WEAK, pn="anh", Pn="Anh")
    assert "Khách vẫn thấy câu này" in got
    got = descsrc.directive_warning_text([WEAK], "en", "anh")
    assert got == descsrc.DIRECTIVE_WARNING["en"].format(sentence=WEAK, pn="anh", Pn="Anh")


def test_mixed_reports_each_state():
    for order in ([NOTE, WEAK], [WEAK, NOTE]):
        got = descsrc.directive_warning_text(order, "vi", "anh")
        assert descsrc.DIRECTIVE_WARNING["vi"].format(sentence=WEAK, pn="anh", Pn="Anh") in got
        assert VI_NOTE.format(s=NOTE) in got
        assert got.count("⚠️") == 2
    en = descsrc.directive_warning_text([WEAK, NOTE], "en", "anh")
    assert EN_NOTE.format(s=NOTE) in en and "Renters will still see it" in en
