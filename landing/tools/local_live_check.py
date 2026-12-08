"""LANDING4 gate «đổi số có tác dụng ngay», run on this machine only (no staging, no real Telegram):

  python landing/tools/local_live_check.py OUT_DIR

1. Starts the app server on a temp database with a made-up bot token (local only) and an admin id.
2. Builds landing/ with the Pages Function pointed at that server and runs it with `wrangler pages dev`.
3. Reads the landing (fee 30%, waiver shown).
4. Opens the admin mini app (/v3/admin/money) in Chromium with a signed test initData, changes «Phí khách TrueNest»
   to 25% through the editor: the Terms confirm box must show the approved text; after saving, the Terms warning
   shows on the group page. Turns the fee on (trial off) through the admin API.
5. After the Function's 60 s cache: the landing shows 25% and no waiver sentence; the FAQ too.
Screenshots + result.json in OUT_DIR. Exit 1 when a check fails.
"""
import hashlib
import hmac
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
LANDING = ROOT / "landing"
sys.path.insert(0, str(LANDING))
import build as LB  # noqa: E402

TOKEN = "123456:local-only-test-token"
ADMIN = 999001


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def init_data(uid=ADMIN):
    user = json.dumps({"id": uid, "first_name": "Admin", "language_code": "vi"}, separators=(",", ":"))
    data = {"auth_date": str(int(time.time())), "user": user, "query_id": "local"}
    check = "\n".join("%s=%s" % (k, v) for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(data)


def get(url, headers=None, body=None, method=None):
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status, dict((k.lower(), v) for k, v in r.getheaders()), r.read().decode("utf-8")


def wait_for(url, seconds=90):
    end = time.time() + seconds
    while time.time() < end:
        try:
            return get(url)
        except Exception:                                   # noqa: BLE001
            time.sleep(1)
    raise SystemExit("not up: " + url)


FAKE_TG = r"""(() => {
  window.__confirms = [];
  const noop = () => {};
  const btn = new Proxy({}, {get: (t, k) => (k in t ? t[k] : noop)});
  const base = {
    initData: %s, initDataUnsafe: {user: {id: %d, first_name: 'Admin'}}, version: '8.0', platform: 'tdesktop',
    colorScheme: 'light', themeParams: {}, isVersionAtLeast: () => true, viewportHeight: 844, viewportStableHeight: 844,
    safeAreaInset: {top: 0, bottom: 0, left: 0, right: 0}, contentSafeAreaInset: {top: 0, bottom: 0, left: 0, right: 0},
    BackButton: btn, MainButton: btn, SecondaryButton: btn, SettingsButton: btn,
    HapticFeedback: {impactOccurred: noop, notificationOccurred: noop, selectionChanged: noop},
    CloudStorage: {getItem: (k, cb) => cb && cb(null, ''), setItem: (k, v, cb) => cb && cb(null, true),
                   getItems: (ks, cb) => cb && cb(null, {}), removeItem: (k, cb) => cb && cb(null, true)},
    showConfirm: (m, cb) => { window.__confirms.push(m); cb && cb(true); },
    showAlert: (m, cb) => cb && cb(), showPopup: (p, cb) => cb && cb('ok'),
  };
  window.Telegram = {WebApp: new Proxy(base, {get: (t, k) => (k in t ? t[k] : noop)})};
})();"""


def main(out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="tn_live_"))
    app_port, pages_port = free_port(), free_port()
    env = dict(os.environ, TELEGRAM_BOT_TOKEN=TOKEN, BOT_TOKEN=TOKEN, ADMIN_TELEGRAM_ID=str(ADMIN),
               BOT_DB_PATH=str(tmp / "local.db"), WEBAPP_PORT=str(app_port), WEBAPP_HOST="127.0.0.1",
               BOT_USERNAME="truenest_assistant_stagingbot", PYTHONIOENCODING="utf-8")
    for k in ("WEBAPP_DEV", "GROUPGATE_ENABLED", "RENTER_BOT_TOKEN", "OPS_BOT_TOKEN"):
        env.pop(k, None)
    api = "http://127.0.0.1:%d" % app_port
    procs, res = [], {"checks": {}}
    try:
        # the web server does not create tables (the bot does): make the schema in the temp database first
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); from db.core import init_db; init_db(%r)"
                        % (str(ROOT), str(tmp / "local.db"))], cwd=str(ROOT), env=env, check=True)
        procs.append(subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                                      stdout=open(tmp / "app.log", "w"), stderr=subprocess.STDOUT))
        wait_for(api + "/api/health")
        LB.build(LANDING / "dist", "staging")
        LB.write_function_env("staging", api)
        procs.append(subprocess.Popen("npx --yes wrangler pages dev dist --port %d --ip 127.0.0.1 --compatibility-date=2026-05-01" % pages_port,
                                      cwd=str(LANDING), shell=True, stdout=open(tmp / "pages.log", "w"),
                                      stderr=subprocess.STDOUT))
        site = "http://127.0.0.1:%d" % pages_port
        wait_for(site + "/", 120)
        _s, h, before = get(site + "/")
        res["checks"]["function_live_before"] = h.get("x-landing-numbers") == "live"
        res["checks"]["before_fee_30"] = "Phí <!--n:fee_rate_pct-->30<!--/n-->%" in before
        res["checks"]["before_waiver_shown"] = before.count('<span data-when="fee_waived">') == 2
        auth = {"X-Telegram-Init-Data": init_data(), "Content-Type": "application/json"}
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            page = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2).new_page()
            page.route("https://telegram.org/**", lambda r: r.fulfill(status=200, body="", content_type="text/javascript"))
            page.add_init_script(FAKE_TG % (json.dumps(init_data()), ADMIN))
            page.goto(api + "/v3/admin/money")
            page.wait_for_selector('[data-akey="TRUENEST_FEE_RATE"]', timeout=30000)
            page.screenshot(path=str(out / "01-quan-tri-truoc.png"))
            page.click('[data-akey="TRUENEST_FEE_RATE"]')
            page.wait_for_selector("[data-input]")
            page.fill("[data-input]", "25")
            page.screenshot(path=str(out / "02-sua-phi-25.png"))
            page.click("[data-save]")
            page.wait_for_function("window.__confirms.length > 0", timeout=10000)
            res["confirm"] = page.evaluate("window.__confirms[0]")
            res["saved"] = None
            for _ in range(20):                              # the save goes out after the confirm box
                _st, _hh, body = get(api + "/api/admin/settings", {"X-Telegram-Init-Data": init_data()})
                d = json.loads(body)
                res["terms_check"] = d.get("terms_check")
                if (d.get("terms_check") or {}).get("pending"):      # TERMSYNC 08/12: a save waits 7 days
                    res["saved"] = True
                    break
                page.wait_for_timeout(500)
            page.screenshot(path=str(out / "02b-sau-luu.png"))
            page.goto(api + "/v3/admin/money")
            try:
                page.wait_for_selector(".v3-adm-terms", timeout=20000)
                res["warning"] = page.inner_text(".v3-adm-terms")
            except Exception as e:                       # noqa: BLE001
                res["warning"] = "KHONG HIEN: %s" % str(e)[:200]
            page.screenshot(path=str(out / "03-quan-tri-canh-bao.png"))
            br.close()
        want_confirm = ("Đổi Phí khách TrueNest từ 30% thành 25%? Điều khoản đang ghi 30%, landing và bot đổi ngay — "
                        "cần cập nhật Điều khoản.")
        want_warning = ("Điều khoản đang ghi khác Quản trị: Phí khách TrueNest — Điều khoản 30%, Quản trị 25%. "
                        "Landing và bot theo Quản trị, cần cập nhật Điều khoản.")
        res["checks"]["confirm_text"] = res["confirm"] == want_confirm
        res["checks"]["warning_text"] = res["warning"].strip() == want_warning
        for key, value in (("TRUENEST_FEE_ENABLED", True), ("PILOT_MODE", False)):
            st, _h, body = get(api + "/api/admin/settings", auth, json.dumps({"key": key, "value": value}).encode(), "PUT")
            res["checks"]["put_" + key] = st == 200
        _s, _h, api_now = get(api + "/api/public/landing")
        res["api_after"] = json.loads(api_now)
        t0 = time.time()
        time.sleep(62)                                       # the Function keeps an answer 60 s
        _s, h, after = get(site + "/?v=1")
        _s, _h, faq = get(site + "/TrueNest-hoi-dap?v=1")
        res["seconds_to_change"] = round(time.time() - t0, 1)
        res["checks"]["after_fee_25"] = "Phí 25%" in after.replace("<!--n:fee_rate_pct-->", "").replace("<!--/n-->", "")
        res["checks"]["after_en_25"] = "a 25% fee" in after.replace("<!--n:fee_rate_pct:en-->", "").replace("<!--/n-->", "")
        res["checks"]["after_waiver_gone"] = "data-when" not in after and "Trong giai đoạn thử nghiệm, TrueNest miễn" not in after
        res["checks"]["faq_25_and_no_waiver"] = ("TrueNest 25% số" in faq.replace("<!--n:fee_rate_pct-->", "").replace("<!--/n-->", "")
                                                 and "chưa thu phí này" not in faq)
        (out / "landing-after.html").write_text(after, encoding="utf-8")
    finally:
        for p in procs:
            subprocess.run("taskkill /F /T /PID %d" % p.pid, shell=True, capture_output=True) if os.name == "nt" else p.kill()
        LB.write_function_env("staging")                     # leave the real target in _env.js
    res["ok"] = all(res["checks"].values())
    (out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
