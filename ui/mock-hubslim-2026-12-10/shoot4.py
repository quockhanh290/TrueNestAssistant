"""HUBSLIM luot 3: chup D theo so viec. python shoot4.py -> 21..32 *.png + do4.json (cung may chu cuc bo nhu shoot.py)."""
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

SHOTS = [("d", "dark", None), ("h3", "dark", "21-HUBSLIM-3-viec-toi"), ("h6", "dark", "22-HUBSLIM-6-viec-kieu-b-toi"), ("h1", "dark", "23-HUBSLIM-1-viec-toi"), ("h0", "dark", "24-HUBSLIM-0-viec-toi"), ("h3", "light", "25-HUBSLIM-3-viec-sang"), ("h6", "light", "26-HUBSLIM-6-viec-kieu-b-sang"),
         ("tv", "dark", "27-VIEC-HOM-NAY-6-viec-toi"), ("tv", "light", "28-VIEC-HOM-NAY-6-viec-sang"), ("tv?state=loading", "dark", "29-VIEC-HOM-NAY-dang-tai-toi"), ("tv?state=empty", "dark", "30-VIEC-HOM-NAY-rong-toi"), ("tv?state=error", "dark", "31-VIEC-HOM-NAY-loi-mang-toi"), ("tv?state=expired", "dark", "32-VIEC-HOM-NAY-het-phien-toi")]
out = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for key, scheme, name in SHOTS:
        ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, color_scheme=scheme)
        pg = ctx.new_page(); print('shoot', key, scheme, flush=True)
        base, _, extra = key.partition('?'); pg.goto('http://127.0.0.1:%d/%s.html?scheme=%s%s' % (port, base, scheme, ('&' + extra) if extra else ''))
        pg.wait_for_function('window.__ready===true')
        pg.wait_for_timeout(600)
        out[name or 'D-luot-2-ban-cu'] = pg.evaluate('window.__measure()')
        name and pg.screenshot(path=os.path.join(HERE, name + '.png'))
        ctx.close()
    br.close()
json.dump(out, open(os.path.join(HERE, 'do4.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
srv.shutdown()
for k, v in out.items():
    print(k, {a: b for a, b in v.items() if a != 'mono_text'}, v['mono_text'])
