"""SEC-R20 group A, AI layer (spec 2.4).  Marked `ai_fake`: the model answer is FAKED (listing_ai._model_answer is
replaced), no network, deterministic.  What is tested is the merge rule in ai/listing_ai.read_listing, not the model.

Root cause (spec 1.A): read_listing keeps the AI price only when _price_grounded finds it in the text, and
_money_in reads digit amounts only, so a correct AI price written in words is thrown away (listing_ai.py:768).
H7-6-06: _price_grounded also accepts a USD amount x 26.000 within 10 %, so an AI 9.100.000 ($350) beats the
VND amount the broker wrote ("9tr"); PRICEFIX (2/11) says the written VND wins.
"""
import pytest

from r20_harness import H7_6_06, PRICE_WORDS, bot_world

pytestmark = pytest.mark.ai_fake


def _read(monkeypatch, tmp_path, text, ai_price):
    from ai import listing_ai
    h = bot_world(monkeypatch, tmp_path)
    monkeypatch.setattr(listing_ai, "_model_answer", lambda _t: {"price_vnd": ai_price})
    try:
        return listing_ai.read_listing(text, photo_count=1).get("fields", {}).get("price_vnd")
    finally:
        h.close()


@pytest.mark.parametrize("cid", ["H7-1-12", "H7-1-13", "H7-1-14", "H7-1-16", "H7-1-23"])
def test_ai_price_written_in_words_is_kept(monkeypatch, tmp_path, cid):
    text, price, _ = PRICE_WORDS[cid]
    got = _read(monkeypatch, tmp_path, text, price)
    assert got == price, f"{cid}: AI đọc đúng {price:,} (giá viết chữ) nhưng bị bỏ khi đối chiếu với tin: {got!r}"


@pytest.mark.parametrize("cid", ["H7-1-12", "H7-1-16"])
def test_ai_price_not_in_the_text_is_still_refused(monkeypatch, tmp_path, cid):
    """Guard: reading words must not open the door to an invented price."""
    text, price, _ = PRICE_WORDS[cid]
    got = _read(monkeypatch, tmp_path, text, 15_000_000)
    assert got != 15_000_000, f"{cid}: giá AI bịa (15.000.000, không có trong tin) không được nhận"


def test_written_vnd_beats_ai_usd_conversion(monkeypatch, tmp_path):
    """H7-6-06: '$350 ~ 9tr/tháng' -> 9.000.000 even when the AI answers 350 x 26.000."""
    got = _read(monkeypatch, tmp_path, H7_6_06, 9_100_000)
    assert got == 9_000_000, f"USD + VND thì lấy VND (PRICEFIX): {got!r}"
