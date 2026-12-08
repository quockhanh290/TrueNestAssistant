"""Chụp từng màn mẫu thành ảnh PNG riêng, đánh số. Chạy: python shoot.py  (cần playwright + chromium).
Không đụng DB hay máy chủ: mở thẳng các tệp .html tĩnh."""
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
L, P = (1280, 800), (820, 1180)
SHOTS = [  # (số, tệp, khổ, tên)
    ("01", "quan-tri-tong-quan.html", L, "tong-quan-1280-toi"),
    ("02", "quan-tri-tong-quan.html", P, "tong-quan-820-toi"),
    ("03", "quan-tri-tong-quan-sang.html", L, "tong-quan-1280-sang"),
    ("04", "mg.html", L, "danh-sach-mg-chi-tiet-1280-toi"),
    ("05", "mg.html", P, "danh-sach-mg-chi-tiet-820-toi"),
    ("06", "kho.html", L, "kho-cham-cap-1280-toi"),
    ("07", "kho.html", P, "kho-cham-cap-820-toi"),
    ("08", "ops.html", L, "ops-nhat-ky-1280-toi"),
    ("09", "ops.html", P, "ops-nhat-ky-820-toi"),
    ("10", "pilot.html", L, "pilot-1280-toi"),
    ("11", "pilot.html", P, "pilot-820-toi"),
    ("12", "timeline.html", L, "dong-thoi-gian-1280-toi"),
    ("13", "timeline.html", P, "dong-thoi-gian-820-toi"),
    ("14", "tong-quan-menu2.html", L, "menu2-tong-quan-1280-toi"),
    ("15", "tong-quan-menu2.html", P, "menu2-tong-quan-820-toi"),
    ("16", "kho-menu2.html", L, "menu2-kho-1280-toi"),
    ("17", "kho-menu2.html", P, "menu2-kho-820-toi"),
]

with sync_playwright() as p:
    b = p.chromium.launch()
    for num, f, (w, h), name in SHOTS:
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.goto((HERE / f).as_uri())
        pg.wait_for_timeout(400)
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=str(HERE / f"{num}-{name}.png"))
        pg.close()
    b.close()
print("xong", len(SHOTS))
