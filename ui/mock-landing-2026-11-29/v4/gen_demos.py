"""Sinh webapp/static/landing/demos.json (kich ban hoi thoai, chuoi that tu .coord/chatshots + renter_text) va doi landing_template.html
tu cap anh tinh sang <div class="dm" data-demo=...>. Chay mot lan (idempotent: doc ban sao anh tinh trong v3/index.html-derived template cu o git)."""
import json, pathlib, re, subprocess, sys
from PIL import Image

R = pathlib.Path(__file__).resolve().parents[3]
SRC = pathlib.Path(__file__).resolve().parent / 'src'  # chup lai 30/11 tu code main a0969e79 (bo chup rec/cases/capture da va cho layout goi moi)
sys.path.insert(0, str(R / 'ui/mock-landing-2026-11-29/v3'))
import chat  # noqa: E402  (CHATS: chuoi b3/b4/Ember da duyet)


def load(cid):
    return json.loads((SRC / f'{cid}.json').read_text(encoding='utf-8'))['events']


def pick(ev, pre):
    return next(e for e in ev if (e.get('text') or '').startswith(pre))


def msg(e, **kw):
    o = dict(k='msg', d='me' if e['d'] == 'me' else 'bot', text=e.get('text', ''))
    if e.get('fwd'): o['fwd'] = e['fwd']
    if e.get('rows'): o['rows'] = e['rows']
    o.update(kw)
    return o


c01, c09, c09b, c11 = load('c01'), load('c09'), load('c09b'), load('c11')
D = {}
_tl = json.loads((R / 'ui/mock-landing-2026-11-29/v4/app_shots/tall.json').read_text()); _td = json.loads((R / 'ui/mock-landing-2026-11-29/v4/app_shots/tall-toi.json').read_text())
TALL_E = [round(_tl['y1'] / _tl['h'] * 100, 3), round(_td['y1'] / _td['h'] * 100, 3)]  # cuon muot tren anh dai
fwd = dict(c01[0]); fwd['text'] = 'Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất. Giá 12tr/tháng. LH 0901234567'
D['b1'] = dict(name='Daisy · Trợ lý ảo TrueNest', av='D', steps=[
    msg(fwd, photo='/static/landing/img/photo.jpg'), msg(c01[1]), dict(k='tap', t='✅ Đúng rồi, lưu tin'), msg(c01[3]), dict(k='tap', t='✅ Xong'), dict(k='msg', d='bot', text='Xong! Đã nhập 1 căn ✅', rows=[['📱 Xem trong web app'], ['☰ Trang chính']]), dict(k='tap', t='📱 Xem trong web app'), dict(k='app', img='app-b1a'), dict(k='app', img='app-b1b'), dict(k='app', img='app-b1t', bar='app-b1bar', e=TALL_E, hold=3800), dict(k='app', img='app-b1d', hold=1800), dict(k='app', img='app-b1e')])  # batch_done_cb; app: danh sach -> chi tiet -> cuon toi 'Sao chep link' -> toast -> trang cong khai khach mo tu link, intake/feat_intake.py:4381
D['b2'] = dict(name='Daisy · Trợ lý ảo TrueNest', av='D', steps=[
    msg(c09[8]), msg(c09[9]), dict(k='tap', t='✅ Đúng rồi, tìm tin'), msg(c09[13]),
    dict(k='tap', t='Gửi 1'), msg(c09[15])])
b3 = chat.CHATS['b3']['events'][0]; b4 = chat.CHATS['b4']['events'][0]
D['b3'] = dict(name='Daisy · Trợ lý ảo TrueNest', av='D', steps=[
    msg(c09b[13]), dict(k='tap', t='📣 Đăng tìm liên môi giới'), msg(c09b[15]), dict(k='tap', t='📣 Đăng tìm'), msg(c09b[17])])
b4 = chat.CHATS['b4']['events'][0]
D['b4'] = dict(name='Daisy · Trợ lý ảo TrueNest', av='D', steps=[msg(b4), dict(k='tap', t='🔄 Cập nhật trong web app')])
EM = dict(name='TrueNest · Renter assistant', av='T')
e11, e12, e13, e14 = (chat.CHATS[k]['events'] for k in ('e11', 'e12', 'e13', 'e14'))
# Doi chieu Ember voi main a0969e79 (30/11): ma nhu cau la <code>, them hang Close request; chi giu buoc mini app khi bot that co nut dan toi
# (e11 vi: Edit request -> /request/{id} = kh-nhu-cau; e12: Compare offers -> /offers = kh-de-xuat; e11e chua co anh kh-nhu-cau-en; e13 /booked, e14 khong co nut -> chi chat)
e11[1] = dict(e11[1], text=e11[1]['text'].replace('<b>abc123</b>', '<code>abc123</code>'), rows=[['Edit request'], ['Compare offers'], ['Close request']])
for suf, app12 in (('', 'kh-de-xuat'), ('e', 'kh-de-xuat-en')):
    D['e11' + suf] = dict(EM, steps=[msg(e11[0]), dict(k='tap', t='Confirm'), msg(e11[1])] + ([dict(k='tap', t='Edit request'), dict(k='app', img='kh-nhu-cau')] if not suf else [dict(k='tap', t='Edit request')]))
    D['e12' + suf] = dict(EM, steps=[msg(e12[0]), dict(k='tap', t='Compare offers'), dict(k='app', img=app12)])
    D['e13' + suf] = dict(EM, steps=[msg(e13[0]), msg(e13[1]), dict(k='tap', t='View schedule')])
    D['e14' + suf] = dict(EM, steps=[msg(e14[0]), dict(k='tap', t='Tiếng Việt' if not suf else 'English')])
for s in D.values():
    for st in s['steps']:
        if st['k'] == 'app':
            st.setdefault('dark', st['img'] not in ('kh-trang-chinh', 'kh-trang-chinh-en'))
for _s in D['b1']['steps']:
    if '💡' in (_s.get('text') or ''): _s['text']=_s['text'][:_s['text'].index('💡')].rstrip()  # bot hint nhac nut khong co
(R / 'webapp/static/landing/demos.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

# anh gui kem (tin chuyen tiep)
im = Image.open('D:/TrueNest/TrueNestAssistant/ui/mock-renter-2026-11-08/_base/img/l1-1.jpg').convert('RGB')
im.thumbnail((420, 420)); im.save(R / 'webapp/static/landing/img/photo.jpg', quality=78)

# template: cap anh tinh -> demo
T = R / 'webapp/landing_template.html'
h = T.read_text(encoding='utf-8')
ID = {'b1': 'b1', 'b2': 'b2', 'b3': 'b3', 'b4': 'b4', 'renter': 'e11', 'b12': 'e12', 'b13': 'e13', 'b14': 'e14',
      'renter-en': 'e11e', 'b12e': 'e12e', 'b13e': 'e13e', 'b14e': 'e14e'}
for sec, demo in ID.items():
    pat = re.compile(r'(<section class="blk"[^>]*id="%s"[^>]*>.*?)<div class="pair">(.*?)</figure></div>(</div></section>)' % re.escape(sec), re.S)
    h, n = pat.subn(lambda m: m.group(1) + '<div class="dm" data-demo="%s"><noscript><div class="pair">%s</figure></div></noscript></div>' % (demo, m.group(2)) + m.group(3), h, count=1)
    assert n == 1, sec
T.write_text(h, encoding='utf-8')
print('ok', len(D), 'demo')
