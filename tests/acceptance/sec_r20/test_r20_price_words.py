"""SEC-R20 group A (spec 2): a rent written in words must become listing.price, with no AI (rule parser).

Root cause (spec 1.A): intake/parser.py parse_price reads only digit-led amounts, so "mười hai triệu rưỡi" leaves
price_vnd empty; the summary card then says "Giá: còn thiếu".
"""
import pytest

from r20_harness import H7_1_17, PRICE_WORDS, bot_world, chu, listings, photo, play, run


@pytest.mark.parametrize("cid", sorted(PRICE_WORDS))
def test_rent_in_words_becomes_the_listing_price(monkeypatch, tmp_path, cid):
    text, price, bedrooms = PRICE_WORDS[cid]
    h = bot_world(monkeypatch, tmp_path)
    uid = h.broker(9200 + int(cid[-2:]), "anh")
    run(play(h, uid, [chu(text), photo(1, 1)], cid[-4:].replace("-", "")))
    rows = listings(uid)
    h.close()
    assert len(rows) == 1, f"{cid}: phép thử không đo được gì: bài + ảnh không tạo căn ({len(rows)})"
    got = rows[0]["parsed"].get("price_vnd")
    assert got == price, f"{cid}: giá viết bằng chữ phải thành {price:,}, máy đọc ra {got!r}"
    if bedrooms is not None:
        assert rows[0]["parsed"].get("bedrooms") == bedrooms, rows[0]["parsed"].get("bedrooms")


def test_phone_in_words_is_not_read_as_the_price(monkeypatch, tmp_path):
    """H7-1-23 second half: 'không chín ba năm hai hai hai tám tám tám' is a phone number, never a rent."""
    from intake import parser
    text = PRICE_WORDS["H7-1-23"][0]
    h = bot_world(monkeypatch, tmp_path)
    got = parser.parse_listing(text).get("fields", {}).get("price_vnd")
    h.close()
    assert got == 7_500_000, f"giá phải là 7.500.000 (bảy triệu rưỡi), không lấy số điện thoại: {got!r}"


def test_rent_in_words_in_the_description_raises_the_price_warning(monkeypatch, tmp_path):
    """H7-1-17: the broker set the price to 13.000.000 by hand; the description still says 'mười triệu/tháng'.
    QĐ5: warn the broker (never block).  The 9tr line alone already warns, so the check is on the 10.000.000."""
    from db import descsrc
    h = bot_world(monkeypatch, tmp_path)
    listing = {"parsed": {"price_vnd": 13_000_000, "description": H7_1_17}}
    warning = descsrc.description_price_warning(listing)
    h.close()
    assert warning and warning.get("kind") == "price_mismatch", warning
    assert 10_000_000 in warning.get("found_vnd", []), (
        f"giá chữ 'mười triệu' trong mô tả phải được đọc thành 10.000.000 khi so với giá lưu: {warning}")
