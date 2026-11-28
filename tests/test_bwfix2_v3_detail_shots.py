"""BWFIX2 H: ảnh 390x844 màn chi tiết căn v3 (căn thiếu mục bắt buộc, chưa rõ ngày trống; và căn đủ).

Khuôn như tests/test_v3fix_post.py: server.py thật (DB tạm, WEBAPP_DEV), Chromium thật, Telegram giả.
Ảnh ghi vào ui/bwfix2-2026-11-28/<BWFIX2_SHOT_SUB, mặc định "sau">/ (hoặc thư mục tuyệt đối BWFIX2_SHOT_DIR).
Chạy: python -m pytest tests/test_bwfix2_v3_detail_shots.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import os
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
BROKER = 790881
LACK = [{"field": "landlord_phone", "label": "SĐT chủ nhà"}, {"field": "furnishing", "label": "Nội thất"},
        {"field": "bathrooms", "label": "Phòng tắm"}, {"field": "area_m2", "label": "Diện tích"},
        {"field": "pet_policy", "label": "Thú cưng"}, {"field": "deposit_months", "label": "Cọc"}]
DRAFT = dict(n2.DETAIL, missing_required=LACK, available_from=None, landlord_phone="", bathrooms=None,
             availability={"state": "unknown", "label": "Chưa rõ ngày trống"}, deposit_months=None)
FULL = dict(n2.DETAIL, missing_required=[], available_from="2026-12-01", deposit_months=2,
            availability={"state": "dated", "label": "Từ 01/12"})


def _out_dir():
    if os.environ.get("BWFIX2_SHOT_DIR"):
        return Path(os.environ["BWFIX2_SHOT_DIR"])
    return ROOT / "ui" / "bwfix2-2026-11-28" / os.environ.get("BWFIX2_SHOT_SUB", "sau")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("bwfix2shots") / "bwfix2shots.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "bwfix2shots", "Kevin Do")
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


def _shot(world, listing, name):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    ctx.route("**/img-test/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    ctx.route(re.compile(r"\.(jpg|jpeg|png|webp)(\?|$)"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))

    def api(route):
        path = route.request.url.split("?", 1)[0]
        if route.request.method == "GET" and re.search(r"/api/listing/L1$", path):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(listing, ensure_ascii=False))
        if route.request.method == "GET" and re.search(r"/api/listing/L1/clients$", path):
            return route.fulfill(status=200, content_type="application/json", body='{"items":[],"count":0}')
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto("%s/v3/listings/L1?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_selector(".tn-facts", timeout=8000)
        page.wait_for_timeout(900)
        assert not errs, errs
        out = _out_dir(); out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / name))
        return page.evaluate("""() => ({
          buttons: [...document.querySelectorAll('.actionbar__btn')].filter(b => b.offsetParent).map(b => b.textContent.trim()),
          avail: (document.querySelector('[data-field="available_from"]') || {}).textContent || ''})""")
    finally:
        ctx.close()


def test_shot_draft_missing_fields(world):
    info = _shot(world, DRAFT, "h1-chi-tiet-can-thieu-thong-tin.png")
    assert info["buttons"], info


def test_shot_complete_listing(world):
    info = _shot(world, FULL, "h2-chi-tiet-can-du-thong-tin.png")
    assert info["buttons"], info
