"""Muc «Can trung» (chu du an 02/12: lam lai bang chu + man THAT). Bo demo cua real_m4s.py (seed_demo khong sua): can Coral Bay 1204
11,5tr gui 6 ngay truoc (doi created_at), anh cua no co ma bam that (dHash/pHash tinh tu tep anh demo, nhu photo_store luc luu).
Moi gioi chuyen tiep lai bai do tu kenh, cung 5 anh, gia moi 10.8tr -> chay qua bo dinh tuyen anh THAT feat_intake.route_photo_intake
(LISTING_AI=0: may nay khong co khoa AI; bo doc luat doc du gia/2PN/Son Tra) -> cau hoi trung that -> cham [Cap nhat tat ca]
(dup_action_cb) -> "Da cap nhat can cu ✓" + [Xem can].
Ma bam anh: tai anh Telegram (photos.photo_hashes) thay bang doc tep anh demo cung ten -> cung ket qua bam.
B3_SCHEMES khong dat: ghi v8/shots_m3d/real.json (chu + nut). B3_SCHEMES=light|dark: chup Mini app nut [Chon truong…]
(/v3/dupupdate/<token>) -> cham nut day -> chi tiet can sau cap nhat (10,8tr)."""
import io, json, os, sqlite3, threading
os.environ['LISTING_AI'] = '0'; os.environ['M4S_SHOOT'] = '1'
import real_m4s as R
from intake import feat_intake as fi
from media import photos as PH
V8, LAND, B, VN = R.V8, R.LAND, R.B, R.VN
OUT = V8 / 'shots_m3d'; OUT.mkdir(exist_ok=True)
POST = 'Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 10.8tr. LH 0900000101'
SOURCE = 'Kênh Cho Thuê Đà Nẵng'

old = R.db.get_listing(R.lid)
assert old['parsed']['price_vnd'] == 11_500_000 and old['raw_text'].startswith('Coral Bay Suites 1204'), old['raw_text']
with sqlite3.connect(R.DBP) as c:
    c.execute('UPDATE tg_listings SET created_at=created_at-6*86400, updated_at=updated_at-6*86400, confirmed_at=? WHERE id=?',
              (R.time.time() - 6 * 86400, R.lid))
paths = {}
for i, p in enumerate(old['photos']):
    lp = PH._local_photo_path(p['web_url']); assert lp and os.path.exists(lp), p
    R.db.add_photo_hash(R.lid, p['web_url'], PH.compute_dhash(lp), PH.compute_phash(lp)); paths['AgFwdCoral%d' % i] = lp


async def _hashes(fid, tok):
    return PH.compute_dhash(paths[fid]), PH.compute_phash(paths[fid])


PH.photo_hashes = _hashes
fi.config.BOT_TOKEN = 'x'
sink = []; ctx = R.Ctx(sink)


class Chat: id = B; type = 'private'
class FChat: title = SOURCE; username = None
class M:
    chat = Chat(); message_id = 77; chat_id = B; forward_from_chat = FChat(); reply_to_message = None; media_group_id = 'mg1'
    async def reply_text(s, text, reply_markup=None, **k): sink.append({'text': text, 'full': R.full_rows(reply_markup)})
class Upd: message = M(); effective_user = R.FakeUser(); callback_query = None; effective_chat = Chat()
class U2:
    def __init__(s, data, sink): s.callback_query = R.FakeQuery(data, sink); s.effective_user = R.FakeUser(); s.message = None


assert R.arun(fi.route_photo_intake(Upd(), ctx, B, POST, list(paths), forwarded=True)) is True
assert len(sink) == 1 and sink[0]['text'].startswith('💡 Tin này có vẻ giống tin <b>2PN · Coral Bay Suites, 11.5tr/tháng</b> anh đã gửi 6 ngày trước.'), sink
ask = sink[0]
up = next(b['cb'] for r in ask['full'] for b in r if (b['cb'] or '').startswith('dup:update'))
pick = next(b['web_app'] for r in ask['full'] for b in r if b['text'] == '🧩 Chọn trường…')
TOKEN = up.split(':')[2]
scheme = os.environ.get('B3_SCHEMES')
if not scheme:
    sink2 = []; ctx.bot.sink = sink2
    R.arun(fi.dup_action_cb(U2(up, sink2), ctx))
    assert sink2 and sink2[-1]['text'].startswith('Đã cập nhật căn cũ'), sink2
    assert R.db.get_listing(R.lid)['parsed']['price_vnd'] == 10_800_000
    out = {'post': POST, 'source': SOURCE, 'ask': ask, 'done': sink2[-1], 'listing_id': R.lid, 'token': TOKEN}
    (OUT / 'real.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(ask['text']); print([[b['text'] for b in r] for r in ask['full']]); print(sink2[-1])
    raise SystemExit

from PIL import Image
from playwright.sync_api import sync_playwright
import server
server.DEV_MODE = True
server.BOT_TOKEN = 'x'   # nhu ban that: co token thi API tra anh nho cua can cu (review_queue._listing_thumbs)
W, H, OW = 390, 820, 540
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(x=>x.offsetParent).pop();if(!e)return null;
  const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
BTN = """t=>{const e=[...document.querySelectorAll('button,a,[role=button]')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(t)).pop();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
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
    pg.clock.install(time=R._dt.datetime.fromtimestamp(R.time.time(), VN))
    q = 'demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % B
    pg.goto('%s/v3/dupupdate/%s?%s' % (BASE, TOKEN, q), wait_until='domcontentloaded'); pg.wait_for_timeout(2500)
    txt = pg.inner_text('body'); print(scheme, 'pick', txt[:900].replace('\n', ' | '))
    b = pg.evaluate(BTN, 'Cập nhật'); assert b, txt[:600]
    taps['m3d-pick'] = [round(v, 4) for v in b]
    shot(pg, 'm3d-pick')
    pg.evaluate("t=>[...document.querySelectorAll('button,a,[role=button]')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(t)).pop().click()", 'Cập nhật')
    pg.wait_for_timeout(700); shot(pg, 'm3d-toast')
    pg.wait_for_timeout(2300)
    txt = pg.inner_text('body'); print(scheme, 'after', txt[:500].replace('\n', ' | '))
    assert R.db.get_listing(R.lid)['parsed']['price_vnd'] == 10_800_000
    shot(pg, 'm3d-done')
    assert not errs, errs; cx.close(); br.close()
if scheme == 'light': (OUT / 'taps.json').write_text(json.dumps(taps, indent=1), encoding='utf-8')
print('xong', taps)
