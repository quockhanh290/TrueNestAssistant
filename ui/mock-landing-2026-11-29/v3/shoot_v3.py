"""Chup v3: moi khoi mot anh 390 sang (danh so); 1280 sang cho 3 khoi dau; 390 toi cho khoi 1. Chay: python shoot_v3.py"""
import pathlib
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'shots'; OUT.mkdir(exist_ok=True)
URL = (HERE / 'index.html').as_uri()
BLOCKS = ['b1', 'b2', 'b3', 'b4', 'b11', 'b12', 'b13', 'b14', 'b11e', 'sap-co']


def go(pg, bid):
    pg.evaluate("(id)=>{document.documentElement.style.scrollBehavior='auto';document.documentElement.style.scrollSnapType='none';document.getElementById(id).scrollIntoView()}", bid)
    pg.wait_for_timeout(350)


with sync_playwright() as p:
    br = p.chromium.launch()
    def page(w, h, scheme, lang='vi'):
        pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 900 else 1)
        pg.goto(f'{URL}?scheme={scheme}&lang={lang}'); pg.wait_for_timeout(700); return pg
    pg = page(390, 844, 'light')
    for i, b in enumerate(BLOCKS, 1):
        if b == 'b11e':
            pg.close(); pg = page(390, 844, 'light', 'en')
        go(pg, b)
        pg.screenshot(path=str(OUT / f'V3-{i:02d}-390-sang-{b}.png'))
        ov = pg.evaluate("document.documentElement.scrollWidth>innerWidth")
        print(b, 'tran ngang' if ov else 'ok')
    pg.close()
    pg = page(390, 844, 'dark'); go(pg, 'b1'); pg.screenshot(path=str(OUT / 'V3-11-390-toi-b1.png')); pg.close()
    pg = page(1280, 800, 'light')
    for i, b in enumerate(['b1', 'b2', 'b3'], 1):
        go(pg, b); pg.screenshot(path=str(OUT / f'V3-{11 + i:02d}-1280-sang-{b}.png'))
    pg.close()
    for w, h, tag in ((390, 844, '390'), (1280, 800, '1280')):
        for lang in ('vi', 'en'):
            pg = page(w, h, 'light', lang)
            for bid, nm in (('top', 'hero'), ('e2e', 'e2e'), ('why', 'why'), ('cta', 'cta')):
                go(pg, bid); pg.screenshot(path=str(OUT / f'V3-{tag}-sang-{nm}-{lang}.png'))
                print(nm, lang, tag, 'tran ngang' if pg.evaluate("document.documentElement.scrollWidth>innerWidth") else 'ok')
            pg.close()
    br.close()
