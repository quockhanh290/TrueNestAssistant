"""RANUT 08/12 bước 3 — mở mini app v3 lần đầu (không cache) phải nhanh khi mạng chậm.

Đo 08/12 (trễ mạng giả lập 150 ms, tắt cache): ~31 tệp JS dùng chung tải nối tiếp -> JS xong 2,92 s, API đầu tiên
3,11 s; staging: mỗi tệp tĩnh ~0,4 s từ xa, Cloudflare REVALIDATED với máy chủ gốc. Lúc mở app /api/profile gọi 2 lần.
Sửa: preload tệp dùng chung ngay từ đầu (index.html), gộp GET trùng đang chờ (api2.js).
Trang chính giữ dữ liệu khi quay lại (không gọi lại /api/today) — đã đúng sẵn, test ghim lại.

Run: python -m pytest tests/test_boot_speed_08_12.py -q --timeout=120 -p no:cacheprovider
"""
import _layout  # noqa: F401  (topic dirs on sys.path)
import collections
import time

import pytest

from test_wide_shell_07_12 import FAKE_TG, browser, world  # noqa: F401  (fixtures: temp DB + real server + chromium)

pytestmark = pytest.mark.timeout(120)


def _boot(browser, world, latency, path="/"):  # noqa: F811
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")             # fresh context = empty cache (first open); not setCacheDisabled (kills preload)
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": latency, "downloadThroughput": -1, "uploadThroughput": -1})
    log, errs = [], []
    t0 = time.monotonic()
    page.on("request", lambda r: log.append((time.monotonic() - t0, r.method, r.url.split("/", 3)[-1].split("?")[0])))
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, world.bid), wait_until="domcontentloaded")
    page.wait_for_selector("section.view", timeout=60000)
    page.wait_for_timeout(1500)
    return ctx, page, log, errs


def test_first_open_on_a_slow_network_requests_every_script_early(browser, world):  # noqa: F811
    """Structure, not wall time: the local test server speaks HTTP/1.1 (6 connections), so ~100 files are
    bandwidth-bound either way; staging is HTTP/2 via Cloudflare, where each serial round trip is the cost.
    Before: shared scripts were requested one after another (last at ~2.9 s with 150 ms latency)."""
    ctx, page, log, errs = _boot(browser, world, 150)
    try:
        js = [t for t, m, u in log if u.endswith(".js") and not u.endswith("telegram-web-app.js")]
        assert len(js) > 60, len(js)
        # 2.5 s: old serial loading was 2.92 s here; 1.5 s flaked at 2.11 s on a loaded machine (coordinator 09/12)
        assert max(js) < 2.5, "last script requested at %.2f s" % max(js)
        assert not errs, errs
    finally:
        ctx.close()


def test_hub_open_asks_each_get_once_and_keeps_its_data_on_back(browser, world):  # noqa: F811
    ctx, page, log, errs = _boot(browser, world, 0)
    try:
        boot = collections.Counter("%s %s" % (m, u) for _, m, u in log if u.startswith("api/"))
        dup = {k: n for k, n in boot.items() if n > 1}
        assert not dup, boot
        n = len(log)
        page.click("text=Quản lý căn")
        page.wait_for_timeout(1200)
        page.go_back()
        page.wait_for_timeout(1200)
        back = [u for _, m, u in log[n:] if u == "api/today"]
        assert not back, "hub refetched /api/today on back"
        assert not errs, errs
    finally:
        ctx.close()


def test_same_tick_gets_share_one_request_and_a_later_get_asks_again(browser, world):  # noqa: F811
    """Only GETs still in flight are shared; once answered, the next GET goes to the server (no stale cache)."""
    ctx, page, log, errs = _boot(browser, world, 0)
    try:
        out = page.evaluate("""async () => {
            const A = window.TrueNestAPI; let n = 0; const orig = window.fetch;
            window.fetch = function (u) { if (String(u).indexOf('/api/profile') >= 0) n++; return orig.apply(this, arguments); };
            try {
              const a = A.profile(), b = A.profile();
              const [x, y] = await Promise.all([a, b]); const shared = n;
              await A.profile(); const later = n;
              return {shared, later, same: !!x && x === y};
            } finally { window.fetch = orig; }
        }""")
        assert out["shared"] == 1 and out["later"] == 2 and out["same"], out
    finally:
        ctx.close()


_REOPEN_HUB = """async () => {
    window.TrueNestApp.go('/');
    await new Promise(r => setTimeout(r, 80));
    const views = document.querySelectorAll('section.view');
    const hub = views[views.length - 1];
    return {fresh: views.length, nav: !!hub.querySelector('[data-nav] a'), skel: !!hub.querySelector('.tn-skb')};
}"""


def test_hub_opened_again_as_a_new_screen_paints_from_memory(browser, world):  # noqa: F811
    """RANUT 08/12 #8: «Về trang chính» / rail mở trang chính MỚI (App.go('/')). Trước: khung tải + 3 API mỗi lần.
    Sau: vẽ ngay từ dữ liệu ≤ 30 s, chưa có lệnh ghi thì không hỏi lại máy chủ."""
    ctx, page, log, errs = _boot(browser, world, 150)  # API slower than the 80 ms look -> old code shows skeleton
    try:
        page.wait_for_selector("[data-nav] a", timeout=30000)
        page.click("text=Quản lý căn")
        page.wait_for_timeout(2000)
        n = len(log)
        out = page.evaluate(_REOPEN_HUB)
        page.wait_for_timeout(1500)
        assert out["nav"] and not out["skel"], out
        again = [u for _, m, u in log[n:] if u in ("api/today", "api/profile")]
        assert not again, again
        assert not errs, errs
    finally:
        ctx.close()


def test_hub_opened_again_after_a_write_paints_then_asks_once(browser, world):  # noqa: F811
    ctx, page, log, errs = _boot(browser, world, 150)  # API slower than the 80 ms look -> old code shows skeleton
    try:
        page.wait_for_selector("[data-nav] a", timeout=30000)
        page.click("text=Quản lý căn")
        page.wait_for_timeout(2000)
        page.evaluate("async () => { const A = window.TrueNestAPI, v = A.writeVersion(); const k = (await A.notifyPrefs()).prefs[0]; await A.setNotifyPref(k.key, k.enabled); if (A.writeVersion() === v) throw new Error('no write'); }")
        n = len(log)
        out = page.evaluate(_REOPEN_HUB)
        page.wait_for_timeout(1500)
        assert out["nav"] and not out["skel"], out
        again = [u for _, m, u in log[n:] if u == "api/today"]
        assert len(again) == 1, again
        assert not errs, errs
    finally:
        ctx.close()
