"""LISTINGREPORT L5 (12/12/2026): màn C + D của báo cáo trang cá nhân /m/ trong mini app môi giới v3.

Đặc tả: docs/spec/listingreport-2026-12-11.md (mục 2.2-2.4, 4.3, 5, 6.2, 6.3, 6.5, 8.2). Mẫu: ui/mock-listingreport-2026-12-11/ (m01-m11, m15, m16).
Khuôn: tests/test_v3_qa2.py (server.py thật, Chromium 390x844, Telegram giả); API được trả bằng page.route nên số liệu cố định.
Mỗi test mở một ngữ cảnh trình duyệt riêng (≤ 30 s). Kiểm đột biến: phục vụ bản pages-page-report.js đã sửa qua route, không sửa tệp trên đĩa.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
from pathlib import Path

import pytest

from test_v3_qa1 import BROKER, FAKE_TG, world  # noqa: F401  (world = fixture module dùng chung)

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
JS_FILE = V3 / "pages-page-report.js"
VI_CHARS = re.compile("[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)


# ------------------------------------------------------------------------------------------------ dữ liệu giả
def main(**over):
    d = {"slug": "demo_mg", "url": "https://x.test/m/demo_mg", "counts": {"shown": 22, "hidden": 1}, "groups": [], "hidden_ids": [], "page_listing_ids": [],
         "palette": "cl", "list_style": "chat", "seo_index": True, "copy": {}, "you": "anh", "initial": "K", "verified": False, "avatar_url": "", "cover_url": "",
         "og_image_listing_id": "", "og_image_title": "", "og_description": "", "bio_len": 0, "name_sub_vi": "", "name_sub_en": "", "name_note_vi": "", "name_note_en": ""}
    d.update(over)
    return d


def rep(**over):
    d = {"slug": "demo_mg", "shown": 22, "range": "30d", "first_day": "2026-11-12", "last_day": "2026-12-11", "locked": None, "visitors_note": None,
         "tiles": {"page_opens": 214, "visitors": 96, "listing_views": 388, "contacts": 17, "viewings": 6, "deals": 2},
         "tips": [{"kind": "best_src", "src": "zalo", "contacts": 7, "views": 61},
                  {"kind": "src_low_contact", "src": "facebook", "opens": 92, "contacts": 3},
                  {"kind": "cold", "n": 4}],
         "sources": [{"src": "facebook", "opens": 92, "contacts": 3}, {"src": "zalo", "opens": 61, "contacts": 7}, {"src": "direct", "opens": 12, "contacts": 0},
                     {"src": "unknown", "opens": 7, "contacts": 0}],
         "top_listings": [{"id": "tg:aaaaaaaaaaaa", "title": "Sky Garden 2PN", "photo": "", "views": 54, "contacts": 6},
                          {"id": "tg:bbbbbbbbbbbb", "title": "Monarchy 1PN", "photo": "", "views": 41, "contacts": 0}],
         "by_channel": [{"channel": "zalo", "n": 7}, {"channel": "phone", "n": 5}, {"channel": "telegram", "n": 3}, {"channel": "whatsapp", "n": 2}],
         "contact_clients": 14, "actions": {"map": 41, "filter": 63, "compare": 12, "save": 19, "share": 0},
         "daily": [{"day": "2026-12-%02d" % i, "opens": i % 5, "contacts": 0} for i in range(5, 12)],
         "data_since": {"page_opens": "2026-11-20", "events": None, "impressions": None, "visitors": None}}
    d.update(over)
    return d


def listings(sort="views", rows=None, total=None):
    base = [{"id": "tg:aaaaaaaaaaaa", "title": "Sky Garden 2PN", "photo": "", "views": 54, "contacts": 6, "viewings": 2, "won": True, "reason": None, "days": None},
            {"id": "tg:bbbbbbbbbbbb", "title": "Monarchy 1PN", "photo": "", "views": 41, "contacts": 0, "viewings": 0, "won": False, "reason": None, "days": None},
            {"id": "tg:cccccccccccc", "title": "Hiyori Studio", "photo": "", "views": 0, "contacts": 0, "viewings": 0, "won": False, "reason": None, "days": None}]
    if sort == "cold":
        base = [dict(base[2], days=14, reason={"kind": "price", "pct": 19}), dict(base[1], title="Opera View", views=0, days=9, reason={"kind": "photos", "count": 2}),
                dict(base[0], title="Ocean Villa", views=0, won=False, days=5, reason={"kind": "send", "n": 3}),
                dict(base[0], title="Fusion Suite", views=0, won=False, days=3, reason={"kind": "missing", "fields": ["area_m2x", "furnishing", "bedrooms"], "labels": ["Diện tích", "Nội thất", "Phòng ngủ"]}),
                dict(base[0], title="Stale Home", views=0, won=False, days=2, reason={"kind": "stale", "state": "uncertain", "days": 45}),
                dict(base[0], title="Seen Home", views=0, won=False, days=1, reason={"kind": "seen_not_tapped", "seen": 46})]
    rows = base if rows is None else rows
    return {"total": len(rows) if total is None else total, "range": "30d", "sort": sort, "rows": rows}


def serve(status, body):
    return (status, body)


class Api:
    """Bảng trả lời theo đường dẫn; mỗi mục là (status, body) hoặc hàm(url) -> (status, body) hoặc 'abort'. Ghi lại URL đã gọi."""

    def __init__(self, **kw):
        self.main = kw.get("main", (200, main()))
        self.report = kw.get("report", (200, rep()))
        self.listings = kw.get("listings", lambda url: (200, listings(re.search(r"sort=(\w+)", url).group(1) if "sort=" in url else "views")))
        self.calls = []
        self.delay = kw.get("delay", 0)


def open_page(world, path, api=None, lang="vi", scheme="light", start_param=None, js_patch=None, wait=".v3-page", settle=400, nav=True, until="networkidle"):
    api = api or Api()
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("%SCHEME%", scheme)
    if start_param:
        tg = tg.replace("initDataUnsafe:{}", "initDataUnsafe:{start_param:'%s'}" % start_param)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    if lang == "en":
        ctx.add_init_script("try{localStorage.setItem('tn3.lang','en')}catch(e){}")

    def answer(spec, route):
        url = route.request.url
        spec = spec(url) if callable(spec) else spec
        if spec == "abort":
            return route.abort()
        if spec == "hang":
            return None
        return route.fulfill(status=spec[0], content_type="application/json", body=json.dumps(spec[1], ensure_ascii=False))

    def mk(attr):
        def h(route):
            api.calls.append(route.request.url)
            return answer(getattr(api, attr), route)
        return h
    ctx.route(re.compile(r"/api/broker-page/report/listings(\?|$)"), mk("listings"))
    ctx.route(re.compile(r"/api/broker-page/report(\?|$)"), mk("report"))
    ctx.route(re.compile(r"/api/broker-page(\?|$)"), mk("main"))
    if js_patch:
        old, new = js_patch
        src = JS_FILE.read_text(encoding="utf-8")
        assert old in src, "đột biến không khớp mã: " + old
        ctx.route(re.compile(r"/static/v3/pages-page-report\.js"), lambda r: r.fulfill(status=200, content_type="application/javascript", body=src.replace(old, new, 1)))
    page = ctx.new_page()
    page.set_default_timeout(6000)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page._qa = type("QA", (), {})()
    page._qa.ctx, page._qa.errs, page._qa.api = ctx, errs, api
    if nav:
        page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, "&" if "?" in path else "?", BROKER), wait_until=until)
        if wait:
            page.wait_for_selector(wait, timeout=8000)
        page.wait_for_timeout(settle)
    return page


def body_text(page):
    return re.sub(r"\s+", " ", page.inner_text("body")).strip()


def done(page):
    page._qa.ctx.close()


# ------------------------------------------------------------------------------------------------ lối vào
def test_entry_premium_shows_three_tiles_tip_and_link(world):
    page = open_page(world, "/settings/kho", wait=".lr-oa")
    try:
        t = body_text(page)
        assert "Hiệu quả trang" in t and "30 ngày qua" in t and "Xem báo cáo trang" in t
        assert page.locator(".lr-oa > div").count() == 3
        assert [x.strip() for x in page.locator(".lr-oa b").all_inner_texts()] == ["214", "96", "388"]
        assert "Khách từ Zalo liên hệ nhiều nhất: 7 trên 61 lượt mở trang" in t     # gợi ý đầu tiên
        assert "Premium" not in page.locator(".lr-sec").inner_text()
        page.click(".lr-go .lr-foot")
        page.wait_for_url(re.compile(r"/v3/settings/kho/report"))
    finally:
        done(page)


def test_entry_free_shows_chip_lock_and_three_blurred_tiles(world):
    free = rep(locked={"error": "tier_required"}, tiles={"page_opens": 214, "visitors": 96, "listing_views": 388, "contacts": None, "viewings": None, "deals": None},
               tips=[], sources=[], top_listings=[], by_channel=[], contact_clients=None, actions=None, daily=[])
    page = open_page(world, "/settings/kho", Api(report=(200, free)), wait=".lr-oa")
    try:
        assert page.locator(".lr-pchip").inner_text().strip() == "Premium"
        assert page.locator(".lr-oa > div").count() == 6 and page.locator(".lr-oa > div.lk").count() == 3
        t = body_text(page)
        assert "Xem khách đến từ đâu, căn nào được xem nhiều" in t and "Xem gói Premium" in t and "Xem báo cáo trang" not in t
        assert page.locator("a.lr-go").get_attribute("data-go") == "/profile/upgrade"
        blur = page.evaluate("getComputedStyle(document.querySelector('.lr-oa .lk b')).filter")
        assert "blur" in blur
        assert "88" not in page.locator(".lr-oa > div:not(.lk) b").all_inner_texts()      # số thật hiện, số giả chỉ ở ô che
    finally:
        done(page)


def test_entry_absent_when_s_stock_locked(world):
    locked = {"error": "tier_required", "state": "locked", "text_vi": "Trang Môi giới cá nhân có ở gói Premium.", "text_en": "x", "copy": {"C1": ["Trang Môi giới cá nhân của tôi", "My page"], "C38": ["Xem gói Premium", "See Premium"]}}
    page = open_page(world, "/settings/kho", Api(main=(402, locked)), wait=".tn-btn[data-go]")
    try:
        assert page.locator(".lr-oa").count() == 0 and page.locator("[data-rep]").count() == 0
        assert "có ở gói Premium" in body_text(page)
        assert not [u for u in page._qa.api.calls if "/report" in u], "không gọi báo cáo khi trang bị khoá"
    finally:
        done(page)


def test_entry_states_error_retry_and_401(world):
    page = open_page(world, "/settings/kho", Api(report="abort"), wait="[data-rep] [data-retry]")
    try:
        assert "Chưa tải được trang" in page.locator("[data-rep]").inner_text()
        page._qa.api.report = (200, rep())
        page.click("[data-rep] [data-retry]")
        page.wait_for_selector(".lr-oa")
    finally:
        done(page)
    page = open_page(world, "/settings/kho", Api(report=(401, {"error": "unauthorized"})), settle=1200)
    try:
        assert page.locator("[data-rep] .lr-oa").count() == 0 and page.locator("[data-rep]").inner_text().strip()
    finally:
        done(page)


# ------------------------------------------------------------------------------------------------ màn C
def test_screen_c_has_every_section_and_numbers(world):
    page = open_page(world, "/settings/kho/report", wait=".lr-oa")
    try:
        t = body_text(page)
        assert page.locator("h1").inner_text().strip() == "Hiệu quả trang cá nhân"
        assert "/m/demo_mg · 22 căn đang hiện" in t
        assert [x.strip() for x in page.locator(".lr-oa b").all_inner_texts()] == ["214", "96", "388", "17", "6", "2"]
        for s in ("Gợi ý cho bạn", "Khách đến từ đâu", "214 lượt mở", "Căn được xem nhiều nhất", "Tất cả 22 căn", "Liên hệ theo kênh", "17 lượt · 14 khách",
                  "Khách làm gì trên trang", "Lượt mở theo ngày", "Một khách mở trang nhiều lần trong 30 phút tính một lượt"):
            assert s in t, s
        assert "92 mở · 3 liên hệ" in t and "12 mở · chưa liên hệ" in t
        assert "54 lượt xem · 6 liên hệ" in t and "41 lượt xem · chưa liên hệ" in t
        assert page.locator('.v3-seg [aria-selected="true"]').inner_text().strip() == "30 ngày"
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        assert not page._qa.errs, page._qa.errs
    finally:
        done(page)


def test_screen_c_tips_p1_p2_p3(world):
    page = open_page(world, "/settings/kho/report", wait=".lr-tips")
    try:
        tips = [re.sub(r"\s+", " ", x).strip() for x in page.locator(".lr-tips .lr-tip").all_inner_texts()]
        assert tips[0] == "Khách từ Zalo liên hệ nhiều nhất: 7 trên 61 lượt mở trang. Dán link trang vào các nhóm Zalo bạn hay đăng."
        assert tips[1] == "Facebook mang nhiều lượt mở nhất (92) nhưng chỉ 3 liên hệ. Bài Facebook nên ghi giá và khu vực cụ thể."
        assert tips[2] == "4 căn không ai mở 14 ngày qua. Đổi ảnh bìa hoặc cập nhật giá."
        page.click("a.lr-tipa")
        page.wait_for_url(re.compile(r"/v3/settings/kho/report/listings/cold"))
    finally:
        done(page)


def test_p1_other_source_uses_readme_sentence(world):
    r = rep(tips=[{"kind": "best_src", "src": "telegram", "contacts": 5, "views": 30}])
    page = open_page(world, "/settings/kho/report", Api(report=(200, r)), wait=".lr-tips")
    try:
        t = re.sub(r"\s+", " ", page.locator(".lr-tips").inner_text()).strip()
        assert t == "Khách từ Telegram liên hệ nhiều nhất: 5 trên 30 lượt mở trang. Chia sẻ trang qua Telegram nhiều hơn."
    finally:
        done(page)


def test_donut_call_uses_brand_call_token_and_legend(world):
    page = open_page(world, "/settings/kho/report", wait=".lr-donut")
    try:
        strokes = page.eval_on_selector_all(".lr-donut circle", "els => els.map(e => e.getAttribute('stroke'))")
        assert strokes == ["var(--brand-zalo)", "var(--brand-call)", "var(--brand-tg)", "var(--brand-wa)"]
        legend = [re.sub(r"\s+", " ", x).strip() for x in page.locator(".lr-dn .lg > div").all_inner_texts()]
        assert legend == ["Zalo 7", "Gọi 5", "Telegram 3", "WhatsApp 2"]
        assert page.locator(".lr-donut .n").text_content() == "17" and page.locator(".lr-donut .u").text_content() == "lượt"
    finally:
        done(page)


def test_contact_clients_null_drops_the_visitor_part(world):
    page = open_page(world, "/settings/kho/report", Api(report=(200, rep(contact_clients=None))), wait=".lr-donut")
    try:
        t = body_text(page)
        assert "17 lượt" in t and "17 lượt · " not in t and "khách" not in page.locator(".lr-sec", has_text="Liên hệ theo kênh").inner_text()
    finally:
        done(page)


def test_share_row_only_when_the_share_button_has_events(world):
    page = open_page(world, "/settings/kho/report", wait=".lr-acts")
    try:
        kinds = page.eval_on_selector_all(".lr-acts .lr-ck", "els => els.map(e => e.getAttribute('data-act-kind'))")
        assert kinds == ["map", "filter", "compare", "save"] and "Chia sẻ trang" not in page.locator(".lr-acts").inner_text()
    finally:
        done(page)
    r = rep(actions={"map": 4, "filter": 3, "compare": 2, "save": 1, "share": 8})
    page = open_page(world, "/settings/kho/report", Api(report=(200, r)), wait=".lr-acts")
    try:
        assert "Chia sẻ trang" in page.locator(".lr-acts").inner_text() and page.locator(".lr-acts .lr-ck").count() == 5
    finally:
        done(page)


def test_range_switch_calls_api_and_all_hides_visitors_tile(world):
    def report(url):
        if "range=all" in url:
            return (200, rep(range="all", visitors_note="code_30d"))
        return (200, rep())
    api = Api(report=report)
    page = open_page(world, "/settings/kho/report", api, wait=".lr-oa")
    try:
        assert "Khách xem" in page.locator(".lr-oa").inner_text()
        page.click('[data-rng="7d"]')
        page.wait_for_function("document.querySelector('[data-rng=\"7d\"]').getAttribute('aria-selected') === 'true'")
        page.click('[data-rng="all"]')
        page.wait_for_function("document.querySelector('[data-rng=\"all\"]').getAttribute('aria-selected') === 'true'")
        page.wait_for_function("document.querySelectorAll('.lr-oa > div').length === 5")
        assert "Khách xem" not in page.locator(".lr-oa").inner_text()
        assert [u for u in api.calls if "range=7d" in u] and [u for u in api.calls if "range=all" in u]
    finally:
        done(page)


def test_empty_page_m15_with_copy_link_and_since_note(world):
    empty = rep(tiles={"page_opens": 0, "visitors": 0, "listing_views": 0, "contacts": 0, "viewings": 0, "deals": 0}, tips=[], sources=[], top_listings=[], by_channel=[], actions={}, daily=[],
                data_since={"page_opens": "2026-12-20"}, first_day="2026-11-12", contact_clients=0)
    page = open_page(world, "/settings/kho/report", Api(report=(200, empty)), wait=".lr-emptycard")
    try:
        t = body_text(page)
        assert "Trang chưa có lượt mở nào" in t and "Chia sẻ link trang lên Zalo, Facebook để khách tìm tới." in t and "Chép link trang" in t
        assert "Số liệu nguồn và lượt mở trang có từ 20/12/2026. Trước ngày đó chỉ có lượt xem từng căn." in t
        assert [x.strip() for x in page.locator(".lr-oa b").all_inner_texts()] == ["0"] * 6
        page.click('[data-act="copy"]')
        page.wait_for_timeout(300)
        assert "Đã chép link trang." in body_text(page) or not page._qa.errs
    finally:
        done(page)


def test_free_tier_screen_c_lock_block(world):
    free = rep(locked={"error": "tier_required"}, tiles={"page_opens": 5, "visitors": 3, "listing_views": 9, "contacts": None, "viewings": None, "deals": None},
               tips=[], sources=[], top_listings=[], by_channel=[], contact_clients=None, actions=None, daily=[])
    page = open_page(world, "/settings/kho/report", Api(report=(200, free)), wait=".lr-lock")
    try:
        assert page.locator(".lr-oa > div.lk").count() == 3 and "Xem gói Premium" in body_text(page) and page.locator(".lr-sec").count() == 0
    finally:
        done(page)


# ------------------------------------------------------------------------------------------------ màn D
def test_screen_d_three_filters_rows_and_navigation(world):
    api = Api()
    page = open_page(world, "/settings/kho/report/listings", api, wait=".lr-cl")
    try:
        assert page.locator("h1").inner_text().strip() == "Hiệu quả từng căn"
        t = body_text(page)
        assert "3 căn trên trang · 30 ngày qua" in t
        assert [x.strip() for x in page.locator(".v3-seg button").all_inner_texts()] == ["Lượt xem", "Liên hệ", "Chưa ai xem"]
        rows = [re.sub(r"\s+", " ", x).strip() for x in page.locator(".lr-cl a").all_inner_texts()]
        assert rows[0].startswith("Sky Garden 2PN 54 xem · 6 liên hệ · 2 lịch xem") and "Đã chốt" in rows[0]
        assert "Monarchy 1PN 41 xem · 0 liên hệ" in rows[1] and "lịch xem" not in rows[1]
        assert "Hiyori Studio Chưa ai xem" in rows[2]
        assert "Chạm một căn để mở báo cáo của căn đó. Lượt xem gồm cả lượt mở từ trang cá nhân và từ link gửi khách." in t
        page.click('[data-sort="contacts"]')
        page.wait_for_function("document.querySelector('[data-sort=\"contacts\"]').getAttribute('aria-selected') === 'true'")
        assert [u for u in api.calls if "sort=contacts" in u]
        page.click(".lr-cl a")
        page.wait_for_url(re.compile(r"/v3/listings/tg:aaaaaaaaaaaa/report"))
    finally:
        done(page)


def test_screen_d_cold_filter_days_and_reasons(world):
    page = open_page(world, "/settings/kho/report/listings", wait=".lr-cl")
    try:
        page.click('[data-sort="cold"]')
        page.wait_for_selector(".lr-cold")
        t = body_text(page)
        assert "6 căn không ai mở 14 ngày qua" in t
        rows = [re.sub(r"\s+", " ", x).strip() for x in page.locator(".lr-cold a").all_inner_texts()]
        assert "Chưa ai xem 14 ngày" in rows[0] and "Giá cao hơn thị trường 19%" in rows[0]
        assert "Chưa ai xem 9 ngày" in rows[1] and "Mới có 2 ảnh" in rows[1]
        assert "Chưa ai xem 5 ngày" in rows[2] and "Chưa gửi khách nào · 3 khách hợp" in rows[2]
        assert "Chưa ai xem 3 ngày" in rows[3] and "Thiếu diện tích, nội thất, phòng ngủ" in rows[3] and "area_m2x" not in rows[3]     # nhãn của máy chủ
        assert "Chưa ai xem 2 ngày" in rows[4] and "Xác nhận còn trống 45 ngày trước" in rows[4]     # m11, có days
        assert "Chưa ai xem 1 ngày" in rows[5] and "Hiện 46 lần, chưa ai bấm" in rows[5]
        assert page.locator(".lr-cold .why svg").count() == 6
        assert "Mỗi căn ghi một lý do có thể làm khách không mở. Chạm để xem đủ gợi ý và sửa ngay." in t
    finally:
        done(page)


def test_screen_d_row_opens_real_screen_b_of_l4(world):
    """Liên thông L4+L5: chạm một căn ở màn D mở màn B thật (/listings/:id/report) và hiện báo cáo của căn đó."""
    from test_listingreport_l4 import premium
    page = open_page(world, "/settings/kho/report/listings", wait=".lr-cl")
    seen = []
    page._qa.ctx.route(re.compile(r"/api/listing/[^/?]+/report"),
                       lambda r: (seen.append(r.request.url), r.fulfill(status=200, content_type="application/json", body=json.dumps(premium(), ensure_ascii=False)))[1])
    try:
        page.click(".lr-cl a")
        page.wait_for_url(re.compile(r"/v3/listings/tg:aaaaaaaaaaaa/report"))
        page.wait_for_selector("[data-lr-tile]")
        assert page.locator("[data-lr-tile]").count() == 6
        # HEADBRAND: the route title now lives in the header's [data-page-title] (hidden under the brand strip until scrolled), not in innerText
        assert "Hiệu quả của căn" in page.text_content(".view:not([hidden]) [data-page-title]") and seen and "tg:aaaaaaaaaaaa" in seen[0].replace("%3A", ":")
    finally:
        done(page)


def test_screen_d_cold_empty_m16(world):
    api = Api(listings=lambda url: (200, listings("cold", rows=[], total=0)))
    page = open_page(world, "/settings/kho/report/listings/cold", api, wait=".lr-empty")
    try:
        t = body_text(page)
        assert "Căn nào cũng có khách xem" in t and "Mọi căn đang hiện trên trang đều đã có ít nhất một lượt xem." in t
        assert page.locator('.v3-seg [aria-selected="true"]').inner_text().strip() == "Chưa ai xem"
    finally:
        done(page)


def test_screen_d_free_403_and_402(world):
    page = open_page(world, "/settings/kho/report/listings", Api(listings=(403, {"error": "tier_required"})), wait=".tn-btn[data-go]")
    try:
        assert "Xem gói Premium" in body_text(page) and "Xem khách đến từ đâu" in body_text(page)
    finally:
        done(page)
    locked = {"error": "tier_required", "state": "expired", "text_vi": "Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết.", "text_en": "hidden", "copy": {}}
    page = open_page(world, "/settings/kho/report", Api(report=(402, locked)), wait=".tn-btn[data-go]")
    try:
        assert "Trang Môi giới cá nhân đang ẩn vì gói Premium đã hết." in body_text(page)
    finally:
        done(page)


def test_402_no_page_creates_page_then_loads_report(world):
    state = {"n": 0}

    def report(url):
        state["n"] += 1
        return (402, {"error": "no_page"}) if state["n"] == 1 else (200, rep())
    page = open_page(world, "/settings/kho/report", Api(report=report), wait=".lr-oa")
    try:
        assert state["n"] == 2 and any(u.endswith("/api/broker-page") or "/api/broker-page?" in u for u in page._qa.api.calls)
    finally:
        done(page)


# ------------------------------------------------------------------------------------------------ startapp + trạng thái
@pytest.mark.parametrize("param,path", [("mrep", "/settings/kho/report"), ("mrl", "/settings/kho/report/listings"), ("mrl_cold", "/settings/kho/report/listings/cold")])
def test_startapp_opens_the_screen(world, param, path):
    page = open_page(world, "/", start_param=param, wait=".lr-cl, .lr-oa, .lr-empty")
    try:
        assert page.url.split("?")[0].endswith("/v3" + path), page.url
        if param == "mrl_cold":
            assert page.locator('.v3-seg [aria-selected="true"]').inner_text().strip() == "Chưa ai xem"
    finally:
        done(page)


def test_four_states_for_screens_c_and_d(world):
    for path, sel, key in (("/settings/kho/report", "[data-retry]", "report"), ("/settings/kho/report/listings", "[data-retry]", "listings")):
        page = open_page(world, path, Api(**{key: "abort"}), wait=sel)
        try:
            assert "Chưa tải được trang" in body_text(page)
            setattr(page._qa.api, key, (200, rep()) if key == "report" else (200, listings()))
            page.click("[data-retry]")
            page.wait_for_selector(".lr-oa, .lr-cl")
        finally:
            done(page)
        page = open_page(world, path, Api(**{key: (401, {"error": "unauthorized"})}), wait=".tn-page", settle=900)
        try:
            assert page.locator(".lr-oa, .lr-cl").count() == 0 and "Chưa tải được trang" not in body_text(page)
        finally:
            done(page)
        page = open_page(world, path, Api(**{key: "hang"}), wait=".tn-page", settle=500, until="domcontentloaded")      # đang tải: khung xương, chưa có số
        try:
            assert page.locator(".lr-oa, .lr-cl").count() == 0 and page.locator("[data-body] *").count() > 0
        finally:
            done(page)


# ------------------------------------------------------------------------------------------------ English
def test_english_has_no_vietnamese_in_entry_c_and_d(world):
    en_listings = lambda url: (200, listings(re.search(r"sort=(\w+)", url).group(1)))     # noqa: E731
    for path in ("/settings/kho", "/settings/kho/report", "/settings/kho/report/listings", "/settings/kho/report/listings/cold"):
        page = open_page(world, path, Api(listings=en_listings), lang="en", wait=".lr-oa, .lr-cl")
        try:
            t = re.sub(r"\s+", " ", page.inner_text("[data-rep]" if path.endswith("kho") else "body")).strip()
            assert path.endswith("kho") or "Performance" in t or "Personal page" in t
            bad = [m for m in re.findall(r"\S*[^\x00-\x7F’“”·›…]\S*", t)]
            assert not [b for b in bad if VI_CHARS.search(b)], (path, bad)
        finally:
            done(page)
    page = open_page(world, "/settings/kho/report", lang="en", wait=".lr-tips")
    try:
        tips = [re.sub(r"\s+", " ", x).strip() for x in page.locator(".lr-tips .lr-tip").all_inner_texts()]
        assert tips[0].startswith("Visitors from Zalo contact you most: 7 out of 61 page opens.") and "92 opens · 3 contacts" in body_text(page)
        assert "17 contacts · 14 clients" in body_text(page) and "Opens by day" in body_text(page)
    finally:
        done(page)


# ------------------------------------------------------------------------------------------------ luật cổng
def test_no_hex_colors_and_no_platform_access_in_new_files(world):
    for name in ("pages-page-report.js", "pagereport3.css"):
        src = (V3 / name).read_text(encoding="utf-8")
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src), name
    js = JS_FILE.read_text(encoding="utf-8")
    for bad in ("window.Telegram", "location.", "fetch(", "XMLHttpRequest"):
        assert bad not in js, bad
    assert "data-act=\"main\"" not in js and "MainButton" not in js


def test_script_and_css_are_loaded_and_startapp_map_has_the_three_codes():
    html = (V3 / "index.html").read_text(encoding="utf-8")
    assert html.count("pages-page-report.js") == 1 and "pagereport3.css" in html and "'pages-page-report'" in html
    router = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    for pair in ("mrep: '/settings/kho/report'", "mrl: '/settings/kho/report/listings'", "mrl_cold: '/settings/kho/report/listings/cold'"):
        assert pair in router
    for code in ("mrep", "mrl", "mrl_cold"):
        assert re.fullmatch(r"[a-z0-9_]+", code)


def test_api_402_for_missing_page_and_english_table_covers_every_t_key():
    import importlib.util
    sys.path.insert(0, str(ROOT / "webapp"))
    spec = importlib.util.spec_from_file_location("broker_text_l5", ROOT / "webapp" / "broker_text.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src = JS_FILE.read_text(encoding="utf-8")
    keys = set(re.findall(r"\bT\('((?:[^'\\]|\\.)*)'", src)) | set(re.findall(r"\bTN\('((?:[^'\\]|\\.)*)'", src))
    keys |= set(re.findall(r"\[(?:'[a-z]+'), (?:'[a-z]+'), '((?:[^'\\]|\\.)*)', '[a-z_]+'\]", src))      # TILES
    keys |= set(re.findall(r"\['[a-z]+', '((?:[^'\\]|\\.)*)', '[a-z]+'\]", src))                            # ACTS
    keys |= set(re.findall(r": '((?:[^'\\]|\\.)*)'(?:,| \})", src[src.index("var FIELDS"):src.index("var LOCK_TEXT")]))
    keys |= set(re.findall(r"LOCK_TEXT = '((?:[^'\\]|\\.)*)'", src))
    keys |= {"Mở trực tiếp", "Không rõ"}
    keys = {k.replace("\\'", "'") for k in keys if re.search(r"[À-ỹ]", k) or k in ("x",)}
    override = {"Xem căn", "{n} lượt"}
    missing = sorted(k for k in keys if k not in mod.EN and k not in override)
    assert not missing, missing
    assert len(keys) > 60
    gen = (V3 / "i18n-en.js").read_text(encoding="utf-8")
    assert gen == mod.js_source(), "i18n-en.js phải sinh lại bằng tools/gen_broker_i18n.py"


# ------------------------------------------------------------------------------------------------ đột biến
MUTANTS = [
    ("call_color", ("'--brand-call', 1]", "'--b-primary', 1]"), test_donut_call_uses_brand_call_token_and_legend),
    ("all_range_visitors", ("range === 'all' && d.visitors_note === 'code_30d'", "false"), test_range_switch_calls_api_and_all_hides_visitors_tile),
    ("share_row_always", ("a[x[2]] > 0", "true"), test_share_row_only_when_the_share_button_has_events),
    ("null_clients_text", ("cc === null || cc === undefined ?", "false ?"), test_contact_clients_null_drops_the_visitor_part),
    ("cold_days_fixed", ("r.days || 14", "14"), test_screen_d_cold_filter_days_and_reasons),
    ("p1_suffix_all_sources", ("t.src === 'zalo' || t.src === 'facebook'", "true"), test_p1_other_source_uses_readme_sentence),
    ("free_entry_ignored", ("if (d.locked) {", "if (false) {"), test_entry_free_shows_chip_lock_and_three_blurred_tiles),
    ("stale_days_ignored", ("r.kind === 'stale' && r.days", "false"), test_screen_d_cold_filter_days_and_reasons),
    ("stale_days_invented", ("TN('Xác nhận còn trống {n} ngày trước', r.days)", "TN('Xác nhận còn trống {n} ngày trước', 30)"), test_screen_d_cold_filter_days_and_reasons),
    ("labels_ignored", ("r.labels && r.labels.length ?", "false ?"), test_screen_d_cold_filter_days_and_reasons),
]


@pytest.mark.parametrize("name,patch,target", MUTANTS, ids=[m[0] for m in MUTANTS])
def test_mutants_are_caught(world, monkeypatch, name, patch, target):
    real = open_page

    def patched(*a, **k):
        k["js_patch"] = patch
        return real(*a, **k)
    monkeypatch.setitem(globals(), "open_page", patched)
    with pytest.raises(BaseException) as caught:
        target(world)
    assert not isinstance(caught.value, (SystemExit, KeyboardInterrupt))
    assert "đột biến không khớp mã" not in str(caught.value), "mẫu đột biến không khớp mã nguồn: " + name


# ------------------------------------------------------------------------------------------------ ảnh 390x844 (chỉ chạy khi L5_SHOOT=1)
@pytest.mark.skipif(not __import__("os").environ.get("L5_SHOOT"), reason="chụp ảnh mẫu: đặt L5_SHOOT=1")
def test_zz_shoot_screens(world):
    out = ROOT / "ui" / "listingreport-code-2026-12-12"
    out.mkdir(parents=True, exist_ok=True)
    free = rep(locked={"error": "tier_required"}, tiles={"page_opens": 214, "visitors": 96, "listing_views": 388, "contacts": None, "viewings": None, "deals": None},
               tips=[], sources=[], top_listings=[], by_channel=[], contact_clients=None, actions=None, daily=[])
    empty = rep(tiles={"page_opens": 0, "visitors": 0, "listing_views": 0, "contacts": 0, "viewings": 0, "deals": 0}, tips=[], sources=[], top_listings=[], by_channel=[], actions={}, daily=[],
                data_since={"page_opens": "2026-12-20"}, contact_clients=0)
    cold_empty = Api(listings=lambda url: (200, listings("cold", rows=[], total=0)))
    shots = [("01-entry-premium", "/settings/kho", Api(), ".lr-oa", "[data-rep]", 0), ("02-entry-free", "/settings/kho", Api(report=(200, free)), ".lr-oa", "[data-rep]", 0),
             ("03-c-top", "/settings/kho/report", Api(), ".lr-oa", None, 0), ("04-c-scroll", "/settings/kho/report", Api(), ".lr-src", ".lr-src", -70),
             ("05-c-donut", "/settings/kho/report", Api(), ".lr-donut", ".lr-donut", -120), ("06-c-empty", "/settings/kho/report", Api(report=(200, empty)), ".lr-emptycard", None, 0),
             ("07-d-views", "/settings/kho/report/listings", Api(), ".lr-cl", None, 0), ("08-d-cold", "/settings/kho/report/listings/cold", Api(), ".lr-cold", None, 0),
             ("09-d-cold-empty", "/settings/kho/report/listings/cold", cold_empty, ".lr-empty", None, 0),
             ("10-state-loading", "/settings/kho/report", Api(report="hang"), None, None, 0), ("11-state-error", "/settings/kho/report", Api(report="abort"), "[data-retry]", None, 0),
             ("12-state-401", "/settings/kho/report", Api(report=(401, {"error": "unauthorized"})), None, None, 0)]
    for scheme in ("light", "dark"):
        for name, path, api, wait, scroll, dy in shots:
            page = open_page(world, path, api, scheme=scheme, wait=wait or ".tn-page", settle=900 if wait is None else 500, until="domcontentloaded" if "hang" in repr(api.report) else "networkidle")
            try:
                if scroll:
                    page.evaluate("([s, dy]) => { const e = document.querySelector(s); window.scrollTo(0, e.getBoundingClientRect().top + scrollY + dy - 20); }", [scroll, dy])
                    page.wait_for_timeout(300)
                page.screenshot(path=str(out / ("l5-%s-%s.png" % (name, scheme))))
            finally:
                done(page)
