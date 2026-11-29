"""Chup huong A, B. Moi anh mot tep. Chay: python shoot_v2.py"""
import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).resolve().parent; OUT = H / 'shots'; OUT.mkdir(exist_ok=True)
# (ten tep, trang, query, rong, cao, full)
J = [
 ('A-01-390-sang-du-trang-vi', 'A', 'scheme=light', 390, 844, True),
 ('A-02-390-sang-du-trang-nguoi-thue-en', 'A', 'scheme=light&lang=en', 390, 844, True),
 ('A-03-390-toi-khung-dau', 'A', 'scheme=dark', 390, 844, False),
 ('A-04-1280-sang-du-trang-vi', 'A', 'scheme=light', 1280, 800, True),
 ('A-05-1280-sang-du-trang-nguoi-thue-en', 'A', 'scheme=light&lang=en', 1280, 800, True),
 ('B-01-390-sang-du-trang-tab-moi-gioi', 'B', 'scheme=light', 390, 844, True),
 ('B-02-390-sang-du-trang-tab-nguoi-thue-vi', 'B', 'scheme=light&tab=kh', 390, 844, True),
 ('B-03-390-sang-du-trang-tab-nguoi-thue-en', 'B', 'scheme=light&tab=kh&lang=en', 390, 844, True),
 ('B-04-390-toi-khung-dau', 'B', 'scheme=dark', 390, 844, False),
 ('B-05-1280-sang-du-trang-tab-moi-gioi', 'B', 'scheme=light', 1280, 800, True),
 ('B-06-1280-sang-du-trang-tab-nguoi-thue-vi', 'B', 'scheme=light&tab=kh', 1280, 800, True),
 ('B-07-1280-sang-du-trang-tab-nguoi-thue-en', 'B', 'scheme=light&tab=kh&lang=en', 1280, 800, True),
]
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, page, q, w, h, full in J:
        pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 500 else 1)
        pg.goto(f'{(H / (page + ".html")).as_uri()}?{q}'); pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(300)
        pg.screenshot(path=str(OUT / f'{name}.png'), full_page=full)
        ov = pg.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth')
        print(name, 'cao', pg.evaluate('document.documentElement.scrollHeight'), 'tran ngang', ov); pg.close()
    b.close()
