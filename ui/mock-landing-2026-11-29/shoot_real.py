import sys, os, threading, pathlib
R = pathlib.Path(r'D:\TrueNest\TrueNestAssistant\.claude\worktrees\qa2-red-915eef')
sys.path[:0] = [str(R), str(R / 'webapp'), str(R / 'tests')]
os.environ['RENTER_BOT_USERNAME'] = 'truenest_sale_stagingbot'
os.environ['BOT_USERNAME'] = 'truenest_assistant_stagingbot'
import _layout
from webapp import server
srv = server.Server(('127.0.0.1', 0), server.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{port}/gioi-thieu'
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
for f in OUT.glob('*.png'): f.unlink()
from playwright.sync_api import sync_playwright
ORDER = ['top', 'b1', 'b2', 'b3', 'b4', 'renter', 'b12', 'b13', 'b14', 'e2e', 'why', 'sap-co', 'cta']
def go(pg, bid):
    pg.evaluate("(id)=>{document.documentElement.style.scrollBehavior='auto';document.documentElement.style.scrollSnapType='none';document.getElementById(id).scrollIntoView()}", bid)
    pg.wait_for_timeout(300)
with sync_playwright() as p:
    br = p.chromium.launch()
    pg = br.new_page(viewport={'width': 1200, 'height': 630}); pg.goto(URL + '?scheme=light&lang=vi'); pg.wait_for_timeout(800); go(pg, 'b1')
    pg.screenshot(path=str(R / 'webapp/static/landing/og.jpg'), type='jpeg', quality=85); pg.close()
    ext = []
    for w, h in ((390, 844), (1280, 800)):
        for scheme, sn in (('light', 'sang'), ('dark', 'toi')):
            pg = br.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 900 else 1)
            pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith(f'http://127.0.0.1:{port}') and not r.url.startswith('data:') else None)
            pg.goto(f'{URL}?scheme={scheme}&lang=vi'); pg.wait_for_timeout(900)
            for i, b in enumerate(ORDER, 1):
                go(pg, b); pg.screenshot(path=str(OUT / f'LP-{i:02d}-{w}-{sn}-{"hero" if b=="top" else b}.png'))
            print(w, sn, 'tran ngang' if pg.evaluate('document.documentElement.scrollWidth>innerWidth') else 'ok')
            pg.close()
    br.close()
print('ngoai host:', sorted(set(ext)))
srv.shutdown()
