"""CANXEM2 390px screenshots: the list with every group, the cap-question detail, and the 4 states
(loading, empty, network error, 401). Temp DB, random port. Run from the repo root:
    python .coord/canxem2/capture.py
"""
import os
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "canxem2" / "shots"
SHOTS.mkdir(parents=True, exist_ok=True)
RUN = ROOT / ".coord" / "canxem2" / "run"
RUN.mkdir(parents=True, exist_ok=True)
db_path = str(RUN / "canxem_acceptance.db")
for ext in ("", "-wal", "-shm"):
    try:
        os.remove(db_path + ext)
    except OSError:
        pass
os.environ.update({"BOT_DB_PATH": db_path, "PYTHONUTF8": "1", "LISTING_AI": "0"})
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

from pytest import MonkeyPatch  # noqa: E402
from cx_harness import DAY, OWNER, OTHER, POST, Harness  # noqa: E402
import db  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

STUB = """
(() => {
  const btn = () => ({ _h: [], visible: false, onClick(f) { this._h.push(f); }, offClick(f) { this._h = this._h.filter(x => x !== f); },
    show() { this.visible = true; }, hide() { this.visible = false; }, setText() {}, setParams() {}, enable() {}, disable() {},
    showProgress() {}, hideProgress() {} });
  window.Telegram = { WebApp: {
    initData: '', initDataUnsafe: { user: { id: 1, language_code: 'vi' }, start_param: null },
    version: '8.0', platform: 'ios', colorScheme: 'light',
    isVersionAtLeast: () => true, ready() {}, expand() {}, requestFullscreen() {}, exitFullscreen() {},
    onEvent() {}, offEvent() {}, setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {},
    enableClosingConfirmation() {}, disableClosingConfirmation() {}, enableVerticalSwipes() {}, disableVerticalSwipes() {},
    showConfirm(m, cb) { cb(true); }, showAlert(m, cb) { if (cb) cb(); }, showPopup(p, cb) { if (cb) cb('ok'); },
    openTelegramLink() {}, openLink() {}, close() {}, shareMessage() {},
    HapticFeedback: { impactOccurred() {}, notificationOccurred() {}, selectionChanged() {} },
    BackButton: btn(), MainButton: btn(), SecondaryButton: btn(), SettingsButton: btn(),
    safeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 }, contentSafeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 },
    viewportHeight: 844, viewportStableHeight: 844 } };
})();
"""


def main():
    mp = MonkeyPatch()
    h = Harness(mp, RUN)
    # --- data: one of every group
    h.kept_text()
    h.kept_photos()
    h.choice_hold()
    lid = h.listing(status="submitted", street="Đường Ngô Quyền")
    h.stray_question(lid)
    for s, p, b, d in (("Đường A", 7_000_000, 1, 2), ("Đường B", 15_000_000, 3, 9), ("Đường C", 22_000_000, 4, 40)):
        nid = h.listing(status="draft", photos=0, raw="Cho thuê căn hộ " + s + " " + "y" * 60, street=s, price_vnd=p, bedrooms=b)
        h.sql("UPDATE tg_listings SET updated_at=? WHERE id=?", (time.time() - d * DAY, nid))
    h.listing(status="draft")  # has an old twin -> dup group
    for i in range(4):
        db.create_paste_draft(OWNER, OWNER, f"Cho thuê căn {2 + i % 2}PN An Hải Bắc giá {10 + i}tr, 60m2, liên hệ 09051234{50 + i}",
                              [], source="text", now=time.time() - 900 + i)
    pend, _ = db.create_paste_draft(OWNER, OWNER, "Cho thuê căn 3PN Hòa Xuân giá 14tr, 80m2, liên hệ 0905123499", [], source="text")
    from db import paste_drafts
    assert paste_drafts.is_cap_pending(pend), "cap question not parked"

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

        def phone(uid=OWNER):
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.set_default_timeout(8000)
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
            log[name] = page.evaluate("() => ({w: document.documentElement.scrollWidth, text: document.body.innerText.slice(0, 600)})")

        # list with every group
        p = phone()
        p.goto(url("/v2/canxem"), wait_until="domcontentloaded")
        p.wait_for_selector("[data-cx-row]")
        log["sections"] = p.evaluate("() => [...document.querySelectorAll('[data-cx-group]')].map(g => g.getAttribute('data-cx-group') + ':' + g.querySelectorAll('[data-cx-row]').length)")
        snap(p, "list_all_groups")
        # cap detail
        p.goto(url(f"/v2/canxem/cap/{pend['id']}"), wait_until="domcontentloaded")
        p.wait_for_selector(".cx-detail")
        snap(p, "detail_cap")
        # state: empty (other broker)
        e = phone(OTHER)
        e.goto(url("/v2/canxem", OTHER), wait_until="domcontentloaded")
        e.wait_for_selector("text=Không có gì cần xem")
        snap(e, "state_empty")
        # state: loading (response held back)
        ld = phone()
        ld.route("**/api/canxem?*", lambda r: None)  # never answered: stays loading
        ld.goto(url("/v2/canxem"), wait_until="domcontentloaded")
        ld.wait_for_timeout(700)
        snap(ld, "state_loading")
        # state: network error
        ne = phone()
        ne.route("**/api/canxem?*", lambda r: r.abort())
        ne.goto(url("/v2/canxem"), wait_until="domcontentloaded")
        ne.wait_for_timeout(1500)
        snap(ne, "state_network_error")
        # state: 401
        un = phone()
        un.route("**/api/canxem?*", lambda r: r.fulfill(status=401, content_type="application/json",
                                                       body='{"ok": false, "error": "unauthorized"}'))
        un.goto(url("/v2/canxem"), wait_until="domcontentloaded")
        un.wait_for_timeout(1500)
        snap(un, "state_401")
        browser.close()
    for k, v in log.items():
        print(k, v)
    patcher.stop()
    srv.shutdown()


main()
