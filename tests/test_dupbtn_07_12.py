"""DUPBTN 07/12 (Khanh chup iPhone): Lich xem rong hien hai nut cung mot viec (+ Dat lich dau trang va + Dat lich xem trong khoi rong).
Luat: rong -> chi khoi rong giu nut; co lich -> nut dau trang giu nhu cu. Ap them cho Danh sach can (nut + tren dau) va Mau tin nhan.
Chay dom that bang Playwright o 390x844, chup anh sang + toi vao shots/ neu dat DUPBTN_SHOTS."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import json
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_gap import FAKE_TG

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790707
SHOTS = os.environ.get("DUPBTN_SHOTS")

ONE = {"viewings": [{"id": 1, "status": "scheduled", "state": "scheduled", "status_label": "Đã hẹn",
                     "scheduled_at": int(time.time()) + 86400, "client_name": "Ivan Petrov", "listing_ids": [5],
                     "listing_titles": ["3PN Mỹ Khê"],
                     "homes": [{"id": 5, "title": "3PN · Mỹ Khê Horizon", "price": "15tr", "address_short": "Võ Nguyên Giáp, An Hải"}]}],
       "awaiting_feedback": [], "pending_count": 0}
NONE = {"viewings": [], "awaiting_feedback": [], "pending_count": 0}

JS = """() => { const vis = e => !!e && !e.hidden && !e.closest('[hidden]') && e.getClientRects().length > 0;
  const links = [...document.querySelectorAll('a[data-go="/viewings/new"]')].filter(vis);
  return {n: links.length, texts: links.map(a => a.textContent.trim()), inHead: links.filter(a => a.closest('[data-vwhead]')).length}; }"""
JS_ADD = """() => { const a = document.querySelector('[data-addrow]'); return !!a && !a.hidden && a.getClientRects().length > 0; }"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("dupbtn") / "dupbtn.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "dupbtn", "DUP BTN")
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


def _open(world, path, routes, wait_sel, scheme="light"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                            body=FAKE_TG.replace('__SCHEME__', scheme)))
    for pat, body in routes.items():
        ctx.route(pat, lambda r, *a, b=body: r.fulfill(status=200, content_type="application/json", body=json.dumps(b)))
    page = ctx.new_page()
    page.goto("%s%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, BROKER), wait_until="load")
    page.wait_for_selector(wait_sel, timeout=8000)
    page.wait_for_timeout(300)
    return ctx, page


def _shot(page, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / name))


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_viewings_empty_has_exactly_one_add_button(world, scheme):
    ctx, page = _open(world, "/v3/viewings", {"**/api/viewings**": NONE}, "text=Chưa có lịch xem nào", scheme)
    r = page.evaluate(JS)
    _shot(page, "viewings-empty-%s.png" % scheme)
    ctx.close()
    assert r["n"] == 1 and r["inHead"] == 0 and r["texts"] == ["Đặt lịch xem"], r


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_viewings_with_schedule_keeps_header_button(world, scheme):
    ctx, page = _open(world, "/v3/viewings", {"**/api/viewings**": ONE}, "[data-list] [data-viewing]", scheme)
    r = page.evaluate(JS)
    _shot(page, "viewings-with-%s.png" % scheme)
    ctx.close()
    assert r["n"] == 1 and r["inHead"] == 1 and r["texts"] == ["Đặt lịch xem"], r


def test_viewings_error_hides_header_button(world):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace('__SCHEME__', 'light')))
    ctx.route("**/api/viewings**", lambda r: r.fulfill(status=500, content_type="application/json", body="{}"))
    page = ctx.new_page()
    page.goto("%s/v3/viewings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="load")
    page.wait_for_timeout(1500)
    r = page.evaluate(JS)
    ctx.close()
    assert r["n"] == 0, r


def test_listings_empty_hides_header_plus_keeps_empty_button(world):
    """Kho trong, khong bo loc: chi khoi rong co nut Them can; nut + tron o dau trang an."""
    ctx, page = _open(world, "/v3/listings", {}, "text=Chưa có căn nào")
    plus_visible = page.evaluate(JS_ADD)
    empty_btn = page.locator("a[data-go='/listings/new']:visible").count()
    ctx.close()
    assert plus_visible is False and empty_btn == 1, (plus_visible, empty_btn)
