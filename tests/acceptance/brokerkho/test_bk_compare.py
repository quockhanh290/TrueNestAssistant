"""BROKERKHO-COMPARE (Khanh 04/12/2026, popup): trên /m/<tên> khách chọn vài căn rồi so sánh, như bảng so sánh của /s/.

Câu duyệt nguyên văn: «Chọn để so sánh» / "Select to compare"; nút đáy dùng lại câu /s/ «So sánh {n} căn» / "Compare {n} homes".
Căn đã chọn lưu localStorage trong lớp bọc nền tảng (m-data.js), m.js không đụng localStorage.
Bảng so sánh: /m/<tên>/so-sanh?ids=a,b — chỉ căn đang hiện trên trang, cùng cổng 404 như trang, không số trong bài,
không số nhà / tên toà, luôn noindex (trang tạo theo tham số), không tạo trang chia sẻ.
"""
import pathlib

from brokerkho_harness import E, P, POST_PHONE, Q, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
MJS = ROOT / "webapp" / "static" / "m" / "m.js"
MDATA = ROOT / "webapp" / "static" / "m" / "m-data.js"


def _cmp(app, slug, ids, query=""):
    return app.call("GET", f"/m/{slug}/so-sanh?ids={','.join(ids)}" + (f"&{query}" if query else ""))


def test_page_has_the_select_to_compare_toggle_and_compare_bar(app):
    app.world.add("L1", P)
    app.world.add("L2", P)
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert "data-cmp-toggle" in raw and "Chọn để so sánh" in raw, "nút «Chọn để so sánh» (câu Khanh duyệt 04/12)"
    assert "data-cmp-bar" in raw and 'data-tpl="So sánh {n} căn"' in raw, "nút đáy dùng lại câu /s/ «So sánh {n} căn»"
    en = app.m(slug, "lang=en")[2]
    assert "Select to compare" in en and 'data-tpl="Compare {n} homes"' in en
    js, data = MJS.read_text(encoding="utf-8"), MDATA.read_text(encoding="utf-8")
    assert "localStorage" in data and "localStorage" not in js, "lưu căn đã chọn chỉ trong lớp bọc nền tảng m-data.js"
    assert "[data-cmp-toggle]" in js and "compareUrl" in data


def test_no_compare_toggle_with_a_single_listing(app):
    app.world.add("L1", P)
    slug = open_page(app, P)
    assert "data-cmp-toggle" not in app.m(slug)[2], "một căn thì không có gì để so"


def test_compare_page_shows_the_share_compare_table(app):
    w = app.world
    w.add("L1", P, price_vnd=9_000_000)
    w.add("L2", P, price_vnd=14_000_000, area_m2=80)
    slug = open_page(app, P)
    status, _d, raw, headers = _cmp(app, slug, ["L1", "L2"])
    assert status == 200, raw[:300]
    assert 'class="card-b cmp"' in raw, "dùng đúng bảng so sánh của /s/"
    assert f'href="/m/{slug}/L1"' in raw and f'href="/m/{slug}/L2"' in raw, "chạm cột mở chi tiết căn trên /m/"
    assert f'href="/m/{slug}"' in raw, "nút quay lại về /m/<tên>"
    assert POST_PHONE not in raw
    for secret in ("12 Bạch Đằng", "Secret Tower", "Cho thuê 12"):
        assert secret not in raw, f"{secret!r}: không ghi số nhà, tên toà, bài gốc"
    assert '<meta name="robots" content="noindex">' in raw and "noindex" in headers.get("x-robots-tag", "")
    assert w.rows("SELECT COUNT(*) AS n FROM share_pages")[0]["n"] == 0, "so sánh không tạo trang chia sẻ"


def test_compare_keeps_only_listings_on_the_page_and_needs_two(app):
    w = app.world
    for lid in ("L1", "L2", "LH"):
        w.add(lid, P)
    w.add("LQ", Q)
    slug = open_page(app, P)
    open_page(app, Q)
    assert app.call("PUT", "/api/broker-page/hidden", P, {"listing_id": "LH", "hidden": True})[0] == 200
    status, _d, raw, _h = _cmp(app, slug, ["L1", "LH", "LQ", "L2", "KHONGCO"])
    assert status == 200
    assert f'href="/m/{slug}/L1"' in raw and f'href="/m/{slug}/L2"' in raw
    assert "/LH\"" not in raw and "/LQ\"" not in raw
    assert _cmp(app, slug, ["L1", "LH"])[0] == 404, "còn dưới 2 căn hợp lệ: 404 chung"
    assert _cmp(app, slug, [])[0] == 404


def test_compare_caps_at_six_listings(app):
    w = app.world
    ids = [f"L{i}" for i in range(8)]
    for lid in ids:
        w.add(lid, P)
    slug = open_page(app, P)
    status, _d, raw, _h = _cmp(app, slug, ids)
    assert status == 200
    assert raw.count('class="cmp-col"') == 6 or sum(f'href="/m/{slug}/{lid}"' in raw for lid in ids) == 6


def test_compare_404_when_premium_ended_and_english_links(app):
    w = app.world
    w.add("E1", E)
    w.add("E2", E)
    slug = open_page(app, E)
    status, _d, raw, _h = _cmp(app, slug, ["E1", "E2"], "lang=en")
    assert status == 200 and '<html lang="en"' in raw and f'href="/m/{slug}/E1?lang=en"' in raw
    w.end_premium(E)
    assert _cmp(app, slug, ["E1", "E2"])[0] == 404


def test_picking_mode_hides_the_save_heart_that_sits_on_the_picker_circle():
    """MFIX 12/12: vòng chọn (m-picking ::after, góc trên phải ảnh) và tim «Lưu» (.gl--l) nằm cùng góc nên vòng bị tim đè.
    Đang chọn để so sánh thì tim phải ẩn; ngoài chế độ chọn thì không có luật ẩn nào."""
    import re
    css = (ROOT / "webapp" / "static" / "m" / "m.css").read_text(encoding="utf-8")
    assert re.search(r"\.m-picking \.v3-lr__ph::after\{[^}]*top:4px;right:4px", css), "vòng chọn ở góc trên phải"
    from webapp import share
    assert ".gl--l{right:6px;top:6px" in share.BOOKALL_BAR_CSS, "tim .gl--l ở cùng góc: đây là chỗ chồng"
    rule = re.search(r"\.m-picking \.v3-lr__ph \.bk2-bm\{([^}]*)\}", css)
    assert rule and "display:none" in rule.group(1), "đang chọn thì ẩn tim"
    assert not re.search(r"(?<!m-picking )\.v3-lr__ph \.bk2-bm\{[^}]*display:none", css), "ngoài chế độ chọn tim vẫn hiện"
