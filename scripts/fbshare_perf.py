"""FBSHARE 11/12: do thoi gian mo man Bai dang + API, truoc/sau. Dung: python -X utf8 perf_post.py <repo> <label> [on]"""
import json
import os
import pathlib
import statistics
import sys
import tempfile
import threading
import time
import urllib.request
import uuid

REPO = pathlib.Path(sys.argv[1]).resolve()
LABEL = sys.argv[2]
SWITCH_ON = len(sys.argv) > 3 and sys.argv[3] == "on"
_tmp = tempfile.mkdtemp(prefix="perf_post_")
os.environ["BOT_DB_PATH"] = os.path.join(_tmp, "s.db")
os.environ["PHOTO_DIR"] = os.path.join(_tmp, "photos")
os.environ["GROUPGATE_ENABLED"] = "0"
os.chdir(REPO)
for p in (REPO, REPO / "webapp"):
    sys.path.insert(0, str(p))
from core import config  # noqa: E402
assert os.path.abspath(config.DB_PATH).startswith(os.path.abspath(_tmp))
import db  # noqa: E402
import server  # noqa: E402
from media import photos  # noqa: E402
from db import settings  # noqa: E402
server.DEV_MODE = True
server.BOT_TOKEN = "123456:perf"
UID = 7301
if SWITCH_ON:
    real = settings.get
    settings.get = lambda k, path=None: str(UID) if k == "POSTSHARE_BROKERS" else real(k, path)
FAKE_TG = (REPO / "ui/namebar-2026-12-11/shoot.py").read_text(encoding="utf-8").split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
db.init_db()
os.makedirs(photos.get_photo_dir(), exist_ok=True)
db.get_or_create_broker(UID, "perf", "Nguyễn Văn A")
db.update_broker(UID, display_name="Nguyễn Văn A", phone="0905123456", status="active")
SRC = [REPO / "ui/mock-dupcompare-2026-11-12/img/3137fef3_0.jpg", REPO / "ui/mock-dupcompare-2026-11-12/img/fa57ae3f_0.jpg"]
lid = db.create_listing(UID, status="submitted", raw_text="Azura 2PN", missing_fields=[], parsed={
    "district": "Sơn Trà", "building_name": "Azura", "bedrooms": 2.0, "price_vnd": 12_500_000, "property_type": "apartment"})
for k in range(6):
    name = uuid.uuid4().hex + ".jpg"
    (pathlib.Path(photos.get_photo_dir()) / name).write_bytes(SRC[k % 2].read_bytes())
    db.add_photo_url(lid, "/media/" + name)
db.save_post(lid, "Cho thuê căn hộ Azura 2PN, Sơn Trà. Giá 12,5 triệu/tháng.\n" * 8, "vi")
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
q = "?demo=1&broker_id=%d" % UID


def pct(xs):
    xs = sorted(xs)
    return {"n": len(xs), "p50": round(statistics.median(xs), 1), "p95": round(xs[max(0, int(round(0.95 * len(xs))) - 1)], 1)}


out = {"label": LABEL, "switch_on": SWITCH_ON}
for name, path in (("api_post", f"/api/post/{lid}{q}&lang=vi"), ("api_listing", f"/api/listing/{lid}{q}")):
    urllib.request.urlopen(base + path).read()
    ts = []
    for _ in range(30):
        t = time.perf_counter()
        urllib.request.urlopen(base + path).read()
        ts.append((time.perf_counter() - t) * 1000)
    out[name] = pct(ts)

from playwright.sync_api import sync_playwright  # noqa: E402
with sync_playwright() as pw:
    br = pw.chromium.launch()
    ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    photo_reqs = []
    ctx.on("request", lambda r: photo_reqs.append(r.url) if ("/api/namedphoto/" in r.url or "/api/sharephoto/" in r.url) else None)
    url = base + f"/v3/listings/{lid}/post" + q + "#tgWebAppData=x&tgWebAppVersion=8.0"
    pg = ctx.new_page()
    pg.on("console", lambda m: print("CONSOLE", m.type, m.text[:300], file=sys.stderr))
    pg.on("pageerror", lambda e: print("PAGEERR", str(e)[:400], file=sys.stderr))
    pg.on("response", lambda r: print("RESP", r.status, r.url[-90:], file=sys.stderr) if r.status >= 400 else None)
    pg.goto(url, wait_until="domcontentloaded")
    if os.environ.get("DEBUG_ONLY"):
        pg.wait_for_timeout(6000); print(pg.inner_text("body")[:600], file=sys.stderr); sys.exit(0)
    pg.wait_for_selector("[data-post-text]", timeout=20000)  # warm
    ts, bytes_ = [], []
    for _ in range(25):
        pg = ctx.new_page()
        t = time.perf_counter()
        pg.goto(url, wait_until="domcontentloaded")
        pg.wait_for_selector("[data-post-text]", timeout=20000)
        ts.append((time.perf_counter() - t) * 1000)
        pg.wait_for_timeout(1500)   # cho moi viec chay nen sau khi hien (tai anh neu co)
        pg.close()
    out["screen_open_to_post_text"] = pct(ts)
    out["photo_requests_during_25_opens"] = len(photo_reqs)
    br.close()
print(json.dumps(out, ensure_ascii=False))
