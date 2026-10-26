"""GROUPC item E1: after a price edit the bot answers one line "old -> new", does
not resend the 16-line card, and writes decimal prices with a comma.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), real path bot.on_callback / bot.on_text:
  - card -> "edit:<id>:0:s:a" -> "💰 Giá thuê" (editfield:<id>:price_vnd:...) ->
    typed "10tr" = 2 taps + 1 text (plan <= 3 taps: already met);
  - the prompt is "Giá hiện tại là 9.5tr/tháng." (feat_listings.py:964, fmt_price);
  - the answer is _edit_confirm_text (feat_listings.py:1207-1209) "Em cập nhật giá
    thành 10tr/tháng rồi nhé ✓" + "\\n\\n" + the whole _detail_content card
    (feat_listings.py:1289-1299), 16 lines in the sim;
  - utils.fmt_price (utils.py:679-684) prints f"{v/1e6:g}tr" -> "9.5tr"; the mini app
    already writes "9,5 tr" (ui2.js:17-23), SMALLFIX 23/10 writes 14,5tr.
Plan E1 (e2e-sim-plan-2026-10-25.md:115), review 6.3 ("mọi giá lẻ hiện bằng dấu phẩy").
"""
import pytest

import db
import utils
from gc_harness import OWNER, XF, GCHarness, buttons, labels, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _edit_price(h, lid, typed="10tr"):
    h.tap(OWNER, f"edit:{lid}:0:s:a")
    prompt = to_user(h.tap(OWNER, f"editfield:{lid}:price_vnd:0:s:a"))
    answer = to_user(h.text(OWNER, typed))
    return prompt, answer


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_price_confirm_is_one_line_with_old_and_new_price(h):
    lid = h.listing(price_vnd=9_500_000)
    _prompt, answer = _edit_price(h, lid)
    assert answer, "no answer after the typed price"
    text = answer[-1]["text"]
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert len(lines) == 1, f"confirm must be one line, got {len(lines)}: {text!r}"
    assert "9,5tr" in text and "10tr" in text and text.index("9,5tr") < text.index("10tr"), \
        f"confirm must show old 9,5tr then new 10tr: {text!r}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_price_confirm_does_not_resend_the_card_but_offers_the_way_back(h):
    lid = h.listing(price_vnd=9_500_000)
    _prompt, answer = _edit_price(h, lid)
    text = answer[-1]["text"]
    for card_line in ("Diện tích:", "Độ đầy đủ", "Trạng thái:", "lượt xem"):
        assert card_line not in text, f"the card came back ({card_line!r}): {text!r}"
    datas = [getattr(b, "callback_data", "") or "" for b in buttons(answer[-1])]
    assert any(lid in d for d in datas), \
        f"one button must lead back to the listing: {labels(answer[-1])} {datas}"


@pytest.mark.xfail(strict=True, raises=AssertionError, reason=XF)
def test_price_prompt_and_shared_formatter_use_a_comma(h):
    lid = h.listing(price_vnd=9_500_000)
    prompt, _answer = _edit_price(h, lid)
    assert "9,5tr" in prompt[-1]["text"], f"prompt: {prompt[-1]['text']!r}"
    assert utils.fmt_price(9_500_000) == "9,5tr"
    assert utils.fmt_price(14_500_000) == "14,5tr"
    assert utils.fmt_price(12_000_000) == "12tr"
    assert utils.fmt_price(850_000) == "850.000"


def test_price_edit_saves_in_two_taps_and_one_text(h):
    """Control (green on main): the value is written and the path stays <= 3 taps."""
    lid = h.listing(price_vnd=9_500_000)
    _edit_price(h, lid)
    assert db.get_listing(lid)["parsed"]["price_vnd"] == 10_000_000


def test_price_edit_from_the_pre_save_summary_still_shows_the_summary(h):
    """Control: while confirming a new listing, an edit re-renders the summary
    (feat_listings.py:1275), which E1 must not drop."""
    import feat_listings
    src = open(feat_listings.__file__, encoding="utf-8").read()
    assert "_confirm_summary(l, pn, phone_note)" in src
