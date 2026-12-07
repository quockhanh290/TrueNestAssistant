"""HOTRO 07/12: chụp 390x844 các màn Yêu cầu hỗ trợ của CODE THẬT (sáng + tối, bốn trạng thái), đặt cạnh mẫu
ui/mock-hotro-2026-12-07/png. server.py thật (DB tạm, DEV_MODE, demo=1), Chromium thật, Telegram giả.
Dữ liệu: yêu cầu tạo bằng db.support thật. Trạng thái đang tải / lỗi mạng / 401 = chặn đúng lời gọi API của màn.
API quản trị không nhận demo (đúng thiết kế) nên trả bằng chính db.support.admin_list/admin_get trong tiến trình.
Chạy từ gốc worktree: python ui/hotro-code-2026-12-07/shoot.py ui/hotro-code-2026-12-07 [tiền tố lọc]"""
import json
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
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
OUT.mkdir(parents=True, exist_ok=True)
BROKER, ADMIN, EMPTY, CAPPED = 790881, 790882, 790883, 790884

from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402
from db import support  # noqa: E402

dbfile = OUT / "_shots.db"
if dbfile.exists():
    dbfile.unlink()
config.DB_PATH = str(dbfile)
server.DEV_MODE = True
config.ADMIN_TELEGRAM_ID = ADMIN
from core import group_gate  # noqa: E402
group_gate.enabled = lambda: False
support.is_outside_group = lambda _b: False
db.init_db()
for uid, name in ((BROKER, "Phạm Văn Bình"), (ADMIN, "Khanh"), (EMPTY, "Lan"), (CAPPED, "Hùng")):
    db.get_or_create_broker(uid, f"u{uid}", name)
import sqlite3  # noqa: E402
with sqlite3.connect(config.DB_PATH) as _c:
    _c.execute("UPDATE brokers SET pronoun='anh' WHERE user_id IN (?, ?)", (BROKER, CAPPED))

now = time.time()
SAMPLE = "Gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu."
REPLY = ("Em xin lỗi, bot đọc nhầm đơn vị «triệu». Em đã sửa lại giá căn này thành 8 triệu. Bài sau có chữ «tr» hay "
         "«triệu» anh cứ gửi, em sẽ xem lại cách đọc.")
old = support.create_ticket(BROKER, "goi", "Hoá đơn tháng này chưa thấy trong app.", now_ts=now - 5 * 86400)
support.set_status(old["id"], "closed", now_ts=now - 4 * 86400)
fixed = support.create_ticket(BROKER, "dang_can", "Gửi 6 ảnh mà thẻ căn chỉ có 4 ảnh.", now_ts=now - 3 * 86400)
support.set_status(fixed["id"], "closed", "fixed", now_ts=now - 2 * 86400)
doing = support.create_ticket(BROKER, "app", "Màn Dashboard ghi 0 căn trong khi tôi có 12 căn.", now_ts=now - 86400)
support.set_status(doing["id"], "doing", now_ts=now - 80000)
support.create_ticket(BROKER, "bot", "Gửi 3 tin liền mà bot không trả lời gì.", source="bot", now_ts=now - 7200)
main = support.create_ticket(BROKER, "dang_can", SAMPLE, source="bot", now_ts=now - 3600)
support.reply(main["id"], REPLY, now_ts=now - 1800)
for i in range(10):
    support.create_ticket(CAPPED, "khac", f"Câu hỏi thứ {i + 1} hôm nay", now_ts=now - 600 + i)
TID = main["id"]

INJECT = {
    "settings": "() => { var a = document.querySelector('a[data-go=\"/support\"]'); if (a) a.scrollIntoView({ block: 'center' }); }",
    "fill": "() => { var t = document.getElementById('hs-text'); t.value = %s; t.dispatchEvent(new Event('input')); }" % json.dumps(SAMPLE),
    "send": "() => { var t = document.getElementById('hs-text'); t.value = %s; t.dispatchEvent(new Event('input'));"
            " setTimeout(function () { var b = document.querySelector('.actionbar__btn'); if (b) b.click(); }, 50); }" % json.dumps(SAMPLE),
    "kbd": "() => { var t = document.getElementById('hs-more'); t.value = 'Em thấy căn vẫn hiện giá cũ trên link gửi khách.';"
           " t.dispatchEvent(new Event('input')); t.focus(); t.scrollIntoView({ block: 'center' }); }",
}


def admin_api(route):
    url = route.request.url.split("?")[0]
    q = route.request.url.split("?")[1] if "?" in route.request.url else ""
    tail = url.split("/api/admin/support")[1]
    if tail.strip("/"):
        body = support.admin_get(int(tail.strip("/")))
    else:
        st = dict(x.split("=") for x in q.split("&") if "=" in x).get("status") or "new"
        body = support.admin_list(st)
    route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))


# (tên, đường dẫn, người xem, chèn, chặn: (mẫu url, kiểu) | None)
S = "**/api/support"
SHOTS = [
    ("01-cai-dat-dong-ho-tro", "/settings", BROKER, "settings", None),
    ("02-huong-dan-dong-ho-tro", "/help", BROKER, None, None),
    ("03-phieu-danh-sach", "/support", BROKER, None, None),
    ("04-phieu-danh-sach-rong", "/support", EMPTY, None, None),
    ("05-phieu-danh-sach-dang-tai", "/support", BROKER, None, (S, "hang")),
    ("06-phieu-danh-sach-loi-mang", "/support", BROKER, None, (S, "abort")),
    ("07-phieu-danh-sach-het-phien", "/support", BROKER, None, (S, "401")),
    ("08-tao-phieu-chon-muc", "/support/new", BROKER, None, None),
    ("09-tao-phieu-form-trong", "/support/new?cat=dang_can", BROKER, None, None),
    ("10-tao-phieu-form-da-dien", "/support/new?cat=dang_can", BROKER, "fill", None),
    ("11-tao-phieu-gui-loi-mang", "/support/new?cat=dang_can", BROKER, "send", ("post:" + S, "abort")),
    ("12-tao-phieu-qua-tran", "/support/new?cat=khac", CAPPED, "fill", None),
    ("13-tao-phieu-da-gui", "/support/sent?id=%d" % TID, BROKER, None, None),
    ("14-phieu-chi-tiet-dang-mo", "/support/%d" % TID, BROKER, None, None),
    ("15-phieu-chi-tiet-dang-go", "/support/%d" % TID, BROKER, "kbd", None),
    ("16-phieu-chi-tiet-da-dong", "/support/%d" % fixed["id"], BROKER, None, None),
    ("17-phieu-chi-tiet-dang-tai", "/support/%d" % TID, BROKER, None, ("**/api/support/%d" % TID, "hang")),
    ("18-phieu-chi-tiet-loi-mang", "/support/%d" % TID, BROKER, None, ("**/api/support/%d" % TID, "abort")),
    ("19-phieu-chi-tiet-het-phien", "/support/%d" % TID, BROKER, None, ("**/api/support/%d" % TID, "401")),
    ("20-man-bi-khoa-co-nut-gui-phieu", "/accountblocked", BROKER, None, ("**/api/terms", "blocked")),
    ("21-quan-tri-danh-sach", "/admin/support", ADMIN, None, None),
    ("22-quan-tri-danh-sach-rong", "/admin/support?status=replied&x=empty", ADMIN, None, ("empty", "")),
    ("23-quan-tri-danh-sach-dang-tai", "/admin/support", ADMIN, None, ("**/api/admin/support**", "hang")),
    ("24-quan-tri-danh-sach-loi-mang", "/admin/support", ADMIN, None, ("**/api/admin/support**", "abort")),
    ("25-quan-tri-danh-sach-het-phien", "/admin/support", ADMIN, None, ("**/api/admin/support**", "401")),
    ("26-quan-tri-chi-tiet", "/admin/support/%d" % TID, ADMIN, None, None),
]

server.Server.request_queue_size = 256
srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]


def shot(browser, name, path, who, inject, block, scheme):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                              device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'") if scheme == "dark" else FAKE_TG
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    if who == ADMIN:
        if block and block[0] == "empty":
            ctx.route("**/api/admin/support**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(
                {"items": [], "counts": {"new": 0, "doing": 0, "replied": 0, "closed": 0, "all": 0}, "status": "new"})))
        else:
            ctx.route("**/api/admin/support**", admin_api)
    hung = []
    if block and block[0] != "empty":
        pattern, kind = block
        only_post = pattern.startswith("post:")
        pattern = pattern.replace("post:", "")

        def handler(route, kind=kind, only_post=only_post):
            if only_post and route.request.method != "POST":
                return route.continue_()
            if kind == "hang":
                hung.append(route)
                return None
            if kind == "abort":
                return route.abort()
            if kind == "blocked":
                return route.fulfill(status=403, content_type="application/json", body=json.dumps(
                    {"error": "account_blocked", "error_vi": "Tài khoản đang bị khoá"}))
            return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
        if kind == "blocked":                         # như tests/test_banned_screen_06_12.py: mọi API trừ hồ sơ trả 403
            import re
            ctx.route(re.compile(r"/api/"), lambda r: r.continue_() if r.request.url.split("?")[0].endswith("/api/profile")
                      else handler(r))
        else:
            ctx.route(pattern, handler)
            ctx.route(pattern + "?*", handler)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, who),
              wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    if inject:
        try:
            page.evaluate(INJECT[inject])
        except Exception as exc:  # noqa: BLE001
            errs.append("inject: %s" % str(exc)[:200])
        page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))))
    ctx.close()
    return errs


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    report = {}
    for scheme in ("light", "dark"):
        for name, path, who, inject, block in SHOTS:
            if ONLY and not name.startswith(ONLY):
                continue
            report["%s-%s" % (name, scheme)] = shot(b, name, path, who, inject, block, scheme)
    b.close()
srv.shutdown()
try:
    dbfile.unlink(missing_ok=True)
except OSError:
    pass
print(json.dumps({k: v for k, v in report.items() if v}, ensure_ascii=False, indent=1) or "{}")
print("ok", len(report))
