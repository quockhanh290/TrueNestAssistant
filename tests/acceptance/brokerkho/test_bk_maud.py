"""M-MAUD 11/12/2026 (Khanh duyệt mẫu D, ui/mock-m-save-book-2026-12-11/D-*): /m/<tên> dùng lại luồng BOOKALL của /s/.

Kiểm: tim kính BOOKALL trên dòng / lưới / thẻ nổi bật / ảnh chi tiết; không còn «Lưu căn», bảng «Căn đã lưu», form đặt lịch 1 căn;
chi tiết có 2 nút đáy không chia đều (nút phụ hẹp «Thêm vào danh sách», nút chính «Đặt lịch xem»); «Đặt lịch xem» trên chi tiết
thêm căn + mở thẳng bước xác nhận của BOOKALL (trang /s/ tạo bởi askmany, #dat-lich); danh sách không giới hạn, một buổi
xem tối đa 5 căn (Khanh 11/12 «Tách lưu và đặt»); màn gửi xong có
«Mở trong Telegram» (K41). Một mã cho tim/thanh đáy (share._detail_heart, share._book_bar, share.bookall_bar_css).
Ảnh 390x844 chỉ chụp khi đặt M_MAUD_SHOTS=<thư mục> (không phải test quyết định đạt/trượt)."""
import datetime
import os
import pathlib
import re

import pytest

from brokerkho_harness import P, app, open_page, world  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]
STATIC = ROOT / "webapp" / "static" / "m"
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def _seed(app, n=4):
    for i in range(1, n + 1):
        app.world.add("L%d" % i, P, price_vnd=7_000_000 + i * 1_000_000)
    return open_page(app, P)


# ------------------------------------------------------------------ server side
def test_hearts_on_rows_grid_and_featured_and_the_shared_bar(app):
    slug = _seed(app, 5)
    raw = app.m(slug)[2]
    # 3 thẻ nổi bật (tim lớn gl--d) + 2 dòng (tim nhỏ gl--l; kiểu lưới dùng cùng dòng)
    assert len(re.findall(r'class="bk2-bm gl gl--d"[^>]*data-bm="L\d"', raw)) == 3
    assert len(re.findall(r'class="bk2-bm gl gl--l"[^>]*data-bm="L\d"', raw)) == 2
    assert "data-bk-bar" in raw and '<div class="p1bar">' in raw and "data-bar-book hidden" in raw, "danh sách: thanh 1 nút"
    assert ".p1bar{" in raw and ".gl--l{" in raw, "CSS tim + thanh đáy là bản chung của /s/ (bookall_bar_css)"
    assert "/static/m/m-save.js" in raw and 'data-bk-t="' in raw
    for gone in ("data-saved-open", "data-saved-sheet", "Căn đã lưu", "data-ft-rows"):
        assert gone not in raw, gone


def test_detail_has_heart_two_bottom_buttons_and_no_one_home_form(app):
    slug = _seed(app, 1)
    raw = app.call("GET", f"/m/{slug}/L1")[2]
    assert re.search(r'class="bk2-bm gl gl--d"[^>]*data-bm="L1"', raw), "tim trên ảnh chi tiết"
    assert '<form data-form="book"' not in raw and "data-m-save" not in raw and "Lưu căn" not in raw
    bar = raw[raw.index("data-bk-bar"):]
    assert bar.index("data-bar-pill") < bar.index("data-bar-book"), "nút phụ bên trái, nút chính bên phải"
    assert '<div class="p1bar p2bar">' in bar and 'class="pill p2main" data-bar-book>Đặt lịch xem<' in bar
    assert "data-bar-line hidden" in bar, "dòng «Danh sách xem · N căn» chỉ hiện khi N >= 1"
    en = app.call("GET", f"/m/{slug}/L1?lang=en")[2]
    assert "data-bar-book>Book a viewing<" in en


def test_two_buttons_are_not_split_evenly():
    from webapp import share
    css = share.bookall_bar_css()
    sec = re.search(r"\.p2bar \[data-bar-pill\]\{([^}]*)\}", css).group(1)
    main = re.search(r"\.p2bar \.p2main\{([^}]*)\}", css).group(1)
    assert "flex:0 0 auto" in sec and "14px" in sec and "flex:1 1 auto" in main
    assert "white-space:nowrap" in css, "chữ nút một dòng"
    assert not HEX.search(css), "màu chỉ qua token"


def test_one_home_ask_page_opens_the_bookall_confirm_step_and_d7_attrs(app, monkeypatch):
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    slug = _seed(app, 1)
    status, data, raw, _h = app.call("POST", f"/m/{slug}/askmany", body={"ids": ["L1"], "lang": ""})
    assert status == 200, raw[:300]
    page = app.call("GET", data["url"])[2]
    assert "data-bk-multi>" in page and 'id="v-bk"' in page, "1 căn từ /m/ cũng dùng bước xác nhận chung (D-6)"
    assert 'data-go="so-sanh"' not in page.split("<script", 1)[0], "1 căn: không có nút so sánh"
    assert 'data-m-sent=""' in page and f'data-m-tg="/m/{slug}/shortlist"' in page and 'data-m-tg-t="Mở trong Telegram"' in page
    monkeypatch.delenv("RENTER_BOT_USERNAME")
    page = app.call("GET", data["url"])[2]
    assert 'data-m-sent=""' in page and "data-m-tg=" not in page, "không có bot khách thì không có nút Telegram"


def test_broker_one_home_link_uses_the_shared_flow(app):
    """Khanh duyệt s-2 (11/12): link 1 căn của MG bỏ form trong trang, 1 nút đáy mở bước xác nhận chung; không phải trang /m/."""
    _seed(app, 1)
    from db import share as share_db
    token = share_db.create_share_page(P, ["L1"], prepared=True, lang="vi")
    page = app.call("GET", f"/s/{token}")[2]
    assert "data-bk-one hidden" in page and '<form data-form="book"' not in page and 'data-m-sent=""' not in page


def test_static_files_keep_the_layer_rules():
    save, data = (STATIC / "m-save.js").read_text(encoding="utf-8"), (STATIC / "m-data.js").read_text(encoding="utf-8")
    assert "localStorage" not in save and "fetch(" not in save and "location" not in save and "window.Telegram" not in save
    # Khanh 11/12 «Tách lưu và đặt»: danh sách xem không giới hạn, dữ liệu cũ giữ hết; trần 5 chỉ cho một buổi xem
    assert "VIEW_MAX = 5" in data and "slice(" not in data.split("function savedSave", 1)[1].split("var ASK_KEY", 1)[0]
    for f in (save, (STATIC / "m.js").read_text(encoding="utf-8"), (STATIC / "m.css").read_text(encoding="utf-8")):
        assert not HEX.search(f.replace("&#", "")), "không mã hex ngoài tokens.css"


# ------------------------------------------------------------------ browser side
def _browser(app):
    sync = pytest.importorskip("playwright.sync_api")
    import test_bk_profile as prof
    return sync, prof


def _new(br, prof, scheme="light"):
    page = br.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
    page.route("**/*", prof._handler)
    page.set_default_timeout(8000)
    page.errors = []
    page.on("pageerror", lambda e: page.errors.append(str(e) + " @ " + str(getattr(e, "stack", ""))[:300]))
    return page


def _fill(page, phone="0901111111"):
    f = page.locator("#v-bk form")
    f.locator("input[name=name]").fill("Lan")
    f.locator("input[name=phone]").fill(phone)
    f.locator("[data-channel=zalo]").click()
    f.locator("input[name=consent]").check()
    f.locator("[data-day]:not([data-band]):not([data-day-more])").nth(1).click()
    f.locator(".slots:not([hidden]) .slot:not([disabled])").first.click()


@pytest.mark.timeout(120)
def test_browser_unlimited_list_detail_book_five_per_viewing_and_sent_screen(app, monkeypatch):
    """Khanh 11/12 «Tách lưu và đặt»: tim thêm được mãi; «Đặt lịch xem» ở chi tiết = căn đó + 4 căn thêm gần nhất tích sẵn,
    các căn còn lại hiện không tích; tích căn thứ 6 -> câu bk_max, không tích được."""
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    sync, prof = _browser(app)
    slug = _seed(app, 7)
    base = "http://127.0.0.1:%d" % app.port
    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        page = _new(br, prof)
        page.goto(f"{base}/m/{slug}", wait_until="networkidle")
        page.evaluate("localStorage.setItem('tn_m_saved_%s', JSON.stringify(['L1','L2','L3','L4','L5','L6']))" % slug)
        page.reload(wait_until="networkidle")
        assert not page.errors, page.errors
        assert page.locator("[data-bar-n]").inner_text() == "6 căn", "dữ liệu cũ dài hơn 5 giữ hết"
        page.locator('.bk2-bm[data-bm="L6"]').first.click()        # MFIX 12/12: dấu trang chỉ hiện khi đã lưu -> chạm = bỏ lưu
        assert page.locator("[data-bk-toast]").is_hidden()
        assert "/m/" in page.url and "L6" not in page.url, "chạm dấu trang không mở chi tiết"
        assert page.locator("[data-bar-n]").inner_text() == "5 căn"
        page.evaluate("localStorage.setItem('tn_m_saved_%s', JSON.stringify(['L1','L2','L3','L4','L5','L6']))" % slug)   # thêm lại: ở chi tiết, không có trần
        page.reload(wait_until="networkidle")
        assert page.locator("[data-bar-n]").inner_text() == "6 căn"
        # chi tiết L7: 2 nút; «Đặt lịch xem» = thêm L7 + mở thẳng bước xác nhận
        page.goto(f"{base}/m/{slug}/L7", wait_until="networkidle")
        assert page.locator("[data-bar-pill]").inner_text() == "Thêm vào danh sách"
        assert page.locator("[data-bar-line]").inner_text() == "Danh sách xem · 6 căn"
        w_sec = page.locator("[data-bar-pill]").bounding_box()["width"]
        w_main = page.locator("[data-bar-book]").bounding_box()["width"]
        assert w_sec < w_main, (w_sec, w_main)
        with page.expect_navigation():
            page.locator("[data-bar-book]").click()
        page.wait_for_load_state("networkidle")
        assert "/s/" in page.url and page.url.endswith("#dat-lich")
        assert page.locator("#v-bk").is_visible(), "mở thẳng bước xác nhận"
        assert page.locator("[data-bk-homes-t]").inner_text() == "Các căn sẽ xem (5/5)"
        ticks = lambda: {c.get_attribute("data-bk-tick"): c.is_checked() for c in page.locator("[data-bk-tick]").all()}
        assert ticks() == {"L7": True, "L6": True, "L5": True, "L4": True, "L3": True, "L2": False, "L1": False}
        page.locator('[data-bk-tick="L2"]').click()
        assert "tối đa 5 căn" in page.locator("[data-bk-toast]").inner_text()
        assert not page.locator('[data-bk-tick="L2"]').is_checked(), "căn thứ 6 không tích được"
        page.locator('[data-bk-tick="L3"]').click()
        page.locator('[data-bk-tick="L1"]').click()
        assert page.locator("[data-bk-homes-t]").inner_text() == "Các căn sẽ xem (5/5)"
        _fill(page)
        page.locator("#v-bk button[type=submit]").click()
        page.locator("[data-m-tg-go]").wait_for(state="visible")
        assert page.locator(".bk2-sentbox h2").inner_text() == "Đã gửi yêu cầu cho 5 căn"
        assert page.locator("[data-m-tg-go]").inner_text() == "Mở trong Telegram"
        # Khanh 11/12 «Thẻ MG theo luật trang»: đúng thẻ môi giới của trang; trang /m/ không gắn khách -> có số + nút liên hệ
        card = page.locator(".bk2-sentmb[data-broker-card]")
        assert card.is_visible() and card.locator(".broker-b__phone").count() == 1 and card.locator(".s2-rb").count() == 1
        assert not page.errors, page.errors
        # Khanh 11/12 «/m/ nhớ lịch đã đặt»: «Về danh sách» về /m/<tên>; căn đã gửi rời danh sách xem (7 - 5 = 2: L2, L3);
        # đầu danh sách có thẻ trạng thái từng căn (câu r_bk_* của /s/) + «Hủy lịch»
        back = page.locator("[data-sent-back]")
        assert back.get_attribute("href") == f"/m/{slug}"
        with page.expect_navigation():
            back.click()
        page.wait_for_load_state("networkidle")
        assert page.url.split("#")[0].endswith(f"/m/{slug}")
        assert page.locator("[data-bar-n]").inner_text() == "2 căn", "căn đã đặt rời danh sách xem"
        # Khanh 11/12 «một lần đặt = một thẻ»: ĐÚNG thẻ buổi xem của /s/ (tnBk.drawGroup): 1 thẻ cho 5 căn, 1 nút hủy cả buổi
        page.wait_for_function("document.querySelectorAll('[data-m-bk] [data-bk-card=pending]').length===1")
        g = page.locator("[data-m-bk] [data-bk-card=pending]")
        assert g.locator(".bk2-li").count() == 5 and g.locator("[data-g-cancel]").count() == 1
        # M-MAUD 11/12 đêm: tên căn trong thẻ là chữ thường (app2.css «.t» tô màu nhấn + rộng 44px, không được lan vào thẻ)
        t_color, t_width, body_color, btn_bg = page.evaluate("""() => {
            const t = document.querySelector('[data-m-bk] .bk2-li .t'), b = document.querySelector('[data-m-bk] .bk2-li .t b');
            const btn = document.querySelector('[data-m-bk] [data-g-cancel]');
            return [getComputedStyle(b).color, t.getBoundingClientRect().width, getComputedStyle(document.body).color,
                    getComputedStyle(btn).color];
        }""")
        assert t_color == body_color and t_color != btn_bg, (t_color, body_color, btn_bg)
        assert t_width > 100, t_width
        assert page.locator("[data-m-bk] [data-bk-card]").count() == 1
        # chi tiết căn đã đặt: thẻ của buổi chứa căn đó, không còn 2 nút; hủy cả buổi -> thẻ biến mất, căn về lại được
        page.goto(f"{base}/m/{slug}/L7", wait_until="networkidle")
        page.wait_for_function("document.querySelectorAll('[data-m-bk] [data-bk-card=pending]').length===1")
        assert page.locator("[data-m-bk] .bk2-li").count() == 5 and page.locator("[data-bk-bar]").is_hidden()
        page.locator("[data-m-bk] [data-g-cancel]").click()
        assert "hủy" in page.locator("[data-m-bk] [data-cancel-confirm]").inner_text().lower()
        page.locator("[data-m-bk] [data-g-cancel-yes]").click()
        page.wait_for_function("!document.querySelector('[data-m-bk] [data-bk-card]')")
        assert page.locator("[data-bk-bar]").is_visible(), "buổi đã hủy: căn đặt lại được"
        assert not page.errors, page.errors
        br.close()
    rows = app.world.rows("SELECT listing_id FROM share_bookings WHERE broker_id=? ORDER BY listing_id", (P,))
    assert [r["listing_id"] for r in rows] == ["L1", "L4", "L5", "L6", "L7"]
    st = app.world.rows("SELECT listing_id, status FROM share_bookings WHERE broker_id=?", (P,))
    assert all(r["status"] != "pending" for r in st), "hủy cả buổi từ /m/ đi qua /booking-cancel cho mọi căn của buổi"


@pytest.mark.timeout(120)
def test_390px_screenshots(app, monkeypatch):
    out = os.environ.get("M_MAUD_SHOTS")
    if not out:
        pytest.skip("set M_MAUD_SHOTS to a folder to take the pictures")
    monkeypatch.setenv("RENTER_BOT_USERNAME", "truenest_sale_testbot")
    sync, prof = _browser(app)
    prof._seed_many(app)
    slug = open_page(app, P)
    base = "http://127.0.0.1:%d" % app.port
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)

    def shot(page, name, scheme):
        page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
        page.wait_for_timeout(250)
        page.screenshot(path=str(out / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))))

    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        for scheme in ("light", "dark"):
            page = _new(br, prof, scheme)
            page.goto(f"{base}/m/{slug}", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            # MFIX 12/12: dấu trang chỉ hiện khi căn đã lưu -> đánh dấu sẵn L4, L1 rồi nạp lại (không còn chạm được căn chưa lưu)
            page.evaluate("localStorage.setItem('tn_m_saved_%s', JSON.stringify(['L4','L1']))" % slug)
            page.reload(wait_until="networkidle")
            page.evaluate("window.scrollTo(0, document.querySelector('[data-group]:not([data-group=featured])').offsetTop - 60)")
            shot(page, "1-danhsach", scheme)
            page.locator("[data-view-grid]").click()
            page.evaluate("window.scrollTo(0, 0)")
            shot(page, "2-luoi-noibat", scheme)
            page.evaluate("window.scrollTo(0, document.querySelector('[data-group]:not([data-group=featured])').offsetTop - 60)")
            shot(page, "2b-luoi", scheme)
            page.locator("[data-view-grid]").click()
            page.goto(f"{base}/m/{slug}/L3", wait_until="networkidle")
            shot(page, "3-chitiet-chuathem", scheme)
            page.locator("[data-bar-pill]").click()
            shot(page, "4-chitiet-dathem", scheme)
            with page.expect_navigation():
                page.locator("[data-bar-book]").click()
            page.wait_for_load_state("networkidle")
            shot(page, "5-xacnhan-3can", scheme)
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            shot(page, "5b-xacnhan-3can-cuoi", scheme)
            _fill(page, "0901111111" if scheme == "light" else "0902222222")
            page.locator("#v-bk button[type=submit]").click()
            page.locator("[data-m-tg-go]").wait_for(state="visible")
            shot(page, "7-guixong", scheme)
            # Khanh 11/12 «/m/ nhớ lịch đã đặt»: về /m/ -> thẻ trạng thái lịch đã đặt; chi tiết căn đã đặt
            with page.expect_navigation():
                page.locator("[data-sent-back]").click()
            page.wait_for_function("document.querySelectorAll('[data-m-bk] [data-bk-card=pending]').length===1")
            shot(page, "8-m-sau-khi-dat", scheme)
            page.goto(f"{base}/m/{slug}/L3", wait_until="networkidle")
            page.wait_for_function("document.querySelectorAll('[data-m-bk] [data-bk-card=pending]').length===1")
            shot(page, "9-chitiet-dadat", scheme)
            # 1 căn: danh sách trống, chi tiết «Đặt lịch xem» ngay
            page.goto(f"{base}/m/{slug}/L7", wait_until="networkidle")
            page.evaluate("localStorage.removeItem('tn_m_saved_%s')" % slug)
            page.reload(wait_until="networkidle")
            with page.expect_navigation():
                page.locator("[data-bar-book]").click()
            page.wait_for_load_state("networkidle")
            shot(page, "6-xacnhan-1can", scheme)
            page.close()
        br.close()


@pytest.mark.timeout(120)
def test_390px_s_real_screens(app):
    """Ảnh /s/ thật (Khanh duyệt s-1/s-2/s-4 11/12, nay đã code): chi tiết link nhiều căn 2 nút; link 1 căn thật 1 nút đáy;
    bước xác nhận 1 căn; màn gửi xong có thẻ môi giới của trang; thẻ trạng thái sau khi đặt.
    Chỉ chạy khi đặt M_MAUD_S_SHOTS=<thư mục>."""
    out = os.environ.get("M_MAUD_S_SHOTS")
    if not out:
        pytest.skip("set M_MAUD_S_SHOTS to a folder to take the pictures")
    sync, prof = _browser(app)
    prof._seed_many(app)
    from db import share as share_db
    many = share_db.create_share_page(P, ["L1", "L2", "L3"], prepared=True, lang="vi")
    base = "http://127.0.0.1:%d" % app.port
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)

    def shot(page, name, scheme):
        page.evaluate("document.documentElement.setAttribute('data-scheme','%s')" % scheme)
        page.wait_for_timeout(250)
        page.screenshot(path=str(out / ("s-%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))))

    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        for scheme in ("light", "dark"):
            one = share_db.create_share_page(P, ["L4" if scheme == "light" else "L5"], prepared=True, lang="vi")
            page = _new(br, prof, scheme)
            page.goto(f"{base}/s/{many}", wait_until="networkidle")
            page.evaluate("localStorage.clear()")
            page.reload(wait_until="networkidle")
            page.locator('#v-list .bk2-bm[data-bm="L1"]').click()
            page.locator(".s2-lrow").nth(1).click()
            page.locator("#v-can-2").wait_for(state="visible")
            shot(page, "1-chitiet-nhieucan-2nut", scheme)
            page.goto(f"{base}/s/{one}", wait_until="networkidle")
            page.locator("[data-bar-book]").wait_for(state="visible")
            shot(page, "2-link1can-1nut", scheme)
            page.locator("[data-bar-book]").click()
            page.locator("#v-bk").wait_for(state="visible")
            shot(page, "3-xacnhan-1can", scheme)
            _fill(page, "0903333333" if scheme == "light" else "0904444444")
            page.locator("#v-bk button[type=submit]").click()
            page.locator(".bk2-sentbox").wait_for(state="visible")
            shot(page, "4-guixong", scheme)
            page.locator("[data-sent-back]").click()
            page.locator("#v-can-1 [data-bk-card]").wait_for(state="visible")
            shot(page, "5-link1can-dadat", scheme)
            page.close()
        br.close()


@pytest.mark.timeout(120)
def test_browser_bookmark_shows_only_on_saved_rows_and_cards(app):
    """MFIX 12/12 (Khanh): icon «Lưu» là dấu trang (không phải tim) và chỉ hiện trên căn ĐÃ lưu; căn chưa lưu không có icon."""
    sync, prof = _browser(app)
    slug = _seed(app, 5)
    base = "http://127.0.0.1:%d" % app.port
    from webapp import share
    assert "m19 21-7-4-7 4V5" in share._BM_PATH and "a5.5 5.5" not in share._BM_PATH, "dấu trang, không còn đường tim"
    with sync.sync_playwright() as p:
        br = p.chromium.launch()
        page = _new(br, prof)
        page.goto(f"{base}/m/{slug}", wait_until="networkidle")
        page.evaluate("localStorage.setItem('tn_m_saved_%s', JSON.stringify(['L4']))" % slug)
        page.reload(wait_until="networkidle")
        assert not page.errors, page.errors
        shown = page.locator(".v3-lr__ph .bk2-bm, .m-ft__p .bk2-bm")
        assert shown.count() >= 2, "có dòng/thẻ để kiểm"
        visible = [e.get_attribute("data-bm") for e in shown.all() if e.is_visible()]
        assert visible and set(visible) == {"L4"}, "chỉ căn đã lưu (L4) có dấu trang: %s" % visible
        assert page.locator('.bk2-bm[data-bm="L4"]').first.get_attribute("aria-pressed") == "true"
        br.close()
