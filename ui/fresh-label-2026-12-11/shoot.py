"""Mau nhan «xac nhan con trong N ngay truoc» tren /s/ (11/12). Chay: python -I shoot.py <worktree>"""
import os, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(sys.argv[1]); OUT = Path(__file__).resolve().parent; WORK = OUT / "work"; WORK.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = WORK / "demo.db"; PORT = 8193
if DB.exists(): DB.unlink()
os.environ["ADMIN_TELEGRAM_ID"] = "777"
import seed_demo
res = seed_demo.seed(str(DB), photo_dir=str(WORK / "photos"), quiet=True)
os.environ["BOT_DB_PATH"] = str(DB)
from db import settings as _st
_st.set("GROUPGATE_ENABLED", False, 777, path=str(DB))
tok = res["shares"]["K01"]
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(WORK / "logs"))
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=open(WORK / "server.log", "w"), stderr=subprocess.STDOUT)
end = time.time() + 120
while time.time() < end:
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0: break
    time.sleep(0.3)
T = {
 "vi": dict(today="Xác nhận còn trống hôm nay", yday="Xác nhận còn trống hôm qua", days="Xác nhận còn trống {n} ngày trước",
            stale="Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem.", unc="Chưa xác nhận", avail="Còn trống",
            chip="Còn trống · {n} ngày trước", chip0="Còn trống · hôm nay", chip1="Còn trống · hôm qua"),
 "en": dict(today="Confirmed available today", yday="Confirmed available yesterday", days="Confirmed available {n} days ago",
            stale="Last confirmed {n} days ago. Check with the agent before visiting.", unc="Unconfirmed", avail="Available",
            chip="Available · {n} days ago", chip0="Available · today", chip1="Available · yesterday"),
}
CSS = """
[data-renter] .fr{display:flex;align-items:center;gap:5px;margin-top:4px;font:500 12px/16px var(--f-body);color:var(--st-open-fg)}
[data-renter] .fr svg{width:14px;height:14px;flex:none;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
[data-renter] .fr--old{color:var(--st-attn-fg)}
[data-renter] .frd{display:flex;align-items:center;gap:6px;margin-top:10px;font:500 14px/20px var(--f-body);color:var(--st-open-fg)}
[data-renter] .frd svg{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
"""
CHECK = '<svg viewBox="0 0 24 24"><path d="M20 6 9 17l-5-5"/></svg>'
CLOCK = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
AGES = [0, 1, 6, 18]
def txt(t, n, key):
    if n == 0: return t["today"] if key == "line" else t["chip0"]
    if n == 1: return t["yday"] if key == "line" else t["chip1"]
    return (t["days"] if key == "line" else t["chip"]).replace("{n}", str(n))
JS_LIST = """([css, mode, items]) => {
 const st=document.createElement('style'); st.textContent=css; document.head.appendChild(st);
 const rows=[...document.querySelectorAll('#v-list .s2-lrow')];
 rows.forEach((r,i)=>{ const it=items[i%items.length]; const chip=r.querySelector('.chip');
   if(it.old){ chip.className='chip chip--attn'; chip.textContent=it.unc;
     if(mode==='A') chip.insertAdjacentHTML('beforebegin','<span class="fr fr--old">'+it.icon+'<span>'+it.line+'</span></span>'); }
   else if(mode==='A'){ chip.insertAdjacentHTML('beforebegin','<span class="fr">'+it.icon+'<span>'+it.line+'</span></span>'); }
   else { chip.textContent=it.chip; }
 });
}"""
JS_DET = """([css, it]) => {
 const st=document.createElement('style'); st.textContent=css; document.head.appendChild(st);
 const d=[...document.querySelectorAll('.detail')].find(x=>x.offsetParent!==null)||document.querySelector('.detail');
 const pr=d.querySelector('.s2-pr'); const host=pr.parentElement;
 const w=d.querySelector('.avail-warn'); if(w) w.remove();
 const chip=d.querySelector('.s2-ph__chip .chip');
 if(it.old){ chip.className='chip chip--attn'; chip.textContent=it.unc;
   host.insertAdjacentHTML('afterend','<div class="avail-warn">⚠️ '+it.stale+'</div>'); }
 else host.insertAdjacentHTML('afterend','<div class="frd">'+it.icon+'<span>'+it.line+'</span></div>');
}"""
def items(lang):
    t = T[lang]
    return [dict(old=n > 15, line=(t["stale"].split(".")[0].replace("{n}", str(n)) if n > 15 else txt(t, n, "line")),
                 chip=txt(t, n, "chip"), unc=t["unc"], icon=(CLOCK if n > 15 else CHECK),
                 stale=t["stale"].replace("{n}", str(n))) for n in AGES]
base = f"http://127.0.0.1:{PORT}"
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        def ctx(scheme):
            c = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, color_scheme=scheme)
            return c, c.new_page()
        for scheme, tag in (("light", "sang"), ("dark", "toi")):
            for lang in ("vi", "en"):
                if lang == "en" and scheme == "light": continue
                for mode, nm in (("0", "00-hien-tai"), ("A", "01-A-dong-rieng"), ("B", "02-B-gop-vao-chip")):
                    if lang == "en" and mode != "A": continue
                    c, pg = ctx(scheme)
                    pg.goto(f"{base}/s/{tok}?lang={lang}", wait_until="load"); pg.wait_for_timeout(900)
                    if mode != "0": pg.evaluate(JS_LIST, [CSS, mode, items(lang)])
                    el = pg.query_selector("#v-list .s2-rows") or pg.query_selector("#v-list")
                    el.scroll_into_view_if_needed(); pg.evaluate("window.scrollBy(0,-120)"); pg.wait_for_timeout(300)
                    pg.screenshot(path=str(OUT / f"{nm}-danh-sach-{lang}-{tag}.png")); c.close()
                for idx, nm in ((0, "03-chi-tiet-moi"), (3, "04-chi-tiet-qua-15-ngay")):
                    if lang == "en" and idx == 0 and scheme == "dark": pass
                    c, pg = ctx(scheme)
                    pg.goto(f"{base}/s/{tok}?lang={lang}", wait_until="load"); pg.wait_for_timeout(900)
                    pg.click("#v-list .s2-lrow >> nth=%d" % idx); pg.wait_for_timeout(700)
                    pg.evaluate(JS_DET, [CSS, items(lang)[idx]]); pg.wait_for_timeout(200)
                    pg.screenshot(path=str(OUT / f"{nm}-{lang}-{tag}.png")); c.close()
        b.close()
finally:
    srv.terminate()
print("done", tok)
