"""Muc «Tin cu» (chu du an 02/12: lam lai bang chu + man THAT). Bo demo cua real_m4s.py (seed_demo khong sua), dat hai can cua
moi gioi B thanh tin cu: An Thuong Loft 62 ngay, Sea Breeze Tower 21 ngay chua xac nhan. Dong ho 02/12/2026 08:00 gio VN.
Bot: ban tin sang that (feat_remind_digests._morning, tat nhac follow-up = cai dat that) -> cham [Xu ly tin cu]
-> cham 1 ✅ -> cham 2 ✅ -> "Xong! Da cap nhat 2 tin" (listings.feat_stale.stale_action_cb).
Mini app (nut [Mo can] cua ban tin): trang chinh (dong Tin can lam moi) -> chi tiet An Thuong Loft -> cham nhan trang thai
-> sheet [Xac nhan con trong] -> toast. Chay rieng che do: B4_SCHEMES=light / dark (moi lan bo demo moi).
Ra: v8/shots_b4/real.json (chu + nut) + b4-*{,-toi}.jpg + taps.json."""
import datetime as dt, io, json, os, sqlite3, threading
os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
from db import today
from db.listings import list_broker_listings
from reminders import feat_remind_digests as frd
from listings import feat_stale
import server
server.DEV_MODE = True
V8, LAND, B, VN = R.V8, R.LAND, R.B, R.VN
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_b4'; OUT.mkdir(exist_ok=True)

NOW = dt.datetime(2026, 12, 2, 8, 0, tzinfo=VN); TS = NOW.timestamp()
R.FAKE = TS - (R._real() - R._t0)
assert R.vntime.now().strftime('%d/%m %H:%M') == '02/12 08:00'
ls = {today._listing_title(l): l['id'] for l in list_broker_listings(B, limit=1000)}
OLD = {'1PN · An Thượng Loft': 62, '2PN · Sea Breeze Tower': 21}
with sqlite3.connect(R.DBP) as c:
    for name, d in OLD.items():
        c.execute('UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?', (TS - d * 86400 - 3600,) * 3 + (ls[name],))
stale = today.listings_to_refresh(B, limit=None, now=TS)
assert sorted(r['id'] for r in stale) == sorted(ls[n] for n in OLD), stale
R.db.set_notify_pref(B, 'notify_followup', False)   # ban tin chi con phan Hom nay (cai dat that "Tat nhac follow-up")

start = dt.datetime(2026, 12, 2, 0, 0, tzinfo=VN).timestamp()
text, markup, _meta = frd._morning(B, NOW, start, start + 12 * 3600, start + 86400)
brief = {'text': text, 'full': R.full_rows(markup)}
assert 'Tin cần làm mới — 2 căn quá 14 ngày: 1PN · An Thượng Loft, 2PN · Sea Breeze Tower' in text, text
assert brief['full'][1][0]['cb'] == 'stale:more:0', brief


class Upd:
    def __init__(s, data, sink): s.callback_query = R.FakeQuery(data, sink); s.effective_user = R.FakeUser(); s.message = None


ctx = R.Ctx([]); flow = []
for data in ('stale:more:0', 'stale:ok:' + ls['1PN · An Thượng Loft'], 'stale:ok:' + ls['2PN · Sea Breeze Tower']):
    sink = []; ctx.bot.sink = sink
    R.arun(feat_stale.stale_action_cb(Upd(data, sink), ctx))
    assert len(sink) == 1, sink
    flow.append({'cb': data, **sink[0]})
assert flow[-1]['text'] == 'Xong! Đã cập nhật 2 tin, bỏ qua 0 tin.', flow[-1]
assert not today.listings_to_refresh(B, limit=None, now=TS)
(OUT / 'real.json').write_text(json.dumps({'brief': brief, 'flow': flow}, ensure_ascii=False, indent=1), encoding='utf-8')
print(text); print([[b['text'] for b in r] for r in brief['full']])
for f in flow: print('--', f['cb'], '|', f['text'].replace('\n', ' / '), [[b['text'] for b in r] for r in f['full']])

# Mini app: dat lai An Thuong Loft thanh tin cu 62 ngay (vua xac nhan o tren) roi chup duong [Mo can]
with sqlite3.connect(R.DBP) as c:
    for name, d in OLD.items():
        c.execute('UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?', (TS - d * 86400 - 3600,) * 3 + (ls[name],))
LID = ls['1PN · An Thượng Loft']
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG
BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(x=>x.offsetParent).pop();if(!e)return null;
  const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
TXT = """t=>{const e=[...document.querySelectorAll('button,a,[role=button],.tn-row,[data-do]')].filter(x=>x.offsetParent&&x.textContent.includes(t)).pop();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
taps = {}


def shot(pg, name, scheme):
    im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
    fn = OUT / (name + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)


scheme = os.environ.get('B4_SCHEMES', 'light')
with sync_playwright() as pw:
    br = pw.chromium.launch()
    cx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
    body = FAKE_TG.replace('%SCHEME%', scheme)
    cx.route('**/telegram-web-app.js', lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=body))
    pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=dt.datetime.fromtimestamp(R.time.time(), VN))
    q = 'demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
    pg.goto('%s/v3/listings/%s?%s' % (BASE, LID, q), wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
    txt = pg.inner_text('body'); assert 'An Thượng Loft' in txt, txt[:800]
    print(scheme, 'detail', txt[:600].replace('\n', ' | '))
    taps['b4-detail'] = [round(v, 4) for v in pg.evaluate(BOX, '[data-act="status"]')]
    shot(pg, 'b4-detail', scheme)
    pg.click('[data-act="status"]'); pg.wait_for_timeout(1200)
    txt = pg.inner_text('body'); assert 'Xác nhận còn trống' in txt, txt[:800]
    taps['b4-sheet'] = [round(v, 4) for v in pg.evaluate(BOX, '[data-do="refresh"]')]
    shot(pg, 'b4-sheet', scheme)
    pg.click('[data-do="refresh"]'); pg.wait_for_timeout(700)
    txt = pg.inner_text('body'); assert 'Đã xác nhận còn trống' in txt, txt[:800]
    shot(pg, 'b4-done', scheme)
    assert not today.listings_to_refresh(B, limit=None, now=TS) or [r['id'] for r in today.listings_to_refresh(B, limit=None, now=TS)] == [ls['2PN · Sea Breeze Tower']]
    assert not errs, errs; cx.close(); br.close()
if scheme == 'light': (OUT / 'taps.json').write_text(json.dumps(taps, indent=1), encoding='utf-8')
print('xong', taps)
