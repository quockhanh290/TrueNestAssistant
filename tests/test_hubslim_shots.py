"""HUBSLIM 10/12: anh 390x844 trang chinh v3 (0/1/3/6 viec, toi + sang) va man /today (4 trang thai).

Khuon nhu tests/test_bwfix2_v3_detail_shots.py: server.py that (DB tam, WEBAPP_DEV), Chromium that, Telegram gia;
/api/today bi chan va tra du lieu viet tay (dung hinh du lieu cua api.get_today).
Anh ghi vao ui/hubslim-code-2026-12-10/ (hoac thu muc tuyet doi HUBSLIM_SHOT_DIR). Chay: python -m pytest tests/test_hubslim_shots.py -q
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

from test_v3fix_post import FAKE_TG  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BROKER = 790882

K = {
    "canxem": {"kind": "canxem", "label": "3 tin chờ bạn xem", "sub": "Bot đang giữ, bạn chọn cách xử lý", "target": "/canxem", "count": 3},
    "pending": {"kind": "pending_viewings", "label": "1 yêu cầu chờ chốt", "sub": "Khách đã gửi giờ xem, chờ bạn xác nhận", "target": "/viewings?tab=pending", "count": 1},
    "viewing": {"kind": "viewing", "label": "Emma Wilson", "sub": "10:00 · 2PN Sea Breeze Tower", "sub_base": "10:00 · 2PN Sea Breeze Tower", "state": "upcoming",
                "time": "10:00", "listing_title": "2PN Sea Breeze Tower", "target": "/clients/c9"},
    "stale": {"kind": "stale", "label": "Tin cần làm mới", "sub": "4 căn quá 14 ngày", "args": {"n": 4, "days": 14}, "count": 4, "target": "/listings"},
    "missing": {"kind": "missing_info", "label": "10 căn thiếu thông tin", "sub": "", "args": {"n": 10}, "count": 10, "target": "/listings?filter=missing"},
    "xbroker": {"kind": "xbroker", "label": "2 yêu cầu đang tìm căn", "sub": "Phù hợp với căn trong danh mục cho thuê", "target": "/xbroker", "count": 2},
}
CLIENTS = [
    {"id": "c1", "name": "Sarah Nguyen", "summary": "2PN · 12–15tr · Mỹ Khê", "days_since_update": 0, "match_count": 1, "needs_callback": False},
    {"id": "c2", "name": "Daniel Park", "summary": "Studio · 8–10tr · An Thượng", "days_since_update": 2, "match_count": 0, "needs_callback": False},
    {"id": "c3", "name": "Linh Trần", "summary": "3PN · ~25tr · Sơn Trà", "days_since_update": 4, "match_count": 0, "needs_callback": True},
]
CASES = {
    "0": [],
    "1": ["missing"],
    "3": ["pending", "viewing", "missing"],
    "6": ["canxem", "pending", "viewing", "stale", "missing", "xbroker"],
}


def today_json(keys, rows=None):
    kinds = [K[k] for k in keys]
    return {"registered": True, "first_name": "Kevin", "date": "2026-12-10", "viewings": [], "followups": [], "open_clients": CLIENTS,
            "open_clients_total": 8, "today_items": kinds[:3], "today_kinds": kinds, "today_all": rows if rows is not None else kinds,
            "today_total": len(kinds), "stale_listings": {"count": 4, "window_days": 14}, "status_counts": {}, "listed_count": 17,
            "counts": {"listings": 17, "clients": 8, "viewings_pending": 1}, "pilot": {"on": True, "done": 9, "total": 15}, "fee_due": None,
            "registered_at": None}


def _out_dir():
    return Path(os.environ["HUBSLIM_SHOT_DIR"]) if os.environ.get("HUBSLIM_SHOT_DIR") else ROOT / "ui" / "hubslim-code-2026-12-10"


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("hubslimshots") / "hubslimshots.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "hubslim", "Kevin Do")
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


def _shot(world, path, name, today, scheme="dark", ready=".hs-band", mode="data", lang="vi"):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                              body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))

    def api(route):
        url = route.request.url.split("?", 1)[0]
        if route.request.method == "GET" and url.endswith("/api/today"):
            if mode == "401":
                return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            if mode == "network":
                return route.abort()
            if mode == "slow":
                return  # never answers: loading skeleton stays
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(today, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    if lang != "vi":
        ctx.add_init_script("try{localStorage.setItem('tn3.lang','%s')}catch(e){}" % lang)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, BROKER), wait_until="domcontentloaded")
        page.wait_for_selector(ready, timeout=30000 if mode == "network" else 9000)
        page.wait_for_timeout(18000 if mode == "network" else 900)   # api2.js tries a failed GET for ~15 s before the error state
        out = _out_dir(); out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / name))
        info = page.evaluate("""() => { const q = s => document.querySelector(s), r = e => e ? e.getBoundingClientRect() : null;
          const band = r(q('.hs-band')), hdr = r(q('.tn-page-header'));
          return {band_h: band && Math.round(band.height), header_h: hdr && Math.round(hdr.height), tiles: document.querySelectorAll('.hs-st').length,
            all: !!q('.hs-all'), quiet: !!q('.hs-quiet'), clients: document.querySelectorAll('.hs-lr').length, scrollH: document.documentElement.scrollHeight,
            rows: document.querySelectorAll('.tn-row--nav').length, text: (q('.tn-page') || {}).innerText || ''}; }""")
        info["errs"] = errs
        return info
    finally:
        ctx.close()


@pytest.mark.parametrize("scheme", ("dark", "light"))
@pytest.mark.parametrize("case", sorted(CASES))
def test_shot_hub(world, case, scheme):
    info = _shot(world, "/", "hub-%s-viec-%s.png" % (case, "toi" if scheme == "dark" else "sang"), today_json(CASES[case]), scheme)
    assert not info["errs"], info["errs"]
    assert info["clients"] == 2
    n = len(CASES[case])
    assert info["tiles"] == min(n, 3) and info["quiet"] == (n == 0) and info["all"] == (n > 3), info


def test_shot_today_screen(world):
    keys = CASES["6"]
    info = _shot(world, "/today", "today-6-viec-toi.png", today_json(keys), "dark", ready=".hs-tvh")
    assert not info["errs"], info["errs"]
    assert info["rows"] == 6, info
    _shot(world, "/today", "today-6-viec-sang.png", today_json(keys), "light", ready=".hs-tvh")


def test_shot_today_states(world):
    empty = _shot(world, "/today", "today-rong-toi.png", today_json([]), "dark", ready=".v3-empty")
    assert "Hôm nay không có việc gấp" in empty["text"], empty
    err = _shot(world, "/today", "today-loi-mang-toi.png", today_json([]), "dark", ready=".tn-page", mode="network")
    assert not err["errs"] and "Thử lại" in err["text"], err
    exp = _shot(world, "/today", "today-het-phien-toi.png", today_json([]), "dark", ready=".msg", mode="401")
    assert "hết hạn" in exp["text"], exp
    load = _shot(world, "/today", "today-dang-tai-toi.png", today_json([]), "dark", ready=".tn-page", mode="slow")
    assert load["rows"] == 0, load


def test_shot_english(world):
    """Khanh duyet cau en 10/12: 4 anh en (hub 6 viec toi, hub 0 viec, today toi, today rong)."""
    a = _shot(world, "/", "en-hub-6-viec-toi.png", today_json(CASES["6"]), "dark", lang="en")
    assert "See all 6 tasks" in a["text"] and "Listings on hold" in a["text"] and "Chào" not in a["text"], a["text"][:400]
    b = _shot(world, "/", "en-hub-0-viec-toi.png", today_json([]), "dark", lang="en")
    assert "Nothing urgent today" in b["text"], b["text"][:300]
    c = _shot(world, "/today", "en-today-toi.png", today_json(CASES["6"]), "dark", ready=".hs-tvh", lang="en")
    assert "Today's tasks" in c["text"] and "Listings and requests" in c["text"], c["text"][:300]
    d = _shot(world, "/today", "en-today-rong-toi.png", today_json([]), "dark", ready=".v3-empty", lang="en")
    assert "Nothing urgent today" in d["text"] and "will show here when they come up" in d["text"], d["text"][:300]
