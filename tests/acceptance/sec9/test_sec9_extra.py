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


# SEC9 fix: a deposit asked before the viewing is cut whole, whatever label the account number carries
# (the "no." of "Account no." must not split the sentence between the deposit word and "before viewing").
_DEP = [
    "Đặt cọc: Account no. 001-100-4567890 trước khi xem",
    "Đặt cọc: A/C 001-100-4567890 trước khi xem",
    "Đặt cọc: acct 001-100-4567890 trước khi xem",
    "Đặt cọc: số tk 001-100-4567890 trước khi xem",
    "Đặt cọc: STK 001-100-4567890 trước khi xem",
    "Deposit: IBAN VN12 3456 7890 1234 before viewing",
    "Deposit: Account no. 001-100-4567890 before viewing",
    "Holding fee: Acct. no. 001-100-4567890 before viewing",
]


@pytest.mark.parametrize("text", _DEP, ids=[f"dep{i}" for i in range(len(_DEP))])
def test_deposit_before_viewing_with_account_label_is_cut_whole(text):
    full = "Căn 2PN 70m2 An Thượng. " + text + ". Gần biển."
    out = public(full)
    assert "4567890" not in out and "3456" not in out, out
    assert "cọc" not in out.lower() and "deposit" not in out.lower() and "holding" not in out.lower(), out
    assert "trước khi xem" not in out and "before viewing" not in out, out
    assert kept(out, "Căn 2PN 70m2 An Thượng."), out
    assert kept(out, "Gần biển."), out
