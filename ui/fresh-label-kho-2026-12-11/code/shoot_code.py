"""Anh 390px /kho tu code THAT (11/12): seed demo, AVAIL bat, confirmed_at 0/1/6/16/3/9 ngay. python -I shoot_code.py <worktree> <workdir>"""
import json, os, socket, sqlite3, subprocess, sys, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(sys.argv[1]); WORK = Path(sys.argv[2]); WORK.mkdir(parents=True, exist_ok=True)
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = WORK / "demo.db"; PORT = 8197
if DB.exists(): DB.unlink()
os.environ["ADMIN_TELEGRAM_ID"] = "777"
import seed_demo
res = seed_demo.seed(str(DB), photo_dir=str(WORK / "photos"), quiet=True)
os.environ["BOT_DB_PATH"] = str(DB)
from db import settings as st
st.set("GROUPGATE_ENABLED", False, 777, path=str(DB))
st.set("RENTER_STOCK_ENABLED", True, 777, path=str(DB))
st.set("AVAIL_ENABLED", True, 777, path=str(DB))
c = sqlite3.connect(str(DB)); now = time.time()
ids = [r[0] for r in c.execute("SELECT id FROM tg_listings WHERE status='submitted' ORDER BY created_at DESC")]
for i, lid in enumerate(ids):
    d = (0, 1, 6, 16, 3, 9)[i % 6] + 0.05
    c.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=MIN(created_at, ?), last_shared_at=NULL WHERE id=?",
              (now - d * 86400, now - d * 86400, now - d * 86400, lid))
c.commit(); c.close()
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
    items = json.load(urllib.request.urlopen(urllib.request.Request(base + "/api/kho?limit=50", headers={"User-Agent": "Mozilla/5.0 (shoot)"})))["items"]
    fr = [i.get("fresh") for i in items]
    print("items", len(items), "fresh", fr)
    fresh_id = next(i["id"] for i in items if i.get("fresh") and not i["fresh"]["old"])
    old_id = next((i["id"] for i in items if i.get("fresh") and i["fresh"]["old"]), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        for scheme, tag in (("light", "sang"), ("dark", "toi")):
            for lang in ("vi", "en", "ko"):
                if lang != "vi" and scheme == "light": continue
                cx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=scheme)
                pg = cx.new_page()
                pg.goto(f"{base}/kho?lang={lang}", wait_until="load"); pg.wait_for_timeout(1500)
                el = pg.query_selector(".fr")
                if el: el.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,200)")
                pg.wait_for_timeout(300); pg.screenshot(path=str(OUT / f"k-1-trang-chinh-{lang}-{tag}.png"))
                pg.goto(f"{base}/kho?view=list&sort=new&lang={lang}", wait_until="load"); pg.wait_for_timeout(1500)
                pg.evaluate("window.scrollBy(0,300)"); pg.wait_for_timeout(300)
                pg.screenshot(path=str(OUT / f"k-2-danh-sach-{lang}-{tag}.png"))
                if lang != "ko":
                    for eid, name in ((fresh_id, "moi"), (old_id, "qua-15-ngay")):
                        if not eid: continue
                        pg.goto(f"{base}/kho/{eid}?lang={lang}", wait_until="load"); pg.wait_for_timeout(1500)
                        pg.evaluate("window.scrollBy(0,330)"); pg.wait_for_timeout(300)
                        pg.screenshot(path=str(OUT / f"k-3-chi-tiet-{name}-{lang}-{tag}.png"))
                cx.close()
        b.close()
finally:
    srv.terminate()
