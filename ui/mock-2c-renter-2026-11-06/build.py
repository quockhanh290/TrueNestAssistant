"""Mẫu HTML tĩnh 2C (khách thuê) 06/11/2026. Màu chỉ qua token, không có mã màu trong đầu ra."""
import os
from icons import P

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "../mock-polish-2026-11-04/img/"
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    '<symbol id="i-%s" viewBox="0 0 24 24"><path d="%s"/></symbol>' % (k, v) for k, v in P.items()) + '</defs></svg>'
SCHEME_JS = ('<script>var m=/scheme=(light|dark)/.exec(location.search);'
             'if(m)document.documentElement.setAttribute("data-scheme",m[1]);</script>')


def ic(n, cls=""):
    return '<svg class="ic%s" aria-hidden="true"><use href="#i-%s"/></svg>' % ((" " + cls) if cls else "", n)


CHEV = ic("chev", "chev")


def page(title, body, bar=None, extra=""):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n%s\n</head>\n<body%s>\n%s\n%s%s%s\n</body>\n</html>\n'
            % (title, SCHEME_JS, ' class="has-bar"' if bar else "", SPRITE, body, extra,
               ('\n<div class="bar">%s</div>' % bar) if bar else ""))


def hdr(t):
    return '<header class="hdr">%s</header>' % t


def sec(left, right=""):
    return '<div class="sec"><span>%s</span>%s</div>' % (left, right)


def row(icon, title, sub="", val="", href="#", sep=None):
    lead = ic(icon) if icon else ""
    st = ' style="--sep:%s"' % sep if sep else ""
    return ('<a class="r%s" href="%s"%s>%s<span class="r__t"><b>%s</b>%s</span>%s%s</a>'
            % (" r--two" if sub else "", href, st, lead, title, ('<small>%s</small>' % sub) if sub else "",
               ('<span class="r__v">%s</span>' % val) if val else "", CHEV))


def trow(lead, title, sub, cls=""):
    return ('<a class="r r--two" href="#" style="--sep:70px"><span class="tm %s">%s</span>'
            '<span class="r__t"><b>%s</b><small>%s</small></span>%s</a>' % (cls, lead, title, sub, CHEV))


def av(letter, tone):
    return '<span class="av av-%s">%s</span>' % (tone, letter)


# ======================= 1. Trang chính /me =======================
def nav_group(has_all=True):
    if has_all:
        rows = (row("doc", "Đề xuất", val='<span class="bd">2 mới</span>', href="offers.html")
                + row("cal", "Lịch xem", val="2 buổi")
                + row("edit", "Yêu cầu của tôi", "2PN · Sơn Trà · tới 18tr", val="Đang tìm")
                + row("box", "Kho", val="4 căn khớp")
                + row("shield", "Riêng tư &amp; hồ sơ", href="privacy.html"))
    else:
        rows = (row("edit", "Yêu cầu của tôi", val="Chưa có")
                + row("shield", "Riêng tư &amp; hồ sơ", href="privacy.html"))
    return '<div class="grp">%s</div>' % rows


me = (hdr("TrueNest")
      + sec("Hôm nay", "<span>Thứ Sáu, 06/11</span>")
      + '<div class="grp">%s%s%s</div>' % (
          trow("14:30", "Xem 2 căn hôm nay", "Hiyori Garden, Mỹ Khê · đã chốt giờ"),
          trow(ic("chat"), "Căn hôm qua thấy thế nào?", "Khuê Mỹ Đông 3 · xem lúc 16:00", "tm--w"),
          trow(ic("doc"), "2 đề xuất mới chưa xem", "5 căn của 3 môi giới", "tm--a"))
      + '<div class="sec"></div>' + nav_group())

me_empty = (hdr("TrueNest")
            + sec("Hôm nay")
            + '<div class="empty"><div class="ico">%s</div><h2>Bạn chưa có yêu cầu nào</h2>'
              '<p>Nhắn cho bot số phòng, khu vực và ngân sách bạn cần. Đề xuất và lịch xem sẽ hiện ở đây.</p>'
              '<button class="btn btn--p">%s Mở bot để tạo yêu cầu</button></div>' % (ic("home"), ic("send"))
            + '<div class="sec"></div>' + nav_group(False))


def skel_row(lead="a"):
    return '<div class="skr"><span class="sk %s"></span><div><div class="sk b"></div><div class="sk c"></div></div></div>' % lead


def skel_nav():
    return '<div class="skr"><span class="sk n"></span><div><div class="sk b" style="width:45%"></div></div><span class="sk v"></span></div>'


me_load = (hdr("TrueNest")
           + sec("Hôm nay")
           + '<div class="grp" role="status" aria-busy="true">%s%s%s</div>' % (skel_row(), skel_row(), skel_row())
           + '<div class="sec"></div><div class="grp" aria-busy="true">%s</div>' % (skel_nav() * 5))

# ======================= 2. Đề xuất =======================
def spec(parts):
    out = []
    for kind, t in parts:
        out.append('<span class="sp">%s%s</span>' % (ic(kind) if kind else "", t))
    return "".join(out)


def home_card(title, price, sp, soon, img, area, broker, fit, short=False):
    thumb = '<img class="th" src="%s%s.jpg" alt="">' % (IMG, img)
    stc = "st st--soon" if soon else "st"
    stt = soon or "Trống ngay"
    card = ('<a class="cr" href="#">%s<span class="cr__b">'
            '<span class="ln ln1"><span>%s</span><span class="pr">%s</span></span>'
            '<span class="ln ln2"><span>%s</span><span class="%s">%s</span></span>'
            '<span class="ln ln3"><span>%s · %s</span><span class="score">Khớp %s/5</span></span></span></a>'
            % (thumb, title, price, spec(sp), stc, stt, area, broker, fit))
    acts = ('<div class="acts"><button aria-pressed="%s">%s %s</button><button>%s Bỏ qua</button></div>'
            % ("true" if short else "false", ic("bookmark"), "Đã shortlist" if short else "Shortlist", ic("x")))
    return '<div class="hm">%s%s</div>' % (card, acts)


HOMES = [
    ("2PN · Phạm Văn Đồng", "18tr", [("bed", "2"), ("bath2", "2"), ("area", "60 m²")], None, "p3", "Sơn Trà", "MG Tuấn", "5", True),
    ("2PN · Mỹ Khê Riverside", "15tr", [("bed", "2"), ("bath2", "2"), ("area", "55 m²")], "Trống 01/12", "p4", "Sơn Trà", "MG Hà", "4", True),
    ("2PN · Hồ Nghinh", "16,5tr", [("bed", "2"), ("bath2", "2"), ("area", "58 m²")], None, "p1", "Sơn Trà", "MG Tuấn", "4", False),
    ("1PN · An Thượng 4", "12tr", [("bed", "1"), ("bath2", "1"), ("area", "42 m²")], "Trống 15/11", "p5", "Ngũ Hành Sơn", "MG Long", "3", False),
]


def chips(filtered=True):
    return ('<div class="chips"><button class="chip" aria-pressed="%s">%s Khu vực: Sơn Trà %s</button>'
            '<button class="chip" aria-pressed="%s">%s Giá tới 18tr %s</button></div>'
            % ("true" if filtered else "false", ic("filter"), ic("down"), "true" if filtered else "false", ic("filter"), ic("down")))


def offers_body():
    return (hdr("Đề xuất")
            + '<div class="cnt" style="padding-top:2px"><span>4 căn · 2 shortlist</span><span>Khớp nhất trước</span></div>'
            + chips()
            + '<div style="margin:10px 16px 0">%s</div>' % "".join(home_card(*h[:8], short=h[8]) for h in HOMES)
            + '<div class="skipped"><span>Đã bỏ qua 1 căn</span><a href="#">Hoàn tác</a></div>')


offers_bar = '<button class="btn btn--p">%s Đặt lịch xem 2 căn</button>' % ic("cal")

offers = page("Đề xuất", offers_body(), offers_bar)

sheet = ('<div class="dim"></div><div class="sheet" role="dialog" aria-label="Lọc đề xuất"><h2>Lọc đề xuất</h2>'
         '<h3>Khu vực</h3><div class="wrap"><button class="chip" aria-pressed="false">Tất cả</button>'
         '<button class="chip" aria-pressed="true">Sơn Trà</button><button class="chip" aria-pressed="false">Ngũ Hành Sơn</button>'
         '<button class="chip" aria-pressed="false">Hải Châu</button></div>'
         '<h3>Giá mỗi tháng</h3><div class="rng"><span>Từ 0</span><span>Tới 18tr</span></div>'
         '<div class="track"><i></i><b></b></div>'
         '<div class="row2"><button class="btn btn--t">Xoá lọc</button><button class="btn btn--p">Xem 3 căn</button></div></div>')
offers_filter = page("Đề xuất, lọc", offers_body(), None, extra="\n" + sheet)

# ======================= 3. Riêng tư & hồ sơ =======================
stack = ('<span class="stack">%s%s%s</span>' % (av("T", "blue"), av("H", "orange"), av("L", "teal")))
privacy = (hdr("Riêng tư &amp; hồ sơ")
           + '<div class="note"><span class="ico">%s</span><div><b>3 môi giới đã nhận liên hệ</b>'
             '<p>Số 0905 *** 456 chỉ mở cho môi giới đã chốt giờ xem với bạn. Chưa chốt thì họ không thấy.</p></div></div>' % ic("lock")
           + sec("Quyền riêng tư")
           + '<div class="grp"><a class="r r--two" href="#" style="--sep:70px">%s<span class="r__t"><b>Ai giữ số của tôi</b>'
             '<small>Tuấn, Hà, Long · mới nhất 03/11</small></span>%s</a></div>' % (stack, CHEV)
           + sec("Hồ sơ")
           + '<div class="grp">%s%s</div>' % (
               row("bookmark", "Căn đã giữ", "Căn bạn thích, giữ lại xem sau", val="2 căn", href="#"),
               row("history", "Lịch sử căn đã xem", "Kèm ghi chú sau mỗi buổi xem", val="6 căn", href="#"))
           + '<p class="hint">Huỷ lịch hẹn không thu hồi liên hệ đã mở. Danh sách này chỉ để bạn xem, không cần làm gì.</p>')

pages = {
    "me.html": page("Trang chính khách", me),
    "me-empty.html": page("Trang chính khách, rỗng", me_empty),
    "me-loading.html": page("Trang chính khách, đang tải", me_load),
    "offers.html": offers,
    "offers-filter.html": offers_filter,
    "privacy.html": page("Riêng tư và hồ sơ", privacy),
}
for fn, html in pages.items():
    open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n").write(html)
print("built", list(pages))

# ======================= index.html =======================
def card(fn, title, q, shot):
    return ('<a class="ix" href="%s"><img src="shots/%s-light-first.png" alt=""><img src="shots/%s-dark-first.png" alt="">'
            '<b>%s</b><small>%s</small><small>Mở: %s?scheme=light hoặc ?scheme=dark</small></a>' % (fn, shot, shot, title, q, fn))


T = [
    ("Xem đề xuất mới", "1 (dòng Hôm nay hoặc dòng Đề xuất)", "1 (nút trong tin)", "đạt"),
    ("Shortlist / Bỏ qua một căn", "1 + chạm nút trên thẻ", "1 + chạm nút trên thẻ", "đạt, nút là thao tác trong màn"),
    ("Lọc đề xuất theo khu, giá", "1 + chạm chip", "1 + chạm chip", "đạt"),
    ("Đặt lịch xem", "2 (Đề xuất, nút đáy)", "2 (Đề xuất, nút đáy)", "đạt; dòng Lịch xem cũng 1 chạm tới màn Lịch"),
    ("Xem lịch / huỷ lịch", "1 (Lịch xem)", "1 (nút gói trước buổi xem)", "đạt"),
    ("Trả lời hỏi sau buổi xem", "1 (dòng Hôm nay)", "1 (nút trong tin)", "đạt"),
    ("Sửa yêu cầu", "1 (Yêu cầu của tôi)", "1 (nút Sửa yêu cầu)", "đạt"),
    ("Xin xem căn trong Kho", "1 tới Kho, +2 trong màn", "1", "3 chạm là ngoại lệ KHO đã ghi ở docs/design/navigation"),
    ("Xem ai giữ số của tôi", "2 (Riêng tư &amp; hồ sơ, Ai giữ số)", "1 (nút Ai đã nhận liên hệ)", "đạt"),
    ("Xem căn đã giữ", "2 (Riêng tư &amp; hồ sơ, Căn đã giữ)", "chưa có nút trong tin", "đạt"),
    ("Xem lịch sử căn đã xem", "2 (Riêng tư &amp; hồ sơ, Lịch sử)", "-", "đạt"),
]
trs = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % t for t in T)
index = ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
         '<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Mẫu 2C khách thuê 06/11/2026</title>\n'
         '<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n<link rel="stylesheet" href="mock.css">\n'
         '<style>body{width:auto;max-width:980px;padding:16px}h1{font:600 22px/30px var(--f-body);margin:8px 0}'
         'h2{font:600 17px/24px var(--f-body);margin:24px 0 8px}p,li,td,th{font:400 14px/20px var(--f-body)}li{margin:4px 0 4px 18px}'
         '.gr{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}'
         '.ix{display:grid;grid-template-columns:1fr 1fr;gap:6px;background:var(--c-surface);border-radius:12px;padding:10px}'
         '.ix img{width:100%%;border-radius:8px}.ix b,.ix small{grid-column:1/3;font:500 14px/20px var(--f-body)}'
         '.ix small{font-weight:400;color:var(--c-muted);font-size:12px}'
         'table{border-collapse:collapse;width:100%%;background:var(--c-surface);border-radius:12px;overflow:hidden}'
         'th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--c-border);vertical-align:top}th{color:var(--c-muted);font-weight:500}'
         '</style>\n%s\n</head>\n<body>\n<h1>Mẫu 2C: mini app khách thuê (06/11/2026)</h1>\n'
         '<p>Mẫu HTML tĩnh để chủ dự án duyệt trước khi code. Khổ 390px, sáng và tối, màu và phông chỉ qua tokens.css và v2/fonts. Câu chữ lấy từ renter_text.py (bản vi).</p>\n'
         '<h2>Màn và trạng thái</h2><div class="gr">%s%s%s%s%s%s</div>\n'
         '<h2>Ghi chú điều hướng</h2><ul>'
         '<li>Nút trong tin bot mở thẳng trang con (/offers, /schedule, /debrief...). BackButton của Telegram đưa về /me (mẫu không vẽ nút Back, Telegram vẽ).</li>'
         '<li>/me là trang chính, không có tab dưới, không nút nổi. Trang chính không có nút đáy; nút thêm nằm trong nội dung (trạng thái rỗng).</li>'
         '<li>Nút đáy tự vẽ chỉ có ở Đề xuất, hiện khi đã shortlist ít nhất một căn: "Đặt lịch xem N căn" (btn_schedule_n).</li>'
         '<li>Hôm nay tối đa 3 dòng, thứ tự: buổi xem sắp tới, việc chờ khách, đề xuất mới. Dòng Kho chỉ hiện khi kho có căn khớp.</li></ul>\n'
         '<h2>Đếm chạm từ /me (tính tới màn bắt đầu hành động)</h2>'
         '<table><tr><th>Hành động</th><th>Từ /me</th><th>Từ tin bot</th><th>Kết luận</th></tr>%s</table>\n'
         '<h2>Điểm còn phân vân</h2><ol>'
         '<li>Hàng nút Shortlist / Bỏ qua dưới mỗi căn trái với luật 05/11 "dòng danh sách không có hàng nút" của môi giới. Mẫu theo yêu cầu 06/11 (Bỏ qua cạnh Shortlist); phương án gọn hơn là hai nút icon nằm cạnh giá nhưng vùng bấm 44px sẽ chen vào chữ.</li>'
         '<li>Trạng thái rỗng chỉ còn 2 dòng điều hướng (Yêu cầu của tôi, Riêng tư &amp; hồ sơ). Cần chốt có ẩn Đề xuất, Lịch xem hay hiện mờ.</li>'
         '<li>Nút "Mở bot để tạo yêu cầu" trong trạng thái rỗng: cần xem khách vào mini app mà chưa có yêu cầu có thực sự xảy ra không.</li>'
         '<li>Màn Đề xuất mẫu hiện danh sách căn phẳng, trong khi trang hiện tại nhóm theo môi giới và có chế độ So sánh. Cần chốt giữ nhóm theo môi giới hay phẳng.</li>'
         '<li>Lọc giá dùng thanh trượt một đầu (tới X). Chưa rõ dữ liệu giá đủ để chia khoảng, và mỗi vòng chỉ tối đa 5 căn nên lọc có thể ít tác dụng (nháp bản đồ 2C mục 8 từng đề xuất để sau).</li>'
         '<li>Bỏ qua: mẫu có dòng "Đã bỏ qua 1 căn, Hoàn tác". Chưa rõ bỏ qua có báo môi giới, có tính vào số căn đã nhận của vòng không.</li>'
         '<li>Chip lọc cao 36px theo chuẩn chip của tokens (--chip-h), dưới 44px của vùng bấm; cần chốt giữ 36 hay nâng 44.</li>'
         '<li>"Ai giữ số của tôi" ở Riêng tư chỉ hiện tên môi giới (MG Tuấn). Cần xác nhận khách được thấy tên thật hay tên gọi.</li></ol>\n'
         '</body>\n</html>\n'
         % (SCHEME_JS, card("me.html", "Trang chính /me", "Hôm nay tôi cần làm gì?", "me"),
            card("me-empty.html", "/me, rỗng", "Chưa có yêu cầu", "me-empty"),
            card("me-loading.html", "/me, đang tải", "Khung chờ", "me-loading"),
            card("offers.html", "Đề xuất", "Căn nào hợp, giữ hay bỏ?", "offers"),
            card("offers-filter.html", "Đề xuất, bảng lọc", "Lọc theo khu và giá", "offers-filter"),
            card("privacy.html", "Riêng tư &amp; hồ sơ", "Ai đang giữ số của tôi?", "privacy"), trs))
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n").write(index)
