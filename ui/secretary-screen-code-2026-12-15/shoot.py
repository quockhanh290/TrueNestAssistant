"""SECSCREEN 15/12: chụp 390x844 màn Cài đặt > Thư ký của CODE THẬT, đặt cạnh mẫu ui/mock-secretary-settings-2026-12-15/png.
server.py thật (DB tạm, DEV_MODE, demo=1), Chromium headless thật, Telegram giả. Dữ liệu GET /api/secretary/auto lấy từ máy chủ thật
rồi chỉnh các trường theo từng trạng thái (kết nối, gói, tự gửi...). Đang tải / lỗi mạng / 401 = chặn đúng lời gọi API của màn.
Chạy từ gốc worktree: python ui/secretary-screen-code-2026-12-15/shoot.py ui/secretary-screen-code-2026-12-15 [tiền tố lọc]"""
import json
import sys
import threading
from pathlib import Path

ROOT = Path.cwd()
for p in (ROOT, ROOT / "tests", ROOT / "webapp"):
    sys.path.insert(0, str(p))
import _layout  # noqa: E402,F401
from playwright.sync_api import sync_playwright  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

OUT = Path(sys.argv[1])
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
OUT.mkdir(parents=True, exist_ok=True)
BROKER = 790991

from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402

dbfile = OUT / "_shots.db"
if dbfile.exists():
    dbfile.unlink()
config.DB_PATH = str(dbfile)
server.DEV_MODE = True
from core import group_gate  # noqa: E402
group_gate.enabled = lambda: False
db.init_db()
db.get_or_create_broker(BROKER, "u%d" % BROKER, "Phạm Văn Bình")
import sqlite3  # noqa: E402
with sqlite3.connect(config.DB_PATH) as _c:
    _c.execute("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (BROKER,))

# kiểu ghi đè từng trạng thái lên câu trả lời thật của GET /api/secretary/auto
ACTIVE = {"connected": True, "tier_locked": False, "premium": True, "hours": {"start": "08:00", "end": "21:00"}, "wait_minutes": 5}
STATES = {
    "active": ACTIVE,
    "autosend": dict(ACTIVE, scope={"greet": True, "ask": True, "match": True}, fresh_ui=True, stale_count=3),
    "inactive": {"connected": False, "tier_locked": False, "premium": True, "hours": None, "wait_minutes": 5},
    "free": {"connected": False, "tier_locked": True, "premium": False, "hours": None, "wait_minutes": 5},
}
INJECT = {
    "wait": "() => document.querySelector('[data-wait]').click()",
    "hours": "() => document.querySelector('[data-hours]').click()",
    "greet": "() => document.querySelector('[data-greet]').click()",
}
A = "**/api/secretary/auto**"
# (tên, trạng thái, sáng/tối, chèn, chặn)
SHOTS = [
    ("01-da-kich-hoat-sang", "active", "light", None, None),
    ("01b-tu-gui-bat", "autosend", "light", None, None),
    ("02-da-kich-hoat-toi", "active", "dark", None, None),
    ("03-chua-kich-hoat", "inactive", "light", None, None),
    ("04-goi-mien-phi-khoa", "free", "light", None, None),
    ("05-chon-phut-cho", "active", "light", "wait", None),
    ("05b-chon-khung-gio", "active", "light", "hours", None),
    ("06-dang-tai", "active", "light", None, "hang"),
    ("07-loi-mang", "active", "light", None, "abort"),
    ("08-soan-cau-chao", "active", "light", "greet", None),
    ("09-het-phien-401", "active", "light", None, "401"),
    ("10-rong", "active", "light", None, "empty"),
    ("11-chua-kich-hoat-toi", "inactive", "dark", None, None),
    ("12-goi-mien-phi-toi", "free", "dark", None, None),
]

server.Server.request_queue_size = 256
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]


def shot(browser, name, state, scheme, inject, block):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'") if scheme == "dark" else FAKE_TG
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    hung = []

    def api(route):
        if route.request.method != "GET":
            return route.continue_()
        if block == "hang":
            hung.append(route)
            return None
        if block == "abort":
            return route.abort()
        if block == "401":
            return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
        if block == "empty":
            return route.fulfill(status=200, content_type="application/json", body="{}")
        real = json.loads(route.fetch().text())
        real.update(STATES[state])
        return route.fulfill(status=200, content_type="application/json", body=json.dumps(real, ensure_ascii=False))
    ctx.route(A, api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3/settings/secretary?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, BROKER), wait_until="domcontentloaded")
    page.wait_for_timeout(1800)
    if inject:
        try:
            page.evaluate(INJECT[inject])
        except Exception as exc:  # noqa: BLE001
            errs.append("inject: %s" % str(exc)[:200])
        page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / (name + ".png")))
    h = page.evaluate("document.documentElement.scrollHeight")
    ctx.close()
    return errs, h


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    for name, state, scheme, inject, block in SHOTS:
        if ONLY and not name.startswith(ONLY):
            continue
        errs, h = shot(b, name, state, scheme, inject, block)
        print(name, "scrollH", h, errs)
    b.close()
srv.shutdown()
try:
    dbfile.unlink(missing_ok=True)
except OSError:
    pass
