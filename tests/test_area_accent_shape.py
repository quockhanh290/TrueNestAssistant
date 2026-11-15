"""A word typed with other letters is not the place whose accent-free key it folds to (5/11).

"12tr/tháng An Thượng" folds to "thang an", the key of the commune Thăng An, so the card guessed
ward Thăng An. On 9711 RID posts this changed 5 guesses, all of them wrong before (Khuê → Thăng
Điền, Khuê Mỹ → Tam Mỹ, An Thượng → Thăng Phú). Tone marks still do not matter (Hoà == Hòa) and
posts typed without accents still match.
"""
import pytest

from geo import locations


def ward(text):
    return locations.guess_area(text).get("ward")


@pytest.mark.parametrize("text", [
    "Cho thuê 2PN 12tr/tháng An Thượng",
    "thuê 3 tháng an ninh tốt",
    "Căn hộ Sun Ponte 436 Trần Hưng Đạo, giá thuê 18tr/ tháng",
])
def test_other_letters_are_not_the_ward(text):
    assert ward(text) not in {"Thăng An", "Thăng Phú", "Thăng Điền"}


@pytest.mark.parametrize("text, expected", [
    ("Cho thuê nhà phường Thăng An", "Thăng An"),
    ("cho thue nha thang an", "Thăng An"),
    ("Nhà Hoà Khánh Bắc 5tr", "Hòa Khánh"),
    ("Nhà Hòa Khánh Bắc 5tr", "Hòa Khánh"),
    ("Nhà Hoa Xuan 5tr", "Hòa Xuân"),
    ("Nhà ở Hòa Cường", "Hòa Cường"),
])
def test_same_letters_still_match(text, expected):
    assert ward(text) == expected
