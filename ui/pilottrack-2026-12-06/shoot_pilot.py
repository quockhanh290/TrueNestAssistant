"""PILOTTRACK 06/12: 390x844 shots of /v3/admin/pilot and /v3/admin/pilot/:id (data, empty, loading, network, 401),
light + dark. Real server.py (temp DB, DEV_MODE), real Chromium, fake Telegram, /api/admin/pilot* mocked.
Run from the worktree root: python <this> <out_dir>"""
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

ROOT = Path.cwd()
for p in (ROOT, ROOT / "tests", ROOT / "webapp"):
    sys.path.insert(0, str(p))
import _layout  # noqa: E402,F401
from playwright.sync_api import sync_playwright  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
NOW = time.time()
BROKER = 790881

from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402
from core import pilot_progress as pp  # noqa: E402

config.DB_PATH = str(OUT / "_shots.db")
server.DEV_MODE = True
config.ADMIN_TELEGRAM_ID = BROKER
from core import group_gate  # noqa: E402
group_gate.enabled = lambda: False
db.init_db()
db.get_or_create_broker(BROKER, "pilotshots", "Khanh")

TASKS = [{"code": t.code, "label": t.label, "short": t.short or t.label, "unit": t.unit, "how": t.how, "manual": t.manual,
          "measured": bool(t.queries)} for t in pp.TASKS]
N = sum(1 for t in TASKS if t["measured"])


def marks(done):
    out = []
    for i, t in enumerate(TASKS):
        if not t["measured"]:
            out.append({"code": t["code"], "status": "unmeasured", "count": None, "first_at": None})
        elif t["code"] in done:
            out.append({"code": t["code"], "status": "done", "count": 2 + i % 4, "first_at": NOW - (3 - i % 3) * 86400})
        else:
            out.append({"code": t["code"], "status": "todo", "count": 0, "first_at": None})
    return out


def broker(bid, name, done, opened_days):
    m = marks(done)
    d = sum(1 for x in m if x["status"] == "done")
    return {"broker_id": bid, "name": name, "username": "", "opened_at": NOW - opened_days * 86400 if opened_days else None,
            "checked_at": NOW, "done": d, "all_done": d == N,
            "tasks": m if opened_days else [{"code": t["code"], "status": "nodata", "count": None, "first_at": None} for t in TASKS]}


ALL_CODES = {t["code"] for t in TASKS if t["measured"]}
BROKERS = [broker(9101, "Nguyễn Thị Lan", ALL_CODES, 3), broker(9102, "Phạm Văn Bình", {"T1", "T2", "T3", "T4", "T14"}, 2),
           broker(9103, "Lê Minh Hùng", {"T1", "T14"}, 1), broker(9104, "Trần Thu", set(), 1),
           broker(9105, "Môi giới 105", set(), 0)]
LIST = {"tasks": TASKS, "measured_n": N, "brokers": BROKERS,
        "totals": {"members_known": 5, "opened": 4, "all_done": 1}, "group": {"state": "on", "member_count": 9},
        "funnel": {"gate_out": 2, "terms_pending": None}}
EMPTY = dict(LIST, brokers=[], totals={"members_known": 0, "opened": 0, "all_done": 0},
             funnel={"gate_out": 0, "terms_pending": None})
DETAIL = {"tasks": TASKS, "measured_n": N, "broker": BROKERS[1]}
# PILOTLOG 06/12: «Lỗi gần đây» + «Bot đã trả lời» (newest first, as db/pilot_log.py returns them)
DETAIL["errors"] = [
    {"at": NOW - 300, "source": "webapp", "step": "POST /api/listings", "kind": "500", "detail": "RuntimeError: database is locked"},
    {"at": NOW - 5400, "source": "ai", "step": "listing_ai", "kind": "overloaded_error", "detail": "status 529"},
    {"at": NOW - 86400, "source": "bot", "step": "nút dup", "kind": "BadRequest", "detail": "Message to edit not found"}]
DETAIL["replies"] = [
    {"at": NOW - 240, "kind": "send", "text": "Em gặp trục trặc khi xử lý thao tác này 😥 Anh thử lại giúp em, hoặc gõ /menu để quay về menu nhé."},
    {"at": NOW - 5300, "kind": "edit", "text": "<b>Căn 2PN Hải Châu</b> · 8tr/tháng\nĐã lưu căn. Bấm «Đúng rồi» nếu thông tin đúng."},
    {"at": NOW - 5390, "kind": "send_photo", "text": ""}]
DETAIL_EMPTY = dict(DETAIL, errors=[], replies=[])
DETAIL_BAD = dict(DETAIL, errors=None)

srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]


def shot(browser, path, mode, body, name, scheme):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                              device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme) if scheme == "dark" else FAKE_TG
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))

    def api(route):
        url = route.request.url.split("?", 1)[0]
        if re.search(r"/api/admin/pilot(/\d+)?$", url):
            if mode == "loading":
                return None                         # never answered: the skeleton stays
            if mode == "network":
                return route.abort()
            if mode == "401":
                return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, BROKER),
              wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.screenshot(path=str(OUT / name), full_page=name.startswith(("06-", "08-", "09-")))
    ctx.close()
    return errs


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    report = {}
    for scheme in ("light", "dark"):
        for path, mode, body, name in (("/admin/pilot", "data", LIST, "01-danh-sach"),
                                       ("/admin/pilot", "data", EMPTY, "02-rong"),
                                       ("/admin/pilot", "loading", None, "03-dang-tai"),
                                       ("/admin/pilot", "network", None, "04-loi-mang"),
                                       ("/admin/pilot", "401", None, "05-het-phien"),
                                       ("/admin/pilot/9102", "data", DETAIL, "06-chi-tiet"),
                                       ("/admin/pilot/9102", "network", None, "07-chi-tiet-loi-mang"),
                                       ("/admin/pilot/9102", "data", DETAIL_EMPTY, "08-chi-tiet-nhat-ky-rong"),
                                       ("/admin/pilot/9102", "data", DETAIL_BAD, "09-chi-tiet-nhat-ky-loi")):
            fn = "%s-%s.png" % (name, scheme)
            report[fn] = shot(b, path, mode, body, fn, scheme)
    b.close()
srv.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=1))


