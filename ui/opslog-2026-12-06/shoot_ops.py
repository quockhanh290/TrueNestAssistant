"""OPSLOG 06/12: 390x844 shots of /v3/admin/ops and /v3/admin/ops/:id, light + dark, numbered like the mock
ui/mock-opslog-2026-12-06 (01 Đang mở ... 13 đang lọc). Real server.py (temp DB, DEV_MODE), real Chromium, fake Telegram,
/api/admin/ops* answered from the data below (names are FAKE). Run from the worktree root: python <this> <out_dir>"""
import json
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path.cwd()
for p in (ROOT, ROOT / "tests", ROOT / "webapp"):
    sys.path.insert(0, str(p))
import _layout  # noqa: E402,F401
from playwright.sync_api import sync_playwright  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
NOW = time.time()
ADMIN = 790881

from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402
import api_admin  # noqa: E402

config.DB_PATH = str(OUT / "_shots.db")
server.DEV_MODE = True
config.ADMIN_TELEGRAM_ID = ADMIN
from core import group_gate  # noqa: E402
group_gate.enabled = lambda: False
db.init_db()
db.get_or_create_broker(ADMIN, "opsshots", "Khanh")
SETTINGS = api_admin.get_settings_api(ADMIN, True)[0]

M = 60


def ev(i, level, source, title, name, mins, state, bid=None):
    return {"id": "a%d" % i, "at": NOW - mins * M, "level": level, "source": source, "kind": "k%d" % i, "title": title,
            "broker_id": bid, "broker_name": name, "state": state}


EV = [ev(1, "crit", "web", "Web trả 14 lỗi 5xx trong 10 phút", None, 8, "open"),
      ev(11, "warn", "web", "Web chậm: p95 2.340 ms trên 86 yêu cầu", None, 20, "skip"),
      ev(2, "crit", "ai", "AI chạm trần chi tiêu trong ngày", None, 42, "open"),
      ev(3, "error", "bridge", "Cầu Zalo mất kết nối tới Zalo 12 phút", None, 59, "open"),
      ev(10, "info", "system", "Deploy xong bản 9cae3fb0 lên bản thử", None, 80, "done"),
      ev(4, "warn", "money", "Bill chờ duyệt 6 giờ", "Phạm Thu Hà", 155, "open", 9104),
      ev(12, "warn", "bot", "Môi giới Trần Quang Vinh đã chặn bot", "Trần Quang Vinh", 200, "done", 9112),
      ev(5, "error", "renter_page", "GET /s/abcdef… · 500", None, 233, "open"),
      ev(16, "error", "bot", "Không đọc được ảnh bài đăng (3 ảnh lỗi)", "Nguyễn Hải Yến", 265, "open", 9116),
      ev(15, "warn", "outbox", "Tin nhắc lịch xem gửi lỗi 3 lần", "Võ Minh Tuấn", 300, "done", 9115),
      ev(6, "warn", "outbox", "Hàng đợi gửi kẹt: 9 tin chờ quá 15 phút", None, 328, "open"),
      ev(7, "warn", "kho", "Kho có 4 cặp tin chờ chấm quá 3 ngày", None, 370, "open"),
      ev(9, "info", "system", "Báo cáo ngày đã gửi", None, 400, "done"),
      ev(8, "warn", "bot", "Khách báo đã cọc căn 2PN Mỹ An, 7 ngày chưa ghi deal", "Lê Quốc Bảo", 405, "open", 9108),
      ev(13, "error", "bridge", "Cầu WhatsApp khởi động lại 3 lần trong 15 phút", None, 16 * 60 + 30, "done"),
      ev(14, "info", "system", "Báo cáo ngày hôm qua đã gửi", None, 22 * 60 + 40, "done")]
OPEN = [e for e in EV if e["state"] == "open"]


def mg_groups():
    groups = {}
    for e in EV:
        g = groups.setdefault(e["broker_id"], {"broker_id": e["broker_id"], "broker_name": e["broker_name"], "events": 0,
                                               "errors": 0, "open": 0, "last_title": e["title"], "last_at": e["at"]})
        g["events"] += 1
        g["errors"] += int(e["level"] in ("error", "crit"))
        g["open"] += int(e["state"] == "open")
    sysg = groups.pop(None)
    return [sysg] + sorted(groups.values(), key=lambda g: (-g["open"], -g["last_at"]))


def sent(i, text, topic, mins, ok, err="", eid=None):
    first = text.split(" ", 1)[1]
    return {"id": "e%d" % i, "event_id": eid or "e%d" % i, "at": NOW - mins * M, "level": "warn", "source": "system",
            "title": first, "text": text, "topic": topic, "delivered": "ok" if ok else "fail", "send_error": err, "broker_id": None}


SENT = [sent(1, "💥 Web trả 14 lỗi 5xx trong 10 phút.", "can_xu_ly", 7, True, eid="a1"),
        sent(2, "🔌 Cầu Zalo mất kết nối tới Zalo 12 phút ở prod (mã none).", "can_xu_ly", 58, True, eid="a3"),
        sent(3, "🤖 AI chạm trần chi tiêu trong ngày.", "can_xu_ly", 41, False, "TelegramError", eid="a2"),
        sent(4, "🚀 Deploy xong bản 9cae3fb0 lên bản thử.", "he_thong", 80, True),
        sent(5, "🚫 Môi giới Trần Quang Vinh đã chặn bot hoặc không nhắn được.", "can_xu_ly", 199, True, eid="a12"),
        sent(6, "🧩 Kho có 4 cặp tin chờ chấm quá 3 ngày, cũ nhất từ 03/12.", "can_xu_ly", 370, False, "TimeoutError", eid="a7"),
        sent(7, "📊 Báo cáo ngày.", "bao_cao", 400, True),
        sent(8, "🤝 Khách TrueNest báo đã cọc căn 2PN Mỹ An của Lê Quốc Bảo từ 29/11, đã 7 ngày mà chưa có deal.", "can_xu_ly", 404, True, eid="a8")]

DETAIL = {"id": "a12", "at": NOW - 200 * M, "level": "warn", "source": "bot", "kind": "broker_blocked_bot",
          "title": "Môi giới Trần Quang Vinh đã chặn bot", "broker_id": 9112, "broker_name": "Trần Quang Vinh", "state": "done",
          "messages": [{"at": NOW - 199 * M, "topic": "can_xu_ly", "delivered": "ok", "send_error": "", "kind": "broker_blocked_bot",
                        "text": "🚫 Môi giới Trần Quang Vinh đã chặn bot hoặc không nhắn được.\n\nNếu bỏ mặc: mọi tin gửi cho họ bị bỏ qua.\n\n"
                                "Nên làm: nhờ họ nhắn /start cho bot, cờ tự gỡ."}],
          "tech": [{"k": "signal", "v": "broker_blocked_bot"}, {"k": "key", "v": "broker_blocked_bot:9112"},
                   {"k": "target", "v": "9112"}],
          "steps": [{"step": "created", "at": NOW - 200 * M}, {"step": "notified", "at": NOW - 199 * M, "delivered": "ok", "topic": "can_xu_ly"},
                    {"step": "action", "at": NOW - 196 * M, "action": "view", "label": "Xem môi giới", "ok": True, "result": "ok"},
                    {"step": "closed", "at": None, "how": "auto"}],
          "related_kind": [dict(ev(31, "warn", "bot", "Môi giới Lê Thị Mai đã chặn bot", "Lê Thị Mai", 19 * 60 + 35, "done", 9131)),
                           dict(ev(32, "warn", "bot", "Môi giới Hoàng Văn Sơn đã chặn bot", "Hoàng Văn Sơn", 6 * 1440, "skip", 9132))],
          "related_broker": [{"id": "p41", "at": NOW - 201 * M, "level": "warn", "source": "outbox", "kind": "Forbidden",
                              "title": "Tin nhắc lịch xem gửi lỗi (403)", "broker_id": 9112, "broker_name": "Trần Quang Vinh", "state": None}],
          "request_id": None}


def body_for(url):
    u = urlparse(url)
    if re.search(r"/api/admin/ops/[a-z]\d+$", u.path):
        return DETAIL
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    tab = q.get("tab", "open")
    if tab == "mg":
        items = mg_groups()
    elif tab == "sent":
        items = [s for s in SENT if not q.get("result") or s["delivered"] == q["result"]]
    else:
        items = EV if tab == "all" else OPEN
        if q.get("level"):
            items = [e for e in items if e["level"] == q["level"]]
        if q.get("source"):
            items = [e for e in items if e["source"] == q["source"]]
    if q.get("limit") == "1":
        items = items[:1]
    return {"tab": tab, "filters": {}, "open_count": len(OPEN), "total": len(items), "more": False, "items": items, "now": NOW}


srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]


def shot(browser, path, mode, name, scheme, clicks=(), scroll=0, empty=False):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                              device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme) if scheme == "dark" else FAKE_TG
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))

    def api(route):
        url = route.request.url
        path_only = url.split("?", 1)[0]
        if path_only.endswith("/api/admin/settings"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(SETTINGS, ensure_ascii=False))
        if re.search(r"/api/admin/ops(/[a-z]\d+)?$", path_only):
            if mode == "loading":
                return None
            if mode == "network":
                return route.abort()
            if mode == "401":
                return route.fulfill(status=401, content_type="application/json", body='{"error":"unauthorized"}')
            body = body_for(url)
            if empty:
                body = dict(body, items=[], total=0, open_count=0)
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(body, ensure_ascii=False))
        return route.continue_()

    ctx.route(re.compile(r"/api/"), api)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, ADMIN), wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    for sel in clicks:
        if sel.startswith("text:"):
            page.get_by_text(sel[5:], exact=True).last.click()
        else:
            page.locator(sel).first.click()
        page.wait_for_timeout(500)
    if scroll:
        page.mouse.wheel(0, scroll)
        page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / name))
    ctx.close()
    return errs


SHEET = ["[data-filter]", "text:Cảnh báo", "text:Hôm nay"]
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    report = {}
    for scheme in ("light", "dark"):
        suffix = "sang" if scheme == "light" else "toi"
        for name, path, mode, kw in (
                ("01-dang-mo", "/admin/ops", "data", {}),
                ("02-tat-ca", "/admin/ops", "data", {"clicks": ['[data-tab="all"]']}),
                ("03-theo-moi-gioi", "/admin/ops", "data", {"clicks": ['[data-tab="mg"]']}),
                ("04-tin-da-gui", "/admin/ops", "data", {"clicks": ['[data-tab="sent"]']}),
                ("05a-chi-tiet", "/admin/ops/a12", "data", {}),
                ("05b-chi-tiet-cuon", "/admin/ops/a12", "data", {"scroll": 700}),
                ("06-dang-tai", "/admin/ops", "loading", {}),
                ("07-rong", "/admin/ops", "data", {"empty": True}),
                ("08-loi-mang", "/admin/ops", "network", {}),
                ("09-het-phien-401", "/admin/ops", "401", {}),
                ("11-quan-tri", "/admin", "data", {}),
                ("12-bo-loc", "/admin/ops", "data", {"clicks": SHEET}),
                ("13-dang-loc", "/admin/ops", "data", {"clicks": SHEET + ["text:Áp dụng"]}),
                ("14-bo-loc-tin-da-gui", "/admin/ops", "data", {"clicks": ['[data-tab="sent"]', "[data-filter]"]})):
            fn = "%s-%s.png" % (name, suffix)
            report[fn] = shot(b, path, mode, fn, scheme, **kw)
    b.close()
srv.shutdown()
print(json.dumps(report, ensure_ascii=False, indent=1))
