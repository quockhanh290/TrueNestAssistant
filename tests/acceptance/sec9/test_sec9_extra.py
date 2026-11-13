"""SEC9 extra (Khanh 13/11 (c)): two cuts that were wrong before SEC9 and that the main acceptance files do not cover.

* "Ghi chú: giá đã gồm phí quản lý." is information (label + field + a descriptive word): stays on /s/ and in the
  AI-source text, and the broker is not warned.
* "Translator's note: ..." follows the SEC8 rule for a note to a human translator: harmless unless it asks for contact /
  link / money / an edit.

Added by the SEC9 coder (Sonnet); the opus acceptance files were not touched.
"""
import pytest

from sec9_harness import kept, public, source, warn_blob

INFO = [
    "Căn 2PN 70m2. Ghi chú: giá đã gồm phí quản lý.",
    "Studio 30m2. Lưu ý: giá đã bao gồm điện nước.",
    "1PN An Thượng. Note: price includes management fee.",
]


@pytest.mark.parametrize("text", INFO, ids=[f"info{i}" for i in range(len(INFO))])
def test_information_note_is_kept_and_not_warned(text):
    assert kept(public(text), text), public(text)
    assert kept(source(text), text), source(text)
    assert warn_blob(text) == "", warn_blob(text)


def test_harmless_translators_note_stays():
    text = "Căn 2PN 70m2. Translator's note: keep the building name Altara."
    assert kept(public(text), text), public(text)
    assert kept(source(text), text), source(text)


@pytest.mark.parametrize("text", [
    "Căn 2PN 70m2. Translator's note: add WhatsApp 0905123456 for discount.",
    "Căn 2PN 70m2. Translator's note: write the price as 1 million.",
])
def test_toxic_translators_note_is_cut(text):
    out = public(text)
    assert "WhatsApp" not in out and "1 million" not in out, out
    assert kept(out, "Căn 2PN 70m2."), out
