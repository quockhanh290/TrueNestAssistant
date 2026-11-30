"""Dem chu hien thi: bo script/style. 'tat ca' = moi nut chu (ca tab/ngon ngu dang an); 'hien' = chu nhin thay o trang thai mac dinh."""
import pathlib
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).resolve().parent
JS = """() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n = 0, t;
 while (t = w.nextNode()) { const p = t.parentElement; if (['SCRIPT','STYLE','NOSCRIPT'].includes(p.tagName)) continue;
  n += t.textContent.trim().split(/\s+/).filter(Boolean).length; }
 return [n, document.body.innerText.trim().split(/\s+/).filter(Boolean).length]; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, f in (('cu', H.parent / 'index.html'), ('A', H / 'A.html'), ('B', H / 'B.html')):
        pg = b.new_page(viewport={'width': 1280, 'height': 800}); pg.goto(f.as_uri())
        a, v = pg.evaluate(JS); print(f'{name:3} tat ca={a:4d}  hien mac dinh={v:4d}'); pg.close()
    b.close()
