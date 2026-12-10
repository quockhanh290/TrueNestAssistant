import os as _o0; _o0.environ['GROUPGATE_ENABLED'] = 'false'
"""Chup man DANH SACH buoi xem /v3/viewings (Emma Wilson, Coral Bay) cho buoc 4; dung real_m4s.py + dong ho gia như shoot_m4s.py.
sau khi moi gioi cham 11:00 (trang thai da hen). Dung lai du lieu + dong ho cua real_m4s.py (import = chay lai, seed_demo khong sua).
Ra: v8/shots_m4s/m4s-list{,-toi}.jpg (khung 390x820, rong 540)."""
import io, os, pathlib, threading
os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
import server
server.DEV_MODE = True
from core import group_gate as _gg; _gg.allowed = lambda *a, **k: True
V8 = R.V8; LAND = R.LAND; B = R.B; VID = R.vid
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_m4s'
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in ('light', 'dark'):
        ctx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
        body = FAKE_TG.replace('%SCHEME%', scheme)
        ctx.route('**/telegram-web-app.js', (lambda b: lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=b))(body))
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.clock.install(time=R._dt.datetime.fromtimestamp(R.time.time(), R.VN))
        q = 'demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
        pg.goto('%s/v3/viewings?%s' % (BASE, q), wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); assert 'Emma Wilson' in txt and 'Coral Bay' in txt , txt[:800]
        print(scheme, 'doc cao', pg.evaluate('document.documentElement.scrollHeight'))
        im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
        fn = OUT / ('m4s-list' + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)
        assert not errs, errs; ctx.close()
    br.close()
print('trang', txt[:600])
