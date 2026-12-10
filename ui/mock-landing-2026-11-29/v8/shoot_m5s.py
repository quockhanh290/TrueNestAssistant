import os as _o0; _o0.environ['GROUPGATE_ENABLED'] = 'false'
"""Buoc 5 (duong link /s/, khach rieng cua moi gioi): chuoi man THAT sau buoi xem Emma Wilson 11:00 02/12.
Dung lai du lieu + dong ho cua real_m4s.py (import = chay lai, seed_demo khong sua), doi dong ho toi 12:00 02/12,
bam [Khach thich] qua handler that (vw_liked), roi trong mini app: /v3/viewings/<id> (Ghi phan hoi / Ghi deal) -> cham Ghi deal
-> form Ghi nhan hoa hong (khach Emma + can 1204 dien san) -> go hoa hong -> cham Luu hoa hong -> the Da ghi hoa hong.
Ra: v8/shots_m5s/m5s-{detail,form,done}{,-toi}.jpg (khung 390x820, rong 540) + taps.json (vi tri nut duoc cham, ti le khung)."""
import io, json, os, threading
os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
import server
server.DEV_MODE = True
V8 = R.V8; LAND = R.LAND; B = R.B; VID = R.vid
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_m5s'; OUT.mkdir(exist_ok=True)
COMMISSION = '11,5tr'   # mot thang tien thue (so minh hoa go vao form, khong phai so lieu)

R.after_viewing()
sink = []
R.arun(R.feat_viewings.vw_liked(type('U', (), {'callback_query': R.FakeQuery('vw:liked:' + VID, sink), 'effective_user': R.FakeUser(),
                                               'message': None})(), R.Ctx(sink)))
assert sink and sink[-1]['text'] == 'Đã ghi: Khách thích ✓', sink
assert R.db.get_viewing(VID)['status'] == 'done'

srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG
BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(x=>x.offsetParent).pop();if(!e)return null;
  const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
BTN = """t=>{const e=[...document.querySelectorAll('button,a,[role=button]')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(t)).pop();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
taps = {}


def shot(pg, name, scheme):
    im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
    fn = OUT / (name + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    # moi che do chay mot tien trinh (bo demo moi): cung khach + cung can trong 30 ngay thi lan ghi thu hai bi chan duplicate_deal
    for scheme in os.environ.get('M5S_SCHEMES', 'light').split(','):
        ctx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
        body = FAKE_TG.replace('%SCHEME%', scheme)
        ctx.route('**/telegram-web-app.js', (lambda b: lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=b))(body))
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.clock.install(time=R._dt.datetime.fromtimestamp(R.time.time(), R.VN))
        q = 'demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
        pg.goto('%s/v3/viewings/%s?%s' % (BASE, VID, q), wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); assert 'Emma Wilson' in txt and 'Ghi deal' in txt and 'Ghi phản hồi' in txt, txt[:800]
        taps['m5s-detail'] = [round(v, 4) for v in pg.evaluate(BOX, '[data-vw="deal"]')]
        shot(pg, 'm5s-detail', scheme)
        pg.click('[data-vw="deal"]'); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); assert 'Ghi nhận hoa hồng' in txt and 'Emma Wilson' in txt, txt[:800]
        print(scheme, 'form', txt[:700].replace('\n', ' | '))
        # DEALPREFILL: buoi xem mot can -> nut Ghi deal mang san can 1204 sang form (khong phai chon tay)
        assert 'Không gắn căn nào' not in txt and 'Chọn căn đã chốt\n2PN · Coral Bay Suites' in txt, txt[:900]
        pg.fill('[name="commission_amount"]', COMMISSION); pg.wait_for_timeout(300)
        pg.evaluate('document.activeElement && document.activeElement.blur()'); pg.wait_for_timeout(600)
        b = pg.evaluate(BTN, 'Lưu hoa hồng'); assert b, pg.inner_text('body')[:600]
        taps['m5s-form'] = [round(v, 4) for v in b]
        shot(pg, 'm5s-form', scheme)
        pg.click('text=Lưu hoa hồng'); pg.wait_for_timeout(2500)
        txt = pg.inner_text('body'); assert 'Đã ghi hoa hồng' in txt, txt[:800]
        dl = [d for d in R.db.list_deals(B) if d.get('client_id') == R.emma['id']]
        assert len(dl) == 1 and dl[0]['listing_id'] == R.lid and dl[0]['commission_vnd'] == 11_500_000 and dl[0]['fee_reason'] == 'own_client', dl
        assert R.db.get_client(R.emma['id'], broker_id=B)['status'] == 'rented', R.db.get_client(R.emma['id'], broker_id=B)
        print(scheme, 'done', txt[:500].replace('\n', ' | '))
        shot(pg, 'm5s-done', scheme)
        assert not errs, errs; ctx.close()
    br.close()
if os.environ.get('M5S_SCHEMES', 'light').startswith('light'): (OUT / 'taps.json').write_text(json.dumps(taps, indent=1), encoding='utf-8')
(OUT / 'liked.json').write_text(json.dumps(sink, ensure_ascii=False, indent=1), encoding='utf-8'); print('xong', taps)
