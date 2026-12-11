"""V3FIX 27/11/2026: màn "Bài đăng của căn" (/v3/listings/:id/post) theo mẫu đã duyệt T6
(ui/v3fix-2026-11-27/mau/mau-tools-05-tpost.png, nguồn ui/mock-v3-all-2026-11-19/tools.js S.tPost).

Mẫu có: nhóm ảnh kèm bài (ảnh đầu = ảnh bìa), nhóm "Đăng ở đâu" với Kênh (Facebook / Zalo / Nhóm Telegram) + Ngôn ngữ,
khối Xem trước ghi tên kênh, dòng chú thích, và Chia sẻ.
Khanh 27/11 (theo quyết định mới nhất = mẫu T6): có bài thì nút đáy là Sao chép bài đăng + Chia sẻ, Sửa bài ở đầu khung
Xem trước; chưa có bài là Tạo bài đăng.

Khuôn như tests/test_v3_qa1.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả, khung 390x844.
API của màn (GET /api/listing/<id>, GET /api/post/<id>) trả bằng page.route để cố định dữ liệu.
Chạy: python -m pytest tests/test_v3fix_post.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
BROKER = 790431

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.__links=[];window.__tglinks=[];
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'light',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:function(u){window.__links.push(String(u))},openTelegramLink:function(u){window.__tglinks.push(String(u))},
showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

PHOTOS = [{"entry_id": "p%d" % i, "web_url": "/img-test/p%d.jpg" % i, "thumbnail": "/img-test/p%d.jpg" % i} for i in range(4)]
LISTING = {"id": "L1", "title_plain": "2PN An Dương Vương", "bedrooms": 2, "district": "Ngũ Hành Sơn",
           "price_vnd": 17_500_000, "photos": PHOTOS, "photo_count": 4}
POST_TEXT = ("Cho thuê căn hộ 2PN · An Dương Vương\n17.5M ₫/tháng · cọc 1 tháng\n"
             "Ngũ Hành Sơn · 70 m² · nội thất đầy đủ\nKevin · 0901 234 567")
POST_HAS = {"langs": ["vi"], "text": POST_TEXT, "outdated": False, "can_use_as_description": False}
POST_NONE = {"langs": [], "text": "", "outdated": False, "can_use_as_description": False}
# 1x1 PNG cho ảnh thử (không cần ảnh thật, chỉ cần tải được).
PNG = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360f8cfc0f01f0005000201"
                    "a5f6e5d20000000049454e44ae426082")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v3fixpost") / "v3fixpost.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "v3fixpost", "V3 Fix Post")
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


def open_post(world, post=POST_HAS, listing=LISTING, mode="data", settle=900):
    """mode: data | loading (giữ GET /api/post) | error (huỷ GET /api/post) | 401 (mọi GET API trả 401)."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    ctx.route("**/img-test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    held = []

    def api(route):
        req = route.request
        path = req.url.split("?", 1)[0]
        if req.method != "GET":
            return route.continue_()
        if mode == "401":
            return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
        if re.search(r"/api/post/L1$", path):
            if mode == "loading":
                held.append(route); return None
            if mode == "error":
                return route.abort("failed")
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(post, ensure_ascii=False))
        if re.search(r"/api/listing/L1$", path):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(listing, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3/listings/L1/post?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_selector(".v3-page", timeout=8000)
    page.wait_for_timeout(settle)
    page._t = SimpleNamespace(ctx=ctx, errs=errs, held=held)
    return page


def close(page):
    page._t.ctx.close()


VIS = "const vis = e => { if (!e) return false; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden' && c.display !== 'none'; };"


def ev(page, body):
    return page.evaluate("() => {" + VIS + body + "}")


def buttons(page):
    return ev(page, "return [...document.querySelectorAll('.actionbar__btn')].filter(vis).map(b => b.textContent.trim());")


def share_btn(page):
    page.click(".actionbar__btn:has-text('Chia sẻ')")


def bar_top(page):
    return ev(page, "const t = [...document.querySelectorAll('.actionbar__btn')].filter(vis).map(b => b.getBoundingClientRect().top); return t.length ? Math.min(...t) : innerHeight;")


# ==================================================================================================== khung đầu
def test_first_frame_has_photos_channels_preview_and_main_button(world):
    p = open_post(world)
    try:
        assert not p._t.errs, p._t.errs
        info = ev(p, """
          const ph = document.querySelector('[data-photos]'), thumbs = ph ? [...ph.querySelectorAll('[data-photo]')].filter(vis) : [];
          const ch = [...document.querySelectorAll('[data-channel]')].filter(vis);
          const prev = document.querySelector('[data-post-text]'), head = document.querySelector('[data-prev-channel]');
          return {photos: vis(ph), title: ph ? ph.textContent : '', thumbs: thumbs.length,
                  cover: thumbs.length ? thumbs[0].textContent.trim() : '',
                  channels: ch.map(b => b.textContent.trim()), on: ch.filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.textContent.trim()),
                  prevTop: prev && vis(prev) ? prev.getBoundingClientRect().top : 9999, head: head ? head.textContent.trim() : '',
                  chBottom: ch.length ? Math.max(...ch.map(b => b.getBoundingClientRect().bottom)) : 9999};""")
        top = bar_top(p)
        assert info["photos"] and info["thumbs"] == 4, info
        assert "Ảnh kèm bài" in info["title"] and "4" in info["title"], info["title"]
        assert info["cover"] == "Ảnh bìa", "ảnh đầu ghi Ảnh bìa như mẫu"
        assert info["channels"] == ["Facebook", "Zalo", "WhatsApp", "Telegram"], info["channels"]
        assert len(info["on"]) == 1, "đúng một kênh đang chọn"
        assert info["head"] == info["on"][0], "đầu khối Xem trước ghi tên kênh đang chọn"
        assert info["chBottom"] < top, "kênh nằm trong khung đầu, trên nút đáy"
        assert info["prevTop"] + 24 < top, ("dòng đầu bài xem trước thấy được trên nút đáy", info["prevTop"], top)
        assert sorted(buttons(p)) == ["Chia sẻ", "Sao chép bài đăng"], "nút đáy theo mẫu T6"
        assert ev(p, "return vis(document.querySelector('[data-edit-post]'));"), "Sửa bài ở đầu khung Xem trước"
        assert "Ảnh đầu tiên làm ảnh bìa" in p.inner_text("body")
        out = ROOT / "ui" / "v3fix-2026-11-27" / "sau"
        out.mkdir(parents=True, exist_ok=True)
        p.screenshot(path=str(out / "12b-bai-dang-can-co-bai.png"))
    finally:
        close(p)


def test_channel_switch_updates_preview_head(world):
    p = open_post(world)
    try:
        p.click("[data-channel='zalo']")
        p.wait_for_timeout(150)
        st = ev(p, "return {on: [...document.querySelectorAll('[data-channel]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.getAttribute('data-channel')), head: document.querySelector('[data-prev-channel]').textContent.trim()};")
        assert st == {"on": ["zalo"], "head": "Zalo"}, st
        assert POST_TEXT.split("\n")[0] in p.inner_text("[data-post-text]"), "đổi kênh không đổi bài"
    finally:
        close(p)


def test_share_to_telegram_group_opens_share_box_with_post_text(world):
    p = open_post(world)
    try:
        p.click("[data-channel='telegram']")
        share_btn(p)
        p.wait_for_timeout(200)
        links = p.evaluate("() => window.__tglinks")
        assert len(links) == 1 and links[0].startswith("https://t.me/share/url?"), links
        assert "Cho thuê căn hộ 2PN" in unquote(links[0])
    finally:
        close(p)


def test_share_to_facebook_copies_and_says_paste(world):
    p = open_post(world)
    try:
        p.click("[data-channel='facebook']")
        share_btn(p)
        p.wait_for_selector("#toast:not([hidden])", timeout=3000)
        msg = p.inner_text("#toast")
        assert "Đã sao chép" in msg and "Facebook" in msg, msg
        assert p.evaluate("() => window.__tglinks.length") == 0
    finally:
        close(p)


def test_listing_without_photos_says_so(world):
    p = open_post(world, listing=dict(LISTING, photos=[], photo_count=0))
    try:
        t = p.inner_text("[data-photos]")
        assert "Căn chưa có ảnh" in t, t
        assert ev(p, "return document.querySelectorAll('[data-photos] [data-photo]').length;") == 0
    finally:
        close(p)


# ==================================================================================================== bốn trạng thái
def test_state_empty_keeps_channels_and_create_button(world):
    p = open_post(world, post=POST_NONE)
    try:
        t = p.inner_text("body")
        assert "Chưa có bài Tiếng Việt" in t
        assert ev(p, "return [...document.querySelectorAll('[data-channel]')].filter(vis).length;") == 4
        assert buttons(p) == ["Tạo bài đăng"]
        assert "Chia sẻ" not in buttons(p), "chưa có bài thì không có Chia sẻ"
    finally:
        close(p)


def test_state_loading_shows_skeleton_no_buttons(world):
    p = open_post(world, mode="loading", settle=500)
    try:
        assert ev(p, "return vis(document.querySelector('[data-body] [role=status]'));"), "khung xương đang tải"
        assert buttons(p) == []
    finally:
        close(p)


def test_state_network_error_has_retry_and_hides_config(world):
    p = open_post(world, mode="error", settle=1600)   # EDGERETRY vong 8: GET loi mang thu lai 1 lan sau 1 s
    try:
        assert ev(p, "return vis(document.querySelector('[data-body] [role=alert]'));")
        assert "Thử lại" in p.inner_text("[data-body]")
        assert ev(p, "return [...document.querySelectorAll('[data-channel],[data-photos]')].filter(vis).length;") == 0
        assert buttons(p) == []
    finally:
        close(p)


def test_state_401_session_expired_no_retry(world):
    p = open_post(world, mode="401")
    try:
        t = p.inner_text("[data-body]")
        assert "Phiên đã hết hạn" in t and "Thử lại" not in t, t
        assert ev(p, "return [...document.querySelectorAll('[data-channel],[data-photos]')].filter(vis).length;") == 0
        assert buttons(p) == []
    finally:
        close(p)


# ==================================================================================================== màu chỉ qua token
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def test_no_hex_in_post_page_and_css_block():
    js = (V3 / "pages-post3.js").read_text(encoding="utf-8")
    assert not HEX.findall(js), HEX.findall(js)
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert "/* V3FIX post */" in css, "khối CSS riêng ở cuối v3.css"
    block = css.split("/* V3FIX post */", 1)[1]
    assert not HEX.findall(block), HEX.findall(block)
    for banned in ("fetch(", "window.Telegram", "location."):
        assert banned not in js, banned
