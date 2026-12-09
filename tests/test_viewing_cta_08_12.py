"""B06 (Khanh 08/12): moi can dang «Cho xac nhan» trong buoi xem nhieu can co hai nut CTA to ngay duoi dong can do;
bam ap dung dung can; can da tra loi khong co nut; cuoi the co «Doi gio ca buoi»."""
import _layout  # noqa: F401
import json
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

from test_v3_gap import FAKE_TG

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790413


def _homes():
    return [{"id": i, "title": "Can %d" % i, "price": "%dtr" % (10 + i), "address_short": "Duong %d" % i} for i in (11, 12, 13, 14)]


DATA = {"viewings": [{"id": 7, "status": "scheduled", "state": "scheduled", "status_label": "Đã hẹn",
                      "scheduled_at": int(time.time()) + 86400, "client_name": "Mark Lee", "listing_ids": [11, 12, 13, 14],
                      "listing_titles": ["Can 11", "Can 12", "Can 13", "Can 14"], "homes": _homes(),
                      "listing_states": {"11": "ok", "12": "pending", "13": "pending", "14": "no"},
                      "contact_channel": "zalo", "contact_link": "https://zalo.me/0900000000"}],
        "awaiting_feedback": [], "pending_count": 0}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("vwcta") / "vwcta.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "vwcta", "VW CTA")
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


def _open(world, posts):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 1000}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                            body=FAKE_TG.replace('__SCHEME__', 'light')))
    ctx.route("**/api/viewings**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(DATA)))

    def answer(r):
        posts.append((r.request.url, r.request.post_data))
        r.fulfill(status=200, content_type="application/json", body="{}")
    ctx.route("**/api/viewing/**", answer)
    page = ctx.new_page()
    page.goto("%s/v3/viewings/7?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, BROKER), wait_until="load")
    page.wait_for_selector("[data-viewing-detail]", timeout=8000)
    page.wait_for_timeout(300)
    return ctx, page


JS_PAIRS = """els => els.map(e => ({lid: e.dataset.hcta, n: e.querySelectorAll('button[data-vw]').length,
  hs: [...e.querySelectorAll('button')].map(b => b.getBoundingClientRect().height),
  ws: [...e.querySelectorAll('button')].map(b => b.getBoundingClientRect().width),
  prev: (e.previousElementSibling.getAttribute('data-home') || '')}))"""


def test_cta_pairs_per_pending_listing(world):
    posts = []
    ctx, page = _open(world, posts)
    try:
        pairs = page.eval_on_selector_all("[data-hcta]", JS_PAIRS)
        assert [p["lid"] for p in pairs] == ["12", "13"], pairs
        for p in pairs:
            assert p["n"] == 2 and p["prev"] == p["lid"], p
            assert all(abs(h - 40) < 1 for h in p["hs"]) and all(abs(w - 40) < 1 for w in p["ws"]), p
        assert page.query_selector("[data-hcta='11']") is None
        assert page.locator("[data-home='11'] [data-hstate]").count() == 1
        assert page.get_attribute("[data-home='11'] [data-hstate]", "role") == "img"
        assert page.get_attribute("[data-home='12'] [data-hstate]", "aria-label") == "Chờ xác nhận"
        assert page.get_attribute("[data-home='14'] [data-hstate]", "aria-label") == "Không xem được"
        assert page.query_selector("[data-hcta='14']") is None
        # can «Khong xem duoc» mo ca dong (class mo, anh xam) nhung van la lien ket mo chi tiet
        assert "is-vwno" in page.get_attribute("[data-home='14']", "class") and page.get_attribute("[data-home='14']", "data-go")
        assert "is-vwno" not in page.get_attribute("[data-home='12']", "class")
        assert float(page.eval_on_selector("[data-home='14'] .v3-lr__t", "e => getComputedStyle(e).opacity")) < 0.6
        page.click("[data-hcta='13'] [data-vw='lok']")
        page.wait_for_timeout(300)
        assert posts and "/listing/13/answer" in posts[0][0] and json.loads(posts[0][1]) == {"ok": True}, posts
    finally:
        ctx.close()


def test_resched_whole_session_and_no_shared_pair(world):
    ctx, page = _open(world, [])
    try:
        labels = page.eval_on_selector_all("[data-head-actions] button", "els => els.map(e => e.textContent.trim())")
        assert any("Đổi giờ cả buổi" in t for t in labels), labels
        assert any(t.startswith("Nhắn") for t in labels), labels
        assert page.locator("[data-head-actions] [data-vw='lok'], [data-head-actions] [data-vw='lno']").count() == 0
        page.click("[data-head-actions] [data-vw='resched']")
        page.wait_for_selector("#rs-d", timeout=3000)
    finally:
        ctx.close()
