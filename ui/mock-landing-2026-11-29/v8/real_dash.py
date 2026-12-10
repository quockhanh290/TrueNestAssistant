"""Muc «Thong ke» duoi Nhung viec nho (chu du an 02/12: "them 1 section thong ke, hien man dashboard").
Bo demo cua real_m4s.py (seed_demo khong sua), dong ho 02/12/2026 10:00 gio VN, moi gioi Nguyen Hai Yen.
Mini app THAT /v3/dashboard (pages-hub.js, phuong an A): chup khung dau 390x820 + ca trang (rong 390) de trang gioi thieu tu cuon.
Chay rieng che do: DASH_SCHEMES=light / dark. Lan light ghi them v8/shots_dash/real.json (chu tren man + chieu cao trang)."""
import datetime as dt, io, json, os, threading
os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
import server
server.DEV_MODE = True
V8, LAND, B, VN = R.V8, R.LAND, R.B, R.VN
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_dash'; OUT.mkdir(exist_ok=True)
scheme = os.environ.get('DASH_SCHEMES', 'light')
LANG = os.environ.get('DASH_LANG', 'vi')   # LANDING-EN 10/12: DASH_LANG=en chup mini app tieng Anh (ghi ten <khoa>-en)
LSFX = '-en' if LANG == 'en' else ''
NOW = dt.datetime(2026, 12, 2, 10, 0, tzinfo=VN); TS = NOW.timestamp()
R.FAKE = TS - (R._real() - R._t0)
# LANDAUDIT 10/12: seed_demo dung datetime.now() (dong ho that), con may chu dung time.time() da gia 02/12 -> deal 'o tuong lai' -> Hoa hong 0 d.
# Doi closed_at cua deal ve dung khoang cach so voi 'bay gio' gia (chi du lieu demo, khong dung ma app).
import sqlite3 as _sq
_delta = int(R._real() - TS)
_c = _sq.connect(R.DBP); _c.execute('UPDATE deals SET closed_at = closed_at - ?', (_delta,)); _c.commit(); _c.close()

srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG


def save(png, name):
    im = Image.open(io.BytesIO(png)).convert('RGB')
    im = im.resize((OW, round(OW * im.height / im.width)), Image.LANCZOS)
    fn = OUT / (name + LSFX + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name, im.size)
    return im.size


with sync_playwright() as pw:
    br = pw.chromium.launch()
    cx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
    body = FAKE_TG.replace('%SCHEME%', scheme)
    cx.add_init_script("localStorage.setItem('tn3.lang','%s')" % LANG)
    cx.route('**/telegram-web-app.js', lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=body))
    pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=dt.datetime.fromtimestamp(R.time.time(), VN))
    q = '?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
    pg.goto(BASE + '/v3/dashboard' + q, wait_until='domcontentloaded'); pg.wait_for_timeout(3500)
    txt = pg.inner_text('body'); print(scheme, txt[:1500].replace('\n', ' | '))
    assert 'Dashboard' in txt or 'Hôm nay' in txt or 'Today' in txt, txt[:600]
    save(pg.screenshot(type='png'), 'dash')
    full = save(pg.screenshot(type='png', full_page=True), 'dash-full')
    assert not errs, errs; cx.close(); br.close()
if scheme == 'light':
    (OUT / ('real' + LSFX + '.json')).write_text(json.dumps({'text': txt, 'full_size': full}, ensure_ascii=False, indent=1), encoding='utf-8')
print('xong')
