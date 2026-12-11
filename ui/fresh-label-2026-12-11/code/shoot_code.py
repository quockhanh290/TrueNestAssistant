"""Anh 390px tu code that (11/12): /s/ va /m/, AVAIL bat, confirmed_at 0/1/6/18 ngay. python -I shoot_code.py <worktree> <workdir>"""
import os, socket, sqlite3, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(sys.argv[1]); WORK = Path(sys.argv[2]); WORK.mkdir(parents=True, exist_ok=True)
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = WORK / "demo.db"; PORT = 8194
if DB.exists(): DB.unlink()
os.environ["ADMIN_TELEGRAM_ID"] = "777"
import seed_demo
res = seed_demo.seed(str(DB), photo_dir=str(WORK / "photos"), quiet=True)
os.environ["BOT_DB_PATH"] = str(DB)
from db import settings as st, broker_page as db_bp
st.set("GROUPGATE_ENABLED", False, 777, path=str(DB))
st.set("AVAIL_ENABLED", True, 777, path=str(DB))
tok = res["shares"]["K01"]
c = sqlite3.connect(str(DB))
broker, lids = c.execute("SELECT broker_id, listing_ids FROM share_pages WHERE token=?", (tok,)).fetchone()
import json
lids = json.loads(lids) if lids.startswith("[") else lids.split(",")
now = time.time()
for lid, d in zip(lids, (0, 1, 6, 18)):
    c.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=MIN(created_at, ?), last_shared_at=NULL, status='submitted' WHERE id=?",
              (now - d * 86400 - 3600, now - d * 86400 - 3600, now - d * 86400 - 3600, lid))
others = c.execute("SELECT id FROM tg_listings WHERE broker_id=? AND id NOT IN (%s)" % ",".join("?" * len(lids)), (broker, *lids)).fetchall()
for i, (lid,) in enumerate(others):
    d = (2, 9, 13, 3)[i % 4]
    c.execute("UPDATE tg_listings SET confirmed_at=?, last_shared_at=NULL WHERE id=?", (now - d * 86400 - 3600, lid))
c.commit(); c.close()
db_bp.get_or_create_page(broker, path=str(DB))
slug = sqlite3.connect(str(DB)).execute("SELECT slug FROM broker_pages WHERE broker_id=?", (broker,)).fetchone()[0]
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(WORK / "logs"))
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=open(WORK / "server.log", "w"), stderr=subprocess.STDOUT)
end = time.time() + 120
while time.time() < end:
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0: break
    time.sleep(0.3)
base = f"http://127.0.0.1:{PORT}"
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        for scheme, tag in (("light", "sang"), ("dark", "toi")):
            for lang in ("vi", "en", "ko"):
                if lang != "vi" and scheme == "light": continue
                cx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=scheme)
                pg = cx.new_page()
                pg.goto(f"{base}/s/{tok}?lang={lang}", wait_until="load"); pg.wait_for_timeout(900)
                pg.query_selector("#v-list .s2-lrow").scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,-60)"); pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / f"s-1-danh-sach-{lang}-{tag}.png"))
                pg.evaluate("window.scrollBy(0,400)"); pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / f"s-2-danh-sach-cuoi-{lang}-{tag}.png"))
                if lang != "ko":
                    for idx in (0, 3):
                        pg.goto(f"{base}/s/{tok}?lang={lang}", wait_until="load"); pg.wait_for_timeout(700)
                        pg.click("#v-list .s2-lrow >> nth=%d" % idx); pg.wait_for_timeout(700)
                        pg.screenshot(path=str(OUT / f"s-3-chi-tiet-{'moi' if idx == 0 else 'qua-15-ngay'}-{lang}-{tag}.png"))
                cx.close()
            for lang in ("vi", "en"):
                if lang == "en" and scheme == "light": continue
                cx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=scheme)
                pg = cx.new_page(); q = "?lang=en" if lang == "en" else ""
                pg.goto(f"{base}/m/{slug}{q}", wait_until="load"); pg.wait_for_timeout(1200)
                r = pg.query_selector(".v3-lr__fr")
                if r: r.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,180)")
                pg.wait_for_timeout(300); pg.screenshot(path=str(OUT / f"m-1-danh-sach-{lang}-{tag}.png"))
                pg.goto(f"{base}/m/{slug}/{lids[0]}{q}", wait_until="load"); pg.wait_for_timeout(900)
                pg.screenshot(path=str(OUT / f"m-2-chi-tiet-{lang}-{tag}.png"))
                cx.close()
        b.close()
finally:
    srv.terminate()
print("done", tok, slug)
