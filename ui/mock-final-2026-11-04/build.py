"""Sinh 5 mau HTML tinh ban ghep cuoi. Khong co ma mau trong dau ra."""
import os, re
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
 "bath2": "M3 12h18v2.5a4.5 4.5 0 0 1-4.5 4.5h-9A4.5 4.5 0 0 1 3 14.5V12zM5.5 12V6.5a2.5 2.5 0 0 1 5 0M6 19l-1 2M18 19l1 2",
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
 "send": "M21 3L3 10.5l7 2.5 2.5 7L21 3zM10 13l11-10",
 "x": "M6 6l12 12M18 6L6 18",
 "camera": "M4 8h3l2-3h6l2 3h3v11H4V8zM12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z",
 "lock": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3",
 "edit": "M4 20h4l10-10-4-4L4 16v4zM13 7l4 4",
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

IMG = "../mock-polish-2026-11-04/img/"

def avatar(letter, tone):
    return '<span class="avatar av-%s">%s</span>' % (tone, letter)

# ---------------- Chi tiết ----------------
def stat(tone, icon, val, label, na=False):
    return ('<div class="stat"><span class="stat__ic t-%s">%s</span><b%s>%s</b><small>%s</small></div>'
            % (tone, ic(icon), ' class="na"' if na else "", val, label))

# min_lease_months, electricity_price/electricity_unit, management_fee nay nằm ở dòng phụ dưới giá, không lặp ở "Thông tin thêm"
kv = [("Loại hình", "Căn hộ"), ("Tiền nước", "100.000đ/người")]

def mrow(letter, tone, name, sub):
    return ('<div class="mrow">%s<span class="mrow__t"><b>%s</b><small>%s</small></span>'
            '<button class="send">%s Gửi</button></div>' % (avatar(letter, tone), name, sub, ic("send")))

# Khối "Khách hợp": get_listing_clients trả id, name, match_score, warning_label, over_budget_note, pet_note, total.
MATCH_HEAD = '<div class="sec sec--tight"><span>Khách hợp với căn này</span>%s</div>'
match = (MATCH_HEAD % '<span class="sec__n">7 khách</span>' + '<div class="grp">%s%s<div class="mmore2"><a>Xem cả 7 %s</a><a>Gửi khách khác %s</a></div></div>'
         % (mrow("L", "orange", "Chị Lan", "Hợp 92"),
            mrow("M", "blue", "Anh Minh", "Hợp 85 · vượt ngân sách 1tr"), ic("chev", " chev"), ic("chev", " chev")))
match_free = (MATCH_HEAD % '' +
              '<div class="grp"><div class="lockbox">%s<b>Ghép khách tự động có trong Premium</b>'
              '<small>Xem khách hợp với căn này ngay trên trang chi tiết.</small>'
              '<button class="send">Xem gói Premium</button></div></div>' % ic("lock"))

MKT = '<span class="mk-chip">%s Thấp hơn 12%% so với trung bình khu vực</span>' % ic("chart")

def detail_page(m, free=False):
    bar = ('<button class="btn btn--p">Gửi cho khách</button>' if free else
           '<button class="btn btn--p">Đặt lịch xem</button>')
    return (hdr("Chi tiết căn") + """
<section class="hero hero--s"><img src="%simg/p1.jpg" alt="">
<span class="hero__ai">Điểm AI 60</span><span class="hero__n">1/8</span></section>
<div class="d-head"><h1 class="d-name">2PN · Hiyori Garden Tower</h1>
<p class="d-addr">Võ Nguyên Giáp, Mỹ An, Ngũ Hành Sơn</p>
<div class="d-price"><span class="num">21tr</span><small>/tháng</small><span class="avail">Trống từ 15/11</span></div>%s
<p class="d-terms">Tối thiểu 6 tháng · Điện 3.500đ/kWh · Phí QL 200k</p></div>
<section class="contact"><div class="crow"><div class="contact__t"><small>Chủ nhà</small><span class="mono">0912 345 678</span></div>
<button class="call" aria-label="Gọi chủ nhà">%s</button></div>
<div class="crow"><div class="contact__t"><small>Số trong tin</small><span class="mono">0905 123 456</span></div>
<button class="call call--l" aria-label="Gọi số trong tin">%s</button></div></section>
<div class="dact"><button>%s Sửa</button><button>%s Bài đăng</button></div>
<a class="miss"><span>Thiếu 3 mục: Tầng, Tiền cọc, Thú cưng</span><b class="more">Bổ sung ›</b></a>
<p class="usage">Đã gửi 5 lần · 12 lượt xem · 1 lịch hẹn</p>
%s
<h2 class="h2">Thông số</h2>
<div class="stats">%s%s%s%s%s%s</div>
<h2 class="h2">Thông tin thêm</h2>
<div class="grp">%s<div class="kv"><span>Còn 14 ô trống</span><a>Bổ sung ›</a></div></div>
<div class="bar">%s</div>
""" % ("", MKT, ic("phone"), ic("phone"), ic("edit"), ic("doc"), m,
       stat("blue", "bed", "2PN", "Phòng ngủ"), stat("teal", "bath", "2 WC", "Phòng tắm"),
       stat("purple", "area", "65 m²", "Diện tích"), stat("orange", "sofa", "Đầy đủ", "Nội thất"),
       stat("green", "stairs", "Chưa rõ", "Tầng", True), stat("red", "paw", "Chưa rõ", "Thú cưng", True),
       "".join('<div class="kv"><span>%s</span><b>%s</b></div>' % x for x in kv), bar)).replace('src="img/p1.jpg"', 'src="' + IMG + 'p1.jpg"')

# ---------------- Danh sách (chép polish) ----------------
def spec_row(spec, lease=None):
    """Dòng thông số có icon: mỗi số đi liền icon của nó (gap 4px), giữa các cặp cách 16px; Studio chỉ là chữ."""
    out = []
    for part in [x.strip() for x in spec.split("·") if x.strip()]:
        m = re.match(r"^(\d+)PN$", part)
        if m: out.append(("bed", m.group(1))); continue
        if part == "Studio": out.append((None, "Studio")); continue
        m = re.match(r"^(\d+)WC$", part)
        if m: out.append(("bath2", m.group(1))); continue
        if part.endswith("m²"): out.append(("area", part)); continue
        raise ValueError(part)
    return '<div class="card__spec">' + "".join(
        '<span class="sp">%s%s</span>' % (ic(i) if i else "", t) for i, t in out) + (('<span class="lease">%s</span>' % lease) if lease else "") + '</div>'

def card(name, price, spec, addr, terms, st, stcls, img, lack=None, rented=False, call="Gọi chủ nhà"):
    image = ('<img class="card__img" src="%s%s.jpg" alt="">' % (IMG, img) if img else
             '<div class="card__img card__none">%s<span>Ảnh</span></div>' % ic("camera"))
    chip = ('<span class="phchip phchip--lack">Thiếu %d</span>' % lack) if lack else ""
    callb = ('<button class="fbtn fbtn--t" aria-label="%s">%s Gọi</button>' % (call, ic("phone"))) if call else ""
    foot = ('<div class="card__foot3">%s<button class="fbtn fbtn--t">%s Gửi</button>'
            '<button class="fbtn fbtn--t">%s Hẹn xem</button></div>' % (callb, ic("share"), ic("calplus")))
    return ('<article class="card card--l card--l2%s"><div class="card__main"><div class="ph">%s%s</div><div class="card__body">'
            '<div class="card__name">%s</div><div class="card__pr"><span class="card__price">%s</span><span class="st %s"><i class="dot %s"></i>%s</span></div>'
            '%s<div class="card__addr">%s</div></div></div>%s</article>'
            % (" card--rented" if rented else "", image, chip, name, price, stcls,
               {"": "", "st--soon": "dot--soon", "st--rented": "dot--rented"}[stcls], st,
               spec_row(spec, terms.split(" · ")[0]), addr, foot))

# Dòng 5 = min_lease_months + furnishing (như ui2.js listingCard). Địa chỉ không lặp tên đường đã có trong tiêu đề.
cards = "".join([
    card("2PN · Hiyori Garden Tower", "21tr", "2PN · 2WC · 65 m²", "Võ Nguyên Giáp, Ngũ Hành Sơn", "HĐ 6 tháng · Đầy đủ nội thất", "Trống ngay", "", "p1", 3),
    card("Studio · Nguyễn Xuân Khoát", "6,5tr", "Studio · 1WC", "Ngũ Hành Sơn", "HĐ 1 năm · Nội thất cơ bản", "Trống từ 15/11", "st--soon", "p2", 4),
    card("1PN · Khuê Mỹ Đông 3", "12,5tr", "1PN · 45 m²", "Ngũ Hành Sơn", "HĐ 1 năm · Đầy đủ nội thất", "Trống ngay", "", "p3", 1, call="Gọi số trong tin"),
    card("Villa 4PN", "60tr", "4PN · 4WC · 220 m²", "Chưa có địa chỉ", "HĐ 2 năm · Đầy đủ nội thất", "Trống ngay", "", None, 6, call="Gọi số trong tin"),
    card("1PN · An Thượng 4", "9tr", "1PN · 1WC · 35 m²", "Ngũ Hành Sơn", "HĐ 6 tháng · Không nội thất", "Đã thuê", "st--rented", "p5", None, True),
    card("2PN · Mỹ Khê Riverside", "15tr", "2PN · 2WC · 55 m²", "Hồ Nghinh, Sơn Trà", "HĐ 1 năm · Đầy đủ nội thất", "Trống từ 01/12", "st--soon", "p4", call=None),
])
lst = (hdr("Căn hộ") + """
<div class="l-top"><button class="sc">%s Trang đã chia sẻ</button><button class="sc">%s Bài đăng sẵn</button></div>
<div class="l-top"><div class="search">%s Tìm theo tên, khu</div><button class="sqr" aria-label="Lọc">%s</button><button class="pick">Chọn để gửi</button></div>
<div class="chips"><span class="chip">Còn trống</span><span class="chip">Nuôi thú cưng</span><span class="chip">Đã thuê</span></div>
<div class="l-count"><span class="num">291 căn</span><button class="add">%s Thêm căn</button></div>
%s
""" % (ic("share"), ic("doc"), ic("search"), ic("filter"), ic("plus"), cards))

# ---------------- Căn hợp với khách ----------------
# Trường thật của /api/client/<id>/matches: items[] = listing_summary + match_score, savings_vnd, age_days,
# freshness_label, warning_label, sent_at, sent_label_vi, pet_note?, over_budget_note?, title_plain, title_hint.
def mcard(name, price, spec, addr, st, stcls, img, score, warn=None, sel=None, sent=None, sent_in_spec=False):
    image = ('<img class="card__img" src="%s%s.jpg" alt="">' % (IMG, img) if img else
             '<div class="card__img card__none">%s<span>Ảnh</span></div>' % ic("camera"))
    photo = '<div class="ph">%s<span class="phchip %s">%s</span></div>' % (image, stcls, st)
    tag = ('<span class="lack">%s</span>' % warn) if warn else (('<span class="sentl">%s</span>' % sent) if sent else "")
    sp = spec_row(spec)
    if sent_in_spec:   # thẻ không có diện tích: nhãn "Đã gửi" nằm ở dòng thông số (còn chỗ), dòng địa chỉ là chữ thường
        sp = sp[:-len("</div>")] + ('<span class="sentl">%s</span>' % sent) + "</div>"
        tag = ""
    if sel is None:
        mid = '<button class="fbtn fbtn--p">%s Gửi</button>' % ic("send")
    elif sel:
        mid = '<button class="fbtn fbtn--p" aria-pressed="true">%s Đã chọn</button>' % ic("check")
    else:
        mid = '<button class="fbtn fbtn--o" aria-pressed="false">Chọn</button>'
    foot = '<div class="card__foot3 card__foot3--m">%s<button class="fbtn fbtn--g">%s Gọi</button></div>' % (mid, ic("phone"))
    return (('<article class="card card--m2"><div class="card__main">%s<div class="card__body">'
            '<div class="card__name">%s</div><div class="card__pr"><span class="card__price">%s</span><span class="mscore">Hợp %d</span></div>'
            '%s<div class="card__addr%s"><span>%s</span>%s</div></div></div>%s</article>')
            % (photo, name, price, score, sp, " card__addr--m" if tag else "", addr, tag, foot))

def mcards(mode):
    sel = (lambda on: on) if mode else (lambda on: None)
    return "".join([
    mcard("2PN · Phạm Văn Đồng", "18tr", "2PN · 2WC · 60 m²", "Sơn Trà", "Trống ngay", "", "p3", 92, sel=sel(True), sent="Đã gửi ngày 02/11"),
    mcard("2PN · Mỹ Khê Riverside", "15tr", "2PN · 2WC · 55 m²", "Hồ Nghinh, Sơn Trà", "Trống từ 01/12", "st--soon", "p4", 88, sel=sel(False)),
    mcard("2PN · Khuê Mỹ Đông 3", "12,5tr", "2PN · 1WC · 50 m²", "Ngũ Hành Sơn", "Trống ngay", "", "p2", 84, sel=sel(True)),
    mcard("2PN · Hiyori Garden Tower", "21tr", "2PN · 2WC · 65 m²", "Võ Nguyên Giáp, Ngũ Hành Sơn", "Trống ngay", "", "p1", 78, "Vượt 3tr", sel=sel(False)),
    mcard("2PN · Hồ Nghinh", "16,5tr", "2PN · 2WC", "Sơn Trà", "Trống ngay", "", None, 74, sent="Đã gửi ngày 03/11", sent_in_spec=True, sel=sel(False)),
    mcard("2PN · An Thượng 4", "14tr", "2PN · 1WC · 58 m²", "Ngũ Hành Sơn", "Trống từ 15/11", "st--soon", "p5", 70, sel=sel(False)),
])

def matches_page(sel):
    if sel:
        selbar = ('<div class="selbar selbar--s"><button class="btn btn--p">%s Gửi 2 căn cho Chị Lan</button><button class="btn btn--t">Huỷ</button></div>' % ic("send"))
    else:
        selbar = '<div class="selbar"><button class="btn btn--l">Chọn nhiều</button></div>'
    return (hdr("Căn hợp với Chị Lan") +
           '<div class="m-head">%s<div class="m-head__t"><b>Chị Lan</b><small>2PN · Mỹ An · tới 18tr</small></div>'
           '<div class="m-head__n"><span class="num">6</span><small>căn hợp</small></div></div>%s%s'
           % (avatar("L", "orange"), selbar, mcards(sel)))
matches = matches_page(False)
matches_sel = matches_page(True)

# ---------------- Trang chính ----------------
def row(icon, title, sub="", val="", num=False):
    return ('<a class="row">%s<span class="row__t"><b>%s</b>%s</span>%s%s</a>'
            % (ic(icon), title, ('<small>%s</small>' % sub) if sub else "",
               ('<span class="row__val%s">%s</span>' % (" num" if num else "", val)) if val else "", ic("chev", " chev")))

# followups[]: name, summary, urgency, days_since_update (khách gấp hoặc quá 3 ngày chưa liên hệ)
def frow(letter, tone, name, days, summ, first=False):
    return ('<div class="frow">%s<span class="frow__t"><b>%s</b><small>%s ngày chưa liên hệ</small></span>'
            '<a class="send%s" href="matches.html">Gửi căn</a></div>' % (avatar(letter, tone), name, days, " send--p" if first else ""))

greet = '<div class="greet greet--s"><div><b>Chào RID</b><small>Thứ Năm, 05/11</small></div></div>'
wait = (('<div class="sec sec--tight"><span>Khách cần căn<span class="sec__n"> · 7</span></span></div><div class="grp">%s%s%s<a class="mmore">Xem cả 7 ' + ic("chev", " chev") + '</a></div>')
        % (frow("L", "orange", "Chị Lan", 2, "2PN · Mỹ An", True),
           frow("M", "blue", "Anh Minh", 4, "1PN · Sơn Trà"),
           frow("H", "purple", "Chị Hoa", 5, "Studio · Hải Châu")))
today_rows = (row("cal", "Xem căn Hiyori · 14:30", "Anh Minh", "", True)
              + row("clock", "3 căn đăng quá 14 ngày", "Cần xác nhận còn trống", "3", True))
nav = (row("chart", "Dashboard") + row("building", "Quản lý căn", "", "291") + row("users", "Quản lý khách", "", "12 khách")
       + row("user", "Hồ sơ", "", "Premium") + row("gear", "Cài đặt"))
home = (greet + wait + '<div class="sec sec--tight"><span>Hôm nay</span></div><div class="grp">%s</div>' % today_rows
        + '<div class="sec sec--tight"><span>Điều hướng</span></div><div class="grp">%s</div>' % nav)

pages = {
    "home.html": page("Trang chính - bản ghép", home),
    "matches.html": page("Căn hợp với khách - bản ghép", matches),
    "matches-selected.html": page("Căn hợp với khách, đã chọn 2 - bản ghép", matches_sel),
    "detail.html": page("Chi tiết căn - bản ghép", detail_page(match), bar=True),
    "detail-free.html": page("Chi tiết căn, gói Free - bản ghép", detail_page(match_free, True), bar=True),
    "list.html": page("Danh sách căn - bản ghép", lst),
}

for fn, html in pages.items():
    open(os.path.join(HERE, fn), "w", encoding="utf-8", newline="\n").write(html)
print("built", list(pages))
