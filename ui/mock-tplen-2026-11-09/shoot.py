import os, threading, http.server, functools
from playwright.sync_api import sync_playwright
ROOT = r'D:\TrueNest\TrueNestAssistant'
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
out = 'UI/mock-tplen-2026-11-09/'
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 760}, device_scale_factor=2)
    # tokens.css trỏ phông bằng đường dẫn tuyệt đối /static/v2/... (do máy chủ app); ở đây ánh xạ về webapp/.
    pg.route('**/static/v2/fonts/**', lambda r: r.continue_(url=r.request.url.replace('/static/v2/', '/webapp/static/v2/')))
    base = f'http://127.0.0.1:{port}/{out}'
    for v in 'abc':
        for t, tn in (('light', 'sang'), ('dark', 'toi')):
            for s in ('default', 'manual', 'none'):
                pg.goto(f'{base}{v}.html?s={s}&t={t}')
                pg.evaluate('document.fonts.ready')
                pg.wait_for_timeout(400)
                pg.screenshot(path=ROOT + '\\' + (out + f'{v}-{tn}-{s}.png').replace('/', '\\'))
            if v == 'c':
                pg.goto(f'{base}c.html?s=manual&t={t}&sheet=1')
                pg.evaluate('document.fonts.ready')
                pg.wait_for_timeout(400)
                pg.screenshot(path=ROOT + '\\' + (out + f'c-{tn}-sheet.png').replace('/', '\\'))
    b.close()
