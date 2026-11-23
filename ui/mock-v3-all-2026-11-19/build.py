"""Dung form.html, settings.html, tools.html, lists.html, dashboard.html, index.html va bundle.html (mot tep tu chua).
Chay: python build.py. Khong CDN, khong fetch. Mau chi qua token."""
import base64, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REL = '../mock-renter-2026-11-08/_base/'
MIME = {'.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png'}
CSS = [REL + 'fonts.css', '../mock-v3-hybrid-2026-11-16/tokens-palettes.css', '../mock-v3-hybrid-2026-11-16/v3.css', 'shared.css']
JS0 = [REL + 'data.js', REL + 'icons.js', '../mock-v3-hybrid-2026-11-16/icons-extra.js', 'kit.js']

CATS = [
 ('form', 'Form', 'form.js', 'Biểu mẫu nhập liệu: đăng/sửa căn, thêm/sửa khách, đặt lịch xem, ghi nhận chốt, hồ sơ, mẫu tin nhắn. Một nút đáy chính, trường lỗi hiện ngay dưới ô.', [
  ('fListingNew', 'F1 · Đăng căn mới', '/listings/new'), ('fListingErr', 'F2 · Đăng căn, báo lỗi', '/listings/new (lỗi)'),
  ('fListingEdit', 'F3 · Sửa căn', '/listings/:id/edit'), ('fClientNew', 'F4 · Thêm khách', '/clients/new'), ('fClientEdit', 'F5 · Sửa khách', '/clients/:id/edit'),
  ('fViewingNew', 'F6 · Đặt lịch xem', '/viewings/new'), ('fDealNew', 'F7 · Ghi nhận chốt', '/deals/new'),
  ('fProfileEdit', 'F8 · Sửa hồ sơ', '/profile/edit'), ('fTplNew', 'F9 · Mẫu tin nhắn mới / sửa', '/tools/templates/new + :id/edit')]),
 ('settings', 'Cài đặt và hồ sơ', 'settings.js', 'Cài đặt có mục chọn Bộ màu (4 bộ Claude) và Kiểu danh sách căn (4 kiểu), bấm thử được và áp dụng cho cả trang. Hồ sơ, thông báo, nâng cấp, chào mừng, trợ giúp.', [
  ('sSettings', 'S1 · Cài đặt', '/settings'), ('sSettingsErr', 'S2 · Cài đặt, lỗi mạng', '/settings (lỗi)'), ('sPost', 'S3 · Cài đặt bài đăng', '/settings/post'),
  ('sProfile', 'S4 · Hồ sơ', '/profile'), ('sNotif', 'S5 · Thông báo', '/profile/notifications'), ('sNotifErr', 'S6 · Thông báo, lỗi lưu', '/profile/notifications (lỗi)'),
  ('sUpgrade', 'S7 · Nâng cấp', '/profile/upgrade'), ('sWelcome', 'S8 · Chào mừng', '/welcome'), ('sHelp', 'S9 · Trợ giúp', '/help')]),
 ('tools', 'Công cụ', 'tools.js', 'Trang chủ công cụ, marketing, mẫu tin nhắn (có trạng thái rỗng), chi tiết mẫu, bài đăng của căn, xem lại trước khi gửi cho khách.', [
  ('tTools', 'T1 · Công cụ', '/tools'), ('tMarketing', 'T2 · Marketing', '/tools/marketing'), ('tTpls', 'T3 · Mẫu tin nhắn', '/tools/templates'),
  ('tTplsEmpty', 'T4 · Mẫu, rỗng', '/tools/templates (rỗng)'), ('tTplKey', 'T5 · Chi tiết mẫu', '/tools/templates/:key'), ('tPost', 'T6 · Bài đăng của căn', '/listings/:id/post'), ('tReview', 'T7 · Xem lại trước khi gửi', '/send/review')]),
 ('lists', 'Danh sách phụ', 'lists.js', 'Lịch xem (có trạng thái rỗng), đã chốt và chi tiết, căn đã gửi, liên môi giới, chọn giờ. Dòng căn theo kiểu danh sách đang chọn.', [
  ('lViewings', 'L1 · Lịch xem', '/viewings'), ('lViewingsEmpty', 'L2 · Lịch xem, rỗng', '/viewings (rỗng)'), ('lDeals', 'L3 · Đã chốt', '/deals'), ('lDeal', 'L4 · Chi tiết chốt', '/deals/:id'),
  ('lShares', 'L5 · Căn đã gửi', '/shares'), ('lXb', 'L6 · Liên môi giới', '/xbroker'), ('lXbDetail', 'L7 · Yêu cầu xem căn', '/xbroker/:id'), ('lPick', 'L8 · Chọn giờ xem', '/pick/:id')]),
 ('dashboard', 'Dashboard', 'dashboard.js', 'Hai phương án bố cục làm lại: A là ô số liệu cộng vành trạng thái; B là số lớn cộng cột, phễu và căn xem nhiều. Cả hai có danh sách Hôm nay, tối đa một hành động chính.', [
  ('dA', 'D1 · Phương án A', '/dashboard (A)'), ('dB', 'D2 · Phương án B', '/dashboard (B)'), ('dEmpty', 'D3 · Chưa có số liệu', '/dashboard (rỗng)')]),
]
PAL = [('cl', 'Claude kem cam'), ('clm', 'Claude kem mực'), ('clo', 'Claude olive'), ('clb', 'Claude xanh khói')]
LST = [('chat', 'Dòng ảnh nhỏ'), ('dense', 'Dày hơn'), ('luoi', 'Lưới 2 cột'), ('anh', 'Thẻ ảnh lớn')]


def rd(p):
    with open(os.path.normpath(os.path.join(HERE, p)), encoding='utf-8') as f:
        return f.read()


def b64(path):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (MIME[os.path.splitext(path)[1]], base64.b64encode(f.read()).decode())


def controls():
    h = '<div class="ctl"><div class="pals" role="group" aria-label="Bộ màu">'
    h += ''.join('<button data-p="%s"><span class="sw sw-%s"><i></i><i></i></span>%s</button>' % (k, k, n) for k, n in PAL)
    h += '</div><div class="lay" role="group" aria-label="Kiểu danh sách căn">' + ''.join('<button data-l="%s">%s</button>' % (k, n) for k, n in LST)
    return h + '</div><div class="tog" role="group" aria-label="Sáng hoặc tối"><button data-t="light">Sáng</button><button data-t="dark">Tối</button></div></div>'


def head(title, desc):
    return '<div class="top"><div><h1>%s</h1><p class="m-b">%s</p></div>%s</div>' % (title, desc, controls())


def strip(cat):
    h = '<div class="strip">'
    for sid, t, route in cat[4]:
        h += '<div class="cell"><h3>%s <span>%s</span></h3><div class="phone" data-screen="%s"></div></div>' % (t, route, sid)
    return h + '</div>'


def nav(cur, bundle=False):
    h = '<div class="cat-row">'
    if bundle:
        for c in CATS:
            h += '<button class="cat" data-cat="%s">%s</button>' % (c[0], c[1])
    else:
        h += '<a class="cat" href="index.html">Mục lục</a>'
        for c in CATS:
            h += '<a class="cat%s" href="%s.html">%s</a>' % (' on' if c[0] == cur else '', c[0], c[1])
    return h + '</div>'


def page(title, body, scripts):
    css = ''.join('<link rel="stylesheet" href="%s">\n' % c for c in CSS)
    js = ''.join('<script src="%s"></script>\n' % s for s in JS0 + scripts)
    return ('<!doctype html>\n<html lang="vi" data-theme="light" data-palette="cl" data-list="chat" data-style="mem">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n<title>%s</title>\n%s</head>\n<body>\n%s\n%s<script>K.init();</script>\n</body>\n</html>\n' % (title, css, body, js))


def write(name, s):
    with open(os.path.join(HERE, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)


for c in CATS:
    write(c[0] + '.html', page('Mẫu v3 · ' + c[1], nav(c[0]) + head(c[1], c[3]) + strip(c), [c[2]]))

toc = '<div class="toc">' + ''.join('<a href="%s.html"><b>%s</b><span>%s</span><em>%s</em></a>' % (c[0], c[1], '%d màn' % len(c[4]), ' · '.join(x[2] for x in c[4])) for c in CATS) + '</div>'
idx = (nav('') + head('Mẫu giao diện v3: các màn còn thiếu (môi giới)', 'Mẫu chỉ để duyệt, chưa phải code. Khổ 390px, mặc định bộ Claude kem cam. Chọn bộ màu, kiểu danh sách căn, sáng hoặc tối ở đầu mỗi trang; lựa chọn giữ khi chuyển trang. Căn lấy từ data.js (căn thật Đà Nẵng); tên khách, giờ, số liệu là số giả, đánh dấu †.') + toc +
       '<div class="notes m-b"><div><b>Chưa dựng</b>/canxem và /canxem/:kind/:id đã có mẫu riêng; /clients, /listings, trang chính và các màn khách thuê đã có mẫu hybrid; nhóm /admin ngoài phạm vi lượt này.</div><div><b>Một tệp để xem</b>bundle.html gộp cả năm loại, chuyển loại bằng nút ở đầu, mở thẳng bằng trình xem tệp.</div></div>')
write('index.html', page('Mẫu v3 · mục lục', idx, []))


# ---- bundle ----
def inline_css(href):
    path = os.path.normpath(os.path.join(HERE, href))
    base = os.path.dirname(path)
    css = re.sub(r'/\*.*?\*/', '', rd(href), flags=re.S)
    return re.sub(r'url\(([^)]+)\)', lambda m: 'url(%s)' % b64(os.path.join(base, m.group(1).strip('\'"'))) if not m.group(1).startswith(('data:', '#')) else m.group(0), css)


styles = ''.join(inline_css(c) + '\n' for c in CSS)
imgs = {}
parts = []
for s in JS0 + [c[2] for c in CATS]:
    code = rd(s).replace(REL, '')
    for p in set(re.findall(r'img/[\w.-]+\.jpg', code)):
        imgs[p] = b64(os.path.join(HERE, REL, p))
    parts.append('<script>\n' + code.replace('</script', '<\\/script') + '\n</script>')
    if s.endswith('data.js'):
        parts.append('<script>window.IMG={' + ','.join('"%s":"%s"' % (k, v) for k, v in sorted(imgs.items())) + '};</script>')
body = nav('', True) + head('Mẫu giao diện v3: các màn còn thiếu (môi giới)', 'Một tệp tự chứa. Chọn loại màn ở hàng nút đầu trang; bộ màu, kiểu danh sách căn và sáng/tối áp dụng cho mọi loại. Tên khách, giờ, số liệu là số giả, đánh dấu †.')
for c in CATS:
    body += '<section data-cat="%s"%s><h2 class="sh">%s</h2><p class="m-b sp">%s</p>%s</section>' % (c[0], '' if c[0] == 'form' else ' hidden', c[1], c[3], strip(c))
out = ('<title>Mẫu giao diện v3: các màn còn thiếu</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>\n' + styles + '.sh{max-width:1700px;margin:0 auto;font:600 20px/28px var(--f-body)}.sp{max-width:1700px;margin:2px auto 12px;font:400 13px/18px var(--f-body);color:var(--b-ink-2)}\n</style>\n' + body + '\n' + '\n'.join(parts) +
       '\n<script>K.init();var f=document.querySelector(".cat");if(f)f.classList.add("on");</script>\n')
bad = [p for p in ('../', 'http://', 'https://', 'fetch(', '@import', '<link', '<html', '<head', '<body') if p in out.replace('http://www.w3.org/2000/svg', '')]
if bad:
    print('CANH BAO con chua:', bad)
    for p in bad:
        i = out.replace('http://www.w3.org/2000/svg', '').find(p)
        print('  ', p, '->', out[max(0, i - 60):i + 80].replace('\n', ' '))
    sys.exit(1)
write('bundle.html', out)
print('bundle.html: %.2f MB' % (len(out.encode('utf-8')) / 1e6))
