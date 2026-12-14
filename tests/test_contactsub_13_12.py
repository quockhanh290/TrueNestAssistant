"""CONTACTSUB 13/12: o «Bam lien he» tren Dashboard cong du 4 kenh (db/funnel.py CHANNELS), dong phu phai in moi kenh > 0
theo thu tu goi · Zalo · WhatsApp · Telegram, tong cac so tren dong phu = so cua o; kenh = 0 thi khong hien.
Chromium that, may chu that + DB tam; chan /api/today de dat so kenh cu the (loi that: 8 luot ma dong phu chi cong ra 6)."""
import _layout  # noqa: F401
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BROKER = 790932


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old = (config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID)
    config.DB_PATH = str(tmp_path_factory.mktemp("contactsub") / "contactsub.db")
    server.DEV_MODE = True
    config.ADMIN_TELEGRAM_ID = BROKER
    db.init_db()
    db.get_or_create_broker(BROKER, "cs", "CS")
    db.update_broker(BROKER, name="Moi gioi CS", phone="0901234567", status="active")
    db.create_listing(BROKER, raw_text="CS 1", status="submitted",
                      parsed={"building_name": "Can CONTACTSUB", "price_vnd": 12_000_000, "district": "Sơn Trà"})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close()
    config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID = old


def tile_text(world, by_channel, lang=None):
    """Mo Dashboard voi so kenh da cho; tra (so o, dong phu) cua o «Bam lien he»."""
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())

    def api(route):
        d = route.fetch().json()
        d.pop("dashboard_locked", None)
        d["counts"] = dict(d.get("counts") or {}, listings=1)
        total = sum(by_channel.values())
        row = {"opens": max(total, 1) * 3, "contact_taps": total, "by_channel": by_channel, "bookings": 0, "hot_listings": [], "clients": []}
        d["funnel"] = {k: row for k in ("today", "7d", "30d")}
        d["funnel_prev"] = {k: dict(row, opens=0, contact_taps=0, by_channel={}) for k in ("today", "7d", "30d")}
        route.fulfill(status=200, content_type="application/json", body=__import__("json").dumps(d))

    ctx.route(re.compile(r"/api/today"), api)
    if lang:
        ctx.add_init_script("try{localStorage.setItem('tn3.lang','%s')}catch(e){}" % lang)
    page = ctx.new_page()
    try:
        page.goto("%s/v3/dashboard?demo=1&broker_id=%d" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-h7-funnel]", timeout=15000)
        page.wait_for_timeout(300)
        return page.evaluate("""() => { const t = [...document.querySelectorAll('[data-h7-funnel] .v3-tile')][1];
            return [t.querySelector('.v3-tile__n').textContent.trim(), t.querySelector('.v3-tile__s').textContent.trim()]; }""")
    finally:
        ctx.close()


def sub_sum(sub):
    return sum(int(x) for x in re.findall(r"\d+", sub))


@pytest.mark.timeout(120)
@pytest.mark.parametrize("ch", [
    {"phone": 3, "zalo": 3, "whatsapp": 1, "telegram": 1},     # ca that: 8 luot, dong phu cu chi cong ra 6
    {"phone": 2, "zalo": 0, "whatsapp": 0, "telegram": 0},
    {"phone": 0, "zalo": 0, "whatsapp": 5, "telegram": 2},
    {"phone": 1, "zalo": 2, "whatsapp": 3, "telegram": 4},
])
def test_sub_line_sums_to_tile_and_hides_zero_channels(world, ch):
    n, sub = tile_text(world, ch)
    assert int(n) == sum(ch.values()), (n, sub)
    assert sub_sum(sub) == int(n), (n, sub)                        # tong dong phu = so cua o
    parts = [p.strip() for p in sub.split("·")]
    names = [("phone", "gọi"), ("zalo", "Zalo"), ("whatsapp", "WhatsApp"), ("telegram", "Telegram")]
    expect = ["%d %s" % (ch[k], label) for k, label in names if ch[k] > 0]
    assert parts == expect, (sub, expect)                          # dung thu tu, kenh = 0 khong hien; so + ten kenh noi bang khoang trang khong ngat (NOWRAP 14/12)
    for k, label in names:
        if ch[k] == 0:
            assert label not in sub, sub


@pytest.mark.timeout(120)
def test_sub_line_english(world):
    n, sub = tile_text(world, {"phone": 2, "zalo": 0, "whatsapp": 1, "telegram": 0}, lang="en")
    assert sub == "2 call · 1 WhatsApp", sub
    assert sub_sum(sub) == int(n)


def test_every_channel_of_funnel_has_a_sub_line_label():
    """Kenh moi them vao db/funnel.CHANNELS ma quen them vao dong phu thi test do."""
    funnel = (ROOT / "db" / "funnel.py").read_text(encoding="utf8")
    chans = re.search(r"CHANNELS = \(([^)]*)\)", funnel).group(1)
    names = re.findall(r'"(\w+)"', chans)
    hub = (ROOT / "webapp" / "static" / "v3" / "pages-hub.js").read_text(encoding="utf8")
    block = re.search(r"tapsSub: \{(.*?)\},", hub).group(1)
    assert set(re.findall(r"(\w+):", block)) == set(names), (names, block)
    text = (ROOT / "webapp" / "broker_text.py").read_text(encoding="utf8")
    for k in re.findall(r"(\w+): '(\{n\} [^']+)'", block):
        assert '"%s":' % k[1] in text, k                              # moi nhan co ban EN


@pytest.mark.timeout(120)
def test_dashboard_shot_390(world):
    """Anh 390px cua o «Bam lien he» voi 4 kenh (CONTACTSUB_SHOT_DIR); dong phu khong tran o."""
    import os
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    ctx.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda r: r.abort())

    def api(route):
        d = route.fetch().json()
        d.pop("dashboard_locked", None)
        d["counts"] = dict(d.get("counts") or {}, listings=1)
        ch = {"phone": 3, "zalo": 3, "whatsapp": 1, "telegram": 1}
        row = {"opens": 40, "contact_taps": 8, "by_channel": ch, "bookings": 2, "hot_listings": [], "clients": []}
        d["funnel"] = {k: row for k in ("today", "7d", "30d")}
        d["funnel_prev"] = {k: dict(row, opens=30, contact_taps=5, by_channel={}) for k in ("today", "7d", "30d")}
        route.fulfill(status=200, content_type="application/json", body=__import__("json").dumps(d))

    ctx.route(re.compile(r"/api/today"), api)
    page = ctx.new_page()
    try:
        page.goto("%s/v3/dashboard?demo=1&broker_id=%d" % (world.base, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector("[data-h7-funnel]", timeout=15000)
        page.wait_for_timeout(500)
        over = page.evaluate("""() => { const s = [...document.querySelectorAll('[data-h7-funnel] .v3-tile')][1].querySelector('.v3-tile__s'); return [s.scrollWidth, s.clientWidth, s.getBoundingClientRect().height]; }""")
        assert over[0] <= over[1] + 1, over                           # khong tran ngang
        d = os.environ.get("CONTACTSUB_SHOT_DIR")
        if d:
            Path(d).mkdir(parents=True, exist_ok=True)
            page.locator("[data-h7-funnel]").scroll_into_view_if_needed()
            page.screenshot(path=str(Path(d) / "dashboard-bam-lien-he-4-kenh.png"))
    finally:
        ctx.close()
