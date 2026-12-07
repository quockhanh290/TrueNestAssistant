"""SPONSOR1 07/12: chup 390x844 cac man dot 1 (nap credit 07/08/14a-d/15, Ho so 06, Quan tri 23) de dat canh mau
ui/mock-sponsor-2026-12-07/. Chay trong worktree: python .coord/sponsor1-shots/shoot.py
DB demo rieng (.coord/sponsor1-shots/demo.db), webapp cong 8098 WEBAPP_DEV=1, MG demo la admin cua DB demo."""
import os, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = HERE / "demo.db"; PORT = 8098; BROKER = 900000101
OUT = HERE / "anh"
FAKE_TG = (ROOT / ".coord" / "demo-data-2026-11-30" / "shoot.py").read_text(encoding="utf-8").split('FAKE_TG = """')[1].split('"""')[0]
ENV = None


def wait_port(port, timeout=40):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0: return True
        time.sleep(0.3)
    return False


def dbdo(code):
    """Chay mot doan Python tren DB demo trong tien trinh rieng (config doc BOT_DB_PATH luc import)."""
    pre = ("from unittest.mock import patch\nfrom core import config\nimport db\nfrom db import settings, sponsor_credit\n"
           "A=%d\ndef S(k,v):\n    with patch.object(config,'ADMIN_TELEGRAM_ID',A): settings.set(k,v,A)\n" % BROKER)
    r = subprocess.run([sys.executable, "-c", pre + code], cwd=str(ROOT), env=ENV, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit("dbdo loi: " + r.stderr[-800:])
    return r.stdout


def main():
    global ENV
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT.mkdir(exist_ok=True)
    import seed_demo
    if DB.exists(): DB.unlink()
    res = seed_demo.seed(str(DB), quiet=True)
    ENV = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"),
               ADMIN_TELEGRAM_ID=str(BROKER), PAYMENT_BANK="Ngân hàng MẪU 0000 0000 0000 CÔNG TY MẪU")
    dbdo("db.init_db()\nS('PAYMENT_BANK','Ngân hàng MẪU · 0000 0000 0000 · CÔNG TY MẪU')\nsponsor_credit.grant(A,7,actor='demo')")
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=ENV,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report = []
    try:
        if not wait_port(PORT): raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)

            def shot(name, path, scheme="light", route=None, wait=3000, after=None):
                ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                                         body=FAKE_TG.replace("%SCHEME%", scheme)))
                if route: route(ctx)
                ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
                page = ctx.new_page(); errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                page.on("console", lambda m: errs.append("console." + m.type + ": " + m.text) if m.type == "error" else None)
                page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, BROKER), wait_until="load")
                page.wait_for_timeout(wait)
                if after: after(page)
                page.screenshot(path=str(OUT / (name + ".png")))
                txt = page.evaluate("() => document.body.innerText.replace(/\\s+/g,' ').slice(0,300)")
                report.append("%s | loi=%s | %s" % (name, errs[:3], txt))
                ctx.close()

            # cong tac tat: 14b, Ho so van hien so du 7
            shot("14b-nap-dong-cong-tac-tat", "/credit")
            shot("06b-ho-so-cong-tac-tat", "/profile")
            dbdo("S('SPONSOR_ENABLED', True)")
            shot("06-ho-so-credit", "/profile")
            shot("07-nap-credit", "/credit")
            shot("15-nap-credit-toi", "/credit", scheme="dark")
            shot("07b-da-chon-anh", "/credit", after=lambda p: (p.set_input_files("input[type=file]", str(ROOT / "ui" / "mock-sponsor-2026-12-07" / "12-tin-bot-ops-duyet-tu-choi.png")), p.wait_for_timeout(800)))
            shot("14a-nap-dang-tai", "/credit", route=lambda c: c.route("**/api/credit**", lambda r: None), wait=1500)
            shot("14c-nap-loi-mang", "/credit", route=lambda c: c.route("**/api/credit**", lambda r: r.abort()))
            shot("14d-nap-het-phien-401", "/credit", route=lambda c: c.route("**/api/credit**", lambda r: r.fulfill(
                status=401, content_type="application/json", body='{"error":"unauthorized"}')))
            dbdo("sponsor_credit.create_topup(A, 50000, 10, 5000, sent_at=__import__('time').time())")
            shot("08-cho-duyet", "/credit")
            dbdo("S('PAYMENT_SAFE_MODE', True)")
            shot("14f-paysafe-co-pending-van-cho-duyet", "/credit")
            dbdo("t=sponsor_credit.pending_topup(A)\nsponsor_credit.decide_topup(t['id'],'reject',expected_sent_at=t['sent_at'],actor='demo')")
            shot("14e-nap-paysafe", "/credit")
            dbdo("S('PAYMENT_SAFE_MODE', False)")
            # trang Quan tri can initData that: lay dung JSON cua API tu ham may chu roi tra qua route
            js = dbdo("import json\nfrom webapp import api_admin\nb,c=api_admin.get_settings_api(A, True)\nprint(json.dumps(b, ensure_ascii=False))").strip().splitlines()[-1]
            adm = lambda c: c.route("**/api/admin/settings**", lambda r: r.fulfill(status=200, content_type="application/json", body=js))
            shot("23-quan-tri-tien-va-goi", "/admin/money", route=adm)
            shot("23b-quan-tri-pay", "/admin/pay", route=adm)
            shot("23c-quan-tri-tien-va-goi-toi", "/admin/money", scheme="dark", route=adm)
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=10)
    (HERE / "report.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
