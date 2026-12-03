# -*- coding: utf-8 -*-
"""Chụp các mẫu ở 390×844 bằng Chromium headless (Playwright).

Mở máy chủ HTTP tạm ở gốc repo (phông và ảnh phải qua http, file:// chặn phông).
Ra: NN-ten.png (khung đầu 390×844), NN-ten-full.png (cả trang), và bản tối cho 02; ảnh đối chiếu ref-quan-ly-can-<kiểu>.png lấy từ mẫu duyệt v3.
Chạy: python UI/mock-broker-kho-2026-12-03/shoot.py
"""
import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
NAMES = ["01-kho-H1-toi-gian", "02-kho-H2-anh-bia", "03b-kieu-day", "03c-kieu-luoi", "03d-kieu-anh-lon",
         "05-free-chua-ung", "06-caidat-trang-kho", "07-ban-do", "08-the-link"]
DARK = {"02-kho-H2-anh-bia"}
REF = "ui/mock-v3-hybrid-2026-11-16/index.html"  # mẫu duyệt: màn "2 · Danh sách căn"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(REPO)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/ui/{HERE.name}/"
    root = f"http://127.0.0.1:{srv.server_address[1]}/"
    bad = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                 color_scheme=scheme)
            page = ctx.new_page()
            page.on("response", lambda r: bad.append(r.url) if r.status >= 400 else None)
            for n in NAMES:
                if scheme == "dark" and n not in DARK:
                    continue
                suffix = "-toi" if scheme == "dark" else ""
                page.goto(base + n + ".html" + ("#dark" if scheme == "dark" else ""))
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(300)
                page.screenshot(path=str(HERE / f"{n}{suffix}.png"))
                page.screenshot(path=str(HERE / f"{n}{suffix}-full.png"), full_page=True)
                over = page.evaluate("document.documentElement.scrollWidth")
                fonts = page.evaluate("[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+' '+f.weight).join(', ')")
                print(n + suffix, "scrollWidth", over, "| fonts:", fonts)
            ctx.close()
        ctx = br.new_context(viewport={"width": 1400, "height": 1000}, device_scale_factor=1)
        page = ctx.new_page()
        page.goto(root + REF)
        page.wait_for_timeout(800)
        for k in ("chat", "dense", "luoi", "anh"):
            page.evaluate("k => document.documentElement.setAttribute('data-list', k)", k)
            page.wait_for_timeout(200)
            page.locator('[data-screen="list"]').screenshot(path=str(HERE / f"ref-quan-ly-can-{k}.png"))
            print("ref", k)
        ctx.close()
        br.close()
    srv.shutdown()
    print("404s:", sorted(set(u for u in bad if "/static/v2/fonts/" not in u)) or "none")


if __name__ == "__main__":
    main()
