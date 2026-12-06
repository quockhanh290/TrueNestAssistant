"""PILOTBUG 06/12: chụp MẪU 390x844 «Việc cần thử» + «Báo lỗi» (môi giới) + «Báo lỗi môi giới» (quản trị), sáng + tối.
Máy chủ server.py thật (DB tạm, DEV_MODE), Chromium thật, Telegram giả; màn mới là tuyến mẫu mock.js chèn vào
pages-admin-pilot3.js lúc chụp (không sửa tệp app). Lối vào trang chính / Cài đặt / Trợ giúp / Quản trị chèn bằng JS sau khi tải.
Chạy từ gốc worktree: python ui/mock-pilotbug-2026-12-06/shoot.py <thư mục ảnh>   (ảnh PNG không vào git)"""
import json
import sys
import threading
from pathlib import Path

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
for p in (ROOT, ROOT / "tests", ROOT / "webapp"):
    sys.path.insert(0, str(p))
import _layout  # noqa: E402,F401
from playwright.sync_api import sync_playwright  # noqa: E402
from test_v3fix_post import FAKE_TG  # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
BROKER, ADMIN = 790881, 790882

from core import config  # noqa: E402
import db  # noqa: E402
import server  # noqa: E402

config.DB_PATH = str(OUT / "_shots.db")
server.DEV_MODE = True
config.ADMIN_TELEGRAM_ID = ADMIN
from core import group_gate  # noqa: E402
group_gate.enabled = lambda: False
db.init_db()
db.get_or_create_broker(BROKER, "pbshots", "Bình")
db.get_or_create_broker(ADMIN, "pbadmin", "Khanh")

MOCK_JS = (HERE / "mock.js").read_text(encoding="utf-8")
MOCK_CSS = (HERE / "mock.css").read_text(encoding="utf-8")

from core import pilot_progress as pp  # noqa: E402
import time  # noqa: E402
_NOW = time.time()
_DONE = {"T1": 3, "T2": 5, "T3": 2, "T4": 1, "T14": 4}
DETAIL = {"tasks": [{"code": t.code, "label": t.label, "short": t.short or t.label, "unit": t.unit, "how": t.how,
                     "manual": t.manual, "measured": bool(t.queries) or t.code == "T8"} for t in pp.TASKS],
          "measured_n": 15,
          "broker": {"broker_id": 9102, "name": "Phạm Văn Bình", "username": "", "opened_at": _NOW - 3 * 86400, "checked_at": _NOW,
                     "done": 5, "all_done": False,
                     "tasks": [{"code": t.code, "status": "done" if t.code in _DONE else "todo", "count": _DONE.get(t.code, 0),
                                "first_at": _NOW - 2 * 86400 if t.code in _DONE else None} for t in pp.TASKS]},
          "errors": [{"at": _NOW - 5400, "source": "ai", "step": "listing_ai", "kind": "overloaded_error", "detail": "status 529"}],
          "replies": [{"at": _NOW - 240, "kind": "send", "text": "Em đã nhận báo lỗi #12 (Bot đọc tin sai). TrueNest sẽ xem và nhắn lại anh khi sửa xong."}]}

INJECT = {
    "hub": """() => { var UI = window.TrueNestUI, U3 = window.TrueNestUI3, nav = document.querySelector('[data-nav]');
        nav.insertAdjacentHTML('beforebegin', UI.sec('Dùng thử') + UI.rows([U3.navRow({ to: '/trial', icon: 'check', label: 'Việc cần thử', val: '5/15 việc' })])); }""",
    "settings": """() => { var U3 = window.TrueNestUI3, a = document.querySelector('a[data-go="/help"]');
        a.insertAdjacentHTML('afterend', U3.row({ to: '/report', icon: 'alert', label: 'Báo lỗi', sub: 'Gửi lỗi gặp phải cho TrueNest' }));
        a.scrollIntoView({ block: 'center' }); }""",
    "help": """() => { var UI = window.TrueNestUI, U3 = window.TrueNestUI3, h1 = document.querySelector('.v3-page .v3-h1') || document.querySelector('.v3-page');
        h1.insertAdjacentHTML('afterend', UI.rows([U3.row({ to: '/report', icon: 'alert', label: 'Báo lỗi', sub: 'Gõ /baoloi trong chat bot, hoặc báo ở đây' })])); }""",
    "admin": """() => { var U3 = window.TrueNestUI3, a = document.querySelector('a[data-go="/admin/pilot"]');
        a.insertAdjacentHTML('afterend', U3.row({ to: '/admin/bugs', icon: 'alert', label: 'Báo lỗi môi giới', val: '2 mới' }));
        document.querySelectorAll('.v3-page .msg').forEach(function (n) { n.remove(); });
        a.scrollIntoView({ block: 'center' }); }""",
    "pilot": """() => { var UI = window.TrueNestUI, rows = window.PB_BUGS().slice(0, 1).concat([window.PB_BUGS()[3]]);
        var sec = [].slice.call(document.querySelectorAll('.adm-brokers__sec')).filter(function (e) { return e.textContent.indexOf('Lỗi gần đây') === 0; })[0];
        var fb = [['Ngày 3 · 10:14', 'Chỗ nào làm anh muốn bỏ?', 'Bot đọc sai, phải sửa nhiều · «giá có chữ tr bot hay đọc nhầm»'],
                  ['Ngày 1 · 10:31', 'Anh làm được gì rồi?', 'Đăng được căn'],
                  ['Ngày 1 · 10:30', 'Chỗ nào làm anh muốn bỏ?', 'Chưa trả lời']];
        var fbHtml = fb.map(function (r) { return '<div class="adm-pilot__log"><span class="adm-pilot__when"><b>' + r[0].split(' · ')[1] + '</b>' + r[0].split(' · ')[0] + '</span><span class="adm-pilot__lt"><b>' + r[1] + '</b><span>' + r[2] + '</span></span></div>'; }).join('');
        sec.insertAdjacentHTML('beforebegin', '<div class="pb-new"><div class="adm-brokers__sec">Môi giới báo lỗi · 2</div><div class="adm-brokers__card">' +
          rows.map(function (b) { return window.PB_BUGROW(b, false); }).join('') + '</div></div>' +
          '<div class="pb-new"><div class="adm-brokers__sec">Phản hồi · 3</div><div class="adm-brokers__card">' + fbHtml + '</div></div>'); }""",
}

# (tên ảnh, đường dẫn, người xem, chèn, cả trang)
SHOTS = [
    ("01-trang-chinh-loi-vao", "/", BROKER, "hub", False),
    ("02-viec-can-thu", "/trial", BROKER, None, False),
    ("03-viec-can-thu-ca-trang", "/trial", BROKER, None, True),
    ("04-viec-can-thu-du-het", "/trial?m=all", BROKER, None, False),
    ("05-viec-can-thu-dang-tai", "/trial?m=loading", BROKER, None, False),
    ("06-viec-can-thu-loi-mang", "/trial?m=net", BROKER, None, False),
    ("07-viec-can-thu-het-phien", "/trial?m=401", BROKER, None, False),
    ("08-viec-can-thu-het-dot-thu", "/trial?m=off", BROKER, None, False),
    ("09-cai-dat-loi-vao-bao-loi", "/settings", BROKER, "settings", False),
    ("10-tro-giup-loi-vao-bao-loi", "/help", BROKER, "help", False),
    ("11-bao-loi-chon-loai", "/report", BROKER, None, False),
    ("12-bao-loi-mo-ta-trong", "/report/new?cat=bot_read&m=blank", BROKER, None, False),
    ("13-bao-loi-mo-ta-da-dien", "/report/new?cat=bot_read", BROKER, None, False),
    ("14-bao-loi-gui-loi", "/report/new?cat=bot_read&m=err", BROKER, None, False),
    ("15-bao-loi-da-gui", "/report/sent", BROKER, None, False),
    ("16-loi-da-bao", "/report/mine", BROKER, None, False),
    ("17-loi-da-bao-rong", "/report/mine?m=empty", BROKER, None, False),
    ("18-loi-da-bao-dang-tai", "/report/mine?m=loading", BROKER, None, False),
    ("19-loi-da-bao-loi-mang", "/report/mine?m=net", BROKER, None, False),
    ("20-loi-da-bao-het-phien", "/report/mine?m=401", BROKER, None, False),
    ("21-loi-da-bao-chi-tiet", "/report/mine/9", BROKER, None, False),
    ("21b-quan-tri-chi-tiet-mg-them-bao-loi-phan-hoi", "/admin/pilot/9102", ADMIN, "pilot", True),
    ("22-quan-tri-loi-vao", "/admin", ADMIN, "admin", False),
    ("23-quan-tri-danh-sach", "/admin/bugs", ADMIN, None, False),
    ("24-quan-tri-danh-sach-rong", "/admin/bugs?m=empty", ADMIN, None, False),
    ("25-quan-tri-chi-tiet", "/admin/bugs/12", ADMIN, None, False),
    ("26-quan-tri-chi-tiet-ca-trang", "/admin/bugs/12", ADMIN, None, True),
]

srv = server.Server(("127.0.0.1", 0), server.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % srv.server_address[1]


def shot(browser, name, path, who, inject, full, scheme):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                              device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("colorScheme:'light'", "colorScheme:'dark'") if scheme == "dark" else FAKE_TG

    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))

    def pilot_js(route):
        resp = route.fetch()
        route.fulfill(response=resp, body=resp.text() + "\n" + MOCK_JS)
    ctx.route("**/static/v3/pages-admin-pilot3.js*", pilot_js)
    if who == ADMIN:   # API quản trị cần initData thật: trả rỗng để màn Quản trị vẽ khung dòng
        ctx.route("**/api/admin/**", lambda r: r.fulfill(status=200, content_type="application/json",
                  body=json.dumps(DETAIL, ensure_ascii=False) if "/api/admin/pilot/" in r.request.url else "{}"))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, who),
              wait_until="domcontentloaded")
    page.add_style_tag(content=MOCK_CSS)
    page.wait_for_timeout(1500)
    if inject:
        try:
            page.evaluate(INJECT[inject])
        except Exception as exc:  # noqa: BLE001
            errs.append("inject: %s" % str(exc)[:200])
        page.wait_for_timeout(200)
    page.screenshot(path=str(OUT / ("%s-%s.png" % (name, "sang" if scheme == "light" else "toi"))), full_page=full)
    ctx.close()
    return errs


with sync_playwright() as pw:
    b = pw.chromium.launch(headless=True)
    report = {}
    for scheme in ("light", "dark"):
        for name, path, who, inject, full in SHOTS:
            report["%s-%s" % (name, scheme)] = shot(b, name, path, who, inject, full, scheme)
    b.close()
srv.shutdown()
print(json.dumps({k: v for k, v in report.items() if v}, ensure_ascii=False, indent=1) or "{}")
print("ok", len(report))
