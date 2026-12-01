"""Them 3 demo (m1 can->khach, m2 khach->can, m3 trung/cap nhat) vao demos.json + 3 section vao landing_template.html.
Chu lay tu bot that: python real_text_two_way.py --shoot (src/two_way_real.json + app_shots/two_way/*). Idempotent."""
import json, pathlib, shutil, html
from _imgcopy import copy_or_skip
R = pathlib.Path(__file__).resolve().parents[3]
V4 = pathlib.Path(__file__).resolve().parent
d = json.loads((V4 / 'src/two_way_real.json').read_text(encoding='utf-8'))
IMG = R / 'webapp/static/landing/img'
for n in ('share-a', 'share-b', 'ct-b', 'ct-c'):
    for suf in ('', '-toi'):
        copy_or_skip(V4 / 'app_shots/two_way' / (n + suf + '.jpg'), IMG / (n + suf + '.jpg'))
BOT = dict(name='Daisy · Trợ lý ảo TrueNest', av='D')


def bot(text, rows=None):
    o = dict(k='msg', d='bot', text=text)
    if rows:
        o['rows'] = rows
    return o


def tap(t):
    return dict(k='tap', t=t)


def app(img):
    return dict(k='app', img=img, dark=True)


SENT = [['📋 Copy tin nhắn'], ['📝 Đổi mẫu'], ['✅ Đã gửi cho khách'], ['🌐 Đổi ngôn ngữ'], ['⬅️ Chọn lại']]
a, b, c = d['A_notice'], d['B_matches'], d['C_dup']['sent'][0]
btn = [[x['text']] for x in a['buttons']]
m1 = dict(BOT, steps=[
    bot('Đã lưu ✅ (🏠 2PN · Coral Bay Suites, 12,5tr/tháng 🟢 mới)'),
    bot(a['text'], btn), tap(a['buttons'][0]['text']),
    bot(d['A_send']['message'] + '\n\n<i>👆 Tin nhắn đã soạn xong (🇨🇳 中文)</i>', SENT),
    tap('✅ Đã gửi cho khách'), app('share-a')])
m2 = dict(BOT, steps=[
    dict(k='msg', d='me', text='Khách Anna Novak, 0900000777, 2 phòng ngủ, Hải Châu hoặc Thanh Khê, dưới 14tr, dọn vào đầu tháng 12'),
    bot('Em đã lưu khách <b>Anna Novak</b> 🔴 ✓\n💰 ' + d['B_client']['summary'],
        [['🔍 Tìm tin phù hợp'], ['👀 Xem khách'], ['📱 Sửa trong app'], ['➕ Thêm khách khác'], ['☰ Trang chính']]),
    tap('🔍 Tìm tin phù hợp'), bot(b['text'], b['rows']), tap('Gửi 1'),
    bot(d['B_send']['message'] + '\n\n<i>👆 Tin nhắn đã soạn xong (🇬🇧 English)</i>', SENT),
    tap('✅ Đã gửi cho khách'), app('share-b'), app('ct-b')])
m3 = dict(BOT, steps=[
    dict(k='msg', d='me', text='Coral Bay Suites 905 Sơn Trà 2PN view biển. Giá 10.8tr. LH 0900000101', fwd='Kênh Cho Thuê Đà Nẵng'),
    bot(c['text'], c['rows']), tap('👀 Xem tin cũ'), app('ct-c')])
p = R / 'webapp/static/landing/demos.json'
D = json.loads(p.read_text(encoding='utf-8'))
D.update(m1=m1, m2=m2, m3=m3)
p.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

SEC = {
    'm1': ('Lưu căn mới, khách phù hợp báo ngay.',
           'Vừa lưu căn, Daisy báo luôn khách nào của bạn hợp. Bấm gửi: tin soạn sẵn theo ngôn ngữ của khách, kèm trang chia sẻ có ảnh và chi tiết.',
           'share-a', 'Trang khách mở từ link'),
    'm2': ('Lưu khách mới, căn có sẵn hiện luôn.',
           'Nhập nhu cầu một lần, Daisy tìm ngay các căn đang trống trong kho của bạn. Xem căn, bấm gửi cho khách.',
           'ct-b', 'Chi tiết căn trong mini app'),
    'm3': ('Forward lại căn cũ? Cập nhật, đừng tạo bản sao.',
           'Daisy nhận ra căn đã có, chỉ rõ sẽ đổi gì (giá, ảnh) rồi để bạn chọn: cập nhật tất cả, giữ riêng, hoặc chọn từng trường.',
           'ct-c', 'Tin cũ trong mini app'),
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
