"""Hướng A: ưu tiên việc hôm nay (detail, list, home)."""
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
            '<title>%s</title>\n<link rel="stylesheet" href="../../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n</head>\n<body%s>\n%s\n%s\n</body>\n</html>\n'
            % (title, ' class="has-bar"' if bar else "", SPRITE, body))

def hdr(t):
    return '<header class="hdr"><span>%s</span></header>' % t

IMG = "../../mock-polish-2026-11-04/img/"

def stat(tone, icon, val, label, na=False):
    return ('<div class="stat"><span class="stat__ic t-%s">%s</span><b%s>%s</b><small>%s</small></div>'
            % (tone, ic(icon), ' class="na"' if na else "", val, label))

def trow(icon, tone, title, sub, act=""):
    return ('<div class="trow"><span class="stat__ic t-%s">%s</span><span class="trow__t"><b>%s</b><small>%s</small></span>%s</div>'
            % (tone, ic(icon), title, sub, act))

# ---------------- Chi tiết ----------------
kv = [("Loại hình", "Căn hộ"), ("Thuê tối thiểu", "6 tháng"), ("Tiền điện", "3.500đ/kWh"),
      ("Tiền nước", "100.000đ/người"), ("Phí quản lý", "200.000đ/tháng"), ("Hướng ban công", "Đông Nam"),
      ("Người nước ngoài", "Được")]
detail = (hdr("2PN · Hiyori Garden Tower") + """
<div class="d-head"><div class="d-top"><span class="st"><i class="dot"></i>Còn trống</span><span class="d-ai mono">AI 60</span></div>
<h1 class="d-name">2PN · Hiyori Garden Tower</h1>
<p class="d-addr">Võ Nguyên Giáp, Mỹ An, Ngũ Hành Sơn</p>
<div class="d-price"><span class="num">21tr</span><small>/tháng</small><span class="avail">Trống từ 15/11</span></div></div>
<section class="contact"><span class="avatar">%s</span><div class="contact__t"><small>Số liên hệ chủ nhà</small><span class="mono">0905 123 456</span></div>
<button class="call" aria-label="Gọi">%s</button></section>
<h2 class="h2">Việc của căn này</h2>
<div class="grp">%s%s%s</div>
<div class="strip"><div class="strip__i"><img src="IMG1" alt=""><span class="strip__n mono">1/8</span></div><div class="strip__i"><img src="IMG2" alt=""></div><div class="strip__i"><img src="IMG3" alt=""></div><div class="strip__i"><img src="IMG4" alt=""></div></div>
<h2 class="h2">Thông số</h2>
<div class="stats">%s%s%s%s%s%s</div>
<h2 class="h2">Thông tin thêm</h2>
<div class="grp">%s<div class="kv"><span>12 mục chưa có</span><a>Bổ sung ›</a></div></div>
<div class="bar"><button class="btn btn--p">Gửi cho khách</button><button class="btn btn--s">Đặt lịch xem</button></div>
""" % (ic("user"), ic("phone"),
       trow("cal", "blue", "Lịch xem sắp tới", "Thứ Sáu 06/11 · 14:30 · Anh Minh"),
       trow("chat", "teal", "Khách đã gửi", "Chị Lan, Anh Tuấn · gần nhất 2 ngày trước"),
       trow("alert", "orange", "Còn thiếu 3 mục", "Tầng, Tiền cọc, Thú cưng", '<b class="more">Bổ sung ›</b>'),
       stat("blue", "bed", "2PN", "Phòng ngủ"), stat("teal", "bath", "2 WC", "Phòng tắm"),
       stat("purple", "area", "65 m²", "Diện tích"), stat("orange", "sofa", "Đầy đủ", "Nội thất"),
       stat("green", "stairs", "Chưa rõ", "Tầng", True), stat("red", "paw", "Chưa rõ", "Thú cưng", True),
       "".join('<div class="kv"><span>%s</span><b>%s</b></div>' % x for x in kv)))
for i, n in enumerate(["p1", "p2", "p3", "p4"], 1):
    detail = detail.replace("IMG%d" % i, IMG + n + ".jpg")

# ---------------- Danh sách ----------------
def card(name, price, spec, reason, tone, img):
    image = ('<img class="card__img" src="%s%s.jpg" alt="">' % (IMG, img) if img else
             '<div class="card__img card__none">%s<span>Ảnh</span></div>' % ic("camera"))
    return ('<article class="card"><div class="card__main">%s<div class="card__body">'
            '<div class="card__name">%s</div><div class="card__line"><span class="card__price">%s</span><span class="card__spec">%s</span></div>'
            '<div class="why why--%s"><i class="dot"></i><span>%s</span></div></div>'
            '<button class="tap" aria-label="Gọi">%s</button></div></article>'
            % (image, name, price, spec, tone, reason, ic("phone")))

def grp_h(t, n, tone=""):
    return '<div class="gh%s"><span>%s</span><b class="num">%s</b></div>' % (" gh--" + tone if tone else "", t, n)

lst = (hdr("Căn hộ") + """
<div class="l-top"><div class="search">%s Tìm căn</div><button class="sqr" aria-label="Lọc">%s</button><button class="add">%s Thêm căn</button></div>
""" % (ic("search"), ic("filter"), ic("plus"))
 + grp_h("Cần xử lý", 3, "attn")
 + card("2PN · Hiyori Garden Tower", "21tr", "2PN · 65 m²", "Thiếu tầng, tiền cọc, thú cưng", "attn", "p1")
 + card("Villa 4PN", "60tr", "4PN", "Thiếu ảnh và địa chỉ (6 mục)", "attn", None)
 + card("1PN · Khuê Mỹ Đông 3", "12,5tr", "1PN · 45 m²", "Chưa xác nhận 18 ngày", "attn", "p3")
 + grp_h("Có lịch xem hôm nay", 2, "soon")
 + card("Studio · Nguyễn Xuân Khoát", "6,5tr", "Studio · 1WC", "14:30 · Anh Minh", "soon", "p2")
 + card("2PN · Mỹ Khê Riverside", "15tr", "2PN · 55 m²", "16:00 · Chị Hà", "soon", "p4")
 + grp_h("Đang đăng", 184)
 + card("1PN · An Thượng 4", "9tr", "1PN · 35 m²", "Còn trống · cập nhật 3 ngày", "ok", "p5")
 + '<div class="l-foot"><button class="sc">%s Trang đã chia sẻ</button><button class="sc">%s Bài đăng sẵn</button></div>' % (ic("share"), ic("doc")))

# ---------------- Trang chính ----------------
def tl(time, icon, title, sub, label, aicon, tone):
    return ('<div class="tl"><span class="tl__time num">%s</span><span class="tl__dot t-%s">%s</span><span class="tl__t"><b>%s</b><small>%s</small></span>'
            '<button class="do">%s<span>%s</span></button></div>' % (time, tone, ic(icon), title, sub, ic(aicon), label))

timeline = (tl("14:30", "cal", "Xem Hiyori Garden", "Anh Minh · Đã xác nhận", "Nhắn", "chat", "blue")
          + tl("16:00", "cal", "Xem Mỹ Khê Riverside", "Chị Hà · Chờ xác nhận", "Gọi", "phone", "blue")
          + tl("17:30", "cal", "Xem Studio Khoát", "Anh Tuấn · Đã xác nhận", "Nhắn", "chat", "blue")
          + tl("2 ngày", "chat", "Chị Lan chờ phản hồi", "2PN, Mỹ An · gọi lại", "Gọi", "phone", "orange")
          + tl("4 ngày", "chat", "Anh Bảo hỏi giá", "Studio, Sơn Trà · gọi lại", "Gọi", "phone", "orange")
          + tl("5 căn", "clock", "Căn quá 14 ngày", "Hiyori, Khuê Mỹ Đông 3, +3", "Xác nhận", "check", "red"))

def tile(icon, label):
    return '<a class="tile"><span class="tile__ic">%s</span><b>%s</b></a>' % (ic(icon), label)

home = ("""<div class="sum"><div class="sum__d">Thứ Năm, 05/11 · Gói Premium</div>
<div class="sum__l"><b class="num">3</b> lịch xem · <b class="num">2</b> khách cần gọi lại · <b class="num">5</b> căn cần xác nhận</div></div>
<div class="sec"><span>Hôm nay</span><a>Xem tất cả</a></div><div class="grp tls">%s</div>
<div class="sec"><span>Điều hướng</span></div>
<div class="tiles">%s%s%s%s%s</div>"""
 % (timeline, tile("chart", "Dashboard"), tile("building", "Quản lý căn"), tile("users", "Quản lý khách"), tile("user", "Hồ sơ"), tile("gear", "Cài đặt")))

pages = {
    "detail.html": page("Chi tiết căn - hướng A", detail, bar=True),
    "list.html": page("Danh sách căn - hướng A", lst),
    "home.html": page("Trang chính - hướng A", home),
}
for fn, html in pages.items():
    open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n").write(html)
print("built", list(pages))
