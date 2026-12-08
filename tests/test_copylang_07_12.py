"""COPYLANG 07/12 (Khanh): chép link trang khách chưa gắn khách phải hỏi ngôn ngữ trang; link mang ngôn ngữ đó."""
import _layout  # noqa: F401
import json
import sys

from test_copylink2_v3_0712 import world, _open, _state, URL, FAKE_TG, BROKER  # noqa: F401
from test_copylink import fresh_db  # noqa: F401


def _bodies(page):
    out = []
    page.on("request", lambda r: out.append(r.post_data_json) if r.method == "POST" and r.url.split("?")[0].endswith("/api/listing/L1/link") else None)
    return out


def test_detail_copy_link_asks_language_then_copies_with_it_and_remembers(world):
    ctx, page, errs = _open(world, "/listings/L1", "webkit")
    bodies = _bodies(page)
    try:
        page.wait_for_selector("[data-copy-link]", timeout=8000)
        page.click("[data-copy-link]")
        page.wait_for_selector(".sheet [data-copy-langs] [data-lang]", timeout=5000)
        assert not bodies                                   # chưa gọi máy chủ khi chưa chọn
        on = page.eval_on_selector_all(".sheet [aria-pressed=true]", "els => els.map(e => e.dataset.lang)")
        assert on == ["vi"], on
        labels = page.eval_on_selector_all(".sheet [data-lang]", "els => els.map(e => e.textContent)")
        assert labels == ["Tiếng Việt", "English", "한국어", "中文", "Русский"], labels
        page.click('.sheet [data-lang="en"]')
        s = _state(page)
        assert not errs, errs
        assert bodies and bodies[-1].get("lang") == "en", bodies
        assert s["clip"] == URL and "Đã chép link" in s["toasts"], s
        # lần sau: mặc định = lần trước
        page.click("[data-copy-link]")
        page.wait_for_selector(".sheet [data-copy-langs] [data-lang]", timeout=5000)
        on = page.eval_on_selector_all(".sheet [aria-pressed=true]", "els => els.map(e => e.dataset.lang)")
        assert on == ["en"], on
    finally:
        ctx.close()


def test_server_listing_link_carries_language_and_reuses_per_language(fresh_db):
    from test_copylink import listing, link, pages, A  # noqa: F401  (fixture tự chạy)
    lid = listing()
    code, vi = link(lid)
    assert code == 200 and vi["lang"] == "vi"
    from parity_helpers import web_call
    code, en = web_call("POST", "/api/listing/%s/link" % lid, {"lang": "en"}, A)
    assert code == 200 and en["lang"] == "en" and en["token"] != vi["token"] and en["reused"] is False
    code, en2 = web_call("POST", "/api/listing/%s/link" % lid, {"lang": "en"}, A)
    assert en2["token"] == en["token"] and en2["reused"] is True
    code, bad = web_call("POST", "/api/listing/%s/link" % lid, {"lang": "xx"}, A)
    assert bad["lang"] == "vi" and bad["token"] == vi["token"]
    assert sorted(p["lang"] for p in pages()) == ["en", "vi"]


def test_listing_manager_select_three_then_send_without_client_posts_all_three(world):
    """Khanh 07/12: chọn 3 căn ở Quản lý căn -> Tiếp -> Gửi không chọn khách: trang phải đủ 3 căn."""
    import re
    ctx, page, errs = _open(world, "/listings/L1", "webkit")
    items = [{"id": "L%d" % i, "status": "active", "building_name": "Tòa %d" % i, "street": "Đường %d" % i, "district": "Hải Châu",
              "price_vnd": 9000000 + i, "bedroom_label": "2PN", "photos": []} for i in (1, 2, 3)]

    def api(r):
        path = r.request.url.split("?", 1)[0]
        if r.request.method == "GET" and path.endswith("/api/listings"):
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"items": items, "total": 3}))
        if r.request.method == "GET" and path.endswith("/api/send/listings"):
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"items": [{"id": x["id"]} for x in items], "max_listings": 5}))
        if r.request.method == "GET" and path.endswith("/api/send/clients"):
            return r.fulfill(status=200, content_type="application/json", body=json.dumps({"listings": [{"id": x["id"], "title": x["building_name"]} for x in items], "clients": []}))
        return r.fallback()
    ctx.route(re.compile(r"/api/"), api)
    posts = []
    page.on("request", lambda r: posts.append(r.post_data_json) if r.method == "POST" and r.url.split("?")[0].endswith("/api/share") else None)
    try:
        page.goto("%s/v3/listings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-select-start]", timeout=8000)
        page.click("[data-select-start]")
        page.wait_for_selector("[data-pick]", timeout=8000)
        for i in (1, 2, 3):
            page.click('[data-pick="L%d"]' % i)
        page.get_by_text("Tiếp (3)").click()
        page.wait_for_selector("[data-client-none]", timeout=8000)
        page.click("[data-client-none]")
        page.wait_for_timeout(900)
        assert not errs, errs
        assert [p["listing_ids"] for p in posts] == [["L1", "L2", "L3"]], posts
    finally:
        ctx.close()
