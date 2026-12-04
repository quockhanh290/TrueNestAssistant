"""VIEWINGTIME 1b: chup 390px man khach (dat lich chua nhu cau, co nhu cau, khoi can tuong tu, danh sach, man chon de gui) tren DB demo.

Chay (trong worktree):  python .coord/viewingtime-1b/shoot.py
DB demo rieng (.coord/viewingtime-1b/demo.db, scripts/dev/seed_demo.py), webapp cong 8094 WEBAPP_DEV=1.
"""
import contextlib
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = HERE / "demo.db"
OUT = HERE
import os
EN = os.environ.get("SHOOT_LANG") == "en"
PORT = 8095
BROKER = 900000101
FAKE_TG = (ROOT / ".coord" / "demo-data-2026-11-30" / "shoot.py").read_text(encoding="utf-8").split('FAKE_TG = """')[1].split('"""')[0]


def wait_port(port, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.3)
    return False


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import seed_demo
    res = seed_demo.seed(str(DB), quiet=True)
    os.environ["BOT_DB_PATH"] = str(DB)
    import db
    from db import clients as cl
    # the seed home: a listing with district, bedrooms and a price, that has similar homes in the broker's own stock
    with contextlib.closing(db.connect(str(DB))) as conn:
        rows = conn.execute("SELECT id, parsed FROM tg_listings WHERE broker_id=? AND status='submitted'", (BROKER,)).fetchall()
    from db import matching
    import json
    seed_id = [r[0] for r in rows if json.loads(r[1]).get("district") == "Sơn Trà" and json.loads(r[1]).get("bedrooms") == 2
               and json.loads(r[1]).get("property_type") == "apartment" and json.loads(r[1]).get("price_vnd") == 16_500_000][0]
    with contextlib.closing(db.connect(str(DB))) as conn:
        seed_parsed = json.loads(conn.execute("SELECT parsed FROM tg_listings WHERE id=?", (seed_id,)).fetchone()[0])
    for building, price in (("Monarchy Riverside", 15_500_000), ("Mikazuki Beach View", 17_000_000), ("Euro Village 2", 14_800_000)):
        db.create_listing(BROKER, status="submitted", parsed=dict(seed_parsed, building_name=building, price_vnd=price),
                          raw_text="Cho thue can ho " + building + " " + "x" * 60, photo_file_ids=["dl-photo-%s-%d" % (building[:4], i) for i in range(3)], missing_fields=[], path=str(DB))
    print("similar", len(matching.similar_listings(BROKER, seed_id, limit=5)))
    print("seed listing", seed_id)
    booked = cl.create_client(BROKER, name="Chi Lan Phuong", phone="0938471256", path=str(DB),
                              client_source="share_booking", source_listing_id=seed_id)
    with contextlib.closing(db.connect(str(DB))) as conn:
        conn.execute("UPDATE clients SET phone_hidden=0 WHERE id=?", (booked,))
        conn.commit()
    db.viewings.create_viewing(BROKER, client_id=booked, client_name="Chi Lan Phuong", listing_ids=[seed_id],
                               scheduled_at=int(time.time()) + 86400 * 2, status="pending", path=str(DB))
    own = cl.create_client(BROKER, name="Anh Minh Quan", phone="0905111222", path=str(DB),
                           requirements={"district": "Sơn Trà", "bedrooms": 2, "max_price": 14_000_000, "min_price": 9_000_000})
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        shots = [("khach-dat-lich-chua-nhu-cau", "/clients/%s" % booked, None, None),
                 ("khach-dat-lich-khoi-can-tuong-tu", "/clients/%s" % booked, None, "[data-similar]"),
                 ("khach-co-nhu-cau-rieng", "/clients/%s" % own, None, None),
                 ("khach-dat-lich-dang-tai", "/clients/%s" % booked, "load", None),
                 ("khach-dat-lich-loi-mang", "/clients/%s" % booked, "net", None),
                 ("khach-dat-lich-het-phien-401", "/clients/%s" % booked, "401", None),
                 ("danh-sach-khach", "/clients", None, None),
                 ("chon-de-gui-can-tuong-tu", "/clients/%s/matches?like=%s" % (booked, seed_id), None, None)]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                tag = ("sang" if scheme == "light" else "toi") + ("-en" if EN else "")
                for name, path, mode, scroll in shots:
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                              is_mobile=True, has_touch=True, color_scheme=scheme)
                    ctx.route("**/telegram-web-app.js", lambda r, *_, s=scheme: r.fulfill(
                        status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", s)))
                    if mode:
                        def h(route, _req=None, mode=mode):
                            if mode == "load":
                                return          # never answered: the screen stays on its loading skeleton
                            elif mode == "net":
                                route.abort()
                            elif mode == "401":
                                route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
                        ctx.route("**/api/client/*", h)
                    ctx.add_init_script("localStorage.setItem('tn3.palette','cl');" + ("localStorage.setItem('tn3.lang','en');" if EN else ""))
                    page = ctx.new_page()
                    sep = "&" if "?" in path else "?"
                    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, sep, BROKER),
                              wait_until="load")
                    page.wait_for_timeout(5000 if mode in ("net", "401") else 4500)
                    if scroll:
                        page.evaluate("(sel) => { const e = document.querySelector(sel); e.scrollIntoView({block: 'start'}); let p = e.parentElement; while (p) { p.scrollTop -= 60; p = p.parentElement; } }", scroll)
                        page.wait_for_timeout(400)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    ctx.close()
            browser.close()
        print("done")
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
