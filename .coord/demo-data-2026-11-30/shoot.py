"""Chụp 390x844 các màn chính của mini app v3 + trang /s/ trên DB demo (scripts/dev/seed_demo.py).

Chạy (trong worktree):  python .coord/demo-data-2026-11-30/shoot.py
Gieo lại DB demo, bật webapp ở cổng 8093 (WEBAPP_DEV=1, chỉ máy này), chụp sáng + tối bộ màu cl vào shots/.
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
DB = HERE / "demo.db"
OUT = HERE / "shots"
PORT = int(os.environ.get("DEMO_PORT", "8093"))
BROKER = 900000101

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:844,viewportStableHeight:844,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""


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
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    import seed_demo
    res = seed_demo.seed(str(DB), quiet=True)
    ids, shares = res["ids"], res["shares"]
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not wait_port(PORT):
            raise SystemExit("webapp không lên ở cổng %d" % PORT)
        base = "http://127.0.0.1:%d" % PORT
        screens = [
            ("01-trang-chinh", "/", None, False),
            ("02-quan-ly-can-chat", "/listings", "chat", False),
            ("03-quan-ly-can-dense", "/listings", "dense", False),
            ("04-quan-ly-can-luoi", "/listings", "luoi", False),
            ("05-quan-ly-can-anh", "/listings", "anh", False),
            ("06-chi-tiet-can", "/listings/%s" % ids["L01"], None, True),
            ("07-chi-tiet-biet-thu", "/listings/%s" % ids["L06"], None, True),
            ("08-quan-ly-khach", "/clients", None, False),
            ("09-chi-tiet-khach", "/clients/%s" % ids["K01"], None, True),
            ("10-can-hop-voi-khach", "/clients/%s/matches" % ids["K01"], None, False),
            ("11-lich-xem", "/viewings", None, False),
            ("12-dashboard", "/dashboard", None, True),
            ("13-khach-hop-voi-can", "/listings/%s/clients" % ids["L07"], None, False),
            ("14-deals", "/deals", None, False),
        ]
        OUT.mkdir(parents=True, exist_ok=True)
        report = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for scheme in ("light", "dark"):
                tag = "sang" if scheme == "light" else "toi"
                for name, path, layout, full in screens:
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                              is_mobile=True, has_touch=True, color_scheme=scheme)
                    ctx.route("**/telegram-web-app.js", lambda r, *_, s=scheme: r.fulfill(
                        status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", s)))
                    init = "localStorage.setItem('tn3.palette','cl');"
                    if layout:
                        init += "localStorage.setItem('tn3.list','%s');" % layout
                    ctx.add_init_script(init)
                    page = ctx.new_page()
                    errors = []
                    page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                    bad = []
                    page.on("response", lambda r, bad=bad: bad.append("%s %s" % (r.status, r.url.split("?")[0]))
                            if r.status >= 400 else None)
                    sep = "&" if "?" in path else "?"
                    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, sep, BROKER),
                              wait_until="load")
                    page.wait_for_timeout(2200)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    if full:
                        page.screenshot(path=str(OUT / ("%s-%s-full.png" % (name, tag))), full_page=True)
                    imgs = page.evaluate("Array.from(document.images).filter(i=>i.complete&&i.naturalWidth===0).map(i=>i.src)")
                    gaps = page.evaluate("""(() => { const t = document.body.innerText;
                        const m = t.match(/(Chưa có|Chưa rõ|Chưa có giao dịch|undefined|NaN|null).{0,40}/g) || [];
                        return {missing_el: document.querySelectorAll('.is-missing').length, texts: m.slice(0, 8)}; })()""")
                    report.append({"shot": name, "scheme": tag, "page_errors": errors, "http_errors": bad, "broken_imgs": imgs,
                                   "gaps": gaps})
                    ctx.close()
                # Trang chia sẻ công khai cho khách (/s/<token>), tiếng Anh và tiếng Việt.
                for name, tok in (("20-trang-chia-se-en", shares["K01"]), ("21-trang-chia-se-vi", shares["K06"])):
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                              is_mobile=True, has_touch=True, color_scheme=scheme)
                    page = ctx.new_page()
                    bad = []
                    page.on("response", lambda r, bad=bad: bad.append("%s %s" % (r.status, r.url.split("?")[0]))
                            if r.status >= 400 else None)
                    page.goto("%s/s/%s" % (base, tok), wait_until="load")
                    page.wait_for_timeout(2200)
                    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, tag))))
                    page.screenshot(path=str(OUT / ("%s-%s-full.png" % (name, tag))), full_page=True)
                    report.append({"shot": name, "scheme": tag, "http_errors": bad})
                    ctx.close()
            browser.close()
        (HERE / "shots-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        problems = [r for r in report if r.get("page_errors") or r.get("http_errors") or r.get("broken_imgs")
                    or (r.get("gaps") or {}).get("missing_el") or (r.get("gaps") or {}).get("texts")]
        print("shots: %d, có vấn đề: %d" % (len(report), len(problems)))
        for r in problems:
            print(json.dumps(r, ensure_ascii=False))
    finally:
        srv.terminate()
        srv.wait(timeout=10)


if __name__ == "__main__":
    main()
