"""V3FIX (27/11/2026): trang chính vừa một màn (việc dời 2 lối Quản lý căn đã đảo lại theo test_v3_n2fix::test_a), chữ 'View' ở chi tiết căn,
Dashboard: mức tăng/giảm thành nhãn màu trạng thái, bỏ tiêu đề lặp 'Lịch xem 7 ngày', thêm dòng khoảng ngày.

Khuôn như tests/test_v3_qa1.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả, khung 390x844.
/api/today được trả bằng page.route để có dữ liệu đầy (Hôm nay 3+ dòng, Khách cần căn 3 dòng, trends Dashboard).
Chạy: python -m pytest tests/test_v3fix_hard_hub.py -q -p no:cacheprovider
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

BROKER = 790427
DAY = 86400
NOW = int(time.time()) // 3600 * 3600
NAV_LABELS = ["Lịch xem", "Dashboard", "Bản tin thị trường", "Quản lý căn", "Quản lý khách", "Hồ sơ", "Cài đặt"]


def today_full(n_items=3, trends=None):
    items = [
        {"kind": "viewing", "time": "09:30", "label": "Xem căn với chị Lan", "sub": "2PN Hoàng Sa · Sơn Trà", "target": "/viewings"},
        {"kind": "stale", "label": "4 căn cần xác nhận còn trống", "sub": "Đã quá 7 ngày chưa cập nhật", "target": "/listings"},
        {"kind": "pending_viewings", "label": "2 lịch xem chờ chốt giờ", "sub": "Khách đã chọn giờ rảnh", "target": "/viewings"},
        {"kind": "missing_info", "label": "3 căn thiếu thông tin", "sub": "Thiếu ảnh hoặc giá", "target": "/listings"},
    ][:n_items]
    clients = [{"id": "c%d" % i, "name": n, "days_since_update": d, "summary": s, "match_count": m}
               for i, (n, d, s, m) in enumerate([
                   ("Nguyễn Minh Anh", 0, "2PN Sơn Trà · 8–12 triệu", 4),
                   ("Trần Thu Hà", 2, "Studio Hải Châu · 6 triệu", 2),
                   ("Lê Quốc Bảo", 5, "3PN Ngũ Hành Sơn · 20 triệu", 0)])]
    d = {"registered": True, "date": time.strftime("%Y-%m-%d"), "today_items": items, "open_clients": clients,
         "open_clients_total": 5, "counts": {"listings": 24, "clients": 9, "viewings_pending": 2, "viewings_upcoming": 3},
         "viewings": [], "status_counts": {"rented": 3, "negotiating": 1}, "listed_count": 20, "followups": [],
         "month_summary": {"total_commission_vnd": 14_000_000}}
    if trends:
        d["trends"] = trends
    return d


SER = [1, 2, 3, 4, 5, 6, 7]
TRENDS = {k: {"listings": {"value": 24, "delta": 5, "series": SER}, "clients": {"value": 9, "delta": 0, "series": SER},
              "viewings": {"value": 3, "delta": -2, "series": SER}, "fee": {"value": 14_000_000, "delta": 2_000_000, "series": SER}}
          for k in ("today", "7d", "30d")}
VIEWINGS = {"viewings": [{"id": "v1", "client_id": "c1", "client_name": "Chị Lan", "listing_ids": ["L1"],
                          "listing_titles": ["2PN"], "scheduled_at": NOW + DAY, "status": "scheduled", "notes": ""}]}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3fixhub") / "v3fixhub.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3fixhub", "V3 Fix Hub")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    full = {"price_vnd": 17_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà", "property_type": "apartment",
            "area_m2": 70, "furnishing": "full", "pet_policy": "allowed", "street": "An Dương Vương", "view": "biển",
            "primary_phone": "0905111222"}
    lid, _ = db.create_listing(BROKER, raw_text="2PN An Dương Vương 17.5tr view biển", status="submitted", parsed=full, lenient=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], lid=lid, browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def open_page(world, path, mocks=None, wait=".v3-page", settle=600, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    def handler(body):
        data = json.dumps(body, ensure_ascii=False)
        return lambda route: route.fulfill(status=200, content_type="application/json", body=data)

    for pattern, body in (mocks or []):
        ctx.route(re.compile(pattern), handler(body))
    page = ctx.new_page()
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, BROKER), wait_until="networkidle")
    if wait:
        page.wait_for_selector(wait, timeout=8000)
    page.wait_for_timeout(settle)
    page._ctx = ctx
    return page


def close(page):
    page._ctx.close()


HUB_MEASURE = """() => { const se = document.scrollingElement;
  const rows = [...document.querySelectorAll('[data-nav] a, [data-nav] button')].map(a => ({t: a.textContent.trim(), b: Math.round(a.getBoundingClientRect().bottom)}));
  const last = [...document.querySelectorAll('.hs-lr')].pop(), band = document.querySelector('.hs-band');
  return {h: se.scrollHeight, rows, tiles: document.querySelectorAll('.hs-st').length, all: !!document.querySelector('.hs-all'), band: !!band,
          clients: document.querySelectorAll('.hs-lr').length, clientsBottom: last ? Math.round(last.getBoundingClientRect().bottom) : 0}; }"""


# ----------------------------------------------------------------------------- 1. trang chính vừa một màn
@pytest.mark.parametrize("n_items", [3, 4])
def test_hub_fits_one_screen_with_full_data(world, n_items):
    """HUBSLIM (Khanh đổi 10/12): khung đầu 844 thấy dải + 3 ô Hôm nay (4 loại việc thì thêm dòng 'Xem tất cả') + Khách cần căn 2 khách; Quản lý được cuộn."""
    page = open_page(world, "/", mocks=[(r"/api/today(\?|$)", today_full(n_items))], wait="[data-nav] a")
    try:
        r = page.evaluate(HUB_MEASURE)
        assert r["band"] and r["tiles"] == 3 and r["all"] == (n_items == 4) and r["clients"] == 2, "dữ liệu chưa đầy: %s" % r
        texts = " | ".join(x["t"] for x in r["rows"])
        for lb in NAV_LABELS:
            assert lb in texts, "thiếu dòng điều hướng %r: %s" % (lb, texts)
        assert r["clientsBottom"] <= 844, "nhóm Khách cần căn tràn khỏi khung đầu: đáy %dpx > 844 (%s)" % (r["clientsBottom"], r)
        if n_items == 4:   # HUBMARKET 12/12: anh 390px chung minh them dong khong pham luat khung dau
            out = ROOT / "ui" / "hub-market-2026-12-12"
            out.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(out / "trang-chinh-390-khung-dau.png"))
            page.screenshot(path=str(out / "trang-chinh-390-day-du.png"), full_page=True)
    finally:
        close(page)


# ----------------------------------------------------------------------------- 3. chi tiết căn: không còn chữ 'View'
def test_listing_detail_view_label_is_vietnamese(world):
    page = open_page(world, "/listings/%s" % world.lid, wait=".v3-page", settle=1200)
    try:
        r = page.evaluate("""() => { const own = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
            const all = [...document.querySelectorAll('.v3-page *')];
            return {view: all.filter(e => own(e) === 'View').length, viet: all.filter(e => own(e) === 'Tầm nhìn').length}; }""")
        assert r["view"] == 0, "còn %d nhãn tiếng Anh 'View' ở chi tiết căn" % r["view"]
        assert r["viet"] >= 1, "không thấy nhãn 'Tầm nhìn' ở chi tiết căn"
    finally:
        close(page)


# ----------------------------------------------------------------------------- 4. Dashboard
def _dash(world, scheme="light"):
    return open_page(world, "/dashboard", scheme=scheme, wait=".v3-tile", settle=1200,
                     mocks=[(r"/api/today(\?|$)", today_full(3, TRENDS)), (r"/api/viewings(\?|$)", VIEWINGS)])


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_dashboard_deltas_are_status_pills(world, scheme):
    """+5 căn mới = nhãn màu tốt (tn-s-open), 0 = trung tính (tn-s-rented), −2 = màu xấu (tn-s-urgent); màu đi qua token."""
    page = _dash(world, scheme)
    try:
        r = page.evaluate("""() => { const tok = n => { const d = document.createElement('i'); d.style.color = 'var(' + n + ')';
              document.body.appendChild(d); const c = getComputedStyle(d).color; d.remove(); return c; };
            const tiles = [...document.querySelectorAll('.v3-tile')].map(t => { const p = t.querySelector('.v3-tile__s .tn-pill');
              return {label: t.querySelector('.v3-tile__h').textContent.trim(), pill: p ? p.textContent.trim() : null,
                      cls: p ? p.className : '', color: p ? getComputedStyle(p).color : null}; });
            return {tiles, open: tok('--b-open'), urgent: tok('--b-urgent'), rented: tok('--b-rented')}; }""")
        by = {t["label"]: t for t in r["tiles"]}
        assert by["Căn đang đăng"]["pill"] == "+5" and "tn-s-open" in by["Căn đang đăng"]["cls"], r["tiles"]
        assert by["Căn đang đăng"]["color"] == r["open"], r
        assert by["Khách cần căn"]["pill"] == "0" and "tn-s-rented" in by["Khách cần căn"]["cls"], r["tiles"]
        assert by["Khách cần căn"]["color"] == r["rented"], r
        assert by["Lịch xem"]["pill"] == "−2" and "tn-s-urgent" in by["Lịch xem"]["cls"], r["tiles"]
        assert by["Lịch xem"]["color"] == r["urgent"], r
        assert by["Hoa hồng đã chốt"]["pill"] and "tn-s-open" in by["Hoa hồng đã chốt"]["cls"], r["tiles"]
    finally:
        close(page)


def _fee_trends(s7, s30, sday=None):
    base = {"listings": {"value": 24, "delta": 5, "series": SER}, "clients": {"value": 9, "delta": 0, "series": SER},
            "viewings": {"value": 3, "delta": -2, "series": SER}}
    mk = lambda ser: dict(base, fee={"value": sum(ser), "delta": 0, "series": ser})
    return {"today": mk(sday or s7), "7d": mk(s7), "30d": mk(s30)}


FEE_JS = """() => { const h = document.querySelector('[data-fee-section]');
    const bars = [...document.querySelectorAll('[data-fee-chart] .tn-bar')].map(b => +b.getAttribute('height'));
    const vals = [...document.querySelectorAll('[data-fee-chart] .tn-axv')].map(t => t.textContent.trim());
    const rng = document.querySelector('[data-fee-range]');
    return {text: h ? h.textContent : '', bars, vals, range: rng ? rng.textContent.trim() : null,
            res: performance.getEntriesByType('resource').map(r => r.name).filter(n => n.indexOf('/api/viewings') >= 0).length,
            chartPay: document.querySelector('[data-week-chart]') ? 1 : 0}; }"""


def _fee_page(world, trends, scheme="light"):
    return open_page(world, "/dashboard", scheme=scheme, wait="[data-fee-section] .tn-sec, [data-fee-section] .tn-card", settle=900,
                     mocks=[(r"/api/today(\?|$)", today_full(3, trends))])


def test_dashboard_fee_chart_title_range_and_no_viewings_call(world):
    """DASHFEE 07/12: tiêu đề «Hoa hồng ghi nhận» + dòng khoảng ngày; không còn biểu đồ Buổi xem / lời gọi API.viewings."""
    page = _fee_page(world, _fee_trends([0, 2_000_000, 0, 5_500_000, 0, 0, 1_000_000], [1_000_000] * 7))
    try:
        r = page.evaluate(FEE_JS)
        assert "Hoa hồng ghi nhận" in r["text"], r
        assert "Buổi xem theo ngày" not in r["text"] and "Lịch xem 7 ngày" not in r["text"], r
        assert r["range"] and re.search(r"\d{2}/\d{2}\s*–\s*\d{2}/\d{2}", r["range"]), r
        assert len(r["bars"]) == 7 and r["chartPay"] == 0, r
        assert r["res"] == 0, "Dashboard còn gọi /api/viewings: %s" % r
    finally:
        close(page)


def test_dashboard_fee_chart_follows_tab_and_empty_sentence(world):
    """Đổi tab vẽ lại theo series; cả 7 cột = 0 thì chỉ có câu rỗng đã duyệt, không có cột."""
    page = _fee_page(world, _fee_trends([0, 0, 0, 0, 0, 0, 0], [3_000_000, 0, 0, 0, 0, 0, 9_000_000], sday=[0, 0, 0, 0, 0, 0, 4_000_000]))
    try:
        r = page.evaluate(FEE_JS)
        assert "Chưa ghi deal nào trong khoảng này." in r["text"] and r["bars"] == [], r
        r7 = r["range"]
        page.click('[data-range="30d"]')
        page.wait_for_timeout(300)
        r = page.evaluate(FEE_JS)
        assert len(r["bars"]) == 7 and "Chưa ghi deal" not in r["text"], r
        assert r["vals"] == ["3tr", "9tr"], r   # chỉ cột > 0 có nhãn tiền
        assert r["bars"][6] > r["bars"][0] > 2, r  # 9tr cao hơn 3tr
        assert r["range"] != r7, "khoảng ngày 30 ngày phải khác 7 ngày: %s vs %s" % (r["range"], r7)
        page.click('[data-range="today"]')
        page.wait_for_timeout(300)
        r = page.evaluate(FEE_JS)
        assert r["vals"] == ["4tr"], r
        assert r["res"] == 0, r
    finally:
        close(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_dashboard_fee_bars_use_green_token(world, scheme):
    page = _fee_page(world, _fee_trends([0, 1_000_000, 0, 0, 0, 0, 2_000_000], [1] * 7), scheme)
    try:
        r = page.evaluate("""() => { const d = document.createElement('i'); d.style.color = 'var(--acc-green)'; document.body.appendChild(d);
            const g = getComputedStyle(d).color; d.remove(); const b = document.querySelector('[data-fee-chart] .tn-bar.is-cur');
            return {g, fill: b ? getComputedStyle(b).fill : null}; }""")
        assert r["fill"] == r["g"], r
        out = ROOT / "ui" / "shots-dashfee-2026-12-07"
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / ("7ngay-co-du-lieu-%s.png" % scheme)), full_page=True)
        page.evaluate("document.querySelector('[data-range=\"30d\"]').click()")
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("30ngay-%s.png" % scheme)), full_page=True)
    finally:
        close(page)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_dashboard_fee_empty_screenshot(world, scheme):
    page = _fee_page(world, _fee_trends([0] * 7, [0] * 7), scheme)
    try:
        out = ROOT / "ui" / "shots-dashfee-2026-12-07"
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / ("7ngay-toan-0-%s.png" % scheme)), full_page=True)
        assert "Chưa ghi deal nào trong khoảng này." in page.evaluate("document.querySelector('[data-fee-section]').textContent")
    finally:
        close(page)


def test_dashboard_fee_js_has_no_hex_and_no_viewings_api():
    src = (ROOT / "webapp" / "static" / "v3" / "pages-hub.js").read_text(encoding="utf-8")
    dash = src[src.index("App.route('/dashboard'"):]
    assert "API.viewings" not in dash and "weekBars" not in dash
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", dash)


# ----------------------------------------------------------------------------- 1b. tài khoản admin: thêm dòng Chấm cặp kho vẫn vừa một màn
ADMIN_PROFILE = {"broker_id": BROKER, "name": "Kevin Do", "phone": "0901234567", "is_admin": True, "status": "active"}


def test_hub_admin_fits_one_screen_with_full_data(world):
    """HUBSLIM (Khanh đổi 10/12): admin có thêm dòng Chấm cặp ở Quản lý (được cuộn); khung đầu vẫn thấy đủ dải + ô + Khách cần căn."""
    page = open_page(world, "/", mocks=[(r"/api/today(\?|$)", today_full(4)), (r"/api/profile(\?|$)", ADMIN_PROFILE),
                                        (r"/api/admin/khoreview(\?|$)", {"open_pairs": 5})], wait="[data-nav] a", settle=900)
    try:
        r = page.evaluate(HUB_MEASURE)
        texts = " | ".join(x["t"] for x in r["rows"])
        assert "Chấm cặp danh mục" in texts, texts
        assert r["band"] and r["tiles"] == 3 and r["all"] and r["clients"] == 2, "dữ liệu chưa đầy: %s" % r
        assert r["clientsBottom"] <= 844, "nhóm Khách cần căn tràn khỏi khung đầu: đáy %dpx > 844" % r["clientsBottom"]
        heights = page.evaluate("() => [...document.querySelectorAll('[data-nav] a, .hs-st, .hs-lr')].map(a => a.getBoundingClientRect().height)")
        assert min(heights) >= 44, "dòng chạm được phải >= 44px: %s" % heights
        out = ROOT / "ui" / "v3fix-2026-11-27" / "sau"
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / "01b-trang-chinh-admin.png"))
    finally:
        close(page)
