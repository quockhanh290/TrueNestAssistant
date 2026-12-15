"""06/12: a banned broker (403 account_blocked on every call but /api/profile) sees ONE own screen, not the generic error.

Real server.py static files (temp DB), real Chromium 390x844, fake Telegram, API mocked. Run with WEBAPP_MIN=0.
Photo: review-06-12/probe/banned-screen-390.png (only when BANNED_SHOT_DIR is set; otherwise a temp dir, so a plain run does not rewrite the tracked photo).
"""
import _layout  # noqa: F401
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790882
BLOCKED = {"error": "account_blocked", "error_vi": "Tài khoản đang bị khoá hoặc tạm khoá, chưa thao tác này được."}
SENTENCE = ("Tài khoản của {x} đang bị tạm khoá. Nếu {x} cho rằng đây là nhầm lẫn, bấm Gửi yêu cầu hỗ trợ để TrueNest xem lại. Gửi yêu cầu hỗ trợ")  # HOTRO S15 + nút


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    os.environ["WEBAPP_MIN"] = "0"
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("bannedshot") / "b.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "bannedshot", "Kevin Do")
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


def _open(world, url, profile, blocked=True, lang=None):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=1)
    if lang:
        ctx.add_init_script("try { localStorage.setItem('tn3.lang', '%s'); } catch (e) {}" % lang)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))

    def api(route):
        path = route.request.url.split("?", 1)[0]
        if path.endswith("/api/profile"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(profile, ensure_ascii=False))
        if blocked:
            return route.fulfill(status=403, content_type="application/json", body=json.dumps(BLOCKED, ensure_ascii=False))
        return route.fulfill(status=200, content_type="application/json", body="{}")

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0"
              % (world.base, url, "&" if "?" in url else "?", BROKER), wait_until="domcontentloaded")
    return ctx, page, errs


def _text(page):
    page.wait_for_selector("[data-accountblocked] .v3-cg__card", timeout=10000)
    return re.sub(r"\s+", " ", page.inner_text("[data-accountblocked]")).strip()


def test_blocked_hub_shows_the_screen_with_ban_and_shot(world):
    """Hub call answers 403 account_blocked -> router moves to /accountblocked; no pronoun chosen -> 'bạn'."""
    ctx, page, errs = _open(world, "/v3/", {"name": "Kevin", "address": ""})
    try:
        text = _text(page)
        assert text == SENTENCE.format(x="bạn"), text
        assert "/accountblocked" in page.url
        assert not page.query_selector("[data-retry]")           # not the generic error card
        assert not page.query_selector(".actionbar__btn")          # no self-drawn bottom button
        assert not errs, errs
        out = Path(os.environ.get("BANNED_SHOT_DIR") or tempfile.mkdtemp(prefix="banned-shot-"))
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / "banned-screen-390.png"))
    finally:
        ctx.close()


def test_chosen_address_is_used(world):
    ctx, page, errs = _open(world, "/v3/accountblocked", {"name": "Kevin", "address": "anh"})
    try:
        text = _text(page)
        assert "Tài khoản của anh đang bị tạm khoá." in text and "Nếu anh cho rằng" in text, text  # HOTRO S15
    finally:
        ctx.close()


def test_unblocked_account_leaves_the_screen(world):
    ctx, page, errs = _open(world, "/v3/accountblocked", {"name": "Kevin", "address": ""}, blocked=False)
    try:
        page.wait_for_function("() => !location.pathname.endsWith('/accountblocked')", timeout=10000)
    finally:
        ctx.close()


def test_english_mode_shows_the_english_sentence(world):
    """CHO KHANH DUYET SANG: tn3.lang=en -> English (no pronoun); the vi test above keeps the approved sentence."""
    ctx, page, errs = _open(world, "/v3/accountblocked", {"name": "Kevin", "address": "anh"}, lang="en")
    try:
        text = _text(page)
        assert text == ("Your account is temporarily locked. If you think this is a mistake, tap Send a support request so "
                        "TrueNest can review it. Send a support request"), text   # HOTRO S15 en, Khanh duyệt 07/12
        assert not errs, errs
    finally:
        ctx.close()
