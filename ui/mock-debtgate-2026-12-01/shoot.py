"""Chup mau DEBTGATE: moi man mot anh 390x844. Chay: python shoot.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SCREENS = [
    ("01-tin-bot-doi-no", "chatblocked", "light"), ("02-pay-khung-dau", "pay", "light"),
    ("03-da-chon-anh", "picked", "light"), ("04-dang-ai-kiem", "checking", "light"),
    ("05-khong-phai-bill", "notbill", "light"), ("06-da-gui-cho-duyet", "sent", "light"),
    ("07a-dang-tai", "loading", "light"), ("07b-rong-khong-no", "empty", "light"),
    ("07c-loi-mang", "error", "light"), ("07d-het-phien-401", "session", "light"),
    ("08-trang-chinh-dong-phi", "hub", "light"), ("09-pay-khung-dau-toi", "pay", "dark"),
    ("10-pay-bi-tu-choi", "rejected", "light"), ("11-tin-bot-da-duyet", "chatok", "light"),
    ("12-tin-bot-tu-choi", "chatno", "light"), ("13-tin-nhac-no-admin", "chatremind", "light"),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    for name, scr, th in SCREENS:
        pg.goto("file:///" + HERE.replace("\\", "/") + "/debtgate.html?theme=%s&screen=%s" % (th, scr))
        pg.wait_for_selector(".phone .tg-head")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(250)
        out = os.path.join(HERE, "%s.png" % name)
        pg.locator(".phone").screenshot(path=out)
        print(out)
    b.close()
