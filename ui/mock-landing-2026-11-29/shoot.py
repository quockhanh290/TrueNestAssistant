"""Chup mau landing: moi anh mot tep danh so, moi anh la mot man (khong ghep to). Chay: python shoot.py
Cac khoi trong mot phan duoc gom theo thu tu, cat o ranh gioi khoi, moi anh cao toi da MAXH px."""
import pathlib
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'shots'; OUT.mkdir(exist_ok=True)
URL = (HERE / 'index.html').as_uri()
UNITS = '.sec-head, .feat, .textcard, .soon-box, .cta-row, .langs, .faqcols, .bots, .todo, footer'
# (rong, scheme, [(tenphan, lang, selector)])
SETS = [
 (390, 'light', 844, 1700, [('dau-trang','vi','.hero'),('moi-gioi','vi','#moi-gioi'),('khach-vi','vi','#khach'),('khach-en','en','#khach'),('hoi-dap','vi','#hoi-dap'),('mo-bot','vi','#mo-bot')]),
 (390, 'dark', 844, 1700, [('dau-trang','vi','.hero'),('moi-gioi','vi','#moi-gioi'),('khach-en','en','#khach'),('hoi-dap-mo-bot','vi','#hoi-dap')]),
 (1280, 'light', 800, 1500, [('dau-trang','vi','.hero'),('moi-gioi','vi','#moi-gioi'),('khach-vi','vi','#khach'),('khach-en','en','#khach'),('hoi-dap','vi','#hoi-dap'),('mo-bot','vi','#mo-bot')]),
]
n = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, sch, h, maxh, parts in SETS:
        for name, lang, sel in parts:
            pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 500 else 1)
            pg.goto(f'{URL}?scheme={sch}&lang={lang}'); pg.add_style_tag(content='.top{position:static!important}')
            pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(300)
            if sel == '.hero':
                boxes = [pg.locator(sel).bounding_box()]
            else:
                boxes = pg.evaluate('''([sel,u])=>{const r=[];document.querySelectorAll(sel+' *').forEach(e=>{if(e.matches(u)&&e.offsetParent){const b=e.getBoundingClientRect();r.push({x:0,y:b.top+scrollY,width:innerWidth,height:b.height})}});return r}''', [sel, UNITS])
                if sel == '#mo-bot': boxes = [dict(b_, ) for b_ in boxes]
            # gom thanh trang
            pages = []; cur = None
            for bx in boxes:
                if cur is None: cur = [bx['y'], bx['y'] + bx['height']]; continue
                if bx['y'] + bx['height'] - cur[0] > maxh: pages.append(cur); cur = [bx['y'], bx['y'] + bx['height']]
                else: cur[1] = bx['y'] + bx['height']
            pages.append(cur)
            for i, (y0, y1) in enumerate(pages, 1):
                n += 1; suffix = f'-{i}' if len(pages) > 1 else ''
                f = OUT / f'{n:02d}-{w}-{"sang" if sch=="light" else "toi"}-{name}{suffix}.png'
                pg.screenshot(path=str(f), full_page=True, clip={'x': 0, 'y': max(y0 - 12, 0), 'width': w, 'height': y1 - y0 + 24})
            ov = pg.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
            print(w, sch, name, len(pages), 'anh; tran ngang', ov); pg.close()
    b.close()
