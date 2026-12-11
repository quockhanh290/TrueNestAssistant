"""Bản tin thị trường 11/12: ảnh 390x844 màn /v3/market từ code thật, đặt cạnh mẫu ui/market-bulletin-2026-12-10/ (01-18).

Khuôn như tests/test_hubslim_shots.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả;
/api/market chạy THẬT trên market.db mẫu (tests/market_bulletin_fixture.py, data_day = hôm qua giờ VN).
Trạng thái lỗi mạng / 401 / đang tải / Miễn phí chặn bằng route. Ảnh ghi vào ui/market-bulletin-code-2026-12-11/
(hoặc MARKET_SHOT_DIR). Chạy: python -m pytest tests/test_market_shots.py -q --timeout=300
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import datetime as dt
import os
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_v3fix_post import FAKE_TG  # noqa: E402
import market_bulletin_fixture as F  # noqa: E402
from test_market_bulletin_weekly import weekly_week  # noqa: E402  (tuan mau 16-17 du chi so L0b)

ROOT = Path(__file__).resolve().parents[1]
PREMIUM, FREE = 790891, 790892


def _out_dir():
    return Path(os.environ["MARKET_SHOT_DIR"]) if os.environ.get("MARKET_SHOT_DIR") else ROOT / "ui" / "market-bulletin-code-2026-12-11"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    from db import vntime
    import server

    tmp = tmp_path_factory.mktemp("marketshots")
    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    old_env = os.environ.get("MARKET_DB_PATH")
    old_unl = getattr(config, "UNLIMITED_TELEGRAM_IDS", None)
    config.DB_PATH = str(tmp / "marketshots.db")
    config.UNLIMITED_TELEGRAM_IDS = set()
    market_path = str(tmp / "market" / "market.db")
    os.environ["MARKET_DB_PATH"] = market_path
    yesterday = (vntime.now().date() - dt.timedelta(days=1)).isoformat()
    F.build_market_db(market_path, data_day=yesterday, week=weekly_week())
    server.DEV_MODE = True
    db.init_db()
    for uid in (PREMIUM, FREE):
        db.get_or_create_broker(uid, "mk%d" % uid, "Kevin Do")
        db.update_broker(uid, name="Kevin Do", phone="0901234567", status="active")
        db.create_listing(uid, raw_text="2PN Võ Nguyên Giáp", status="submitted",
                          parsed={"price_vnd": 22_000_000, "bedrooms": 2, "district": "Sơn Trà"}, photo_file_ids=["p1"])
        db.create_listing(uid, raw_text="Studio Nguyễn Văn Thoại", status="submitted",
                          parsed={"price_vnd": 8_500_000, "bedrooms": 0, "district": "Ngũ Hành Sơn"}, photo_file_ids=["p2"])
        db.create_listing(uid, raw_text="Sông Hàn Residence 1PN", status="submitted",
                          parsed={"price_vnd": 10_000_000, "bedrooms": 1, "district": "Hải Châu"}, photo_file_ids=["p3"])
    db.set_tier(PREMIUM, "premium")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev
    if old_unl is not None:
        config.UNLIMITED_TELEGRAM_IDS = old_unl
    if old_env is None:
        os.environ.pop("MARKET_DB_PATH", None)
    else:
        os.environ["MARKET_DB_PATH"] = old_env


def _shot(world, path, name, scheme="light", broker=PREMIUM, mode="data", full=False, click=None):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                              body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))

    def api(route):
        url = route.request.url.split("?", 1)[0]
        if route.request.method == "GET" and "/api/market" in url and mode != "data":
            if mode == "401":
                return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            if mode == "network":
                return route.abort()
            if mode == "slow":
                return None
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, broker),
                  wait_until="domcontentloaded")
        page.wait_for_selector(".mk3-page, .mk3-state, .tn-page", timeout=30000)
        page.wait_for_timeout(18000 if mode == "network" else 1500)
        if click:
            page.click(click)
            page.wait_for_timeout(800)
        out = _out_dir(); out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / name), full_page=full)
        info = page.evaluate("""() => ({text: (document.querySelector('.tn-page, .mk3-page') || document.body).innerText,
            scrollH: document.documentElement.scrollHeight, acts: document.querySelectorAll('.mk3-act').length})""")
        info["errs"] = errs
        return info
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ("light", "dark"))
def test_shot_three_tabs(world, scheme):
    s = "sang" if scheme == "light" else "toi"
    a = _shot(world, "/market", "01-nen-lam-%s.png" % s, scheme)
    _shot(world, "/market", "01b-nen-lam-cuon-%s.png" % s, scheme, full=True)
    b = _shot(world, "/market/thitruong", "02-thi-truong-%s.png" % s, scheme)
    _shot(world, "/market/thitruong", "02b-thi-truong-cuon-%s.png" % s, scheme, full=True)
    c = _shot(world, "/market/solieu", "03-so-lieu-%s.png" % s, scheme)
    _shot(world, "/market/solieu", "03b-so-lieu-cuon-%s.png" % s, scheme, full=True)
    for i in (a, b, c):
        assert not i["errs"], i["errs"]
    assert "Facebook" not in a["text"] + b["text"] + c["text"]


def test_shot_free_and_states(world):
    f = _shot(world, "/market", "04-mien-phi-sang.png", broker=FREE)
    assert not f["errs"], f["errs"]
    _shot(world, "/market", "05-dang-tai-sang.png", mode="slow")
    e = _shot(world, "/market", "06-loi-mang-sang.png", mode="network")
    assert "Thử lại" in e["text"], e["text"][:300]
    _shot(world, "/market", "07-het-phien-sang.png", mode="401")
