"""Chup mau Dong thoi gian: moi man mot anh 390x844. Chay: python shoot.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
# (ten tep, man, theme, cuon px)
SCREENS = [
    ("01-chon-cap-can-xem", "pick", "light", 0), ("02-tim-kiem", "found", "light", 0),
    ("03-cap-chua-ghi-deal", "gap", "light", 0), ("04-cap-chua-ghi-deal-cuon", "gap", "light", 330),
    ("05-cap-can-doi-trang-thai", "trace", "light", 0), ("06-loc-theo-can", "filter", "light", 0),
    ("07-cap-da-co-deal", "deal", "light", 0), ("08-du-lieu-cu", "old", "light", 0),
    ("09-hop-nhac-mg", "confirm", "light", 0),
    ("10a-dang-tai", "loading", "light", 0), ("10b-rong", "empty", "light", 0),
    ("10c-loi-mang", "error", "light", 0), ("10d-het-phien-401", "session", "light", 0),
    ("11-cap-chua-ghi-deal-toi", "gap", "dark", 0), ("12-chon-toi", "pick", "dark", 0),
    ("13-cap-chua-ghi-deal-cuon-toi", "gap", "dark", 330),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    for name, scr, th, sc in SCREENS:
        pg.goto("file:///" + HERE.replace("\\", "/") + "/timeline.html?theme=%s&screen=%s&scroll=%d" % (th, scr, sc))
        pg.wait_for_selector(".phone .tg-head")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(250)
        out = os.path.join(HERE, "%s.png" % name)
        pg.locator(".phone").screenshot(path=out)
        print(out)
    b.close()
