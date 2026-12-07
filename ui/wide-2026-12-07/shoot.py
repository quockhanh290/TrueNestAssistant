"""WIDE 07/12: chụp mọi màn môi giới v3 trên DB demo (scripts/dev/seed_demo.py), nhiều khổ, sáng + tối.

Chạy từ gốc worktree:
    python ui/wide-2026-12-07/shoot.py --out ui/wide-2026-12-07/390 --widths 390 --pair
    python ui/wide-2026-12-07/shoot.py --out ui/wide-2026-12-07/png --widths 1024,1440
--pair: ở mỗi màn chụp hai ảnh liền nhau, một ảnh chặn /static/v3/wide3.css (trả tệp rỗng = code trước lượt này),
một ảnh nạp thật; rồi so từng pixel (ảnh cả trang). Chụp hai lần liền nhau để giờ "x phút trước" không lệch.
--noise: thêm một ảnh chặn thứ hai để đo nhiễu nền (cùng code chụp hai lần có khác không).
Webapp chạy ở cổng riêng (mặc định 8097, WEBAPP_DEV=1, DB demo tạm trong thư mục ra), không đụng webapp đang chạy.
"""
import argparse
import json
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BROKER = 900000101

FAKE_TG = """(function(){var n=function(){};var b=function(){return {show:n,hide:n,onClick:n,offClick:n,setText:n,setParams:n,enable:n,disable:n,isVisible:false}};
window.Telegram={WebApp:{initData:'x',initDataUnsafe:{},version:'8.0',platform:'%PLAT%',colorScheme:'%SCHEME%',themeParams:{},
isVersionAtLeast:function(v){return parseFloat(v)<=8.0},ready:n,expand:n,close:n,requestFullscreen:n,setHeaderColor:n,setBackgroundColor:n,setBottomBarColor:n,
enableClosingConfirmation:n,disableClosingConfirmation:n,disableVerticalSwipes:n,enableVerticalSwipes:n,onEvent:n,offEvent:n,
BackButton:b(),MainButton:b(),SecondaryButton:b(),SettingsButton:b(),HapticFeedback:{impactOccurred:n,notificationOccurred:n,selectionChanged:n},
CloudStorage:{getItem:function(k,cb){cb&&cb(null,'')},setItem:function(k,v,cb){cb&&cb(null,true)},getItems:function(k,cb){cb&&cb(null,{})}},
safeAreaInset:{top:0,bottom:0,left:0,right:0},contentSafeAreaInset:{top:0,bottom:0,left:0,right:0},viewportHeight:%H%,viewportStableHeight:%H%,
openLink:n,openTelegramLink:n,showConfirm:function(m,cb){cb&&cb(true)},showAlert:n,isExpanded:true}}})();"""

PROBE_JS = """(() => { const out = [];
  function walk(el, d) { if (d > 6) return; let prev = '', n = 0;
    const kids = Array.from(el.children).filter(c => !['SCRIPT','STYLE','svg','path','LINK'].includes(c.tagName));
    for (let i = 0; i <= kids.length; i++) { const c = kids[i]; const key = c ? (c.tagName.toLowerCase() + (c.className && typeof c.className === 'string' ? '.' + c.className.trim().split(/\\s+/).join('.') : '')) : null;
      if (key === prev) { n++; continue; }
      if (prev) { const r = kids[i - 1].getBoundingClientRect(); out.push('  '.repeat(d) + prev + (n > 1 ? ' x' + n : '') + ' [' + Math.round(r.width) + 'x' + Math.round(r.height) + ']'); if (d < 6) walk(kids[i - 1], d + 1); }
      prev = key; n = 1; } }
  walk(document.querySelector('.view') || document.body, 0); return out.join('\\n'); })()"""

HEIGHTS = {390: 844, 768: 1024, 1024: 768, 1440: 900}


def wait_port(port, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.3)
    return False


def screens(ids, shares, dbp):
    c = sqlite3.connect(dbp)
    one = lambda q: (c.execute(q).fetchone() or [None])[0]  # noqa: E731
    vid_up = one("SELECT id FROM viewings WHERE broker_id=%d AND status='scheduled' ORDER BY scheduled_at LIMIT 1" % BROKER)
    deal = one("SELECT id FROM deals WHERE broker_id=%d ORDER BY id LIMIT 1" % BROKER)
    tok = one("SELECT token FROM share_pages WHERE broker_id=%d LIMIT 1" % BROKER)
    slug = one("SELECT slug FROM broker_pages WHERE broker_id=%d" % BROKER)
    tok_vi = one("SELECT token FROM share_pages WHERE broker_id=%d AND lang='vi' AND cancelled_at IS NULL AND expires_at>strftime('%%s','now') ORDER BY length(listing_ids) DESC LIMIT 1" % BROKER)
    tok_en = one("SELECT token FROM share_pages WHERE broker_id=%d AND lang='en' AND cancelled_at IS NULL AND expires_at>strftime('%%s','now') ORDER BY length(listing_ids) DESC LIMIT 1" % BROKER)
    c.close()
    L, K = ids["L01"], ids["K01"]
    return [  # (tên, đường dẫn, kiểu danh sách)
        ("01-trang-chinh", "/", None),
        ("02-dashboard", "/dashboard", None),
        ("03-quan-ly-can-chat", "/listings", "chat"),
        ("04-quan-ly-can-dense", "/listings", "dense"),
        ("05-quan-ly-can-luoi", "/listings", "luoi"),
        ("06-quan-ly-can-anh", "/listings", "anh"),
        ("07-chi-tiet-can", "/listings/%s" % L, None),
        ("08-chi-tiet-biet-thu", "/listings/%s" % ids["L06"], None),
        ("09-sua-can", "/listings/%s/edit" % L, None),
        ("10-them-can", "/listings/new", None),
        ("11-bai-dang", "/listings/%s/post" % L, None),
        ("12-khach-hop-voi-can", "/listings/%s/clients" % ids["L07"], None),
        ("13-can-xem", "/canxem", None),
        ("14-quan-ly-khach", "/clients", None),
        ("15-chi-tiet-khach", "/clients/%s" % K, None),
        ("16-can-hop-voi-khach", "/clients/%s/matches" % K, None),
        ("17-sua-khach", "/clients/%s/edit" % K, None),
        ("18-them-khach", "/clients/new", None),
        ("19-lich-xem", "/viewings", None),
        ("20-chi-tiet-buoi-xem", "/viewings/%s" % vid_up, None),
        ("21-dat-lich-xem", "/viewings/new", None),
        ("22-giao-dich", "/deals", None),
        ("23-chi-tiet-giao-dich", "/deals/%s" % deal, None),
        ("24-ghi-giao-dich", "/deals/new", None),
        ("25-can-da-gui", "/shares", None),
        ("26-chi-tiet-trang-gui", "/shares/%s" % tok, None),
        ("27-bai-dang-san", "/tools/marketing", None),
        ("28-mau-tin-nhan", "/tools/templates", None),
        ("29-yeu-cau-dang-tim", "/xbroker", None),
        ("30-ho-so", "/profile", None),
        ("31-sua-ho-so", "/profile/edit", None),
        ("32-nang-cap", "/profile/upgrade", None),
        ("33-cai-dat", "/settings", None),
        ("34-cai-dat-thong-bao", "/profile/notifications", None),
        ("35-cai-dat-dang-bai", "/settings/post", None),
        ("36-lien-ket-zalo-wa", "/settings/bridges", None),
        ("37-mac-dinh-dang-can", "/settings/defaults", None),
        ("38-thong-tin-lien-lac", "/settings/contacts", None),
        ("39-kho", "/settings/kho", None),
        ("40-huong-dan", "/help", None),
        ("41-tat-ca-lenh", "/help/all", None),
        ("42-ho-tro", "/support", None),
        ("43-gui-ho-tro", "/support/new", None),
        ("44-thanh-toan", "/pay", None),
        # Trang công khai (không qua /v3, không demo): "=" = đường dẫn thô
        ("50-trang-moi-gioi", "=/m/%s" % slug, None),
        ("51-trang-moi-gioi-chi-tiet-can", "=/m/%s/%s" % (slug, L), None),
        ("52-trang-gui-khach-vi", "=/s/%s" % tok_vi, None),
        ("53-trang-gui-khach-en", "=/s/%s" % tok_en, None),
        ("54-trang-gui-khach-chi-tiet", "=/s/%s#can-1" % tok_en, None),
    ]


def _ctx(browser, w, h, scheme):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, color_scheme=scheme)
    tg = FAKE_TG.replace("%SCHEME%", scheme).replace("%H%", str(h)).replace("%PLAT%", "tdesktop")
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
    for pat in ("**/static/v3/wide3.css*", "**/static/m/wide-m.css*", "**/static/v3/wide-share.css*"):
        ctx.route(pat, lambda r: r.fulfill(status=200, content_type="text/css", body=""))
    ctx.add_init_script("localStorage.setItem('tn3.palette','cl');")
    return ctx


def _open(page, base, path):
    sep = "&" if "?" in path else "?"
    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (base, path, sep, BROKER), wait_until="load")
    page.wait_for_timeout(1800)


def run_mock(a, browser, base, scr, out):
    """Mẫu màn lớn: lấy khối HTML thật (vẽ ở khổ 420 như trong app) rồi ghép vào khung .html mới + CSS khung.
    Ô trong khung: {{07-chi-tiet-can}} = cả .view của màn; {{01-trang-chinh|[data-nav] .tn-rows}} = phần tử khớp bộ chọn."""
    import re
    paths = {n: p for n, p, _ in scr}
    css = Path(a.mock_css).read_text(encoding="utf-8") if a.mock_css else ""
    for scheme in a.schemes.split(","):
        grabbed = {}
        for tpl in a.mock.split(","):
            html = Path(tpl).read_text(encoding="utf-8")
            for key in set(re.findall(r"\{\{([^}]+)\}\}", html)):
                if key in grabbed:
                    continue
                name, _, sel = key.partition("|")
                ctx = _ctx(browser, 420, 900, scheme)
                pg = ctx.new_page()
                _open(pg, base, paths[name])
                grabbed[key] = pg.evaluate("s => { const e = document.querySelector(s); return e ? e.outerHTML : '<!--thiếu ' + s + '-->'; }",
                                           sel or ".view main, .view .tn-page, .view")
                ctx.close()
            for w in [int(x) for x in a.widths.split(",")]:
                h = HEIGHTS.get(w, 900)
                ctx = _ctx(browser, w, h, scheme)
                pg = ctx.new_page()
                _open(pg, base, "/")
                body = re.sub(r"\{\{([^}]+)\}\}", lambda m: grabbed[m.group(1)], html)
                pg.evaluate("([b, c]) => { document.body.innerHTML = b; const s = document.createElement('style'); s.textContent = c; document.head.appendChild(s); }", [body, css])
                pg.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important}")
                pg.wait_for_timeout(1200)
                fn = out / ("%s-%d-%s.png" % (Path(tpl).stem, w, "sang" if scheme == "light" else "toi"))
                pg.screenshot(path=str(fn))
                ctx.close()
                print(json.dumps({"mock": Path(tpl).stem, "w": w, "scheme": scheme}, ensure_ascii=False), flush=True)


def diff_count(a, b):
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return {"size": [ia.size, ib.size]}
    bbox = ImageChops.difference(ia, ib).getbbox()
    if not bbox:
        return 0
    d = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v else 0)
    return {"pixels": sum(1 for v in d.getdata() if v), "bbox": bbox}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--widths", default="390")
    ap.add_argument("--schemes", default="light,dark")
    ap.add_argument("--only", default="")
    ap.add_argument("--pair", action="store_true")
    ap.add_argument("--noise", action="store_true")
    ap.add_argument("--port", type=int, default=8097)
    ap.add_argument("--css", default="", help="tệp CSS mẫu thay cho wide3.css + wide-share.css (chụp phương án)")
    ap.add_argument("--mock", default="", help="mẫu ghép: các tệp khung .html (ô {{tên-màn|bộ chọn}} lấy khối thật của màn đó)")
    ap.add_argument("--mock-css", default="", help="CSS khung màn lớn cho --mock")
    ap.add_argument("--full", action="store_true", help="chụp cả trang (ảnh gốc để so 390 giữa hai bản code)")
    ap.add_argument("--probe", action="store_true", help="ghi khung DOM rút gọn thay vì chụp")
    ap.add_argument("--base-commit", default="", help="so cặp với máy chủ thứ hai chạy code của commit này (cổng +1); ngụ ý --pair --full")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    work = (out / "_work").resolve()
    work.mkdir(exist_ok=True)
    dbp = work / "demo.db"
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    import seed_demo
    res = seed_demo.seed(str(dbp), quiet=True)
    from db import settings as db_settings          # GROUPGATE (05/12) mặc định bật: MG demo không ở nhóm thử -> 403
    with sqlite3.connect(str(dbp)) as _c:
        db_settings._ensure_tables(_c)
        _c.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES ('GROUPGATE_ENABLED', 'false', 0, 0)")
    from db import broker_page as db_bp                  # trang /m/<tên> của môi giới demo (bộ gieo chưa tạo)
    db_bp.get_or_create_page(BROKER, path=str(dbp))
    env = dict(os.environ, BOT_DB_PATH=str(dbp), PHOTO_DIR=res["photo_dir"], WEBAPP_DEV="1", WEBAPP_PORT=str(a.port),
               TELEGRAM_BOT_TOKEN="", BOT_TOKEN="", TRUENEST_LOG_DIR=str(work / "logs"))
    srv = subprocess.Popen([sys.executable, str(ROOT / "webapp" / "server.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report = []
    base_srv = None
    if a.base_commit:
        a.pair = True
        tree = work / "base_tree"
        if not (tree / "webapp" / "server.py").exists():
            tree.mkdir(exist_ok=True)
            arc = subprocess.run(["git", "archive", a.base_commit, "--", ".", ":!ui", ":!UI", ":!docs", ":!tests", ":!stitch_ui", ":!.coord"],
                                 cwd=str(ROOT), capture_output=True, check=True).stdout
            import io, tarfile
            tarfile.open(fileobj=io.BytesIO(arc)).extractall(str(tree))
    try:
        if not wait_port(a.port):
            raise SystemExit("webapp không lên ở cổng %d" % a.port)
        time.sleep(1.5)
        if srv.poll() is not None:     # cổng đã có tiến trình khác giữ: máy chủ của mình chết, không chụp nhầm máy chủ khác
            raise SystemExit("webapp của bộ chụp đã thoát (cổng %d bận?), xem %s" % (a.port, work / "logs"))
        base = "http://127.0.0.1:%d" % a.port
        old_base = "http://127.0.0.1:%d" % (a.port + 1)
        if a.base_commit:   # khởi động SAU máy chủ chính: hai tiến trình cùng mở DB lúc khởi tạo thì một bên chết
            benv = dict(env, WEBAPP_PORT=str(a.port + 1), TRUENEST_LOG_DIR=str(work / "logs-base"))
            blog = open(work / "base-server.log", "w", encoding="utf-8")
            base_srv = subprocess.Popen([sys.executable, str(work / "base_tree" / "webapp" / "server.py")], cwd=str(work / "base_tree"),
                                        env=benv, stdout=blog, stderr=subprocess.STDOUT)
            if not wait_port(a.port + 1):
                raise SystemExit("webapp commit gốc không lên ở cổng %d, xem %s" % (a.port + 1, work / "base-server.log"))
            time.sleep(1.5)
        if base_srv is not None and base_srv.poll() is not None:
            raise SystemExit("webapp commit gốc đã thoát, xem %s" % (work / "logs-base"))
        todo = [s for s in screens(res["ids"], res["shares"], str(dbp)) if not a.only or s[0].startswith(tuple(a.only.split(",")))]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)

            def shoot(name, path, layout, w, scheme, variant, full):
                h = HEIGHTS.get(w, 900)
                mobile = w < 600
                ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                          is_mobile=mobile, has_touch=mobile, color_scheme=scheme)
                tg = FAKE_TG.replace("%SCHEME%", scheme).replace("%H%", str(h)).replace("%PLAT%", "android" if mobile else "tdesktop")
                ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=tg))
                host = old_base if (a.base_commit and variant.startswith("block")) else base
                if variant.startswith("block") and not a.base_commit:
                    for pat in ("**/static/v3/wide3.css*", "**/static/m/wide-m.css*", "**/static/v3/wide-share.css*"):
                        ctx.route(pat, lambda r: r.fulfill(status=200, content_type="text/css", body=""))
                if a.css:
                    body_css = Path(a.css).read_text(encoding="utf-8")
                    for pat in ("**/static/v3/wide3.css*", "**/static/v3/wide-share.css*"):
                        ctx.route(pat, lambda r, *_: r.fulfill(status=200, content_type="text/css", body=body_css))
                init = "localStorage.setItem('tn3.palette','cl');"
                if layout:
                    init += "localStorage.setItem('tn3.list','%s');" % layout
                ctx.add_init_script(init)
                page = ctx.new_page()
                errs, bad = [], []
                page.on("pageerror", lambda e: errs.append(str(e)[:200]))
                page.on("response", lambda r: bad.append("%s %s" % (r.status, r.url.split("?")[0])) if r.status >= 400 else None)
                sep = "&" if "?" in path else "?"
                if path.startswith("="):
                    page.goto(host + path[1:], wait_until="load")
                else:
                    page.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (host, path, sep, BROKER),
                              wait_until="load")
                page.wait_for_timeout(1800)
                # tắt hoạt ảnh (xương tải nhấp nháy, chuyển cảnh) để hai lần chụp so được
                page.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}")
                page.wait_for_timeout(150)
                tag = "sang" if scheme == "light" else "toi"
                if a.probe:
                    outline = page.evaluate(PROBE_JS)
                    (out / ("%s.outline.txt" % name)).write_text(outline, encoding="utf-8")
                    ctx.close()
                    return None, errs, bad
                fn = out / ("%s-%d-%s%s.png" % (name, w, tag, "" if variant == "real" else "-" + variant))
                page.screenshot(path=str(fn), full_page=full)
                ctx.close()
                return fn, errs, bad

            if a.mock:
                run_mock(a, browser, base, screens(res["ids"], res["shares"], str(dbp)), out)
                todo = []
            for w in [int(x) for x in a.widths.split(",")]:
                for scheme in a.schemes.split(","):
                    for name, path, layout in todo:
                        row = {"shot": name, "w": w, "scheme": scheme}
                        if a.pair:
                            fb, e1, b1 = shoot(name, path, layout, w, scheme, "block", True)
                            fr, e2, b2 = shoot(name, path, layout, w, scheme, "real", True)
                            row["diff"] = diff_count(fb, fr)
                            if a.noise:
                                fn2, _, _ = shoot(name, path, layout, w, scheme, "block2", True)
                                row["noise"] = diff_count(fb, fn2)
                            row["errors"], row["http"] = e1 + e2, sorted(set(b1 + b2))
                        else:
                            fr, e2, b2 = shoot(name, path, layout, w, scheme, "real", a.full)
                            row["errors"], row["http"] = e2, sorted(set(b2))
                        report.append(row)
                        print(json.dumps(row, ensure_ascii=False), flush=True)
            browser.close()
    finally:
        srv.terminate()
        srv.wait(timeout=10)
        if base_srv is not None:
            base_srv.terminate()
            base_srv.wait(timeout=10)
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.pair:
        changed = [r for r in report if r.get("diff")]
        print("tổng %d ảnh cặp, khác pixel: %d" % (len(report), len(changed)))


if __name__ == "__main__":
    main()
