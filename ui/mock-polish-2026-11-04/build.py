"""Sinh 5 mẫu HTML tĩnh (detail, list, home, home-quiet, home-b). Không có mã màu trong đầu ra."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))

P = {  # đường dẫn path của icon nét (viewBox 24)
 "phone": "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z",
 "share": "M12 15V3M8 7l4-4 4 4M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7",
 "calplus": "M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM3 10h18M8 3v4M16 3v4M12 13v5M9.5 15.5h5",
 "cal": "M5 5h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2zM3 10h18M8 3v4M16 3v4",
 "search": "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
 "filter": "M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M6 14v6",
 "plus": "M12 5v14M5 12h14",
 "chev": "M9 6l6 6-6 6",
 "bed": "M3 18V7M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5",
 "bath": "M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4v-3zM6 12V6a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2",
 "area": "M4 4h6M4 4v6M20 20h-6M20 20v-6M4 4l16 16",
 "sofa": "M5 11V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3M3 13a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3v-5zM6 18v2M18 18v2",
 "stairs": "M4 20h4v-4h4v-4h4V8h4",
 "paw": "M12 14c-2.5 0-4.5 2-4.5 3.5S9 20 12 20s4.5-1 4.5-2.5S14.5 14 12 14zM6 10.5h.01M10 7h.01M14 7h.01M18 10.5h.01",
 "chart": "M4 20V10M10 20V4M16 20v-7M22 20H2",
 "building": "M5 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16M17 9h2a2 2 0 0 1 2 2v10M3 21h18M9 8h4M9 12h4M9 16h4",
 "users": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.5a3.5 3.5 0 0 1 0 6.5M18 14a6 6 0 0 1 3.5 6",
 "user": "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 21a7.5 7.5 0 0 1 15 0",
 "gear": "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 3v2.5M12 18.5V21M3 12h2.5M18.5 12H21M5.6 5.6l1.8 1.8M16.6 16.6l1.8 1.8M5.6 18.4l1.8-1.8M16.6 7.4l1.8-1.8",
 "clock": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
 "alert": "M12 4l9 16H3L12 4zM12 10v4M12 17h.01",
 "check": "M5 12l5 5 9-10",
 "chat": "M4 5h16v11H9l-5 4V5z",
 "doc": "M7 3h7l5 5v13H7V3zM14 3v5h5M10 13h6M10 17h6",
 "camera": "M4 8h3l2-3h6l2 3h3v11H4V8zM12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z",
}
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    '<symbol id="i-%s" viewBox="0 0 24 24"><path d="%s"/></symbol>' % (k, v) for k, v in P.items()) + '</defs></svg>'

def ic(n, extra=""):
    return '<svg class="ic%s" aria-hidden="true"><use href="#i-%s"/></svg>' % (extra, n)

def page(title, body, bar=False):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n</head>\n<body%s>\n%s\n%s\n</body>\n</html>\n'
            % (title, ' class="has-bar"' if bar else "", SPRITE, body))

def hdr(t):
    return '<header class="hdr"><span>%s</span></header>' % t

# ---------------- Chi tiết ----------------
def stat(tone, icon, val, label, na=False):
    return ('<div class="stat"><span class="stat__ic t-%s">%s</span><b%s>%s</b><small>%s</small></div>'
            % (tone, ic(icon), ' class="na"' if na else "", val, label))

kv = [("Loại hình", "Căn hộ"), ("Thuê tối thiểu", "6 tháng"), ("Tiền điện", "3.500đ/kWh"),
      ("Tiền nước", "100.000đ/người"), ("Phí quản lý", "200.000đ/tháng"), ("Hướng ban công", "Đông Nam"),
      ("Người nước ngoài", "Được")]
detail = (hdr("2PN · Hiyori Garden Tower") + """
<section class="hero"><img src="img/p1.jpg" alt="">
<span class="hero__st"><i class="dot"></i>Còn trống</span><span class="hero__ai">AI 60</span><span class="hero__n">1/8</span></section>
<div class="d-head"><h1 class="d-name">2PN · Hiyori Garden Tower</h1>
<p class="d-addr">Võ Nguyên Giáp, Mỹ An, Ngũ Hành Sơn</p>
<div class="d-price"><span class="num">21tr</span><small>/tháng</small><span class="avail">Trống từ 15/11</span></div></div>
<section class="contact"><span class="avatar">%s</span><div class="contact__t"><small>Số liên hệ chủ nhà</small><span class="mono">0905 123 456</span></div>
<button class="call" aria-label="Gọi">%s</button></section>
<a class="miss"><span>Thiếu 3 mục: Tầng, Tiền cọc, Thú cưng</span><b style="font-weight:600;color:inherit"></b></a>
<h2 class="h2">Thông số</h2>
<div class="stats">%s%s%s%s%s%s</div>
<h2 class="h2">Thông tin thêm</h2>
<div class="grp">%s<div class="kv"><span>12 mục chưa có</span><a>Bổ sung ›</a></div></div>
<div class="bar"><button class="btn btn--p">Gửi cho khách</button><button class="btn btn--s">Đặt lịch xem</button></div>
""" % (ic("user"), ic("phone"),
       stat("blue", "bed", "2PN", "Phòng ngủ"), stat("teal", "bath", "2 WC", "Phòng tắm"),
       stat("purple", "area", "65 m²", "Diện tích"), stat("orange", "sofa", "Đầy đủ", "Nội thất"),
       stat("green", "stairs", "Chưa rõ", "Tầng", True), stat("red", "paw", "Chưa rõ", "Thú cưng", True),
       "".join('<div class="kv"><span>%s</span><b>%s</b></div>' % x for x in kv)))
# banner: thêm "Bổ sung ›" thật sự
detail = detail.replace('<b style="font-weight:600;color:inherit"></b></a>', '<b class="more">Bổ sung ›</b></a>')

# ---------------- Danh sách ----------------
def card(name, price, spec, addr, st, stcls, img, lack=None, rented=False):
    image = ('<img class="card__img" src="img/%s.jpg" alt="">' % img if img else
             '<div class="card__img card__none">%s<span>Ảnh</span></div>' % ic("camera"))
    return ('<article class="card%s"><div class="card__main">%s<div class="card__body">'
            '<div class="card__name">%s</div><div class="card__price">%s</div><div class="card__spec">%s</div>'
            '<div class="card__addr">%s</div></div></div>'
            '<div class="card__foot"><span class="st %s"><i class="dot %s"></i>%s</span>%s'
            '<span class="card__acts"><button class="tap" aria-label="Gọi">%s</button><button class="tap" aria-label="Chia sẻ">%s</button><button class="tap" aria-label="Đặt lịch">%s</button></span></div></article>'
            % (" card--rented" if rented else "", image, name, price, spec, addr, stcls,
               {"": "", "st--soon": "dot--soon", "st--rented": "dot--rented"}[stcls], st,
               ('<span class="lack">Thiếu %d</span>' % lack) if lack else "", ic("phone"), ic("share"), ic("calplus")))

cards = "".join([
    card("2PN · Hiyori Garden Tower", "21tr", "2PN · 2WC · 65 m²", "Võ Nguyên Giáp, Ngũ Hành Sơn", "Trống ngay", "", "p1", 3),
    card("Studio · Nguyễn Xuân Khoát", "6,5tr", "Studio · 1WC", "Nguyễn Xuân Khoát, Ngũ Hành Sơn", "Trống từ 15/11", "st--soon", "p2", 4),
    card("1PN · Khuê Mỹ Đông 3", "12,5tr", "1PN · 45 m²", "Khuê Mỹ Đông 3, Ngũ Hành Sơn", "Trống ngay", "", "p3", 1),
    card("Villa 4PN", "60tr", "4PN", "Chưa có địa chỉ", "Trống ngay", "", None, 6),
    card("1PN · An Thượng 4", "9tr", "1PN · 1WC · 35 m²", "An Thượng 4, Ngũ Hành Sơn", "Đã thuê", "st--rented", "p5", None, True),
    card("2PN · Mỹ Khê Riverside", "15tr", "2PN · 2WC · 55 m²", "Hồ Nghinh, Sơn Trà", "Trống từ 01/12", "st--soon", "p4"),
])
lst = (hdr("Căn hộ") + """
<div class="l-top"><button class="sc">%s Trang đã chia sẻ</button><button class="sc">%s Bài đăng sẵn</button></div>
<div class="l-top"><div class="search">%s Tìm theo tên, khu</div><button class="sqr" aria-label="Lọc">%s</button><button class="pick">Chọn để gửi</button></div>
<div class="chips"><span class="chip">Còn trống</span><span class="chip">Nuôi thú cưng</span><span class="chip">Đã thuê</span></div>
<div class="l-count"><span class="num">291 căn</span><button class="add">%s Thêm căn</button></div>
%s
""" % (ic("share"), ic("doc"), ic("search"), ic("filter"), ic("plus"), cards))

# ---------------- Trang chính ----------------
def row(icon, title, sub="", val="", num=False):
    return ('<a class="row">%s<span class="row__t"><b>%s</b>%s</span>%s%s</a>'
            % (ic(icon), title, ('<small>%s</small>' % sub) if sub else "",
               ('<span class="row__val%s">%s</span>' % (" num" if num else "", val)) if val else "", ic("chev", " chev")))

greet = ('<div class="greet"><span class="avatar">R</span><div><b>Chào RID</b><small>Thứ Năm, 05/11 · Gói Premium</small></div></div>')
KPI = ('<div class="kpis"><div class="kpi"><span class="num">187</span><span>Căn đang đăng</span></div>'
       '<div class="kpi"><span class="num">12</span><span>Khách đang tìm</span></div>'
       '<div class="kpi"><span class="num">4</span><span>Lịch xem tuần này</span></div></div>')
today_rows = (row("cal", "Xem căn Hiyori", "Anh Minh", "14:30", True) + row("clock", "3 căn đăng quá 30 ngày", "Cần xác nhận còn trống", "3", True)
              + row("chat", "Chị Lan chờ phản hồi", "Yêu cầu 2PN, Mỹ An", "2 ngày", True))
quiet_row = ('<a class="row row--quiet">%s<span class="row__t"><b>Hôm nay chưa có việc cần xử lý.</b></span></a>' % ic("check"))
nav = (row("chart", "Dashboard") + row("building", "Quản lý căn", "", "291") + row("users", "Quản lý khách", "", "12 khách")
       + row("user", "Hồ sơ", "", "Premium") + row("gear", "Cài đặt"))

def home(today, kpi=False, sub=False):
    return (greet + (KPI if kpi else "") + '<div class="sec"><span>Hôm nay</span>%s</div><div class="grp">%s</div>'
            % ('<a>Xem tất cả</a>' if not sub else "", today)
            + '<div class="sec"><span>Điều hướng</span></div><div class="grp">%s</div>' % nav)

pages = {
    "detail.html": page("Chi tiết căn - mẫu", detail, bar=True),
    "list.html": page("Danh sách căn - mẫu", lst),
    "home.html": page("Trang chính - mẫu", home(today_rows)),
    "home-quiet.html": page("Trang chính, không có việc - mẫu", home(quiet_row, sub=True)),
    "home-b.html": page("Trang chính, đổi khung - mẫu", home(today_rows, kpi=True)),
}
for fn, html in pages.items():
    open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n").write(html)
print("built", list(pages))
