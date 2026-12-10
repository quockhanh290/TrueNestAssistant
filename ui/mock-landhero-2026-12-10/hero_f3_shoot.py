import os, sys, socket, subprocess, time, random
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path("C:/tmp/tn-la2")
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
os.environ["GROUPGATE_ENABLED"] = "false"
import seed_demo
from playwright.sync_api import sync_playwright
OUTD = Path("C:/tmp/hero_f2"); OUTD.mkdir(exist_ok=True)
DB = OUTD / ("demo-f3-%d.db" % random.randint(1, 10**6))
res = seed_demo.seed(str(DB), quiet=True)
ids = res["ids"]
PORT = random.randint(8200, 8900)
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(OUTD / "logs"), GROUPGATE_ENABLED="false")
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
src = (ROOT / ".coord/demo-data-2026-11-30/shoot.py").read_text(encoding="utf-8")
a = src.index('FAKE_TG = """'); FAKE = src[a + 13:src.index('"""', a + 15)]
FAKE = FAKE.replace("safeAreaInset:{top:0,bottom:0", "safeAreaInset:{top:0,bottom:22").replace("viewportHeight:844,viewportStableHeight:844", "viewportHeight:970,viewportStableHeight:970")
IND = """(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;left:50%;bottom:15px;width:134px;height:4px;margin-left:-67px;border-radius:3px;background:__C__;z-index:99999;pointer-events:none';document.body.appendChild(d)})()"""
try:
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                break
        time.sleep(.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 440, "height": 970}, device_scale_factor=1.5, is_mobile=True, has_touch=True,
                                color_scheme=scheme)
            ctx.route("**/telegram-web-app.js", lambda r, *_, sc=scheme: r.fulfill(status=200, content_type="application/javascript",
                                                                               body=FAKE.replace("%SCHEME%", sc)))
            ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
            pg = ctx.new_page()
            pg.goto("http://127.0.0.1:%d/v3/clients/%s/matches?demo=1&broker_id=900000101#tgWebAppData=x&tgWebAppVersion=8.0"
                    % (PORT, ids["K01"]), wait_until="domcontentloaded", timeout=90000)
            pg.wait_for_timeout(2500)
            pg.get_by_text("Chọn 3 căn hợp nhất").first.click()
            pg.wait_for_timeout(1200)
            pg.evaluate(IND.replace("__C__", "#b9b5ad" if scheme == "light" else "#6c6760"))
            pg.screenshot(path=str(OUTD / ("f3-%s.png" % scheme)))
            print(scheme, pg.evaluate("document.body.innerText.slice(-200)").replace("\n", " | "))
            ctx.close()
        b.close()
finally:
    srv.terminate()
