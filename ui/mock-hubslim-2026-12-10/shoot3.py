"""HUBSLIM luot 3: chup D theo so viec. python shoot3.py -> 15..20 *.png + do3.json (cung may chu cuc bo nhu shoot.py)."""
import http.server, socketserver, threading, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, p):
        p = p.split('?')[0].split('#')[0]
        if p.startswith('/static/'):
            return os.path.join(ROOT, 'webapp', 'static', p[8:].replace('/', os.sep))
        return os.path.join(HERE, p.lstrip('/').replace('/', os.sep))

    def log_message(self, *a):
        pass


srv = socketserver.TCPServer(('127.0.0.1', 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
from playwright.sync_api import sync_playwright

SHOTS = [('dn_a', 'dark', '15-D-nhieu-a-luoi-2x2-toi'), ('dn_b', 'dark', '16-D-nhieu-b-3o-xem-tat-ca-toi'), ('dn_b', 'light', '17-D-nhieu-b-3o-xem-tat-ca-sang'),
         ('d1', 'dark', '18-D-1-viec-toi'), ('d2', 'dark', '19-D-2-viec-toi'), ('d0', 'dark', '20-D-khong-viec-toi')]
out = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for key, scheme, name in SHOTS:
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto('http://127.0.0.1:%d/%s.html?scheme=%s' % (port, key, scheme))
        pg.wait_for_function('document.fonts.status=="loaded" && window.__ready===true')
        pg.wait_for_timeout(250)
        out[name] = pg.evaluate('window.__measure()')
        pg.screenshot(path=os.path.join(HERE, name + '.png'))
        ctx.close()
    br.close()
json.dump(out, open(os.path.join(HERE, 'do3.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
srv.shutdown()
for k, v in out.items():
    print(k, {a: b for a, b in v.items() if a != 'mono_text'}, v['mono_text'])
