"""Chup 390px man Lich xem v3 (dong lich co anh/gia/dia chi/kenh + chi tiet co nut chep) tren DB demo.

Chay (trong worktree):  python .coord/viewingtime-1a/shoot.py
DB demo rieng (.coord/viewingtime-1a/demo.db, scripts/dev/seed_demo.py), webapp cong 8094 WEBAPP_DEV=1.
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
PORT = 8094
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
    from db import share as sh
    token = next(iter(res["shares"].values()))
    with contextlib.closing(db.connect(str(DB))) as conn:
        rows = conn.execute("SELECT id FROM viewings WHERE broker_id=? AND status='scheduled' "
                            "ORDER BY scheduled_at LIMIT 3", (BROKER,)).fetchall()
    vids = [r[0] for r in rows]
    for vid, ch, name in zip(vids, ("zalo", "call", "telegram"), ("Linh", "Minh", "Ha")):
        sh.create_share_booking(token, BROKER, name, "0905123456", preferred_date="2026-12-05",
                                contact_channel=ch, viewing_id=vid, release_contact=True, path=str(DB))
    print("viewings", vids)
    with contextlib.closing(db.connect(str(DB))) as conn:
        one = conn.execute("SELECT id FROM tg_listings WHERE broker_id=? AND status!='deleted' LIMIT 1", (BROKER,)).fetchone()[0]
    stoken = db.create_share_page(BROKER, [one], lang="vi")
    with contextlib.closing(db.connect(str(DB))) as conn:
        pend = conn.execute("SELECT id FROM viewings WHERE broker_id=? AND status='pending' ORDER BY scheduled_at LIMIT 1", (BROKER,)).fetchone()[0]
    sh.create_share_booking(token, BROKER, "Chau", "0905123457", preferred_date="2026-12-06",
                            contact_channel="zalo", viewing_id=pend, release_contact=False, path=str(DB))
    nohome = db.viewings.create_viewing(BROKER, client_name="Khach khong gan can", listing_ids=[],
                                        scheduled_at=int(time.time()) + 86400 * 2, status="scheduled", path=str(DB))
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        EMPTY = '{"viewings":[],"awaiting_feedback":[],"pending_count":0}'
        shots = [("form-s-chua-chon-kenh", "S", None), ("lich-xem-dang-tai", "/viewings", "load"),
                 ("lich-xem-rong", "/viewings", "empty"), ("lich-xem-loi-mang", "/viewings", "net"),
                 ("lich-xem-het-phien-401", "/viewings", "401"),
                 ] + [("chi-tiet-%d" % i, "/viewings/%s" % vid, None) for i, vid in enumerate(vids)] + [
                 ("chi-tiet-chua-chot-gio", "/viewings/%s" % pend, None),
                 ("chi-tiet-chua-gan-can", "/viewings/%s" % nohome, None)]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                tag = "sang" if scheme == "light" else "toi"
                for name, path, mode in shots:
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                              is_mobile=True, has_touch=True, color_scheme=scheme)
                    ctx.route("**/telegram-web-app.js", lambda r, *_, s=scheme: r.fulfill(
                        status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", s)))
                    if mode:
                        def h(route, _req=None, mode=mode):
                            if mode == "empty":
                                route.fulfill(status=200, content_type="application/json", body=EMPTY)
                            elif mode == "net":
                                route.abort()
                            elif mode == "401":
                                route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
                        ctx.route("**/api/viewings**", h)
                    ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
                    page = ctx.new_page()
                    if path == "S":
                        page.goto("%s/s/%s?lang=vi" % (base, stoken), wait_until="load")
                        page.wait_for_timeout(1500)
                        form = page.locator('[data-form="book"]').first
                        form.locator('input[name="name"]').fill("Khach Thu")
                        form.locator('input[name="phone"]').fill("0938471256")
                        form.locator('button[type="submit"]').click()
                        page.wait_for_timeout(500)
                        form.scroll_into_view_if_needed()
                        page.locator('[data-error="contact_channel"]').scroll_into_view_if_needed()
                    else:
                        page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, BROKER),
                                  wait_until="load")
                        page.wait_for_timeout(5000 if mode in ("net", "401") else 4500)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    ctx.close()
            browser.close()
        print("done")
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()