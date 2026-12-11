"""Mau /kho nhan tuoi xac nhan (11/12): chup trang /kho THAT (seed demo) roi chen dong moi bang DOM. Khong sua code.
python -I shoot_mock.py <worktree> <workdir>"""
import os, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(sys.argv[1]); WORK = Path(sys.argv[2]); WORK.mkdir(parents=True, exist_ok=True)
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = WORK / "demo.db"; PORT = 8196
if DB.exists(): DB.unlink()
os.environ["ADMIN_TELEGRAM_ID"] = "777"
import seed_demo
res = seed_demo.seed(str(DB), photo_dir=str(WORK / "photos"), quiet=True)
os.environ["BOT_DB_PATH"] = str(DB)
from db import settings as st
st.set("GROUPGATE_ENABLED", False, 777, path=str(DB))
st.set("RENTER_STOCK_ENABLED", True, 777, path=str(DB))
st.set("AVAIL_ENABLED", True, 777, path=str(DB))
env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
           TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(WORK / "logs"))
srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                       stdout=open(WORK / "server.log", "w"), stderr=subprocess.STDOUT)
end = time.time() + 120
while time.time() < end:
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0: break
    time.sleep(0.3)
base = f"http://127.0.0.1:{PORT}"
T = {"vi": {"today": "Xác nhận còn trống hôm nay", "yday": "Xác nhận còn trống hôm qua", "days": "Xác nhận còn trống {n} ngày trước",
            "last": "Xác nhận lần cuối {n} ngày trước", "stale": "⚠️ Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem."},
     "en": {"today": "Confirmed available today", "yday": "Confirmed available yesterday", "days": "Confirmed available {n} days ago",
            "last": "Last confirmed {n} days ago", "stale": "⚠️ Last confirmed {n} days ago. Check with the agent before visiting."}}
TICK = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>'
CLOCK = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
CSS = (".mfr{display:flex;align-items:center;gap:4px;margin-top:3px;font:500 12px var(--f-ui);color:var(--b-open)}"
       ".mfr.old{color:var(--b-soon)} .mfr svg{flex:none}"
       ".mfrd{display:flex;align-items:center;gap:6px;margin:10px 0 0;font:500 13px var(--f-ui);color:var(--b-open)}"
       ".mwarn{margin:10px 0 0;padding:10px 12px;border-radius:10px;background:var(--st-soon-soft);color:var(--b-soon);font:500 13px/1.45 var(--f-ui)}")
def text(lang, d):
    t = T[lang]
    return (t["last"] if d > 15 else t["today"] if d == 0 else t["yday"] if d == 1 else t["days"]).replace("{n}", str(d))
INJECT_LIST = """([css, items]) => { const s=document.createElement('style'); s.textContent=css; document.head.appendChild(s);
  const rows=[...document.querySelectorAll('.row .tx, .kcard .kbd')];
  rows.forEach((tx,i)=>{ const it=items[i%items.length]; const el=document.createElement('div'); el.className='mfr'+(it.old?' old':''); el.innerHTML=it.icon+'<span>'+it.text+'</span>';
    const anchor=tx.querySelector('.l3')||tx.querySelector('.kfacts'); anchor.after(el); });
  document.querySelectorAll('.upd,.kdate').forEach(x=>x.remove()); return rows.length; }"""
INJECT_DETAIL = """([css, html]) => { const s=document.createElement('style'); s.textContent=css; document.head.appendChild(s);
  const b=document.querySelector('.badges'); const el=document.createElement('div'); el.innerHTML=html; b.after(el.firstChild); return !!b; }"""
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        for scheme, tag in (("light", "sang"), ("dark", "toi")):
            for lang in ("vi", "en"):
                if lang == "en" and scheme == "light": continue
                items = [{"text": text(lang, d), "old": d > 15, "icon": CLOCK if d > 15 else TICK} for d in (0, 1, 6, 16, 3, 9)]
                cx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=scheme)
                pg = cx.new_page()
                pg.goto(f"{base}/kho/?lang={lang}".replace("/kho/?", "/kho?"), wait_until="load"); pg.wait_for_timeout(1500)
                pg.screenshot(path=str(OUT / f"00-hien-tai-trang-chinh-{lang}-{tag}.png"))
                n = pg.evaluate(INJECT_LIST, [CSS, items]); pg.wait_for_timeout(200)
                pg.screenshot(path=str(OUT / f"01-trang-chinh-{lang}-{tag}.png"))
                pg.goto(f"{base}/kho?view=list&lang={lang}", wait_until="load"); pg.wait_for_timeout(1500)
                pg.screenshot(path=str(OUT / f"00-hien-tai-danh-sach-{lang}-{tag}.png"))
                pg.evaluate(INJECT_LIST, [CSS, items]); pg.wait_for_timeout(200)
                pg.screenshot(path=str(OUT / f"02-danh-sach-{lang}-{tag}.png"))
                first = pg.query_selector("[data-act=open]")
                if first:
                    first.click(); pg.wait_for_timeout(1200)
                    pg.screenshot(path=str(OUT / f"00-hien-tai-chi-tiet-{lang}-{tag}.png"))
                    snap = pg.content()
                    for d, name in ((6, "moi"), (16, "qua-15-ngay")):
                        html = (f'<div class="mfrd">{TICK}<span>{text(lang, d)}</span></div>' if d <= 15
                                else f'<div class="mwarn">{T[lang]["stale"].replace("{n}", str(d))}</div>')
                        pg.evaluate("document.querySelectorAll('.mfrd,.mwarn').forEach(x=>x.remove())")
                        pg.evaluate(INJECT_DETAIL, [CSS, html]); pg.wait_for_timeout(200)
                        pg.screenshot(path=str(OUT / f"03-chi-tiet-{name}-{lang}-{tag}.png"))
                print(lang, tag, "rows", n)
                cx.close()
        b.close()
finally:
    srv.terminate()
