# -*- coding: utf-8 -*-
"""Dựng mẫu HTML tĩnh cho trang kho riêng của môi giới /m/<tên> (03/12/2026, vòng 3).

Chỉ là mẫu, không phải code sản phẩm.
- Trang kho (01, 02, 03b-d, 07, 08) và Cài đặt (06) nạp THẲNG các tệp CSS thật của mini app v3:
  webapp/static/v3/tokens.css, webapp/static/v2/app2.css, webapp/static/v3/v3.css.
  Dòng căn = đúng markup của Quản lý căn v3 (webapp/static/v3/pages-listings.js:156-225, rowInner/listRow),
  icon = đúng đường vẽ trong webapp/static/v2/ui2.js:95-185 (svg() + bảng P), giá = fmtPrice (ui2.js:44-49).
  kho.css chỉ thêm đầu trang (H1/H2), bản đồ, thẻ link; chỉ dùng var(), không mã hex.
- Màn 05 là trang /s/ thật (gói free): nạp đúng các tệp /s/ nạp (webapp/share.py:1598-1600) + PAGE_CSS (share.py:1531),
  dòng căn giữ markup /s/ hiện có.

Chạy: python ui/mock-broker-kho-2026-12-03/build.py
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
IMG = "../mock-renter-2026-11-08/_base/img/"

# ---------- icon thật của mini app (ui2.js) ----------
_ui2 = (REPO / "webapp/static/v2/ui2.js").read_text(encoding="utf-8").splitlines()
_start = next(i for i, ln in enumerate(_ui2) if ln.strip() == "var P = {")
P = {}
for ln in _ui2[_start + 1:]:
    if ln.strip() == "};":
        break
    m = re.match(r"^\s*(\w+): '(.*)',?$", ln)
    if m:
        P[m.group(1)] = m.group(2)


def I(name, size=16):
    """Bản sao svg() ở ui2.js:95-97."""
    return ('<svg width="%s" height="%s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % (size, size, P[name]))


AMEN = {"Hồ bơi": "waves", "Gym": "dumbbell", "Chỗ đậu ô tô": "car", "Nuôi thú": "paw",
        "Bảo vệ 24/7": "shield", "Gần biển": "sea", "Máy giặt": "laundry", "Ban công": "door"}  # amenityIcon ui2.js:717-723


def fmt_price(tr):
    """fmtPrice ui2.js:44-49: 15 -> 15tr, 7.5 -> 7,5tr."""
    return (("%g" % tr).replace(".", ",")) + "tr"


# id: (ảnh, dòng 1, PN, WC, m², đường, khu, giá triệu, tình trạng, tiện ích)
H = {
    "bien2": ("l1-1", "Căn hộ 2PN view biển Mỹ Khê", "2PN", 2, 75, "Võ Nguyên Giáp", "Sơn Trà", 15, "open", ["Hồ bơi", "Gym", "Nuôi thú"]),
    "studio": ("l2-1", "Studio gần cầu Rồng", "Studio", 1, 35, "Trần Hưng Đạo", "Sơn Trà", 7.5, "open", ["Ban công", "Máy giặt"]),
    "nha3": ("l3-1", "Nhà 3 tầng An Thượng", "3PN", 3, 120, "An Thượng 2", "Ngũ Hành Sơn", 22, "open", ["Chỗ đậu ô tô", "Gần biển"]),
    "song1": ("l4-1", "Căn hộ 1PN view sông Hàn", "1PN", 1, 52, "Trần Hưng Đạo", "Sơn Trà", 11, "open", ["Hồ bơi", "Bảo vệ 24/7"]),
    "moi2": ("l5-1", "Căn hộ 2PN nội thất mới", "2PN", 2, 70, "Phạm Văn Đồng", "Sơn Trà", 13.5, "soon", ["Gym"]),
    "villa": ("l6-1", "Biệt thự 4PN hồ bơi riêng", "4PN", 4, 300, "Lê Văn Hiến", "Ngũ Hành Sơn", 45, "open", ["Hồ bơi", "Chỗ đậu ô tô"]),
    "meo": ("l7-1", "Studio cho nuôi mèo", "Studio", 1, 30, "An Thượng 4", "Ngũ Hành Sơn", 6.5, "open", ["Nuôi thú", "Gần biển"]),
    "t18": ("l8-1", "Căn hộ 2PN tầng 18", "2PN", 2, 80, "Bạch Đằng", "Hải Châu", 16, "open", ["Hồ bơi", "Gym"]),
    "cho": ("l9-1", "Nhà 2PN gần chợ Bắc Mỹ An", "2PN", 2, 90, "Nguyễn Bá Lân", "Ngũ Hành Sơn", 9, "open", ["Chỗ đậu ô tô"]),
}
STATE = {"open": ("open", "Còn trống"), "soon": ("soon", "Sắp trống")}  # rowState pages-listings.js:156-161


def v3row(key):
    """Bản sao listRow + rowInner (pages-listings.js:156-225). Bỏ cột 'N ngày' (tuổi tin chỉ môi giới cần)."""
    img, title, pn, wc, m2, street, area, tr, st, am = H[key]
    dot, label = STATE[st]
    photo = ('<span class="v3-lr__ph" aria-hidden="true"><span class="v3-lr__ph0">' + I("camera", 22) + '</span>'
             f'<img src="{IMG}{img}.jpg" alt="" loading="lazy"><i class="v3-dot v3-dot--{dot}"></i></span>')
    spec = (f'<span class="v3-sp">{I("bed", 13)}{pn}</span><span class="v3-sp">{I("bath", 13)}{wc}WC</span>'
            f'<span class="v3-sp">{I("area", 13)}{m2} m²</span>')
    where = f"{street}, {area}"
    icons = ('<span class="tn-ln4 v3-am" data-amenities>' + "".join(
        f'<span data-amenity title="{a}">{I(AMEN[a], 13)}</span>' for a in am) + '<span data-amenity-more hidden></span></span>')
    line4 = ('<span class="tn-ln4 v3-lr__l4" data-amenities>' + "".join(
        f'<span data-amenity>{I(AMEN[a], 13)}{a}</span>' for a in am) + '<span data-amenity-more hidden></span></span>')
    return (f'<a class="v3-lr" data-id="{key}" href="#">{photo}'
            f'<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">{title}</span></span>'
            f'<span class="v3-lr__l2">{spec}</span><span class="v3-lr__spec">{pn} · {m2} m² · {area}</span>'
            f'<span class="v3-lr__l3"><span class="v3-st3">{label}</span><span class="v3-sep"> · </span>'
            f'<span class="v3-where">{where}</span>{icons}</span>{line4}</span>'
            f'<span class="v3-lr__side"><span class="v3-lr__pr v3-num">{fmt_price(tr)}</span></span></a>')


def lst(keys):
    return '<div class="v3-lst">' + "".join(v3row(k) for k in keys) + '</div>'


def sec(title, n=""):
    """sec() ui2.js:554."""
    right = f'<span class="kh-n v3-num">{n}</span>' if n else ""
    return f'<div class="tn-sec"><span>{title}</span>{right}</div>'


def avatar(ch, size, acc="blue"):
    """UI.avatar ui2.js:538-543 (chữ cái đầu của tên). Có ảnh người thì thay bằng <img> cùng cỡ."""
    return f'<span class="tn-avatar" style="--acc:var(--acc-{acc});--sz:{size}px" aria-hidden="true">{ch}</span>'


# ---------- đầu trang ----------
TRUST = f'<span class="kh-trust">{I("check", 13)}Đã xác minh · 12 căn đã cho thuê</span>'
LANG = f'<button type="button" class="kh-lang">{I("globe", 15)}VI{I("chevron", 13)}</button>'
BIO = '<p class="kh-bio">Chuyên căn hộ ven biển Sơn Trà và An Thượng. Trả lời trong 15 phút, dẫn xem cả cuối tuần.</p>'
ACT = ('<div class="kh-act">'
       f'<a class="tn-btn" href="#">{I("messageCircle", 16)}Zalo</a>'
       f'<a class="tn-btn tn-btn--soft" href="#">{I("phone", 16)}Gọi</a>'
       f'<a class="tn-btn tn-btn--soft" href="#">{I("send", 16)}Telegram</a></div>')


def head_h1():
    return ('<header class="kh kh--h1"><div class="kh-top">' + LANG + '</div>'
            '<div class="v3-id kh-id">' + avatar("M", 64) +
            '<div class="v3-id__t"><h1 class="v3-h1">Minh Anh</h1>'
            '<span class="kh-sub">Môi giới · Đà Nẵng · 18 căn</span>' + TRUST + '</div></div>' + BIO + ACT + '</header>')


def head_h2():
    return (f'<header class="kh kh--h2"><div class="kh-cover" style="background-image:url({IMG}l1-2.jpg)">{LANG}</div>'
            '<div class="v3-id kh-id">' + avatar("M", 72) +
            '<div class="v3-id__t"><h1 class="v3-h1">Minh Anh</h1>'
            '<span class="kh-sub">Môi giới · Đà Nẵng · 18 căn</span>' + TRUST + '</div></div>' + BIO + ACT + '</header>')


def tabs(on="list"):
    a, b = ("true", "false") if on == "list" else ("false", "true")
    return (f'<div class="v3-tabs kh-tabs" role="tablist"><a href="#" role="tab" aria-selected="{a}">Danh sách</a>'
            f'<a href="#" role="tab" aria-selected="{b}">Bản đồ theo khu</a></div>')


SEARCH = ('<div class="v3-sb"><label class="v3-search">' + I("search", 18) +
          '<input type="search" placeholder="Tìm theo tên, khu vực…"></label>'
          '<button type="button" class="v3-sq" aria-label="Lọc">' + I("sliders", 18) + '</button></div>')
CHIPS = ('<div class="v3-chips">'
         '<button type="button" class="v3-chip is-on">Tất cả <span class="v3-chip__n">18</span></button>'
         '<button type="button" class="v3-chip">Sơn Trà <span class="v3-chip__n">8</span></button>'
         '<button type="button" class="v3-chip">Hải Châu <span class="v3-chip__n">5</span></button>'
         '<button type="button" class="v3-chip">Ngũ Hành Sơn <span class="v3-chip__n">4</span></button></div>')
NOFIT = f'<button type="button" class="v3-more kh-nofit">{I("search", 16)} Chưa ưng căn nào? Gửi nhu cầu</button>'

GROUPS = (sec("Căn nổi bật", "3") + lst(("bien2", "song1", "nha3"))
          + sec("Gần biển", "4") + lst(("meo", "moi2", "t18", "villa"))
          + sec("Dưới 10tr", "3") + lst(("studio", "cho", "meo")))


def kho(head):
    return head + tabs() + SEARCH + CHIPS + GROUPS + NOFIT


# ---------- 07 bản đồ theo khu ----------
AREAS = [("Sơn Trà", 8, 63, 30), ("Hải Châu", 5, 30, 46), ("Ngũ Hành Sơn", 4, 66, 72), ("Thanh Khê", 1, 18, 26)]
bubbles = "".join(f'<span class="kb-area" style="left:{x}%;top:{y}%"><i></i><b>{n}</b><span>{a}</span></span>'
                  for a, n, x, y in AREAS)


def trow(icon, label, val="", sub="", chev=True, right=""):
    """row() ui2.js:558-575."""
    s = f'<span class="tn-row__sub">{sub}</span>' if sub else ""
    v = f'<span class="tn-row__val">{val}</span>' if val else ""
    c = f'<span class="tn-row__chev">{I("chevron", 16)}</span>' if chev else ""
    return (f'<div class="tn-row tn-row--icon"><span class="tn-row__icon">{I(icon, 23)}</span>'
            f'<span class="tn-row__lb">{label}{s}</span>{right}{v}{c}</div>')


area_rows = '<div class="tn-rows">' + "".join(
    trow("map", a, f"{n} căn", "Vị trí theo khu, không ghi số nhà") for a, n, _, _ in AREAS) + '</div>'
s07 = ('<header class="kh kh--mini"><div class="v3-id kh-id">' + avatar("M", 44) +
       '<div class="v3-id__t"><h1 class="v3-h1">Minh Anh</h1><span class="kh-sub">18 căn ở 4 khu</span></div>'
       + LANG + '</div></header>' + tabs("map")
       + '<div class="kb-map"><picture><source srcset="' + IMG + 'map-dark.png" media="(prefers-color-scheme: dark)">'
       + f'<img src="{IMG}map-light.png" alt="Bản đồ khu vực"></picture>{bubbles}</div>'
       + '<p class="v3-sub kh-note">Mỗi vòng là một khu, không phải vị trí căn. Chạm vào khu để xem căn.</p>'
       + area_rows + NOFIT)

# ---------- 08 thẻ xem trước khi dán link ----------
card = (f'<span class="kb-og__img" style="background-image:url({IMG}l1-2.jpg)"></span>'
        '<span class="kb-og__b"><b>Minh Anh · 18 căn cho thuê ở Đà Nẵng</b>'
        '<span>Căn hộ ven biển Sơn Trà từ 6,5tr/tháng. Xem ảnh, giá và đặt lịch xem.</span>'
        '<em>truenest.vn</em></span>')
s08 = ('<h1 class="v3-h1">Khi dán link /m/minh-anh</h1>'
       '<p class="v3-sub">Mô phỏng thẻ link trong ứng dụng chat và trên mạng xã hội. Ảnh và dòng mô tả do môi giới chọn.</p>'
       + sec("Trong tin nhắn (kiểu Zalo)") +
       '<div class="kb-chat"><div class="kb-bub kb-bub--in">Anh ơi em cần căn 2PN gần biển, tầm 12–15tr</div>'
       '<div class="kb-bub kb-bub--out"><span class="kb-bub__t">Dạ chị xem kho của em ở đây nhé</span>'
       '<span class="kb-bub__u">truenest.vn/m/minh-anh</span>'
       f'<span class="kb-og">{card}</span></div></div>'
       + sec("Bài đăng (kiểu Facebook)") +
       '<div class="tn-card kb-post"><div class="kb-post__h">' + avatar("M", 40) + '<span><b>Minh Anh</b>'
       '<span class="kh-sub">Vừa xong</span></span></div><p>Cập nhật 18 căn đang trống tháng 12, ai cần nhắn mình nha.</p>'
       f'<span class="kb-og kb-og--wide">{card}</span></div>')

# ---------- 06 mini app v3: Cài đặt › Trang kho của tôi ----------
SW_ON = '<button type="button" class="switch" role="switch" aria-checked="true"><i></i></button>'
seg = "".join(f'<button type="button" aria-selected="{"true" if k == "chat" else "false"}">{n}</button>'
              for k, n in (("chat", "Dòng"), ("dense", "Dày"), ("luoi", "Lưới"), ("anh", "Ảnh lớn")))
s06 = ('<h1 class="v3-h1">Trang kho của tôi</h1><p class="v3-sub">Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.</p>'
       '<div class="tn-card kh-prev"><div class="v3-id kh-id">' + avatar("M", 44) +
       '<div class="v3-id__t"><b class="kh-prev__u">truenest.vn/m/minh-anh</b><span class="kh-sub">18 căn đang hiện · 2 căn ẩn</span></div></div>'
       f'<div class="kh-act kh-act--2"><a class="tn-btn tn-btn--soft" href="#">{I("eye", 16)}Xem như khách</a>'
       f'<a class="tn-btn" href="#">{I("share", 16)}Chia sẻ link</a></div></div>'
       + sec("Hồ sơ") + '<div class="tn-rows">'
       + trow("user", "Ảnh đại diện", "Chữ M", "Ảnh người hoặc chữ cái đầu")
       + trow("image", "Ảnh bìa", "Chưa có", "Bỏ trống thì không có ảnh bìa")
       + trow("pencil", "Giới thiệu", "86/300")
       + trow("link", "Tên trang", "minh-anh")
       + trow("smartphone", "Xác minh số qua Telegram", "Đã xác minh", "Chia sẻ số bằng nút của Telegram", False)
       + '</div>'
       + sec("Hiển thị") + '<div class="tn-rows">'
       + trow("grid", "Bộ màu", "Kem ấm")
       + '<div class="tn-row kh-segrow"><span class="tn-row__lb">Kiểu danh sách căn<div class="v3-seg">' + seg + '</div></span></div>'
       + trow("listPlus", "Nhóm căn", "3 mục")
       + trow("eye", "Căn ẩn khỏi trang", "2 căn")
       + trow("globe", "Cho Google tìm thấy trang", "", "Tắt thì chỉ người có link mới mở được", False, SW_ON)
       + '</div>'
       + sec("Khi dán link lên Zalo, Facebook") + '<div class="tn-rows">'
       + trow("image", "Ảnh xem trước", "Ảnh căn nổi bật")
       + trow("doc", "Dòng mô tả", "Căn hộ ven biển…") + '</div>'
       + '<p class="v3-sub kh-note">Dòng «Đã xác minh · N căn đã cho thuê» do TrueNest tính, không sửa tay. '
       'Chỉ đếm căn chốt qua TrueNest; chưa có căn nào thì ẩn số.</p>')

# ---------- 05 /s/ của MG free sau khi khách bấm «Chưa ưng căn nào?» (stack /s/ thật) ----------
_src = (REPO / "webapp/share.py").read_text(encoding="utf-8")
PAGE_CSS = _src.split('PAGE_CSS = """', 1)[1].split('"""', 1)[0]
SPRITE = (REPO / "ui/mock-renter-2026-11-08/_base/icons.svg").read_text(encoding="utf-8")
_SYM = ('<symbol id="i-%s" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">%s</symbol>')
SPRITE += ('<svg xmlns="http://www.w3.org/2000/svg" style="display:none">'  # 2 icon sprite mẫu /s/ chưa có, lấy từ ui2.js
           + _SYM % ("search", P["search"]) + _SYM % ("send", P["send"]) + '</svg>')


def sic(name):
    return f'<svg class="ic" aria-hidden="true"><use href="#i-{name}"/></svg>'


def srow(key):
    """lrow của /s/ hiện có (markup trang /s/ thật)."""
    img, title, pn, wc, m2, street, area, tr, st, am = H[key]
    chip = "chip--open" if st == "open" else "chip--soon"
    return (f'<a class="lrow" href="#"><span class="lrow__img"><img src="{IMG}{img}.jpg" alt=""></span>'
            f'<span class="lrow__body"><span class="lrow__l1">{title}</span><span class="lrow__l2">{area} · {pn} · {m2} m²</span>'
            f'<span class="lrow__l3">{" · ".join(am)}</span></span>'
            f'<span class="lrow__side"><span class="price price--m">{("%g" % tr).replace(".", ",")} tr<span class="price__per">/ tháng</span></span>'
            f'<span class="chip {chip}">{STATE[st][1]}</span></span></a>')


s05 = ('<header class="hd-b"><div class="hd-b__row"><nav class="langsw" aria-label="Ngôn ngữ">' + sic("globe") +
       '<a class="lang" aria-current="true">VI</a><a class="lang">EN</a><a class="lang">한</a><a class="lang">中</a><a class="lang">RU</a></nav></div>'
       '<h1>3 căn tương tự</h1><p class="hd-b__sub">Gần giá, khu và số phòng của các căn Minh Anh đã gửi bạn</p></header>'
       '<div class="card-b card-b--list list">' + "".join(srow(k) for k in ("moi2", "t18", "song1")) + '</div>'
       '<section class="card-b kb-need"><div class="kb-need__h">' + sic("search") + '<b>Vẫn chưa ưng?</b></div>'
       '<p>Nhập nhu cầu trong Telegram, TrueNest gửi nhu cầu (không kèm tên và số của bạn) tới các môi giới có căn hợp.</p>'
       '<a class="btn btn--block" href="#">' + sic("send") + 'Nhập nhu cầu trong Telegram</a>'
       '<p class="meta kb-need__n">Không dùng Telegram? Nhắn môi giới ở dưới để tìm thêm căn.</p></section>'
       '<section class="card-b broker-b"><span class="avatar">M</span><div class="broker-b__t"><b>Minh Anh</b>'
       '<div class="meta">Môi giới tại Đà Nẵng</div><div class="broker-b__phone">0905 123 456</div></div>'
       '<a class="broker-b__call" href="#">' + sic("phone") + '</a>'
       '<div class="broker-b__links"><a class="chip chip--teal" href="#">' + sic("send") + 'Telegram</a>'
       '<a class="chip chip--blue" href="#">' + sic("message") + 'Zalo</a></div></section>')


def page_v3(title, body, palette, liststyle):
    return f"""<!DOCTYPE html>
<html lang="vi" data-palette="{palette}" data-list="{liststyle}" data-scheme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} · Mẫu 03/12 vòng 3 · CHỜ DUYỆT</title>
<script>if(location.hash==='#dark')document.documentElement.setAttribute('data-scheme','dark')</script>
<link rel="stylesheet" href="../../webapp/static/v3/tokens.css">
<link rel="stylesheet" href="../../webapp/static/v2/app2.css">
<link rel="stylesheet" href="../../webapp/static/v3/v3.css">
<link rel="stylesheet" href="../mock-renter-2026-11-08/_base/fonts.css">
<link rel="stylesheet" href="kho.css">
</head>
<body><main class="tn-page v3-page">{body}</main></body></html>
"""


def page_s(title, body):
    return f"""<!DOCTYPE html>
<html lang="vi" data-renter data-palette="cl" data-scheme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} · Mẫu 03/12 vòng 3 · CHỜ DUYỆT</title>
<link rel="stylesheet" href="../../webapp/static/v3/tokens.css">
<link rel="stylesheet" href="../../webapp/static/v3/share3.css">
<link rel="stylesheet" href="../../webapp/static/v2/renter.css">
<link rel="stylesheet" href="../mock-renter-2026-11-08/_base/fonts.css">
<style>{PAGE_CSS}</style>
<link rel="stylesheet" href="kho-s.css">
</head>
<body>{SPRITE}<main class="rt-app">{body}</main></body></html>
"""


SCREENS = [  # tên, tiêu đề, thân, bộ màu, kiểu danh sách, stack
    ("01-kho-H1-toi-gian", "Kho · đầu H1 tối giản", kho(head_h1()), "cl", "chat", "v3"),
    ("02-kho-H2-anh-bia", "Kho · đầu H2 có ảnh bìa", kho(head_h2()), "clo", "chat", "v3"),
    ("03b-kieu-day", "Kho · kiểu Dày", kho(head_h1()), "cl", "dense", "v3"),
    ("03c-kieu-luoi", "Kho · kiểu Lưới", kho(head_h1()), "cl", "luoi", "v3"),
    ("03d-kieu-anh-lon", "Kho · kiểu Ảnh lớn", kho(head_h1()), "cl", "anh", "v3"),
    ("05-free-chua-ung", "/s/ MG free · chưa ưng", s05, "cl", "chat", "s"),
    ("06-caidat-trang-kho", "Cài đặt trang kho", s06, "cl", "chat", "v3"),
    ("07-ban-do", "Kho · bản đồ theo khu", s07, "cl", "chat", "v3"),
    ("08-the-link", "Thẻ link khi dán", s08, "cl", "chat", "v3"),
]

if __name__ == "__main__":
    for name, title, body, pal, ls, stack in SCREENS:
        html = page_v3(title, body, pal, ls) if stack == "v3" else page_s(title, body)
        (HERE / f"{name}.html").write_text(html, encoding="utf-8")
        print("wrote", name)
    print("icons", len(P))
