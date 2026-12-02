"""Hai muc «Quan ly can» va «Quan ly khach» trong Nhung viec nho (chu du an 02/12: them vao, chu + man THAT).
Bo demo cua real_m4s.py (seed_demo khong sua), dong ho 02/12/2026 10:00 gio VN, moi gioi Nguyen Hai Yen.
Bot: menu that (account.feat_menu.show_listings_menu / show_clients_menu) -> cham nut danh sach
(listings.feat_listings.show_my_listings / broker_clients.feat_clients.show_clients).
Mini app: /v3/listings -> cham dong Coral Bay -> chi tiet can; /v3/clients -> cham dong Emma Wilson -> chi tiet khach.
Chay rieng che do: MG_SCHEMES=light / dark. Lan light ghi them v8/shots_mgmt/real.json + taps.json."""
import datetime as dt, io, json, os, threading
os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
from account import feat_menu
from listings import feat_listings
from broker_clients import feat_clients
import server
server.DEV_MODE = True
V8, LAND, B, VN = R.V8, R.LAND, R.B, R.VN
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_mgmt'; OUT.mkdir(exist_ok=True)
scheme = os.environ.get('MG_SCHEMES', 'light')
NOW = dt.datetime(2026, 12, 2, 10, 0, tzinfo=VN); TS = NOW.timestamp()
R.FAKE = TS - (R._real() - R._t0)


class Upd:
    def __init__(s, data, sink): s.callback_query = R.FakeQuery(data, sink); s.effective_user = R.FakeUser(); s.message = None


def run(fn, data):
    sink = []; ctx = R.Ctx(sink); R.arun(fn(Upd(data, sink), ctx)); assert sink, data
    return sink[-1]


flow = {}
# mo dau (chu du an 02/12): moi gioi go /menu -> bot.cmd_menu tra dung menu_text + main_menu_keyboard (bot.py:591)
flow['home'] = {'text': feat_menu.menu_text(B), 'full': R.full_rows(feat_menu.main_menu_keyboard(B))}
_hb = {b['cb']: b['text'] for r in flow['home']['full'] for b in r if b['cb']}
flow['home_ltap'], flow['home_ctap'] = _hb['menu:listings'], _hb['menu:clients:menu']
print('-- home', flow['home'])
flow['lmenu'] =run(feat_menu.show_listings_menu, 'menu:listings')
lcb = next(b for r in flow['lmenu']['full'] for b in r if (b['cb'] or '').startswith('menu:list:'))
flow['lmenu_tap'] = lcb['text']
flow['llist'] = run(feat_listings.show_my_listings, lcb['cb'])
flow['cmenu'] = run(feat_menu.show_clients_menu, 'menu:clients:menu')
ccb = next(b for r in flow['cmenu']['full'] for b in r if (b['cb'] or '') == 'menu:clients')
flow['cmenu_tap'] = ccb['text']
flow['clist'] = run(feat_clients.show_clients, 'menu:clients')
for k in ('lmenu', 'llist', 'cmenu', 'clist'):
    print('--', k, flow[k]['text']); print('  ', [[(b['text'], b['cb'] or b['web_app']) for b in r] for r in flow[k]['full']])

srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG
ROW = """t=>{const e=[...document.querySelectorAll('a,button,[data-go],.tn-row')].filter(x=>x.offsetParent&&x.textContent.includes(t)).shift();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
CLICK = "t=>[...document.querySelectorAll('a,button,[data-go],.tn-row')].filter(x=>x.offsetParent&&x.textContent.includes(t)).shift().click()"
taps = {}


def shot(pg, name):
    im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
    fn = OUT / (name + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    cx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
    body = FAKE_TG.replace('%SCHEME%', scheme)
    cx.route('**/telegram-web-app.js', lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=body))
    pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=dt.datetime.fromtimestamp(R.time.time(), VN))
    q = '?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
    for path, key, row, want in (('/listings', 'mg-listings', 'Coral Bay', 'Coral Bay'), ('/clients', 'mg-clients', 'Emma Wilson', 'Emma Wilson')):
        pg.goto(BASE + '/v3' + path + q, wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); print(scheme, path, txt[:600].replace('\n', ' | '))
        b = pg.evaluate(ROW, row); assert b, txt[:800]
        taps[key] = [round(v, 4) for v in b]
        shot(pg, key)
        pg.evaluate(CLICK, row); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); print(scheme, path, 'detail', txt[:600].replace('\n', ' | '))
        assert want in txt, txt[:800]
        shot(pg, key + '-detail')
    assert not errs, errs; cx.close(); br.close()
if scheme == 'light':
    (OUT / 'real.json').write_text(json.dumps(flow, ensure_ascii=False, indent=1), encoding='utf-8')
    (OUT / 'taps.json').write_text(json.dumps(taps, indent=1), encoding='utf-8')
print('xong', taps)
