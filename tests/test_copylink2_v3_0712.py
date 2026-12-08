"""COPYLINK2 07/12: nút «Sao chép link» (chi tiết căn v3) và «Gửi không chọn khách» (/v3/send/clients).

Lỗi Khanh báo 07/12: bấm chép link trên điện thoại (nhiều khả năng iPhone trong Telegram) không chép được gì.
Cơ chế: link chỉ có sau một lời gọi máy chủ; mã cũ chép trong .then(...) của lời gọi đó, tức là ngoài
cử chỉ người dùng. WebKit (iOS) chỉ cho ghi bộ nhớ tạm khi lời gọi ghi bắt đầu ngay trong lúc chạm
(writeText/execCommand ngoài cử chỉ bị từ chối), còn Chromium cho thêm 5 giây nên trên máy tính không lộ.

Bộ nhớ tạm giả dưới đây làm đúng luật WebKit: chỉ nhận ghi khi lời gọi xảy ra trong lượt xử lý sự kiện chạm
(cờ bật ở pha capture, tắt ở task kế tiếp); navigator.clipboard.write([ClipboardItem(promise)]) bắt đầu trong
lúc chạm thì được chờ promise rồi ghi (đúng cách WebKit hướng dẫn cho dữ liệu đến sau).

Khuôn: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả, các API cần thiết chặn bằng route.
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

import test_v3_n2 as n2  # noqa: E402
from test_v3fix_post import FAKE_TG, PNG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790712
URL = "https://app.example.test/s/AbCdEf123"
MESSAGE = "Chào anh/chị, em gửi căn 2PN An Dương Vương: " + URL

# Telegram không có hộp chọn chat (bản cũ < 6.1) -> nhánh chép của «Gửi không chọn khách».
FAKE_TG_OLD = FAKE_TG.replace("version:'8.0'", "version:'6.0'").replace(
    "isVersionAtLeast:function(v){return parseFloat(v)<=8.0}", "isVersionAtLeast:function(v){return parseFloat(v)<=6.0}")

CLIPBOARD_JS = r"""(function(){
  var st = window.__clip = { gesture: false, text: null, refused: [], mode: '__MODE__' };
  window.addEventListener('click', function () { st.gesture = true; setTimeout(function () { st.gesture = false; }, 0); }, true);
  function allowed(what) { var ok = st.mode === 'webkit' && st.gesture; if (!ok) st.refused.push(what); return ok; }
  function deny() { return Promise.reject(new DOMException('Write permission denied.', 'NotAllowedError')); }
  function Item(data) { this._d = data; this.types = Object.keys(data); }
  Item.prototype.getType = function (t) { return Promise.resolve(this._d[t]); };
  window.ClipboardItem = Item;
  var clip = {
    writeText: function (t) { if (!allowed('writeText')) return deny(); st.text = String(t); return Promise.resolve(); },
    write: function (items) {
      if (!allowed('write')) return deny();
      return items[0].getType('text/plain').then(function (b) { return typeof b === 'string' ? b : b.text(); })
        .then(function (t) { st.text = t; });
    }
  };
  Object.defineProperty(Navigator.prototype, 'clipboard', { get: function () { return clip; }, configurable: true });
  var realExec = Document.prototype.execCommand;
  Document.prototype.execCommand = function (cmd) {
    if (cmd !== 'copy') return realExec.apply(this, arguments);
    if (!allowed('execCommand')) return false;
    var a = document.activeElement;
    st.text = a && typeof a.value === 'string' ? a.value.substring(a.selectionStart, a.selectionEnd) : String(document.getSelection());
    return true;
  };
  window.__toasts = [];
  document.addEventListener('DOMContentLoaded', function () {
    new MutationObserver(function () {
      var t = document.getElementById('toast');
      if (t && !t.hidden && window.__toasts[window.__toasts.length - 1] !== t.textContent) window.__toasts.push(t.textContent);
    }).observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true });
  });
})();"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("copylink2") / "copylink2.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "copylink2", "Kevin Do")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def _open(world, route, mode, tg=FAKE_TG):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    ctx.route(re.compile(r"\.(jpg|jpeg|png|webp)(\?|$)"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def api(r):
        path, method = r.request.url.split("?", 1)[0], r.request.method

        def ok(body):
            return r.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        if method == "GET" and path.endswith("/api/listing/L1"):
            return ok(n2.DETAIL)
        if method == "GET" and path.endswith("/api/listing/L1/clients"):
            return ok({"items": [], "count": 0})
        if method == "POST" and path.endswith("/api/listing/L1/link"):
            return ok({"ok": True, "url": URL, "token": "AbCdEf123", "reused": False})
        if method == "GET" and path.endswith("/api/send/clients"):
            return ok({"listings": [{"id": "L1", "title": "2PN An Dương Vương"}], "clients": []})
        if method == "POST" and path.endswith("/api/share"):
            return ok({"ok": True, "token": "AbCdEf123", "url": URL, "message": MESSAGE})
        return r.continue_()

    ctx.route(re.compile(r"/api/"), api)
    ctx.add_init_script(CLIPBOARD_JS.replace("__MODE__", mode))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (world.base, route, "&" if "?" in route else "?", BROKER), wait_until="domcontentloaded")
    return ctx, page, errs


def _state(page):
    page.wait_for_timeout(700)
    return page.evaluate("""() => ({clip: window.__clip.text, refused: window.__clip.refused.slice(),
      toasts: window.__toasts.slice(),
      sheet: (document.querySelector('.sheet [data-copy-link-url]') || {}).value || null})""")


def test_listing_copy_link_lands_in_clipboard_under_webkit_gesture_rule(world):
    """Đỏ trên mã cũ: chép sau lời gọi /link -> ngoài cử chỉ -> WebKit từ chối, link không vào bộ nhớ tạm."""
    ctx, page, errs = _open(world, "/listings/L1", "webkit")
    try:
        page.wait_for_selector("[data-copy-link]", timeout=8000)
        page.click("[data-copy-link]")
        page.click('.sheet [data-lang="vi"]')   # COPYLANG 07/12: chạm chip ngôn ngữ = cử chỉ chép
        s = _state(page)
        assert not errs, errs
        assert s["clip"] == URL, s
        assert "Đã chép link" in s["toasts"], s
        assert s["sheet"] is None, s
    finally:
        ctx.close()


def test_listing_copy_link_refused_shows_link_sheet_and_no_success_toast(world):
    """Thiết bị từ chối mọi cách ghi: không báo đã chép, hiện ô chứa link để chép tay."""
    ctx, page, errs = _open(world, "/listings/L1", "deny")
    try:
        page.wait_for_selector("[data-copy-link]", timeout=8000)
        page.click("[data-copy-link]")
        page.click('.sheet [data-lang="vi"]')   # COPYLANG 07/12: chạm chip ngôn ngữ = cử chỉ chép
        s = _state(page)
        assert not errs, errs
        assert s["clip"] is None, s
        assert not [t for t in s["toasts"] if "Đã chép" in t or "Đã sao chép" in t], s
        assert s["sheet"] == URL, s
    finally:
        ctx.close()


def test_send_without_client_copies_message_under_webkit_gesture_rule(world):
    """Đỏ trên mã cũ: «Gửi không chọn khách» chép tin trong .then(...) của POST /api/share."""
    ctx, page, errs = _open(world, "/send/clients?ids=L1", "webkit", tg=FAKE_TG_OLD)
    try:
        page.wait_for_selector("[data-client-none]", timeout=8000)
        page.click("[data-client-none]")
        s = _state(page)
        assert not errs, errs
        assert s["clip"] == MESSAGE, s
        assert "Đã sao chép tin nhắn" in s["toasts"], s
    finally:
        ctx.close()


def test_send_without_client_refused_never_says_copied(world):
    """Đỏ trên mã cũ: toast «Đã sao chép tin nhắn» hiện cả khi không chép được."""
    ctx, page, errs = _open(world, "/send/clients?ids=L1", "deny", tg=FAKE_TG_OLD)
    try:
        page.wait_for_selector("[data-client-none]", timeout=8000)
        page.click("[data-client-none]")
        s = _state(page)
        assert not errs, errs
        assert s["clip"] is None, s
        assert not [t for t in s["toasts"] if "Đã chép" in t or "Đã sao chép" in t], s
        assert s["sheet"] == MESSAGE, s
    finally:
        ctx.close()


def test_send_without_client_uses_chosen_language_and_remembers_it(world):
    """Khanh 07/12: chọn ngôn ngữ trang trước khi tạo link; mặc định vi; nhớ lựa chọn cuối (tuỳ chọn giao diện)."""
    ctx, page, errs = _open(world, "/send/clients?ids=L1", "webkit", tg=FAKE_TG_OLD)
    page_url = "%s/v3/send/clients?ids=L1&demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER)
    bodies = []
    page.on("request", lambda r: bodies.append(r.post_data_json) if r.method == "POST" and r.url.split("?")[0].endswith("/api/share") else None)
    try:
        page.wait_for_selector("[data-none-langs] [data-lang]", timeout=8000)
        on = page.eval_on_selector_all("[data-none-langs] [aria-pressed=true]", "els => els.map(e => e.dataset.lang)")
        assert on == ["vi"], on
        labels = page.eval_on_selector_all("[data-none-langs] [data-lang]", "els => els.map(e => e.textContent)")
        assert labels == ["Tiếng Việt", "English", "한국어", "中文", "Русский"], labels
        page.click('[data-none-langs] [data-lang="en"]')
        page.click("[data-client-none]")
        s = _state(page)
        assert not errs, errs
        assert bodies and bodies[-1]["lang"] == "en", bodies
        assert s["clip"] == MESSAGE, s
        page.goto(page_url, wait_until="domcontentloaded")
        page.wait_for_selector("[data-none-langs] [data-lang]", timeout=8000)
        on = page.eval_on_selector_all("[data-none-langs] [aria-pressed=true]", "els => els.map(e => e.dataset.lang)")
        assert on == ["en"], on
    finally:
        ctx.close()
