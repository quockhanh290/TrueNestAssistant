"""CXTHUMB 390px screenshots (light + dark): list, a photo-hold detail, a broken-photo row. Temp DB, random port."""
import json, os, shutil, sys, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / ".coord" / "cxthumb" / "shots"
RUN = SHOTS / "run"
shutil.rmtree(RUN, ignore_errors=True); RUN.mkdir(parents=True)
os.environ.update(BOT_DB_PATH=str(RUN / "cx.db"), PYTHONUTF8="1", LISTING_AI="0")
sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(ROOT / "tests" / "acceptance" / "canxem"), str(ROOT / "tests" / "acceptance" / "admincfg")]
from pytest import MonkeyPatch  # noqa: E402
from cx_harness import Harness, OWNER  # noqa: E402
from admincfg_harness import sign_init_data  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "admincfg"))
import admincfg_harness as ah  # noqa: E402
exec(compile(open(ROOT / ".coord/admincfg/capture_admin.py", encoding="utf-8").read().split('STUB = """')[1].split('"""')[0].join(['STUB = """', '"""']), "stub", "exec"))

TOKEN = "777001:CXTHUMB-SHOTS"
IMG = Path("D:/TrueNest/TrueNestAssistant/UI/mock-polish-2026-11-04/img")
PICS = sorted(IMG.glob("p*.jpg"))
def pic(fid):
    return PICS[sum(map(ord, fid)) % len(PICS)].read_bytes()

mp = MonkeyPatch()
import photos  # noqa: E402
h = Harness(mp, RUN)
import webapp.server as server  # noqa: E402
mp.setattr(server, "BOT_TOKEN", TOKEN); mp.setattr(server, "DEV_MODE", False)
mp.setattr(photos, "_get_file_path", lambda fid, tok, *a, **k: None if fid.startswith("broken") else f"photos/{fid}.jpg")
mp.setattr(photos, "_download_file", lambda fp, tok, *a, **k: pic(fp.rsplit("/", 1)[-1][:-4]))
srv = server.Server(("127.0.0.1", 0), server.Handler); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
import db  # noqa: E402
ph = h.kept_photos(photos=("aa1", "ab2", "ac3"))
h.kept_text(photos=("hh1", "hh2"))
h.choice_hold(photos=("st1",))
h.kept_photos(photos=("broken1",))
db.create_listing(OWNER, status="draft", parsed={"price_vnd": 9000000, "district": "Hải Châu", "bedrooms": 1}, raw_text="Cho thuê " + "x" * 60, photo_file_ids=["dr1"])
h.kept_text(photos=())
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    page = b.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    page.add_init_script(STUB % {"init": json.dumps(sign_init_data(TOKEN, OWNER))})
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    def snap(name):
        page.wait_for_timeout(1200)
        for sc in ("light", "dark"):
            page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", sc)
            page.wait_for_timeout(150)
            page.screenshot(path=str(SHOTS / f"{name}_{sc}.png"))
    page.goto(base + "/v2/canxem", wait_until="domcontentloaded")
    page.wait_for_selector("[data-cx-row]")
    snap("list")
    print("imgs", page.evaluate("() => [...document.querySelectorAll('[data-cx-row]')].map(r => r.getAttribute('data-kind') + ':' + (r.querySelector('img.cx-img') ? 'img' : 'icon'))"))
    page.goto(base + f"/v2/canxem/photohold/{ph}", wait_until="domcontentloaded")
    page.wait_for_selector("[data-cx-photos]")
    snap("detail_photohold")
    print("grid", page.evaluate("() => document.querySelectorAll('.cx-gimg').length"))
    b.close()
