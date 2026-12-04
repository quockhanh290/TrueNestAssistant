"""VWSKEL 04/12: quet moi route v3 o 390px voi /api/ giu treo; do cac thanh skeleton cham/chong nhau.
Chay: python .coord/vwskel-2026-12-04/sweep.py <hau-to>  (DB demo rieng, cong 8098 WEBAPP_DEV=1). In JSON tung route bi canh bao."""
import json, os, re, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts" / "dev"))
DB = HERE / "sweep.db"; PORT = 8098; BROKER = 900000101
FAKE_TG = (ROOT / ".coord" / "demo-data-2026-11-30" / "shoot.py").read_text(encoding="utf-8").split('FAKE_TG = """')[1].split('"""')[0]
JS = """() => {
  const leaf = e => e.matches('.tn-skb,.skel,.tn-sk,[class*="skel"],[class*="__sk"]') && !e.querySelector('.tn-skb,.skel,.tn-sk');
  const out = [];
  document.querySelectorAll('[role=status]').forEach((st, si) => {
    const bars = [...st.querySelectorAll('*')].filter(leaf).map(e => { const b = e.getBoundingClientRect();
      return {c: (e.className||'').toString().slice(0,30), x: b.left, y: b.top, r: b.right, b: b.bottom, w: b.width, h: b.height}; }).filter(b => b.w > 0 && b.h > 0);
    for (let i = 0; i < bars.length; i++) for (let j = i + 1; j < bars.length; j++) {
      const a = bars[i], c = bars[j];
      const ox = Math.min(a.r, c.r) - Math.max(a.x, c.x), oy = Math.min(a.b, c.b) - Math.max(a.y, c.y);
      if (ox > 4 && oy > -2) out.push({st: si, a: [a.c, Math.round(a.x), Math.round(a.y), Math.round(a.w), Math.round(a.h)], b: [c.c, Math.round(c.x), Math.round(c.y), Math.round(c.w), Math.round(c.h)], gap: Math.round(-oy)});
    }
  });
  return {n: document.querySelectorAll('[role=status]').length, hits: out.slice(0, 6), total: out.length};
}"""

def wait_port(p, t=40):
    end = time.time() + t
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) == 0: return True
        time.sleep(0.3)

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    suffix = sys.argv[1] if len(sys.argv) > 1 else "truoc"
    shots = HERE / ("sweep-" + suffix); shots.mkdir(exist_ok=True)
    routes = set()
    for f in (ROOT / "webapp/static/v3").glob("*.js"):
        routes |= set(re.findall(r"App\.route\('([^']+)'", f.read_text(encoding="utf-8")))
    routes = sorted(p for p in (re.sub(r":[a-z]+", "1", r) for r in routes) if not os.environ.get("ONLY") or p in os.environ["ONLY"].split(","))
    import seed_demo
    if DB.exists(): DB.unlink()
    res = seed_demo.seed(str(DB), quiet=True)
    env = dict(os.environ, BOT_DB_PATH=str(DB), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(PORT),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(HERE / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report = {}
    try:
        if not wait_port(PORT): raise SystemExit("webapp khong len")
        base = "http://127.0.0.1:%d" % PORT
        with sync_playwright() as pw:
            br = pw.chromium.launch(headless=True)
            for path in routes:
                ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
                ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", "light")))
                ctx.route("**/api/**", lambda r: None)
                ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
                page = ctx.new_page()
                try:
                    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, BROKER), wait_until="load", timeout=15000)
                    page.wait_for_timeout(1500)
                    r = page.evaluate(JS)
                    report[path] = r
                    if r["total"]:
                        page.screenshot(path=str(shots / ((path.strip("/").replace("/", "_") or "hub") + ".png")))
                except Exception as e:
                    report[path] = {"err": str(e)[:120]}
                ctx.close()
            br.close()
    finally:
        srv.terminate(); srv.wait(timeout=10)
    (HERE / ("sweep-%s.json" % suffix)).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    nost = [p for p, r in report.items() if r.get("n") == 0]
    print("routes", len(report), "co skeleton", sum(1 for r in report.values() if r.get("n")), "khong skeleton", len(nost))
    for p, r in report.items():
        if r.get("total") or r.get("err"): print(p, json.dumps(r, ensure_ascii=False))

if __name__ == "__main__":
    main()
