"""V3FIX 27/11/2026 (lượt "hard more"): chữ Việt, gói nâng cấp, chấm Xem thử, Ghi hoa hồng 2 chạm, bốn trạng thái Lịch xem / Yêu cầu đang tìm.

Khuôn như tests/test_v3_qa1.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật (playwright), Telegram giả, khung 390x844.
API cần dữ liệu cố định trả bằng page.route; lỗi mạng = route.abort(), hết phiên = 401.
Chạy: python -m pytest tests/test_v3fix_hard_more.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_qa1 import ev, open_page, close, DEALS, DEAL1, DAY

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790423
NOW = int(time.time()) // 3600 * 3600


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3fixhm") / "v3fixhm.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3fixhm", "V3 Fix")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    db.create_client(BROKER, name="Nguyễn Minh Anh", phone="0912345678",
                     requirements={"min_price": 8_000_000, "max_price": 22_000_000, "district": "Sơn Trà", "bedrooms": 2})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, posts=[])
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def page_text(page):
    return page.evaluate("() => (document.querySelector('.v3-page') || document.body).innerText")


# ------------------------------------------------------------------------------------------ 1. chữ "broker" / "deal"
def test_notifications_say_moi_gioi_not_broker(world):
    page = open_page(world, "/profile/notifications")
    try:
        t = page_text(page)
        assert "môi giới khác khớp" in t, t[:600]
        assert "broker" not in t.lower(), t[:600]
    finally:
        close(page)


UPG_TRIALS = {"xbroker_match": {"remaining": 2, "limit": 3}}


def premium(transfer):
    return {"tier": "free", "tier_expires_at": None, "pending": None, "trials": UPG_TRIALS, "trial_available": True,
            "plans": [{"tier": "free", "price_vnd": 0, "benefits_vi": ["Không giới hạn số tin"], "transfer_info": transfer},
                      {"tier": "premium", "price_vnd": 299_000, "benefits_vi": ["Thông báo căn mới khớp khách"], "transfer_info": transfer}]}


def test_upgrade_says_lien_ket_moi_gioi(world):
    page = open_page(world, "/profile/upgrade", mocks=[(r"/api/premium/status", 200, premium("VCB 0123"))])
    try:
        t = page_text(page)
        assert "Liên môi giới" in t and "broker" not in t.lower(), t[:800]
    finally:
        close(page)


def test_deals_list_and_detail_use_giao_dich(world):
    page = open_page(world, "/deals", mocks=[(r"/api/deals", 200, DEALS)])
    try:
        t = page_text(page)
        assert "2 giao dịch" in t, t[:800]
        # Khanh 27/11 (theo quyết định mới nhất): cả nhãn ô cũng thành "Giao dịch", không còn chữ "deal" nào.
        assert not re.findall(r"\bdeal\b", t, re.I), t[:800]
    finally:
        close(page)
    page = open_page(world, "/deals/d1", mocks=[(r"/api/deals", 200, DEALS)])
    try:
        t = page_text(page)
        assert "Thông tin giao dịch" in t, t[:800]
        assert page.inner_text("[data-delete]").strip() == "Xóa giao dịch"
        assert not re.findall(r"\bdeal\b", t, re.I), t[:800]
    finally:
        close(page)
    paid = dict(DEALS, closed=[dict(DEAL1, can_edit=False, paid=True)], negotiating=[])
    page = open_page(world, "/deals/d1", mocks=[(r"/api/deals", 200, paid)])
    try:
        t = page_text(page)
        assert "Giao dịch này đã trả phí giới thiệu" in t and not re.findall(r"\bdeal\b", t, re.I), t[:800]
    finally:
        close(page)


# ------------------------------------------------------------------------------------------ 2. gói nâng cấp
def test_upgrade_hides_unset_transfer_info(world):
    page = open_page(world, "/profile/upgrade", mocks=[(r"/api/premium/status", 200, premium("Chưa cài thông tin chuyển khoản"))])
    try:
        t = page_text(page)
        assert "Chưa cài" not in t, t[:800]
        assert not page.query_selector(".tn-plan__bank")
    finally:
        close(page)
    page = open_page(world, "/profile/upgrade", mocks=[(r"/api/premium/status", 200, premium("VCB 0123"))])
    try:
        assert "VCB 0123" in page.inner_text(".tn-plan__bank"), "thông tin chuyển khoản thật vẫn phải hiện"
    finally:
        close(page)


def test_upgrade_bottom_buttons_one_line_each_at_390(world):
    page = open_page(world, "/profile/upgrade", mocks=[(r"/api/premium/status", 200, premium("VCB 0123"))])
    try:
        res = ev(page, """const bs = [...document.querySelectorAll('.v3-bbtn')].filter(vis);
          return bs.map(b => ({t: b.innerText.trim(), lines: textLines(b), r: rect(b).r}));""")
        assert len(res) == 2, res
        assert all(b["lines"] == 1 for b in res), "mỗi nút đáy một dòng ở 390px: %s" % res
        assert all(b["r"] <= 390 for b in res), res
        assert res[0]["t"].startswith("Nâng cấp"), res
    finally:
        close(page)


# ------------------------------------------------------------------------------------------ 4. chấm Xem thử ở Cài đặt
RENTED = {"items": [{"id": "L9", "status": "rented", "price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà",
                     "title": "2PN Hoàng Sa", "photos": []}], "total": 1}


def test_settings_preview_dot_uses_status_colour(world):
    page = open_page(world, "/settings", mocks=[(r"/api/listings(\?|$)", 200, RENTED)])
    try:
        page.wait_for_selector(".v3-prev .v3-dot", timeout=5000)
        res = ev(page, """const d = document.querySelector('.v3-prev .v3-dot');
          return {cls: d.className, bg: getComputedStyle(d).backgroundColor, rented: tok('--b-rented').bg, open: tok('--b-open').bg};""")
        assert "v3-dot--rented" in res["cls"], res
        assert res["bg"] == res["rented"] and res["bg"] != res["open"], res
    finally:
        close(page)


# ------------------------------------------------------------------------------------------ 5. Ghi hoa hồng 2 chạm
def test_clients_has_record_commission_next_to_add_client(world):
    page = open_page(world, "/clients")
    try:
        page.wait_for_selector('.v3-count a[data-go="/clients/new"]', timeout=5000)
        res = ev(page, """const a = document.querySelector('.v3-count a[data-go="/deals/new"]'), b = document.querySelector('.v3-count a[data-go="/clients/new"]');
          if (!a) return null;
          const cnt = document.querySelector('.v3-count > span');
          const tl = e => { const tn = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()); const rg = document.createRange();
            return new Set(tn.flatMap(n => { rg.selectNodeContents(n); return [...rg.getClientRects()].map(r => Math.round(r.top)); })).size; };
          return {t: a.innerText.trim(), ca: a.className, cb: b.className, ta: rect(a).t, tb: rect(b).t, ha: rect(a).h, hb: rect(b).h,
                  ra: rect(a).r, rb: rect(b).r, la: tl(a), lb: tl(b), lc: textLines(cnt), vis: vis(a)};""")
        assert res, "thiếu nút Ghi nhận giao dịch ở màn Quản lý khách"
        assert res["t"] == "Ghi nhận giao dịch" and res["ca"] == res["cb"] and res["vis"], res
        assert abs(res["ta"] - res["tb"]) <= 2 and abs(res["ha"] - res["hb"]) <= 2 and max(res["ra"], res["rb"]) <= 390, repr(sorted(res.items()))
        assert res["la"] == res["lb"] == res["lc"] == 1, res
        assert not page.query_selector(".v3-bottombar"), "không thêm thanh đáy"
    finally:
        close(page)


# ------------------------------------------------------------------------------------------ 6. bốn trạng thái
def head_visible(page):
    return ev(page, "return [...document.querySelectorAll('.v3-vwhead a[data-go=\"/viewings/new\"]')].some(vis);")


@pytest.mark.parametrize("status", ["abort", 401])
def test_viewings_add_button_hidden_on_error_and_expired(world, status):
    page = open_page(world, "/viewings", mocks=[(r"/api/viewings", status, {"error": "unauthorized"})])
    try:
        assert not head_visible(page), "lỗi mạng / 401 thì không có nút + Đặt lịch ở đầu trang"
    finally:
        close(page)


@pytest.mark.parametrize("data", [{"viewings": [], "awaiting_feedback": []},
                                  {"viewings": [{"id": "v2", "client_id": "c1", "client_name": "Chị Lan", "listing_ids": ["L1"],
                                                 "listing_titles": ["2PN"], "scheduled_at": NOW + DAY, "status": "scheduled",
                                                 "status_vi": "Đã hẹn", "notes": ""}], "awaiting_feedback": []}],
                         ids=["empty", "data"])
def test_viewings_add_button_shown_when_loaded(world, data):
    page = open_page(world, "/viewings", mocks=[(r"/api/viewings", 200, data)])
    try:
        if data["viewings"]:
            assert head_visible(page), "có lịch thì có nút + Đặt lịch ở đầu trang"
        else:   # DUPBTN 07/12: rỗng thì chỉ khối rỗng giữ nút, nút đầu trang ẩn (tránh hai nút cùng việc)
            assert not head_visible(page), "rỗng thì nút đầu trang ẩn"
            assert ev(page, "return [...document.querySelectorAll('a[data-go=\"/viewings/new\"]')].some(vis);"), "khối rỗng còn nút Đặt lịch"
    finally:
        close(page)


@pytest.mark.parametrize("status", ["abort", 401])
def test_xbroker_counts_not_shown_without_data(world, status):
    page = open_page(world, "/xbroker", mocks=[(r"/api/xbroker", status, {"error": "unauthorized"})])
    try:
        tabs = ev(page, "return [...document.querySelectorAll('[data-xb-tab]')].map(b => b.innerText.trim());")
        assert not tabs or not any(re.search(r"\d", t) for t in tabs), tabs
    finally:
        close(page)


def test_xbroker_empty_mine_has_way_to_post(world):
    page = open_page(world, "/xbroker", mocks=[(r"/api/xbroker/mine", 200, {"requests": []}),
                                               (r"/api/xbroker(\?|$)", 200, {"requests": []})])
    try:
        tabs = ev(page, "return [...document.querySelectorAll('[data-xb-tab]')].map(b => b.innerText.trim());")
        assert tabs == ["Tôi gửi 0", "Gửi tới tôi 0"], tabs
        a = page.query_selector('[data-xb-panel="mine"] a[data-go="/clients"]')
        assert a and a.is_visible(), "rỗng thì có nút dẫn tới danh sách khách để đăng tìm liên môi giới"
    finally:
        close(page)

