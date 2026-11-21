"""Sinh mẫu admin dashboard TrueNest 21/11/2026 (HTML tĩnh, dữ liệu giả). Không có mã màu trong đầu ra."""
import os
from icons import P

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "../mock-renter-2026-11-08/_base/img/"
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    '<symbol id="i-%s" viewBox="0 0 24 24"><path d="%s"/></symbol>' % (k, v) for k, v in P.items()) + '</defs></svg>'


def ic(n, cls=""):
    return '<svg class="ic%s" aria-hidden="true"><use href="#i-%s"/></svg>' % ((" " + cls) if cls else "", n)


CHEV = ic("chev", "chev")


def page(title, body, bar=None):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n<link rel="stylesheet" href="adm.css">\n<link rel="stylesheet" href="adm2.css">\n<link rel="stylesheet" href="adm3.css">\n</head>\n<body%s>\n%s\n%s%s\n</body>\n</html>\n'
            % (title, ' class="has-bar"' if bar else "", SPRITE, body,
               ('\n<div class="bar">%s</div>' % bar) if bar else ""))


def hdr(t): return '<header class="hdr">%s</header>' % t
def sec(l, r=""): return '<div class="sec"><span>%s</span>%s</div>' % (l, r)
def grp(*rows): return '<div class="grp">%s</div>' % "".join(rows)


def row(icon, title, sub="", val="", vcls="", tag="a", extra=""):
    return ('<%s class="r"%s>%s<span class="r__t"><b>%s</b>%s</span>%s%s</%s>'
            % (tag, extra, ic(icon) if icon else "", title, ('<small>%s</small>' % sub) if sub else "",
               ('<span class="r__v%s">%s</span>' % ((" " + vcls) if vcls else "", val)) if val else "", CHEV, tag))


def bd(n, q=False): return '<span class="badge-n%s">%s</span>' % (" badge-n--q" if q else "", n)


# ---------------------------------------------------------------- 1. Trang Quản trị
def hub():
    body = hdr("Quản trị") + sec("Việc cần làm") + grp(
        row("layers", "Chấm cặp kho", "4 nhóm chờ · cũ nhất 2 ngày", bd(4)),
        row("stock", "Tình hình kho", "412 tin · 38 nhóm đã gộp"),
        row("clock", "Tin cũ đang hỏi lại", "102 đang hỏi · 2 căn báo trái nhau", bd(2))) + \
        '<p class="sub-line">Còn 1 nhóm nữa là bot nhắn bạn (đủ 5 nhóm, hoặc có ca chờ quá 3 ngày).</p>' + \
        sec("Tuổi tin trên kho", '<a>Xem tin cũ</a>') + age_block() + \
        '<div class="kpis kpis--3">' + kp3("", "Chờ môi giới xác nhận", "102") + kp3("kpi--hot", "Sẽ ẩn trong 3 ngày", "19") + kp3("", "Ẩn vì báo Đã thuê", "7") + '</div>' + \
        sec("Cấu hình") + grp(
            row("users", "Môi giới", "Gửi nhóm, tin đăng, nhắc việc", "2 đã đổi"),
            row("user", "Khách thuê", "Giờ yên lặng, hạn yêu cầu, ưu tiên môi giới"),
            row("chart", "Tiền và gói", "Phí, giá Premium, dùng thử, gói test", "1 đã đổi"),
            row("gear", "Hệ thống", "Dịch AI, AI đọc bài, hạn mức AI")) + \
        sec("Nhật ký và đánh giá") + grp(
            row("clock", "Nhật ký thay đổi", "Ai đổi gì, khi nào"),
            row("users", "Đánh giá môi giới", "Khách chấm sau buổi xem, chỉ nội bộ"))
    return page("Quản trị", body)


# ---------------------------------------------------------------- 2. Danh sách nhóm
GROUPS = [  # ảnh A, ảnh B, tiêu đề, dòng 2, dòng 3, ngày, mới
    ("l1-1.jpg", "l1-2.jpg", "Nhóm 1 · 2 tin", "12tr ↔ 12,5tr · Hải Châu / Hải Châu", "Chung 1 ảnh; lệch diện tích", "2 ngày", True),
    ("l3-1.jpg", "l3-2.jpg", "Nhóm 2 · 3 tin", "9tr ↔ 9tr ↔ 8,5tr · Sơn Trà", "Chung 1 ảnh; lệch số phòng ngủ", "1 ngày", True),
    ("l4-1.jpg", "l4-2.jpg", "Nhóm 3 · 2 tin", "18tr ↔ 17tr · Sơn Trà / Hải Châu", "Chung 1 ảnh; lệch quận", "1 ngày", False),
    ("l7-1.jpg", "l7-2.jpg", "Nhóm 4 · 2 tin", "7tr ↔ 7tr · Thanh Khê", "Ảnh gần giống (điểm 0,91)", "5 giờ", False),
]


NP = {"Nhóm 1": "10", "Nhóm 2": "9", "Nhóm 3": "7", "Nhóm 4": "6"}


def crow(g):
    a, b, t, l2, l3, d, new = g
    right3 = '<span class="badge-n">mới</span>' if new else '<span></span>'
    return ('<a class="cr" style="--sep:90px"><span class="thg"><img class="th" src="%s%s" alt=""><img class="th" src="%s%s" alt=""><span class="cntb">%s ảnh</span></span>'
            '<span class="cr__b"><span class="ln ln1"><span>%s</span><span class="late">chờ %s</span></span><span class="ln ln2"><span>%s</span></span>'
            '<span class="ln ln3"><span>%s</span>%s</span></span>%s</a>') % (IMG, a, IMG, b, NP.get(t[:6], "8"), t, d, l2, l3, right3, CHEV)


def lst():
    body = (hdr("Chấm cặp kho") +
            '<div class="cnt"><span>4 nhóm · 6 cặp chờ chấm</span><span>đã chấm 17</span></div>' +
            grp(*[crow(g) for g in GROUPS]) +
            '<p class="sub-line">Chạm ảnh bên trái để xem ảnh cả nhóm; chạm phần còn lại để chấm từng cặp. Máy chỉ gộp khi chắc chắn; các cặp này máy không chắc nên nhờ bạn xem.</p>')
    return page("Chấm cặp kho: danh sách", body)


# ---------------------------------------------------------------- 3. Một cặp + xem ảnh nhóm
TIN_A = ["l1-1.jpg", "l1-2.jpg", "l2-1.jpg", "l2-2.jpg", "l3-1.jpg", "l3-2.jpg"]
TIN_B = ["l1-1.jpg", "l4-1.jpg", "l4-2.jpg", "l7-1.jpg"]
G2 = {"A": ["l3-1.jpg", "l3-2.jpg", "l7-2.jpg"], "B": ["l3-1.jpg", "l8-1.jpg", "l8-2.jpg", "l9-1.jpg"], "C": ["l3-1.jpg", "l9-2.jpg"]}
INFO = {"A": ("12tr", "2PN · 65 m²", "Hải Châu", "Anh Hùng"), "B": ("12,5tr", "2PN · 72 m²", "Hải Châu", "Chị Mai")}


def strip(photos, shared):
    cells = "".join('<div class="ph"><img src="%s%s" alt="">%s<span class="tag tag--n">%d/%d</span></div>' % (
        IMG, p, '<span class="tag">Ảnh chung</span>' if p in shared else "", i + 1, len(photos)) for i, p in enumerate(photos))
    return '<div class="strip">%s</div>' % cells


def side(label, photos, shared, price, spec, dist, street, broker):
    return ('<div class="side">%s<div class="side__b"><div class="side__ab">%s</div><div class="side__pr">%s<small>/tháng</small></div>'
            '<div class="side__l">%s · %s</div><div class="side__l mut">%s · %s</div></div></div>'
            ) % (strip(photos, shared), label, price, spec, dist, street, broker)


BAR = '<button class="btn btn--g">Bỏ qua</button><button class="btn btn--t">Khác căn</button><button class="btn btn--p">Cùng căn</button>'


def gtile(p, shared, n, tot):
    return '<div class="gt"><img src="%s%s" alt="">%s</div>' % (IMG, p, '<span class="tag tag--s">Chung</span>' if p in shared else "")


def grow(letter, photos, shared, info):
    price, spec, dist, broker = info
    return ('<div class="grow"><div class="grow__h"><b>Tin %s</b><span>%s · %s · %s</span><small>%d ảnh</small></div><div class="gg">%s</div></div>'
            % (letter, price, spec, dist, len(photos), "".join(gtile(p, shared, i, len(photos)) for i, p in enumerate(photos))))


def gallery():
    shared = {"l1-1.jpg"}
    body = (hdr("Ảnh cả nhóm") + '<div class="step"><span>Nhóm 1 · 2 tin · 10 ảnh</span><span>Chạm ảnh để xem lớn</span></div>' +
            grow("A", TIN_A, shared, INFO["A"]) + grow("B", TIN_B, shared, INFO["B"]) +
            '<div class="lk"><a>' + ic("layers") + 'So cạnh nhau A ↔ B</a></div>')
    return page("Ảnh cả nhóm (2 tin)", body, BAR)


def gallery3():
    shared = {"l3-1.jpg"}
    infos = {"A": ("9tr", "2PN · 60 m²", "Sơn Trà", ""), "B": ("9tr", "2PN · 60 m²", "Sơn Trà", ""), "C": ("8,5tr", "1PN · 60 m²", "Sơn Trà", "")}
    rows = "".join(grow(k, v, shared, infos[k]) for k, v in G2.items())
    body = (hdr("Ảnh cả nhóm") + '<div class="step"><span>Nhóm 2 · 3 tin · 9 ảnh</span><span>Chạm ảnh để xem lớn</span></div>' + rows +
            '<div class="lk"><a>' + ic("layers") + 'So cạnh nhau</a></div>')
    return page("Ảnh cả nhóm (3 tin)", body, BAR)


def compare():
    a, b = TIN_A, TIN_B
    shared = {"l1-1.jpg"}
    rows = ""
    for i in range(4):
        ca = '<div class="ph2"><img src="%s%s" alt="">%s</div>' % (IMG, a[i], '<span class="tag">Ảnh chung</span>' if a[i] in shared else "")
        cb = '<div class="ph2"><img src="%s%s" alt="">%s</div>' % (IMG, b[i], '<span class="tag">Ảnh chung</span>' if b[i] in shared else "")
        rows += '<div class="cmp2">%s%s</div>' % (ca, cb)
    heads = ('<div class="cmp2 cmp2--h"><div><b>Tin A</b><span>12tr · 2PN · 65 m²</span></div><div><b>Tin B</b><span>12,5tr · 2PN · 72 m²</span></div></div>')
    body = (hdr("So ảnh A ↔ B") + '<div class="chips" style="margin:0 0 8px"><button class="chip" aria-pressed="true">A ↔ B</button></div>' + heads +
            '<div class="cmp2-list">' + rows + '</div>')
    return page("So ảnh cạnh nhau", body, BAR)


def viewer():
    p = TIN_A[1]
    th = "".join('<img src="%s%s" alt=""%s>' % (IMG, x, ' class="on"' if i == 1 else "") for i, x in enumerate(TIN_A))
    body = (hdr("Tin A · ảnh 2/6") +
            '<div class="seg" style="grid-template-columns:1fr 1fr;margin-bottom:8px"><button aria-selected="true">Tin A · 6 ảnh</button><button aria-selected="false">Tin B · 4 ảnh</button></div>'
            '<div class="big"><img src="%s%s" alt=""><span class="arr arr--l">%s</span><span class="arr arr--r">%s</span></div>' % (IMG, p, ic("chev"), ic("chev")) +
            '<div class="dots">%s</div>' % "".join('<i%s></i>' % (' class="on"' if i == 1 else "") for i in range(6)) +
            '<div class="thumbs">%s</div>' % th +
            '<div class="vi"><b>12tr/tháng</b><span>2PN · 65 m² · Hải Châu · Bạch Đằng</span></div>')
    return page("Xem ảnh lớn", body, BAR)


def labeled():
    def r(a, b, t, l2, lab, when, cls):
        return ('<a class="cr" style="--sep:90px"><span class="thg"><img class="th" src="%s%s" alt=""><img class="th" src="%s%s" alt=""></span>'
                '<span class="cr__b"><span class="ln ln1"><span>%s</span><span class="%s">%s</span></span><span class="ln ln2"><span>%s</span></span>'
                '<span class="ln ln3"><span>%s</span><span>Đổi nhãn</span></span></span>%s</a>') % (IMG, a, IMG, b, t, cls, lab, l2, when, CHEV)
    rows = [r("l1-1.jpg", "l4-1.jpg", "Nhóm 5 · 2 tin", "12tr ↔ 12tr · Sơn Trà", "Cùng căn", "hôm qua", "st"),
            r("l2-1.jpg", "l2-2.jpg", "Nhóm 6 · 2 tin", "15tr ↔ 15tr · Hải Châu", "Khác căn", "hôm qua", "lack"),
            r("l3-1.jpg", "l8-1.jpg", "Nhóm 7 · 3 tin", "9tr ↔ 9tr · Sơn Trà", "Cùng căn", "2 ngày trước", "st"),
            r("l7-1.jpg", "l9-1.jpg", "Nhóm 8 · 2 tin", "7tr ↔ 7,2tr · Thanh Khê", "Cùng căn", "3 ngày trước", "st")]
    body = (hdr("Đã chấm gần đây") +
            '<div class="seg" style="margin-bottom:8px"><button aria-selected="true">Tất cả 17</button><button aria-selected="false">Cùng căn 11</button><button aria-selected="false">Khác căn 6</button></div>' +
            grp(*rows) + '<p class="sub-line">Chạm một dòng để xem lại ảnh cả nhóm và đổi nhãn. Nhãn cũ được giữ làm lịch sử.</p>')
    return page("Đã chấm gần đây", body)


# ---------------------------------------------------------------- 4. Trạng thái
def skeleton_list():
    r = ('<div class="cr" style="--sep:90px"><span class="sk" style="width:64px;height:64px;border-radius:10px"></span>'
         '<span class="cr__b"><span class="sk sk-line" style="width:55%"></span><span class="sk sk-line" style="width:90%"></span><span class="sk sk-line" style="width:40%"></span></span></div>')
    return page("Chấm cặp kho: đang tải (danh sách)", hdr("Chấm cặp kho") + '<div class="cnt"><span class="sk" style="width:130px;height:14px"></span></div>' + grp(r * 4))


def skeleton_pair():
    col = ('<div class="side"><div class="sk" style="aspect-ratio:4/3;border-radius:0"></div><div class="side__b">'
           '<span class="sk sk-line" style="width:50%;display:block"></span><span class="sk sk-line" style="width:80%;display:block"></span><span class="sk sk-line" style="width:65%;display:block"></span></div></div>')
    why = '<div class="why"><span class="sk sk-line" style="width:35%;display:block"></span>' + '<span class="sk sk-line" style="width:100%;display:block"></span>' * 3 + '</div>'
    return page("Chấm cặp kho: đang tải (một cặp)", hdr("Chấm cặp kho") + '<div class="step"><span class="sk" style="width:110px;height:14px"></span></div><div class="duo">' + col * 2 + '</div>' + why)


def state(title, icon, head, sub, btn="", bad=False):
    b = ('<button class="btn btn--p">%s</button>' % btn) if btn else ""
    return page(title, hdr("Chấm cặp kho") + '<div class="state%s">%s<b>%s</b><p>%s</p>%s</div>' % (" state--bad" if bad else "", ic(icon, "ic--big"), head, sub, b))


# ---------------------------------------------------------------- 5. Tình hình kho
def stock():
    days = [9, 12, 7, 15, 11, 6, 8, 14, 18, 10, 13, 9, 16, 12]
    hl = {8}
    mx = max(days)
    bars = "".join('<i%s style="height:%d%%"></i>' % (' class="hl"' if i in hl else "", round(v * 100 / mx)) for i, v in enumerate(days))

    def kp(cls, l, n, s): return '<div class="kpi %s"><small>%s</small><b>%s</b><i>%s</i></div>' % (cls, l, n, s)
    body = (hdr("Tình hình kho") + sec("Số liệu kho") +
            '<div class="kpis">' +
            kp("", "Tin trong kho", "412", "đang hiện công khai") +
            kp("", "Căn sau gộp", "355", "412 − 95 + 38") +
            kp("", "Nhóm đã gộp", "38", "gồm 95 tin") +
            kp("kpi--go", "Tỉ lệ gộp", "23%", "tin trong nhóm gộp ÷ tổng tin") +
            kp("kpi--hot", "Cặp chờ chấm", "6", "4 nhóm · cũ nhất 2 ngày") +
            kp("", "Đã chấm", "17", "11 cùng căn · 6 khác căn") + '</div>' +
            sec("Tin vào kho 14 ngày qua") +
            '<div class="chart"><div class="leg"><span><i></i>Tin mới</span><span><i class="o"></i>Ngày nhiều nhất</span></div><div class="bars">%s</div>' % bars +
            '<div class="axis"><span>07/11</span><span>14/11</span><span>20/11</span></div></div>' +
            sec("Tuổi tin trên kho", '<a>Xem tin cũ 102</a>') + age_block() + grp(
                row("clock", "Đang chờ môi giới xác nhận", "71 tin 15–30 ngày + 31 tin trên 30 ngày", "102"),
                row("alert", "Sẽ ẩn trong 3 ngày nếu không đáp", "Đã nhắc 1 lần, chưa ai trả lời", "19", "attn"),
                row("check", "Đã ẩn vì có môi giới báo Đã thuê", "7 căn trong 30 ngày qua", "7"),
                row("alert", "Môi giới báo trái nhau", "Căn đã ẩn, chờ bạn xem", "2", "attn")) + \
            sec("Sức khoẻ") + grp(
                row("clock", "Lần quét cuối", '<span class="ok-dot"></span>14 phút trước · mỗi giờ'),
                row("send", "Bot báo tình hình", '<span class="warn-dot"></span>Chưa có token bot "TrueNest Web"')) +
            sec("Đã chấm gần đây", '<a>Xem tất cả 17</a>') + grp(
                row("check", "12tr ↔ 12tr · Sơn Trà", "Cùng căn · hôm qua"),
                row("x", "15tr ↔ 15tr · Hải Châu", "Khác căn · hôm qua")))
    return page("Tình hình kho", body)


# ---------------------------------------------------------------- Lượt 21/11: bảng so sánh từng trường, thẻ kho sau gộp, tuổi tin
E = None
# (nhãn, tin A, tin B, cờ): cờ "lock" = không bao giờ lấy chéo (vẫn tô nếu lệch); "contact" = liên hệ, luôn hiện, không tính lệch;
# "info" = chỉ để biết; "map" = ô bản đồ
FIELDS = [
    ("Giá & phí", [
        ("Giá thuê", "12tr", "12,5tr", "lock"),
        ("Cọc", "1 tháng", "1 tháng", ""),
        ("Thuê tối thiểu", "6 tháng", "12 tháng", ""),
        ("Phí quản lý", "Miễn phí", E, ""),
        ("Điện", "3,5k/kWh", "3,5k/kWh", ""),
        ("Nước", "100k/người", "100k/người", "")]),
    ("Căn", [
        ("Loại nhà", "Căn hộ", "Căn hộ", ""),
        ("Phòng ngủ", "2", "2", ""),
        ("WC", "2", "2", ""),
        ("Diện tích", "65 m²", "72 m²", ""),
        ("Tầng", "12", "12", ""),
        ("Số căn", E, "12A05", ""),
        ("Toà nhà", "Monarchy B", "Monarchy", ""),
        ("Ban công", "Đông Nam", E, ""),
        ("View", "Sông Hàn", "Sông Hàn", ""),
        ("Nội thất", "Đầy đủ", "Cơ bản", "")]),
    ("Vị trí", [
        ("Quận", "Hải Châu", "Hải Châu", ""),
        ("Phường", E, "Thạch Thang", ""),
        ("Đường", "Bạch Đằng", "Bạch Đằng", ""),
        ("Hẻm", E, E, ""),
        ("Bản đồ", "Ghim cách tin B 40 m", "Ghim cách tin A 40 m", "map")]),
    ("Điều kiện", [
        ("Ngày trống", "01/12", "15/12", "lock"),
        ("Thú cưng", "Cho nuôi", "Cho nuôi", ""),
        ("Người nước ngoài", "Được", "Được", ""),
        ("Xe điện", E, "Có chỗ sạc", ""),
        ("Hợp đồng", "Dài hạn", "Dài hạn", "")]),
    ("Nội dung", [
        ("Điểm nổi bật", "Sát biển · Mới 2024", "Sát biển · Có bếp", ""),
        ("Tiện ích", "Hồ bơi, gym", "Hồ bơi, gym, bảo vệ", ""),
        ("Mô tả", "Căn góc thoáng, 2 mặt view, gần cầu Rồng, đi bộ ra biển 5 phút, chủ nhà dễ tính.", "Căn góc view sông, mới sơn lại, nội thất cơ bản, gần chợ Hàn.", "desc"),
        ("Số ảnh", "6 ảnh", "4 ảnh · 1 chung", "info")]),
    ("Liên hệ", [
        ("SĐT", "0905 ••• 421", "0935 ••• 088", "contact"),
        ("Username", "@hung_dn", "@maihome", "contact")]),
]
AGE_DAYS = {"A": 19, "B": 4}


def fkind(a, b, flag):
    if flag == "contact": return "l"
    if flag in ("map", "info"): return "s"
    if a is None and b is None: return "s"
    if a is None or b is None: return "g"
    return "s" if a == b else "d"


def counts():
    nd = ng = n = 0
    for _, rows in FIELDS:
        for r in rows:
            n += 1
            k = fkind(r[1], r[2], r[3])
            nd += k == "d"
            ng += k == "g"
    return nd, ng, n


def fcell(v, other, flag, side):
    if flag == "map":
        return ('<span class="fv"><img class="mp mp-l" src="%smap-light.png" alt=""><img class="mp mp-d" src="%smap-dark.png" alt=""><small>%s</small></span>' % (IMG, IMG, v))
    if v is None:
        return '<span class="fv fv--e">—%s</span>' % ('' if other is None else '<small>sẽ bổ sung từ tin %s</small>' % ("B" if side == "A" else "A"))
    return '<span class="fv%s">%s</span>' % (" fv--c" if flag == "desc" else "", v)


def cmp_table(checked=False):
    out = ""
    for g, rows in FIELDS:
        ks = [fkind(r[1], r[2], r[3]) for r in rows]
        d, gp = ks.count("d"), ks.count("g")
        parts = (["%d lệch" % d] if d else []) + (["%d thiếu" % gp] if gp else [])
        has = any(k in "dgl" for k in ks)
        out += '<div class="tg%s"><span>%s</span><small%s>%s</small></div>' % ("" if has else " tg--s", g, ' class="d"' if d else "", " · ".join(parts) if parts else ("không lấy chéo" if "l" in ks else "khớp hết"))
        for r, k in zip(rows, ks):
            lab, a, b, fl = r
            lk = ic("lock") if fl in ("lock", "contact") else ""
            out += '<div class="fr fr--%s"><span class="fl">%s%s</span>%s%s</div>' % (k, lab, lk, fcell(a, b, fl, "A"), fcell(b, a, fl, "B"))
    nd, ng, n = counts()
    top = ('<div class="tblw__top"><h3>So sánh từng trường</h3><label class="sw"><input type="checkbox" id="dif"%s><i></i>Chỉ hiện dòng lệch</label></div>'
           '<p class="lgd"><span><i></i>Lệch (%d)</span><span><i class="g"></i>Một bên trống (%d)</span><span>%s Không lấy chéo</span></p>' % (" checked" if checked else "", nd, ng, ic("lock")))
    head = ('<div class="tbh"><span></span><div><b>Tin A</b><small>Anh Hùng · đăng 02/11</small><small class="late">%d ngày chưa xác nhận</small></div>'
            '<div><b>Tin B</b><small>Chị Mai · đăng 17/11</small><small class="late">%d ngày chưa xác nhận</small></div></div>' % (AGE_DAYS["A"], AGE_DAYS["B"]))
    return '<section class="tblw">%s<div class="tbl">%s%s</div></section>' % (top, head, out)


def pair(checked=False, title="Chấm cặp kho: một cặp"):
    shared = {"l1-1.jpg"}
    duo = ('<div class="duo duo--ph">' +
           side("Tin A · 6 ảnh", TIN_A, shared, "12tr", "2PN · 65 m²", "Hải Châu", "Bạch Đằng", "Anh Hùng") +
           side("Tin B · 4 ảnh", TIN_B, shared, "12,5tr", "2PN · 72 m²", "Hải Châu", "Bạch Đằng", "Chị Mai") + '</div>')
    why = ('<div class="why why--c"><div class="cmp"><span>Máy nghi vì</span><span class="num diff">65 m²</span><span class="num diff">72 m²</span></div>'
           '<p>Chung 1 ảnh; lệch diện tích (giá, quận, số phòng ngủ giống nhau).</p></div>')
    kho = ('<div class="kho">' + ic("stock") + '<span class="kho__t"><b>Tin hiện trên kho: Tin A</b><small>còn trống, giá thấp nhất (12tr)</small></span>'
           '<button class="mini">Hiện tin B</button></div>')
    links = ('<div class="lk"><a>' + ic("layers") + 'Xem ảnh cả nhóm (10 ảnh)</a></div>')
    body = (hdr("Chấm cặp kho") + '<div class="step"><span>Cặp 1/2 · nhóm 1</span><span>Vuốt ngang để xem ảnh</span></div>' +
            duo + why + kho + links + cmp_table(checked))
    return page(title, body, BAR)

MERGED = ["l1-1.jpg", "l1-2.jpg", "l2-1.jpg", "l2-2.jpg", "l3-1.jpg", "l3-2.jpg", "l4-1.jpg", "l4-2.jpg", "l7-1.jpg"]
FROM_B = {"l4-1.jpg", "l4-2.jpg", "l7-1.jpg"}


def pv(label, val, src, lock=False, n=False):
    return ('<div class="pv"><span>%s%s</span><span class="pv__v"><span>%s</span><span class="src%s">%s</span></span></div>'
            % (label, ic("lock") if lock else "", val, " src--n" if n else "", src))


def merge():
    tiles = "".join('<div class="gt"><img src="%s%s" alt=""><span class="tag tag--s">%s</span></div>' % (
        IMG, p, "Chung" if p == "l1-1.jpg" else ("B" if p in FROM_B else "A")) for p in MERGED)
    nd, ng, n = counts()
    rest = n - 5 - 4
    body = (hdr("Thẻ kho sau gộp") + '<div class="step"><span>Nhóm 1 · vừa chấm Cùng căn</span><span>Xem trước</span></div>' +
            '<div class="okb">' + ic("check") + '<span><b>Đã ghi Cùng căn.</b> Kho sẽ hiện 1 thẻ thay cho 2 tin. Tin gốc của hai môi giới không bị sửa.</span></div>' +
            '<div class="mph"><b>9 ảnh, bỏ 1 ảnh trùng</b><small>A 6 + B 4</small></div>' +
            '<div class="grow"><div class="gg gg--3">%s</div></div>' % tiles +
            '<div class="grp"><div class="cardh"><div class="dp"><span class="num">12tr</span><small>/tháng</small><span class="pill">Còn trống</span></div>'
            '<div class="dt">2PN · 2WC · 65 m² · Căn hộ</div><div class="dt">Monarchy B · Bạch Đằng · Hải Châu</div></div></div>' +
            sec("Bổ sung từ tin B", "5 trường") + '<div class="grp">' +
            pv("Số căn", "12A05", "bổ sung từ tin B") + pv("Phường", "Thạch Thang", "bổ sung từ tin B") + pv("Xe điện", "Có chỗ sạc", "bổ sung từ tin B") +
            pv("Điểm nổi bật", "Sát biển · Mới 2024 · Có bếp", "thêm từ tin B") + pv("Tiện ích", "Hồ bơi, gym, bảo vệ", "thêm từ tin B") + '</div>' +
            sec("Chỉ lấy từ tin hiện (Tin A)", "không bao giờ lấy chéo") + '<div class="grp">' +
            pv("Giá thuê", "12tr", "Tin A", True, True) + pv("Ngày trống", "01/12", "Tin A", True, True) +
            pv("SĐT", "0905 ••• 421", "Tin A", True, True) + pv("Liên hệ", "Anh Hùng · @hung_dn", "Tin A", True, True) + '</div>' +
            '<p class="sub-line">Giá, SĐT, liên hệ môi giới và ngày trống chỉ lấy từ tin hiện trên kho, không bao giờ lấy từ tin kia. %d trường còn lại đã khớp hoặc lấy từ Tin A. Đổi sang Tin B bằng nút Hiện tin B ở màn chấm.</p>' % rest)
    return page("Thẻ kho sau gộp", body, '<button class="btn btn--t">Hoàn tác</button><button class="btn btn--p">Cặp tiếp theo</button>')


# ---- Tuổi tin trên kho
AGE = [("≤ 7 ngày", 214, "acc-blue"), ("8–14 ngày", 96, "acc-blue"), ("15–30 ngày", 71, "acc-orange"), ("> 30 ngày", 31, "acc-red")]  # tổng 412


def age_block():
    mx = max(v for _, v, _ in AGE)
    cols = "".join('<div class="age__c"><b>%d</b><i style="height:%d%%;background:var(--%s)"></i></div>' % (v, round(v * 70 / mx), c) for _, v, c in AGE)
    lab = "".join("<span>%s</span>" % l for l, _, _ in AGE)
    return ('<div class="age"><div class="age__bars">%s<span class="age__th"></span></div><div class="age__l">%s</div>'
            '<p class="age__n"><i></i>Ngưỡng cũ 14 ngày: tin quá ngưỡng thì bot hỏi lại môi giới</p></div>' % (cols, lab))


def kp3(cls, l, n): return '<div class="kpi %s"><small>%s</small><b>%s</b></div>' % (cls, l, n)


# ---- Tin cũ đang hỏi lại
OLD_BAD = [  # ảnh, tiêu đề, dòng 2, trạng thái, ngày, dòng 3
    ("l3-1.jpg", "2PN · 60 m² · Sơn Trà", "9tr · Sơn Trà", "Đã ẩn", "23 ngày", "Hỏi 2 môi giới · báo trái nhau"),
    ("l8-1.jpg", "1PN · 35 m² · An Thượng", "7tr · Ngũ Hành Sơn", "Đã ẩn", "31 ngày", "Hỏi 3 môi giới · báo trái nhau"),
]
OLD = [
    ("l1-1.jpg", "2PN · 65 m² · Bạch Đằng", "12tr · Hải Châu", "Ẩn sau 2 ngày", "19 ngày", "Hỏi 1 môi giới · chưa ai đáp", "late"),
    ("l2-1.jpg", "1PN · 40 m² · Mỹ Khê", "8tr · Sơn Trà", "Ẩn sau 3 ngày", "21 ngày", "Hỏi 2 môi giới · chưa ai đáp", "late"),
    ("l4-1.jpg", "2PN · 72 m² · Võ Nguyên Giáp", "18tr · Sơn Trà", "Chờ đáp", "16 ngày", "Hỏi 3 môi giới · 1 đã xác nhận", ""),
    ("l7-1.jpg", "Studio · 30 m² · Thanh Khê", "6tr · Thanh Khê", "Mới hỏi", "15 ngày", "Hỏi 1 môi giới · gửi hôm nay", ""),
    ("l9-1.jpg", "3PN · 90 m² · Hoà Xuân", "14tr · Cẩm Lệ", "Chờ đáp", "34 ngày", "Hỏi 2 môi giới · 1 đã xác nhận", ""),
]


def orow(a, t, l2, st, d, l3, cls):
    return ('<a class="cr" style="--sep:90px"><img class="th" src="%s%s" alt=""><span class="cr__b"><span class="ln ln1"><span>%s</span><span class="%s">%s</span></span>'
            '<span class="ln ln2"><span>%s</span><span class="%s">%s</span></span><span class="ln ln3"><span>%s</span></span></span>%s</a>'
            % (IMG, a, t, "late" if cls else "", d, l2, cls or "", st, l3, CHEV))


def old():
    bad = "".join(orow(a, t, l2, st, d, l3, "bad") for a, t, l2, st, d, l3 in OLD_BAD)
    wait = "".join(orow(*r) for r in OLD)
    body = (hdr("Tin cũ đang hỏi lại") + '<div class="cnt"><span>102 tin đang hỏi · ngưỡng cũ 14 ngày</span><span>sắp ẩn 19</span></div>' +
            sec("Cần bạn xem", "2 căn báo trái nhau") + grp(bad) + '<p class="sub-line">Một môi giới báo Đã thuê, môi giới khác báo Còn trống: căn đã ẩn khỏi kho, chạm để xem từng người trả lời gì.</p>' +
            sec("Đang hỏi lại", '<a>Xem tất cả 102</a>') + grp(wait) +
            sec("Cách hoạt động") + '<ul class="rules">'
            '<li><b>1</b><span>Bot hỏi hết các môi giới của căn. Ai xác nhận Còn trống thì tin của người đó tươi lại.</span></li>'
            '<li><b>2</b><span>Một môi giới báo Đã thuê mà môi giới khác báo Còn trống: căn ẩn khỏi kho và bot báo chủ dự án.</span></li>'
            '<li><b>3</b><span>Không ai đáp: nhắc 1 lần, 3 ngày sau tin ẩn khỏi kho.</span></li>'
            '<li><b>4</b><span>Môi giới xác nhận lại sau khi ẩn: tin hiện lại ngay.</span></li></ul>')
    return page("Tin cũ đang hỏi lại", body)

SCREENS = [
    ("hub", "Trang Quản trị (thêm nhóm Việc cần làm)", hub),
    ("list", "Chấm cặp kho: danh sách nhóm", lst),
    ("pair", "Chấm cặp kho: một cặp + bảng so sánh từng trường (3 nút chấm ở đáy)", pair),
    ("pair-diff", "Chấm cặp kho: bật Chỉ hiện dòng lệch", lambda: pair(True, "Chấm cặp kho: chỉ dòng lệch")),
    ("merge", "Sau khi bấm Cùng căn: xem trước thẻ kho sau gộp", merge),
    ("old", "Tin cũ đang hỏi lại (tuổi tin trên kho)", old),
    ("gallery", "Xem ảnh cả nhóm (nhóm 2 tin)", gallery),
    ("gallery3", "Xem ảnh cả nhóm (nhóm 3 tin)", gallery3),
    ("compare", "So ảnh cạnh nhau A ↔ B", compare),
    ("viewer", "Xem ảnh lớn (vuốt, chấm ngay)", viewer),
    ("stock", "Tình hình kho", stock),
    ("labeled", "Đã chấm gần đây (xem/sửa nhãn)", labeled),
    ("st-loading", "Trạng thái: đang tải (danh sách)", skeleton_list),
    ("st-loading-pair", "Trạng thái: đang tải (một cặp)", skeleton_pair),
    ("st-empty", "Trạng thái: rỗng", lambda: state("Rỗng", "check", "Không còn cặp nào chờ chấm", "Bot sẽ nhắn khi đủ 5 nhóm.")),
    ("st-error", "Trạng thái: lỗi mạng", lambda: state("Lỗi mạng", "wifi", "Không tải được danh sách", "Kiểm tra kết nối rồi thử lại.", "Thử lại", True)),
    ("st-401", "Trạng thái: hết phiên (401)", lambda: state("Hết phiên", "lock", "Phiên đã hết hạn", "Đóng rồi mở lại app từ Telegram để vào tiếp.")),
    ("st-403", "Trạng thái: không phải admin (403)", lambda: state("403", "lock", "Trang này chỉ dành cho quản trị", "Tài khoản của bạn không có quyền xem màn này.")),
]


NOTES = ('<section class="notes"><h2>Quyết định Khanh đã chốt</h2><ul>'
         '<li>Giữ biểu đồ 14 ngày và dòng Lần quét cuối (màn Tình hình kho).</li>'
         '<li>"Đã chấm gần đây" (xem lại ảnh và sửa nhãn) làm ngay lượt UI đầu (màn Đã chấm gần đây).</li>'
         '<li>Tỉ lệ gộp = số tin nằm trong nhóm gộp ÷ tổng số tin (95 / 412 = 23%).</li>'
         '<li>Chấm dựa vào ảnh: ảnh là phần chính của màn một cặp; xem ảnh cả nhóm mở từ màn một cặp và từ cụm ảnh trên dòng nhóm; trong màn ảnh nào cũng chấm được ngay bằng nút đáy.</li>'
         '</ul><h2>Quyết định Khanh chốt 21/11 (lượt 2)</h2><ul>'
         '<li>Màn chấm một cặp: giữ ảnh nhóm ở trên, thêm bảng so sánh từng trường ở dưới (hai cột Tin A / Tin B, đủ 6 nhóm trường); dòng lệch tô màu cảnh báo, dòng một bên trống ghi "sẽ bổ sung từ tin kia", có công tắc Chỉ hiện dòng lệch.</li>'
         '<li>Ba nút chấm giữ nguyên (Cùng căn / Khác căn / Bỏ qua) ở đáy; thêm dòng Tin hiện trên kho kèm nút Hiện tin B để đổi.</li>'
         '<li>Sau Cùng căn: xem trước thẻ kho sau gộp. Ảnh gộp bỏ ảnh trùng; trường trống được bổ sung từ tin kia kèm nhãn; giá, SĐT, liên hệ môi giới, ngày trống không bao giờ lấy chéo; tin gốc không bị sửa.</li>'
         '<li>Tuổi tin trên kho (trang Quản trị và Tình hình kho): phân bố ≤7 / 8–14 / 15–30 / >30 ngày, số đang chờ xác nhận, số sẽ ẩn trong 3 ngày, số đã ẩn vì báo Đã thuê; màn Tin cũ đang hỏi lại.</li>'
         '<li>Luật tin cũ: hỏi hết môi giới của căn, ai xác nhận Còn trống thì tin đó tươi; một báo Đã thuê mà người khác báo Còn trống thì căn ẩn và báo chủ dự án; không đáp thì nhắc 1 lần, 3 ngày sau ẩn, xác nhận lại thì hiện lại.</li>'
         '</ul></section>')


def board():
    cells = "".join('<figure><figcaption>%s</figcaption><iframe src="%s.html" title="%s"></iframe></figure>' % (t, s, t) for s, t, _ in SCREENS)
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head><meta charset="utf-8"><title>Mẫu admin dashboard 21/11/2026</title>'
            '<link rel="stylesheet" href="../../webapp/static/v2/tokens.css"><link rel="stylesheet" href="board.css"></head><body>'
            '<h1>Admin dashboard TrueNest: mẫu để duyệt (21/11/2026)</h1>'
            '<p>Dữ liệu giả, chưa nối API. Bấm nút để đổi sáng/tối.</p>' + NOTES + '<button id="t">Đổi sáng / tối</button>'
            '<main>' + cells + '</main>'
            '<script>function ap(f){f.contentDocument.documentElement.dataset.scheme=document.documentElement.dataset.scheme}'
            'document.getElementById("t").onclick=function(){var d=document.documentElement;d.dataset.scheme=d.dataset.scheme==="dark"?"light":"dark";document.querySelectorAll("iframe").forEach(ap)};'
            'document.querySelectorAll("iframe").forEach(function(f){f.addEventListener("load",function(){ap(f)})});</script>'
            '</body></html>\n')


if __name__ == "__main__":
    for sid, title, fn in SCREENS:
        open(os.path.join(HERE, sid + ".html"), "w", encoding="utf-8").write(fn())
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(board())
    print("ok", len(SCREENS))
