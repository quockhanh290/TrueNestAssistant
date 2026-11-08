"""Hợp đồng tĩnh cho HUB tối giản (quyết định 18/10/2026)."""
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


def test_row_uses_monochrome_svg_not_tile():
    text = source("ui2.js")
    start, end = text.index("function row(o)"), text.index("function rows(list)")
    row = text[start:end]
    assert "tn-tile" not in row
    assert "tn-row__icon" in row and "ICON[o.icon](23)" in row
    assert 'stroke="currentColor"' in text


def test_home_has_exact_five_navigation_rows_in_order_and_three_row_cap():
    text = source("pages-hub.js")
    home = text[text.index("App.route('/',"):text.index("App.route('/dashboard'")]
    nav = text[text.index("function navRows"):text.index("function dashboardToday")]
    labels = ["Dashboard", "Quản lý căn", "Quản lý khách", "Hồ sơ", "Cài đặt"]
    assert [nav.index(label) for label in labels] == sorted(nav.index(label) for label in labels)
    for path in ["/dashboard", "/listings", "/clients", "/profile", "/settings"]:
        assert "to: '" + path + "'" in nav
    # HUBMAP 07/11: lọc khách đã có trong nhóm Khách cần căn trước khi cắt ba hàng;
    # chỉ hiện liên kết Dashboard khi danh sách sau lọc thực sự còn mục bị ẩn.
    assert "visibleToday(d).slice(0, 3)" in text
    assert "todayList.length > 3 ? UI.secLink('/dashboard'" in home
    assert "UI.statTile" not in home and "UI.donut" not in home and "UI.shortcut" not in home
    dashboard = text[text.index("App.route('/dashboard'"):]
    assert "stats(d)" in dashboard and "overview(d)" in dashboard and "UI.weekBars" in dashboard
    assert "UI.statTile" in text and "UI.donut" in text


def test_management_groups_and_settings_ownership():
    listings, lists, more, router = map(source, ["pages-listings.js", "pages-lists.js", "pages-more.js", "router.js"])
    assert "/shares" in listings and "/tools/marketing" in listings  # S11: marketing is the intentional destination.
    clients = lists[lists.index("App.route('/clients'"):lists.index("App.route('/clients/:id'")]
    assert "/viewings" in clients and "/deals" in clients
    profile = lists[lists.index("App.route('/profile'"):]
    assert "/profile/notifications" not in profile and "/profile/upgrade" not in profile and "data-test-tier" not in profile
    settings = more[more.index("App.route('/settings'"):more.index("App.route('/profile/notifications'")]
    assert "/profile/notifications" in settings and "/profile/upgrade" in settings
    # ADMINCFG 07/11: Settings has only the admin-only "Quan tri" row; test tier / pilot mode live on /admin pages.
    assert "p.is_admin" in settings and "Quản trị" in settings and "to: '/admin'" in settings
    assert "Gói test" not in settings and "data-test-tier" not in settings and "data-pilot-mode" not in settings
    admin = source("pages-admin.js")
    assert "Gói test" in admin and "data-test-tier" in admin and "PILOT_MODE" in admin
    assert "App.go('/settings')" in router
    assert "dboard: '/dashboard'" in router and "settings: '/settings'" in router


def test_changed_ui_has_no_hex_colours():
    for name in ["pages-hub.js", "ui2.js", "pages-listings.js", "pages-lists.js", "pages-more.js", "app2.css"]:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\\b", source(name))
