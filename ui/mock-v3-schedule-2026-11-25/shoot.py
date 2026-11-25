"""Chup mau "Lich ranh" v3: moi man mot anh 390x844, sang + toi rieng. Chay: python shoot.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SCREENS = [
    ("01-chinh", "main"), ("01b-chinh-cuon-xuong", "scrolled"), ("02-sheet-chon-ngay", "sheet"), ("03-da-chon-3-gio", "picked"),
    ("04-dang-tai", "loading"), ("05-rong-het-gio", "empty"), ("05b-rong-chua-co-can", "nohome"),
    ("06-loi-mang", "error"), ("07-het-phien", "session"),
]
THEMES = (("sang", "light"), ("toi", "dark"))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    for name, scr in SCREENS:
        for vn, th in THEMES:
            pg.goto("file:///" + HERE.replace("\\", "/") + "/schedule.html?theme=%s&screen=%s" % (th, scr))
            pg.wait_for_selector(".phone .scroll")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            out = os.path.join(HERE, "%s-%s.png" % (name, vn))
            pg.locator(".phone").screenshot(path=out)
            print(out)
    b.close()
