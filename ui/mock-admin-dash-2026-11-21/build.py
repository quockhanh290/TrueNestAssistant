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
            '<link rel="stylesheet" href="mock.css">\n<link rel="stylesheet" href="adm.css">\n<link rel="stylesheet" href="adm2.css">\n</head>\n<body%s>\n%s\n%s%s\n</body>\n</html>\n'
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
        row("stock", "Tình hình kho", "412 tin · 38 nhóm đã gộp")) + \
        '<p class="sub-line">Còn 1 nhóm nữa là bot nhắn bạn (đủ 5 nhóm, hoặc có ca chờ quá 3 ngày).</p>' + \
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


def pair():
    shared = {"l1-1.jpg"}
    duo = ('<div class="duo duo--ph">' +
           side("Tin A · 6 ảnh", TIN_A, shared, "12tr", "2PN · 65 m²", "Hải Châu", "Bạch Đằng", "Anh Hùng") +
           side("Tin B · 4 ảnh", TIN_B, shared, "12,5tr", "2PN · 72 m²", "Hải Châu", "Bạch Đằng", "Chị Mai") + '</div>')
    why = ('<div class="why why--c"><div class="cmp"><span>Máy nghi vì</span><span class="num diff">65 m²</span><span class="num diff">72 m²</span></div>'
           '<p>Chung 1 ảnh; lệch diện tích (giá, quận, số phòng ngủ giống nhau).</p></div>')
    links = ('<div class="lk"><a>' + ic("layers") + 'Xem ảnh cả nhóm (10 ảnh)</a><a>' + ic("x") + 'Bỏ qua</a></div>')
    body = (hdr("Chấm cặp kho") + '<div class="step"><span>Cặp 1/2 · nhóm 1</span><span>Vuốt ngang để xem ảnh</span></div>' +
            duo + why + links)
    return page("Chấm cặp kho: một cặp", body, BAR)


BAR = '<button class="btn btn--t">Khác căn</button><button class="btn btn--p">Cùng căn</button>'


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
    return page("Ảnh cả nhóm (3 tin)", body, '<button class="btn btn--t">Khác căn</button><button class="btn btn--p">Cùng căn</button>')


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
            sec("Sức khoẻ") + grp(
                row("clock", "Lần quét cuối", '<span class="ok-dot"></span>14 phút trước · mỗi giờ'),
                row("send", "Bot báo tình hình", '<span class="warn-dot"></span>Chưa có token bot "TrueNest Web"')) +
            sec("Đã chấm gần đây", '<a>Xem tất cả 17</a>') + grp(
                row("check", "12tr ↔ 12tr · Sơn Trà", "Cùng căn · hôm qua"),
                row("x", "15tr ↔ 15tr · Hải Châu", "Khác căn · hôm qua")))
    return page("Tình hình kho", body)


SCREENS = [
    ("hub", "Trang Quản trị (thêm nhóm Việc cần làm)", hub),
    ("list", "Chấm cặp kho: danh sách nhóm", lst),
    ("pair", "Chấm cặp kho: một cặp (nút đáy)", pair),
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
