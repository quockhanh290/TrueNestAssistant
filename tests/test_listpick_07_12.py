"""LISTPICK 07/12 - bộ chọn căn dùng đúng dòng căn của Quản lý căn (Khanh 07/12: "mang danh sách căn trong màn quản lý căn qua").

  1. Đặt lịch xem: dòng gợi ý "Em tìm hồ sơ trùng tên..." đã bỏ (ô nhập vẫn còn).
  2. Màn chọn căn: dòng có ảnh + tên + đường + giá + trạng thái (cùng ruột dòng Quản lý căn), ô tìm gọi API.listings({q}).
  3. Đặt lịch xem (nhiều căn): chọn 2 -> nút "Xong (2)", form hiện 2 dòng có ảnh, POST gửi đúng listing_ids.
  4. Ghi deal (một căn): chạm 1 căn là xong; form hiện 1 dòng có ảnh; POST gửi listing_id.
  5. Bốn trạng thái của màn chọn: rỗng, lỗi mạng (thử lại được), hết phiên 401.
Khuôn: tests/test_v3fix_viewing_new.py (server.py thật, Chromium 390x844, page.route).
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re

from test_v3_qa1 import ev, world  # noqa: F401
from test_v3_qa2 import FORM_WAIT, vn_day


def L(i, building, street, price, status="active"):
    return {"id": "L%d" % i, "status": status, "building_name": building, "street": street, "district": "Hải Châu", "ward": "Thạch Thang",
            "price_vnd": price, "bedroom_label": "2PN", "bathrooms": 2, "area_m2": 70,
            "photos": [{"thumbnail": "https://img.test/t%d.jpg" % i, "web_url": "https://img.test/w%d.jpg" % i}]}


LISTS = [L(1, "Sky Garden", "Nguyễn Văn Linh", 12500000), L(2, "Monarchy", "Võ Văn Kiệt", 17000000), L(3, "Hiyori", "Mỹ Khê", 9000000)]


def lmock(items=None, status=200):
    body = {"items": LISTS if items is None else items, "total": len(LISTS if items is None else items)} if status == 200 else {"error": "x", "error_vi": "Lỗi"}
    return (r"/api/listings(\?|$)", {"GET": (status, body)})


VMOCK = (r"/api/viewings(\?|$)", {"GET": (200, {"viewings": [], "awaiting_feedback": []}), "POST": (200, {"id": "v9"})})
DMOCK = (r"/api/deals(\?|$)", {"GET": (200, {"deals": []}), "POST": (200, {"id": "d9"})})
CMOCK = (r"/api/clients(\?|$)", {"GET": (200, {"clients": [{"id": "C1", "name": "Anh Nam", "phone": "0901"}]})})


PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082")


def open_v3(world, path, mocks=None, **kw):
    """Như test_v3_qa2.open_v3, thêm ảnh giả https://img.test/* (ảnh lỗi thì dòng căn tự bỏ thẻ img)."""
    from test_v3_qa2 import open_v3 as base
    import playwright.sync_api  # noqa: F401
    box = {}

    def hook(ctx):
        ctx.route(re.compile(r"https://img\.test/"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    # open_v3 điều hướng ngay trong hàm, nên đăng ký route trên browser.new_context qua bao
    orig = world.browser.new_context

    def new_context(*a, **k):
        c = orig(*a, **k); hook(c); return c
    world.browser.new_context = new_context
    try:
        return base(world, path, mocks=mocks, **kw)
    finally:
        world.browser.new_context = orig


def close_page(page):
    page._qa.ctx.close()


def open_picker(page, field):
    page.click('[data-pick="%s"]' % field)
    page.wait_for_selector(".v3-lp", timeout=4000)
    page.wait_for_timeout(300)


def rows(page):
    return ev(page, r"""return [...document.querySelectorAll('.v3-lp .v3-lr--pick')].map(r => ({id: r.getAttribute('data-pick'),
        text: r.textContent.replace(/\s+/g, ' ').trim(), img: !!r.querySelector('.v3-lr__ph img[src^="https://img.test/"]'),
        on: r.getAttribute('aria-checked')}));""")


def chosen(page, field):
    return ev(page, r"""const f = arg; return [...document.querySelectorAll('[data-chosen="' + f + '"] .v3-lr')].map(r => ({id: r.getAttribute('data-unpick'),
        text: r.textContent.replace(/\s+/g, ' ').trim(), img: !!r.querySelector('.v3-lr__ph img[src^="https://img.test/"]')}));""", field)


def test_hint_removed_input_kept(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        body = page.inner_text("body")
        assert "Em tìm hồ sơ trùng tên" not in body and "có tạo không" not in body
        assert page.query_selector('input[name="client_name"]') is not None
    finally:
        close_page(page)


def test_picker_rows_show_photo_price_and_place(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        open_picker(page, "listing_ids")
        rs = rows(page)
        assert [r["id"] for r in rs] == ["L1", "L2", "L3"], rs
        assert all(r["img"] for r in rs), ("mỗi dòng phải có ảnh", rs)
        assert "Sky Garden" in rs[0]["text"] and "12,5" in rs[0]["text"].replace(".", ",") or "12.5" in rs[0]["text"], rs[0]
        assert "Nguyễn Văn Linh" in rs[0]["text"] or "Thạch Thang" in rs[0]["text"], rs[0]
        assert page.is_hidden(".v3-lp [data-lp-bar]"), "chưa chọn thì chưa có nút Xong"
        assert ev(page, "return document.documentElement.scrollWidth") <= 390
    finally:
        close_page(page)


def test_search_calls_listings_with_q_and_filters(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        seen = []

        def h(route):
            q = re.search(r"[?&]q=([^&]*)", route.request.url)
            seen.append(q.group(1) if q else "")
            items = [x for x in LISTS if q and "mon" in q.group(1).lower() and x["building_name"] == "Monarchy"] if q and q.group(1) else LISTS
            route.fulfill(status=200, content_type="application/json", body=json.dumps({"items": items, "total": len(items)}))
        page._qa.ctx.route(re.compile(r"/api/listings(\?|$)"), h)
        open_picker(page, "listing_ids")
        page.fill(".v3-lp [data-lp-q]", "mon")
        page.wait_for_function("document.querySelectorAll('.v3-lp .v3-lr--pick').length === 1", timeout=4000)
        assert rows(page)[0]["id"] == "L2" and "mon" in seen, (rows(page), seen)
    finally:
        close_page(page)


def test_multi_pick_two_listings_posts_listing_ids(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        open_picker(page, "listing_ids")
        page.click('.v3-lp [data-pick="L1"]')
        page.click('.v3-lp [data-pick="L3"]')
        assert page.is_visible(".v3-lp [data-lp-done]") and page.inner_text(".v3-lp [data-lp-done]").strip() == "Xong (2)"
        page.click(".v3-lp [data-lp-done]")
        page.wait_for_selector(".v3-lp", state="detached")
        ch = chosen(page, "listing_ids")
        assert [c["id"] for c in ch] == ["L1", "L3"] and all(c["img"] for c in ch), ch
        assert "Sky Garden" in ch[0]["text"] and "Hiyori" in ch[1]["text"], ch
        page.select_option('select[name="client_id"]', "C1")
        page.evaluate("""([d, t]) => { for (const [n, v] of [['date', d], ['time', t]]) { const i = document.querySelector('.v3-form input[name="' + n + '"]');
          i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); } }""", [vn_day(2), "10:00"])
        page.wait_for_timeout(200)
        page.click('button:has-text("Đặt lịch xem")')
        page.wait_for_timeout(800)
        posts = [p for p in page._qa.posts if p[1].endswith("/api/viewings")]
        assert posts, page._qa.posts
        assert json.loads(posts[0][2])["listing_ids"] == ["L1", "L3"], posts
        assert not page._qa.errs, page._qa.errs
    finally:
        close_page(page)


def test_unpick_in_form_removes_one(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        open_picker(page, "listing_ids")
        page.click('.v3-lp [data-pick="L1"]'); page.click('.v3-lp [data-pick="L2"]'); page.click(".v3-lp [data-lp-done]")
        page.click('[data-chosen="listing_ids"] [data-unpick="L1"]')
        assert [c["id"] for c in chosen(page, "listing_ids")] == ["L2"]
    finally:
        close_page(page)


def test_single_pick_deal_closes_on_tap(world):
    page = open_v3(world, "/deals/new", mocks=[DMOCK, CMOCK, lmock()], wait=FORM_WAIT, settle=700)
    try:
        open_picker(page, "listing_id")
        assert page.is_hidden(".v3-lp [data-lp-bar]")
        page.click('.v3-lp [data-pick="L2"]')
        page.wait_for_selector(".v3-lp", state="detached")
        ch = chosen(page, "listing_id")
        assert [c["id"] for c in ch] == ["L2"] and ch[0]["img"] and "Monarchy" in ch[0]["text"], ch
        open_picker(page, "listing_id")
        page.click('.v3-lp [data-pick="L3"]')
        page.wait_for_selector(".v3-lp", state="detached")
        assert [c["id"] for c in chosen(page, "listing_id")] == ["L3"], "chọn một căn: căn mới thay căn cũ"
    finally:
        close_page(page)


def test_states_empty_error_and_session(world):
    page = open_v3(world, "/viewings/new", mocks=[VMOCK, CMOCK, lmock([])], wait=FORM_WAIT, settle=700)
    try:
        open_picker(page, "listing_ids")
        assert "Chưa có căn nào" in page.inner_text(".v3-lp"), page.inner_text(".v3-lp")
        page.click(".v3-lp [data-lp-close]")
        assert page.query_selector(".v3-lp") is None
        page._qa.ctx.route(re.compile(r"/api/listings(\?|$)"), lambda r: r.fulfill(status=500, content_type="application/json", body='{"error":"x"}'))
        open_picker(page, "listing_ids")
        page.wait_for_selector(".v3-lp [data-retry]", timeout=4000)
        page._qa.ctx.route(re.compile(r"/api/listings(\?|$)"), lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"items": LISTS, "total": 3})))
        page.click(".v3-lp [data-retry]")
        page.wait_for_selector(".v3-lp .v3-lr--pick", timeout=4000)
        page.click(".v3-lp [data-lp-close]")
        page._qa.ctx.route(re.compile(r"/api/listings(\?|$)"), lambda r: r.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}'))
        open_picker(page, "listing_ids")
        page.wait_for_timeout(600)
        assert page.query_selector(".v3-lp .v3-lr--pick") is None and page.inner_text(".v3-lp [data-lp-list]").strip(), "401 phải hiện câu hết phiên, không để trống"
    finally:
        close_page(page)


def test_page_group_editor_uses_listing_rows_and_saves_ids(world):
    page_data = {"slug": "x", "url": "/m/x", "copy": {}, "page_listing_ids": ["L1", "L2", "L3"], "hidden_ids": [],
                 "groups": [{"id": "g1", "title": "Nhóm A", "listing_ids": ["L1"]}]}
    mocks = [(r"/api/broker-page(\?|$)", {"GET": (200, page_data)}), (r"/api/broker-page/groups/g1(\?|$)", {"PUT": (200, {"ok": True}), "PATCH": (200, {"ok": True}), "POST": (200, {"ok": True})}), lmock()]
    page = open_v3(world, "/settings/kho/groups/g1", mocks=mocks, wait=".v3-lr--pick", settle=600)
    try:
        r = ev(page, r"""return [...document.querySelectorAll('.v3-lr--pick')].map(x => ({id: x.getAttribute('data-pick'), on: x.getAttribute('aria-checked'),
            img: !!x.querySelector('.v3-lr__ph img[src^="https://img.test/"]'), text: x.textContent.replace(/\s+/g, ' ')}));""")
        assert [x["id"] for x in r] == ["L1", "L2", "L3"] and [x["on"] for x in r] == ["true", "false", "false"] and all(x["img"] for x in r), r
        assert "Monarchy" in r[1]["text"]
        page.click('.v3-lr--pick[data-pick="L3"]')
        assert page.get_attribute('.v3-lr--pick[data-pick="L3"]', "aria-checked") == "true"
        page.click('.v3-lr--pick[data-pick="L1"]')
        assert page.get_attribute('.v3-lr--pick[data-pick="L1"]', "aria-checked") == "false"
    finally:
        close_page(page)


def test_tools_context_sheet_lists_rows_with_photo(world):
    page = open_v3(world, "/tools/templates", mocks=[lmock(), CMOCK], wait=".v3-page", settle=800)
    try:
        page.evaluate("document.querySelector(\"[data-go^='/tools/templates/']\").click()")
        page.wait_for_selector("[data-ctx]", state="attached", timeout=6000)
        page.wait_for_timeout(1200)
        page.evaluate("document.querySelector('[data-ctx]').click()")
        page.wait_for_selector("[data-tab=listing]", timeout=4000)
        page.evaluate("document.querySelector('[data-tab=listing]').click()")
        page.wait_for_selector(".sheet .v3-lr--pick[data-pl]", timeout=4000)
        r = ev(page, r"""return [...document.querySelectorAll('.sheet .v3-lr--pick[data-pl]')].map(x => ({id: x.getAttribute('data-pl'),
            img: !!x.querySelector('.v3-lr__ph img[src^="https://img.test/"]'), text: x.textContent}));""")
        assert [x["id"] for x in r] == ["L1", "L2", "L3"] and all(x["img"] for x in r) and "Sky Garden" in r[0]["text"], r
    finally:
        close_page(page)
