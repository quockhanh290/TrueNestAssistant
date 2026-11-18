"""XBROKER2 round 2A: 390px screenshots of "Đăng tìm liên môi giới" on the Căn hợp screen and the
client detail screen: button, "Đang tìm", and the states (loading, network error, 401).
Temp DB, random port, STUB Telegram (same stub as .coord/canxem2/capture.py), light + dark.
Run from the repo root: python .coord/xbroker2/capture.py
"""
import os
import re
import sys
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "xbroker2" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
RUN = ROOT / ".coord" / "xbroker2" / "run"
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


def main():
    mp = MonkeyPatch()
    h = Harness(mp, RUN)
    free = h.client(OWNER, name="Lan Anh", bedrooms=4, max_price=3_000_000)      # nothing fits: the button
    open_ = h.client(OWNER, name="Minh Khoa", bedrooms=4, max_price=3_100_000)   # has an open request
    res = db.post_xbroker_request(OWNER, open_, "web")
    assert res["ok"], res
    import webapp.server as server
    patcher = patch.object(server, "DEV_MODE", True)
    patcher.start()
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    assert srv.server_address[1] not in (8080, 8765)
    log = {}
    detail_api = re.compile(r"/api/client/[^/?]+(\?|$)")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        def phone():
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.set_default_timeout(8000)
            page.add_init_script(STUB)
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            return page

        def url(path):
            return base + path + ("&" if "?" in path else "?") + f"demo=1&broker_id={OWNER}"

        def snap(page, name):
            page.wait_for_timeout(500)
            for scheme in ("light", "dark"):
                page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
                page.wait_for_timeout(150)
                page.screenshot(path=str(SHOTS / f"{name}_{scheme}.png"), full_page=True)
            log[name] = page.evaluate("() => ({w: document.documentElement.scrollWidth, text: document.body.innerText.slice(0, 200).replace(/\\n/g, ' | ')})")

        screens = {
            "matches": (lambda cid: f"/v2/clients/{cid}/matches", re.compile(r"/api/send/listings")),
            "detail": (lambda cid: f"/v2/clients/{cid}", detail_api),
        }
        for key, (path, api_pat) in screens.items():
            p = phone()
            p.goto(url(path(free)), wait_until="domcontentloaded")
            p.wait_for_selector("[data-xpost]")
            snap(p, f"{key}_button")
            p = phone()
            p.goto(url(path(open_)), wait_until="domcontentloaded")
            p.wait_for_selector("[data-xb-open]")
            snap(p, f"{key}_searching")
            ld = phone()
            ld.route(api_pat, lambda r: None)           # never answered: stays loading
            ld.goto(url(path(free)), wait_until="domcontentloaded")
            ld.wait_for_timeout(700)
            snap(ld, f"{key}_state_loading")
            ne = phone()
            ne.route(api_pat, lambda r: r.abort())
            ne.goto(url(path(free)), wait_until="domcontentloaded")
            ne.wait_for_timeout(1500)
            snap(ne, f"{key}_state_network_error")
            un = phone()
            un.route(api_pat, lambda r: r.fulfill(status=401, content_type="application/json",
                                                  body='{"ok": false, "error": "unauthorized"}'))
            un.goto(url(path(free)), wait_until="domcontentloaded")
            un.wait_for_timeout(1500)
            snap(un, f"{key}_state_401")
        browser.close()
    for k, v in log.items():
        print(k, v)
    patcher.stop()
    srv.shutdown()


main()
