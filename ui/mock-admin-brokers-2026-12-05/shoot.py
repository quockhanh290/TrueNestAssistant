"""Chup mau Quan tri > Moi gioi: moi man mot anh PNG rieng. Chay: python shoot.py
Phone 390x844, desktop 1280 rong. Kiem tra tran ngang va ma hex trong css/html."""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shots")
os.makedirs(OUT, exist_ok=True)
# (ten, man, theme, kho, cuon px, cao px cho desktop, ma MG)
S = [
    ("01-hub-quan-tri-sang", "hub", "light", "phone", 0, 0, 1),
    ("02-danh-sach-sang", "list", "light", "phone", 0, 0, 1),
    ("03-danh-sach-cuon-sang", "list", "light", "phone", 560, 0, 1),
    ("04-loc-can-chu-y-sang", "filter", "light", "phone", 0, 0, 1),
    ("05-tim-kiem-sang", "search", "light", "phone", 0, 0, 1),
    ("06-tim-khong-thay-sang", "searchnone", "light", "phone", 0, 0, 1),
    ("07a-dang-tai-sang", "loading", "light", "phone", 0, 0, 1),
    ("07b-rong-sang", "empty", "light", "phone", 0, 0, 1),
    ("07c-loi-mang-sang", "error", "light", "phone", 0, 0, 1),
    ("07d-het-phien-401-sang", "session", "light", "phone", 0, 0, 1),
    ("08-chi-tiet-sang", "detail", "light", "phone", 0, 0, 1),
    ("09-chi-tiet-cuon-sang", "detail", "light", "phone", 560, 0, 1),
    ("10-chi-tiet-canh-bao-sang", "detail", "light", "phone", 0, 0, 8),
    ("11-hub-quan-tri-toi", "hub", "dark", "phone", 0, 0, 1),
    ("12-danh-sach-toi", "list", "dark", "phone", 0, 0, 1),
    ("13-chi-tiet-toi", "detail", "dark", "phone", 0, 0, 1),
    ("14-chi-tiet-cuon-toi", "detail", "dark", "phone", 560, 0, 1),
    ("15a-dang-tai-toi", "loading", "dark", "phone", 0, 0, 1),
    ("15b-rong-toi", "empty", "dark", "phone", 0, 0, 1),
    ("15c-loi-mang-toi", "error", "dark", "phone", 0, 0, 1),
    ("15d-het-phien-401-toi", "session", "dark", "phone", 0, 0, 1),
    ("20-bang-rong-sang", "list", "light", "desk", 0, 1340, 1),
    ("21-bang-rong-toi", "list", "dark", "desk", 0, 1340, 1),
    ("22-chi-tiet-rong-sang", "detail", "light", "desk", 0, 700, 3),
    ("23-chi-tiet-rong-toi", "detail", "dark", "desk", 0, 700, 3),
    ("24a-bang-dang-tai-sang", "loading", "light", "desk", 0, 800, 1),
    ("24b-bang-rong-sang", "empty", "light", "desk", 0, 800, 1),
    ("24c-bang-loi-mang-sang", "error", "light", "desk", 0, 800, 1),
    ("24d-bang-het-phien-401-sang", "session", "light", "desk", 0, 800, 1),
]

issues = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, scr, th, w, sc, h, who in S:
        d = w == "desk"
        pg = b.new_page(viewport={"width": 1280 if d else 390, "height": h or 844}, device_scale_factor=1 if d else 2)
        pg.goto("file:///" + HERE.replace("\\", "/") + "/brokers.html?theme=%s&screen=%s&w=%s&scroll=%d&who=%d" % (th, scr, w, sc, who))
        pg.wait_for_function("window.__ready===true")
        if d:
            pg.evaluate("h => document.getElementById('fr').style.height = h + 'px'", h)
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(250)
        ov = pg.evaluate("document.getElementById('in').scrollWidth - document.getElementById('in').clientWidth")
        if ov > 0:
            issues.append("%s: tran ngang %dpx" % (name, ov))
        pg.locator("#fr").screenshot(path=os.path.join(OUT, name + ".png"))
        pg.close()
    b.close()

for f in ("brokers.css", "brokers.html"):
    t = open(os.path.join(HERE, f), encoding="utf-8").read()
    for m in re.findall(r"#[0-9a-fA-F]{3,6}\b", t):
        issues.append("%s: co ma hex %s" % (f, m))
print("so anh:", len(S))
print("van de:", issues or "khong")
