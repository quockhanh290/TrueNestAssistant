"""Them 2 demo lich xem (v1 dat lich, v2 sau buoi xem + chot) vao demos.json + 2 section vao landing_template.html.
Chu lay tu bot that: python real_text_viewing.py --shoot (src/viewing_real.json + app_shots/vw/*). Chay SAU gen_demos_xbroker.py. Idempotent."""
import json, pathlib, shutil, html
from _imgcopy import copy_or_skip
R = pathlib.Path(__file__).resolve().parents[3]
V4 = pathlib.Path(__file__).resolve().parent
d = json.loads((V4 / 'src/viewing_real.json').read_text(encoding='utf-8'))
IMG = R / 'webapp/static/landing/img'
for n in ('pending', 'client', 'list', 'outcome'):
    for suf in ('', '-toi'):
        copy_or_skip(V4 / 'app_shots/vw' / (n + suf + '.jpg'), IMG / ('vw-' + n + suf + '.jpg'))
BOT = dict(name='Daisy · Trợ lý ảo TrueNest', av='D')


def anh(t):  # landing noi voi "anh"; bot that goi "chi" theo gioi tinh gia dinh demo
    return t.replace('Chị', 'Anh').replace('chị', 'anh')


def bot(x):
    o = dict(k='msg', d='bot', text=anh(x['text']))
    if x.get('rows'):
        o['rows'] = [list(r) for r in x['rows']]
    return o


tap = lambda t: dict(k='tap', t=t)
app = lambda i: dict(k='app', img=i, dark=True)
v1 = dict(BOT, steps=[bot(d['invite']), tap('Chọn giờ xem'), app('vw-pending'), app('vw-client'), app('vw-list')])
v2 = dict(BOT, steps=[
    bot(d['pre30']), bot(d['happened']), tap('✅ Có, đã xem'),
    bot(d['debrief']), tap('📱 Mở trong app'), app('vw-outcome'),
    bot(d['home_question']), tap('🔑 Chốt'), bot(d['closed'])])
p = R / 'webapp/static/landing/demos.json'
D = json.loads(p.read_text(encoding='utf-8'))
D.update(v1=v1, v2=v2)
p.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
SEC = {
    'v1': ('Khách chọn xem căn, lịch hẹn vào tay bạn.',
           'Khách chọn căn và giờ rảnh trên Ember, Daisy báo bạn ngay. Chọn giờ trong app, thông tin khách hiện ra, lịch xem ghi rõ căn nào, mấy giờ.',
           'vw-list', 'Lịch xem trong mini app'),
    'v2': ('Xem xong, Daisy hỏi kết quả, khách chốt thì ghi giao dịch.',
           'Daisy nhắc trước buổi xem, hỏi sau buổi xem, và gửi bạn nhận xét của khách về từng căn. Căn nào khách chốt, bấm ghi giao dịch.',
           'vw-outcome', 'Kết quả buổi xem'),
}
T = R / 'webapp/landing_template.html'
h = T.read_text(encoding='utf-8')
new = ''
for sid, (title, text, img, cap) in SEC.items():
    if 'id="%s"' % sid in h:
        continue
    new += ('<section class="blk" id="%s"><div class="wrap"><div class="txt"><span class="who">Daisy · Môi giới</span><h2>%s</h2><p>%s</p></div>'
            '<div class="dm" data-demo="%s"><noscript><div class="pair"><figure class="phone"><img class="l" src="/static/landing/img/%s.jpg" alt="%s" width="600" height="1298" loading="lazy">'
            '<img class="d" src="/static/landing/img/%s-toi.jpg" alt="" width="600" height="1298" loading="lazy"><figcaption>Mini app</figcaption></figure></div></noscript></div></div></section>'
            % (sid, html.escape(title), html.escape(text), sid, img, html.escape(cap), img))
if new:
    k = h.index('<section class="blk" id="b2"')
    h = h[:k] + new + h[k:]
    T.write_text(h, encoding='utf-8')
print('ok', len(D), 'demo; sections added:', bool(new))
