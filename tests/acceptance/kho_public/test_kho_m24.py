"""KHO-M24 (Khanh duyet 24/11/2026 "Duyet anh kho cong khai"): /kho in the approved layout of
ui/mock-kho-public-2026-11-24 (shots 01-11). Spec .coord/kho-public-mock24/spec.md; decision docs/design/kho-public-2026-11-24.md.
-k l1 = detail page (spec 1), -k l2 = list + states + needUrl (spec 2). Real API on a temporary database, Chromium.
Set KHO_SHOTS=<folder> to save screenshots (never committed)."""
import json
import os
import re
import shutil
import subprocess

import pytest

pw = pytest.importorskip("playwright.sync_api")

from kho_public_harness import A, B, C, D, HASH, NAMES, PHONES, add, db  # noqa: F401,E402
from test_api import Web  # noqa: E402

import webapp.server as server  # noqa: E402
import kho_public  # noqa: E402

SHOTS = os.environ.get("KHO_SHOTS")
KHO = os.path.join(os.path.dirname(server.__file__), "static", "kho")
NODE = shutil.which("node")
BOT = "truenest_sale_stagingbot"
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="400"><rect width="600" height="400" fill="#7aa7c7"/>'
       '<rect x="60" y="120" width="480" height="220" fill="#d8e4ec"/></svg>')


def _seed(db):
    brokers = [A, B, C, D]
    for i, p in enumerate([9, 10, 11, 13, 14, 15]):
        add(db, "m%d" % i, brokers[i % 4], hashes=[(0x0101010101010101 * (i + 1)) % (1 << 64)], price_vnd=p * 1_000_000,
            district="Hải Châu", bedrooms=2, area_m2=55 + i)
    # the detail subject: 12 M, deposit 1 month, pay_months unknown -> move-in money 12 + 12 = 24 M
    add(db, "tg:0123456789ab", A, hashes=[HASH[0]], price_vnd=12_000_000, district="Hải Châu", bedrooms=2, bathrooms=2,
        area_m2=72, furnishing="full", available_from="2026-12-01", deposit_months=1)
    add(db, "pay3", B, hashes=[HASH[1]], price_vnd=16_000_000, district="Thanh Khê", bedrooms=1, deposit_months=2,
        pay_months=3)


def _web(db, monkeypatch, bot):
    monkeypatch.setattr(server, "BOT_TOKEN", "123:test")
    monkeypatch.setattr(server, "DEV_MODE", False)
    monkeypatch.setattr(kho_public, "DB_PATH", db)
    if bot:
        monkeypatch.setenv("RENTER_BOT_USERNAME", BOT)
    else:
        monkeypatch.delenv("RENTER_BOT_USERNAME", raising=False)
    kho_public.reset()
    return Web()


@pytest.fixture(params=[True], ids=["bot"])
def web(request, db, monkeypatch):
    w = _web(db, monkeypatch, request.param)
    yield w
    w.close()
    kho_public.reset()


@pytest.fixture
def web_nobot(db, monkeypatch):
    w = _web(db, monkeypatch, False)
    yield w
    w.close()
    kho_public.reset()


def _browser(web, db, width, height):
    _seed(db)
    p = pw.sync_playwright().start()
    try:
        browser = p.chromium.launch()
    except Exception as exc:
        p.stop()
        pytest.skip("chromium not available: %s" % exc)
    ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1, locale="vi-VN")
    pg = ctx.new_page()
    pg.route("**/cdn.truenest.test/**", lambda r: r.fulfill(status=200, content_type="image/svg+xml", body=SVG))
    pg.route("**/maps.googleapis.com/**", lambda r: r.abort())
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.base = "http://127.0.0.1:%d" % web.port
    pg.ctx = ctx
    return p, browser, pg


@pytest.fixture
def phone(web, db):
    p, b, pg = _browser(web, db, 390, 844)
    yield pg
    b.close()
    p.stop()


@pytest.fixture
def desk(web, db):
    p, b, pg = _browser(web, db, 1280, 900)
    yield pg
    b.close()
    p.stop()


@pytest.fixture
def phone_nobot(web_nobot, db):
    p, b, pg = _browser(web_nobot, db, 390, 844)
    yield pg
    b.close()
    p.stop()


def _shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.screenshot(path=os.path.join(SHOTS, name + ".png"))


def _no_overflow(pg, width):
    assert pg.evaluate("document.documentElement.scrollWidth") <= width, "horizontal overflow at %d px" % width


def _box(pg, sel):
    b = pg.locator(sel).first.bounding_box()
    assert b, "%s is not visible" % sel
    return b


def _open(pg, url, ready, scheme="light"):
    pg.emulate_media(color_scheme=scheme)
    pg.goto(pg.base + url)
    pg.wait_for_selector(ready, timeout=15000)
    pg.wait_for_timeout(300)


# ======================================= LUOT 1: chi tiet ============================================================

def test_l1_detail_first_screen_phone(phone):
    _open(phone, "/kho?view=list", "[data-act=open]")
    eid = _id_of(phone, [], 12_000_000)   # entry ids are server-made: read the real one from the API
    for scheme in ("light", "dark"):
        _open(phone, "/kho/" + eid, "[data-k=price]", scheme)
        price = _box(phone, "[data-k=price]")
        assert price["y"] + price["height"] <= 844, "price must be inside the first 390x844 screen (spec 1.2)"
        badges = phone.inner_text(".badges")
        assert "01/12" in badges, "available-from badge (spec 1.2)"
        for act in ("cmp", "compare", "share"):
            assert phone.locator(".acts [data-act=%s]" % act).count() == 1, "acts row needs data-act=%s" % act
        assert phone.locator(".kf > *").count() == 4, "4 key-fact tiles"
        assert "72" in phone.inner_text(".kf")
        assert phone.get_attribute("[data-k=total]", "data-vnd") == "24000000", "12 M rent + 1 month deposit"
        assert phone.locator(".terms tr").count() >= 5, "terms table from D.specs"
        agent = phone.inner_text(".agent")
        assert NAMES[A].split()[0] in agent or NAMES[A] in agent
        bar = phone.inner_text(".bar")
        assert "12tr" in bar.replace(" ", "") and phone.locator(".bar .btn").count() == 1, "bar = price + one button"
        body = phone.inner_text("body")
        assert all(ph not in body for ph in PHONES.values()), "no phone number on the page"
        _no_overflow(phone, 390)
        _shot(phone, "m24-detail-%s-390" % scheme)
    assert phone.errors == []


def _id_of(pg, ids, price_vnd):
    """The public id of the entry with this price, read from the list API (the page shows ids, not prices)."""
    r = pg.request.get(pg.base + "/api/kho?per_page=50")
    items = r.json().get("items") or []
    for it in items:
        if it.get("price_vnd") == price_vnd:
            return it["id"]
    raise AssertionError("no entry at %d in %s" % (price_vnd, [i.get("price_vnd") for i in items]))


def test_l1_move_in_money_uses_pay_months(phone):
    _open(phone, "/kho?view=list", "[data-act=open]")
    _open(phone, "/kho/" + _id_of(phone, [], 16_000_000), "[data-k=price]")
    assert phone.get_attribute("[data-k=total]", "data-vnd") == "80000000", "16 M x 3 months + 16 M x 2 deposit"


def test_l1_no_move_in_block_without_deposit(phone):
    """A home without deposit_months does not reach the kho (rule score), so the detail answer is edited in flight."""
    _open(phone, "/kho?view=list", "[data-act=open]")
    eid = _id_of(phone, [], 12_000_000)

    def nodep(route):
        r = route.fetch()
        body = r.json()
        body["deposit_months"] = None
        route.fulfill(response=r, body=json.dumps(body), content_type="application/json")
    phone.route("**/api/kho/*", nodep)
    _open(phone, "/kho/" + eid, "[data-k=price]")
    assert phone.locator(".cost").count() == 0, "deposit unknown: no invented move-in money"


def test_l1_every_ask_button_opens_the_bot_with_the_home(phone):
    _open(phone, "/kho?view=list", "[data-act=open]")
    eid = _id_of(phone, [], 12_000_000)
    _open(phone, "/kho/" + eid, "[data-k=price]")
    hrefs = phone.eval_on_selector_all(".bar a.btn, .agent a.btn", "els => els.map(e => e.getAttribute('href'))")
    assert len(hrefs) == 2, hrefs
    assert all(re.fullmatch(r"https://t\.me/%s\?start=[a-z0-9_]{1,64}" % BOT, h or "") for h in hrefs), hrefs
    assert len(set(hrefs)) == 1
    for sel in (".bar a.btn", ".agent a.btn"):
        assert phone.inner_text(sel).strip() == "Hỏi xem căn", "Khanh 25/11: the button says 'Hỏi xem căn' (mock)"
    assert "Xin xem" not in phone.inner_text("body")


def test_l1_share_copies_the_link_when_no_share_sheet(phone):
    phone.ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=phone.base)
    phone.add_init_script("try { delete Navigator.prototype.share; } catch (e) {} navigator.share = undefined;")
    _open(phone, "/kho?view=list", "[data-act=open]")
    eid = _id_of(phone, [], 12_000_000)
    _open(phone, "/kho/" + eid, "[data-k=price]")
    phone.click(".acts [data-act=share]")
    phone.wait_for_function("document.body.innerText.indexOf('Đã chép liên kết') > -1", timeout=3000)
    assert "/kho/" in phone.evaluate("navigator.clipboard.readText()")


def test_l1_desktop_gallery_aside_no_bar(desk):
    _open(desk, "/kho?view=list", "[data-act=open]")
    _open(desk, "/kho/" + _id_of(desk, [], 12_000_000), ".aside")
    assert desk.locator(".kgal img").count() >= 3
    assert "+2" in desk.inner_text(".kgal"), "5 photos, 3 shown -> +2"
    aside = desk.locator(".aside")
    assert aside.is_visible() and desk.evaluate("getComputedStyle(document.querySelector('.aside')).position") == "sticky"
    assert "24tr" in aside.inner_text().replace(" ", ""), "aside shows the move-in money"
    assert aside.locator("a.btn").count() == 1
    assert not desk.locator(".bar").is_visible(), "no bottom bar on desktop"
    _no_overflow(desk, 1280)
    _shot(desk, "m24-detail-1280")
    assert desk.errors == []


def test_l1_l2_no_colour_literals_in_kho_files():
    for name in ("kho-ui.js", "kho.css", "kho-data.js", "kho-i18n.js"):
        with open(os.path.join(KHO, name), encoding="utf-8") as fh:
            src = fh.read()
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b(?![\w-])", re.sub(r"&#\d+;|#[a-z][\w-]*\b", "", src)), name
        assert not re.search(r"\brgba?\(", src), name


# ======================================= LUOT 2: danh sach + trang thai ==============================================

def test_l2_list_cards_phone(phone):
    for scheme in ("light", "dark"):
        _open(phone, "/kho?view=list", ".kcard", scheme)
        assert phone.locator(".kcard").count() == 8
        first = _box(phone, ".kcard")
        assert first["y"] < 844, "the first card starts on the first screen"
        assert phone.locator(".kcard").first.locator("img").count() == 1
        assert re.search(r"\d", phone.locator(".kcard").first.inner_text()), "price on the card"
        _no_overflow(phone, 390)
        _shot(phone, "m24-list-%s-390" % scheme)
    phone.click(".kcard >> nth=0")
    phone.wait_for_selector("[data-k=price]")
    assert "/kho/" in phone.url
    assert phone.errors == []


def test_l2_list_desktop_side_filter_and_three_columns(desk):
    _open(desk, "/kho?view=list", ".kcard")
    assert desk.locator(".kside").is_visible()
    b = [desk.locator(".kcard").nth(i).bounding_box() for i in range(3)]
    assert abs(b[0]["y"] - b[1]["y"]) < 2 and abs(b[1]["y"] - b[2]["y"]) < 2, "3 cards on one row"
    assert b[0]["x"] < b[1]["x"] < b[2]["x"]
    desk.click(".kside [data-v='Thanh Khê']")
    desk.wait_for_function("document.querySelectorAll('.kcard').length === 1")
    assert "district=" in desk.url
    _no_overflow(desk, 1280)
    _shot(desk, "m24-list-1280")
    assert desk.errors == []


FILTERED = "/kho?view=list&district=S%C6%A1n%20Tr%C3%A0&beds=2&price=8-15&type=apartment"


def _assert_no_counts(pg):
    assert pg.locator(".chip .n").count() == 0, "no filter count outside ok/empty"
    sub = pg.inner_text(".sub")
    assert not re.search(r"\d", sub), "subtitle has no number in this state: %r" % sub


def test_l2_loading_error_429_show_no_counts(phone):
    def slow(route):
        phone.wait_for_timeout(1500)
        route.continue_()
    phone.route("**/api/kho?**", slow)
    phone.goto(phone.base + FILTERED)
    phone.wait_for_selector("[aria-busy=true]", timeout=3000)
    _assert_no_counts(phone)
    phone.unroute("**/api/kho?**")
    phone.route("**/api/kho?**", lambda r: r.abort())
    phone.goto(phone.base + FILTERED)
    phone.wait_for_selector(".state")
    _assert_no_counts(phone)
    assert "Danh mục cho thuê từ môi giới TrueNest" in phone.inner_text(".sub")
    body = phone.inner_text("#kho")
    assert "Không tải được danh sách" in body
    assert "Mạng đang chậm hoặc mất kết nối. Dữ liệu căn không bị mất." in body
    assert "Kiểm tra kết nối mạng rồi thử lại." not in body, "Khanh 25/11: the mock wording replaces the old one"
    for scheme in ("light", "dark"):
        phone.emulate_media(color_scheme=scheme)
        phone.wait_for_timeout(200)
        _shot(phone, "m24-error-%s-390" % scheme)
    phone.unroute("**/api/kho?**")
    phone.route("**/api/kho?**", lambda r: r.fulfill(status=429, content_type="application/json", body='{"error":"rate_limited"}'))
    phone.goto(phone.base + FILTERED)
    phone.wait_for_selector("#rl-btn")
    _assert_no_counts(phone)
    body = phone.inner_text("#kho")
    assert "Thử lại được sau khoảng 1 phút" in body
    assert "Bạn xem hơi nhanh" in body and "Trang tạm dừng để chống quét tự động. Chờ một chút rồi thử lại." in body
    assert "Quá nhiều yêu cầu" not in body, "Khanh 25/11: the mock wording replaces the old one"
    _shot(phone, "m24-429-390")


def test_l2_empty_has_clear_and_notify_is_hidden_behind_the_flag(phone):
    """Khanh 25/11: "Nho bot bao khi co can" stays hidden (flag D.FLAGS.needNotify, default off) until the client bot
    understands kn_ codes (luot 3). The bot IS configured here, so only the flag hides it."""
    _open(phone, FILTERED, ".state")
    assert phone.locator(".state [data-act=clear]").count() == 1
    assert phone.locator(".chip .n").count() == 1, "empty is an answer: the filter count stays"
    assert phone.evaluate("window.KhoData.FLAGS.needNotify") is False, "flag exists and is off by default"
    assert phone.locator("[data-k=notify]").count() == 0
    assert "Nhờ bot báo khi có căn" not in phone.inner_text("body")
    _shot(phone, "m24-empty-390")


def test_l2_empty_shows_notify_when_the_flag_is_on(phone):
    phone.add_init_script("""Object.defineProperty(window, 'KhoData', { configurable: true, set(v) {
        v.FLAGS.needNotify = true; Object.defineProperty(window, 'KhoData', { value: v, writable: true }); } });""")
    _open(phone, FILTERED, ".state")
    href = phone.get_attribute(".state a[data-k=notify]", "href")
    assert href == "https://t.me/%s?start=kn_sontra_2_p1_ap" % BOT
    assert "Nhờ bot báo khi có căn" in phone.inner_text(".state")


def test_l2_empty_without_bot_has_no_notify(phone_nobot):
    _open(phone_nobot, FILTERED, ".state")
    assert phone_nobot.locator(".state [data-act=clear]").count() == 1
    assert phone_nobot.locator("[data-k=notify]").count() == 0, "no bot: no invented link"


NEED_JS = r"""
const path = require('path'); const dir = process.argv[1];
require(path.join(dir, 'kho-i18n.js')); const D = require(path.join(dir, 'kho-data.js'));
const meta = { renter_bot: 'tn_bot' }, f = o => Object.assign(D.emptyFilters(), o);
const offByDefault = D.FLAGS && D.FLAGS.needNotify === false && D.needUrl(meta, f({})) === null;
D.FLAGS.needNotify = true;
console.log(JSON.stringify({
  fn: typeof D.needUrl, offByDefault,
  empty: D.needUrl(meta, f({})),
  full: D.needUrl(meta, f({ district: 'Ngũ Hành Sơn', beds: ['0', '1'], price: '25+', type: 'villa' })),
  hc: D.needUrl(meta, f({ district: 'Hải Châu', price: '0-8', type: 'house' })),
  dd: D.needUrl(meta, f({ district: 'Đường Đá', price: '15-25', type: 'studio' })),
  long: D.needUrl(meta, f({ district: 'Một Quận Có Tên Rất Rất Dài Để Thử Giới Hạn Sáu Mươi Bốn', beds: ['1','2','3','4','5','6','7','8','9'], price: '8-15', type: 'apartment' })),
  off: D.needUrl({ renter_bot: 'tn_bot', request_unavailable: true }, f({})),
  nobot: D.needUrl({}, f({})),
}));
"""


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_l2_need_url_codes():
    out = json.loads(subprocess.run([NODE, "-e", NEED_JS, KHO], capture_output=True, text=True, encoding="utf-8",
                                    check=True).stdout)
    assert out["fn"] == "function"
    assert out["offByDefault"] is True, "flag off -> needUrl null even with a bot"
    pre = "https://t.me/tn_bot?start="
    assert out["empty"] == pre + "kn_a_a_a_a"
    assert out["full"] == pre + "kn_nguhanhson_0x1_p3_vi"
    assert out["hc"] == pre + "kn_haichau_a_p0_ho"
    assert out["dd"] == pre + "kn_duongda_a_p2_st"
    code = out["long"][len(pre):]
    assert re.fullmatch(r"[a-z0-9_]{1,64}", code), code
    assert code.endswith("_p1_ap")
    assert out["off"] is None and out["nobot"] is None


# ======================================= LUOT 5: o tim kiem (spec 5) =================================================

def test_l5_search_box_filters_through_the_server_and_lives_in_the_url(phone):
    _open(phone, "/kho?view=list", ".kcard")
    box = ".ksearch input[type=search]"
    assert phone.get_attribute(box, "placeholder") == "Tìm phường, quận, loại nhà…"
    assert _box(phone, box)["y"] < 844
    phone.fill(box, "thanh khe")
    phone.press(box, "Enter")
    phone.wait_for_function("document.querySelectorAll('.kcard').length === 1")
    assert "q=thanh" in phone.url.replace("%20", " ").replace("+", " ") or "q=thanh%20khe" in phone.url
    phone.reload()
    phone.wait_for_selector(".kcard")
    assert phone.locator(".kcard").count() == 1 and phone.input_value(box) == "thanh khe"
    phone.fill(box, "Bach Dang")   # a street: never searchable
    phone.press(box, "Enter")
    phone.wait_for_selector(".state")
    phone.click(".state [data-act=clear]")
    phone.wait_for_function("document.querySelectorAll('.kcard').length === 8")
    assert "q=" not in phone.url and phone.input_value(box) == ""
    _no_overflow(phone, 390)
    assert phone.errors == []


def test_l5_search_box_on_desktop(desk):
    _open(desk, "/kho?view=list&q=2%20PN", ".kcard")
    assert desk.locator(".ksearch input[type=search]").is_visible()
    assert desk.locator(".kcard").count() == 7, "6 + the 12 M home have 2 PN; pay3 has 1"
    _no_overflow(desk, 1280)


# ======================================= LUOT 6: dong phu "N can . cap nhat <luc>" (dieu phoi 25/11) ================

def _with_updated(pg, days_ago):
    """Rewrite facets.updated_at of every list answer to `days_ago` days before now (browser clock)."""
    def handle(route):
        resp = route.fetch()
        data = resp.json()
        data["facets"]["updated_at"] = pg.evaluate("Date.now() / 1000") - days_ago * 86400
        route.fulfill(response=resp, body=json.dumps(data))
    pg.route("**/api/kho?**", handle)


def test_l6_sub_line_is_count_and_real_update_time(phone):
    _with_updated(phone, 0)
    _open(phone, "/kho?view=list", ".kcard")
    assert phone.inner_text(".sub").strip() == "8 căn · cập nhật hôm nay"
    phone.unroute("**/api/kho?**")
    _with_updated(phone, 1)
    _open(phone, "/kho?view=list", ".kcard")
    assert phone.inner_text(".sub").strip() == "8 căn · cập nhật hôm qua"
    phone.unroute("**/api/kho?**")
    _with_updated(phone, 6)
    _open(phone, "/kho?view=list", ".kcard")
    sub = phone.inner_text(".sub").strip()
    assert sub.startswith("8 căn · cập nhật ") and "hôm" not in sub and re.search(r"\d", sub[len("8 căn"):]), sub
    assert "Đà Nẵng" not in sub and "Căn cho thuê" not in sub, "the title above already says it"
    _shot(phone, "m24-list-light-390")


def test_l6_sub_line_count_follows_q_and_filters(phone):
    _open(phone, "/kho?view=list&q=thanh%20khe", ".kcard")
    assert phone.inner_text(".sub").strip().startswith("1 căn · ")
    _open(phone, "/kho?view=list&q=2%20PN&district=H%E1%BA%A3i%20Ch%C3%A2u", ".kcard")
    assert phone.locator(".kcard").count() == 7
    assert phone.inner_text(".sub").strip().startswith("7 căn · ")


SUB_JS = r"""
const I = require(require('path').join(process.argv[1], 'kho-i18n.js'));
const out = {};
for (const l of I.LANGS) { out[l] = { sub: I.t(l, 'sub', { n: 7 }), yday: I.t(l, 'sub.upd.yday'),
  hyday: I.t(l, 'hm.upd.yday'), today: I.t(l, 'sub.upd.today') }; }
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not NODE, reason="node not installed")
def test_l6_sub_strings_in_five_languages():
    out = json.loads(subprocess.run([NODE, "-e", SUB_JS, KHO], capture_output=True, text=True, encoding="utf-8",
                                    check=True).stdout)
    city = ("Da Nang", "Đà Nẵng", "다낭", "岘港", "Дананг")
    assert out["vi"]["sub"] == "7 căn" and out["vi"]["yday"] == "cập nhật hôm qua"
    assert out["vi"]["hyday"] == "Cập nhật hôm qua"
    for lang, s in out.items():
        assert "7" in s["sub"] and not any(c in s["sub"] for c in city), (lang, s["sub"])
        assert s["yday"] != "sub.upd.yday" and s["yday"] != s["today"] and s["hyday"] != "hm.upd.yday", (lang, s)
    assert len({s["yday"] for s in out.values()}) == 5, "each language has its own 'yesterday' text"
