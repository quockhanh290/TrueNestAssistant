import os, sys, socket, subprocess, time, random
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path("C:/tmp/tn-landaudit-main")
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
os.environ["GROUPGATE_ENABLED"] = "false"
import seed_demo
from playwright.sync_api import sync_playwright
OUTD = Path("C:/tmp/hero_f2"); OUTD.mkdir(exist_ok=True)
DB = OUTD / ("demo-%d.db" % random.randint(1, 10**6))
res = seed_demo.seed(str(DB), quiet=True)
tok = res["shares"]["K01"]
PORT = random.randint(8200, 8900)
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(OUTD / "logs"), GROUPGATE_ENABLED="false")
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
CSS = ":root{--safe-bottom:22px}"
IND = """(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;left:50%;bottom:15px;width:134px;height:4px;margin-left:-67px;border-radius:3px;background:__C__;z-index:99999;pointer-events:none';document.body.appendChild(d)})()"""
VW, VH, DSF = 440, 970, 1.5
try:
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                break
        time.sleep(.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=DSF, is_mobile=True,
                                has_touch=True, color_scheme=scheme)
            pg = ctx.new_page()
            pg.goto("http://127.0.0.1:%d/s/%s?lang=vi" % (PORT, tok), wait_until="load")
            pg.wait_for_timeout(1500)
            pg.add_style_tag(content=CSS)
            pg.get_by_text("Sea Breeze Tower").first.click()
            pg.wait_for_timeout(800)
            sea = pg.evaluate("""() => { const e = Array.from(document.querySelectorAll('.bk2-bm[data-bm]')).find(x => {
                const r = x.getBoundingClientRect(); return r.width > 0 && r.top > 0 && r.top < 400; }); return e ? e.dataset.bm : null; }""")
            print('sea', sea)
            pg.evaluate("() => { const b = document.querySelector('[data-go=\"list\"]'); if (b) b.click(); }")
            pg.wait_for_timeout(600)
            allids = pg.evaluate("() => Array.from(new Set(Array.from(document.querySelectorAll('[data-bm]')).map(e => e.dataset.bm)))")
            others = [i for i in allids if i != sea][:2]
            print(allids, others)
            for i in others:
                pg.evaluate("""(id) => { const es = Array.from(document.querySelectorAll('[data-bm="'+id+'"]')).filter(e => e.getBoundingClientRect().width > 0); es[0].click(); }""", i)
                pg.wait_for_timeout(300)
            pg.get_by_text("Sea Breeze Tower").first.click()
            pg.wait_for_timeout(1500)
            pg.evaluate(IND.replace("__C__", "#b9b5ad" if scheme == "light" else "#6c6760"))
            pg.screenshot(path=str(OUTD / ("f2-%s.png" % scheme)))
            print(scheme, pg.evaluate("document.querySelector('[data-bar-n]') && document.querySelector('[data-bar-n]').innerText"),
                  pg.evaluate("document.querySelector('[data-bar-pill]') && document.querySelector('[data-bar-pill]').innerText"))
            ctx.close()
        b.close()
finally:
    srv.terminate()
