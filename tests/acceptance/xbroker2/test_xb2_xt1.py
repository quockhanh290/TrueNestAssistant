"""XT1 (Khanh 18/11 popup): no screen promises the house number after confirm (XB2NOADDR).

The proposing broker's screen (pages-more.js, "Đề xuất căn") and the poster's board
(pages-board.js) must not promise the house number. Static check of the shipped copy:
the sentences are the contract. Run through pytest only.

XB-09 (tgweb 19/11): the proposing screen no longer says "số nhà" at all; it states
what the poster sees (address down to the street, the house number is never shown
per XB2NOADDR / xbroker_confirm.public_title) and that name + phone open on confirm."""
import pathlib

V2 = pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2"
NEW = ("Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. "
       "Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.")


def test_proposing_screen_says_what_opens_on_confirm():
    js = (V2 / "pages-more.js").read_text(encoding="utf-8")
    assert NEW in js
    assert "và số nhà chỉ hiện" not in js


def test_proposing_screen_never_says_house_number():
    js = (V2 / "pages-more.js").read_text(encoding="utf-8")
    assert "số nhà" not in js.lower()


def test_no_v2_screen_promises_the_house_number_after_confirm():
    for path in sorted(V2.glob("*.js")):
        js = path.read_text(encoding="utf-8")
        for bad in ("số nhà chỉ hiện", "số nhà hiện với", "và số nhà chỉ",
                    "địa chỉ chi tiết chỉ mở"):
            assert bad not in js, (path.name, bad)
