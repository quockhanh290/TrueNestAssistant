"""Chụp từng ảnh bài đăng từ index.html ra png/. Chạy: python ui/invite-post-2026-12-07/tools/render.py"""
import pathlib
from playwright.sync_api import sync_playwright
D = pathlib.Path(__file__).resolve().parent.parent
OUT = D / "png"; (OUT / "vuong").mkdir(parents=True, exist_ok=True)
NAMES = {"s1": "01-bia-1080x1350", "s1sq": "01b-bia-1080x1080", "s2": "02-dang-can", "s3": "03-khop-khach",
         "s4": "04-trang-gui-khach", "s5": "05-lich-xem", "s6": "06-tham-gia",
         "q1": "vuong/v1-bia", "q2": "vuong/v2-dang-can", "q3": "vuong/v3-khop-khach", "q4": "vuong/v4-ho-so-khach",
         "q5": "vuong/v5-lich-xem", "q6": "vuong/v6-da-ngon-ngu", "q7": "vuong/v7-lien-moi-gioi", "q8": "vuong/v12-tham-gia", "q9": "vuong/v8-trang-khach-nhan", "q10": "vuong/v9-gui-trong-chat", "q11": "vuong/v10-daisy-trong-nhom", "q12": "vuong/v11-trang-moi-gioi"}
with sync_playwright() as pw:
    b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 1400})
    pg.goto((D / "index.html").as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(800)
    for sid, name in NAMES.items():
        pg.locator("#" + sid).screenshot(path=str(OUT / f"{name}.png"))
        print(name)
    # kiểm phông thật sự nạp (không rơi về phông hệ thống)
    print(pg.evaluate("[...document.fonts].filter(f=>f.status=='loaded').map(f=>f.family+' '+f.weight).join(', ')"))
    b.close()
