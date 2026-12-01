"""Chup lai man mini app moi gioi (mg-*) tu bo demo (scripts/dev/seed_demo.py). Thu/do: python shoot_app_more.py probe
Ra: app_shots/more/<ten>[-toi].jpg 600x1298. Khong sua ma san pham."""
import io, os, sys, tempfile, threading, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="more"), "demo.db"), quiet=True)
import server
from PIL import Image
from playwright.sync_api import sync_playwright
server.DEV_MODE = True
BROKER = 900000101
W, H = 390, 844
OUT = Path(__file__).resolve().parent / "app_shots" / "more"; OUT.mkdir(parents=True, exist_ok=True)
src = (Path(__file__).parent / "shoot_app_b1.py").read_text(encoding="utf-8")
FAKE_TG = src.split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
if len(sys.argv) > 1 and sys.argv[1] == "stale":   # 2 can Son Tra 2PN (ngoai L01) qua 60 ngay chua xac nhan - chi trong DB chup tam
    import sqlite3, time, db as _db
    cn = sqlite3.connect(os.environ["BOT_DB_PATH"]); n = 0
    for (lid,) in cn.execute("SELECT id FROM tg_listings WHERE broker_id = ?", (BROKER,)).fetchall():
        p = _db.get_listing(lid)["parsed"]
        if lid != res["ids"]["L01"] and p.get("district") == "Sơn Trà" and p.get("bedrooms") == 2 and 11_000_000 <= (p.get("price_vnd") or 0) <= 18_000_000:
            cn.execute("UPDATE tg_listings SET confirmed_at = ? WHERE id = ?", (int(time.time()) - 75 * 86400, lid)); n += 1
    cn.commit(); cn.close(); print("stale", n)
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]

def ctx_for(br, scheme):
    c = br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True, device_scale_factor=600 / 390, color_scheme=scheme)
    c.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", scheme)))
    return c

def goto(pg, path):
    sep = "&" if "?" in path else "?"
    pg.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, BROKER), wait_until="domcontentloaded")
    pg.wait_for_timeout(2200)

def save(pg, name, scheme):
    im = Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").resize((600, 1298), Image.LANCZOS)
    im.save(OUT / (name + ("-toi" if scheme == "dark" else "") + ".jpg"), "JPEG", quality=80); print("ok", name, scheme)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "shoot"
    with sync_playwright() as p:
        br = p.chromium.launch()
        if mode == "probe":
            ctx = ctx_for(br, "light"); pg = ctx.new_page()
            for k in sorted(k for k in res["ids"] if k.startswith("K")):
                goto(pg, "/clients/%s/matches" % res["ids"][k])
                t = pg.evaluate("document.body.innerText").replace("\n", " | ")
                print(k, t[:330]); print()
        else:
            for scheme in ("light", "dark"):
                ctx = ctx_for(br, scheme); pg = ctx.new_page()
                if mode == "stale":
                    goto(pg, "/clients/%s/matches" % res["ids"]["K01"]); save(pg, "mg-het-han", scheme)
                    pg.get_by_text("Hiện cả căn cũ").first.click(); pg.wait_for_timeout(1500); save(pg, "mg-het-han-bat", scheme)
                else:
                    goto(pg, "/clients/%s/matches" % res["ids"]["K01"]); save(pg, "mg-khop", scheme)
                    goto(pg, "/clients/%s/matches" % res["ids"]["K10"]); save(pg, "mg-dang-tim", scheme)
                ctx.close()
        br.close()
