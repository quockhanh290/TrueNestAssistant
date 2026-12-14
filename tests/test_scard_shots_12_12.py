"""SCARD 12/12: ảnh 390x844 (sáng + tối) của trang /s/ mở từ nút trong tin bot khách thuê (?b=<mã đặt lịch>): thẻ trạng
thái lịch xem hiện ngay, máy chưa từng đặt lịch (localStorage trống, như WebView Telegram trên máy khác).

server.py thật trên cổng tạm, DB tạm (fix2_harness), Chromium thật. Chỉ chạy khi đặt SCARD_SHOT_DIR:
python -m pytest tests/test_scard_shots_12_12.py -q --timeout=300
"""
import os
import pathlib
import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
if not os.environ.get("SCARD_SHOT_DIR"):
    pytest.skip("đặt SCARD_SHOT_DIR để chụp", allow_module_level=True)

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import BROKER, Web  # noqa: E402

from test_webnotify_12_12 import BOT, _web_book  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    from fix2_harness import world
    monkeypatch.setenv("RENTER_BOT_USERNAME", BOT)
    return world(monkeypatch, tmp_path, hour=8)


def _shots(base, path, stem):
    from playwright.sync_api import sync_playwright
    out = Path(os.environ["SCARD_SHOT_DIR"])
    out.mkdir(parents=True, exist_ok=True)
    seen = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for scheme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                          is_mobile=True, has_touch=True, color_scheme=scheme)
                page = ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)[:200]))
                page.goto(base + path, wait_until="domcontentloaded")
                page.wait_for_selector("[data-bk-card]:not([data-bk-card='loading'])", timeout=20000)
                page.wait_for_timeout(800)
                card = page.locator("[data-bk-card]").first
                box = card.bounding_box()
                seen[scheme] = {"state": card.get_attribute("data-bk-card"), "text": card.inner_text(),
                                "top": box and box["y"], "errs": errs}
                page.screenshot(path=str(out / f"{stem}-{scheme}.png"))
                ctx.close()
        finally:
            browser.close()
    return seen


def test_shots_pending_and_confirmed(h):
    b = _web_book()
    with Web() as w:
        base = "http://127.0.0.1:%d" % w.srv.server_address[1]
        path = f"/s/{b['token']}?lang=vi&b={b['code']}"
        pend = _shots(base, path, "scard-01-cho")
        h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
        conf = _shots(base, path, "scard-02-da-xac-nhan")
        none = _shots_no_card(base, f"/s/{b['token']}?lang=vi")
    print("SCARD", pend, conf, none)
    for got, state in ((pend, "pending"), (conf, "confirmed")):
        for scheme in ("light", "dark"):
            assert got[scheme]["state"] == state and not got[scheme]["errs"], got
            assert got[scheme]["top"] is not None and got[scheme]["top"] < 844, got   # thấy ở khung đầu, không cuộn
    assert none == 0


def _shots_no_card(base, path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_context(viewport={"width": 390, "height": 844}).new_page()
            page.goto(base + path, wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            return page.locator("[data-bk-card]").count()
        finally:
            browser.close()


def _shot_one(base, path, out, scheme):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                      is_mobile=True, has_touch=True, color_scheme=scheme)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)[:200]))
            page.goto(base + path, wait_until="domcontentloaded")
            page.wait_for_selector("[data-bk-card]:not([data-bk-card='loading'])", timeout=20000)
            page.wait_for_timeout(800)
            card = page.locator("[data-bk-card]").first
            box = card.bounding_box()
            got = {"state": card.get_attribute("data-bk-card"), "top": box and box["y"], "errs": errs,
                   "icon": page.locator(".bk-card__ic").count(),
                   "when": page.locator("[data-bk-when]").all_inner_texts()}
            page.screenshot(path=str(out))
            return got
        finally:
            browser.close()


def test_shots_look_options(h, monkeypatch):
    """SCARD2 12/12: the look options (share.BK_LOOK 1/2/3/4), «chờ» and «đã xác nhận», light + dark."""
    from webapp import share
    out = Path(os.environ["SCARD_SHOT_DIR"]) / "phuong-an"
    out.mkdir(parents=True, exist_ok=True)
    b = _web_book()
    seen = {}
    with Web() as w:
        base = "http://127.0.0.1:%d" % w.srv.server_address[1]
        path = f"/s/{b['token']}?lang={os.environ.get('SCARD_LANG', 'vi')}&b={b['code']}"
        for stem, state in (("cho", "pending"), ("xacnhan", "confirmed")):
            if state == "confirmed":
                h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
            for look in os.environ.get("SCARD_LOOKS", "1234"):   # PA4 = brand clay (Khanh 12/12)
                for mod in {share, sys.modules.get("share")} - {None}:   # server.py imports it as top-level `share`
                    monkeypatch.setattr(mod, "BK_LOOK", look)
                for scheme in ("light", "dark"):
                    name = os.environ.get("SCARD_STEM") or f"pa{look}"   # SCARD_STEM=pa4b: PA4 with the big time line
                    got = _shot_one(base, path, out / f"{name}-{stem}-{scheme}.png", scheme)
                    seen[(look, stem, scheme)] = got
                    assert got["state"] == state and got["icon"] == 1 and not got["errs"], got
                    assert got["top"] is not None and got["top"] < 844, got
    print("SCARD2", seen)
