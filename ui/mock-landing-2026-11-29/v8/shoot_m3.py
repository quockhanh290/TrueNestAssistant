import os as _o0; _o0.environ['GROUPGATE_ENABLED'] = 'false'
"""Chup trang THAT khach mo tu link o buoc 3 (/s/<token>): can Coral Bay 1204 gui Emma Wilson (tieng Anh), ca trang tu tren xuong.
Cung bo demo + cung can nhu shoot_m2.py (seed_demo khong sua; anh bia L24 doi living-11 trong lan chay; gia 11,5tr).
Token tao bang db.share.create_share_page nhu khi moi gioi bam Da gui cho khach. Khung rong 390 = khung man demo.
Ra: v8/shots_m3/m3-share{,-toi}.jpg + meta.json (chieu cao trang theo don vi 390)."""
import io, json, os, pathlib, sys, tempfile, threading, time
V8 = pathlib.Path(__file__).resolve().parent; LAND = V8.parent; ROOT = LAND.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'webapp'), str(ROOT / 'scripts' / 'dev')]
import seed_demo
seed_demo.LISTINGS[:] = [((r[0], ['living-11.jpg'] + list(r[1][1:])) + tuple(r[2:])) if r[0] == 'L24' else r for r in seed_demo.LISTINGS]
from core import config as _config
_config.WEBAPP_URL = 'https://truenest.vn'
import db
from db.listing_match_notice import new_listing_match_notice
from db.share import create_share_page
B = 900000101
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix='m3'), 'demo.db'), quiet=True); ids = res['ids']
base = db.get_listing(ids['L24']); assert (base.get('photos') or [None])[0], 'L24 khong co anh'
import copy
p = copy.deepcopy(base['parsed']); p.update(unit_number='1204', floor_number=12.0, price_vnd=11_500_000.0)
_cl = db.create_listing(B, raw_text='Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 11.5tr. LH 0900000101',
                        status='submitted', photos=list(base.get('photos') or [])[:5], parsed=p, lenient=True)
lid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
notice = new_listing_match_notice(B, lid, time.time())
names = {b['text'].split('Gửi cho ', 1)[1]: b['callback_data'][len('client:send:'):].rsplit(':tg:', 1)[0]
         for b in notice['buttons'] if b['callback_data'].startswith('client:send:')}
assert 'Emma Wilson' in names, names   # khach hop that theo tin bao; id lay tu danh sach khach cua moi gioi
from db.clients import list_clients
emma = [c['id'] for c in list_clients(B, limit=500) if c.get('name') == 'Emma Wilson']; assert len(emma) == 1, emma; emma = emma[0]
token = create_share_page(B, [lid], client_id=emma, lang='en')
print('token', token)

import server
from PIL import Image
from playwright.sync_api import sync_playwright
server.DEV_MODE = True
W, H, OW = 390, 820, 480
OUT = V8 / 'shots_m3'; OUT.mkdir(exist_ok=True)
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
meta = {}
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for scheme in ('light', 'dark'):
        ctx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        r = pg.goto('%s/s/%s' % (BASE, token), wait_until='networkidle'); assert r.status == 200, r.status
        pg.wait_for_timeout(1500)
        txt = pg.inner_text('body'); assert 'Coral Bay' in txt and '11.5' in txt, txt[:500]
        bk = pg.evaluate("""()=>{const e=[...document.querySelectorAll('button,a')].filter(x=>x.offsetParent&&/book|đặt lịch/i.test(x.textContent)).map(x=>{const r=x.getBoundingClientRect();
          return [x.textContent.trim().slice(0,40), Math.round(r.top+scrollY), Math.round(r.width), x.scrollWidth>x.clientWidth+1]});return e}""")
        im = Image.open(io.BytesIO(pg.screenshot(type='png', full_page=True))).convert('RGB')
        im = im.resize((OW, round(OW * im.height / im.width)), Image.LANCZOS)
        fn = OUT / ('m3-share' + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78, optimize=True, progressive=True)
        # khung muc dat lich (tieu de "Book a viewing" ngoai nut): diem dung cuoi cua man tu cuon o buoc 3 lay theo day,
        # de tieu de khong nam duoi thanh gio/pin cua khung may (chu du an 01/12: "bi cat o cho Book a viewing")
        form = pg.evaluate("""()=>{const h=[...document.querySelectorAll('h1,h2,h3,h4,div,span,p')].filter(x=>x.offsetParent&&!x.closest('button,a')&&
          x.children.length===0&&/^\\s*Book a viewing\\s*$/i.test(x.textContent));if(!h.length)return null;const e=h[h.length-1];
          const c=e.closest('section,form,.card,[class*=card],[class*=book]')||e.parentElement;
          return {head:Math.round(e.getBoundingClientRect().top+scrollY),box:Math.round(c.getBoundingClientRect().top+scrollY),cls:c.className}}""")
        meta[scheme] = {'h390': round(im.height * W / OW, 1), 'book': bk, 'form': form}
        print('ok', fn.name, fn.stat().st_size, meta[scheme])
        assert not errs, errs; ctx.close()
    br.close()
(OUT / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding='utf-8'); print('xong')
