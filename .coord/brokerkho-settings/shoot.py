"""BROKERKHO-SETTINGS (04/12): chụp 390px màn Cài đặt › Trang kho của tôi trên DB demo tạm, sáng + tối, bốn trạng thái,
và chạy vài thao tác để kiểm lưu ăn / giá trị hiện lại. Chạy trong worktree:  python .coord/brokerkho-settings/shoot.py [tag]
DB riêng .coord/brokerkho-settings/demo.db (scripts/dev/seed_demo.py), webapp cổng 8097 WEBAPP_DEV=1. Không đụng DB thật.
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
PORT = 8097
BROKER = 900000101
FREE = 900000199
NOUSER = 900000198          # premium, không có username -> /m/<mã số>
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
    db.get_or_create_broker(FREE, None, "Le Van Free", path=str(DB))
    db.get_or_create_broker(NOUSER, None, "Tran Khong Ten", path=str(DB))
    db.update_broker(NOUSER, tier="premium", tier_expires_at=time.time() + 90 * 86400, path=str(DB))
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=open(HERE / "server.log", "w"), stderr=subprocess.STDOUT)
    notes = []
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        shots = [("01-caidat", "/settings/kho", BROKER, None, None),
                 ("02-caidat-dang-tai", "/settings/kho", BROKER, "load", None),
                 ("03-caidat-loi-mang", "/settings/kho", BROKER, "net", None),
                 ("04-caidat-401", "/settings/kho", BROKER, "401", None),
                 ("05-caidat-free-402", "/settings/kho", FREE, None, None),
                 ("06-nhom-can", "/settings/kho/groups", BROKER, None, None),
                 ("07-can-an", "/settings/kho/hidden", BROKER, None, None),
                 ("08-caidat-cuon-cuoi", "/settings/kho", BROKER, None, "bottom"),
                 ("13-caidat-chua-username", "/settings/kho", NOUSER, None, None)]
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
                    ctx.route("**/api/broker-page*", h)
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
                for name, path, broker, mode, scroll in shots:
                    ctx, page, errs = open_page(scheme, path, broker, mode)
                    if scroll == "bottom":
                        page.evaluate("() => { document.querySelectorAll('*').forEach(e => { if (e.scrollHeight > e.clientHeight + 5) e.scrollTop = e.scrollHeight; }); window.scrollTo(0, 1e6); }")
                        page.wait_for_timeout(400)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    # chữ bị cắt: phần tử có chữ mà scrollWidth > clientWidth
                    clipped = page.evaluate("""() => [...document.querySelectorAll('b,span,button,p,div')].filter(e =>
                        e.children.length === 0 && e.textContent.trim() && e.scrollWidth > e.clientWidth + 1 &&
                        getComputedStyle(e).overflow !== 'visible').map(e => e.className + ': ' + e.textContent.trim().slice(0, 50))""")
                    notes.append({"shot": name, "scheme": tag, "console_errors": errs, "clipped": clipped})
                    ctx.close()

            # thao tác: đổi bộ màu, kiểu danh sách, SEO, mô tả; mở lại trang xem giá trị còn không
            ctx, page, errs = open_page("light", "/settings/kho", BROKER)
            acts = {}
            page.click('[data-pal="clo"]'); page.wait_for_timeout(1500)
            page.click('[data-style="luoi"]'); page.wait_for_timeout(1500)
            page.click('[data-seo]'); page.wait_for_timeout(1500)
            page.click('[data-act="ogdesc"]'); page.wait_for_timeout(400)
            page.screenshot(path=str(OUT / "09-form-mo-ta.png"))
            page.fill('[data-ogd]', 'Căn hộ Sơn Trà gần biển, giá tốt'); page.click('[data-act="ogdesc-save"]'); page.wait_for_timeout(1500)
            page.click('[data-act="ogimg"]'); page.wait_for_timeout(1500)
            page.screenshot(path=str(OUT / "11-form-anh-chia-se.png"))
            acts["after_actions_errors"] = list(errs)
            ctx.close()
            ctx, page, errs = open_page("light", "/settings/kho", BROKER)
            acts["reopen"] = page.evaluate("""() => ({
                pal: (document.querySelector('[data-pal][aria-selected=true]')||{}).dataset,
                style: (document.querySelector('[data-style][aria-selected=true]')||{}).dataset,
                seo: (document.querySelector('[data-seo]')||{}).getAttribute && document.querySelector('[data-seo]').getAttribute('aria-checked'),
                text: document.body.innerText.slice(0, 1500)})""")
            page.screenshot(path=str(OUT / "12-mo-lai-sau-luu.png"))
            ctx.close()
            notes.append({"actions": acts})
            browser.close()
        (OUT / "notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
        print("done", OUT)
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
