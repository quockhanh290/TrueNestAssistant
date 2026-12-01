"""SOFTREQ: 390x844 shots of the «Khách cần thêm» block on /v3/send/review, light and dark.
Run from the worktree root: python .coord/softreq-2026-11-30/shot_softreq.py
Real server.py (temp DB, WEBAPP_DEV), real Chromium, fake Telegram (colorScheme switched per shot)."""
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "webapp")); sys.path.insert(0, str(ROOT / "tests"))
from playwright.sync_api import sync_playwright  # noqa: E402
from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402
from db import softreq  # noqa: E402
from test_v3fix_post import FAKE_TG, PNG  # noqa: E402

BROKER = 790882
OUT = ROOT / ".coord" / "softreq-2026-11-30" / "shots"
OUT.mkdir(parents=True, exist_ok=True)
config.DB_PATH = os.path.join(tempfile.mkdtemp(), "softreq_shots.db")
server.DEV_MODE = True
db.init_db()
db.get_or_create_broker(BROKER, "softshots", "Kevin Do")
db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
db.set_tier(BROKER, "pro")
lid = db.create_listing(BROKER, status="submitted", raw_text="",
                        parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment"},
                        photo_file_ids=["p1", "p2", "p3"])
cid = db.create_client(BROKER, name="Lan", requirements_raw="cần căn yên tĩnh, gần biển, có chỗ để ô tô, bếp riêng",
                       requirements={"bedrooms": 2, "district": "Sơn Trà", "min_price": 10_000_000, "max_price": 20_000_000})
softreq.set_answers(lid, BROKER, {"quiet": "y", "car": "n"})
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d" % srv.server_address[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True)
    for scheme in ("light", "dark"):
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1,
                                  color_scheme=scheme)
        tg_body = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)   # (not a lambda default: Playwright passes (route, request))
        ctx.route("**/telegram-web-app.js", lambda r, *_a, b=tg_body: r.fulfill(
            status=200, content_type="application/javascript", body=b))
        ctx.route(re.compile(r"\.(jpg|jpeg|png|webp)(\?|$)"), lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append((str(e)[:200], getattr(e, "stack", "")[:300])))
        page.goto("%s/v3/send/review?ids=%s&client=%s&demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, lid, cid, BROKER),
                  wait_until="domcontentloaded")
        page.wait_for_selector("[data-softreq]", timeout=10000)
        page.wait_for_timeout(800)
        print("pageerrors:", errs)
        block = page.locator("[data-softreq]").first
        block.scroll_into_view_if_needed()
        page.screenshot(path=str(OUT / ("softreq-review-%s-390.png" % scheme)))
        print(scheme, "pressed:", page.eval_on_selector_all("[data-softreq] [aria-pressed=true]", "els=>els.map(e=>e.closest('[data-sr-key]').dataset.srKey+':'+e.dataset.srAns)"))
        if scheme == "light":      # tap "Không chắc" on near_beach: must save through the API and survive a reload
            page.click("[data-sr-key=near_beach] [data-sr-ans=u]")
            page.wait_for_timeout(600)
            print("saved:", softreq.effective_answers(lid))
        ctx.close()
    browser.close()
srv.shutdown()

