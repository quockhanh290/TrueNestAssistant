"""FINAL345: broker viewing texts never read "Căn Căn hộ ..." when the listing title already starts with "Căn"."""
from unittest import mock

from renter import renter_text


def _render(kind, **slots):
    with mock.patch("db.brokers.broker_pronoun", return_value="anh"):
        return renter_text.broker_viewing_text(kind, 1, **slots)


def test_title_starting_with_can_is_not_doubled():
    text = _render("home_rented_cancelled", home="Căn hộ 2PN Sơn Trà", at="10:00 30/11", name="Lan")
    assert text.startswith("Căn hộ 2PN Sơn Trà đã được đánh dấu «Đã thuê».")
    assert "Căn Căn" not in text
    mid = _render("home_keep_price", home="Căn hộ 2PN Sơn Trà", name="Lan")
    assert mid == "Khách Lan vẫn muốn xem căn hộ 2PN Sơn Trà với giá mới."


def test_title_without_can_keeps_the_word():
    assert _render("home_skip_price", home="2PN Sơn Trà", name="Lan") == \
        "Khách Lan đã bỏ qua căn 2PN Sơn Trà sau khi giá được cập nhật."
    assert _render("home_rented_cancelled", home="Cănteen 5", at="10:00", name="Lan").startswith("Căn Cănteen 5")


def test_renter_listing_change_title_starting_with_can_is_not_doubled():
    """Coordinator 30/11: the renter notice (RENTNOTIFY4) follows the same rule, in every template with "căn {home}"."""
    miss = renter_text.listing_changed_text("vi", "bedrooms", "Căn hộ 3PN Sơn Trà", 2, 3, bedrooms_miss=True)
    assert miss.startswith("Căn hộ 3PN Sơn Trà được cập nhật từ 2 thành 3 phòng ngủ"), miss
    over = renter_text.listing_changed_text("vi", "price", "Căn hộ 3PN Sơn Trà", 12_000_000, 15_000_000,
                                            budget=13_000_000)
    assert over.startswith("Giá căn hộ 3PN Sơn Trà đã đổi từ"), over
    for lang in ("en", "vi", "ko", "zh", "ru"):
        for change, kw in (("bedrooms", {"bedrooms_miss": True}), ("price", {"budget": 13_000_000}), ("rented", {})):
            text = renter_text.listing_changed_text(lang, change, "Căn hộ 3PN", 12_000_000, 15_000_000, **kw) \
                if change == "price" else renter_text.listing_changed_text(lang, change, "Căn hộ 3PN", 2, 3, **kw)
            assert "căn căn" not in text.casefold(), (lang, change, text)
    plain = renter_text.listing_changed_text("vi", "bedrooms", "2PN Sơn Trà", 2, 3, bedrooms_miss=True)
    assert plain.startswith("Căn 2PN Sơn Trà được cập nhật"), plain