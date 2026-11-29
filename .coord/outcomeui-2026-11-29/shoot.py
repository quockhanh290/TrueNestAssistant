"""OUTCOMEUI: chup man that /v3/viewings/:id/outcome 390x844, sang + toi, 4 trang thai + luong luu / khach khong den / loi vao Lich xem.
Can mot may chu thu da gieo du lieu: shoot_server.py (chep vao tests/, SHOOT_DIR=.../run; ghi run/info.json). Chay: python shoot.py"""
import json
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
INFO = json.load(open(os.path.join(HERE, "run", "info.json"), encoding="utf-8"))
BASE = "http://127.0.0.1:%d/v3" % INFO["port"]
Q = "?demo=1&broker_id=%d" % INFO["owner"]
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)


def url(path, extra=""):
    return BASE + path + Q + extra


def settle(pg, ms=500):
    pg.evaluate("document.fonts.ready")
    pg.wait_for_timeout(ms)


def shot(pg, name, vn):
    path = os.path.join(OUT, "%s-%s.png" % (name, vn))
    pg.screenshot(path=path)
    print(path)


def pick(pg, home_index, code):
    pg.locator('.v3-oc__home').nth(home_index).locator('[data-pick="%s"]' % code).click()
    pg.wait_for_timeout(150)


with sync_playwright() as p:
    b = p.chromium.launch()
    for vn, scheme in (("sang", "light"), ("toi", "dark")):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, color_scheme=scheme)
        pg = ctx.new_page()
        pg.on("dialog", lambda d: d.accept())
        key = "_" + scheme
        # 01 chinh: 2 can da chon, 1 chua
        pg.goto(url("/viewings/%s/outcome" % INFO["fresh" + key])); pg.wait_for_selector(".v3-oc__home"); settle(pg)
        shot(pg, "02-moi-vao-chua-chon", vn)
        pick(pg, 0, "closed"); pick(pg, 1, "considering"); settle(pg, 200)
        shot(pg, "01-chinh", vn)
        # 04 da luu
        pg.goto(url("/viewings/%s/outcome" % INFO["saved" + key])); pg.wait_for_selector(".v3-oc__home"); settle(pg)
        pick(pg, 0, "closed"); pick(pg, 1, "considering"); pick(pg, 2, "dropped")
        pg.locator(".actionbar__btn--main").click(); pg.wait_for_selector(".v3-h1:has-text('Đã lưu kết quả')"); settle(pg)
        shot(pg, "04-da-luu", vn)
        # 05 sau khach khong den
        pg.goto(url("/viewings/%s/outcome" % INFO["noshow" + key])); pg.wait_for_selector(".v3-oc__home"); settle(pg)
        pg.locator(".actionbar__btn--secondary").click(); pg.wait_for_selector(".v3-h1:has-text('Đã ghi khách không đến')"); settle(pg)
        shot(pg, "05-sau-khach-khong-den", vn)
        # 06 dang tai: tre API 4 s
        def slow(route):
            pg.wait_for_timeout(4000); route.continue_()
        pg.route("**/api/viewing/*/outcome*", slow)
        pg.goto(url("/viewings/%s/outcome" % INFO["nosave" + key]), wait_until="commit"); pg.wait_for_selector("[role=status]"); settle(pg, 300)
        shot(pg, "06-dang-tai", vn)
        pg.wait_for_selector(".v3-oc__home", timeout=15000)
        pg.unroute("**/api/viewing/*/outcome*")
        # 07 rong (da co ket qua)
        pg.goto(url("/viewings/%s/outcome" % INFO["done"])); pg.wait_for_selector(".msg"); settle(pg)
        shot(pg, "07-rong-da-co-ket-qua", vn)
        # 08 loi mang
        pg.route("**/api/viewing/*/outcome*", lambda r: r.abort())
        pg.goto(url("/viewings/%s/outcome" % INFO["nosave" + key])); pg.wait_for_selector("[data-retry]", timeout=20000); settle(pg)
        shot(pg, "08-loi-mang", vn)
        pg.unroute("**/api/viewing/*/outcome*")
        # 09 het phien 401
        pg.route("**/api/viewing/*/outcome*", lambda r: r.fulfill(status=401, content_type="application/json", body=json.dumps({"error": "unauthorized"})))
        pg.goto(url("/viewings/%s/outcome" % INFO["nosave" + key])); pg.wait_for_selector(".msg", timeout=20000); settle(pg)
        shot(pg, "09-het-phien", vn)
        pg.unroute("**/api/viewing/*/outcome*")
        # 10 loi vao Lich xem: tab Da xem
        pg.goto(url("/viewings", "&tab=past")); pg.wait_for_selector("[data-viewing]"); settle(pg)
        shot(pg, "10-loi-vao-lich-xem", vn)
        # 11 nhan "Chua ghi ket qua" -> mo thang man
        pg.locator("[data-viewing]").first.click(); pg.wait_for_selector(".v3-oc__home, .msg"); settle(pg, 300)
        print("after tap:", pg.url)
        ctx.close()
    b.close()
