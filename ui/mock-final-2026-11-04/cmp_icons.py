"""Ghép shots/cmp-icons-{light,dark}.png (4 cột) và đo chiều rộng dòng thông số. Cần cổng 8792 + shot_after.py."""
import os, json
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "shots")
COLS = [("list", "list (chữ)"), ("list-icons", "list-icons"), ("matches", "matches (chữ)"), ("matches-icons", "matches-icons")]
for sch in ("light", "dark"):
    ims = [Image.open(os.path.join(S, "%s-%s-first.png" % (m, sch))) for m, _ in COLS]
    w, h = ims[0].size; top = 70; gap = 24
    bg = (18, 24, 30) if sch == "dark" else (225, 230, 235); fg = (255, 255, 255) if sch == "dark" else (20, 28, 38)
    cv = Image.new("RGB", (4 * w + 5 * gap, h + top + gap), bg); d = ImageDraw.Draw(cv)
    try: ft = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
    except Exception: ft = None
    for i, ((m, t), im) in enumerate(zip(COLS, ims)):
        x = gap + i * (w + gap); d.text((x, 16), t, fill=fg, font=ft); cv.paste(im, (x, top))
    cv.save(os.path.join(S, "cmp-icons-%s.png" % sch))
JS = """() => [...document.querySelectorAll('.card')].map(c => { const s = c.querySelector('.card__spec'), p = c.querySelector('.card__price'), col = s.closest('.card__body').getBoundingClientRect();
 const rg = document.createRange(); rg.selectNodeContents(s); const items = [...s.children]; const last = items.length ? items[items.length-1].getBoundingClientRect().right : rg.getBoundingClientRect().right;
 const ext = items.length ? last : rg.getBoundingClientRect().right; const w = Math.round((ext - s.getBoundingClientRect().left)*10)/10;
 return {w: w, empty: Math.round((col.right - ext)*10)/10, priceBase: null}; })"""
res = {}
with sync_playwright() as p:
    br = p.chromium.launch(); 
    for m, _ in COLS:
        pg = br.new_page(viewport={"width": 390, "height": 844}); pg.goto("http://127.0.0.1:8792/UI/mock-final-2026-11-04/%s.html" % m); pg.evaluate("document.fonts.ready.then(()=>1)")
        res[m] = pg.evaluate(JS); pg.close()
    br.close()
for m, v in res.items(): print(m, "rong:", [c["w"] for c in v], "trong:", [c["empty"] for c in v])
