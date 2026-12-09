"""SPONSOR1 (07/12/2026) — KIỂM NGUỒN màn /v3/credit, Hồ sơ, Quản trị (mục 1, 4, 7 của
docs/research/sponsor-credit-1-spec-07-12.md). Ảnh 390px chụp riêng; tệp này chỉ khoá chữ đã duyệt + cổng CLAUDE.md.

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

V3 = os.path.join(ROOT, "webapp", "static", "v3")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def page():
    return read("webapp", "static", "v3", "pages-credit.js")


def test_route_is_registered_and_loaded():
    src = page()
    assert re.search(r"App\.route\(\s*'/credit'\s*,\s*(?:T\(\s*)?'Nạp credit quảng cáo'", src), "route /credit with its title"   # T(...) từ BROKER-EN lượt 2 (09/12)
    assert "/static/v3/pages-credit.js" in read("webapp", "static", "v3", "index.html")


def test_approved_words_are_in_the_page():
    src = page()
    for words in ("Credit không hết hạn.", "1 credit = quảng cáo 1 căn tới 1 khách đang chờ",
                  "Chuyển khoản tới", "Chọn ảnh chuyển khoản", "Chỉ 1 ảnh chụp màn hình giao dịch.",
                  "Gửi ảnh chuyển khoản", "Đã gửi ảnh chuyển khoản, chờ duyệt", "Chờ duyệt", "Chờ bên em duyệt",
                  "Credit được cộng", "Số dư hiện ở Hồ sơ, dòng Credit quảng cáo.", "Về trang chính",
                  "Chưa mở nạp credit", "Hiện TrueNest chưa mở quảng cáo căn ạ.", "Đang gửi ảnh…"):
        assert words in src, words


def test_python_and_page_share_the_words():
    from account import sponsor_text as T
    src = page()
    assert T.CLOSED_BODY == "Hiện TrueNest chưa mở quảng cáo căn ạ."
    assert T.TOPUP_INTRO == "Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {gia} ₫. Credit không hết hạn."
    assert T.SC11 == "Đã cộng {n} credit quảng cáo. Số dư: {tong}."
    assert T.SC10 == "💳 Yêu cầu nạp credit: {mg} · {so_tien} ₫ = {n} credit."
    for name in ("CLOSED_TITLE", "CLOSED_BODY", "WAIT_TITLE", "SEND_BTN", "PICK_TITLE", "PICK_SUB"):
        assert getattr(T, name) in src, name


def test_page_obeys_the_layer_rules():
    src = page()
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), "no hex colour outside tokens.css"
    for banned in ("fetch(", "window.Telegram", "location.search", "location.href", "XMLHttpRequest"):
        assert banned not in src, banned
    assert "API.credit(" in src and "API.creditTopup(" in src
    for state in ("skeleton", "errorHtml"):
        assert state in src, state
    css = [f for f in os.listdir(V3) if f.endswith(".css") and "credit" in f]
    for f in css:
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", read("webapp", "static", "v3", f)), f


def test_api_layer_has_the_two_calls():
    api = read("webapp", "static", "v2", "api2.js")
    assert re.search(r"credit:\s*function", api) and "/api/credit'" in api
    assert re.search(r"creditTopup:\s*function", api) and "/api/credit/topup?amount=" in api


def test_profile_has_the_credit_group():
    src = read("webapp", "static", "v3", "pages-settings.js")
    assert "Quảng cáo căn" in src and "Credit quảng cáo: " in src
    assert "sponsor_credit" in src and "'/credit'" in src


def test_admin_page_confirms_the_switch_with_the_python_words():
    from account import sponsor_text as T
    src = read("webapp", "static", "v3", "pages-admin3.js")
    assert "SPONSOR_ENABLED" in src
    assert T.ADMIN_CONFIRM_ON in src and T.ADMIN_CONFIRM_OFF in src
    assert "Căn tài trợ" in src, "sub-group title of mock 23"


def test_page_map_lists_the_new_screen():
    doc = read("docs", "design", "v3-page-map-2026-11-23.md")
    assert "/credit" in doc and "Nạp credit quảng cáo" in doc
