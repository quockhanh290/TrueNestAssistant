"""Sap lai phan Moi gioi cua landing theo y Khanh 01/12/2026:
  1) Bot bao hai chieu: m1 (luu can -> khach khop) , m2 (luu khach -> can co san)
  2) Bon tinh nang: b1 (forward tin tao can, rut gon), m4 (cham diem), f3 (trang chia se), f4 (bai dang da ngon ngu)
  3) m5 lien moi gioi
  4) v1, v2 (lich xem, chot), m3 (cap nhat can cu), b4 (can cu tu an)
Bo b2 (trung chu de m2), b3 (trung m5). Chay SAU gen_demos*.py, TRUOC gen_screens.py. Idempotent."""
import json, pathlib, re, html
R = pathlib.Path(__file__).resolve().parents[3]
T = R / 'webapp/landing_template.html'
D = R / 'webapp/static/landing/demos.json'
d = json.loads(D.read_text(encoding='utf-8'))
t = T.read_text(encoding='utf-8')

# ---- demos.json
# build.py chay gen_screens SAU file nay: gan truoc 'scr' theo map.json de nhan ra man dung tay
MAP = json.loads((pathlib.Path(__file__).parent / 'src/scr/map.json').read_text(encoding='utf-8'))
for _d in d.values():
    for _s in _d['steps']:
        if _s.get('k') == 'app' and _s.get('img') in MAP:
            _s.setdefault('scr', MAP[_s['img']])
IMG = dict(img='app-b1t', dark=True)   # anh tinh du phong (noscript/test) cho buoc dung tay moi
b1 = d['b1']
steps = b1['steps']
cut = next(i for i, s in enumerate(steps) if s.get('k') == 'app')          # lan dau sang app (danh sach can)
if any(s.get('scr') in ('b1-detail', 'b1-tall', 'b1-copied', 'b1-public') for s in steps):
    saved = [s for s in steps[:cut] if s.get('k') in ('msg', 'tap')][-2:]   # "Xong! Da nhap 1 can" + "Xem trong web app"
    d['f3'] = dict(b1, steps=saved + [s for s in steps if s.get('scr') in ('b1-detail', 'b1-tall', 'b1-copied', 'b1-public')])
    d['f4'] = dict(b1, steps=saved + [dict(k='app', scr='b1-tall', hold=1400, **IMG), dict(k='app', scr='post-vi', hold=2200, **IMG),
                                      dict(k='app', scr='post-en', **IMG)])
    b1['steps'] = steps[:cut + 1]
# m5: noi tiep bang de xuat toi buoc xac nhan -> mo lien he (chu theo pages-xboard.js + db/xbroker_confirm.py)
m5 = d['m5']['steps']
if not any(s.get('scr') == 'xb-open' for s in m5):
    XB = dict(img='xb-board', dark=True)
    m5[-1]['hold'] = 1800
    m5 += [dict(k='app', scr='xb-picked', hold=1800, **XB), dict(k='app', scr='xb-confirm', hold=2000, **XB), dict(k='app', scr='xb-open', **XB)]
# m1 (Khanh 01/12): mo dau bang chuyen tiep tin -> tom tat -> luu, roi moi bao khach khop; gui khach tieng Anh (Emma) thay tieng Trung.
# Chu that: src/m1_en_real.json (real_text_m1en.py).
M1 = json.loads((pathlib.Path(__file__).parent / 'src/m1_en_real.json').read_text(encoding='utf-8'))
m1 = d['m1']['steps']
if m1[0].get('d') != 'me':
    FWD = ('Cho thuê căn hộ Coral Bay Suites 1204, đường Hoàng Sa, Sơn Trà. 2PN 2WC, 68m2, tầng 12, full nội thất, view biển, gần biển. '
           'Giá 12.5tr/tháng, cọc 1 tháng, thuê tối thiểu 6 tháng. LH 0900000101')
    notice = next(s for s in m1 if s.get('k') == 'msg' and s.get('rows'))
    SENT = [['📋 Copy tin nhắn'], ['📝 Đổi mẫu'], ['✅ Đã gửi cho khách'], ['🌐 Đổi ngôn ngữ'], ['⬅️ Chọn lại']]
    share = next(s for s in m1 if s.get('k') == 'app')
    d['m1']['steps'] = [
        dict(k='msg', d='me', text=FWD, fwd='Kênh Cho Thuê Đà Nẵng', photo='/static/landing/img/fwd-coral.jpg'),
        dict(k='msg', d='bot', text=M1['summary']['text'], rows=M1['summary']['rows']),
        dict(k='tap', t='✅ Đúng rồi, lưu tin'),
        m1[0],                                              # 'Da luu ✅ (2PN · Coral Bay Suites, 12,5tr ...)'
        notice, dict(k='tap', t=M1['emma_button']),
        dict(k='msg', d='bot', text=M1['send_en']['message'] + '\n\n<i>👆 Tin nhắn đã soạn xong (🇬🇧 English)</i>', rows=SENT),
        dict(k='tap', t='✅ Đã gửi cho khách'), share]
# Gui khach theo dung luong bot (Khanh 01/12, broker_clients/feat_sendclient.py):
#   cham Copy -> s2c_copy gui tin chu tron; cham Da gui -> s2c_sent ghi nhan + link 🌐; cham link -> trang /s/ khach nhan.
#   client_pronoun: Emma gender female -> 'chị'; Anna khong co gender -> 'anh/chị'. Moi gioi demo xung 'anh'.
SENT_CONFIRM = ('Em đã ghi gửi {n} căn cho <b>{name}</b> ✓. Khi {cpn} ấy trả lời, anh bấm [Khách đã chọn căn]. '
                'Em sẽ nhắc lại sau 2 ngày.\n🌐 {url}')
def send_tail(steps, name, cpn, apps):
    if any(s.get('link') for s in steps):
        return steps
    i = next(i for i, s in enumerate(steps) if s.get('k') == 'msg' and ['📋 Copy tin nhắn'] in (s.get('rows') or []))
    composed = steps[i]
    plain = composed['text'].split('\n\n<i>👆')[0]
    url = re.search(r'https://\S+/s/\S+', plain).group(0)
    return steps[:i + 1] + [
        dict(k='tap', t='📋 Copy tin nhắn'),
        dict(k='msg', d='bot', text=plain),
        dict(k='tap', t='✅ Đã gửi cho khách'),
        dict(k='msg', d='bot', text=SENT_CONFIRM.format(n=1, name=name, cpn=cpn, url=url), rows=[['Khách đã chọn căn'], ['☰ Trang chính']]),
        dict(k='tap', t=url, link=True),
    ] + [dict(k='app', scr=a, img=a, dark=True, tab='Trang khách nhận') for a in apps]
d['m1']['steps'] = send_tail(d['m1']['steps'], 'Emma Wilson', 'chị', ['share-a'])
d['m2']['steps'] = send_tail(d['m2']['steps'], 'Anna Novak', 'anh/chị', ['share-b'])   # bo ct-b: ket thuc o trang khach nhan
# f4: man khong phai tieng Viet chi dung tieng Anh (Khanh 01/12) -> bo buoc bai tieng Trung
f4 = d.get('f4', {}).get('steps', [])
if any(s.get('scr') == 'post-zh' for s in f4):
    f4[:] = [s for s in f4 if s.get('scr') != 'post-zh']
    f4[-1].pop('hold', None)
for k in ('b2', 'b3'):
    d.pop(k, None)
D.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

# ---- template
def sec(sid, h2, p, alt):
    return ('<section class="blk" id="%s"><div class="wrap"><div class="txt"><span class="who">Daisy · Môi giới</span><h2>%s</h2><p>%s</p></div>'
            '<div class="dm" data-demo="%s"><noscript><div class="pair"><figure class="phone"><img class="l" src="/static/landing/img/app-b1.jpg" alt="%s" '
            'width="600" height="1298" loading="lazy"><img class="d" src="/static/landing/img/app-b1-toi.jpg" alt="" width="600" height="1298" loading="lazy">'
            '<figcaption>Mini app</figcaption></figure></div></noscript></div></div></section>') % (sid, html.escape(h2), html.escape(p), sid, html.escape(alt))

NEW = {
    'f3': sec('f3', 'Trang chia sẻ chuyên nghiệp, gửi khách một link.',
              'Mỗi căn có một trang riêng cho khách: ảnh, giá, thông số, bản đồ, liên hệ của bạn và form đặt lịch xem. '
              'Chép link dán vào Zalo, WhatsApp; khách tự đổi sang ngôn ngữ của mình.', 'Trang chia sẻ căn cho khách'),
    'f4': sec('f4', 'Một căn, bài đăng nhiều ngôn ngữ.',
              'Daisy viết bài đăng từ thông tin căn đã có: tiếng Việt, Anh, Trung, Hàn, Nga. Chọn kênh, xem trước, '
              'sao chép rồi đăng Facebook, Zalo hay nhóm Telegram. Không phải gõ lại.', 'Bài đăng đa ngôn ngữ'),
}
EDIT = {
    'm5': ('Chưa có căn? Đăng tìm liên môi giới.',
           'Một chạm đăng nhu cầu của khách, không lộ tên và số của khách. Môi giới có căn khớp nhận tin ngay và đề xuất qua mini app. '
           'Bạn xem bảng đề xuất, thả tim căn ưng rồi bấm Xác nhận: lúc đó liên hệ hai bên mới mở, hoa hồng hai bên tự thoả thuận.'),
    'b1': ('Chuyển tiếp tin là có căn.',
           'Chuyển tiếp tin đăng từ Zalo, Facebook hay nhóm Telegram cho Daisy, hoặc thêm Daisy vào nhóm có sẵn. '
           'Daisy tóm tắt, bạn bấm lưu, căn vào kho. Thiếu thông tin thì bổ sung 1–2 chạm.'),
}
secs = {m.group(1): m.group(0) for m in re.finditer(r'<section class="blk" id="(\w+)">.*?</section>', t, re.S)}
for k, (h2, p) in EDIT.items():
    s = secs[k]
    s = re.sub(r'<h2>.*?</h2>', '<h2>%s</h2>' % html.escape(h2), s, count=1, flags=re.S)
    s = re.sub(r'<p>.*?</p>', '<p>%s</p>' % html.escape(p), s, count=1, flags=re.S)
    secs[k] = s
secs.update({k: v for k, v in NEW.items() if k not in secs})
ORDER = ['m1', 'm2', 'b1', 'm4', 'f3', 'f4', 'm5', 'v1', 'v2', 'm3', 'b4']
# vung phan moi gioi: tu sau <section ... id="mg"> toi truoc <section ... id="kh">
a = t.index('</section>', t.index('id="mg"')) + len('</section>')
b = t.index('<section class="blk grp" id="kh"')
body = ''.join(secs[k] for k in ORDER)
t = t[:a] + body + t[b:]
# nhom chip dau phan moi gioi theo thu tu moi (nguon: gen_groups.py MG)
CHIPS = ['Khớp căn ↔ khách hai chiều', 'Chuyển tiếp tin tạo căn', 'Chấm điểm tin', 'Trang chia sẻ cho khách', 'Bài đăng đa ngôn ngữ', 'Đăng tìm liên môi giới']
i = t.index('id="mg"'); j = t.index('<ul class="chips">', i); k = t.index('</ul>', j)
t = t[:j] + '<ul class="chips">' + ''.join('<li>%s</li>' % html.escape(c) for c in CHIPS) + t[k:]
# m2 ket thuc o trang khach nhan (share-b), anh tinh du phong theo
t = t.replace('<img class="l" src="/static/landing/img/ct-b.jpg" alt="Chi tiết căn trong mini app"', '<img class="l" src="/static/landing/img/share-b.jpg" alt="Trang khách mở từ link"')
t = t.replace('src="/static/landing/img/ct-b-toi.jpg"', 'src="/static/landing/img/share-b-toi.jpg"')
T.write_text(t, encoding='utf-8')
print('ok', len(re.findall(r'data-demo="(\w+)"', t)), 'demo')
