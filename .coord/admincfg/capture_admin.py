"""ADMINCFG 390px screenshots (light + dark). Fresh temp DB under .coord/admincfg/shots/run, random port (never 8080/8765)."""
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "admincfg" / "shots"
RUN = SHOTS / "run"
shutil.rmtree(RUN, ignore_errors=True)
RUN.mkdir(parents=True)
os.environ["BOT_DB_PATH"] = str(RUN / "admin.db")
os.environ["PYTHONUTF8"] = "1"
os.environ["LISTING_AI"] = "0"
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "admincfg"))
sys.path.insert(0, str(ROOT))

from pytest import MonkeyPatch  # noqa: E402
import admincfg_harness as h  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

STUB = """
(() => {
  const btn = () => ({ _h: [], visible: false, onClick(f) { this._h.push(f); }, offClick(f) { this._h = this._h.filter(x => x !== f); },
    show() { this.visible = true; }, hide() { this.visible = false; }, setText() {}, setParams() {}, enable() {}, disable() {},
    showProgress() {}, hideProgress() {} });
  window.Telegram = { WebApp: {
    initData: %(init)s, initDataUnsafe: { user: { id: 1, language_code: 'vi' }, start_param: null },
    version: '8.0', platform: 'ios', colorScheme: 'light',
    isVersionAtLeast: () => true, ready() {}, expand() {}, requestFullscreen() {}, exitFullscreen() {},
    onEvent() {}, offEvent() {}, setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {},
    enableClosingConfirmation() {}, disableClosingConfirmation() {}, enableVerticalSwipes() {}, disableVerticalSwipes() {},
    showConfirm(m, cb) { window.__confirm = m; cb(true); }, showAlert(m, cb) { if (cb) cb(); }, showPopup(p, cb) { if (cb) cb('ok'); },
    openTelegramLink() {}, openLink() {}, close() {}, shareMessage() {},
    HapticFeedback: { impactOccurred() {}, notificationOccurred() {}, selectionChanged() {} },
    BackButton: btn(), MainButton: btn(), SecondaryButton: btn(), SettingsButton: btn(),
    safeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 }, contentSafeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 },
    viewportHeight: 844, viewportStableHeight: 844 } };
})();
"""


def main():
    mp = MonkeyPatch()
    world = h.World(mp, str(RUN / "admin.db"))
    import webapp.server as server
    mp.setattr(server, "BOT_TOKEN", h.BROKER_TOKEN)
    mp.setattr(server, "DEV_MODE", False)
    app = h.Http(server)
    assert app.port not in (8080, 8765)
    from db import settings
    for key, val in (("TRUENEST_FEE_ENABLED", True), ("TRUENEST_FEE_RATE", 0.25), ("BROADCAST_DAILY_LIMIT", 5),
                     ("PAYMENT_BANK", "Vietcombank 0123456789 TRUENEST"), ("RENTER_QUIET_START", "23:00")):
        settings.set(key, val, h.ADMIN, path=world.path)
    base = f"http://127.0.0.1:{app.port}"
    log = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        def phone(uid, hook=None):
            page = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
            page.set_default_timeout(6000)
            page.add_init_script(STUB % {"init": json.dumps(h.sign_init_data(h.BROKER_TOKEN, uid))})
            page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            if hook:                                   # later routes win in Playwright: register the hook last
                page.route("**/api/admin/settings", hook)
            return page

        def snap(page, name, selector):
            page.wait_for_selector(selector, state="visible")
            page.wait_for_timeout(250)
            for scheme in ("light", "dark"):
                page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", scheme)
                page.wait_for_timeout(150)
                page.screenshot(path=str(SHOTS / f"{name}_{scheme}.png"))
            log[name] = page.evaluate("() => ({w: document.documentElement.scrollWidth, text: document.body.innerText.slice(0, 160)})")

        def measure(page, name, selector):
            log[name]["layout"] = page.locator(selector).evaluate_all("""els => els.filter(el => {
              const r = el.getBoundingClientRect(), s = getComputedStyle(el);
              return r.width && r.height && s.display !== 'none' && s.visibility !== 'hidden';
            }).map(el => {
              const r = el.getBoundingClientRect();
              return {tag: el.tagName.toLowerCase(), cls: el.className || '', text: (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 44),
                left: Math.round(r.left), right: Math.round(innerWidth - r.right), height: Math.round(r.height)};
            })""")

        def measure_legacy_group(page, name):
            page.evaluate("""() => {
              const style = document.createElement('style');
              style.textContent = '.adm-row-value{max-width:55%;text-align:right;overflow:hidden;text-overflow:ellipsis}' +
                '.adm-row--single .tn-row__lb{white-space:normal;overflow:visible;text-overflow:clip;overflow-wrap:anywhere}' +
                '.adm-chg{display:block;font:var(--t-badge);font-weight:500;color:var(--c-accent-text)}';
              document.head.appendChild(style);
              document.querySelectorAll('[data-akey] .adm-row-value').forEach(v => {
                if (!v.textContent.endsWith(' · đã đổi')) return;
                v.textContent = v.textContent.slice(0, -10);
                const mark = document.createElement('small'); mark.className = 'adm-chg'; mark.textContent = 'đã đổi'; v.appendChild(mark);
              });
            }""")
            log["before_" + name] = page.locator(".tn-row").evaluate_all("els => els.map(el => Math.round(el.getBoundingClientRect().height))")

        p = phone(h.ADMIN)
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "admin_home", ".adm-sum")
        measure(p, "admin_home", ".adm-sum, .tn-sec, .tn-rows, .tn-row, .adm-note")
        for gid in ("broker", "renter", "money", "system"):
            name = "admin_group_" + gid
            p.goto(base + "/v2/admin/" + gid, wait_until="domcontentloaded")
            snap(p, name, "[data-akey]")
            measure(p, name, ".tn-sec, .tn-rows, .tn-row, .adm-note")
            measure_legacy_group(p, name)
        p.goto(base + "/v2/admin/money", wait_until="domcontentloaded")
        p.wait_for_selector("[data-akey='TRUENEST_FEE_RATE']")
        p.click("[data-akey='TRUENEST_FEE_RATE']")
        snap(p, "admin_editor_fee", ".sheet [data-input]")
        measure(p, "admin_editor_fee", ".sheet, .sheet__head, .sheet__body, .adm-help, .adm-input, .adm-meta, .adm-save, .adm-reset")
        # save through the confirm stub (auto-yes) and read the result
        p.fill(".sheet [data-input]", "40")
        p.click("[data-save]")
        p.wait_for_function("() => window.__confirm")
        log["confirm_text"] = p.evaluate("() => window.__confirm")
        p.wait_for_selector(".sheet", state="detached")
        p.wait_for_timeout(500)
        log["fee_after"] = settings.get("TRUENEST_FEE_RATE", path=world.path)
        p.goto(base + "/v2/admin/log", wait_until="domcontentloaded")
        snap(p, "admin_log", "[data-admin-log] .tn-rows")
        measure(p, "admin_log", ".tn-sec, .tn-rows, .tn-row")
        p.close()

        p = phone(h.ADMIN, hook=lambda route: None)   # never answered: stays on the skeleton
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "state_loading", "[aria-label='Đang tải']")
        measure(p, "state_loading", ".tn-sk, [aria-label='Đang tải']")
        p.close()

        def fulfil(status, payload):
            return lambda route: route.fulfill(status=status, content_type="application/json", body=json.dumps(payload))

        p = phone(h.ADMIN, hook=lambda route: route.abort())
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "state_error", "[data-retry]")
        measure(p, "state_error", ".msg")
        p.close()
        p = phone(h.ADMIN, hook=fulfil(401, {"error": "unauthorized"}))
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "state_expired", ".msg")
        measure(p, "state_expired", ".msg")
        p.close()
        p = phone(h.OTHER)
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "state_forbidden", ".msg")
        measure(p, "state_forbidden", ".msg")
        p.close()
        empty = {"groups": [{"id": g, "label_vi": g, "items": []} for g in ("broker", "renter", "money", "system")], "audit": []}
        p = phone(h.ADMIN, hook=fulfil(200, empty))
        p.goto(base + "/v2/admin", wait_until="domcontentloaded")
        snap(p, "state_empty", ".msg")
        measure(p, "state_empty", ".msg")
        p.close()
        # Settings page: admin sees one "Quản trị" row, a non-admin sees none
        p = phone(h.ADMIN)
        p.goto(base + "/v2/settings", wait_until="domcontentloaded")
        snap(p, "settings_admin", "a[data-go='/admin']")
        measure(p, "settings_admin", ".tn-sec, .tn-rows, .tn-row")
        p.close()
        p = phone(h.OTHER)
        p.goto(base + "/v2/settings", wait_until="domcontentloaded")
        p.wait_for_timeout(1200)
        log["settings_other_has_admin_row"] = p.locator("a[data-go='/admin']").count()
        p.close()
        browser.close()
    app.close()
    (SHOTS / "capture_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(log, ensure_ascii=False, indent=1))


main()
