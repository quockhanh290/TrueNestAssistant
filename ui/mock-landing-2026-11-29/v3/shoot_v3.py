"""Chup v3/index.html: moi man mot anh, danh so theo thu tu trang. 390 va 1280, sang va toi. Chay: python shoot_v3.py
Ten: V3-<NN>-<390|1280>-<sang|toi>-<khoi>.png trong shots/ (xoa anh cu truoc khi chup)."""
import pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
URL = (HERE / 'index.html').as_uri()
OUT = HERE / 'shots'
OUT.mkdir(exist_ok=True)
for f in OUT.glob('*.png'):
    f.unlink()
ORDER = ['top', 'b1', 'b2', 'b3', 'b4', 'b11', 'b12', 'b13', 'b14', 'e2e', 'why', 'sap-co', 'cta']
NAME = {'top': 'hero'}


def go(pg, bid):
    pg.evaluate("(id)=>{document.documentElement.style.scrollBehavior='auto';document.documentElement.style.scrollSnapType='none';document.getElementById(id).scrollIntoView()}", bid)
    pg.wait_for_timeout(300)


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h in ((390, 844), (1280, 800)):
        for scheme, sn in (('light', 'sang'), ('dark', 'toi')):
            pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 900 else 1)
            pg.goto(f'{URL}?scheme={scheme}&lang=vi'); pg.wait_for_timeout(700)
            for i, b in enumerate(ORDER, 1):
                go(pg, b)
                pg.screenshot(path=str(OUT / f'V3-{i:02d}-{w}-{sn}-{NAME.get(b, b)}.png'))
            ov = pg.evaluate('document.documentElement.scrollWidth>innerWidth')
            print(w, sn, 'tran ngang' if ov else 'ok')
            pg.close()
    br.close()
