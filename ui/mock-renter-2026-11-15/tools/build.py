"""Dung cac man HTML mau khach thue 15/11/2026 (huong B). Chay: python tools/build.py
Ban chi doc: dung lai _base cua mau 08/11 (tokens, phong, icon, anh RID that). Khong dong vao code app."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
B = '../mock-renter-2026-11-08/_base'
ALL = ('ok', 'loading', 'empty', 'error', 'expired')


def ic(n, c=''):
    return '<svg class="ic %s"><use href="#i-%s"/></svg>' % (c, n)


def img(n, k=1):
    return '%s/img/l%d-%d.jpg' % (B, n, k)


# --- du lieu (lay tu data.js cua mau 08/11: can that tu broker_bot.db, gia VND that) ---
H = {
    1: dict(t='Căn hộ 2PN · Ngũ Hành Sơn', st='Đường Trương Quang Được', p='12.5M', bed=2, a=80, d='Ngũ Hành Sơn'),
    2: dict(t='Căn hộ 2PN · Ngũ Hành Sơn', st='Đường An Dương Vương', p='17.5M', bed=2, a=70, d='Ngũ Hành Sơn'),
    3: dict(t='Căn hộ 1PN · Sơn Trà', st='Sơn Trà', p='18M', bed=1, a=45, d='Sơn Trà'),
    4: dict(t='Căn hộ 2PN · Sơn Trà', st='Sơn Trà', p='20M', bed=2, a=60, d='Sơn Trà'),
    6: dict(t='Căn hộ 2PN · Sơn Trà', st='Võ Nguyên Giáp', p='12M', bed=2, a=70, d='Sơn Trà'),
    8: dict(t='Căn hộ 1PN · Sơn Trà', st='Sơn Trà', p='12.5M', bed=1, a=45, d='Sơn Trà'),
    9: dict(t='Căn hộ 2PN · Cẩm Lệ', st='Cẩm Lệ', p='24M', bed=2, a=72, d='Cẩm Lệ'),
}


def head(title):
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>%s</title>'
            '<link rel="stylesheet" href="%s/tokens.css"><link rel="stylesheet" href="%s/fonts.css">'
            '<link rel="stylesheet" href="%s/base.css"><link rel="stylesheet" href="m15.css"></head>' % (title, B, B, B))


def tail():
    return ('<script src="%s/icons.js"></script><script src="%s/data.js"></script><script src="%s/mock.js"></script></body></html>' % (B, B, B))


def sec(state, html):
    return '<section data-state="%s">%s</section>' % (state, html)


def skel():
    return ('<section data-state="loading" class="st-loading"><div class="sk" style="height:28px;width:55%"></div>'
            '<div class="sk sk--row" style="height:170px"></div><div class="sk sk--row"></div><div class="sk sk--row"></div></section>')


def stblock(kind, icon, title, body, btn='', extra='', top=True):
    return ('<section data-state="%s" class="st st-%s%s" data-q="main"><div class="st__ic">%s</div><h2>%s</h2><p>%s</p>%s%s</section>'
            % (kind, kind, ' st--top' if top else '', ic(icon), title, body, extra, btn))


def err_exp():
    return (stblock('error', 'alert', 'Không kết nối được', 'Kiểm tra mạng rồi thử lại.', '<button class="btn">Thử lại</button>') +
            stblock('expired', 'clock', 'Phiên đã hết', 'Mở lại mini app từ bot để tiếp tục.', '<button class="btn">Mở bot</button>'))


def page(slug, title, ok, empty, bar='', states=ALL, heading=None):
    out = [head(title), '<body><main class="app%s">' % ('' if bar else ' no-bar')]
    out.append(sec('ok', ok))
    if 'loading' in states:
        out.append(skel())
    if 'empty' in states:
        out.append(empty.replace('<div class="ph15">', '<div class="ph15" data-state="empty">', 1))
    if 'error' in states:
        out.append(err_exp())
    out.append('</main>')
    if bar:
        out.append('<div class="actionbar">%s</div>' % bar)
    out.append(tail())
    (ROOT / (slug + '.html')).write_text(''.join(out), encoding='utf-8')


def chip(t, cls='', icon=''):
    return '<span class="chip %s">%s%s</span>' % (cls, ic(icon) if icon else '', t)


def grow(icon, color, t, s, right='', href='', chev=True):
    tag = 'a' if href else 'button'
    h = ' href="%s"' % href if href else ''
    return ('<%s class="grow"%s><span class="grow__ic gi-%s">%s</span><span class="grow__b"><span class="grow__t">%s</span><br>'
            '<span class="grow__s">%s</span></span><span class="grow__r">%s%s</span></%s>' % (tag, h, color, ic(icon), t, s, right, ic('chevron') if chev else '', tag))


def spec(icon, v, l):
    return '<div class="spec">%s<span class="spec__v">%s</span><span class="spec__l">%s</span></div>' % (ic(icon), v, l)


# ============== 1. /request/:id ==============
def request():
    summary = ('<div class="c15 c15--pad" data-q="main"><div class="cap"><span>Nhu cầu hiện tại</span>%s</div>'
               '<div class="band15"><div><span class="price price--m">10M – 20M</span><span class="price__per">VND / tháng</span></div>'
               '<small>%s Đang mở</small></div>'
               '<div class="spec-grid spec-grid--3">%s%s%s</div>'
               '<div class="chips">%s%s%s%s</div>'
               '<div class="meter"><span>%s Còn 2 lượt sửa <span class="dots"><i class="dot used"></i><i class="dot"></i><i class="dot"></i></span></span>'
               '<span>%s Còn 12 ngày</span></div></div>'
               % (chip('1 lượt đã dùng', 'chip--orange'), ic('check'),
                  spec('bed', '1–2 PN', 'Phòng ngủ'), spec('map', '2 khu', 'Khu vực'), spec('calendar', '01/12', 'Dọn vào'),
                  chip('Sơn Trà', 'chip--blue'), chip('Ngũ Hành Sơn', 'chip--blue'), chip('Không thú cưng', '', 'paw'), chip('Loại trừ Hải Châu', 'chip--red'), ic('doc'), ic('clock')))
    kho = ('<a class="c15 linkc" href="kho.html"><span class="stack"><img src="%s" alt=""><img src="%s" alt=""><img src="%s" alt=""></span>'
           '<span class="linkc__b"><div class="linkc__t">6 căn khớp trong Kho</div><div class="linkc__s">Giá từ 12M · chọn căn để xin xem</div></span>%s</a>'
           % (img(4), img(1), img(2), ic('chevron', 'ic')))

    def chips(items):
        return '<div class="chips chips--form">%s</div>' % ''.join(chip(t, 'chip--sel' if on else '', 'check' if on else '') for t, on in items)
    form = ('<div class="c15 c15--pad"><div class="cap"><span>Chỉnh sửa · Ngân sách (₫/tháng)</span></div>'
            '<div class="fld two"><div><div class="fld__l">Tối thiểu</div><div class="inp">10.000.000<small>₫</small></div></div>'
            '<div><div class="fld__l">Tối đa <span class="chg">Đã đổi</span></div><div class="inp is-changed">22.000.000<small>₫</small></div></div></div>'
            '<div class="fld"><div class="fld__l">Phòng ngủ</div>%s</div>'
            '<div class="fld"><div class="fld__l">Khu vực</div>%s</div>'
            '<div class="fld"><div class="fld__l">Loại nhà</div>%s</div>'
            '<div class="fld"><div class="fld__l">Ngày vào ở</div><div class="inp">01/12/2026 %s</div></div>'
            '<div class="fld"><div class="fld__l">Thú cưng</div>%s</div>'
            '<div class="fld"><div class="fld__l">Khu vực không muốn</div>%s</div></div>'
            % (chips([('Studio', 0), ('1', 1), ('2', 1), ('3', 0), ('4+', 0)]),
               chips([('Sơn Trà', 1), ('Ngũ Hành Sơn', 1), ('Hải Châu', 0), ('Cẩm Lệ', 0), ('Thanh Khê', 0)]),
               chips([('Bất kỳ', 1), ('Căn hộ', 0), ('Nhà', 0), ('Phòng', 0), ('Studio', 0)]),
               ic('calendar'),
               chips([('Tôi có thú cưng', 0), ('Không có thú cưng', 1)]),
               chips([('Hải Châu', 1), ('Liên Chiểu', 0)])))
    ok = '<div class="ph15"><h1>Sửa nhu cầu thuê</h1><p>Môi giới đang tìm căn theo nhu cầu này</p></div>' + summary + kho + form
    empty = ('<div class="ph15"><h1>Sửa nhu cầu thuê</h1></div>' +
             stblock('empty', 'lock', 'Đã dùng đủ 3 lượt sửa',
                     'Muốn đổi nội dung khác, hãy đóng nhu cầu này và tạo nhu cầu mới.',
                     '<button class="btn">Mở bot</button>', '<span class="dots"><i class="dot used"></i><i class="dot used"></i><i class="dot used"></i></span>', top=True))
    page('request', 'Yêu cầu của tôi', ok, empty, '<button class="btn btn--block">Lưu thay đổi</button>')


# ============== 2. /me/profile ==============
def profile():
    card = ('<div class="c15 c15--pad" data-q="main"><div class="sumrow"><span class="avatar avatar--l">AK</span>'
            '<div><div class="hc__t">Anna K.</div><div class="hc__s">Nhu cầu và lịch sử thuê</div></div></div>'
            '<div class="chips">%s%s%s</div>'
            '<div class="band15" style="margin-top:12px"><div><span class="price price--m">10M – 20M</span><span class="price__per">VND / tháng</span></div><small>Ngân sách</small></div>'
            '<div class="spec-grid spec-grid--3">%s%s%s%s%s%s</div></div>'
            % (chip('Đang mở', 'chip--open', 'check'), chip('Sơn Trà', 'chip--blue'), chip('Ngũ Hành Sơn', 'chip--blue'),
               spec('bed', '1–2', 'Phòng ngủ'), spec('map', '2 khu', 'Khu vực'), spec('calendar', '01/12', 'Dọn vào'),
               spec('heart', '3', 'Đã giữ'), spec('eye', '5', 'Buổi xem'), spec('globe', 'EN', 'Ngôn ngữ')))
    act = ('<div class="group"><div class="group__t">Hoạt động</div>%s%s%s%s</div>' % (
        grow('doc', 'orange', 'Yêu cầu', '1 đang mở, 2 đã đóng', '', '#'),
        grow('calendar', 'green', 'Lịch xem và phản hồi', '5 buổi xem, 4 phản hồi', '', 'history.html'),
        grow('phone', 'blue', '4 môi giới từng có số của bạn', 'Ai từng có số', '', 'contacts.html'),
        grow('lock', 'red', 'Giữ tới khi bạn xoá', 'Bạn quyết định thời gian lưu', '', '', False)))
    note = '<p class="foot15">Xoá sẽ đóng yêu cầu đang mở và xoá dữ liệu phía người thuê. Hồ sơ môi giới được giữ theo quy định của họ.</p>'
    ok = '<div class="ph15"><h1>Hồ sơ thuê</h1></div>' + card + act + note
    empty = '<div class="ph15"><h1>Hồ sơ thuê</h1></div>' + stblock('empty', 'doc', 'Chưa có hồ sơ thuê', 'Tạo yêu cầu thuê trong bot để bắt đầu.', '<button class="btn">Mở bot</button>')
    page('profile', 'Hồ sơ thuê', ok, empty, '<button class="btn btn--danger btn--block">%s Xoá hồ sơ của tôi</button>' % ic('trash'))


# ============== 3. /me/privacy ==============
def privacy():
    kept = ('<div class="c15 c15--pad" data-q="main"><div class="cap"><span>Căn đã giữ · 3</span><span class="until">%s Lưu tới 15/12/2026</span></div>'
            '<div class="ph3"><div class="t"><img src="%s" alt=""><b>12.5M</b></div><div class="t"><img src="%s" alt=""><b>12.5M</b></div><div class="t"><img src="%s" alt=""><b>24M</b></div></div>'
            '<p class="hc__s" style="margin-top:10px">Nhu cầu của bạn đã kết thúc. Bạn có muốn giữ danh sách căn đã ưng để xem lại?</p>'
            '<div class="two" style="margin-top:12px"><button class="btn mini">Giữ danh sách</button><button class="btn mini btn--sub">Không giữ</button></div></div>'
            % (ic('clock'), img(1), img(8), img(9)))
    rows = ('<div class="group"><div class="group__t">Riêng tư</div>%s%s%s%s</div>' % (
        grow('phone', 'blue', 'Ai có số của bạn', 'Môi giới chỉ thấy khi chốt giờ', chip('4', 'chip--blue'), 'contacts.html'),
        grow('calendar', 'green', 'Lịch sử căn đã xem', 'Kèm ghi chú sau mỗi buổi xem', chip('5', 'chip--green'), 'history.html'),
        grow('doc', 'orange', 'Hồ sơ thuê', 'Nhu cầu và hoạt động thuê', '', 'profile.html'),
        grow('lock', 'red', 'Môi giới không thấy', 'Căn đã bỏ qua, danh sách đã giữ, hay số của bạn trước khi chốt giờ', '', '', False)))
    note = '<p class="foot15">Số của bạn chỉ mở cho môi giới sau khi bạn chốt giờ xem nhà. Số đã mở không thu hồi được.</p>'
    ok = '<div class="ph15"><h1>Riêng tư và đã giữ</h1><p>Những gì riêng tư và căn bạn đã giữ</p></div>' + kept + rows + note
    empty = '<div class="ph15"><h1>Riêng tư và đã giữ</h1></div>' + stblock('empty', 'lock', 'Chưa có gì để hiện', 'Khi bạn có yêu cầu thuê, liên hệ và căn đã giữ sẽ hiện ở đây.', '<button class="btn">Mở bot</button>')
    page('privacy', 'Riêng tư', ok, empty)


# ============== 4. /history/:id ==============
V = {'liked': ('chip--green', 'heart', 'Ưng'), 'disliked': ('chip--red', 'x', 'Không ưng'), 'may_close': ('chip--teal', 'check', 'Có thể chốt'), None: ('', 'clock', 'Chưa phản hồi')}


def hrow(n, date, note, verdict, quiet=False):
    h = H[n]
    cls, icon, label = V[verdict]
    return ('<div class="r15"><span class="r15__img"><img src="%s" alt=""></span><div class="r15__b"><div class="r15__top"><div class="r15__t">%s</div><span class="r15__p">%s</span></div>'
            '<div class="r15__m">%s · %s</div><div class="r15__line">%s<span class="r15__m%s">%s</span></div></div></div>'
            % (img(n), h['t'], h['p'], date, h['d'], chip(label, cls, icon), ' r15__m--q' if quiet else '', note))


def history():
    tiles = ('<div class="tiles" data-q="main"><div class="tile"><span class="tile__ic gi-blue">%s</span><span class="tile__n">5</span><span class="tile__l">Đã xem</span></div>'
             '<div class="tile"><span class="tile__ic gi-green">%s</span><span class="tile__n">2</span><span class="tile__l">Ưng</span></div>'
             '<div class="tile"><span class="tile__ic gi-teal">%s</span><span class="tile__n">1</span><span class="tile__l">Có thể chốt</span></div></div>'
             % (ic('eye'), ic('heart'), ic('check')))
    rows = ('<div class="c15">%s%s%s%s%s</div>' % (
        hrow(1, '14/11/2026', 'Đúng như ảnh · Yên tĩnh', 'liked'),
        hrow(2, '12/11/2026', 'Sáng, thoáng, chủ nhà dễ nói chuyện', 'may_close'),
        hrow(4, '10/11/2026', 'Ồn vào buổi tối', 'disliked'),
        hrow(8, '08/11/2026', 'Đúng như ảnh', 'liked'),
        hrow(3, '05/11/2026', 'Chưa có ghi chú', None, True)))
    ok = '<div class="ph15"><h1>Lịch sử căn đã xem</h1><p>Kèm ghi chú sau mỗi buổi xem · chỉ mình bạn thấy</p></div>' + tiles + rows
    empty = '<div class="ph15"><h1>Lịch sử căn đã xem</h1></div>' + stblock('empty', 'calendar', 'Chưa có buổi xem nào hoàn tất', 'Sau mỗi buổi xem, căn và ghi chú của bạn sẽ được lưu ở đây.', '<button class="btn">Xem lịch của tôi</button>')
    page('history', 'Lịch sử', ok, empty)


# ============== 5. /kept/:id ==============
def kept():
    hero = ('<div class="c15" data-q="main"><div class="hc__ph"><img src="%s" alt=""><span class="hero__shade"></span>'
            '<span class="hero__badge chip chip--green">%s Ưng nhất</span>'
            '<div class="hc__pr"><span class="price price--xl">12.5M</span><span class="price__per">VND / tháng</span></div></div>'
            '<div class="hc__b"><div class="hc__t">Căn hộ 2PN · Ngũ Hành Sơn</div><div class="hc__s">Đường Trương Quang Được</div>'
            '<div class="hc__meta"><span>%s 2 PN</span><span>%s 2 WC</span><span>%s 80 m²</span><span>%s Biển</span></div></div></div>'
            % (img(1), ic('heart'), ic('bed'), ic('bath'), ic('area'), ic('sea')))
    def krow(n, chip_html, gone=False):
        h = H[n]
        return ('<div class="r15%s"><span class="r15__img"><img src="%s" alt=""></span><div class="r15__b"><div class="r15__top"><div class="r15__t">%s</div><span class="r15__p">%s</span></div>'
                '<div class="r15__m">%d PN · %d m² · %s</div><div class="r15__line">%s</div></div></div>' % (' gone' if gone else '', img(n), h['t'], h['p'], h['bed'], h['a'], h['d'], chip_html))
    rows = '<div class="c15">%s%s</div>' % (krow(8, chip('Còn trống', 'chip--open')), krow(9, chip('Đã cho thuê', 'chip--rented'), True))
    ok = ('<div class="ph15"><h1>Căn bạn đã ưng</h1><p>Nhu cầu của bạn đã kết thúc. Bạn có muốn giữ danh sách này để xem lại?</p></div>'
          '<div style="margin:8px 16px 0"><span class="chip chip--blue until">%s Lưu tới 15/12/2026</span></div>' % ic('clock') + hero + rows)
    empty = '<div class="ph15"><h1>Căn bạn đã ưng</h1></div>' + stblock('empty', 'heart', 'Không có căn nào được giữ', 'Khi nhu cầu kết thúc, căn bạn ưng sẽ được giữ ở đây.')
    page('kept', 'Căn đã giữ', ok, empty, '<button class="btn">Giữ danh sách</button><button class="btn btn--sub">Không giữ</button>')


# ============== 6. /contacts/:id ==============
def crow(initials, color, name, status, st_cls, line1, thumbs, extra, when):
    th = ''.join('<img src="%s" alt="">' % img(n) for n in thumbs)
    return ('<div class="r15" style="align-items:flex-start"><span class="avatar avatar--%s">%s</span><div class="r15__b"><div class="r15__t">%s</div>'
            '<div class="r15__m" style="white-space:normal">%s</div><div class="thumbs">%s</div><div class="r15__m">%s</div></div>'
            '<div class="r15__s">%s<span class="meta" style="font:var(--t-mono-sm)">%s</span></div></div>'
            % (color, initials, name, line1, th, extra, chip(status, st_cls), when))


def contacts():
    top = ('<div class="c15 c15--pad" data-q="main"><div class="bigcount"><span class="bigcount__n">4</span>'
           '<div class="bigcount__l">môi giới đã nhận liên hệ<small>Mới nhất trước · số được gỡ khi yêu cầu kết thúc</small></div></div>'
           '<div class="phone15"><span class="avatar">%s</span><div><b>+84 90 123 4567</b><small>Số của bạn · chỉ mình bạn thấy đầy đủ</small></div></div></div>' % ic('phone'))
    rows = ('<div class="c15">%s%s%s%s</div>' % (
        crow('KD', 'blue', 'Kevin Do', 'Đang có số', 'chip--open', '2 căn · xem CN 08/11 lúc 14:00', [1, 8], 'Bạn ưng 1 căn · nhận 17:02, 06/11', '06/11'),
        crow('MT', 'orange', 'Mai Tran', 'Chờ giờ mới', 'chip--attn', 'Chờ chốt giờ mới · vẫn giữ liên hệ', [2], 'Mở lại 1 lần · nhận 09:40, 05/11', '05/11'),
        crow('LP', 'purple', 'Long Pham', 'Lịch đã huỷ', '', 'Môi giới huỷ lịch xem · vẫn có số', [4], 'Nhận 14:15, 03/11', '03/11'),
        crow('HN', 'green', 'Hoa Nguyen', 'Đã xem', 'chip--blue', 'Đã xem Thứ Ba 04/11 · Nhu cầu đã đóng', [3], 'Bạn ưng 1 căn · nhận 11:20, 01/11', '01/11')))
    call = '<div class="callout callout--info">Huỷ lịch hẹn không thu hồi liên hệ đã mở. Danh sách này chỉ để bạn xem, không cần thao tác.</div>'
    link = '<div class="group">%s</div>' % grow('calendar', 'green', 'Xem lịch của tôi', 'Các buổi xem đã chốt', '', 'index.html')
    ok = '<div class="ph15"><h1>Ai có số của bạn</h1><p>Danh sách môi giới từng nhận số của bạn</p></div>' + top + rows + call + link
    empty = '<div class="ph15"><h1>Ai có số của bạn</h1></div>' + stblock('empty', 'lock', 'Chưa ai có số của bạn', 'Môi giới chỉ thấy liên hệ sau khi chốt giờ xem nhà với bạn. Khi có, tên và thời điểm sẽ hiện ở đây.')
    page('contacts', 'Liên hệ', ok, empty)


# ============== 7. /debrief/:id ==============
def hero_card(n, count):
    h = H[n]
    return ('<div class="ph15" style="display:flex;justify-content:space-between;align-items:center;padding-bottom:0">%s<span class="meta">Đã xem CN 08/11, 14:00</span></div>'
            '<div class="c15"><div class="hc__ph" style="aspect-ratio:16/9"><img src="%s" alt=""><span class="hero__shade"></span>%s'
            '<div class="hc__pr"><span class="price price--l">%s</span><span class="price__per">VND / tháng</span></div></div>'
            '<div class="hc__b"><div class="hc__t">%s</div><div class="hc__meta"><span>%s %d PN</span><span>%s %d m²</span><span>%s %s</span></div>'
            '<div class="brk"><span class="avatar">KD</span><span>Môi giới <b>Kevin Do</b></span></div></div></div>'
            % (chip(count, 'chip--blue', 'home'), img(n), '<span class="hero__badge chip chip--open">Còn trống</span>', h['p'], h['t'], ic('bed'), h['bed'], ic('area'), h['a'], ic('map'), h['d']))


def debrief():
    ans = ('<div class="q15" data-q-anchor>Bạn thấy căn này thế nào?</div><div class="ans">'
           '<button class="an an--green">%s Ưng</button><button class="an an--red">%s Không ưng</button>'
           '<button class="an an--teal">%s Có thể chốt</button><button class="an an--orange">%s Không xem được</button></div>'
           '<p class="hint15">Một chạm là đủ. Bước sau có thể thêm chi tiết.</p>' % (ic('heart'), ic('x'), ic('check'), ic('clock')))
    ok = '<div data-q="main">' + hero_card(1, 'Căn 1 trên 2') + ans + '</div>'
    empty = '<div class="ph15"><h1>Phản hồi sau buổi xem</h1></div>' + stblock('empty', 'message', 'Chưa có buổi xem cần phản hồi', 'Sau mỗi buổi xem, mình sẽ hỏi bạn 1 chạm ở đây.', '<button class="btn">Mở bot</button>')
    page('debrief', 'Phản hồi sau buổi xem', ok, empty)

    # buoc 2: tag
    def tags(items):
        return '<div class="chips chips--form">%s</div>' % ''.join(chip(t, 'chip--sel' if on else '', 'check' if on else '') for t, on in items)
    step2 = ('<div data-q="main"><div class="ph15" style="display:flex;justify-content:space-between;align-items:center;padding-bottom:0">%s<span class="meta">Đã xem CN 08/11, 14:00</span></div>'
             '<div class="c15"><div class="r15"><span class="r15__img"><img src="%s" alt=""></span><div class="r15__b"><div class="r15__t">Căn hộ 2PN · Ngũ Hành Sơn</div>'
             '<div class="r15__m">12.5M · Kevin Do</div></div><div class="r15__s">%s</div></div></div>'
             '<div class="c15 c15--pad"><div class="savedline">%s Đã ghi: Ưng</div><p class="hc__s">Thêm vài điểm nếu muốn (bỏ qua cũng được).</p>'
             '<div class="tagt">Điểm cộng</div>%s<div class="tagt">Điểm trừ</div>%s<div class="tagt">Ghi chú (không gửi cho môi giới)</div>'
             '<div class="note15">Ví dụ: ban công hướng đông, cần hỏi thêm phí quản lý…</div></div>'
             '<p class="hint15">Tự đóng sau 2 phút nếu bạn không chạm.</p></div>'
             % (chip('Căn 1 trên 2', 'chip--blue', 'home'), img(1), chip('Ưng', 'chip--green', 'heart'), ic('check', 'ic--l'),
                tags([('Đúng như ảnh', 1), ('Sáng', 0), ('Yên tĩnh', 1), ('Môi giới nhiệt tình', 0)]),
                tags([('Ồn', 0), ('Mùi/ẩm', 0), ('Giá chưa xứng', 0)])))
    page('debrief-tags', 'Phản hồi: chi tiết', step2, '', '<button class="btn btn--block">Căn tiếp ›</button>', states=('ok',))

    # tong ket
    def srow(n, note, verdict):
        return hrow(n, 'CN 08/11', note, verdict)
    done = ('<div data-q="main"><div class="ph15"><h1>Cảm ơn bạn, mình đã ghi lại buổi xem này</h1><p>Tóm tắt các căn bạn đã xem · căn ưng nhất trước</p></div>'
            '<div class="tiles"><div class="tile"><span class="tile__ic gi-blue">%s</span><span class="tile__n">2</span><span class="tile__l">Đã xem</span></div>'
            '<div class="tile"><span class="tile__ic gi-green">%s</span><span class="tile__n">1</span><span class="tile__l">Ưng</span></div>'
            '<div class="tile"><span class="tile__ic gi-teal">%s</span><span class="tile__n">1</span><span class="tile__l">Có thể chốt</span></div></div>'
            '<div class="c15">%s%s</div></div>'
            % (ic('eye'), ic('heart'), ic('check'), srow(2, 'Sáng, thoáng', 'may_close'), srow(1, 'Đúng như ảnh · Yên tĩnh', 'liked')))
    page('debrief-done', 'Phản hồi: tóm tắt', done, '', '<button class="btn btn--block">Xong</button>', states=('ok',))


# ============== 8. /kho/:id ==============
def kitem(n, pos, tick, incomplete=False):
    h = H[n]
    cls, text = pos
    posh = '<span class="pos pos--%s">%s</span>' % (cls, text)
    return ('<div class="r15%s"><span class="r15__img" style="width:84px;height:84px"><img src="%s" alt=""></span><div class="r15__b"><div class="r15__t">%s</div>'
            '<div class="r15__m">%d PN · %d m² · %s</div><div class="kp">%s<small>/tháng</small></div>%s</div><span class="tick%s">%s</span></div>'
            % (' is-sel' if tick else '', img(n), h['t'], h['bed'], h['a'], h['st'], h['p'], posh, ' on' if tick else '', ic('check')))


POS = {
    6: ('below', 'Thấp hơn giá phổ biến của khu 29%'),
    1: ('unknown', 'Chưa đủ dữ liệu giá khu này'),
    2: ('unknown', 'Chưa đủ dữ liệu giá khu này'),
    3: ('unknown', 'Chưa đủ dữ liệu giá khu này'),
    4: ('above', 'Cao hơn giá phổ biến của khu 18%'),
    8: ('unknown', 'Chưa đủ dữ liệu giá khu này'),
}


def kho_head():
    return ('<div class="ph15"><h1>Căn khớp yêu cầu của bạn</h1><p>Tích căn muốn xem. Môi giới có căn đó sẽ nhận yêu cầu.</p></div>'
            '<div class="reqchip">%s<span>Sơn Trà, Ngũ Hành Sơn · 1–2 PN · 10–20M</span><a href="request.html">Sửa</a></div>' % ic('doc'))


def kho():
    sel = {6: 1, 1: 1}
    rows = ''.join(kitem(n, POS[n], sel.get(n, 0)) for n in (6, 1, 2, 3, 4))
    inc = kitem(8, POS[8], 0)
    toggle = '<div class="sorth"><span>6 căn · giá thấp trước</span><span class="vt"><span class="on">%s</span><span>%s</span></span></div>' % (ic('compare'), ic('home'))
    ok = ('<div data-q="main">' + kho_head() + toggle + '<div class="c15">' + rows + '</div></div>' +
          '<div class="divh">Tin chưa đầy đủ thông tin</div><div class="c15">' + inc + '</div>')
    empty = '<div class="ph15"><h1>Căn khớp yêu cầu của bạn</h1></div>' + stblock('empty', 'home', 'Chưa có căn nào khớp', 'Kho TrueNest chưa có căn hợp ngân sách, khu vực và số phòng ngủ của bạn. Nới ngân sách hoặc thêm khu vực sẽ có thêm lựa chọn.', '<button class="btn">Sửa yêu cầu</button>')
    page('kho', 'Kho', ok, empty, '<button class="btn btn--block">Xin xem 2 căn</button>')

    def cell(n, tick):
        h = H[n]
        return ('<div class="kc%s"><div class="kc__ph"><img src="%s" alt=""></div><span class="tick%s">%s</span><div class="kc__b"><div class="kp">%s<small>/tháng</small></div>'
                '<span class="pos pos--%s">%s</span><div class="kc__m">%d PN · %d m² · %s</div></div></div>'
                % (' is-sel' if tick else '', img(n), ' on' if tick else '', ic('check'), h['p'], POS[n][0], POS[n][1].replace('Thấp hơn giá phổ biến của khu ', '-').replace('Cao hơn giá phổ biến của khu ', '+').replace('Chưa đủ dữ liệu giá khu này', 'Chưa đủ dữ liệu'), h['bed'], h['a'], h['d']))
    grid = ('<div data-q="main">' + kho_head() + '<div class="sorth"><span>6 căn · giá thấp trước</span><span class="vt"><span>%s</span><span class="on">%s</span></span></div>' % (ic('compare'), ic('home')) +
            '<div class="kg">' + ''.join(cell(n, sel.get(n, 0)) for n in (6, 1, 2, 3)) + '</div></div>')
    page('kho-grid', 'Kho dạng lưới', grid, '', '<button class="btn btn--block">Xin xem 2 căn</button>', states=('ok',))


if __name__ == '__main__':
    request(); profile(); privacy(); history(); kept(); contacts(); debrief(); kho()
    print('built')
