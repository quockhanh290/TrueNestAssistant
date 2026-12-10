"""LANDING-EN 10/12/2026: chup 3 anh hero landing (f1 trang chinh, f2 trang khach /s/, f3 Can hop khach) bang mini app THAT
tu ma o cay hien tai (ROOT = goc worktree), du lieu seed_demo.
  python hero_shoot.py en f1 f2 f3     (mac dinh: lang=en, ca ba)   |   python hero_shoot.py vi f1
Ra OUT/<f>-<lang>-<light|dark>.png, 440x970 @1.5 = 660x1455, day 22px + thanh home indicator (cung khuon hero_f2/f3_shoot.py cu).
Ngon ngu mini app: localStorage tn3.lang; /s/ dung ?lang=. Khong ghi vao repo ngoai file nay."""
import os, sys, socket, subprocess, time, random
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
os.environ["GROUPGATE_ENABLED"] = "false"
import seed_demo
from playwright.sync_api import sync_playwright
LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
WHAT = sys.argv[2:] or ["f1", "f2", "f3"]
OUTD = Path(os.environ.get("HERO_OUT", str(ROOT / "ui" / "landing-en-2026-12-10" / "kiem" / "hero"))); OUTD.mkdir(parents=True, exist_ok=True)
WORK = OUTD / "work"; WORK.mkdir(exist_ok=True)
DB = WORK / ("demo-%d.db" % random.randint(1, 10**6))
res = seed_demo.seed(str(DB), quiet=True)
ids, tok = res["ids"], res["shares"]["K01"]
PORT = random.randint(8200, 8900)
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(WORK / "logs"), GROUPGATE_ENABLED="false")
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
FAKE = ("""(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'android',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:22,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:970,viewportStableHeight:970,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();""")
IND = """(()=>{const d=document.createElement('div');d.style.cssText='position:fixed;left:50%;bottom:15px;width:134px;height:4px;margin-left:-67px;border-radius:3px;background:__C__;z-index:99999;pointer-events:none';document.body.appendChild(d)})()"""
PICK = {"en": "Pick the best 3", "vi": "Chọn 3 căn hợp nhất"}[LANG]
Q = "?demo=1&broker_id=900000101#tgWebAppData=x&tgWebAppVersion=8.0"
try:
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORT)) == 0:
                break
        time.sleep(.3)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for scheme in ("light", "dark"):
            ind = IND.replace("__C__", "#b9b5ad" if scheme == "light" else "#6c6760")
            for f in WHAT:
                ctx = b.new_context(viewport={"width": 440, "height": 970}, device_scale_factor=1.5, is_mobile=True, has_touch=True, color_scheme=scheme)
                ctx.route("**/telegram-web-app.js", lambda r, *_, sc=scheme: r.fulfill(status=200, content_type="application/javascript", body=FAKE.replace("%SCHEME%", sc)))
                ctx.add_init_script("localStorage.setItem('tn3.palette','cl');localStorage.setItem('tn3.lang','%s');" % LANG)
                pg = ctx.new_page()
                if f == "f1":
                    pg.goto("http://127.0.0.1:%d/v3/%s" % (PORT, Q), wait_until="domcontentloaded", timeout=90000)
                    pg.wait_for_timeout(3000)
                elif f == "f3":
                    pg.goto("http://127.0.0.1:%d/v3/clients/%s/matches%s" % (PORT, ids["K01"], Q), wait_until="domcontentloaded", timeout=90000)
                    pg.wait_for_timeout(2500)
                    pg.get_by_text(PICK).first.click(); pg.wait_for_timeout(1200)
                elif f == "f2":
                    pg.goto("http://127.0.0.1:%d/s/%s?lang=%s" % (PORT, tok, LANG), wait_until="load")
                    pg.wait_for_timeout(1500)
                    pg.add_style_tag(content=":root{--safe-bottom:22px}")
                    pg.get_by_text("Sea Breeze Tower").first.click(); pg.wait_for_timeout(800)
                    sea = pg.evaluate("""() => { const e = Array.from(document.querySelectorAll('.bk2-bm[data-bm]')).find(x => {
                        const r = x.getBoundingClientRect(); return r.width > 0 && r.top > 0 && r.top < 400; }); return e ? e.dataset.bm : null; }""")
                    pg.evaluate("() => { const b = document.querySelector('[data-go=\"list\"]'); if (b) b.click(); }"); pg.wait_for_timeout(600)
                    allids = pg.evaluate("() => Array.from(new Set(Array.from(document.querySelectorAll('[data-bm]')).map(e => e.dataset.bm)))")
                    for i in [x for x in allids if x != sea][:2]:
                        pg.evaluate("""(id) => { const es = Array.from(document.querySelectorAll('[data-bm="'+id+'"]')).filter(e => e.getBoundingClientRect().width > 0); es[0].click(); }""", i)
                        pg.wait_for_timeout(300)
                    pg.get_by_text("Sea Breeze Tower").first.click(); pg.wait_for_timeout(1500)
                pg.evaluate(ind)
                fn = OUTD / ("%s-%s-%s.png" % (f, LANG, scheme)); pg.screenshot(path=str(fn))
                print(fn.name, pg.evaluate("document.body.innerText.slice(0,260)").replace("\n", " | "))
                ctx.close()
        b.close()
finally:
    srv.terminate()
