"""Mo v4/export/index.html bang file://, kiem 8 demo + nut + khong loi console, quay video moi demo 390x844 (sang; b1 them toi)."""
import pathlib, shutil, sys, time
from playwright.sync_api import sync_playwright
H = pathlib.Path(__file__).resolve().parent
URL = (H / 'export/index.html').as_uri()
V = H / 'video'
if V.exists(): shutil.rmtree(V)
V.mkdir()
IDS = ['b1', 'b2', 'b3', 'b4', 'e11', 'e12', 'e13', 'e14']
SEC = {'b1': 'b1', 'b2': 'b2', 'b3': 'b3', 'b4': 'b4', 'e11': 'renter', 'e12': 'b12', 'e13': 'b13', 'e14': 'b14'}
bad = []
with sync_playwright() as p:
    br = p.chromium.launch()
    jobs = [(i, 'light', i) for i in IDS] + [('b1', 'dark', 'b1-toi')]
    for d, scheme, name in jobs:
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, record_video_dir=str(V / '_t'), record_video_size={'width': 390, 'height': 844})
        pg = ctx.new_page()
        pg.on('console', lambda m: bad.append((name, m.text)) if m.type in ('error', 'warning') else None)
        pg.on('pageerror', lambda e: bad.append((name, str(e))))
        pg.on('requestfailed', lambda r: bad.append((name, 'reqfail ' + r.url)))
        pg.goto(f'{URL}?scheme={scheme}&lang=vi'); pg.wait_for_timeout(900)
        sec = f'#{SEC[d]}'
        pg.evaluate("(s)=>{document.documentElement.style.scrollBehavior='auto';document.querySelector(s).scrollIntoView()}", sec)
        t0 = time.time()
        dm = f'.dm[data-demo="{d}"]'
        pg.wait_for_function("(q)=>{var e=document.querySelector(q),S=e._d.sc.steps;return S.some(s=>s.k==='app')?(e.dataset.tab==='app'&&[].some.call(e.querySelectorAll('.dm-app img'),function(m){return m.src.indexOf(S[S.length-1].img)>=0})):e.querySelectorAll('.dm-m').length>=S.filter(s=>s.k==='msg').length}", arg=dm, timeout=60000)
        t_run = time.time() - t0
        pg.wait_for_timeout(1500)
        msgs = pg.evaluate("(q)=>document.querySelectorAll(q+' .dm-m').length", dm)
        if scheme == 'light':  # kiem tab + phat lai
            pg.click(dm + ' .dm-tabs button:first-child'); tabc = pg.evaluate("(q)=>document.querySelector(q).dataset.tab", dm)
            pg.click(dm + ' .dm-re'); pg.wait_for_timeout(2500)
            replay = pg.evaluate("(q)=>document.querySelectorAll(q+' .dm-m').length", dm)
            print(name, 'tin', msgs, 'chay_den_app %.1fs' % t_run, 'tab->', tabc, 'phatlai_sau2.5s', replay)
        else:
            print(name, 'tin', msgs, 'chay_den_app %.1fs' % t_run)
        vid = pg.video.path(); ctx.close()
        shutil.move(vid, V / f'{name}.webm')
    br.close()
shutil.rmtree(V / '_t', ignore_errors=True)
print('loi console:', bad or 'khong')
