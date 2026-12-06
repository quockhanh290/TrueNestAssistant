"""OPSLOG 06/12: bottom sheet «Bộ lọc» của /v3/admin/ops trong Chromium thật (bộ chạy node không dựng được UI.sheet).

Khuôn như tests/test_bwfix2_v3_detail_shots.py: server.py thật (DB tạm, DEV_MODE), Telegram giả, /api/admin/ops* trả dữ liệu giả
và ghi lại query từng lần gọi.
"""
import _layout  # noqa: F401
import json
import re
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ADMIN = 790881
NOW = time.time()
E1 = {"id": "a12", "at": NOW - 120, "level": "crit", "source": "web", "kind": "web_5xx", "title": "Web trả 14 lỗi 5xx trong 10 phút",
      "broker_id": None, "broker_name": None, "state": "open"}
E2 = {"id": "a13", "at": NOW - 3600, "level": "warn", "source": "bot", "kind": "broker_blocked_bot",
      "title": "Môi giới Trần Quang Vinh đã chặn bot", "broker_id": 9101, "broker_name": "Trần Quang Vinh", "state": "open"}
S1 = {"id": "e1", "event_id": "a12", "at": NOW - 100, "level": "crit", "source": "web", "title": "Web trả 14 lỗi 5xx",
      "text": "💥 Web trả 14 lỗi 5xx", "topic": "can_xu_ly", "delivered": "fail", "send_error": "TelegramError", "broker_id": None}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config, group_gate
    import db
    import server
    import api_admin

    old = (config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID, group_gate.enabled)
    config.DB_PATH = str(tmp_path_factory.mktemp("opslogb") / "opslogb.db")
    server.DEV_MODE = True
    config.ADMIN_TELEGRAM_ID = ADMIN
    group_gate.enabled = lambda: False
    db.init_db()
    db.get_or_create_broker(ADMIN, "opslogb", "Khanh")
    settings = api_admin.get_settings_api(ADMIN, True)[0]
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser, settings=settings)
    browser.close()
    pw.stop()
    srv.shutdown()
    config.DB_PATH, server.DEV_MODE, config.ADMIN_TELEGRAM_ID, group_gate.enabled = old


def open_ops(world, empty=False):
    queries = []
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))

    def api(route):
        url = route.request.url
        p = url.split("?", 1)[0]
        if p.endswith("/api/admin/settings"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(world.settings, ensure_ascii=False))
        if p.endswith("/api/admin/ops"):
            q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
            queries.append(q)
            items = [] if empty else ([S1] if q.get("tab") == "sent" else [E1, E2])
            body = {"tab": q.get("tab", "open"), "filters": {}, "open_count": 0 if empty else 2, "total": len(items),
                    "more": False, "items": items, "now": NOW}
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("%s/v3/admin/ops?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, ADMIN), wait_until="domcontentloaded")
    page.wait_for_selector("[data-filter]")
    return ctx, page, queries, errs


def click_text(page, text):
    page.get_by_text(text, exact=True).last.click()
    page.wait_for_timeout(250)


def body_text(page):
    return page.locator("body").inner_text()


def test_filter_sheet_applies_and_summary_chip_removes(world):
    ctx, page, qs, errs = open_ops(world)
    page.click("[data-filter]")
    page.wait_for_timeout(300)
    assert "Kết quả" not in body_text(page) and "Mức độ" in body_text(page), "nhóm Kết quả chỉ ở tab Tin đã gửi"
    for t in ("Cảnh báo", "Hôm nay", "Áp dụng"):
        click_text(page, t)
    t = body_text(page)
    assert "Lọc · 2" in t and "Mức độ: Cảnh báo" in t and "Thời gian: Hôm nay" in t, t[:500]
    assert qs[-1].get("level") == "warn" and qs[-1].get("since") == "today" and "result" not in qs[-1]
    page.click('[data-x="level"]')
    page.wait_for_timeout(300)
    assert "level" not in qs[-1] and qs[-1].get("since") == "today" and "Lọc · 1" in body_text(page)
    assert not errs, errs
    ctx.close()


def test_sheet_result_group_on_sent_tab(world):
    ctx, page, qs, errs = open_ops(world)
    page.click('[data-tab="sent"]')
    page.wait_for_timeout(300)
    page.click("[data-filter]")
    page.wait_for_timeout(300)
    assert "Kết quả" in body_text(page)
    click_text(page, "Gửi lỗi")
    click_text(page, "Áp dụng")
    assert qs[-1].get("tab") == "sent" and qs[-1].get("result") == "fail"
    assert "Kết quả: Gửi lỗi" in body_text(page)
    assert not errs, errs
    ctx.close()


def test_filtered_empty(world):
    ctx, page, qs, errs = open_ops(world, empty=True)
    assert "Chưa có sự kiện nào" in body_text(page)
    page.click("[data-filter]")
    page.wait_for_timeout(300)
    click_text(page, "Cảnh báo")
    click_text(page, "Áp dụng")
    assert "Không có sự kiện khớp bộ lọc" in body_text(page)
    assert not errs, errs
    ctx.close()
