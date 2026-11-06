"""Sinh 6 mẫu HTML tĩnh của bản thiết kế lại 05/11/2026. Không có mã màu trong đầu ra."""
import os, re
from icons import P

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "../mock-polish-2026-11-04/img/"
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    '<symbol id="i-%s" viewBox="0 0 24 24"><path d="%s"/></symbol>' % (k, v) for k, v in P.items()) + '</defs></svg>'


def ic(n, cls=""):
    return '<svg class="ic%s" aria-hidden="true"><use href="#i-%s"/></svg>' % ((" " + cls) if cls else "", n)


CHEV = ic("chev", "chev")


def page(title, body, bar=None):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n</head>\n<body%s>\n%s\n%s%s\n</body>\n</html>\n'
            % (title, ' class="has-bar"' if bar else "", SPRITE, body,
               ('\n<div class="bar">%s</div>' % bar) if bar else ""))


def hdr(t):
    return '<header class="hdr">%s</header>' % t


def sec(left, right=""):
    return '<div class="sec"><span>%s</span>%s</div>' % (left, right)


def av(letter, tone, cls=""):
    return '<span class="av av-%s%s">%s</span>' % (tone, (" " + cls) if cls else "", letter)


def row(icon, title, sub="", val="", vcls="", tag="a", extra=""):
    lead = ic(icon) if icon else ""
    return ('<%s class="r"%s>%s<span class="r__t"><b>%s</b>%s</span>%s%s</%s>'
            % (tag, extra, lead, title, ('<small>%s</small>' % sub) if sub else "",
               ('<span class="r__v%s">%s</span>' % ((" " + vcls) if vcls else "", val)) if val else "", CHEV, tag))


# ---------------- Dòng căn (dùng chung cho Danh sách và Căn hợp) ----------------
def spec(s):
    """'2PN · 2WC · 65 m²' -> icon + số; 'Studio' giữ chữ."""
    out = []
    for part in [x.strip() for x in s.split("·") if x.strip()]:
        m = re.match(r"^(\d+)PN$", part)
        if m: out.append(("bed", m.group(1))); continue
        m = re.match(r"^(\d+)WC$", part)
        if m: out.append(("bath2", m.group(1))); continue
        if part.endswith("m²"): out.append(("area", part)); continue
        out.append((None, part))
    return "".join('<span class="sp">%s%s</span>' % (ic(i) if i else "", t) for i, t in out)


ST = {"open": ("st", "Trống ngay"), "soon": ("st st--soon", None), "rented": ("st st--rented", "Đã thuê")}


def lrow(title, price, sp, addr, st, img, right3="", soon=None, pick=None, rented=False):
    """Hàng 1: tên | giá. Hàng 2: thông số | trạng thái. Hàng 3: địa chỉ hoặc ghi chú | nhãn phụ."""
    stc, stt = ST[st]
    thumb = ('<img class="th" src="%s%s.jpg" alt="">' % (IMG, img) if img else
             '<span class="th th--none">%s</span>' % ic("camera"))
    sel = ""
    if pick is not None:
        sel = ('<button class="sel%s" aria-pressed="%s" aria-label="Chọn căn"><i>%s</i></button>'
               % (" sel--on" if pick else "", "true" if pick else "false", ic("check") if pick else ""))
    return ('<a class="cr%s%s">%s%s<span class="cr__b">'
            '<span class="ln ln1"><span>%s</span><span class="pr">%s</span></span>'
            '<span class="ln ln2"><span>%s</span><span class="%s">%s</span></span>'
            '<span class="ln ln3"><span>%s</span>%s</span></span></a>'
            % (" cr--pick" if pick is not None else "", " cr--rented" if rented else "", sel, thumb,
               title, price, spec(sp), stc, stt or soon, addr, right3))


def lack(n):
    return '<span class="lack">%s Thiếu %d</span>' % (ic("alert"), n)


# ---------------- Trang chính ----------------
def crow(letter, tone, name, days, summary, n_match):
    late = days >= 4
    return ('<a class="cr" href="matches.html" style="--sep:70px">%s<span class="cr__b">'
            '<span class="ln ln1"><span>%s</span><span class="ln2%s">%d ngày</span></span>'
            '<span class="ln ln2"><span>%s</span><span class="bd">%d căn hợp</span></span></span></a>'
            % (av(letter, tone), name, " late" if late else "", days, summary, n_match))


def trow(lead, title, sub):
    return ('<a class="r" style="--sep:70px"><span class="tm">%s</span><span class="r__t"><b>%s</b><small>%s</small></span>%s</a>'
            % (lead, title, sub, CHEV))


home = (hdr("TrueNest")
        + sec("Hôm nay", '<span>Thứ Năm, 05/11</span>')
        + '<div class="grp">%s%s</div>' % (
            trow("14:30", "Xem căn Hiyori Garden Tower", "Minh · đã xác nhận"),
            trow(ic("clock"), "3 căn đăng quá 14 ngày", "Xác nhận còn trống hay đã thuê"))
        + sec("Khách cần căn · 7", '<a>Xem cả 7 %s</a>' % ic("chev"))
        + '<div class="grp">%s%s%s</div>' % (
            crow("L", "orange", "Lan", 2, "2PN · Mỹ An · tới 18tr", 6),
            crow("M", "blue", "Minh", 4, "1PN · Sơn Trà · tới 10tr", 3),
            crow("H", "purple", "Hoa", 5, "Studio · Hải Châu · tới 7tr", 4))
        + '<div class="sec"></div><div class="grp">%s%s%s%s%s</div>' % (
            row("chart", "Dashboard", val="Tháng 11"), row("building", "Quản lý căn", val="291"),
            row("users", "Quản lý khách", val="12"), row("user", "Hồ sơ", val="Premium"), row("gear", "Cài đặt")))

# ---------------- Danh sách căn ----------------
LIST = [
    ("2PN · Hiyori Garden Tower", "21tr", "2PN · 2WC · 65 m²", "Võ Nguyên Giáp, Ngũ Hành Sơn", "open", "p1", lack(3)),
    ("Studio · Nguyễn Xuân Khoát", "6,5tr", "Studio · 1WC", "Ngũ Hành Sơn", "soon", "p2", lack(4), "Trống 15/11"),
    ("1PN · Khuê Mỹ Đông 3", "12,5tr", "1PN · 45 m²", "Ngũ Hành Sơn", "open", "p3", lack(1)),
    ("Villa 4PN", "60tr", "4PN · 4WC · 220 m²", "Chưa có địa chỉ", "open", None, lack(6)),
    ("2PN · Mỹ Khê Riverside", "15tr", "2PN · 2WC · 55 m²", "Hồ Nghinh, Sơn Trà", "soon", "p4", "", "Trống 01/12"),
    ("1PN · An Thượng 4", "9tr", "1PN · 1WC · 35 m²", "Ngũ Hành Sơn", "rented", "p5", ""),
    ("2PN · Hồ Nghinh", "16,5tr", "2PN · 2WC", "Sơn Trà", "open", None, lack(2)),
]


def L(t, pick=None):
    soon = t[7] if len(t) > 7 else None
    return lrow(t[0], t[1], t[2], t[3], t[4], t[5], t[6], soon=soon, pick=pick, rented=t[4] == "rented")


lst = (hdr("Quản lý căn")
       + '<div class="seg" role="tablist"><button aria-selected="true">Căn hộ</button><button>Trang chia sẻ</button><button>Bài đăng</button></div>'
       + '<div class="bar-s"><div class="search">%s Tìm theo tên, đường, khu</div><button class="sqr" aria-label="Lọc">%s</button></div>' % (ic("search"), ic("filter"))
       + '<div class="chips"><button class="chip" aria-pressed="true">Tất cả <small>291</small></button><button class="chip">Còn trống <small>180</small></button>'
         '<button class="chip">Thiếu thông tin <small>24</small></button><button class="chip">Đã thuê <small>75</small></button></div>'
       + '<div class="cnt"><span>Mới cập nhật trước</span><div><button class="tb">Chọn để gửi</button><button class="tb">%s Thêm</button></div></div>' % ic("plus")
       + '<div class="grp">%s</div>' % "".join(L(t) for t in LIST))

# ---------------- Căn hợp với khách ----------------
# /api/client/<id>/matches: items[] = listing_summary + match_score, warning_label, over_budget_note, sent_at, sent_label_vi
M = [
    ("2PN · Phạm Văn Đồng", "18tr", "2PN · 2WC · 60 m²", "Sơn Trà", "open", "p3", 92, None, "02/11"),
    ("2PN · Mỹ Khê Riverside", "15tr", "2PN · 2WC · 55 m²", "Hồ Nghinh, Sơn Trà", "soon", "p4", 88, None, None, "Trống 01/12"),
    ("2PN · Khuê Mỹ Đông 3", "12,5tr", "2PN · 1WC · 50 m²", "Ngũ Hành Sơn", "open", "p2", 84, None, None),
    ("2PN · Hiyori Garden Tower", "21tr", "2PN · 2WC · 65 m²", "Võ Nguyên Giáp", "open", "p1", 78, "Vượt 3tr", None),
    ("2PN · Hồ Nghinh", "16,5tr", "2PN · 2WC", "Sơn Trà", "open", None, 74, None, "03/11"),
    ("2PN · An Thượng 4", "14tr", "2PN · 1WC · 58 m²", "Ngũ Hành Sơn", "soon", "p5", 70, None, None, "Trống 15/11"),
]


def mrow(t, on):
    title, price, sp, addr, st, img, score, warn, sent = t[:9]
    soon = t[9] if len(t) > 9 else None
    if warn:
        left3 = '<span class="lack">%s %s</span>' % (ic("alert"), warn)
    elif sent:
        left3 = '<span class="sent">%s Đã gửi %s</span>' % (ic("check"), sent)
    else:
        left3 = addr
    return lrow(title, price, sp, left3, st, img, '<span class="score">Hợp %d</span>' % score, soon=soon, pick=on)


def matches_page(selected):
    picks = [True, False, True, False, False, False] if selected else [False] * 6
    head = ('<div class="grp" style="margin-top:4px"><a class="cr who">%s<span class="cr__b">'
            '<span class="ln ln1"><span>Chị Lan</span><span class="ln2">Hồ sơ</span></span>'
            '<span class="ln ln2"><span>2PN · Mỹ An · tới 18tr · nuôi mèo</span></span></span>%s</a></div>'
            % (av("L", "orange", "av--l"), CHEV))
    body = (hdr("Căn hợp với Chị Lan") + head
            + sec("6 căn hợp · hợp nhất trước", '<span>%s</span>' % ("Đã chọn 2" if selected else ""))
            + '<div class="grp">%s</div>' % "".join(mrow(t, p) for t, p in zip(M, picks))
            + ('' if selected else '<p class="hint">Chạm ô tròn để chọn nhiều căn, gửi chung một tin.</p>'))
    bar = ('<button class="btn btn--p">%s Gửi 2 căn cho Chị Lan</button>' % ic("send")) if selected else None
    return body, bar


# ---------------- Chi tiết căn ----------------
def fact(icon, val, label):
    return '<div class="fact">%s<b>%s</b><small>%s</small></div>' % (ic(icon), val, label)


def contact(label, phone, quiet):
    return ('<div class="r" style="--sep:14px"><span class="r__t"><span class="c-l">%s</span><span class="mono c-n">%s</span></span>'
            '<button class="call%s" aria-label="Gọi %s"><i>%s</i></button></div>'
            % (label, phone, " call--q" if quiet else "", label.lower(), ic("phone")))


def detail_page(free):
    # Free cũng xem được khách hợp (quyết định gói 30/10; máy chủ: gate auto_match = free), nên Free và Premium giống nhau ở dòng này.
    if True:
        pass
    if True:
        match = ('<a class="r">%s<span class="r__t"><b>Khách hợp với căn này</b><small>Lan hợp 92 · Minh hợp 85</small></span>'
                 '<span class="r__v">7 khách</span>%s</a>' % (ic("users"), CHEV))
    body = (hdr("Chi tiết căn")
            + '<section class="hero"><img src="%sp1.jpg" alt=""><span class="chipx chipx--tl">Điểm AI 60</span><span class="chipx chipx--br">1/8</span></section>' % IMG
            + '<div class="dh"><div class="dp"><span class="num">21tr</span><small>/tháng</small><span class="pill pill--soon">Trống từ 15/11</span></div>'
              '<p class="dt">HĐ tối thiểu 6 tháng · Điện 3.500đ/kWh · Phí QL 200k</p>'
              '<h1 class="dn">2PN · Hiyori Garden Tower</h1><p class="da">Võ Nguyên Giáp, Mỹ An, Ngũ Hành Sơn</p>'
              '<span class="mk">%s Thấp hơn 12%% so với trung bình khu vực</span></div>' % ic("chart")
            + '<div class="facts">%s%s%s%s</div>' % (fact("bed", "2", "Phòng ngủ"), fact("bath2", "2", "Phòng tắm"),
                                                     fact("area", "65 m²", "Diện tích"), fact("sofa", "Đầy đủ", "Nội thất"))
            + '<div class="grp" style="margin-top:12px">%s%s</div>' % (contact("Chủ nhà", "0912 345 678", False),
                                                                      contact("Số trong tin", "0905 123 456", True))
            + '<div class="grp" style="margin-top:12px">%s%s%s</div>' % (
                match, row("edit", "Sửa thông tin", val="Thiếu 3 mục", vcls="attn"), row("doc", "Bài đăng", val="Tiếng Việt, English"))
            + sec("Hoạt động").replace('class="sec"', 'class="sec sec--gap"') + '<div class="grp">%s</div>' % row("send", "Đã gửi 5 lần", "12 lượt xem trang · 1 lịch hẹn")
            + sec("Thông tin thêm") + '<div class="grp kv">%s</div>' % "".join(
                '<div class="r" style="--sep:14px"><span class="r__t"><b>%s</b></span><span class="r__v%s">%s</span></div>' % x for x in [
                    ("Loại hình", "", "Căn hộ"), ("Tầng", " q", "Chưa rõ"), ("Thú cưng", " q", "Chưa rõ"),
                    ("Tiền cọc", " q", "Chưa rõ"), ("Tiền nước", "", "100.000đ/người")]))
    bar = ('<button class="btn btn--t">%s Hẹn xem</button><button class="btn btn--p">%s Gửi cho khách</button>'
           % (ic("calplus"), ic("send")))
    return body, bar


pages = {
    "home.html": page("Trang chính - thiết kế lại", home),
    "list.html": page("Quản lý căn - thiết kế lại", lst),
    "matches.html": page("Căn hợp với khách - thiết kế lại", *matches_page(False)),
    "matches-selected.html": page("Căn hợp, đã chọn 2 - thiết kế lại", *matches_page(True)),
    "detail.html": page("Chi tiết căn - thiết kế lại", *detail_page(False)),
    "detail-free.html": page("Chi tiết căn Free - thiết kế lại", *detail_page(True)),
}
for fn, html in pages.items():
    open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n").write(html)
print("built", list(pages))
