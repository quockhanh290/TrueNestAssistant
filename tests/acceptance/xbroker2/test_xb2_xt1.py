"""XT1 (Khanh 18/11 popup): no screen promises the house number after confirm (XB2NOADDR).

The proposing broker's screen (pages-more.js, "Đề xuất căn") and the poster's board
(pages-board.js) must say the house number never shows. Static check of the shipped copy:
the sentences are the contract. Run through pytest only."""
import pathlib

V2 = pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2"
NEW = ("Người đăng thấy ảnh, giá, thông số của căn. Tên và số điện thoại chỉ hiện khi người đăng "
       "xác nhận căn này; số nhà không bao giờ hiện.")


def test_proposing_screen_says_the_house_number_never_shows():
    js = (V2 / "pages-more.js").read_text(encoding="utf-8")
    assert NEW in js
    assert "và số nhà chỉ hiện" not in js


def test_no_v2_screen_promises_the_house_number_after_confirm():
    for path in sorted(V2.glob("*.js")):
        js = path.read_text(encoding="utf-8")
        for bad in ("số nhà chỉ hiện", "số nhà hiện với", "và số nhà chỉ"):
            assert bad not in js, (path.name, bad)
