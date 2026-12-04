"""Đo phương án câu ngắn: thay chữ vào dòng thật trên màn Cài đặt › Trang kho, đếm số dòng ở 390/360px, vi/en."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import shoot as S
from playwright.sync_api import sync_playwright
VAL = {"vi": ["Chưa xác minh", "Đã xác minh", "Chưa", "Rồi", "Xong", "Chưa có", "Đã có"],
       "en": ["Not verified", "Verified", "Not yet", "Done", "None", "Yes"]}
SUB_ROWS = {"vi": ["Theo username Telegram của chị", "Theo username Telegram", "Là username Telegram của chị", "Username Telegram của chị"],
            "en": ["Your Telegram username", "Follows your Telegram username"]}
def main():
    if S.DB.exists(): S.DB.unlink()
    import seed_demo
    res = seed_demo.seed(str(S.DB), quiet=True)
    env = dict(os.environ, BOT_DB_PATH=str(S.DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(S.PORT), TELEGRAM_BOT_TOKEN="", BOT_TOKEN="")
    srv = subprocess.Popen([sys.executable, str(S.ROOT / "webapp" / "server.py")], cwd=str(S.ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    out = {}
    try:
        S.wait_port(S.PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)
            for lang in ("vi", "en"):
                for w in (390, 360):
                    ctx = br.new_context(viewport={"width": w, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                    ctx.route("**/telegram-web-app.js", lambda r, *_: r.fulfill(status=200, content_type="application/javascript", body=S.FAKE_TG.replace("%SCHEME%", "light")))
                    ctx.add_init_script("localStorage.setItem('tn3.palette','cl');" + ("localStorage.setItem('tn3.lang','en');" if lang == "en" else ""))
                    pg = ctx.new_page()
                    pg.goto("http://127.0.0.1:%d/v3/settings/kho?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (S.PORT, S.BROKER), wait_until="load")
                    pg.wait_for_timeout(4000)
                    r = pg.evaluate("""([vals, subs]) => {
                      const lines = e => Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight));
                      const vrow = document.querySelector('[data-act=verify]'), v = vrow.querySelector('.tn-row__val'), vs = vrow.querySelector('.tn-row__sub');
                      const res = {val: {}, sub: {}}; const v0 = v.textContent;
                      for (const t of vals) { v.textContent = t; res.val[t] = {val_lines: lines(v), sub_lines: lines(vs), px: Math.round(v.getBoundingClientRect().width)}; }
                      v.textContent = v0;
                      const nrow = [...document.querySelectorAll('.tn-row')].find(x => /Tên trang|Page name/.test(x.textContent)), s = nrow.querySelector('.tn-row__sub');
                      const lb = nrow.querySelector('.tn-row__lb'); const val = document.createElement('span'); val.className = 'tn-row__val'; val.textContent = 'demo_mg_yen';
                      for (const withSlug of [false, true]) { if (withSlug) lb.after(val);
                        for (const t of subs) { s.textContent = t.replace('chị', 'chị'); res.sub[(withSlug ? '+slug: ' : '') + t] = lines(s); } }
                      return res; }""", [VAL[lang], SUB_ROWS[lang]])
                    out["%s-%d" % (lang, w)] = r
                    ctx.close()
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=10)
    (S.HERE / "probe_val.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
main()
