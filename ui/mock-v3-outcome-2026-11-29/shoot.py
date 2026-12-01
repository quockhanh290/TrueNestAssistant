"""Chup mau "Ket qua buoi xem" v3: moi man mot anh 390x844, sang + toi rieng. Chay: python shoot.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SCREENS = [
    ("01-chinh", "main"), ("02-moi-vao-chua-chon", "fresh"), ("03-xac-nhan-khach-khong-den", "noshow"),
    ("04-da-luu", "saved"), ("05-sau-khach-khong-den", "afterno"), ("06-dang-tai", "loading"),
    ("07-rong-da-co-ket-qua", "empty"), ("08-loi-mang", "error"), ("09-het-phien", "session"),
    ("10-loi-vao-lich-xem", "list"),
]
THEMES = (("sang", "light"), ("toi", "dark"))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    for name, scr in SCREENS:
        for vn, th in THEMES:
            pg.goto("file:///" + HERE.replace("\\", "/") + "/outcome.html?theme=%s&screen=%s" % (th, scr))
            pg.wait_for_selector(".phone .tg-head")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            out = os.path.join(HERE, "%s-%s.png" % (name, vn))
            pg.locator(".phone").screenshot(path=out)
            print(out)
    b.close()
