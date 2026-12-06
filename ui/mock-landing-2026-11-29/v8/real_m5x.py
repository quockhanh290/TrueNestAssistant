"""Muc «Lien moi gioi» (chu du an 02/12: lam lai bang chu + man THAT). Bo demo cua real_m4s.py (seed_demo khong sua), dong ho
02/12/2026 10:00 gio VN. Khach Lukas Schneider cua moi gioi Nguyen Hai Yen (4PN Ngu Hanh Son 35-60tr); can khop cua moi gioi
khac co san trong bo demo: Pham Thu Ha (900000103) co can 4PN Ngu Hanh Son 50tr.
Bot (Yen): xem truoc dang tim (feat_match.match_xpost) -> [Dang tim] (match_xpost_confirm) -> hang doi that
(process_outbox_notifications) gui tin "Co lead moi" cho Ha.
Mini app (Ha): /v3/xbroker/<id> -> nut day Gui 1 can de xuat -> Con trong -> Gui de xuat (API that).
Bot (Yen): hang doi that gui "Co moi gioi phan hoi..." [Xem de xuat].
Mini app (Yen): /v3/xbroker/board/<id> -> tim (shortlist) -> nut day Xac nhan 1 can -> "Da mo lien he" + so cua Ha.
Chay rieng che do: M5_SCHEMES=light / dark (moi lan bo demo moi). Lan light ghi them v8/shots_m5x/real.json + taps.json.
LANDING C (06/12): them man dang yeu cau that /v3/clients/<Lukas> (nut Dang tim lien moi gioi, chup TRUOC khi dang)
= m5x-post; M5_LANG=en chup ban tieng Anh (tn3.lang=en, ten anh them -en; real/taps ghi real-en.json, taps-en.json)."""
import datetime as dt, io, json, os, threading
os.environ['M4S_SHOOT'] = '1'
os.environ.setdefault('GROUPGATE_ENABLED', 'false')   # cong nhom thu nghiem (mac dinh bat, 06/12) dong /s/ va /m/ cua MG mau ngoai nhom
import real_m4s as R
from PIL import Image
from playwright.sync_api import sync_playwright
import db
from broker_clients import feat_match
import server
server.DEV_MODE = True
V8, LAND, B, VN = R.V8, R.LAND, R.B, R.VN
HA = 900000103
W, H, OW = 390, 820, 540
OUT = V8 / 'shots_m5x'; OUT.mkdir(exist_ok=True)
scheme = os.environ.get('M5_SCHEMES', 'light')
LANG = os.environ.get('M5_LANG', 'vi')
LSFX = '-en' if LANG == 'en' else ''

NOW = dt.datetime(2026, 12, 2, 10, 0, tzinfo=VN); TS = NOW.timestamp()
R.FAKE = TS - (R._real() - R._t0)
assert R.vntime.now().strftime('%d/%m %H:%M') == '02/12 10:00'
CID = next(c['id'] for c in db.list_clients(B) if c.get('name') == 'Lukas Schneider')


async def _send(s, chat_id=None, text=None, reply_markup=None, *a, **k):
    s.sink.append({'chat': chat_id, 'text': text, 'full': R.full_rows(reply_markup)})
R.FakeBot.send_message = _send


class Upd:
    def __init__(s, data, sink): s.callback_query = R.FakeQuery(data, sink); s.effective_user = R.FakeUser(); s.message = None


ctx = R.Ctx([]); flow = {}
# mo dau (chu du an 02/12: muc nao cung phai co thao tac cua moi gioi truoc tin bot): /clients -> cham Chi tiet cua Lukas ->
# the khach -> cham 🏠 Goi y tin -> ket qua tim -> cham 📣 Dang tim lien moi gioi (nut that, callback client:xpost:<cid>)
from broker_clients import feat_clients


def _tap(fn, data):
    s = []; ctx.bot.sink = s; R.arun(fn(Upd(data, s), ctx)); assert s, data
    return s[-1]


flow['list'] = _tap(feat_clients.show_clients, 'menu:clients')      # cung _send_client_list voi lenh /clients
_det = next(b for r in flow['list']['full'] for b in r if CID in (b['cb'] or ''))
flow['list_tap'] = _det['text']
flow['card'] = _tap(feat_clients.show_client_detail, _det['cb'])
assert 'Lukas Schneider' in flow['card']['text'], flow['card']
_m = next(b for r in flow['card']['full'] for b in r if (b['cb'] or '') == 'client:match:' + CID)
flow['card_tap'] = _m['text']
flow['match'] = _tap(feat_clients.client_match, _m['cb'])
_x = next(b for r in flow['match']['full'] for b in r if (b['cb'] or '') == 'client:xpost:' + CID)
flow['match_tap'] = _x['text']
print('LIST', flow['list_tap'], '| CARD', flow['card']['text'][:200], '| MATCH', flow['match']['text'][:300])
srv = server.Server(('127.0.0.1', 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
FAKE_TG = (LAND / 'v4' / 'shoot_app_b1.py').read_text(encoding='utf-8').split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
FAKE_TG = FAKE_TG.replace('viewportHeight:844,viewportStableHeight:844', 'viewportHeight:%d,viewportStableHeight:%d' % (H, H))
assert 'viewportStableHeight:%d' % H in FAKE_TG
BOX = """s=>{const e=[...document.querySelectorAll(s)].filter(x=>x.offsetParent).pop();if(!e)return null;
  const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
BTN = """t=>{const e=[...document.querySelectorAll('button,a,[role=button]')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(t)).pop();
  if(!e)return null;const r=e.getBoundingClientRect();return [r.left/innerWidth,r.top/innerHeight,r.width/innerWidth,r.height/innerHeight]}"""
CLICK = "t=>[...document.querySelectorAll('button,a,[role=button]')].filter(x=>x.offsetParent&&x.textContent.trim().startsWith(t)).pop().click()"
taps = {}


def shot(pg, name):
    im = Image.open(io.BytesIO(pg.screenshot(type='png'))).convert('RGB').resize((OW, round(OW * H / W)), Image.LANCZOS)
    fn = OUT / (name + LSFX + ('-toi' if scheme == 'dark' else '') + '.jpg'); im.save(fn, 'JPEG', quality=78); print('ok', fn.name)


def page(cx, path, broker):
    pg = cx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.clock.install(time=dt.datetime.fromtimestamp(R.time.time(), VN))
    pg.goto('%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0' % (BASE, path, broker), wait_until='domcontentloaded')
    pg.wait_for_timeout(2500)
    return pg, errs


def new_ctx(pw):
    br = pw.chromium.launch()
    cx = br.new_context(viewport={'width': W, 'height': H}, has_touch=True, is_mobile=True, device_scale_factor=OW / W, color_scheme=scheme)
    body = FAKE_TG.replace('%SCHEME%', scheme)
    cx.route('**/telegram-web-app.js', lambda rt: rt.fulfill(status=200, content_type='application/javascript', body=body))
    if LANG == 'en':
        cx.add_init_script("try{localStorage.setItem('tn3.lang','en')}catch(e){}")
    return br, cx


# 0) man dang yeu cau trong mini app (Yen), chup truoc khi bot dang: Can hop voi khach Lukas -> nut Dang tim lien moi gioi
with sync_playwright() as pw:
    br, cx = new_ctx(pw)
    pg, errs = page(cx, '/clients/' + CID, B)        # the khach: ten + nhu cau o dau, nut dang tim ngay duoi
    txt = pg.inner_text('body'); print(scheme, LANG, 'post', txt[:700].replace('\n', ' | '))
    # nut nam ngoai khung thi cuon vua du de nut o ~85% chieu cao, giu dau trang khach trong khung toi da
    pg.evaluate("()=>{const b=document.querySelector('[data-xpost]').getBoundingClientRect();if(b.bottom>innerHeight*.9)scrollBy(0,b.bottom-innerHeight*.85)}"); pg.wait_for_timeout(400)
    b = pg.evaluate(BOX, '[data-xpost]'); assert b and 0 <= b[1] and b[1] + b[3] <= 1, b
    taps['m5x-post'] = [round(v, 4) for v in b]
    flow['post_screen'] = txt[:900]
    shot(pg, 'm5x-post')
    assert not errs, errs; cx.close(); br.close()

sink = []; ctx.bot.sink = sink
R.arun(feat_match.match_xpost(Upd('client:xpost:' + CID, sink), ctx))
flow['preview'] = sink[-1]
assert flow['preview']['text'].startswith('📣 Đăng tìm liên môi giới cho <b>Lukas Schneider</b>?'), flow['preview']
sink = []; ctx.bot.sink = sink
assert R.arun(feat_match.match_xpost_confirm(Upd('client:xpostok:' + CID, sink), ctx)) is True
flow['posted'] = sink[-1]
assert '(Đã báo cho 1 môi giới có căn khớp.)' in flow['posted']['text'], flow['posted']
RID = next(r['id'] for r in db.xbroker.list_open_requests(B)) if hasattr(db.xbroker, 'list_open_requests') else None
if not RID:
    import sqlite3
    with sqlite3.connect(R.DBP) as c:
        RID = c.execute('SELECT request_id FROM xbroker_posts WHERE client_id=? ORDER BY created_at DESC', (CID,)).fetchone()[0]
sink = []; ctx.bot.sink = sink
R.arun(feat_match.process_outbox_notifications(ctx))
lead = [m for m in sink if m['chat'] == HA]
assert len(lead) == 1 and lead[0]['text'].startswith('🎯 Có lead mới'), sink
flow['lead'] = lead[0]
print(flow['preview']['text']); print(flow['posted']['text']); print('LEAD->Ha', lead[0]['text'], [[b['text'] for b in r] for r in lead[0]['full']])



with sync_playwright() as pw:
    br, cx = new_ctx(pw)
    # 1) Pham Thu Ha: [De xuat ngay] -> chon can -> xac nhan con trong -> gui
    pg, errs = page(cx, '/xbroker/' + RID, HA)
    txt = pg.inner_text('body'); print(scheme, 'propose', txt[:700].replace('\n', ' | '))
    if not pg.evaluate(BTN, 'Gửi'):
        pg.click('[data-pick]'); pg.wait_for_timeout(400)
    b = pg.evaluate(BTN, 'Gửi'); assert b, txt[:800]
    taps['m5x-propose'] = [round(v, 4) for v in b]
    shot(pg, 'm5x-propose')
    pg.evaluate(CLICK, 'Gửi'); pg.wait_for_timeout(600)
    pg.click('[data-ans="available"]'); pg.wait_for_timeout(400)
    txt = pg.inner_text('body'); assert 'Căn còn trống không ạ?' in txt, txt[:800]
    b = pg.evaluate(BTN, 'Gửi đề xuất'); assert b, txt[-600:]
    taps['m5x-avail'] = [round(v, 4) for v in b]
    shot(pg, 'm5x-avail')
    pg.evaluate(CLICK, 'Gửi đề xuất'); pg.wait_for_timeout(900)
    txt = pg.inner_text('body'); print(scheme, 'sent', txt[:500].replace('\n', ' | '))
    assert 'Đã gửi 1 căn đề xuất' in txt, txt[:800]
    shot(pg, 'm5x-sent')
    assert not errs, errs; pg.close()
    # 2) bot bao cho Yen (hang doi that)
    sink = []; ctx.bot.sink = sink
    R.arun(feat_match.process_outbox_notifications(ctx))
    resp = [m for m in sink if m['chat'] == B]
    assert resp and resp[-1]['text'].startswith('🎉 Có môi giới phản hồi cho khách <b>Lukas Schneider</b>'), sink
    flow['response'] = resp[-1]; print('RESP->Yen', resp[-1])
    # 3) Yen: bang de xuat -> tim -> Xac nhan 1 can
    pg, errs = page(cx, '/xbroker/board/' + RID, B)
    txt = pg.inner_text('body'); print(scheme, 'board', txt[:700].replace('\n', ' | '))
    taps['m5x-board'] = [round(v, 4) for v in pg.evaluate(BOX, '[data-short]')]
    shot(pg, 'm5x-board')
    pg.click('[data-short]'); pg.wait_for_timeout(1500)
    b = pg.evaluate(BTN, 'Xác nhận 1 căn'); assert b, pg.inner_text('body')[:800]
    taps['m5x-picked'] = [round(v, 4) for v in b]
    shot(pg, 'm5x-picked')
    pg.evaluate(CLICK, 'Xác nhận 1 căn'); pg.wait_for_timeout(1500)
    txt = pg.inner_text('body'); print(scheme, 'open', txt[:700].replace('\n', ' | '))
    assert 'đã xác nhận' in txt, txt[:800]
    shot(pg, 'm5x-open')
    assert not errs, errs; cx.close(); br.close()
sink = []; ctx.bot.sink = sink
R.arun(feat_match.process_outbox_notifications(ctx))
flow['after_confirm'] = sink; print('SAU XAC NHAN', json.dumps(sink, ensure_ascii=False)[:1500])
if scheme == 'light':
    (OUT / ('real%s.json' % LSFX)).write_text(json.dumps(flow, ensure_ascii=False, indent=1), encoding='utf-8')
    (OUT / ('taps%s.json' % LSFX)).write_text(json.dumps(taps, indent=1), encoding='utf-8')
print('xong', taps)
