"""CONSENTGATE (04/12): chụp 390px màn đồng ý Điều khoản + Chính sách trên DB demo tạm, cờ bật, sáng + tối.
Chạy trong worktree: python .coord/consentgate/shoot.py [tag]. DB riêng .coord/consentgate/demo.db, cổng 8099, WEBAPP_DEV=1.
"""
import json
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
TAG = sys.argv[1] if len(sys.argv) > 1 else "truoc"
OUT = HERE / TAG
OUT.mkdir(exist_ok=True)
PORT = 8099
BROKER = 900000101         # có từ trước mốc -> ân hạn 7 ngày
NEWMG = 900000197          # tạo sau mốc luật -> phải đồng ý
DONE = 900000196           # đã đồng ý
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
    if DB.exists():
        DB.unlink()
    import seed_demo
    res = seed_demo.seed(str(DB), quiet=True)
    os.environ["BOT_DB_PATH"] = str(DB)
    import db
    from core import config
    from db import consent, settings
    real_is_admin = config.is_admin
    config.is_admin = lambda uid: True
    settings.set("CONSENT_GATE_ENABLED", True, actor=1, path=str(DB))
    config.is_admin = real_is_admin
    print("state cu", consent.state(BROKER, path=str(DB)))
    time.sleep(1.1)
    db.get_or_create_broker(NEWMG, None, "Nguyen Moi", path=str(DB))
    db.get_or_create_broker(DONE, None, "Pham Da Dong Y", path=str(DB))
    consent.accept(DONE, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=str(DB))
    print("states", {u: consent.state(u, path=str(DB)) for u in (BROKER, NEWMG, DONE)})
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=open(HERE / "server.log", "w"), stderr=subprocess.STDOUT)
    notes = []
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        shots = [("01-chua-dong-y", "/terms", NEWMG, None, None),
                 ("02-da-tich-du", "/terms", NEWMG, None, "tick"),
                 ("03-an-han", "/terms", BROKER, None, None),
                 ("04-da-dong-y", "/terms", DONE, None, None),
                 ("05-dang-tai", "/terms", NEWMG, "load", None),
                 ("06-loi-mang", "/terms", NEWMG, "net", None),
                 ("07-het-phien-401", "/terms", NEWMG, "401", None),
                 ("08-dieu-khoan-toan-van", "/terms/tos", NEWMG, None, None),
                 ("09-chinh-sach-toan-van", "/terms/privacy", NEWMG, None, None),
                 ("10-trang-chinh-an-han", "/", BROKER, None, None),
                 ("11-mo-trang-chinh-khi-chua-dong-y", "/", NEWMG, None, None)]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)

            def open_page(scheme, path, broker, mode=None):
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                          is_mobile=True, has_touch=True, color_scheme=scheme)
                ctx.route("**/telegram-web-app.js", lambda r, *_, s=scheme: r.fulfill(
                    status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", s)))
                if mode:
                    def h(route, _req=None, mode=mode):
                        if mode == "load":
                            return
                        if mode == "net":
                            return route.abort()
                        return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
                    ctx.route("**/api/terms*", h)
                ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
                page = ctx.new_page()
                errs = []
                page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, broker), wait_until="load")
                page.wait_for_timeout(4500 if mode != "load" else 2500)
                return ctx, page, errs

            for scheme in ("light", "dark"):
                tag = "sang" if scheme == "light" else "toi"
                for name, path, broker, mode, act in shots:
                    ctx, page, errs = open_page(scheme, path, broker, mode)
                    if act == "tick":
                        for box in page.query_selector_all("[data-check]"):
                            box.click()
                        page.wait_for_timeout(500)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    info = page.evaluate("""() => ({url: location.pathname,
                        checks: [...document.querySelectorAll('[data-check]')].map(e => e.checked),
                        buttons: [...document.querySelectorAll('button')].filter(b => b.offsetParent).map(b => [b.textContent.trim(), b.disabled]),
                        text: document.body.innerText.slice(0, 600)})""")
                    notes.append({"shot": name, "scheme": tag, "console_errors": errs, "info": info})
                    ctx.close()
            browser.close()
        (OUT / "notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
        print("done", OUT)
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
