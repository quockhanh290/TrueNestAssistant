import os, sys, socket, subprocess, time, random, io, json
from pathlib import Path
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path("C:/tmp/tn-la2")
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
os.environ["GROUPGATE_ENABLED"] = "false"
import seed_demo
from playwright.sync_api import sync_playwright
OUT = Path("C:/tmp/gm/out"); OUT.mkdir(exist_ok=True)
DB = OUT / ("d-%d.db" % random.randint(1, 10**6))
res = seed_demo.seed(str(DB), quiet=True)
tok = res["shares"]["K01"]
PORT = random.randint(8200, 8900)
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(OUT / "logs"), GROUPGATE_ENABLED="false")
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
W, H, OW = 390, 820, 540
taps = {}
try:
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                break
        time.sleep(.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for lang in ("vi", "en"):
            for dark in (False, True):
                ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=OW / W, is_mobile=True, has_touch=True,
                                    color_scheme="dark" if dark else "light")
                pg = ctx.new_page()
                pg.goto("http://127.0.0.1:%d/s/%s?lang=%s" % (PORT, tok, lang), wait_until="load"); pg.wait_for_timeout(1500)
                ids = pg.evaluate("() => Array.from(new Set(Array.from(document.querySelectorAll('[data-bm]')).map(e => e.dataset.bm)))")
                for i in ids[:2]:
                    pg.evaluate("""(id) => { const es = Array.from(document.querySelectorAll('[data-bm="'+id+'"]')).filter(e => e.getBoundingClientRect().width > 0); es[0].click(); }""", i)
                    pg.wait_for_timeout(300)
                sfx = ("" if lang == "vi" else "-en") + ("-toi" if dark else "")
                if not dark:
                    bb = pg.query_selector("[data-bar-pill]").bounding_box()
                    taps.setdefault(lang, {})["sl-list"] = [round(bb["x"] / W, 4), round(bb["y"] / H, 4), round(bb["width"] / W, 4), round(bb["height"] / H, 4)]
                Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").save(OUT / ("sl-list%s.jpg" % sfx), "JPEG", quality=80)
                pg.evaluate("() => { const p = document.querySelector('[data-bar-pill]'); if (p) p.click(); }")
                pg.wait_for_timeout(1200)
                Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").save(OUT / ("sl-book%s.jpg" % sfx), "JPEG", quality=80)
                ctx.close()
        b.close()
finally:
    srv.terminate()
json.dump(taps, open(OUT / "taps.json", "w"))
print(taps)
