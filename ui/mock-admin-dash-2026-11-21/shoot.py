"""Chụp 390px sáng + tối: khung đầu (first) và toàn trang (full), kiểm tràn ngang và mã hex. Cần playwright.
Dựng lại: python build.py && python shoot.py"""
import http.server, os, re, socketserver, threading
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SCREENS = ["hub", "list", "pair", "pair-diff", "merge", "preview", "posted", "old", "metrics", "metrics-empty", "metrics-loading", "metrics-error", "metrics-401", "gallery", "gallery3", "compare", "viewer", "stock", "labeled", "st-loading", "st-loading-pair", "st-empty", "st-error", "st-401", "st-403"]


class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split("?")[0]
        if p.startswith("/static/"):
            return os.path.join(REPO, "webapp", p.lstrip("/"))
        return os.path.join(REPO, p.lstrip("/"))

    def log_message(self, *a): pass


srv = socketserver.TCPServer(("127.0.0.1", 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/UI/mock-admin-dash-2026-11-21/" % port
SH = os.path.join(HERE, "shots")
os.makedirs(SH, exist_ok=True)
with sync_playwright() as p:
    br = p.chromium.launch()
    for sid in SCREENS:
        for sch in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.goto(BASE + sid + ".html", wait_until="load")
            pg.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", sch)
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            h = pg.evaluate("[document.documentElement.scrollWidth - 390, document.documentElement.scrollHeight]")
            pg.screenshot(path=os.path.join(SH, "%s-%s-first.png" % (sid, sch)))
            if h[1] > 844:
                pg.screenshot(path=os.path.join(SH, "%s-%s-full.png" % (sid, sch)), full_page=True)
            print(sid, sch, "tran-ngang", h[0], "cao", h[1])
            ctx.close()
    # cổng: không hex
    for sid in SCREENS + ["index"]:
        t = open(os.path.join(HERE, sid + ".html"), encoding="utf-8").read()
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", t), sid
    for f in ("mock.css", "adm.css", "adm2.css", "adm3.css", "board.css"):
        t = open(os.path.join(HERE, f), encoding="utf-8").read()
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", t), f
    # bảng tổng
    ctx = br.new_context(viewport={"width": 1700, "height": 900})
    for sch in ("light", "dark"):
        pg = ctx.new_page()
        pg.goto(BASE + "index.html", wait_until="load")
        pg.evaluate("s => {document.documentElement.dataset.scheme=s; document.querySelectorAll('iframe').forEach(f=>f.contentDocument.documentElement.dataset.scheme=s)}", sch)
        pg.wait_for_timeout(700)
        pg.screenshot(path=os.path.join(SH, "board-%s.png" % sch), full_page=True)
    br.close()
print("hex: sach")
