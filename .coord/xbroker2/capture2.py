"""XBROKER2 round 2B: 390px screenshots of "Yêu cầu đang tìm" (list) and "Đề xuất căn" (detail + the
"Căn còn trống không?" step), light + dark, with the 4 states (loading, empty, network error, 401).
Temp DB, random port, STUB Telegram (same stub as .coord/canxem2/capture.py).
Run from the repo root: python .coord/xbroker2/capture2.py
"""
import os
import re
import sys
import threading
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "xbroker2" / "shots2"
SHOTS.mkdir(parents=True, exist_ok=True)
RUN = ROOT / ".coord" / "xbroker2" / "run2"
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
MG, EMPTY = 7821, 7822


def main():
    mp = MonkeyPatch()
    h = Harness(mp, RUN)
    real = db.match.settings.get
    mp.setattr(db.match.settings, "get", lambda k, path=None: 0 if k == "BROADCAST_COOLDOWN_HOURS"
               else 99 if k in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT") else real(k, path))
    h.broker(MG)
    h.broker(EMPTY)
    mine = [h.listing(uid=MG) for _ in range(3)]
    reqs = []
    for name, extra in (("Khach A", {}), ("Khach B", {"bedrooms": 1, "district": "Sơn Trà", "max_price": 9_000_000}),
                        ("Khach C", {"urgency": "urgent"})):
        cid = h.client(OWNER, name=name, **extra)
        res = db.post_xbroker_request(OWNER, cid, "web")
        assert res["ok"], res
        reqs.append(res["request_id"])
    db.save_propose_response(reqs[1], MG, [mine[0]], {mine[0]: 80})        # answered
    db.save_propose_response(reqs[0], 7799, [mine[1]], {mine[1]: 70})      # other broker's proposal on request 0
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
            page.add_init_script(STUB)
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            return page

        def url(path, uid=MG):
            return base + path + ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"

        def snap(page, name):
            page.wait_for_timeout(500)
            for scheme in ("light", "dark"):
                page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
                page.wait_for_timeout(150)
                page.screenshot(path=str(SHOTS / f"{name}_{scheme}.png"), full_page=True)
            log[name] = page.evaluate("() => ({w: document.documentElement.scrollWidth, text: document.body.innerText.slice(0, 160).replace(/\\n/g, ' | ')})")

        p = phone()
        p.goto(url("/v2"), wait_until="domcontentloaded")
        p.wait_for_timeout(1200)
        snap(p, "hub_line")
        p = phone()
        p.goto(url("/v2/xbroker"), wait_until="domcontentloaded")
        p.wait_for_selector(".tn-cr")
        snap(p, "list")
        for key, uid, api_pat, handler in (
            ("list_state_empty", EMPTY, None, None),
            ("list_state_loading", MG, re.compile(r"/api/xbroker(\?|$)"), lambda r: None),
            ("list_state_network_error", MG, re.compile(r"/api/xbroker(\?|$)"), lambda r: r.abort()),
            ("list_state_401", MG, re.compile(r"/api/xbroker(\?|$)"), lambda r: r.fulfill(
                status=401, content_type="application/json", body='{"ok": false, "error": "unauthorized"}')),
        ):
            q = phone()
            if api_pat:
                q.route(api_pat, handler)
            q.goto(url("/v2/xbroker", uid), wait_until="domcontentloaded")
            q.wait_for_timeout(1500)
            snap(q, key)
        d = phone()
        d.goto(url(f"/v2/xbroker/{reqs[0]}"), wait_until="domcontentloaded")
        d.wait_for_selector("[data-pick]")
        d.click("[data-pick]")
        d.wait_for_timeout(300)
        snap(d, "detail_picked")
        d.click(".actionbar button")
        d.wait_for_selector("[data-av]")
        d.wait_for_timeout(300)
        snap(d, "detail_confirm_step")
        d.click("[data-av][data-ans=available]")
        d.wait_for_timeout(300)
        snap(d, "detail_confirm_answered")
        for key, api_pat, handler in (
            ("detail_state_loading", re.compile(r"/api/propose/[^/?]+(\?|$)"), lambda r: None),
            ("detail_state_network_error", re.compile(r"/api/propose/[^/?]+(\?|$)"), lambda r: r.abort()),
            ("detail_state_401", re.compile(r"/api/propose/[^/?]+(\?|$)"), lambda r: r.fulfill(
                status=401, content_type="application/json", body='{"ok": false, "error": "unauthorized"}')),
        ):
            q = phone()
            q.route(api_pat, handler)
            q.goto(url(f"/v2/xbroker/{reqs[0]}"), wait_until="domcontentloaded")
            q.wait_for_timeout(1500)
            snap(q, key)
        q = phone()                     # empty: a broker with no stock sees the empty detail
        q.goto(url(f"/v2/xbroker/{reqs[0]}", EMPTY), wait_until="domcontentloaded")
        q.wait_for_timeout(1500)
        snap(q, "detail_state_empty")
        browser.close()
    for k, v in log.items():
        print(k, v)
    patcher.stop()
    srv.shutdown()


main()
