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
