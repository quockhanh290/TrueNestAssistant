"""XBROKER2 round 2C: 390px screenshots of the poster's board (list before confirm, compare, after confirm,
read-only) with the 4 states (loading, empty, network error, 401), light + dark.
Temp DB, random port, STUB Telegram (same stub as .coord/canxem2/capture.py).
Run from the repo root: python .coord/xbroker2/capture3.py
"""
import os
import re
import sys
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "xbroker2" / "shots3"
SHOTS.mkdir(parents=True, exist_ok=True)
RUN = ROOT / ".coord" / "xbroker2" / "run3"
RUN.mkdir(parents=True, exist_ok=True)
db_path = str(RUN / "groupb_acceptance.db")
for ext in ("", "-wal", "-shm"):
    try:
        os.remove(db_path + ext)
    except OSError:
        pass
os.environ.update({"BOT_DB_PATH": db_path, "PYTHONUTF8": "1", "LISTING_AI": "0"})
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "groupb"))

from pytest import MonkeyPatch  # noqa: E402
from gb_harness import OWNER, Harness  # noqa: E402
import db  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

_cap = (ROOT / ".coord" / "canxem2" / "capture.py").read_text("utf-8")
STUB = _cap[_cap.index('STUB = """') + len('STUB = """'):_cap.index('"""\n\n\ndef main')]
MG_A, MG_B, MG_C = 7821, 7822, 7823


def main():
    mp = MonkeyPatch()
    h = Harness(mp, RUN)
    real = db.match.settings.get
    mp.setattr(db.match.settings, "get", lambda k, path=None: 0 if k == "BROADCAST_COOLDOWN_HOURS"
               else 99 if k in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT") else real(k, path))
    for uid, name, phone in ((MG_A, "Lê Minh", "0905000000"), (MG_B, "Phạm Hoa", "0906111222"), (MG_C, "Đỗ Nam", "0907333444")):
        h.broker(uid)
        db.update_broker(uid, display_name=name, phone=phone)
    a1 = h.listing(uid=MG_A, price_vnd=11_500_000, street="Số 12 Võ Nguyên Giáp", unit_number="A1205", area_m2=65.0, bathrooms=2)
    a2 = h.listing(uid=MG_A, price_vnd=10_500_000, street="Số 8 Khuê Mỹ Đông 3", unit_number="B07", area_m2=58.0)
    b1 = h.listing(uid=MG_B, price_vnd=9_500_000, street="Nguyễn Xuân Khoát", area_m2=40.0)
    c1 = h.listing(uid=MG_C, price_vnd=8_500_000, street="Số 2 An Thượng 2", area_m2=40.0)

    def request(name, **extra):
        cid = h.client(OWNER, name=name, **extra)
        res = db.post_xbroker_request(OWNER, cid, "web")
        assert res["ok"], res
        return res["request_id"]

    main_req = request("Trần Thu Hà")
    empty_req = request("Khách Trống", bedrooms=3)
    closed_req = request("Khách Đã Đóng", urgency="urgent")
    for mg, ids in ((MG_A, [a1, a2]), (MG_B, [b1]), (MG_C, [c1])):
        r = h.web("POST", f"/api/propose/{main_req}", {"listing_ids": ids, "availability": {x: "available" for x in ids}}, uid=mg)
        assert r[0] == 200, r
    r = h.web("POST", f"/api/propose/{closed_req}", {"listing_ids": [a1], "availability": {a1: "available"}}, uid=MG_A)
    assert r[0] == 200, r
    db.xbroker_confirm.set_shortlist(main_req, OWNER, a1)
    db.xbroker_confirm.set_shortlist(main_req, OWNER, a2)
    db.xbroker_confirm.set_skip(main_req, OWNER, b1)
    db.set_listing_status(c1, "rented")
    import webapp.server as server
    patcher = patch.object(server, "DEV_MODE", True)
    patcher.start()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    assert srv.server_address[1] not in (8080, 8765)
    log = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        def phone():
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.set_default_timeout(8000)
            page.on('dialog', lambda d: d.accept())      # demo mode uses window.confirm
            page.add_init_script(STUB)
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            return page

        def url(path, uid=OWNER):
            return base + path + ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"

        def snap(page, name):
            page.wait_for_timeout(500)
            for scheme in ("light", "dark"):
                page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
                page.wait_for_timeout(150)
                page.screenshot(path=str(SHOTS / f"{name}_{scheme}.png"), full_page=True)
            log[name] = page.evaluate("() => ({w: document.documentElement.scrollWidth, bar: Array.from(document.querySelectorAll('.actionbar button')).map(b => b.innerText), text: document.body.innerText.slice(0, 140).replace(/\\n/g, ' | ')})")

        p = phone()
        p.goto(url(f"/v2/xbroker/board/{main_req}"), wait_until="domcontentloaded")
        p.wait_for_selector("[data-xb-item]")
        snap(p, "board_list_before")
        p.click(".actionbar button:has-text('So sánh')")    # So sanh 2 can
        p.wait_for_selector("[data-compare-col]")
        snap(p, "board_compare")
        p.click(".actionbar button:has-text('Xác nhận')")   # Xac nhan 2 can (stub showConfirm -> true)
        p.wait_for_selector("[data-xb-item]:has-text('Đã xác nhận')", timeout=8000)
        p.wait_for_timeout(800)
        snap(p, "board_after_confirm")
        q = phone()
        q.goto(url(f"/v2/xbroker/board/{closed_req}"), wait_until="domcontentloaded")
        q.wait_for_selector("[data-xb-item]")
        q.click("[data-close]")
        q.wait_for_timeout(1200)
        snap(q, "board_closed_readonly")
        for key, req, api_pat, handler in (
            ("board_state_empty", empty_req, None, None),
            ("board_state_loading", main_req, re.compile(r"/api/xbroker/[^/]+/board"), lambda r: None),
            ("board_state_network_error", main_req, re.compile(r"/api/xbroker/[^/]+/board"), lambda r: r.abort()),
            ("board_state_401", main_req, re.compile(r"/api/xbroker/[^/]+/board"), lambda r: r.fulfill(
                status=401, content_type="application/json", body='{"ok": false, "error": "unauthorized"}')),
        ):
            s = phone()
            if api_pat:
                s.route(api_pat, handler)
            s.goto(url(f"/v2/xbroker/board/{req}"), wait_until="domcontentloaded")
            s.wait_for_timeout(1500)
            snap(s, key)
        c = phone()                                           # the entry on the client detail, once a request is open
        cid = db.get_match_request(empty_req)["client_id"]
        c.goto(url(f"/v2/clients/{cid}"), wait_until="domcontentloaded")
        c.wait_for_selector("[data-xb-open]")
        snap(c, "client_entry_link")
        browser.close()
    for k, v in log.items():
        print(k, v)
    patcher.stop()
    srv.shutdown()


main()
