"""RENTERCONSENT, the approved sentences (spec section 2 + Khanh 07/12) and section 4 item 8. See README.md C10-C12."""
import re

import pytest

from rconsent_harness import (BOT_TABLE, LANGS, RC1, RC1_MUST, RC1_PHONE_WORD, RC10, RC11, RC12, consent_text,  # noqa: F401
                              prod)

SCRIPT = {"ru": r"[А-Яа-яЁё]", "zh": r"[一-鿿]", "ko": r"[가-힯]"}


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_rc1_vi_en_verbatim_with_khanh_fix(lang):
    got = consent_text("RC1", lang)
    assert got == RC1[lang]
    assert ("số điện thoại" not in got) if lang == "vi" else ("phone number" not in got)


@pytest.mark.parametrize("lang", ("ru", "zh", "ko"))
def test_rc1_other_languages_follow_the_fix(lang):
    got = consent_text("RC1", lang)
    assert got and re.search(SCRIPT[lang], got)
    assert RC1_PHONE_WORD[lang] not in got, "Khanh 07/12: RC1 says contact details, not phone number"
    for piece in RC1_MUST[lang]:
        assert piece in got, piece


@pytest.mark.parametrize("code", sorted(BOT_TABLE))
@pytest.mark.parametrize("lang", LANGS)
def test_bot_sentences_verbatim(code, lang):
    assert consent_text(code, lang) == BOT_TABLE[code][lang]


@pytest.mark.parametrize("lang", LANGS)
def test_rc5_fits_a_toast(lang):
    assert len(consent_text("RC5", lang)) <= 200


@pytest.mark.parametrize("lang", LANGS)
def test_share_page_sentences_verbatim(lang):
    share_text = prod("webapp.share_text")
    table = share_text.TEXT[lang]
    assert table.get("consent_label") == RC10[lang]
    assert table.get("consent_required") == RC11[lang]
    assert table.get("consent_link") == RC12[lang]


def test_bot_sentences_live_in_their_own_file():
    """Spec section 5: RC1-RC9 in renter/renter_consent_text.py, not added to renter_text.py."""
    src = (prod("renter.renter_text").__file__)
    text = open(src, encoding="utf-8").read()
    assert RC1["vi"][:40] not in text
