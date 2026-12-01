"""Them 2 demo: m4 (diem chat luong) va m5 (lien moi gioi) vao demos.json + 2 section vao landing_template.html.
Chu lay tu bot that: python real_text_xbroker.py --shoot (src/xbroker_real.json + app_shots/xb/*). Chay SAU gen_demos_two_way.py. Idempotent."""
import json, pathlib, shutil, html
from _imgcopy import copy_or_skip
R = pathlib.Path(__file__).resolve().parents[3]
V4 = pathlib.Path(__file__).resolve().parent
d = json.loads((V4 / 'src/xbroker_real.json').read_text(encoding='utf-8'))
IMG = R / 'webapp/static/landing/img'
for n in ('xb-propose', 'xb-board', 'q-sheet'):
    for suf in ('', '-toi'):
        copy_or_skip(V4 / 'app_shots/xb' / (n + suf + '.jpg'), IMG / (n + suf + '.jpg'))
BOT = dict(name='Daisy · Trợ lý ảo TrueNest', av='D')
bot = lambda t, rows=None: dict(k='msg', d='bot', text=t, **({'rows': rows} if rows else {}))
tap = lambda t: dict(k='tap', t=t)
app = lambda i: dict(k='app', img=i, dark=True)

D = json.loads((R / 'webapp/static/landing/demos.json').read_text(encoding='utf-8'))
saved = D['b1']['steps'][3]  # "Đã lưu ✅ ..." that b1 already took from the real bot
m4 = dict(BOT, steps=[
    dict(saved), tap('✅ Xong'),
    bot('Xong! Đã nhập 1 căn ✅', [['📱 Xem trong web app'], ['☰ Trang chính']]),
    tap('📱 Xem trong web app'), app('q-sheet')])
lead, post, prop = d['lead_dm'][0], d['posted_text'], d['poster_dm'][0]
m5 = dict(BOT, steps=[
    bot('Khách <b>' + d['confirm_prompt']['client'] + '</b> cần: ' + d['confirm_prompt']['summary'] + '\nĐăng tìm liên môi giới?',
        [['📣 Đăng tìm liên môi giới'], ['⬅️ Quay lại']]),
    tap('📣 Đăng tìm liên môi giới'), bot(post),
    bot(lead['text'], lead['rows']), tap(lead['rows'][0][0]), app('xb-propose'),
    bot(prop['text'], prop['rows']), tap(prop['rows'][0][0]), app('xb-board')])
D.update(m4=m4, m5=m5)
(R / 'webapp/static/landing/demos.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

SEC = {
    'm4': ('Chấm điểm tin, chỉ rõ thiếu gì.',
           'Mỗi căn có điểm chất lượng 0–100. Mở ra thấy từng mục còn thiếu và bổ sung sẽ được thêm bao nhiêu điểm, để tin đủ đầy trước khi gửi khách.',
           'q-sheet', 'Vì sao có điểm này'),
    'm5': ('Chưa có căn? Đăng tìm liên môi giới.',
           'Một chạm đăng nhu cầu của khách. Môi giới có căn khớp nhận tin ngay, đề xuất căn qua mini app; bạn xem bảng đề xuất và chọn.',
           'xb-board', 'Bảng đề xuất từ môi giới'),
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
