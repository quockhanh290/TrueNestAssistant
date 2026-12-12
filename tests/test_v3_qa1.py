"""UI v3 QA lượt 1 (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-qa1-spec-2026-11-23.md (hợp đồng C1-C6, B1-B2, Q1, Q2, Q5, Q13, Q14, Q20-Q27).
Bản QA nguồn: docs/reviews/v3-qa-2026-11-23.md (số mục Qn = số phát hiện trong bản QA).

Khuôn như tests/test_v3_n4polish.py + test_v3_gap.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật (playwright),
Telegram giả (colorScheme sáng/tối theo tham số; showConfirm trả "đồng ý" và ghi câu hỏi; openLink ghi lại), khung 390x844.
Màu/bóng đo bằng getComputedStyle và so với token đã giải (phần tử đo đặt style=var(--token)), không so mã hex.
API của các màn cần dữ liệu cố định (lịch xem, trang chia sẻ, deal, chốt giờ, đề xuất, gói, căn hợp) được trả bằng page.route
với hình dạng lấy từ tests/test_v3_n5.py (cùng hình máy chủ/v2); màn còn lại dùng dữ liệu thật trong DB tạm.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này.
Chạy: python -m pytest tests/test_v3_qa1.py -q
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
V3 = ROOT / "webapp" / "static" / "v3"

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.__confirms=[];window.__links=[];
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:function(u){window.__links.push(String(u))},openTelegramLink:n,showConfirm:function(m,cb){window.__confirms.push(String(m));cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

BROKER = 790423
DAY = 86400

# ---------------------------------------------------------------------------------------------------- dữ liệu giả (hình như test_v3_n5)
NOW = int(time.time()) // 3600 * 3600
_LV = {"client_id": "c1", "client_name": "Chị Lan", "listing_ids": ["L1"], "listing_titles": ["2PN Hoàng Sa"], "notes": ""}
V_PEND = dict(_LV, id="v1", scheduled_at=NOW + 2 * DAY, status="pending", status_vi="Chờ xác nhận")
V_SCHED = dict(_LV, id="v2", scheduled_at=NOW + DAY, status="scheduled", status_vi="Đã hẹn")
V_AWAIT = dict(_LV, id="v3", scheduled_at=NOW - 3600 * 5, status="scheduled", status_vi="Đã hẹn")
V_DONE = dict(_LV, id="v4", scheduled_at=NOW - 3 * DAY, status="done", status_vi="Đã xem")
# Q5: buổi 'scheduled' đã qua giờ hơn 72 giờ: máy chủ không xếp vào upcoming cũng không vào awaiting_feedback (nằm ở past).
V_STALE = dict(_LV, id="v5", client_name="Anh Bảo", scheduled_at=NOW - 8 * DAY, status="scheduled", status_vi="Đã hẹn")
VIEWINGS = {"viewings": [V_PEND, V_SCHED, V_AWAIT, V_DONE, V_STALE], "awaiting_feedback": [V_AWAIT]}
# VIEWFUTURE d582049d: v2 is tomorrow, so no 'done' until 15 min before the time (bot side same).
VIEW_ACTS = {"v1": {"confirm", "resched", "decline"}, "v2": {"resched", "cancel"}, "v3": {"done", "noshow"}, "v4": {"done", "deal"}}
VWK = {"confirm": "primary", "done": "primary", "deal": "primary", "rebook": "primary", "resched": "soft", "decline": "danger", "cancel": "danger", "noshow": "danger"}

SHARE_A = {"token": "tokA", "title": "2PN Hoàng Sa", "client_name": "Chị Lan", "listing_count": 2, "view_count": 3,
           "booking_count": 1, "created_at": NOW - DAY, "expires_at": NOW + 6 * DAY, "cancelled": False, "expired": False}
SHARE_B = dict(SHARE_A, token="tokB", client_name="Anh Minh", cancelled=True)
SHARES = {"shares": [SHARE_A, SHARE_B]}

DEAL1 = {"id": "d1", "client_name": "Chị Lan", "listing_title": "2PN Hoàng Sa", "closed_at": NOW - DAY,
         "commission_vnd": 14_000_000, "notes": "", "can_edit": True, "paid": False}
DEALS = {"month": "2026-11", "month_total": 14_000_000, "fee_paid_vnd": None, "fee_owed_vnd": None, "closed": [DEAL1],
         "negotiating": [dict(DEAL1, id="d2", client_name="Anh Minh", commission_vnd=8_000_000)]}

PICK_TEXTS = {"texts": {
    "pick_confirm": "Xác nhận {date}", "pick_decline": "Từ chối", "pick_decline_confirm": "Từ chối lịch xem này?",
    "pick_closed": "Yêu cầu đã đóng", "pick_empty": "Không còn khung giờ trống", "pick_subtitle": "Chọn một giờ",
    "pick_homes_section": "Căn khách chọn", "pick_times_section": "Giờ khách rảnh", "schedule_error": "Không tải được.",
    "pick_retry": "Thử lại", "pick_not_found": "Không tìm thấy.", "pick_available_count": "{n} giờ trống",
    "pick_privacy_note": "Khách chưa thấy số của bạn", "pick_legend_selected": "Đang chọn", "pick_legend_busy": "Đã bận"}}
S1 = NOW + 2 * DAY
PICK_DATA = {"title": "Chị Lan · 2PN", "status": "open",
             "homes": [{"listing_id": "L1", "title": "2PN Hoàng Sa", "price_vnd": 17_500_000}],
             "slots": [{"slot_at": S1, "state": "free"}, {"slot_at": S1 + 3600, "state": "free"}]}

PROPOSE = {"x2": False, "request": {"open": True, "requirements": {"bedrooms": 2, "district": "Sơn Trà"}},
           "listings": [{"id": "L1", "title_plain": "2PN Đường An Dương Vương Hoàng Sa", "price_vnd": 17_500_000, "bedrooms": 2,
                         "district": "Sơn Trà", "freshness_label": "Mới", "age_days": 0},
                        {"id": "L2", "title_plain": "1PN Mỹ Khê", "price_vnd": 9_000_000, "bedrooms": 1, "district": "Sơn Trà",
                         "freshness_label": "Cần cập nhật", "age_days": 0.4}],
           "max_listings": 3, "already_submitted": []}

PREMIUM = {"tier": "premium", "tier_expires_at": NOW + 20 * DAY, "pending": None, "trials": {},
           "plans": [{"tier": "free", "price_vnd": 0, "benefits_vi": ["Căn không giới hạn"]},
                     {"tier": "premium", "price_vnd": 299_000, "benefits_vi": ["Mọi thứ của Free"], "transfer_info": "VCB 0123"}]}


def matches_reply(cid):
    item = {"id": "L1", "title": "2PN Hoàng Sa", "price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà",
            "matched": True, "score": 90, "age_days": 3}
    return {"client": {"id": cid, "name": "Nguyễn Minh Anh", "bedrooms": 2, "district": "Sơn Trà"}, "total": 1,
            "include_stale": False, "items": [item], "empty_state": None, "stale_count": 2}


# ---------------------------------------------------------------------------------------------------- JS đo
JS_LIB = r"""
const vis = e => { if (!e) return false; const r = e.getBoundingClientRect(), c = getComputedStyle(e);
  return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.display !== 'none' && parseFloat(c.opacity) > 0; };
const rect = e => { const r = e.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
function parseColor(s) {
  s = String(s || '').trim(); let m = s.match(/^rgba?\(([^)]+)\)$/);
  if (m) { const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(parseFloat); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; }
  m = s.match(/^color\(srgb\s+([^)]+)\)$/);
  if (m) { const p = m[1].split(/[\s\/]+/).filter(Boolean).map(parseFloat); return {r: p[0] * 255, g: p[1] * 255, b: p[2] * 255, a: p.length > 3 ? p[3] : 1}; }
  if (s === 'transparent') return {r: 0, g: 0, b: 0, a: 0};
  return null; }
const over = (top, bot) => { const a = top.a + bot.a * (1 - top.a); if (a === 0) return {r: 0, g: 0, b: 0, a: 0};
  return {r: (top.r * top.a + bot.r * bot.a * (1 - top.a)) / a, g: (top.g * top.a + bot.g * bot.a * (1 - top.a)) / a, b: (top.b * top.a + bot.b * bot.a * (1 - top.a)) / a, a: a}; };
function effBg(el) { const st = []; let e = el;
  while (e && e.nodeType === 1) { const c = parseColor(getComputedStyle(e).backgroundColor); if (c === null) return null; st.push(c); if (c.a >= 1) break; e = e.parentElement; }
  let acc = {r: 255, g: 255, b: 255, a: 1}; for (let i = st.length - 1; i >= 0; i--) acc = over(st[i], acc); return acc; }
const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
function contrast(fg, bg) { if (!fg || !bg) return null; const f = over(fg, bg), a = lum(f), b = lum(bg); return Math.round(((Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)) * 100) / 100; }
function tok(n) { const host = document.querySelector('.v3-page') || document.body, d = document.createElement('div');
  d.style.cssText = 'position:absolute;left:-999px;top:0;width:10px;height:10px;background-color:var(' + n + ');color:var(' + n + ');box-shadow:var(' + n + ');border-top-color:var(' + n + ');border-top-style:solid;border-top-width:1px';
  host.appendChild(d); const c = getComputedStyle(d); const r = {bg: c.backgroundColor, color: c.color, shadow: c.boxShadow, border: c.borderTopColor}; d.remove(); return r; }
const ownText = e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim();
function textLines(node) { const rg = document.createRange(); rg.selectNodeContents(node);
  const tops = [...rg.getClientRects()].filter(r => r.width > 0).map(r => Math.round(r.top)); return [...new Set(tops)].length; }
"""


def ev(page, body, arg=None):
    """Chạy một thân hàm JS có sẵn thư viện đo JS_LIB."""
    return page.evaluate("(arg) => {" + JS_LIB + body + "}", arg)


# ---------------------------------------------------------------------------------------------------- máy chủ + trình duyệt
@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3qa1") / "v3qa1.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3qa1", "V3 QA1")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    # Tên khách chọn sao cho avatar ra màu xanh dương thì tốt, nhưng Q25 đo đủ 6 màu nhấn bằng phần tử đo riêng.
    cid = db.create_client(BROKER, name="Nguyễn Minh Anh", phone="0912345678",
                           requirements={"min_price": 8_000_000, "max_price": 22_000_000, "district": "Sơn Trà", "bedrooms": 2})
    full = {"price_vnd": 17_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà", "property_type": "apartment",
            "area_m2": 70, "furnishing": "full", "pet_policy": "allowed", "street": "An Dương Vương",
            "primary_phone": "0905111222", "landlord_phone": "0905333444"}
    lid, _ = db.create_listing(BROKER, raw_text="2PN An Dương Vương 17.5tr", status="submitted", parsed=full, lenient=True)
    thin = {"price_vnd": 9_000_000, "bedrooms": 1, "district": "Sơn Trà"}
    lid_miss, _ = db.create_listing(BROKER, raw_text="1PN Sơn Trà 9tr", status="submitted", parsed=thin, lenient=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], cid=cid, lid=lid, lid_miss=lid_miss,
                          browser=browser, posts=[])
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def open_page(world, path, scheme="light", mocks=None, wait=".v3-page", palette=None, settle=400):
    """Mở /v3<path> trong Telegram giả. mocks: [(regex đường dẫn API, status | 'abort', thân JSON)]."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    posts = []

    def handler(pattern, status, body):
        def h(route):
            req = route.request
            if req.method != "GET":
                posts.append((req.method, req.url.split("?")[0].split(world.base)[-1], req.post_data))
            if status == "abort":
                return route.abort()
            return route.fulfill(status=status, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        return h

    for pattern, status, body in (mocks or []):
        ctx.route(re.compile(pattern), handler(pattern, status, body))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (world.base, path, "&" if "?" in path else "?", BROKER), wait_until="networkidle")
    if wait:
        page.wait_for_selector(wait, timeout=8000)
    if palette:
        page.evaluate("(p) => document.documentElement.setAttribute('data-palette', p)", palette)
    page.wait_for_timeout(settle)
    page._qa = SimpleNamespace(ctx=ctx, errs=errs, posts=posts)
    return page


def close(page):
    page._qa.ctx.close()


def open_detail(world, path, mocks):
    """Mở màn chi tiết mới (route chưa có thì báo rõ thay vì hết giờ chờ)."""
    page = open_page(world, path, mocks=mocks, wait=None, settle=1200)
    ok = page.evaluate("() => !!document.querySelector('.v3-page')")
    if not ok:
        close(page)
        pytest.fail("route v3 %s chưa đăng ký: không dựng ra .v3-page" % path)
    return page


def path_of(page):
    return page.evaluate("() => location.pathname")


API_VIEWINGS = (r"/api/viewings(\?|$)", 200, VIEWINGS)
API_SHARES = [(r"/api/shares(\?|$)", 200, SHARES), (r"/api/share-bookings(\?|$)", 200, {"items": []})]


def bottom_buttons(page):
    return ev(page, "return [...document.querySelectorAll('.actionbar__btn')].filter(vis).map(b => ({t: b.textContent.trim(), cls: b.className}));")


# ==================================================================================================== (C) dời hàng nút khỏi dòng
def test_c1_viewing_rows_have_no_buttons_and_tap_opens_detail(world):
    page = open_page(world, "/viewings", mocks=[API_VIEWINGS], wait="[data-viewing]")
    try:
        rows = ev(page, r"""return [...document.querySelectorAll('[data-viewing]')].filter(vis).map(r => ({id: r.getAttribute('data-viewing'),
          go: r.getAttribute('data-go') || (r.closest('[data-go]') || {getAttribute: () => null}).getAttribute('data-go'),
          buttons: r.querySelectorAll('button, [data-vw]').length, links: r.querySelectorAll('a[data-go], a[href]').length}));""")
        assert rows, "không thấy dòng [data-viewing] ở tab Sắp tới"
        bad = [x for x in rows if x["buttons"] or x["links"] or x["go"] != "/viewings/" + x["id"]]
        assert bad == [], "dòng lịch xem phải gọn như mẫu 38: không nút, không liên kết lồng, data-go=/viewings/<id>: %s" % bad
        page.locator('[data-viewing="v2"]').click()
        page.wait_for_timeout(500)
        assert path_of(page) == "/v3/viewings/v2", "chạm cả dòng phải mở chi tiết buổi xem, đang ở %s" % path_of(page)
    finally:
        close(page)


@pytest.mark.parametrize("vid", ["v1", "v2", "v3", "v4"])
def test_c2_viewing_detail_keeps_three_level_buttons(world, vid):
    page = open_detail(world, "/viewings/" + vid, [API_VIEWINGS])
    try:
        res = ev(page, r"""return {detail: !!document.querySelector('[data-viewing-detail="' + arg + '"]'),
          acts: [...document.querySelectorAll('[data-vw]')].filter(vis).map(b => ({a: b.getAttribute('data-vw'), id: b.getAttribute('data-id'), cls: b.className}))};""", vid)
        assert res["detail"], "chi tiết buổi xem phải có phần tử [data-viewing-detail=\"%s\"]" % vid
        assert {a["a"] for a in res["acts"]} == VIEW_ACTS[vid], "bộ nút của %s: %s, cần %s (như bot/v2)" % (vid, res["acts"], VIEW_ACTS[vid])
        for a in res["acts"]:
            level = "soft" if vid == "v4" and a["a"] == "done" else VWK[a["a"]]
            level_class = "tn-btn--soft" if level == "soft" else "v3-vw__btn--" + level
            assert a["id"] == vid and level_class in a["cls"], "nút %s phải mang lớp cấp %s: %s" % (a["a"], level, a)
        assert bottom_buttons(page) == [], "chi tiết buổi xem lượt 1 giữ nút trong nội dung, không nút đáy"
    finally:
        close(page)


def test_c3_viewing_detail_cancel_asks_then_writes(world):
    page = open_detail(world, "/viewings/v2", [API_VIEWINGS, (r"/api/viewing/v2/cancel", 200, {"ok": True, "id": "v2", "status": "cancelled"})])
    try:
        assert page.locator('[data-vw="cancel"]').count() == 1, "chi tiết buổi đã hẹn phải có nút Hủy lịch"
        page.locator('[data-vw="cancel"]').click()
        page.wait_for_timeout(500)
        asks = page.evaluate("() => window.__confirms")
        assert asks and asks[0].startswith("Hủy lịch xem này?"), asks
        assert any(p[0] == "POST" and p[1].endswith("/api/viewing/v2/cancel") for p in page._qa.posts), page._qa.posts
    finally:
        close(page)


def test_c4_viewing_detail_unknown_id_not_found_no_buttons(world):
    page = open_detail(world, "/viewings/zzz", [API_VIEWINGS])
    try:
        txt = page.inner_text(".v3-page")
        assert "Không tìm thấy" in txt, txt[:300]
        assert ev(page, "return document.querySelectorAll('[data-vw]').length;") == 0
        assert bottom_buttons(page) == []
    finally:
        close(page)


def test_c5_viewings_new_still_opens_form(world):
    """Route /viewings/:id phải đăng ký SAU /viewings/new (router khớp theo thứ tự đăng ký)."""
    page = open_page(world, "/viewings/new", wait=".v3-page")
    try:
        assert ev(page, "return !!document.querySelector('.v3-form') && !document.querySelector('[data-viewing-detail]');")
    finally:
        close(page)


def test_c6_share_rows_have_no_buttons_and_tap_opens_detail(world):
    page = open_page(world, "/shares", mocks=API_SHARES, wait=".v3-page [data-list]")
    try:
        res = ev(page, r"""return {buttons: document.querySelectorAll('[data-share]').length,
          rows: [...document.querySelectorAll('[data-share-row]')].filter(vis).map(r => ({tok: r.getAttribute('data-share-row'), go: r.getAttribute('data-go'),
            inner: r.querySelectorAll('button, a').length, text: r.textContent}))};""")
        assert res["buttons"] == 0, "danh sách Căn đã gửi không còn nút data-share (mẫu 42)"
        assert {r["tok"] for r in res["rows"]} == {"tokA", "tokB"}, res["rows"]
        for r in res["rows"]:
            assert r["go"] == "/shares/" + r["tok"] and r["inner"] == 0, "dòng phải chạm cả dòng mở /shares/<token>: %s" % r
        page.locator('[data-share-row="tokA"]').click()
        page.wait_for_timeout(500)
        assert path_of(page) == "/v3/shares/tokA", path_of(page)
    finally:
        close(page)


def test_c7_share_detail_three_buttons_and_open_link(world):
    page = open_detail(world, "/shares/tokA", API_SHARES)
    try:
        res = ev(page, r"""const p = tok('--b-primary').bg; return [...document.querySelectorAll('[data-share]')].filter(vis).map(b => ({a: b.getAttribute('data-share'),
          tok: b.getAttribute('data-token'), cls: b.className, bg: getComputedStyle(b).backgroundColor, primary: getComputedStyle(b).backgroundColor === p}));""")
        assert {b["a"] for b in res} == {"open", "copy", "cancel"} and all(b["tok"] == "tokA" for b in res), res
        by = {b["a"]: b for b in res}
        assert by["open"]["primary"], "Mở trang là nút chính (nền --b-primary): %s" % by["open"]
        assert not by["copy"]["primary"] and "tn-btn--danger" not in by["copy"]["cls"], "Sao chép là nút phụ: %s" % by["copy"]
        assert "tn-btn--danger" in by["cancel"]["cls"], "Hủy trang là nút nguy hiểm: %s" % by["cancel"]
        page.locator('[data-share="open"]').click()
        page.wait_for_timeout(200)
        links = page.evaluate("() => window.__links")
        assert links and links[-1].endswith("/s/tokA?own=1"), links   # H7: lượt MG tự mở không tính
    finally:
        close(page)


def test_c8_share_detail_cancelled_has_no_buttons(world):
    page = open_detail(world, "/shares/tokB", API_SHARES)
    try:
        assert "Anh Minh" in page.inner_text(".v3-page"), "chi tiết trang đã hủy vẫn hiện thông tin trang"
        assert ev(page, "return [...document.querySelectorAll('[data-share]')].filter(vis).length;") == 0
    finally:
        close(page)


# ==================================================================================================== Q5 xếp tab lịch xem
def test_q5_past_due_viewing_not_in_upcoming_tab(world):
    page = open_page(world, "/viewings", mocks=[API_VIEWINGS], wait="[data-tab]")
    try:
        up = ev(page, "return [...document.querySelectorAll('[data-viewing]')].filter(vis).map(r => r.getAttribute('data-viewing'));")
        assert "v5" not in up, "buổi 'đã hẹn' qua giờ 8 ngày không được nằm ở Sắp tới (khớp upcoming của máy chủ/bot): %s" % up
        assert up and set(up) <= {"v2"}, up
        page.locator('[data-tab="past"]').click()
        page.wait_for_timeout(200)
        past = ev(page, "return [...document.querySelectorAll('[data-viewing]')].filter(vis).map(r => r.getAttribute('data-viewing'));")
        assert "v5" in past, "buổi qua giờ ngoài cửa sổ chờ phản hồi nằm ở Đã xem › Đã qua: %s" % past
    finally:
        close(page)


# ==================================================================================================== (B) thẻ phẳng
CARD_SEL = (".tn-card,.tn-rows,.tn-fg,.v3-card,.v3-today,.v3-tile,.v3-prev,.v3-prow,.v3-lst,.v3-lr,.tn-grp,.v3-disc,"
            ".tn-detail-contact,.tn-detail-work,.tn-facts,.v3-search,.v3-sq,.v3-plan")
# NOSHADOW 12/12 (Khanh «Bỏ hết»): nút đoạn đang chọn, nhãn trạng thái trên ảnh, ô tích, núm công tắc đã hết bóng,
# nên không còn nằm trong danh sách được phép. Chỉ còn sheet đáy (phần tử nổi) và nút kênh lịch xem (schedule3, chưa quyết).
SHADOW_ALLOW = ('.sheet,.sheet *,[class*="sheet"],[data-schedule3] .s3-channels button')


@pytest.mark.parametrize("path,mocks", [
    ("/", []), ("/listings", []), ("/profile", []), ("/clients/new", []),
    ("/viewings", [API_VIEWINGS]), ("/deals", [(r"/api/deals(\?|$)", 200, DEALS)]),
])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_b1_cards_are_flat(world, path, mocks, scheme):
    page = open_page(world, path, scheme=scheme, mocks=mocks, wait=".v3-page", settle=700)
    try:
        res = ev(page, r"""const [cardSel, allow] = arg;
          const cards = [...document.querySelectorAll(cardSel)].filter(vis);
          const shadowed = [...document.querySelectorAll('.v3-page *')].filter(e => vis(e) && !e.matches(allow)).filter(e => {
            const s = getComputedStyle(e).boxShadow; if (!s || s === 'none') return false;
            return s.split(/,(?![^(]*\))/).some(p => !/inset/.test(p) && !/^\s*rgba?\([^)]*,\s*0\)/.test(p) && !/0px 0px 0px( 0px)?\s*$/.test(p.replace(/rgba?\([^)]*\)/, '').trim()));
          }).map(e => (e.className && e.className.baseVal === undefined ? e.className : e.tagName).toString().slice(0, 60) + ' => ' + getComputedStyle(e).boxShadow.slice(0, 60));
          return {cards: cards.length, shadowed: [...new Set(shadowed)]};""", [CARD_SEL, SHADOW_ALLOW])
        assert res["cards"] >= 1, "%s: không thấy thẻ nào để đo (bộ chọn thẻ rỗng)" % path
        assert res["shadowed"] == [], "%s (%s): thẻ/khối còn bóng, Khanh quyết thẻ phẳng: %s" % (path, scheme, res["shadowed"])
    finally:
        close(page)


def test_b2_css_card_rules_do_not_use_shadow_token():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    m = re.search(r"--sh-card\s*:\s*([^;]+);", css)
    assert m and m.group(1).strip() == "none", "--sh-card (bóng thẻ dùng chung v2) trong v3 phải là none, đang: %s" % (m and m.group(1))
    cards = [c.strip() for c in CARD_SEL.split(",")]
    bad = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if "var(--b-shadow)" not in body:
            continue
        for one in sel.split(","):
            one = one.strip()
            last = re.split(r"\s+|>", one)[-1]
            if any(re.search(re.escape(c) + r"(?![\w-])", last) for c in cards):
                bad.append(one)
    assert bad == [], "luật CSS của thẻ còn var(--b-shadow): %s" % bad


# ==================================================================================================== Q1 + Q28 lối 2 chạm
def _go_targets(page):
    return ev(page, "return [...new Set([...document.querySelectorAll('[data-go]')].filter(vis).map(e => e.getAttribute('data-go')))];")


def test_q1_q28_two_taps_from_hub(world):
    hub = open_page(world, "/", wait=".v3-page", settle=800)
    try:
        d1 = _go_targets(hub)
    finally:
        close(hub)
    assert "/clients" in d1, "trang chính phải có lối Quản lý khách: %s" % d1
    reach = set(d1)
    for p in sorted(x for x in d1 if x.startswith("/") and x != "/"):
        pg = open_page(world, p, wait=".v3-page, .mk3-page, .mk3-state", settle=600)
        try:
            reach |= set(_go_targets(pg))
        finally:
            close(pg)
    missing = [t for t in ("/shares", "/tools/templates", "/tools/marketing") if t not in reach]
    assert missing == [], "cần đạt trong <= 2 chạm từ trang chính (luật A.3): thiếu %s" % missing


def test_q1_clients_nav_group_rows(world):
    page = open_page(world, "/clients", wait=".v3-page", settle=600)
    try:
        rows = ev(page, r"""const grp = [...document.querySelectorAll('.v3-page .tn-rows')].find(g => g.previousElementSibling && g.previousElementSibling.textContent.includes('Quản lý khách'));
          return grp ? [...grp.querySelectorAll('[data-go]')].filter(vis).map(e => e.getAttribute('data-go')) : null;""")
        assert rows is not None, "không thấy nhóm Quản lý khách"
        assert rows == ["/deals", "/tools/templates", "/xbroker"], rows
    finally:
        close(page)


# ==================================================================================================== Q2 nút gọi chi tiết căn
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_q2_call_buttons_icon_on_primary(world, scheme):
    page = open_page(world, "/listings/%s" % world.lid, scheme=scheme, wait=".tn-call")
    try:
        res = ev(page, r"""const P = parseColor(tok('--b-primary').bg), ON = tok('--b-on-primary').color;
          return [...document.querySelectorAll('button.tn-call')].filter(vis).map(b => { const i = b.querySelector('i'), s = b.querySelector('svg');
            const ib = parseColor(getComputedStyle(i).backgroundColor), sc = getComputedStyle(s).color, bb = parseColor(getComputedStyle(b).backgroundColor);
            return {label: b.getAttribute('aria-label'), btnAlpha: bb ? bb.a : null, circle: getComputedStyle(i).backgroundColor, wantCircle: tok('--b-primary').bg,
              icon: sc, wantIcon: ON, ratio: contrast(parseColor(sc), effBg(i))}; });""")
        assert len(res) >= 2, "cần đo cả nút Gọi chủ nhà và Gọi số trong tin: %s" % res
        for c in res:
            assert c["btnAlpha"] == 0, "%s: bỏ ô vuông nền quanh nút gọi (nền nút phải trong suốt): %s" % (c["label"], c)
            assert c["circle"] == c["wantCircle"] and c["icon"] == c["wantIcon"], "%s: hình tròn = --b-primary, biểu tượng = --b-on-primary: %s" % (c["label"], c)
            assert c["ratio"] is not None and c["ratio"] >= 4.5, "%s: tương phản biểu tượng %s < 4,5" % (c["label"], c["ratio"])
    finally:
        close(page)


# ==================================================================================================== Q13 Q21 Q22 /pick/:id
PICK_TXT = (r"/api/renter/schedule-texts/", 200, PICK_TEXTS)


@pytest.mark.parametrize("kind", ["notfound", "network"])
def test_q13_pick_no_bottom_buttons_when_nothing_to_act_on(world, kind):
    mock = (r"/api/renter-viewing/rr1(\?|$)", 404, {"error": "not_found"}) if kind == "notfound" else (r"/api/renter-viewing/rr1(\?|$)", "abort", None)
    page = open_page(world, "/pick/rr1", mocks=[PICK_TXT, mock], wait="[data-pick-state]", settle=600)
    try:
        assert bottom_buttons(page) == [], "%s: không có gì để chốt thì không có nút đáy: %s" % (kind, bottom_buttons(page))
    finally:
        close(page)


def test_q21_pick_network_error_uses_common_frame(world):
    page = open_page(world, "/pick/rr1", mocks=[PICK_TXT, (r"/api/renter-viewing/rr1(\?|$)", "abort", None)], wait="[data-pick-state]", settle=600)
    try:
        res = ev(page, r"""const m = document.querySelector('.v3-page .msg[role="alert"]');
          return m ? {icon: !!m.querySelector('svg'), title: (m.querySelector('h3') || {}).textContent || '', text: (m.querySelector('p') || {}).textContent || '',
            retry: !!m.querySelector('[data-retry]')} : null;""")
        assert res is not None, "lỗi mạng /pick phải dùng khung báo lỗi chung .msg[role=alert] như các màn khác"
        assert res["icon"] and res["title"].strip() and len(res["text"].strip()) >= 10 and res["retry"], res
    finally:
        close(page)


def test_q22_pick_dark_decline_is_secondary_and_main_one_line(world):
    page = open_page(world, "/pick/rr1", scheme="dark", mocks=[PICK_TXT, (r"/api/renter-viewing/rr1(\?|$)", 200, PICK_DATA)],
                     wait="[data-slot]", settle=600)
    try:
        res = ev(page, r"""const b = [...document.querySelectorAll('.actionbar__btn')].filter(vis);
          const one = s => b.find(x => x.classList.contains('actionbar__btn--' + s));
          const m = one('main'), s = one('secondary');
          return {n: b.length, mainBg: m && getComputedStyle(m).backgroundColor, secBg: s && getComputedStyle(s).backgroundColor,
            secDestr: s ? s.classList.contains('is-destructive') : null, secText: s && s.textContent.trim(),
            mainLines: m ? textLines(m) : 0, urgent: tok('--b-urgent').color, secColor: s && getComputedStyle(s).color};""")
        assert res["n"] == 2, res
        assert res["secDestr"] is False, "Từ chối là nút phụ, không phải nút nguy hiểm: %s" % res
        assert res["secBg"] != res["mainBg"] and res["secColor"] != res["urgent"], "nút phụ khác sắc nút chính và không đỏ: %s" % res
        assert res["mainLines"] == 1, "chữ nút chính phải nằm một dòng: %s dòng" % res["mainLines"]
    finally:
        close(page)


# ==================================================================================================== Q14 form căn / mẫu theo đợt polish
FORMS14 = {"F1": ("/listings/new", ["price_vnd"]), "F3": ("/listings/{lid}/edit", ["price_vnd"]), "F9": ("/tools/templates/new", [])}


@pytest.mark.parametrize("key", list(FORMS14))
def test_q14_listing_and_template_forms_polished(world, key):
    path, must_req = FORMS14[key]
    page = open_page(world, path.format(lid=world.lid), wait=".v3-page.v3-form [data-body] .tn-fr", settle=500)
    try:
        res = ev(page, r"""const want = tok('--b-surface-2').bg, form = document.querySelector('.v3-form'), body = form.querySelector('[data-body]');
          const words = [], w = document.createTreeWalker(form, NodeFilter.SHOW_TEXT);
          while (w.nextNode()) { const t = w.currentNode.textContent.trim(); if (/^(không )?bắt buộc$/i.test(t) && vis(w.currentNode.parentElement)) words.push(t); }
          const sel = '.tn-fr input:not([type=checkbox]):not([type=hidden]):not([type=file]):not([type=radio]), .tn-fr select, .tn-fr textarea';
          const badBg = [...body.querySelectorAll(sel)].filter(vis).filter(el => !el.closest('.v3-stepw, .v3-phb')).map(el => {
            const box = el.closest('.tn-money-unit') || el; return [el.name || el.tagName, getComputedStyle(box).backgroundColor]; }).filter(x => x[1] !== want);
          const chips = [...body.querySelectorAll('.seg button[data-v]')].filter(vis).filter(b => !b.classList.contains('v3-chip')).map(b => b.textContent.trim());
          const outTitles = [...body.querySelectorAll('.tn-sec')].filter(s => vis(s) && !s.closest('.tn-fg, .tn-card')).map(s => s.textContent.trim());
          const req = arg.map(n => { const lb = body.querySelector('[data-row="' + n + '"] .tn-fr__lb'); const s = lb && lb.querySelector('.v3-req'); return [n, s ? s.textContent.trim() : null]; });
          return {pol: form.classList.contains('v3-pol'), words: words, badBg: badBg, chips: chips, outTitles: outTitles, req: req};""", must_req)
        assert res["pol"], "%s: form phải áp đợt polish (lớp .v3-pol, cfg.polish)" % key
        assert res["words"] == [], "%s: còn chữ 'bắt buộc' (thay bằng *): %s" % (key, res["words"])
        assert res["badBg"] == [], "%s: ô nhập chưa nền --b-surface-2: %s" % (key, res["badBg"])
        assert res["chips"] == [], "%s: chip chọn chưa dùng lớp .v3-chip: %s" % (key, res["chips"])
        assert res["outTitles"] == [], "%s: tiêu đề nhóm còn nằm ngoài thẻ: %s" % (key, res["outTitles"])
        for n, star in res["req"]:
            assert star == "*", "%s: trường bắt buộc %s thiếu dấu *" % (key, n)
    finally:
        close(page)


def test_q14_f1_stepper_and_photo_block_intact(world):
    """Bất biến (xanh trước và sau): polish không được làm hỏng stepper PN/WC và khối ảnh F1."""
    page = open_page(world, "/listings/new", wait=".v3-page.v3-form [data-body] .tn-fr", settle=500)
    try:
        res = ev(page, r"""const st = [...document.querySelectorAll('.v3-step[data-stepper]')].filter(vis).map(s => ({f: s.getAttribute('data-stepper'),
            b: s.querySelectorAll('button.v3-step__b').length, chip: s.querySelectorAll('.v3-chip').length,
            one: new Set([...s.querySelectorAll('.v3-step__lb, .v3-step__b, .v3-step__n')].map(x => Math.round(rect(x).t + rect(x).h / 2))).size}));
          const ph = document.querySelector('.v3-phb'); return {st: st, phb: !!ph && vis(ph), phErr: !!ph && ph.classList.contains('is-error')};""")
        assert {s["f"] for s in res["st"]} == {"bedrooms", "bathrooms"}, res
        for s in res["st"]:
            assert s["b"] == 2 and s["chip"] == 0, "stepper %s phải giữ hai nút −/+ và không thành chip: %s" % (s["f"], s)
            assert s["one"] <= 2, "stepper %s phải một hàng: %s" % (s["f"], s)
        assert res["phb"] and not res["phErr"], "khối ảnh F1 có mặt và trung tính lúc mở: %s" % res
    finally:
        close(page)


# ==================================================================================================== Q20 'hôm nay' không bị cắt
def test_q20_xbroker_today_not_wrapped_or_clipped(world):
    page = open_page(world, "/xbroker/x1", mocks=[(r"/api/propose/x1(\?|$)", 200, PROPOSE)], wait="[data-pick]", settle=500)
    try:
        res = ev(page, r"""const out = [], w = document.createTreeWalker(document.querySelector('.v3-page'), NodeFilter.SHOW_TEXT);
          while (w.nextNode()) { const n = w.currentNode; if (n.textContent.trim() !== 'hôm nay' || !vis(n.parentElement)) continue;
            const rg = document.createRange(); rg.selectNodeContents(n); const rs = [...rg.getClientRects()].filter(r => r.width > 0);
            let clipped = false, e = n.parentElement; const box = rg.getBoundingClientRect();
            while (e && e !== document.body) { const c = getComputedStyle(e); if (c.overflow !== 'visible' || c.overflowX !== 'visible') { const r = e.getBoundingClientRect();
              if (box.left < r.left - 0.5 || box.right > r.right + 0.5 || box.top < r.top - 0.5 || box.bottom > r.bottom + 0.5) clipped = true; } e = e.parentElement; }
            out.push({lines: new Set(rs.map(r => Math.round(r.top))).size, clipped: clipped, ws: getComputedStyle(n.parentElement).whiteSpace}); }
          return out;""")
        assert len(res) == 2, "cần thấy chữ 'hôm nay' ở cả hai căn đề xuất (age_days 0 và 0,4): %s" % res
        for r in res:
            assert r["lines"] == 1 and not r["clipped"], "chữ 'hôm nay' bị xuống dòng hoặc bị cắt: %s" % r
    finally:
        close(page)


# ==================================================================================================== Q23 viền nhấn gói
def test_q23_lower_plan_not_accented_when_on_paid_tier(world):
    page = open_page(world, "/profile/upgrade", mocks=[(r"/api/premium/status(\?|$)", 200, PREMIUM)], wait=".v3-plan", settle=400)
    try:
        res = ev(page, r"""const acc = tok('--b-signal').border; return {acc: acc, cards: [...document.querySelectorAll('.v3-plan')].filter(vis).map(c => ({
          name: (c.querySelector('.v3-plan__n') || {}).textContent, cur: c.classList.contains('is-cur'), border: getComputedStyle(c).borderTopColor}))};""")
        free = [c for c in res["cards"] if not c["cur"] and (c["name"] or "").strip().lower() == "miễn phí"]
        assert free, "không thấy thẻ Miễn phí khi đang dùng gói trả phí: %s" % res
        assert free[0]["border"] != res["acc"], "đang Premium mà thẻ Miễn phí có viền nhấn: %s" % res
        assert sum(1 for c in res["cards"] if c["border"] == res["acc"]) <= 1, "nhiều nhất một thẻ có viền nhấn: %s" % res
    finally:
        close(page)


# ==================================================================================================== Q24 chữ trên nền "Còn thiếu"
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_q24_text_on_missing_field_background_contrast(world, scheme):
    page = open_page(world, "/listings/%s/edit" % world.lid_miss, scheme=scheme, wait=".v3-page.v3-form [data-body] .tn-fr", settle=500)
    try:
        res = ev(page, r"""const rows = [...document.querySelectorAll('.tn-fr.is-missing')].filter(vis), out = [];
          rows.forEach(r => r.querySelectorAll('*').forEach(e => { if (!vis(e) || !ownText(e) || e.matches('input, select, textarea, option')) return;
            out.push({row: r.getAttribute('data-row'), t: ownText(e).slice(0, 30), ratio: contrast(parseColor(getComputedStyle(e).color), effBg(e))}); }));
          return {rows: rows.length, texts: out};""")
        assert res["rows"] >= 1, "cần ít nhất một hàng 'Còn thiếu' (.tn-fr.is-missing) để đo"
        low = [t for t in res["texts"] if t["ratio"] is None or t["ratio"] < 4.5]
        assert res["texts"] and low == [], "%s: chữ trên nền cảnh báo dưới 4,5: %s" % (scheme, low)
    finally:
        close(page)


# ==================================================================================================== Q25 avatar xanh tối
@pytest.mark.parametrize("palette", ["cl", "clm", "clo", "clb"])
def test_q25_blue_avatar_dark_contrast(world, palette):
    page = open_page(world, "/clients", scheme="dark", palette=palette, wait=".tn-avatar", settle=500)
    try:
        res = ev(page, r"""const host = document.querySelector('.tn-avatar').parentElement, a = document.createElement('span');
          a.className = 'tn-avatar'; a.style.cssText = '--acc:var(--acc-blue);--sz:40px'; a.textContent = 'N'; host.appendChild(a);
          const r = {scheme: document.documentElement.getAttribute('data-scheme'), ratio: contrast(parseColor(getComputedStyle(a).color), effBg(a))}; a.remove(); return r;""")
        assert res["scheme"] == "dark"
        assert res["ratio"] is not None and res["ratio"] >= 4.5, "%s tối: chữ avatar xanh %s < 4,5" % (palette, res["ratio"])
    finally:
        close(page)


# ==================================================================================================== Q26 công tắc căn cũ
def test_q26_stale_toggle_is_switch(world):
    cid = world.cid
    page = open_page(world, "/clients/%s/matches" % cid, mocks=[(r"/api/client/%s/matches(\?|$)" % re.escape(str(cid)), 200, matches_reply(cid))],
                     wait=".tn-stale-tg", settle=400)
    try:
        res = ev(page, r"""const g = document.querySelector('.tn-stale-tg'), sw = g.querySelector('.switch[role="switch"]');
          return {sw: !!sw && vis(sw), w: sw && rect(sw).w, h: sw && rect(sw).h, checked: sw && sw.getAttribute('aria-checked'),
            chk: g.querySelectorAll('.tn-chk').length, label: g.textContent.includes('Hiện cả căn cũ')};""")
        assert res["label"] and res["sw"], "'Hiện cả căn cũ' phải là công tắc .switch[role=switch] như ở Thông báo: %s" % res
        assert (round(res["w"]), round(res["h"])) == (51, 31) and res["chk"] == 0 and res["checked"] == "false", res
    finally:
        close(page)


# ==================================================================================================== Q27 '0 ngày' -> 'hôm nay'
@pytest.mark.parametrize("path,cell", [("/listings", ".v3-age")])   # HUBSLIM 10/12: Khach can can tren trang chinh khong con cot ngay (mau duyet)
def test_q27_zero_days_reads_today(world, path, cell):
    page = open_page(world, path, wait=".v3-page " + cell, settle=600)
    try:
        cells = ev(page, "return [...document.querySelectorAll(arg)].filter(vis).map(e => e.textContent.trim());", cell)
        assert cells, "không thấy cột phải số ngày (%s)" % cell
        assert not any(re.fullmatch(r"0\s*ngày", c) for c in cells), "%s: còn '0 ngày': %s" % (path, cells)
        assert "hôm nay" in cells, "%s: dòng mới trong ngày phải ghi 'hôm nay': %s" % (path, cells)
    finally:
        close(page)
