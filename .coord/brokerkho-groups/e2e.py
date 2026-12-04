"""BROKERKHO-GROUPS 04/12: chạy thật trên DB demo tạm (cổng 8097): tạo nhóm -> màn sửa có nút «Lưu thay đổi» -> lưu -> xoá nhóm.
Chạy: python .coord/brokerkho-groups/e2e.py   (ảnh + kết quả: .coord/brokerkho-groups/)"""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "brokerkho-settings"))
import shoot as S
from playwright.sync_api import sync_playwright
OUT = Path(__file__).resolve().parent

def main():
    if S.DB.exists(): S.DB.unlink()
    import seed_demo
    res = seed_demo.seed(str(S.DB), quiet=True)
    env = dict(os.environ, BOT_DB_PATH=str(S.DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(S.PORT), TELEGRAM_BOT_TOKEN="", BOT_TOKEN="")
    srv = subprocess.Popen([sys.executable, str(S.ROOT / "webapp" / "server.py")], cwd=str(S.ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    rep = {}
    try:
        S.wait_port(S.PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme="dark")
            ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=S.FAKE_TG.replace("%SCHEME%", "dark")))
            pg = ctx.new_page(); errs = []; resp = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("response", lambda r: resp.append((r.request.method, r.url.split("?")[0].split("8097")[1], r.status)) if "/api/broker-page/groups" in r.url or "/api/listings" in r.url else None)
            pg.goto("http://127.0.0.1:%d/v3/settings/kho/groups?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (S.PORT, S.BROKER), wait_until="load")
            pg.wait_for_timeout(3500)
            pg.click('[data-act="add"]'); pg.fill('[data-title]', 'Thu e2e'); pg.click('[data-act="add-save"]'); pg.wait_for_timeout(3500)
            btn = lambda: pg.evaluate("() => [...document.querySelectorAll('button')].filter(b => b.offsetParent && /Lưu thay đổi/.test(b.textContent)).length")
            rep["save_button_after_load"] = btn()
            rep["rows"] = pg.evaluate("() => document.querySelectorAll('[data-pick]').length")
            pg.screenshot(path=str(OUT / "14-sau-nut-luu.png"))
            pg.click('[data-pick]'); pg.evaluate("() => [...document.querySelectorAll('button')].find(b => b.offsetParent && /Lưu thay đổi/.test(b.textContent)).click()")
            pg.wait_for_timeout(2500)
            pg.click('[data-go], .tn-row[href*="groups/"], a[href*="groups/"]') if False else None
            pg.goto(pg.url, wait_until="load") if False else None
            # mở lại nhóm vừa lưu rồi xoá (PF.confirm ngoài Telegram = window.confirm)
            pg.on("dialog", lambda d: d.accept())
            gid = [u for m, u, s in resp if m == "POST"]
            rep["created"] = gid
            rows = pg.evaluate("() => [...document.querySelectorAll('[href],[data-to],[data-go]')].map(e => e.getAttribute('href') || e.getAttribute('data-to') || e.getAttribute('data-go')).filter(x => /groups\/\d+/.test(x||''))")
            rep["group_links"] = rows
            if rows:
                pg.evaluate("(p) => { const e = [...document.querySelectorAll('[href],[data-to],[data-go]')].find(x => (x.getAttribute('href')||x.getAttribute('data-to')||x.getAttribute('data-go')) === p); e.click(); }", rows[0])
                pg.wait_for_timeout(3000)
                rep["picked_after_reopen"] = pg.evaluate("() => document.querySelectorAll('[data-pick]:checked').length")
                rep["save_button_reopen"] = btn()
                pg.click('[data-act="delete"]'); pg.wait_for_timeout(2500)
            pg.screenshot(path=str(OUT / "17-sau-xoa.png"))
            rep["responses"] = resp; rep["page_errors"] = errs
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=10)
    (OUT / "e2e.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rep, ensure_ascii=False))
main()
