"""BROKER-KHO spec 7.1 (map tab), 7.2 (Cài đặt › Trang kho), 9 (files): the area map is premium only (it lives in
the page) and draws areas, never homes; the mini app screen is a v3 page with the approved copy; no hex colour
outside tokens.css in any new UI file; no fetch / window.Telegram / location outside api.js and the platform layer."""
import pathlib
import re

from brokerkho_harness import COPY, E, F, P, ROOT, app, open_page, world  # noqa: F401

STATIC = ROOT / "webapp" / "static"
SETTINGS_JS = STATIC / "v3" / "pages-broker-page.js"
PUBLIC_JS = STATIC / "m" / "m.js"
PUBLIC_DATA = STATIC / "m" / "m-data.js"   # the public page's only fetch/location layer (like kho-data.js)
PUBLIC_CSS = STATIC / "m" / "m.css"
NEW_UI = (SETTINGS_JS, PUBLIC_JS, PUBLIC_DATA, PUBLIC_CSS)


def _read(p):
    assert p.is_file(), f"{p.relative_to(ROOT)} chưa có (spec 9)"
    return p.read_text(encoding="utf-8")


def test_map_tab_lists_areas_with_counts_on_a_premium_page(app):
    w = app.world
    w.add("L1", P, district="Sơn Trà", ward="An Hải")
    w.add("L2", P, district="Sơn Trà", ward="An Hải")
    w.add("L3", P, district="Hải Châu", ward="Hải Châu")
    slug = open_page(app, P)
    raw = app.m(slug)[2]
    assert 'data-tab="map"' in raw and "data-map" in raw, "tab Bản đồ theo khu có trên trang premium (spec 7.1)"
    assert re.search(r'data-area="Sơn Trà"[^>]*data-count="2"', raw), "mỗi khu một dòng kèm số căn (M4)"
    assert re.search(r'data-area="Hải Châu"[^>]*data-count="1"', raw)
    assert COPY["M2"] in raw
    status, data, _r, _ = app.call("GET", f"/api/m/{slug}/areas")
    assert status == 200 and {a["name"]: a["count"] for a in data["areas"]} == {"Sơn Trà": 2, "Hải Châu": 1}, data
    for area in data["areas"]:
        assert set(area) <= {"name", "count", "lat", "lng", "radius_m"}, f"khu không mang vị trí từng căn: {area}"


def test_map_is_premium_only(app):
    w = app.world
    w.add("L1", E, district="Sơn Trà")
    slug = open_page(app, E)
    assert app.call("GET", f"/api/m/{slug}/areas")[0] == 200
    w.end_premium(E)
    status, data, _r, _ = app.call("GET", f"/api/m/{slug}/areas")
    assert status == 404 and data == {"error": "not_found"}, "hết premium: bản đồ 404 như trang (spec 6)"
    assert app.call("GET", f"/api/m/{slug}/listings")[0] == 404
    w.add("LF", F, district="Sơn Trà")
    assert app.call("GET", "/api/m/hoa-le/areas")[0] == 404, "MG free không có bản đồ"


def test_settings_screen_file_registers_the_route_and_is_loaded():
    js = _read(SETTINGS_JS)
    assert re.search(r"App\.route\('/settings/kho'", js), "màn Cài đặt › Trang kho ở route /settings/kho (spec 7.2)"
    index = (STATIC / "v3" / "index.html").read_text(encoding="utf-8")
    assert "/static/v3/pages-broker-page.js" in index, "index.html v3 phải nạp pages-broker-page.js"
    settings = (STATIC / "v3" / "pages-settings.js").read_text(encoding="utf-8")
    assert "/settings/kho" in settings, "Cài đặt có dòng C1 dẫn tới /settings/kho (2 chạm từ trang chính)"


def test_settings_screen_copy_is_verbatim():
    js = _read(SETTINGS_JS)
    for key in ("C1", "C2", "C25", "C26", "C30"):
        assert COPY[key] in js, f"màn 06 thiếu câu {key} nguyên văn (COPY.md mục F)"


def test_settings_screen_has_four_states():
    js = _read(SETTINGS_JS)
    # UI.load (ui2.js) draws loading / network error / 401 like every v3 screen (pages-settings.js:78);
    # the 402 branch shows C37 or C39 + the C38 button.
    assert "UI.load(" in js, "màn 06 dùng UI.load cho đang tải / lỗi mạng / hết phiên (CLAUDE.md B.13)"
    assert "402" in js or "tier_required" in js, "màn 06 phải xử lý MG free/hết premium (C37/C39, spec 8)"
    assert "Xem gói Premium" in js, "nút C38"


def test_no_hex_colour_outside_tokens_in_new_ui_files():
    for p in NEW_UI:
        text = _read(p)
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), f"{p.name}: có mã hex, màu chỉ đi qua tokens.css"
        if p.suffix == ".css":
            assert not re.search(r"rgba?\(", text), f"{p.name}: có rgb(), màu chỉ đi qua token"


def test_layers_no_fetch_no_telegram_no_location_in_ui_files():
    for p in (SETTINGS_JS, PUBLIC_JS):
        text = _read(p)
        for bad in ("fetch(", "window.Telegram", "location.search", "location.href ="):
            assert bad not in text, f"{p.name}: {bad!r} chỉ được ở api.js / lớp bọc nền tảng (CLAUDE.md B.8)"


def test_api_layer_has_the_broker_page_calls():
    api = (STATIC / "v2" / "api2.js").read_text(encoding="utf-8")
    assert "/api/broker-page" in api, "lớp gọi API duy nhất (api2.js) có các lời gọi trang kho (spec 3.2)"
