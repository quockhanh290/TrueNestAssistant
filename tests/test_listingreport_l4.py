"""LISTINGREPORT L4 (12/12/2026): the report of one home in the broker mini app v3 - card A in the home detail and screen B.
Spec docs/spec/listingreport-2026-12-11.md (2.1, 4.1, 4.2, 5, 6.5, 7, 8.1, 10, 12); mock ui/mock-listingreport-2026-12-11/.

Real webapp.server + temp DB + real Chromium (390x844, fake Telegram); the report API answer is replaced by fixtures (the real
answer is covered by test_listingreport_l3.py). Mutation cases serve a changed copy of pages-report.js to the browser and
expect the same checks to go red (nothing on disk changes).
Run: python -m pytest tests/test_listingreport_l4.py -q --timeout=120
"""
import json
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import TimeoutError as PWTimeout, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
BROKER = 790431

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{start_param:'%START%'},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""


# ------------------------------------------------------------------------------------------------ fixtures
def days(n=30, views=None):
    base = [0, 1, 0, 2, 1, 0, 0, 3, 1, 0, 2, 4, 1, 0, 0, 1, 2, 0, 1, 3, 5, 2, 1, 0, 2, 1, 0, 3, 2, 1]
    out = []
    for i in range(n):
        v = base[i % 30] if views is None else views
        out.append({"day": "2026-11-%02d" % (12 + i) if i < 19 else "2026-12-%02d" % (i - 18), "views": v, "contacts": 0})
    return out


def premium(**over):
    d = {
        "listing": {"id": "tg:aaaaaaaaaaaa", "title": "Căn hộ 2PN An Dương Vương", "price_text": "18,5tr", "photo": "", "status": "active"},
        "range": "30d", "first_day": "2026-11-12", "last_day": "2026-12-11", "locked": None,
        "tiles": {"sent": {"value": 8, "unseen": 2}, "views": {"value": 32, "clients_seen": 6}, "contacts": {"value": 5, "clients": 4},
                  "viewings": {"value": 2, "upcoming": 1}, "deals": {"value": 1}, "truenest": {"value": 3, "of": 8}},
        "by_channel": [{"channel": "zalo", "n": 2}, {"channel": "phone", "n": 2}, {"channel": "telegram", "n": 1}, {"channel": "whatsapp", "n": 0}],
        "sources": [{"src": "zalo", "views": 14, "contacts": 3}, {"src": "facebook", "views": 9, "contacts": 0}, {"src": "telegram", "views": 5, "contacts": 2},
                    {"src": "truenest", "views": 3, "contacts": 0}, {"src": "whatsapp", "views": 2, "contacts": 0},
                    {"src": "m", "views": 1, "contacts": 0}, {"src": "unknown", "views": 1, "contacts": 0}],
        "daily": days(30),
        "clients": [
            {"client_id": "cli:1", "name": "Sarah Nguyen", "truenest": False, "sent_at": 1764300000, "opens": 4, "channels": ["phone", "zalo"], "state": "closed", "viewing_at": None},
            {"client_id": "cli:2", "name": "Kim Min-ji", "truenest": True, "sent_at": 1764700000, "opens": 3, "channels": ["telegram"], "state": "viewing", "viewing_at": 1765700000},
            {"client_id": "cli:3", "name": "Daniel Park", "truenest": False, "sent_at": 1764800000, "opens": 2, "channels": ["zalo"], "state": "contacted", "viewing_at": None},
            {"client_id": "cli:4", "name": "Olivia Brown", "truenest": True, "sent_at": 1765000000, "opens": 2, "channels": [], "state": "seen", "viewing_at": None},
            {"client_id": "cli:5", "name": "Anna Petrova", "truenest": False, "sent_at": 1765300000, "opens": 0, "channels": [], "state": "unseen", "viewing_at": None},
        ],
        # sent in the order T1, T2, T3 on purpose: the screen sorts T3 -> T2 -> T1 itself (Q5)
        "tips": [{"kind": "unseen", "n": 2},
                 {"kind": "src_no_contact", "src": "facebook", "views": 9, "reason": "price", "pct": 19},
                 {"kind": "best_src", "src": "zalo", "contacts": 3, "views": 14}],
        "cold": None, "data_since": {"listing_opens": "2026-12-01", "sources": "2026-12-01", "taps_listing": "2026-12-07"},
    }
    d.update(over)
    return d


def free():
    d = premium()
    d["tiles"].update({"viewings": None, "deals": None, "truenest": None})
    d.update({"by_channel": [], "sources": [], "daily": [], "clients": [], "tips": [], "cold": None,
              "locked": {"kind": "tier_required", "feature": "listing_report", "required_tier": "premium", "error_vi": "x"}})
    return d


def empty():
    d = premium()
    d["tiles"] = {"sent": {"value": 0, "unseen": 0}, "views": {"value": 0, "clients_seen": 0}, "contacts": {"value": 0, "clients": 0},
                  "viewings": {"value": 0, "upcoming": 0}, "deals": {"value": 0}, "truenest": {"value": 0, "of": 0}}
    d.update({"by_channel": [], "sources": [], "daily": days(30, 0), "clients": [], "tips": []})
    return d


def cold(fixes):
    d = empty()
    d["cold"] = {"days": 9, "fixes": fixes}
    return d


FIX_A = [{"kind": "price", "price": 18500000, "pct": 19, "median": 15500000, "n": 12, "district": "Sơn Trà", "bedrooms": 1, "property_type": "apartment"},
         {"kind": "photos", "count": 2}, {"kind": "send", "n": 3}]
FIX_B = [{"kind": "missing", "fields": ["area_m2", "furnishing"], "labels": ["Diện tích", "Nội thất"]}, {"kind": "stale", "state": "uncertain", "days": 31},
         {"kind": "hidden"}]
FIX_C = [{"kind": "seen_not_tapped", "seen": 12}]


# ------------------------------------------------------------------------------------------------ world
@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("lr4") / "lr4.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "lr4", "LR4")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", zalo="0901234567", status="active")
    full = {"price_vnd": 18_500_000, "bedrooms": 2, "bathrooms": 1, "district": "Sơn Trà", "property_type": "apartment",
            "area_m2": 70, "furnishing": "full", "pet_policy": "allowed", "street": "An Dương Vương",
            "primary_phone": "0905111222", "landlord_phone": "0905333444"}
    lid, _ = db.create_listing(BROKER, raw_text="2PN An Dương Vương 18.5tr", status="submitted", parsed=full, lenient=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], lid=lid, hexid=lid.split(":", 1)[1], browser=browser)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def open_page(world, path, payload=None, scheme="light", palette=None, start="", status=200, abort=False,
              mutate=None, lang=None, wait=None, requests=None, hold=None):
    """Open a v3 path with fake Telegram. payload (dict | callable(range) -> dict) answers GET /api/listing/<id>/report."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme).replace("%START%", start)))
    init = []
    if palette:
        init.append("localStorage.setItem('tn3.palette','%s');" % palette)
    if lang:
        init.append("localStorage.setItem('tn3.lang','%s');" % lang)
    if init:
        ctx.add_init_script("".join(init))
    seen = [] if requests is None else requests

    def report(route):
        seen.append(route.request.url)
        if abort:
            return route.abort()
        if hold is not None:          # keep the answer back until the test releases it (a sleeping handler would block the browser)
            hold.append(route)
            return None
        rng = re.search(r"range=(\w+)", route.request.url)
        body = payload(rng.group(1) if rng else "30d") if callable(payload) else payload
        return route.fulfill(status=status, content_type="application/json", body=json.dumps(body if status == 200 else {"error": "x"}))

    if payload is not None or abort:
        ctx.route(re.compile(r"/api/listing/[^/?]+/report"), report)
    if mutate:
        def serve(route):
            resp = route.fetch()
            text = resp.text()
            for a, b in mutate:
                assert a in text, "mutation anchor missing: %r" % a
                text = text.replace(a, b)
            route.fulfill(response=resp, body=text, content_type="application/javascript")
        ctx.route(re.compile(r"/static/v3/pages-report\.js"), serve)
    page = ctx.new_page()
    page.goto("%s%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, "&" if "?" in path else "?", BROKER), wait_until="domcontentloaded")
    page._ctx = ctx
    if wait:
        page.wait_for_selector(wait, timeout=15000)
        page.wait_for_timeout(300)
    return page


def detail_path(world):
    return "/v3/listings/%s" % world.lid


def report_path(world):
    return "/v3/listings/%s/report" % world.lid


def texts(page, sel):
    return page.eval_on_selector_all(sel, "els => els.map(e => e.textContent.replace(/\\s+/g, ' ').trim())")


# ------------------------------------------------------------------------------------------------ checks (shared with the mutation cases)
def check_card_premium(page, lid):
    assert page.locator("[data-lr-card] [data-lr-tile]").count() == 6
    vals = dict(zip(["sent", "views", "contacts", "viewings", "deals", "truenest"], texts(page, "[data-lr-card] [data-lr-tile] b")))
    assert vals == {"sent": "8", "views": "32", "contacts": "5", "viewings": "2", "deals": "1", "truenest": "3"}, vals
    assert texts(page, "[data-lr-card] [data-lr-tile] .h > span:last-child") == ["Đã gửi", "Lượt xem", "Liên hệ", "Lịch xem", "Chốt thuê", "TrueNest"]
    assert "Hiệu quả của căn" in page.inner_text("[data-lr-card] .lr-sec")
    assert page.inner_text("[data-lr-range]").strip() == "30 ngày qua"
    assert page.locator("[data-lr-card] [data-lr-lock]").count() == 0 and page.locator("[data-lr-chip]").count() == 0
    first = texts(page, "[data-lr-card] [data-lr-tip]")
    assert len(first) == 1 and first[0].startswith("Khách xem qua Zalo liên hệ nhiều nhất: 3 trên 14 lượt xem."), first   # T3 first
    go = page.locator("[data-lr-card] [data-lr-go]")
    assert go.get_attribute("data-go") == "/listings/%s/report" % lid and "Xem chi tiết" in go.inner_text()
    assert page.locator("[data-bookings]").count() == 1                      # frame kept
    assert "Hoạt động" not in page.inner_text(".tn-detail")                    # the old section is gone


def check_card_free(page):
    card = page.locator("[data-lr-card]")
    assert card.locator("[data-lr-chip]").inner_text().strip() == "Premium"
    assert card.locator("[data-lr-tile]").count() == 6 and card.locator("[data-lr-tile].lk").count() == 3
    assert texts(page, "[data-lr-card] [data-lr-tile]:not(.lk) b") == ["8", "32", "5"]
    assert page.eval_on_selector("[data-lr-tile].lk b", "e => getComputedStyle(e).filter") != "none"
    assert card.locator("[data-lr-lock]").inner_text().startswith("Xem lịch xem, chốt thuê, khách TrueNest giới thiệu, liên hệ theo kênh và nguồn lượt xem của căn này.")
    btn = card.locator("[data-lr-lock] button")
    assert btn.inner_text().strip() == "Xem gói Premium" and btn.get_attribute("data-go") == "/profile/upgrade"
    assert card.locator("[data-lr-go]").count() == 0 and card.locator("[data-lr-tip]").count() == 0
    assert "30 ngày qua" not in card.inner_text()


def check_empty_block(page):
    t = page.locator("[data-lr-empty]").inner_text()
    assert "Chưa gửi căn này cho khách nào" in t and "Gửi căn cho khách hợp để xem ai xem link, ai liên hệ bạn." in t
    assert page.locator("[data-lr-tile]").count() == 0 and page.locator("[data-lr-go]").count() == 0


def check_screen_full(page, lid):
    assert texts(page, "[data-lr-range]") == ["7 ngày", "30 ngày", "Tất cả"]
    assert page.locator("[data-lr-range][aria-selected=true]").inner_text() == "30 ngày"
    assert page.locator("[data-lr-tile]").count() == 6
    body = page.inner_text("[data-lr-body]")
    order = ["Liên hệ theo kênh", "Gợi ý cho bạn", "Nguồn lượt xem", "Lượt xem theo ngày", "Từng khách (5)"]
    assert all(x in body for x in order), body
    pos = [body.index(x) for x in order]
    assert pos == sorted(pos), pos
    assert "5 lượt · 4 khách" in body
    # tips: at most 3, T3 -> T2 -> T1 whatever order the server used
    kinds = page.eval_on_selector_all("[data-lr-tips] [data-lr-tip]", "els => els.map(e => e.getAttribute('data-lr-tip'))")
    assert kinds == ["best_src", "src_no_contact", "unseen"], kinds
    t = texts(page, "[data-lr-tips] [data-lr-tip]")
    assert t[1] == "Facebook mang 9 lượt xem nhưng chưa ai liên hệ. Giá đang cao hơn thị trường khoảng 19%.", t[1]
    assert t[2] == "2 khách chưa xem link sau 3 ngày. Nhắc lại họ.", t[2]
    # sources: TrueNest is a named source (Q10), wording of the rows
    keys = page.eval_on_selector_all("[data-lr-src]", "els => els.map(e => e.getAttribute('data-lr-src'))")
    src = dict(zip(keys, texts(page, "[data-lr-src]")))
    assert "TrueNest" in src["truenest"] and "3 xem · chưa liên hệ" in src["truenest"]
    assert "14 xem · 3 liên hệ" in src["zalo"] and "Trang cá nhân" in src["m"] and "Không rõ" in src["unknown"]
    # per client list: count, logo only on TrueNest clients, labels
    assert page.locator("[data-lr-client]").count() == 5
    assert page.locator("[data-lr-client] svg.lr-logo").count() == 2
    assert page.locator("[data-lr-client] svg.lr-logo").first.get_attribute("aria-label") == "Khách TrueNest giới thiệu"
    assert page.eval_on_selector("svg.lr-logo", "e => [e.getBoundingClientRect().width, e.getBoundingClientRect().height]") == [16, 16]
    rows = texts(page, "[data-lr-client]")
    assert rows[0].endswith("Đã chốt") and "mở 4 lần" in rows[0] and "Gọi, Zalo" in rows[0], rows[0]
    assert re.search(r"Xem \d\d/\d\d$", rows[1]), rows[1]
    assert rows[4].endswith("Chưa xem") and "mở 0 lần" not in rows[4]
    # end-of-screen notes: only the second half of the approved sentence; no «tính cho mọi căn»
    assert page.inner_text("[data-lr-note]") == "Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào."
    assert "mọi căn" not in body and "Link gửi nhiều căn" not in body
    assert page.inner_text("[data-lr-since]") == "Nguồn lượt xem và liên hệ theo kênh có từ 01/12. Trước ngày đó chỉ có tổng lượt xem."
    assert page.locator("[data-lr-cold]").count() == 0


def check_donut_colors(page):
    got = page.evaluate("""() => { const root = getComputedStyle(document.documentElement);
      const o = {}; document.querySelectorAll('.lr-donut circle').forEach(c => { o[c.getAttribute('data-ch')] = c.getAttribute('stroke'); });
      return {stroke: o, call: root.getPropertyValue('--brand-call').trim()}; }""")
    assert got["stroke"] == {"zalo": "var(--brand-zalo)", "phone": "var(--brand-call)", "telegram": "var(--brand-tg)"}, got
    assert got["call"] in ("#166a32", "#1f8a45"), got
    legend = page.eval_on_selector_all(".lr-dn .lg > div", "els => els.map(e => e.textContent.replace(/\\s+/g,' ').trim())")
    assert legend == ["Zalo2", "Gọi2", "Telegram1", "WhatsApp0"], legend
    assert page.eval_on_selector(".lr-dn .lg > div:nth-child(2) .lr-dot", "e => e.style.background") == "var(--brand-call)"
    assert page.eval_on_selector(".lr-donut text.n", "e => e.textContent") == "5"


def check_cold(page, kinds, buttons):
    assert page.locator("[data-lr-cold] .lr-sec b").inner_text() == "Vì sao chưa ai xem?"
    assert page.eval_on_selector_all("[data-lr-fix]", "els => els.map(e => e.getAttribute('data-lr-fix'))") == kinds
    got = page.eval_on_selector_all("[data-lr-fix]", "els => els.map(e => [e.querySelector('em').textContent, e.getAttribute('data-go'), e.getAttribute('data-lr-act')])")
    assert got == buttons, got
    assert "Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của bạn. Giá thị trường chỉ so khi có từ 5 căn tương tự." in page.inner_text("[data-lr-cold]")
    assert page.inner_text("[data-lr-sub]") == "18,5tr /tháng · chưa ai xem 9 ngày"
    assert page.locator("[data-lr-tip]").count() == 0 and page.locator("[data-lr-clients]").count() == 0


def edit_path(lid):
    return "/listings/%s/edit" % lid


def cold_a_buttons(lid):
    return [["Sửa giá ›", edit_path(lid), None], ["Thêm ảnh ›", edit_path(lid), None], ["Gửi cho 3 khách ›", "/listings/%s/clients" % lid, None]]


# ------------------------------------------------------------------------------------------------ card A
def test_card_premium(world):
    page = open_page(world, detail_path(world), premium(), wait="[data-lr-card] [data-lr-tile]")
    try:
        check_card_premium(page, world.lid)
        w = page.eval_on_selector("[data-lr-card] .lr-go", "e => [e.getBoundingClientRect().left, e.getBoundingClientRect().width]")
        g = page.eval_on_selector(".tn-detail-work", "e => [e.getBoundingClientRect().left, e.getBoundingClientRect().width]")
        assert abs(w[1] - g[1]) < 1.5 and abs(w[0] - g[0]) < 1.5, (w, g)         # 358 px like the row groups, no double margin
        page.click("[data-lr-go]")
        page.wait_for_selector("[data-lr-screen]", timeout=8000)
        assert "/report" in page.url
    finally:
        page._ctx.close()


def test_card_free_locked(world):
    page = open_page(world, detail_path(world), free(), wait="[data-lr-card] [data-lr-tile]")
    try:
        check_card_free(page)
    finally:
        page._ctx.close()


def test_card_empty(world):
    page = open_page(world, detail_path(world), {**empty(), "cold": None}, wait="[data-lr-card] [data-lr-empty]")
    try:
        check_empty_block(page)
    finally:
        page._ctx.close()


def test_card_four_states(world):
    # loading: skeleton while the answer is held back
    held = []
    page = open_page(world, detail_path(world), premium(), hold=held, wait="[data-lr-card] .lr-sk")
    try:
        assert page.locator("[data-lr-card] .lr-sk").count() == 6
        held[0].fulfill(status=200, content_type="application/json", body=json.dumps(premium()))
        page.wait_for_selector("[data-lr-card] [data-lr-tile]", timeout=15000)
    finally:
        page._ctx.close()
    # network error: only the card shows one line + retry, the rest of the detail stays usable
    page = open_page(world, detail_path(world), abort=True, wait="[data-lr-error]")
    try:
        assert "Chưa tải được trang. Kiểm tra mạng rồi thử lại." in page.inner_text("[data-lr-error]")
        assert page.locator("[data-lr-error] [data-retry]").count() == 1
        assert page.locator(".tn-detail-work").first.is_visible()
    finally:
        page._ctx.close()
    # 401: the shared session-expired text, no retry
    page = open_page(world, detail_path(world), premium(), status=401, wait="[data-lr-error]")
    try:
        assert "hết hạn" in page.inner_text("[data-lr-error]") and page.locator("[data-lr-error] [data-retry]").count() == 0
    finally:
        page._ctx.close()


# ------------------------------------------------------------------------------------------------ screen B
def test_screen_full_sections_and_order(world):
    page = open_page(world, report_path(world), premium(), wait="[data-lr-tile]")
    try:
        check_screen_full(page, world.lid)
        check_donut_colors(page)
        assert page.locator(".actionbar:visible").count() == 0      # lookup screen: no bottom button
    finally:
        page._ctx.close()


def test_screen_range_switch_refetches(world):
    seen = []
    page = open_page(world, report_path(world), lambda r: premium(range=r), wait="[data-lr-tile]", requests=seen)
    try:
        assert any("range=30d" in u for u in seen)
        page.click("[data-lr-range='7d']")
        page.wait_for_function("document.querySelector('[data-lr-range][aria-selected=true]').textContent.trim() === '7 ngày'")
        page.click("[data-lr-range='all']")
        page.wait_for_function("document.querySelector('[data-lr-range][aria-selected=true]').textContent.trim() === 'Tất cả'")
        assert any("range=7d" in u for u in seen) and any("range=all" in u for u in seen)
    finally:
        page._ctx.close()


def test_screen_free_locked(world):
    page = open_page(world, report_path(world), free(), wait="[data-lr-lock]")
    try:
        assert page.locator("[data-lr-tile].lk").count() == 3 and page.locator("[data-lr-lock] button").inner_text().strip() == "Xem gói Premium"
        for s in ("[data-lr-channels]", "[data-lr-tips]", "[data-lr-sources]", "[data-lr-daily]", "[data-lr-clients]"):
            assert page.locator(s).count() == 0, s
    finally:
        page._ctx.close()


def test_screen_empty(world):
    page = open_page(world, report_path(world), {**empty(), "cold": None}, wait="[data-lr-empty]")
    try:
        check_empty_block(page)
    finally:
        page._ctx.close()


def test_screen_four_states(world):
    held = []
    page = open_page(world, report_path(world), premium(), hold=held, wait=".lr-sk")
    try:
        assert page.locator(".lr-sk").count() >= 6
        held[0].fulfill(status=200, content_type="application/json", body=json.dumps(premium()))
        page.wait_for_selector("[data-lr-tile]", timeout=15000)
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), abort=True, wait="[data-retry]")
    try:
        assert page.locator("[data-retry]").count() == 1
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), premium(), status=401, wait=".msg")
    try:
        assert "hết hạn" in page.inner_text(".msg") and page.locator("[data-retry]").count() == 0
    finally:
        page._ctx.close()


def test_cold_section_buttons_go_to_the_right_screens(world):
    lid = world.lid
    page = open_page(world, report_path(world), cold(FIX_A), wait="[data-lr-cold]")
    try:
        check_cold(page, ["price", "photos", "send"], cold_a_buttons(lid))
        body = page.inner_text("[data-lr-cold]")
        assert "Giá 18,5tr cao hơn thị trường 19%" in body and "Giá giữa của 12 căn 1PN tương tự ở Sơn Trà là 15,5tr." in body
        assert "Mới có 2 ảnh" in body and "Thêm ảnh phòng ngủ, bếp, view để khách thấy rõ căn." in body
        assert "3 khách của bạn có nhu cầu phù hợp nhưng chưa được gửi căn này" in body and "Ngân sách và khu vực khớp với căn." in body, repr(body)
        assert page.locator("[data-lr-tile]").count() == 6 and set(texts(page, "[data-lr-tile] b")) == {"0"}     # six zero tiles
        page.click("[data-lr-fix=send]")
        page.wait_for_url(re.compile(r"/clients(\?|$)"), timeout=8000)
    finally:
        page._ctx.close()


def test_cold_section_second_kind_set(world):
    lid = world.lid
    calls = []
    page = open_page(world, report_path(world), cold(FIX_B), wait="[data-lr-cold]")
    try:
        def ok(kind, body):
            def h(r):
                calls.append((kind, r.request.method))
                r.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            return h
        page.context.route(re.compile(r"/api/listings/confirm-available"), ok("confirm", {"ok": [lid], "failed": []}))
        page.context.route(re.compile(r"/api/broker-page/hidden"), ok("unhide", {"ok": True}))
        check_cold(page, ["missing", "stale", "hidden"],
                   [["Sửa thông tin ›", edit_path(lid), None], ["Xác nhận còn trống ›", None, "confirm"], ["Hiện lại trên trang ›", None, "unhide"]])
        body = page.inner_text("[data-lr-cold]")
        assert "Còn thiếu diện tích, nội thất" in body and "Điền đủ để khách so được căn này với căn khác." in body
        assert "Lần cuối xác nhận còn trống 31 ngày trước" in body and "Xác nhận lại để khách biết căn vẫn còn." in body
        assert "Căn đang ẩn khỏi trang cá nhân" in body and "Khách mở trang của bạn không thấy căn này." in body
        page.click("[data-lr-fix=stale]")
        page.wait_for_timeout(700)
        page.click("[data-lr-fix=hidden]")
        page.wait_for_timeout(700)
        assert ("confirm", "POST") in calls and ("unhide", "PUT") in calls, calls
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), cold(FIX_C), wait="[data-lr-cold]")
    try:
        body = page.inner_text("[data-lr-cold]")
        assert "Thẻ căn hiện 12 lần trên trang nhưng chưa ai bấm" in body and "Thử đổi ảnh bìa hoặc ghi giá rõ hơn." in body and "Đổi ảnh bìa ›" in body
    finally:
        page._ctx.close()


def test_startapp_lr_opens_screen_b(world):
    page = open_page(world, "/v3/", premium(), start="lr_" + world.hexid, wait="[data-lr-tile]")
    try:
        assert page.inner_text("[data-lr-sub]").startswith("18,5tr")
        assert "/report" in page.url
    finally:
        page._ctx.close()


def test_startapp_mapping_in_router():
    src = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    assert "/^lr_([0-9a-f]{12})$/" in src and "'/listings/tg:' + listingReport[1] + '/report'" in src


# ------------------------------------------------------------------------------------------------ approved wording / English
def test_approved_flags_are_on_and_other_reasons_show_exactly(world):
    js = (V3 / "pages-report.js").read_text(encoding="utf-8")
    assert "var T2_REASON_APPROVED = true;" in js and "var DATA_SINCE_NOTE_APPROVED = true;" in js
    payload = premium()
    payload["tips"] = [{"kind": "src_no_contact", "src": "facebook", "views": 9, "reason": "photos", "count": 3}, {"kind": "unseen", "n": 1}]
    page = open_page(world, report_path(world), payload, wait="[data-lr-tips]")
    try:
        t = texts(page, "[data-lr-tip]")
        assert t[0] == "Facebook mang 9 lượt xem nhưng chưa ai liên hệ. Căn mới có 3 ảnh, thêm ảnh để khách thấy rõ căn.", t[0]
    finally:
        page._ctx.close()
    payload["tips"] = [{"kind": "src_no_contact", "src": "facebook", "views": 9, "reason": "state_price"}]
    page = open_page(world, report_path(world), payload, wait="[data-lr-tips]")
    try:
        assert texts(page, "[data-lr-tip]")[0] == "Facebook mang 9 lượt xem nhưng chưa ai liên hệ. Bài đăng Facebook nên ghi rõ giá và thêm ảnh."
    finally:
        page._ctx.close()


def test_since_note_hidden_when_range_starts_after_data(world):
    page = open_page(world, report_path(world), premium(first_day="2026-12-05"), wait="[data-lr-sources]")
    try:
        assert page.locator("[data-lr-since]").count() == 0
    finally:
        page._ctx.close()


def test_english_screen_uses_english_wording_and_ddmm_dates(world):
    page = open_page(world, report_path(world), premium(), lang="en", wait="[data-lr-tile]")
    try:
        body = page.inner_text("[data-lr-body]").split("\n", 1)[1]            # without the listing title (fixture data, Vietnamese)
        for s in ("Tips for you", "View sources", "Views by day", "Clients (5)", "Contacts by channel", "5 contacts · 4 clients",
                  "14 views · 3 contacts", "9 views · no contact yet", "My page", "Unknown",
                  "Clients who view through Zalo contact you most: 3 out of 14 views. Send this listing to clients via Zalo first.",
                  "Facebook brought 9 views but nobody has made contact. The price is about 19% above the market.",
                  "View sources and contacts by channel are available from 01/12."):
            assert s in body, s
        assert page.inner_text("[data-lr-sub]") == "18.5M /month"
        stray = re.findall(r".{0,20}[ạảãâầấậẩẫăằắặẳẵềếệểễ].{0,20}", body)
        assert not stray, stray[:3]
    finally:
        page._ctx.close()


# ------------------------------------------------------------------------------------------------ four palettes x light / dark through tokens
CONTRAST_JS = """() => { const lum = c => { let m = c.match(/[\\d.]+/g).map(Number); if (/^color\\(/.test(c)) m = m.slice(0, 3).map(v => v * 255); const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  return .2126 * f(m[0]) + .7152 * f(m[1]) + .0722 * f(m[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const out = {}; const b = document.querySelector('.lr-oa b'), cell = b.parentElement;
  out.tile = ratio(getComputedStyle(b).color, getComputedStyle(cell).backgroundColor);
  out.state = Math.min(...[...document.querySelectorAll('.lr-st')].map(st => ratio(getComputedStyle(st).color, getComputedStyle(st).backgroundColor)));
  const sub = document.querySelector('.lr-note'); out.note = ratio(getComputedStyle(sub).color, getComputedStyle(document.body).backgroundColor);
  return out; }"""


@pytest.mark.parametrize("palette", ["cl", "clm", "clo", "clb"])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_palettes_render_through_tokens(world, palette, scheme):
    page = open_page(world, report_path(world), premium(), scheme=scheme, palette=palette, wait="[data-lr-tile]")
    try:
        assert page.evaluate("document.documentElement.getAttribute('data-palette')") == palette
        check_donut_colors(page)
        res = page.evaluate(CONTRAST_JS)
        assert res["tile"] >= 4.5 and res["state"] >= 4.5 and res["note"] >= 4.5, res
    finally:
        page._ctx.close()


# ------------------------------------------------------------------------------------------------ static gates
def test_no_hex_color_and_no_forbidden_apis_in_new_files():
    for name in ("report3.css", "pages-report.js"):
        text = (V3 / name).read_text(encoding="utf-8")
        assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", text), name
    js = (V3 / "pages-report.js").read_text(encoding="utf-8")
    for bad in ("fetch(", "window.Telegram", "location.", "XMLHttpRequest", "localStorage"):
        assert bad not in js, bad
    listings = (V3 / "pages-listings.js").read_text(encoding="utf-8")
    assert "Hoạt động" not in listings and "TrueNestReport.mountCard" in listings
    tok = (V3 / "tokens.css").read_text(encoding="utf-8")
    assert "--brand-call:#166a32" in tok and "--brand-call:#1f8a45" in tok


def test_new_files_registered_for_brokers_only():
    html = (V3 / "index.html").read_text(encoding="utf-8")
    assert "pages-report.js" in html and "report3.css" in html
    assert "'pages-report'" in re.search(r"var BROKER_ONLY = \[(.*?)\];", html, re.S).group(1)


# ------------------------------------------------------------------------------------------------ mutations (a served copy only)
def expect_red(world, mutate, path, payload, check, wait, **kw):
    page = open_page(world, path, payload, mutate=mutate, wait=wait, **kw)
    try:
        with pytest.raises((AssertionError, PWTimeout)):      # a check that cannot even find its element is red too
            check(page)
    finally:
        page._ctx.close()


def test_mutation_reverse_tip_order_goes_red(world):
    expect_red(world, [("var TIP_RANK = { best_src: 0, src_no_contact: 1, unseen: 2 };", "var TIP_RANK = { best_src: 2, src_no_contact: 1, unseen: 0 };")],
               report_path(world), premium(), lambda p: check_screen_full(p, world.lid), "[data-lr-tile]")


def test_mutation_one_word_changed_in_approved_sentence_goes_red(world):
    expect_red(world, [("Giá đang cao hơn thị trường khoảng {p}%.", "Giá đang cao hơn thị trường chừng {p}%.")],
               report_path(world), premium(), lambda p: check_screen_full(p, world.lid), "[data-lr-tile]")


def test_mutation_call_colour_changed_goes_red(world):
    expect_red(world, [("phone: '--brand-call'", "phone: '--b-primary'")], report_path(world), premium(), check_donut_colors, "[data-lr-tile]")


def test_mutation_free_lock_removed_goes_red(world):
    expect_red(world, [("if (d.locked) return cardSec(premiumChip())", "if (false) return cardSec(premiumChip())")],
               detail_path(world), free(), check_card_free, "[data-lr-card] [data-lr-tile]")


def test_mutation_cold_button_wrong_target_goes_red(world):
    expect_red(world, [("T('Sửa giá'), { to: edit }", "T('Sửa giá'), { to: '/listings' }")],
               report_path(world), cold(FIX_A), lambda p: check_cold(p, ["price", "photos", "send"], cold_a_buttons(world.lid)), "[data-lr-cold]")


def test_mutation_since_note_switched_off_goes_red(world):
    expect_red(world, [("var DATA_SINCE_NOTE_APPROVED = true;", "var DATA_SINCE_NOTE_APPROVED = false;")],
               report_path(world), premium(), lambda p: check_screen_full(p, world.lid), "[data-lr-tile]")


def test_mutation_t2_reason_switched_off_goes_red(world):
    expect_red(world, [("var T2_REASON_APPROVED = true;", "var T2_REASON_APPROVED = false;")],
               report_path(world), premium(), lambda p: check_screen_full(p, world.lid), "[data-lr-tile]")


def test_mutation_old_note_half_returns_goes_red(world):
    expect_red(world, [("Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.", "Link gửi nhiều căn: lượt xem link được tính cho mọi căn trong link. Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.")],
               report_path(world), premium(), lambda p: check_screen_full(p, world.lid), "[data-lr-tile]")


# ------------------------------------------------------------------------------------------------ screenshots (LR4_SHOTS=1 python -m pytest tests/test_listingreport_l4.py -k shots)
import os  # noqa: E402

SHOT_DIR = ROOT / "ui" / "listingreport-code-2026-12-12"


def _shot(page, name, scroll_to=None):
    if scroll_to:
        page.evaluate("s => { const e = document.querySelector(s); if (e) window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 70); }", scroll_to)
    else:
        page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(250)
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOT_DIR / name))


@pytest.mark.skipif(not os.environ.get("LR4_SHOTS"), reason="screenshots only on request")
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shots(world, scheme):
    tag = "s" if scheme == "light" else "t"
    cards = [("a-premium", premium()), ("a-free", free()), ("a-empty", {**empty(), "cold": None})]
    for name, payload in cards:
        page = open_page(world, detail_path(world), payload, scheme=scheme, wait="[data-lr-card] .lr-sec")
        try:
            page.wait_for_selector("[data-lr-card] .lr-card, [data-lr-card] [data-lr-tile]", timeout=8000)
            _shot(page, "l4-%s-%s.png" % (name, tag), "[data-lr-card]")
        finally:
            page._ctx.close()
    page = open_page(world, report_path(world), premium(), scheme=scheme, wait="[data-lr-tile]")
    try:
        _shot(page, "l4-b-dau-%s.png" % tag)
        _shot(page, "l4-b-kenh-goi-y-%s.png" % tag, "[data-lr-channels]")
        _shot(page, "l4-b-nguon-ngay-%s.png" % tag, "[data-lr-sources]")
        _shot(page, "l4-b-tung-khach-%s.png" % tag, "[data-lr-clients]")
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), cold(FIX_A), scheme=scheme, wait="[data-lr-cold]")
    try:
        _shot(page, "l4-b-vi-sao-chua-xem-%s.png" % tag)
        _shot(page, "l4-b-vi-sao-chua-xem-duoi-%s.png" % tag, "[data-lr-cold]")
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), free(), scheme=scheme, wait="[data-lr-lock]")
    try:
        _shot(page, "l4-b-mien-phi-%s.png" % tag)
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), {**empty(), "cold": None}, scheme=scheme, wait="[data-lr-empty]")
    try:
        _shot(page, "l4-b-rong-%s.png" % tag)
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), premium(), scheme=scheme, hold=[], wait=".lr-sk")
    try:
        _shot(page, "l4-b-dang-tai-%s.png" % tag)
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), abort=True, scheme=scheme, wait="[data-retry]")
    try:
        _shot(page, "l4-b-loi-mang-%s.png" % tag)
    finally:
        page._ctx.close()
    page = open_page(world, report_path(world), premium(), scheme=scheme, status=401, wait=".msg")
    try:
        _shot(page, "l4-b-het-phien-%s.png" % tag)
    finally:
        page._ctx.close()


# ------------------------------------------------------------------------------------------------ REPORTTAB 12/12
def test_reporttab_failed_range_tap_can_be_retried(world):
    """A network error while switching the 7/30/all tab must not mark that tab as chosen: tapping it again reloads."""
    seen = []
    page = open_page(world, report_path(world), lambda r: premium(range=r), wait="[data-lr-tile]", requests=seen)
    state = {"failed": 0}

    def flaky(route):
        if "range=7d" in route.request.url and not state["failed"]:
            state["failed"] = 1
            return route.fulfill(status=500, content_type="application/json", body="{}")
        return route.fallback()

    try:
        page.route(re.compile(r"/api/listing/[^/?]+/report"), flaky)
        page.click("[data-lr-range='7d']")
        page.wait_for_timeout(700)
        assert state["failed"] == 1
        assert page.locator("[data-lr-range][aria-selected=true]").text_content().strip() == "30 ngày"   # shown data is still 30d
        n7 = sum(1 for u in seen if "range=7d" in u)
        page.click("[data-lr-range='7d']")
        page.wait_for_function("document.querySelector('[data-lr-range][aria-selected=true]').textContent.trim() === '7 ngày'", timeout=8000)
        assert sum(1 for u in seen if "range=7d" in u) > n7
    finally:
        page._ctx.close()
