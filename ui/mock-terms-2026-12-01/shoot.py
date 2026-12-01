"""Chụp 390x844 mẫu Điều khoản (8 màn x sáng/tối). Chạy: python ui/mock-terms-2026-12-01/shoot.py"""
import http.server
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
STATIC = HERE.parents[1] / "webapp" / "static"
NAMES = {"01": "dieu-khoan-chua-dong-y", "02": "da-dong-y", "03": "phien-ban-moi", "04": "dong-y-xong-tiep-tuc",
         "05": "dang-tai", "06": "loi-mang", "07": "het-phien-401", "08": "the-goi-premium"}


class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split("?")[0]
        if p.startswith("/static/"):
            return str(STATIC / p[len("/static/"):])
        return str(HERE / p.lstrip("/"))

    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/terms.html" % srv.server_address[1]
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
            for k, n in NAMES.items():
                pg = ctx.new_page()
                pg.goto("%s?s=%s&scheme=%s" % (base, k, scheme))
                pg.evaluate("document.fonts.ready")
                pg.wait_for_timeout(400)
                pg.screenshot(path=str(out / ("%s-%s-%s.png" % (k, n, "sang" if scheme == "light" else "toi"))))
                pg.close()
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
