import os as _o0; _o0.environ['GROUPGATE_ENABLED'] = 'false'
"""Chup chuoi man mini app THAT cho buoc 2 (gui can vua dang cho khach hop): chi tiet can -> Chon khach -> Xem lai.
Cung bo demo (scripts/dev/seed_demo.py, khong sua) va cung can Coral Bay 1204 nhu real_text_two_way.py (gia 11,5tr cho khop
anh man dau + buoc 3; anh bia L24 doi living-08 -> living-11 trong lan chay nhu shoot_ctc.py). Khung 390x820 = khung man
trong dien thoai demo. Ghi them vi tri nut duoc cham (ti le khung) de demo ve vong cham dung cho.
Ra: v8/shots_m2/*.jpg + taps.json (build_v8.py doc tu do; khong commit thu muc nay ngoai cac tep build can)."""
import copy, io, json, os, pathlib, sys, tempfile, threading, time
V8 = pathlib.Path(__file__).resolve().parent; LAND = V8.parent; ROOT = LAND.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'webapp'), str(ROOT / 'scripts' / 'dev')]
import seed_demo
seed_demo.LISTINGS[:] = [((r[0], ['living-11.jpg'] + list(r[1][1:])) + tuple(r[2:])) if r[0] == 'L24' else r for r in seed_demo.LISTINGS]
from core import config as _config
_config.WEBAPP_URL = 'https://truenest.vn'
import db
from db.listing_match_notice import new_listing_match_notice
B = 900000101
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix='m2'), 'demo.db'), quiet=True); ids = res['ids']
base = db.get_listing(ids['L24']); assert (base.get('photos') or [None])[0], 'L24 khong co anh'
p = copy.deepcopy(base['parsed']); p.update(unit_number='1204', floor_number=12.0, price_vnd=11_500_000.0)
_cl = db.create_listing(B, raw_text='Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 11.5tr. LH 0900000101',
                        status='submitted', photos=list(base.get('photos') or [])[:5], parsed=p, lenient=True)
lid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
notice = new_listing_match_notice(B, lid, time.time())
names = {b['text'].split('Gửi cho ', 1)[1]: b['callback_data'][len('client:send:'):].rsplit(':tg:', 1)[0]
         for b in notice['buttons'] if b['callback_data'].startswith('client:send:')}
print('khach hop:', list(names)); emma = names['Emma Wilson']

import server
from PIL import Image
from playwright.sync_api import sync_playwright
server.DEV_MODE = True
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_m2'; OUT.mkdir(exist_ok=True)
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG
FIND = """t=>{const e=[...document.querySelectorAll('button,a,[role=button],[data-client]')].filter(x=>x.offsetParent&&
  (t.startsWith('#')?x.getAttribute('data-client')===t.slice(1):x.textContent.trim().startsWith(t))).pop();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
SHOTS = (('m2-detail', '/listings/%s' % lid, 'Gửi khách'), ('m2-clients', '/send/clients?ids=%s' % lid, '#' + emma),
         ('m2-review', '/send/review?ids=%s&client=%s' % (lid, emma), 'Gửi cho Emma'))
taps = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    # vong 2 = cham Gui: chay SAU khi ca hai che do da chup xong, vi lan gui dau dua Emma len dau danh sach Chon khach
    for scheme, send in (('light', False), ('dark', False), ('light', True), ('dark', True)):
        ctx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
        body = FAKE_TG.replace('%SCHEME%', scheme)   # playwright truyen (route, request) neu ham nhan 2 doi so -> khong dung doi so mac dinh
        ctx.route('**/telegram-web-app.js', (lambda b: lambda r: r.fulfill(status=200, content_type='application/javascript', body=b))(body))
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        if send:
            pg.goto('%s/v3%s&demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % (BASE, SHOTS[-1][1], B), wait_until='domcontentloaded')
            pg.wait_for_timeout(2500)
        for name, path, tap in ([] if send else SHOTS):
            sep = '&' if '?' in path else '?'
            pg.goto('%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % (BASE, path, sep, B), wait_until='domcontentloaded')
            pg.wait_for_timeout(2500)
            box = pg.evaluate(FIND, tap); assert box, (name, tap, pg.inner_text('body')[:400])
            taps[name] = [round(v, 4) for v in box]
            im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
            fn = OUT / (name + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78)
            print('ok', fn.name, fn.stat().st_size, taps[name])
        # khep buoc 2 (chu du an 02/12): cham Gui cho Emma tren man Xem lai -> man that bao ket qua (pages-post3.js sent()).
        # Fake Telegram khong co shareMessage -> duong createShare + openTelegramShare (fake = khong lam gi), cung dong ket qua.
        if not send: assert not errs, errs; ctx.close(); continue
        pg.click('text=Gửi cho Emma'); pg.wait_for_timeout(2500)
        res = pg.inner_text('[data-result]'); assert res == 'Đã gửi 1 căn cho Emma Wilson', (res, pg.inner_text('body')[:600])
        pg.evaluate("document.querySelector('[data-result]').scrollIntoView({block:'center'})"); pg.wait_for_timeout(500)
        im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
        fn = OUT / ('m2-sent' + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)
        assert not errs, errs; ctx.close()
    br.close()
(OUT / 'taps.json').write_text(json.dumps(taps, indent=1), encoding='utf-8'); print('xong')
