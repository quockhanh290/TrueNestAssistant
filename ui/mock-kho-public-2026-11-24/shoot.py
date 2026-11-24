"""Chup anh mau kho cong khai: moi trang 390x844 sang + toi (khung dau), desktop 1280 sang. Chay: python shoot.py
Chi mo tep cuc bo; moi yeu cau mang ngoai file:// bi chan."""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
SHOTS = [  # (so, trang, kieu, rong, cao, toan trang)
    ("01", "list", "sang", 390, 844, False), ("02", "list", "toi", 390, 844, False),
    ("03", "detail", "sang", 390, 844, False), ("04", "detail", "toi", 390, 844, False),
    ("05", "detail", "sang-ca-trang", 390, 844, True),
    ("06", "list", "desktop", 1280, 900, False), ("07", "detail", "desktop", 1280, 900, False),
    ("08", "states", "dang-tai", 390, 844, False), ("09", "states", "rong", 390, 844, False),
    ("10", "states", "loi-mang", 390, 844, False), ("11", "states", "429", 390, 844, False),
]
STATE = {"dang-tai": "loading", "rong": "empty", "loi-mang": "error", "429": "limited"}
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for num, page_name, kind, w, h, full in SHOTS:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 500 else 1)
        page = ctx.new_page()
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        url = "file:///" + os.path.join(HERE, page_name + ".html").replace("\\", "/") + ("#dark" if kind == "toi" else "") + ("#state=" + STATE[kind] if kind in STATE else "")
        page.goto(url)
        page.evaluate("document.fonts.ready")
        if full:  # anh ca trang: dat thanh ghim xuong cuoi trang thay vi giua anh
            page.add_style_tag(content=".bar{position:static}.pad{display:none}")
        page.wait_for_timeout(300)
        name = f"{num}-{page_name}-{kind}-{w}.png"
        page.screenshot(path=os.path.join(OUT, name), full_page=full)
        print(name)
        ctx.close()
    b.close()
