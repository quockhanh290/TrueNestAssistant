"""VWSKEL 04/12: chup 390px man Lich xem v3 luc dang tai (API giu treo) va sau khi tai, ghi loi JS.
Chay trong worktree: python .coord/vwskel-2026-12-04/shoot.py <hau-to-anh>
DB demo rieng (.coord/vwskel-2026-12-04/demo.db), webapp cong 8097 WEBAPP_DEV=1."""
import os, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = HERE / "demo.db"; PORT = 8097; BROKER = 900000101
FAKE_TG = (ROOT / ".coord" / "demo-data-2026-11-30" / "shoot.py").read_text(encoding="utf-8").split('FAKE_TG = """')[1].split('"""')[0]

def wait_port(port, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0: return True
        time.sleep(0.3)
    return False

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    suffix = sys.argv[1] if len(sys.argv) > 1 else "truoc"
    import seed_demo
    if DB.exists(): DB.unlink()
    res = seed_demo.seed(str(DB), quiet=True)
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(PORT): raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)
            for mode in ("load", "data"):
                ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", "light")))
                if mode == "load":
                    ctx.route("**/api/viewings**", lambda r: None)   # giu treo: man dung o trang thai dang tai
                ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
                page = ctx.new_page(); errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.on("console", lambda m: errs.append("console." + m.type + ": " + m.text) if m.type in ("error", "warning") else None)
                page.goto("%s/v3/viewings?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, BROKER), wait_until="load")
                page.wait_for_timeout(3500)
                page.screenshot(path=str(HERE / ("lich-xem-%s-%s.png" % (mode, suffix))))
                info = page.evaluate("""() => { const l = document.querySelector('[data-list]'); const sk = l && l.querySelector('.tn-skb');
                  const card = l && l.querySelector('[role=status] .v3-vw'); const r = (e) => e ? e.getBoundingClientRect() : null;
                  return { skel: !!sk, rows: l ? l.querySelectorAll('[data-viewing]').length : -1,
                    card: card ? [...card.children].map(c => { const b = r(c); return [c.className, Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)]; }) : null }; }""")
                print(mode, info, errs[:5])
                ctx.close()
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=10)

if __name__ == "__main__":
    main()
