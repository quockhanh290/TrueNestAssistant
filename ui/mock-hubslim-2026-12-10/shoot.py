"""Chup mau HUBSLIM: python shoot.py  -> NN-<phuong an>-<sang|toi>.png (390x844) + do.json.
Tu dung may chu cuc bo tren cong tu chon: /static -> webapp/static, / -> thu muc nay. Xong tu tat (chi tien trinh do chinh no khoi dong)."""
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

VARS = [('current', 'hien-tai'), ('a', 'A-gon-toi-thieu'), ('b', 'B-thuong-hieu'), ('c', 'C-doi-luat'), ('d', 'D-o-so-lieu-thoang'), ('e', 'E-the-viec-tiep-theo-cuon-ngang'), ('f', 'F-dai-mong-danh-sach-thoang')]
out = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    n = 0
    for key, name in VARS:
        for scheme in ('light', 'dark'):
            n += 1
            ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, color_scheme=scheme)
            pg = ctx.new_page()
            pg.goto('http://127.0.0.1:%d/%s.html?scheme=%s' % (port, key, scheme))
            pg.wait_for_function('document.fonts.status=="loaded" && window.__ready===true')
            pg.wait_for_timeout(250)
            out['%s-%s' % (key, scheme)] = pg.evaluate('window.__measure()')
            pg.screenshot(path=os.path.join(HERE, '%02d-%s-%s.png' % (n, name, 'sang' if scheme == 'light' else 'toi')))
            ctx.close()
    br.close()
json.dump(out, open(os.path.join(HERE, 'do.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
srv.shutdown()
print(json.dumps(out, ensure_ascii=True, indent=1))
