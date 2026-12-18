"""V3FIX 27/11: chi tiết trang chia sẻ (/v3/shares/:token) trả lời "gửi cho ai, lúc nào, khách đã mở/đặt xem căn nào".

Viết ĐỎ trước khi code. Khuôn và fixture `world` lấy từ tests/test_v3_qa1.py (server.py thật, Chromium, Telegram giả, 390x844).
- Danh sách căn đã gửi lấy từ GET /api/share/<token> (máy chủ có sẵn, api.get_share). Lớp gọi API (v2/api2.js) CHƯA có hàm
  share(token): màn dò `API.share` và lùi khi thiếu. Test ca "có danh sách" cài một hàm share giả vào TrueNestAPI ngay khi
  api2.js gán (chỉ trong test), để đo bố cục đích; ca "lùi" chạy không có hàm đó.
- Máy chủ không ghi lượt xem theo từng căn (chỉ view_count của cả trang + đặt xem theo listing_id): màn không bịa "đã xem căn X".
- Giữ quyết định QA1 C7/C8: ba nút Mở trang / Sao chép / Hủy trang trong nội dung, trang đã hủy/hết hạn không có nút.
Chạy: python -m pytest tests/test_v3fix_share.py -q -p no:cacheprovider
"""
import _layout  # noqa: F401
import json
import os
import re
from pathlib import Path

import pytest

from test_v3_qa1 import world, ev, close, FAKE_TG, BROKER, NOW, DAY, V3  # noqa: F401  (world là fixture)

ROOT = Path(__file__).resolve().parents[1]

SHARE = {"token": "tokA", "title": "Căn cho chị Lan", "client_id": "c1", "client_name": "Chị Lan", "listing_count": 2,
         "view_count": 3, "booking_count": 1, "created_at": NOW - DAY, "expires_at": NOW + 6 * DAY,
         "cancelled": False, "expired": False}
SHARE_NEW = dict(SHARE, token="tokN", view_count=0, booking_count=0)
SHARE_OFF = dict(SHARE, token="tokB", client_name="Anh Minh", cancelled=True)
L1 = {"id": "L1", "title": "2PN An Dương Vương", "street": "An Dương Vương", "district": "Sơn Trà", "price_vnd": 17_500_000,
      "bedrooms": 2, "bedroom_label": "2PN", "bathrooms": 1, "area_m2": 70, "status": "available", "photos": []}
L2 = {"id": "L2", "title": "1PN Hồ Nghinh", "street": "Hồ Nghinh", "district": "Sơn Trà", "price_vnd": 9_000_000,
      "bedrooms": 1, "bedroom_label": "1PN", "bathrooms": 1, "area_m2": 40, "status": "available", "photos": []}
BOOK = {"id": "b1", "name": "Chị Lan", "phone": "0912345678", "listing_id": "L2", "preferred_date": "2026-11-29",
        "note": "", "created_at": NOW - 3600, "contact_channel": "call"}


def detail_body(share, bookings):
    return {"token": share["token"], "title": share["title"], "client": {"id": "c1", "name": share["client_name"]},
            "listings": [L1, L2], "view_count": share["view_count"], "created_at": share["created_at"],
            "expires_at": share["expires_at"], "active": not share["cancelled"], "bookings": bookings}


# Cài API.share giả (chỉ test) ngay khi api2.js gán window.TrueNestAPI; gọi đúng đường máy chủ có sẵn.
SHIM = """(function(){var v;Object.defineProperty(window,'TrueNestAPI',{configurable:true,get:function(){return v},set:function(a){
  if(a&&!a.share)a.share=function(t){return fetch('/api/share/'+encodeURIComponent(t)).then(function(r){
    if(!r.ok){var e=new Error('http '+r.status);e.status=r.status;throw e}return r.json()})};v=a}});})();"""


def open_share(world, token, mocks, shim=False, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                             body=FAKE_TG.replace("%SCHEME%", scheme)))
    posts, errs = [], []

    def handler(status, body):
        def h(route):
            req = route.request
            if req.method != "GET":
                posts.append((req.method, req.url.split("?")[0].split(world.base)[-1]))
            if status == "abort":
                return route.abort()
            return route.fulfill(status=status, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        return h

    for pattern, status, body in mocks:
        ctx.route(re.compile(pattern), handler(status, body))
    page = ctx.new_page()
    if shim:
        page.add_init_script(SHIM)
    page.on("pageerror", lambda e: errs.append("PE " + str(e)[:200]))
    page.goto("%s/v3/shares/%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, token, BROKER),
              wait_until="networkidle")
    page.wait_for_selector(".v3-page", timeout=8000)
    page.wait_for_timeout(1000)
    page._qa = type("Q", (), {})()
    page._qa.ctx, page._qa.posts, page._qa.errs = ctx, posts, errs
    return page


def mocks_for(share, bookings, all_bookings=None, detail=True):
    m = [(r"/api/shares(\?|$)", 200, {"shares": [SHARE, SHARE_NEW, SHARE_OFF]}),
         (r"/api/share-bookings(\?|$)", 200, {"items": all_bookings or []}),
         (r"/api/share/%s/cancel" % share["token"], 200, {"cancelled": True})]
    if detail:
        m.append((r"/api/share/%s(\?|$)" % share["token"], 200, detail_body(share, bookings)))
    return m


ROWS_JS = r"""return {rows: [...document.querySelectorAll('[data-share-listing]')].filter(vis).map(r => ({id: r.getAttribute('data-share-listing'),
    go: r.getAttribute('data-go'), b: r.getBoundingClientRect().bottom, text: r.textContent.replace(/\s+/g, ' ').trim(),
    photo: !!r.querySelector('.v3-shl__ph'), side: (r.querySelector('.v3-shl__side') || {textContent: ''}).textContent.replace(/\s+/g, ' ').trim()})),
  btns: [...document.querySelectorAll('[data-share]')].filter(vis).map(b => ({a: b.getAttribute('data-share'), b: b.getBoundingClientRect().bottom})),
  bar: [...document.querySelectorAll('.actionbar__btn')].filter(vis).length,
  head: (document.querySelector('[data-share-detail]') || {textContent: ''}).textContent.replace(/\s+/g, ' ').trim()};"""


def test_s1_detail_lists_sent_listings_in_first_frame(world):
    page = open_share(world, "tokA", mocks_for(SHARE, [BOOK]))
    try:
        if os.environ.get("V3FIX_SHOT"):
            page.screenshot(path=os.environ["V3FIX_SHOT"])
        res = ev(page, ROWS_JS)
        assert [r["id"] for r in res["rows"]] == ["L1", "L2"], "phải có danh sách căn đã gửi [data-share-listing]: %s" % res["rows"]
        for r in res["rows"]:
            assert r["go"] == "/listings/" + r["id"] and r["photo"], "dòng căn kiểu v3 (ảnh nhỏ, chạm mở căn): %s" % r
            assert r["b"] <= 844, "dòng căn phải nằm trong khung đầu 390x844: %s" % r
        by = {r["id"]: r for r in res["rows"]}
        assert "Đặt xem" in by["L2"]["side"], "căn khách đã đặt xem ghi ở cột phải: %s" % by["L2"]
        assert "Đặt xem" not in by["L1"]["side"], "căn chưa đặt xem không được ghi đặt xem: %s" % by["L1"]
        assert "17.5" in by["L1"]["text"] or "17,5" in by["L1"]["text"], "dòng căn có giá: %s" % by["L1"]["text"]
        assert "Chị Lan" in res["head"], "đầu thẻ ghi gửi cho ai: %s" % res["head"]
        assert "Đã gửi" in res["head"] and "3" in res["head"], "đầu thẻ ghi lúc gửi + số lần khách mở trang: %s" % res["head"]
        assert {b["a"] for b in res["btns"]} == {"open", "copy", "cancel"} and all(b["b"] <= 844 for b in res["btns"]), res["btns"]
        assert res["bar"] == 0, "giữ quyết định QA1 C7: nút trong nội dung, không nút đáy"
        assert page._qa.errs == [], page._qa.errs
    finally:
        close(page)


def test_s2_unopened_page_says_not_opened(world):
    page = open_share(world, "tokN", mocks_for(SHARE_NEW, []))
    try:
        res = ev(page, ROWS_JS)
        assert len(res["rows"]) == 2 and all("Chưa mở" in r["side"] for r in res["rows"]), res["rows"]
    finally:
        close(page)


def test_s3_cancel_asks_then_posts(world):
    page = open_share(world, "tokA", mocks_for(SHARE, [BOOK]))
    try:
        page.locator('[data-share="cancel"]').click()
        page.wait_for_timeout(500)
        asks = page.evaluate("() => window.__confirms")
        assert asks and asks[0].startswith("Hủy trang giới thiệu căn"), asks
        assert ("POST", "/api/share/tokA/cancel") in page._qa.posts, page._qa.posts
    finally:
        close(page)


def test_s5_cancelled_keeps_info_no_buttons(world):
    page = open_share(world, "tokB", mocks_for(SHARE_OFF, []))
    try:
        res = ev(page, ROWS_JS)
        assert "Anh Minh" in res["head"] and "Đã hủy" in res["head"], res["head"]
        assert res["btns"] == [] and len(res["rows"]) == 2, res
    finally:
        close(page)


@pytest.mark.parametrize("status", ["abort", 401])
def test_s6_error_and_session_states(world, status):
    mocks = [(r"/api/shares(\?|$)", status, {"error": "auth"}), (r"/api/share-bookings(\?|$)", status, {"error": "auth"}),
             (r"/api/share/tokA(\?|$)", status, {"error": "auth"})]
    page = open_share(world, "tokA", mocks)
    try:
        txt = page.inner_text(".v3-page")
        assert "Thử lại" in txt or "phiên" in txt.lower() or "mở lại" in txt.lower(), txt[:300]
        assert ev(page, "return document.querySelectorAll('[data-share-listing],[data-share]').length;") == 0
    finally:
        close(page)


def test_s7_layers_and_colors():
    src = (V3 / "pages-shares.js").read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), "không mã hex ngoài tokens.css"
    for bad in ("fetch(", "window.Telegram", "location.search", "location.href"):
        assert bad not in src, "lớp giao diện không dùng %s" % bad
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    block = css.split("/* V3FIX share */", 1)
    assert len(block) == 2, "CSS mới nằm trong khối /* V3FIX share */ cuối v3.css"
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", block[1].split("/* V3FIX", 1)[0])
