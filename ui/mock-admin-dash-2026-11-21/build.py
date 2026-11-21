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
        sec("Số liệu") + grp(row("chart", "Số liệu kho", "30 ngày: 1.840 khách xem · 12 chốt thuê")) + sec("Nhật ký và đánh giá") + grp(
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
    rows = [r("l1-1.jpg", "l1-2.jpg", "Nhóm 1 · 2 tin", "12tr ↔ 12,5tr · Hải Châu · cùng căn", "Đổi sau khi chấm", "tin A sửa diện tích", "lack"),
            r("l1-1.jpg", "l4-1.jpg", "Nhóm 5 · 2 tin", "12tr ↔ 12tr · Sơn Trà", "Cùng căn", "hôm qua", "st"),
            r("l2-1.jpg", "l2-2.jpg", "Nhóm 6 · 2 tin", "15tr ↔ 15tr · Hải Châu", "Khác căn", "hôm qua", "lack"),
            r("l3-1.jpg", "l8-1.jpg", "Nhóm 7 · 3 tin", "9tr ↔ 9tr · Sơn Trà", "Cùng căn", "2 ngày trước", "st"),
            r("l7-1.jpg", "l9-1.jpg", "Nhóm 8 · 2 tin", "7tr ↔ 7,2tr · Thanh Khê", "Cùng căn", "3 ngày trước", "st")]
    body = (hdr("Đã chấm gần đây") +
            '<div class="seg" style="margin-bottom:8px"><button aria-selected="true">Tất cả 17</button><button aria-selected="false">Cùng căn 11</button><button aria-selected="false">Khác căn 6</button></div>' +
            grp(*rows) + '<p class="sub-line">Chạm một dòng để xem lại ảnh cả nhóm, chấm lại hoặc gỡ gộp. Nhãn cũ được giữ làm lịch sử. Dòng "Đổi sau khi chấm": tin nguồn đã sửa một trường bạn chọn, trường đó về mặc định nên bạn xem lại.</p>')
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
            sec("Số liệu kho", '<a>Xem chi tiết</a>') + metrics_summary() + sec("Sức khoẻ") + grp(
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


PICK_B = {"Diện tích", "Tiện ích", "Mô tả"}  # trường Khanh (người chấm) đã chọn lấy từ tin B, mặc định là tin hiện (A)


def pick_side(lab, a, b, k, fl):
    if fl in ("lock", "contact"): return None
    if k == "g": return "B" if a is None else "A"
    if k == "d": return "B" if lab in PICK_B else "A"
    return None


def pick_ui(sel, fl):
    if sel:
        return ('<span class="pk"><small>Lấy từ</small><span class="pk__s"><button aria-pressed="%s">Tin A</button><button aria-pressed="%s">Tin B</button></span></span>'
                % ("true" if sel == "A" else "false", "true" if sel == "B" else "false"))
    if fl in ("lock", "contact"): return '<span class="pk pk--l"><small>luôn theo tin hiện</small></span>'
    return ""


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
            sel = pick_side(lab, a, b, k, fl)
            ca, cb = fcell(a, b, fl, "A"), fcell(b, a, fl, "B")
            if sel == "A": cb = cb.replace('class="fv', 'class="fv fv--off', 1)
            elif sel == "B": ca = ca.replace('class="fv', 'class="fv fv--off', 1)
            out += '<div class="fr fr--%s"><span class="fl">%s%s</span>%s%s%s</div>' % (k, lab, lk, ca, cb, pick_ui(sel, fl))
    nd, ng, n = counts()
    top = ('<div class="tblw__top"><h3>So sánh từng trường</h3><label class="sw"><input type="checkbox" id="dif"%s><i></i>Chỉ hiện dòng lệch</label></div>'
           '<p class="lgd"><span><i></i>Lệch (%d)</span><span><i class="g"></i>Một bên trống (%d)</span><span>%s Không lấy chéo</span></p>' % (" checked" if checked else "", nd, ng, ic("lock")))
    head = ('<div class="tbh"><span></span><div><b>Tin A</b><small>Anh Hùng · đăng 02/11</small><small class="late">%d ngày chưa xác nhận</small></div>'
            '<div><b>Tin B</b><small>Chị Mai · đăng 17/11</small><small class="late">%d ngày chưa xác nhận</small></div></div>' % (AGE_DAYS["A"], AGE_DAYS["B"]))
    nb = sum(1 for _, rows in FIELDS for r in rows if r[0] in PICK_B and fkind(r[1], r[2], r[3]) == "d")
    bar = '<div class="pkbar"><span>Bạn đã chọn <b>%d</b> trường từ tin B</span><button class="mini">Đặt lại theo tin hiện</button></div>' % nb
    return '<section class="tblw">%s%s<div class="tbl">%s%s</div></section>' % (top, bar, head, out)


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
    rest = n - 3 - 3 - 4
    ch = lambda lab, v: pv(lab, v, "bạn chọn từ tin B").replace('class="src"', 'class="src src--c"')
    body = (hdr("Tin gộp: các trường") + '<div class="step"><span>Nhóm 1 · bước 1/2</span><span>Chưa đăng</span></div>' +
            '<div class="okb">' + ic("alert") + '<span><b>Chưa ghi, chưa đăng.</b> Kho vẫn hiện hai tin riêng. Kiểm các trường đã chọn rồi xem trước tin đầy đủ. Tin gốc của hai môi giới không bị sửa.</span></div>' +
            '<div class="mph"><b>9 ảnh, bỏ 1 ảnh trùng</b><small>A 6 + B 4</small></div>' +
            '<div class="grow"><div class="gg gg--3">%s</div></div>' % tiles +
            '<div class="grp"><div class="cardh"><div class="dp"><span class="num">12tr</span><small>/tháng</small><span class="pill">Còn trống</span></div>'
            '<div class="dt">2PN · 2WC · 72 m² · Căn hộ</div><div class="dt">Monarchy B · Bạch Đằng · Hải Châu</div></div></div>' +
            sec("Bạn chọn từ tin B", "3 trường") + '<div class="grp">' +
            ch("Diện tích", "72 m²") + ch("Tiện ích", "Hồ bơi, gym, bảo vệ") + ch("Mô tả", "Căn góc view sông, mới sơn lại, gần chợ Hàn.") + '</div>' +
            sec("Bổ sung từ tin B", "3 trường trống ở Tin A") + '<div class="grp">' +
            pv("Số căn", "12A05", "bổ sung từ tin B") + pv("Phường", "Thạch Thang", "bổ sung từ tin B") + pv("Xe điện", "Có chỗ sạc", "bổ sung từ tin B") + '</div>' +
            sec("Luôn theo tin hiện (Tin A)", "không bao giờ lấy chéo") + '<div class="grp">' +
            pv("Giá thuê", "12tr", "Tin A", True, True) + pv("Ngày trống", "01/12", "Tin A", True, True) +
            pv("SĐT", "0905 ••• 421", "Tin A", True, True) + pv("Liên hệ", "Anh Hùng · @hung_dn", "Tin A", True, True) + '</div>' +
            '<p class="sub-line">Giá, SĐT, liên hệ môi giới và ngày trống chỉ lấy từ tin hiện trên kho, không bao giờ lấy từ tin kia. %d trường còn lại đã khớp hoặc lấy từ Tin A. Đổi tin hiện bằng nút Hiện tin B ở màn chấm.</p>' % rest +
            '<p class="sub-line">Lựa chọn từng trường được giữ cho tới khi tin nguồn đổi trường đó. Khi tin nguồn đổi, trường về mặc định (tin hiện) và cặp hiện ở Đã chấm gần đây với nhãn "đổi sau khi chấm".</p>')
    return page("Chọn trường cho tin gộp", body, '<button class="btn btn--t">Sửa lựa chọn</button><button class="btn btn--p">Xem trước tin</button>')




def preview():
    def d(b): return '<i class="bdot" title="lấy từ tin B"></i>' if b else ""
    photos = "".join('<div><img src="%s%s" alt=""></div>' % (IMG, p) for p in MERGED)
    n = len(MERGED)
    dots = "".join('<i%s></i>' % (' class="on"' if i == 0 else "") for i in range(n))

    def cell(i, icon, lab, val, b=False):
        return '<div class="pvcell"><span class="ib av-%s">%s</span><span><small>%s</small><b>%s%s</b></span></div>' % (["blue", "orange", "purple", "red", "green", "teal"][i % 6], ic(icon), lab, val, d(b))
    grid = "".join([cell(0, "building", "Loại nhà", "Căn hộ"), cell(1, "bed", "Phòng ngủ", "2"), cell(2, "bath", "WC", "2"),
                    cell(3, "area", "Diện tích", "72 m²", True), cell(4, "stairs", "Tầng", "12"), cell(5, "sofa", "Nội thất", "Đầy đủ"),
                    cell(0, "paw", "Thú cưng", "Cho nuôi"), cell(1, "cal", "Ngày trống", "01/12"), cell(2, "clock", "Thuê tối thiểu", "6 tháng"),
                    cell(3, "doc", "Cọc", "1 tháng"), cell(4, "building", "Số căn", "12A05", True), cell(5, "users", "Người nước ngoài", "Được")])
    chips = "".join('<span>%s%s%s</span>' % (ic("check"), a, d(b)) for a, b in [("Hồ bơi", False), ("Gym", False), ("Bảo vệ", True), ("Chỗ sạc xe điện", True)])
    hl = "".join('<li>%s<span>%s</span></li>' % (ic("check"), h) for h in ["Sát biển", "Mới 2024"])
    body = (hdr("Xem trước tin trên kho") +
            '<div class="pvbn">Bản xem trước — chưa đăng<small><i class="bdot bdot--l"></i>Lấy từ tin B. Dấu này chỉ có trong bản xem trước của admin, khách không thấy.</small></div>' +
            '<div class="pcar"><div class="pcar__s">%s</div><span class="pcar__b">1/%d</span><div class="pcar__d">%s</div></div>' % (photos, n, dots) +
            '<div class="pvh"><div class="p">12tr<small>/tháng</small></div><div class="ty">2PN · 72 m²%s</div><div class="ad">Thạch Thang, Hải Châu%s</div></div>' % (d(True), d(True)) +
            '<div class="pvbrk"><span class="av av-orange">A</span><span><b>Anh Hùng</b><span>Từ 2 bài đăng</span></span></div>' +
            '<div class="sec"><span>Vị trí</span></div><p class="sub-line" style="padding-top:0">Khu vực: Thạch Thang, Hải Châu%s</p>' % d(True) +
            '<div class="sec"><span>Thông số</span></div><div class="pvgrid">%s</div>' % grid +
            '<div class="sec"><span>Tiện ích</span></div><div class="pvchips">%s</div>' % chips +
            '<div class="sec"><span>Điểm nổi bật</span></div><ul class="pvhl">%s</ul>' % hl +
            '<div class="sec"><span>Liên hệ môi giới đang hiện</span></div>'
            '<div class="pvcta"><span class="i"><b>12tr</b><span>Anh Hùng · giá thấp nhất</span></span><span class="go">Hỏi căn này</span></div>'
            '<p class="pvcta__n">Thanh liên hệ như khách thấy ở đáy trang; ở đây vẽ tĩnh để không che nút Đăng. Giá, ngày trống và liên hệ luôn theo tin hiện (Tin A).</p>'
            '<p class="sub-line">Bố cục dựng theo trang chi tiết căn công khai /kho/&lt;id&gt;: dải ảnh, giá, thông số, tiện ích, điểm nổi bật. Trang thật không có mục mô tả nên bản xem trước cũng không có. Chưa bấm Đăng thì kho vẫn hiện hai tin riêng.</p>')
    return page("Xem trước tin trên kho", body, '<button class="btn btn--t">Sửa lựa chọn</button><button class="btn btn--p">Đăng lên kho</button>')


def posted():
    st = ('<div class="state">%s<b>Đã đăng lên kho</b><p>Kho giờ hiện 1 thẻ thay cho 2 tin. Muốn chấm lại hoặc gỡ gộp, vào Đã chấm gần đây.</p></div>' % ic("check", "ic--big"))
    return page("Đã đăng lên kho", hdr("Chấm cặp kho") + st, '<button class="btn btn--p">Cặp tiếp theo</button>')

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



# ---------------------------------------------------------------- Số liệu kho (21/11)
def vn(n): return "{:,}".format(n).replace(",", ".")
def pc(a, b): return ("%.1f" % (a * 100.0 / b)).replace(".", ",") + "%"


FUNNEL = [("Xem kho", "", 1840), ("Xem chi tiết căn", "", 962), ("Bấm liên hệ", "mở bot khách", 214), ("Tạo yêu cầu", "", 118),
          ("Môi giới nhận", "", 83), ("Đặt lịch xem", "", 41), ("Chốt thuê", "", 12)]
assert all(FUNNEL[i][2] <= FUNNEL[i - 1][2] for i in range(1, 7))
DAILY = [58, 64, 71, 60, 52, 49, 66, 78, 84, 91, 76, 69, 73, 88]  # khách xem kho 08/11 - 21/11
BY_HOME = [  # ảnh, tiêu đề, giá · quận, xem, liên hệ
    ("l1-1.jpg", "2PN · 65 m² · Bạch Đằng", "12tr · Hải Châu", 212, 14),
    ("l3-1.jpg", "2PN · 60 m² · Sơn Trà", "9tr · Sơn Trà", 187, 11),
    ("l4-1.jpg", "2PN · 72 m² · Võ Nguyên Giáp", "18tr · Sơn Trà", 164, 0),
    ("l2-1.jpg", "1PN · 40 m² · Mỹ Khê", "8tr · Sơn Trà", 141, 9),
    ("l9-1.jpg", "3PN · 90 m² · Hoà Xuân", "14tr · Cẩm Lệ", 133, 0),
]
BY_DIST = [("Hải Châu", 1100, 78), ("Sơn Trà", 960, 66), ("Ngũ Hành Sơn", 520, 30), ("Thanh Khê", 380, 22), ("Cẩm Lệ", 160, 10), ("Liên Chiểu", 95, 8)]
BY_PRICE = [("Dưới 7tr", 690, 48), ("7–10tr", 1010, 74), ("10–15tr", 880, 58), ("15–20tr", 420, 23), ("Trên 20tr", 215, 11)]
BY_SRC = [("Facebook", 720, 79), ("Zalo", 610, 88), ("Google", 260, 21), ("Link trực tiếp", 180, 22), ("Khác", 70, 4)]
assert sum(x[1] for x in BY_DIST) == sum(x[1] for x in BY_PRICE) == 3215 and sum(x[2] for x in BY_DIST) == sum(x[2] for x in BY_PRICE) == FUNNEL[2][2]
assert sum(x[1] for x in BY_SRC) == FUNNEL[0][2] and sum(x[2] for x in BY_SRC) == FUNNEL[2][2]


def range_seg(): return '<div class="seg" style="grid-template-columns:1fr 1fr;margin-bottom:10px"><button aria-selected="false">7 ngày</button><button aria-selected="true">30 ngày</button></div>'


def big_tiles():
    def kp(cls, l, n, s): return '<div class="kpi %s"><small>%s</small><b>%s</b><i>%s</i></div>' % (cls, l, n, s)
    return ('<div class="kpis">' + kp("", "Khách xem kho", vn(1840), "khách riêng, 30 ngày") + kp("", "Lượt xem chi tiết căn", vn(3215), "962 khách xem") +
            kp("", "Bấm liên hệ", "214", "%s số khách xem kho" % pc(214, 1840)) + kp("kpi--go", "Chốt thuê", "12", "%s số khách xem kho" % pc(12, 1840)) + '</div>')


def funnel():
    rates = [FUNNEL[i][2] * 1000 // FUNNEL[i - 1][2] for i in range(1, 7)]
    worst = rates.index(min(rates)) + 1
    out = ""
    for i, (n, sub, v) in enumerate(FUNNEL):
        cv = '<small class="fs__c%s">%s so với bước trước</small>' % (" fs__c--w" if i == worst else "", pc(v, FUNNEL[i - 1][2])) if i else '<small class="fs__c">bước đầu</small>'
        out += ('<div class="fs%s"><span class="fs__n">%d</span><span class="fs__t"><b>%s</b>%s</span><span class="fs__v"><b>%s</b>%s</span>'
                '<span class="fs__bar"><i style="width:%.2f%%"></i></span></div>' % (" fs--w" if i == worst else "", i + 1, n, ('<small>%s</small>' % sub) if sub else "", vn(v), cv, max(v * 100.0 / FUNNEL[0][2], 1.2)))
    return ('<div class="fnl">%s</div><p class="sub-line">Từ đầu tới cuối: %d / %s = %s. Chỗ rơi nhiều nhất là bước %d (%s).</p>'
            % (out, FUNNEL[-1][2], vn(FUNNEL[0][2]), pc(FUNNEL[-1][2], FUNNEL[0][2]), worst + 1, FUNNEL[worst][0]))


def line_chart():
    w, h, pad = 300, 90, 6
    mx = max(DAILY)
    pts = [(pad + i * (w - 2 * pad) / 13.0, h - pad - (v * (h - 2 * pad) / float(mx))) for i, v in enumerate(DAILY)]
    d = " ".join("%.1f,%.1f" % p for p in pts)
    area = "%.1f,%d %s %.1f,%d" % (pts[0][0], h, d, pts[-1][0], h)
    return ('<div class="chart"><div class="leg"><span><i></i>Khách xem kho mỗi ngày</span><span>Hôm nay %d</span></div>'
            '<svg class="lc" viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true"><polygon class="lc__a" points="%s"/><polyline class="lc__l" points="%s"/>'
            '<circle class="lc__d" cx="%.1f" cy="%.1f" r="3.5"/></svg><div class="axis"><span>08/11</span><span>15/11</span><span>21/11</span></div></div>' % (DAILY[-1], w, h, area, d, pts[-1][0], pts[-1][1]))


def home_row(a, t, l2, v, c):
    warn = c == 0
    l3 = '<span class="late">%s</span>' % ic("alert") + '<span class="late">Nhiều xem, không ai liên hệ</span>' if False else ""
    third = ('<span class="ln ln3"><span class="warnl">%s Nhiều xem, không ai liên hệ</span></span>' % ic("alert")) if warn else '<span class="ln ln3"><span>%s liên hệ trên %d xem</span></span>' % (pc(c, v), v)
    return ('<a class="cr%s" style="--sep:90px"><img class="th" src="%s%s" alt=""><span class="cr__b"><span class="ln ln1"><span>%s</span><span>%d xem</span></span>'
            '<span class="ln ln2"><span>%s</span><span class="%s">%d liên hệ</span></span>%s</span>%s</a>' % (" cr--warn" if warn else "", IMG, a, t, v, l2, "late" if warn else "", c, third, CHEV))


def hbars(rows, unit):
    mx = max(r[1] for r in rows)
    out = "".join('<div class="hb"><span class="hb__l">%s</span><span class="hb__t"><i style="width:%.1f%%"></i></span><span class="hb__v"><b>%s</b> → %d<small>%s</small></span></div>'
                  % (n, v * 100.0 / mx, vn(v), c, pc(c, v)) for n, v, c in rows)
    return '<div class="hbs">%s<p class="cap" style="padding:6px 0 0">%s</p></div>' % (out, unit)


def src_table():
    out = '<div class="st3 st3--h"><span>Nguồn</span><span>Xem</span><span>Liên hệ</span><span>Tỷ lệ</span></div>'
    best = max(BY_SRC, key=lambda r: r[2] / float(r[1]))[0]
    for n, v, c in BY_SRC:
        out += '<div class="st3"><span>%s</span><span class="num">%s</span><span class="num">%d</span><span class="num%s">%s</span></div>' % (n, vn(v), c, " st3--b" if n == best else "", pc(c, v))
    return '<div class="grp st3w">%s</div>' % out


def metrics():
    body = (hdr("Số liệu kho") + range_seg() + big_tiles() +
            sec("Phễu từ xem kho tới chốt thuê") + funnel() +
            sec("Khách xem kho 14 ngày qua") + line_chart() +
            sec("Theo căn", '<a>Xem tất cả</a>') + grp("".join(home_row(*r) for r in BY_HOME)) +
            '<p class="sub-line">Căn có nhiều lượt xem mà không ai liên hệ thường do giá hoặc ảnh chưa hợp; nên xem lại.</p>' +
            sec("Theo quận") + hbars(BY_DIST, "Lượt xem chi tiết → bấm liên hệ, kèm tỷ lệ") +
            sec("Theo mức giá") + hbars(BY_PRICE, "Lượt xem chi tiết → bấm liên hệ, kèm tỷ lệ") +
            sec("Theo nguồn vào") + src_table() +
            '<p class="sub-line">Nguồn theo trang giới thiệu và tham số utm của link; không có thì tính là Link trực tiếp.</p>'
            '<p class="sub-line priv">Không lưu IP thật, không cookie theo dõi; khách nhận diện bằng mã băm đổi mỗi ngày.</p>')
    return page("Số liệu kho", body)


def metrics_empty():
    st = ('<div class="state">%s<b>Chưa có lượt xem nào trong khoảng này</b><p>Thử chọn 30 ngày, hoặc chờ khách mở link kho.</p></div>' % ic("chart", "ic--big"))
    return page("Số liệu kho: rỗng", hdr("Số liệu kho") + '<div class="seg" style="grid-template-columns:1fr 1fr;margin-bottom:10px"><button aria-selected="true">7 ngày</button><button aria-selected="false">30 ngày</button></div>' + st)


def metrics_loading():
    tile = '<div class="kpi"><span class="sk sk-line" style="width:60%;display:block"></span><span class="sk" style="width:50%;height:28px;display:block"></span></div>'
    row = '<div class="cr" style="--sep:90px"><span class="sk" style="width:64px;height:64px;border-radius:10px"></span><span class="cr__b"><span class="sk sk-line" style="width:55%"></span><span class="sk sk-line" style="width:90%"></span><span class="sk sk-line" style="width:40%"></span></span></div>'
    return page("Số liệu kho: đang tải", hdr("Số liệu kho") + '<div class="kpis">' + tile * 4 + '</div>' + sec("Phễu từ xem kho tới chốt thuê") +
                '<div class="chart"><span class="sk" style="display:block;height:110px"></span></div>' + grp(row * 2))


def metrics_state(title, icon, head, sub, btn="", bad=False):
    b = ('<button class="btn btn--p">%s</button>' % btn) if btn else ""
    return page(title, hdr("Số liệu kho") + '<div class="state%s">%s<b>%s</b><p>%s</p>%s</div>' % (" state--bad" if bad else "", ic(icon, "ic--big"), head, sub, b))


def metrics_summary():
    def kp(cls, l, n, s): return '<div class="kpi %s"><small>%s</small><b>%s</b><i>%s</i></div>' % (cls, l, n, s)
    return ('<div class="kpis kpis--3">' + kp("", "Khách xem kho", vn(1840), "30 ngày") + kp("", "Bấm liên hệ", "214", pc(214, 1840)) + kp("kpi--go", "Chốt thuê", "12", pc(12, 1840)) + '</div>'
            '<p class="sub-line">Phễu 7 bước, tách theo căn, quận, giá và nguồn vào ở màn Số liệu kho.</p>')

SCREENS = [
    ("hub", "Trang Quản trị (thêm nhóm Việc cần làm)", hub),
    ("list", "Chấm cặp kho: danh sách nhóm", lst),
    ("pair", "Chấm cặp kho: một cặp + bảng so sánh từng trường (3 nút chấm ở đáy)", pair),
    ("pair-diff", "Chấm cặp kho: bật Chỉ hiện dòng lệch", lambda: pair(True, "Chấm cặp kho: chỉ dòng lệch")),
    ("merge", "Sau Cùng căn: tóm tắt các trường đã chọn (nút Xem trước tin)", merge),
    ("preview", "Xem trước tin đầy đủ như trang /kho (nút Đăng lên kho)", preview),
    ("posted", "Sau khi Đăng: Đã đăng lên kho + Cặp tiếp theo", posted),
    ("old", "Tin cũ đang hỏi lại (tuổi tin trên kho)", old),
    ("metrics", "Số liệu kho: phễu 7 bước, đường 14 ngày, tách theo căn/quận/giá/nguồn", metrics),
    ("metrics-empty", "Số liệu kho: rỗng (chưa có lượt xem)", metrics_empty),
    ("metrics-loading", "Số liệu kho: đang tải", metrics_loading),
    ("metrics-error", "Số liệu kho: lỗi mạng", lambda: metrics_state("Số liệu kho: lỗi mạng", "wifi", "Không tải được số liệu", "Kiểm tra kết nối rồi thử lại.", "Thử lại", True)),
    ("metrics-401", "Số liệu kho: hết phiên (401)", lambda: metrics_state("Số liệu kho: hết phiên", "lock", "Phiên đã hết hạn", "Đóng rồi mở lại app từ Telegram để vào tiếp.")),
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
         '</ul><h2>Số liệu kho (21/11, lượt 3)</h2><ul>'
         '<li>Chủ dự án duyệt giữ 3 nút chấm ở đáy. Luồng đăng (thay Cùng căn ghi ngay + Hoàn tác): chấm cặp → Cùng căn → chọn trường A/B → Xem trước tin trên kho (dựng như trang /kho khách thấy, trường lấy từ tin B có chấm nhỏ chỉ admin thấy) → Đăng lên kho → Đã đăng + Cặp tiếp theo. Chưa bấm Đăng thì kho vẫn hiện hai tin riêng và chưa ghi nhãn; sau khi đăng vẫn chấm lại hoặc gỡ gộp ở Đã chấm gần đây.</li>'
         '<li>Màn Số liệu kho: chọn 7/30 ngày, ô số lớn, phễu 7 bước có tỷ lệ chuyển đổi, đường khách xem 14 ngày, tách theo căn (có cảnh báo nhiều xem không ai liên hệ), quận, mức giá, nguồn vào. Không lưu IP thật, không cookie theo dõi; khách nhận diện bằng mã băm đổi mỗi ngày. Lối vào: một dòng ở trang Quản trị và khối tóm tắt ở Tình hình kho.</li>'
         '</ul><h2>Chọn từng trường khi gộp (21/11, thay "không chọn từng trường")</h2><ul>'
         '<li>Mỗi dòng lệch và dòng một bên trống có chọn A / B; mặc định là tin hiện, bên trống thì mặc định bên có giá trị. Giá thuê, ngày trống, SĐT, liên hệ không có nút chọn, luôn theo tin hiện. Đầu bảng có Đặt lại theo tin hiện và số trường đã chọn từ tin B.</li>'
         '<li>Thẻ kho sau gộp phân biệt nhãn "bạn chọn từ tin B" và "bổ sung từ tin B". Lựa chọn giữ tới khi tin nguồn đổi trường đó; khi đổi thì trường về mặc định và cặp hiện ở Đã chấm gần đây với nhãn "đổi sau khi chấm".</li>'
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
