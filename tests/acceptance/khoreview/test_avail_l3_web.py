"""AVAIL L3 lỗi 1 (11/12/2026): mini app v3 khi AVAIL bật — chép link căn và gửi trang /s/ phải HỎI «còn trống?» bằng tấm đáy,
trả lời xong thì máy chủ nhận `availability` và tạo được link/trang. Đỏ trước: JS cũ không gửi `availability`, máy chủ trả
422 availability_required -> chép link / gửi lỗi.

Khuôn: webapp.server THẬT (DB tạm, WEBAPP_DEV, AVAIL_ENABLED=1, chế độ chia sẻ mặc định «ask»), Chromium thật, Telegram giả
(test_v3fix_post.FAKE_TG). Chỉ GET chi tiết căn / danh sách khách được giả (n2.DETAIL, như test_copylink2_v3_0712); mọi
POST tạo link/trang đi tới máy chủ thật.

Hợp đồng DOM (đã giao cho người sửa UI): tấm `[data-testid=avail-sheet]`, nút A8 `[data-testid=avail-all]`, nút «đã thuê»
từng căn `[data-testid=avail-rented-<listing_id>]`, nút S4 `[data-testid=avail-never]`; Cài đặt
`[data-testid=share-mode-ask]`, `[data-testid=share-mode-auto]`. Bấm A9 một căn = căn đó đã thuê (bỏ khỏi gửi);
A8 = gửi các căn còn lại.
"""
import json
import os
import re
import sqlite3
import sys
import threading
import time
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

import db as _db_pkg  # noqa: E402

ROOT = Path(_db_pkg.__file__).resolve().parents[1]
for _p in (ROOT / "tests", ROOT / "webapp"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import test_v3_n2 as n2  # noqa: E402
from test_v3fix_post import FAKE_TG, PNG  # noqa: E402

BROKER = 791211
A11_1 = "Cả 1 căn đã thuê nên không còn căn nào để gửi ạ."     # availability_text A11, n=1


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    from core import config
    import db
    import server

    old = (config.DB_PATH, server.DEV_MODE, config.WEBAPP_URL, os.environ.get("AVAIL_ENABLED"),
           os.environ.get("TRUENEST_ENV"))
    config.DB_PATH = str(tmp_path_factory.mktemp("availweb") / "availweb.db")
    config.WEBAPP_URL = "https://app.example.test"
    server.DEV_MODE = True
    os.environ["AVAIL_ENABLED"] = "1"
    os.environ.pop("TRUENEST_ENV", None)
    db.init_db()
    db.get_or_create_broker(BROKER, "availweb", "Kevin Do")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active", tier="pro")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, path=config.DB_PATH)
    browser.close()
    pw.stop()
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE, config.WEBAPP_URL = old[0], old[1], old[2]
    for key, value in (("AVAIL_ENABLED", old[3]), ("TRUENEST_ENV", old[4])):
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


TOASTS_JS = r"""(function(){ window.__toasts = [];
  document.addEventListener('DOMContentLoaded', function () {
    new MutationObserver(function () {
      var t = document.getElementById('toast');
      if (t && !t.hidden && window.__toasts[window.__toasts.length - 1] !== t.textContent) window.__toasts.push(t.textContent);
    }).observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true });
  });
})();"""

_N = iter(range(1, 10_000))


def _listing(web, street):
    import db
    k = next(_N)
    photos = [{"id": f"p{k}_{i}", "telegram_file_id": f"f{k}_{i}", "web_url": f"/media/w{k}_{i}.jpg"} for i in range(5)]
    lid = db.create_listing(BROKER, status="submitted", photos=photos,
                            parsed={"bedrooms": 2, "district": "Hải Châu", "price_vnd": 12_000_000 + k * 1000,
                                    "area_m2": 70, "street": street, "property_type": "apartment"})
    old = time.time() - 5 * 86400
    with closing(sqlite3.connect(web.path)) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=? WHERE id=?", (old, old, lid))
        conn.execute("UPDATE brokers SET share_avail_mode='ask' WHERE user_id=?", (BROKER,))
        conn.commit()
    return lid


def _row(web, sql, args=()):
    with closing(sqlite3.connect(web.path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _status(web, lid):
    row = _row(web, "SELECT status, confirmed_at FROM tg_listings WHERE id=?", (lid,))[0]
    return row["status"], row["confirmed_at"]


def _open(web, route, ids):
    ctx = web.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    ctx.route(re.compile(r"\.(jpg|jpeg|png|webp)(\?|$)"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    titles = {lid: f"Căn {i + 1}" for i, lid in enumerate(ids)}

    def api(r):
        path, method = r.request.url.split("?", 1)[0], r.request.method

        def ok(body):
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        for lid in ids:
            if method == "GET" and path.endswith(f"/api/listing/{lid}"):
                return ok(dict(n2.DETAIL, id=lid))
            if method == "GET" and path.endswith(f"/api/listing/{lid}/clients"):
                return ok({"items": [], "count": 0})
        if method == "GET" and path.endswith("/api/send/clients"):
            return ok({"listings": [{"id": lid, "title": titles[lid]} for lid in ids], "clients": []})
        return r.continue_()

    ctx.route(re.compile(r"/api/"), api)
    ctx.add_init_script(TOASTS_JS)
    page = ctx.new_page()
    seen = SimpleNamespace(errs=[], posts=[])
    page.on("pageerror", lambda e: seen.errs.append(str(e)[:200]))

    def on_response(resp):
        req = resp.request
        if req.method in ("POST", "PUT") and "/api/" in req.url:
            try:
                body = req.post_data_json
            except Exception:                                        # noqa: BLE001
                body = None
            seen.posts.append({"path": req.url.split("?", 1)[0], "status": resp.status, "body": body})
    page.on("response", on_response)
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (web.base, route, "&" if "?" in route else "?", BROKER), wait_until="domcontentloaded")
    return ctx, page, seen


def _visible(page, sel):
    try:
        return page.locator(sel).first.is_visible()
    except Exception:                                                # noqa: BLE001
        return False


def _answer(page, seen, ok_path, rented=(), tries=24):
    """Đi qua tấm hỏi: chạm chip ngôn ngữ nếu có (COPYLANG), trên tấm đáy bấm A9 cho từng căn `rented` rồi A8."""
    asked = False
    marked = set()
    for _ in range(tries):
        if any(p["path"].endswith(ok_path) and p["status"] == 200 for p in seen.posts):
            break
        if _visible(page, "[data-testid=avail-sheet]"):
            asked = True
            todo = [lid for lid in rented if lid not in marked]
            if todo:
                page.click(f'[data-testid="avail-rented-{todo[0]}"]')
                marked.add(todo[0])
            elif _visible(page, "[data-testid=avail-all]") and page.locator("[data-testid=avail-all]").first.is_enabled():
                page.click("[data-testid=avail-all]", timeout=3000)
            elif not rented or len(marked) == len(rented):
                pass                                                 # tấm đang gửi: chờ
        elif _visible(page, '.sheet [data-lang="vi"]'):
            page.click('.sheet [data-lang="vi"]')
        page.wait_for_timeout(250)
    return asked


def test_web_copy_link_asks_then_server_gets_availability_and_makes_the_link(web):
    lid = _listing(web, "Bạch Đằng")
    ctx, page, seen = _open(web, f"/listings/{lid}", [lid])
    try:
        page.wait_for_selector("[data-copy-link]", timeout=8000)
        page.click("[data-copy-link]")
        asked = _answer(page, seen, f"/api/listing/{lid}/link")
        assert asked, ("không có tấm đáy hỏi còn trống", seen.posts)
        good = [p for p in seen.posts if p["path"].endswith(f"/api/listing/{lid}/link") and p["status"] == 200]
        assert good, seen.posts
        assert (good[-1]["body"] or {}).get("availability") == {lid: "available"}, good[-1]
        assert _row(web, "SELECT 1 FROM share_pages WHERE listing_ids LIKE ?", (f"%{lid}%",))
        assert abs((_status(web, lid)[1] or 0) - time.time()) < 120     # E7: xác nhận còn trống
        assert not seen.errs, seen.errs
    finally:
        ctx.close()


def test_web_copy_link_a9_marks_rented_and_makes_no_link(web):
    lid = _listing(web, "Trần Phú")
    ctx, page, seen = _open(web, f"/listings/{lid}", [lid])
    try:
        page.wait_for_selector("[data-copy-link]", timeout=8000)
        page.click("[data-copy-link]")
        asked = _answer(page, seen, f"/api/listing/{lid}/link", rented=[lid], tries=16)
        assert asked, ("không có tấm đáy hỏi còn trống", seen.posts)
        sent = [p for p in seen.posts if p["path"].endswith(f"/api/listing/{lid}/link") and p["body"]
                and (p["body"].get("availability") or {}).get(lid) == "rented"]
        assert sent, seen.posts
        assert _status(web, lid)[0] == "rented"
        assert not [p for p in seen.posts if p["path"].endswith("/link") and p["status"] == 200]
        page.wait_for_timeout(400)
        shown = page.inner_text("body") + " | ".join(page.evaluate("() => window.__toasts || []"))
        assert A11_1 in shown, "không báo A11"
        assert not seen.errs, seen.errs
    finally:
        ctx.close()


def test_web_send_without_client_asks_and_sends_only_the_available_listing(web):
    l1 = _listing(web, "Lê Duẩn")
    l2 = _listing(web, "Hùng Vương")
    ctx, page, seen = _open(web, f"/send/clients?ids={l1},{l2}", [l1, l2])
    try:
        page.wait_for_selector("[data-client-none]", timeout=8000)
        page.click("[data-client-none]")
        asked = _answer(page, seen, "/api/share", rented=[l1])
        assert asked, ("không có tấm đáy hỏi còn trống", seen.posts)
        good = [p for p in seen.posts if p["path"].endswith("/api/share") and p["status"] == 200]
        assert good, seen.posts
        assert (good[-1]["body"] or {}).get("availability") == {l1: "rented", l2: "available"}, good[-1]
        pages = [json.loads(r["listing_ids"]) for r in _row(web, "SELECT listing_ids FROM share_pages")]
        assert [l2] in pages and not [p for p in pages if l1 in p], pages
        assert _status(web, l1)[0] == "rented"
        assert not seen.errs, seen.errs
    finally:
        ctx.close()


def test_web_settings_share_mode_is_saved_on_the_server(web):
    _listing(web, "Nguyễn Văn Linh")                                  # đặt lại chế độ «ask»
    ctx, page, seen = _open(web, "/settings", [])
    try:
        page.wait_for_selector("[data-testid=share-mode-auto]", timeout=8000)
        assert page.locator("[data-testid=share-mode-ask]").count() == 1
        page.click("[data-testid=share-mode-auto]")
        page.wait_for_timeout(800)
        puts = [p for p in seen.posts if p["path"].endswith("/api/share-mode")]
        assert puts and puts[-1]["status"] == 200 and (puts[-1]["body"] or {}).get("mode") == "auto", seen.posts
        assert _row(web, "SELECT share_avail_mode FROM brokers WHERE user_id=?", (BROKER,))[0]["share_avail_mode"] == "auto"
        assert not seen.errs, seen.errs
    finally:
        ctx.close()
