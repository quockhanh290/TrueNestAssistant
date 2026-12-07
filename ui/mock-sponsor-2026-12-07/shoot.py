"""Chup mau CAN TAI TRO: moi man mot anh 390x844. Chay: python shoot.py"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
L, D = "light", "dark"
SCREENS = [
    ("01-tin-bot-gui-can-tai-tro", "chatfull", L), ("02-chon-can-tai-tro", "pick", L),
    ("02b-chua-chon-khong-nut-day", "picknone", L), ("03-xac-nhan-showconfirm", "confirm", L),
    ("04-da-gui-giu-credit", "sentok", L), ("05-het-credit", "nocredit", L),
    ("06-ho-so-credit-tai-tro", "profile", L), ("07-nap-credit", "topup", L),
    ("08-da-gui-anh-cho-duyet", "topupsent", L), ("09-tin-bot-da-cong-credit", "chatadded", L),
    ("10-tin-bot-khach-da-mo-da-tru", "chatspent", L), ("11-tin-bot-7-ngay-khong-tru", "chatnotopen", L),
    ("12-tin-bot-ops-duyet-tu-choi", "chatops", L),
    ("13a-chon-dang-tai", "pickloading", L), ("13b-chon-rong", "pickempty", L),
    ("13c-chon-loi-mang", "pickerror", L), ("13d-chon-het-phien-401", "picksession", L),
    ("14a-nap-dang-tai", "toploading", L), ("14b-nap-rong-chua-mo", "topempty", L),
    ("14c-nap-loi-mang", "toperror", L), ("14d-nap-het-phien-401", "topsession", L),
    ("15-nap-credit-toi", "topup", D),
    ("16-khach-the-nhap-chua-tich", "draftoff", L), ("17-khach-the-nhap-da-tich", "drafton", L),
    ("18-khach-trang-de-xuat-muc-tai-tro", "offers", L), ("19-khach-chi-tiet-can-tai-tro", "detail", L),
    ("20-khach-form-nhu-cau-o-tich", "form", L), ("21-khach-rieng-tu-cong-tac", "privacy", L),
    ("22-khach-trang-de-xuat-toi", "offers", D),
    ("23-quan-tri-tien-va-goi", "admin", L),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1)
    for name, scr, th in SCREENS:
        pg.goto("file:///" + HERE.replace("\\", "/") + "/mock.html?theme=%s&screen=%s" % (th, scr))
        pg.wait_for_selector(".phone .tg-head")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(250)
        out = os.path.join(HERE, "%s.png" % name)
        pg.locator(".phone").screenshot(path=out)
        print(out)
    b.close()
