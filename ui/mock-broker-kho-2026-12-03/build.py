# -*- coding: utf-8 -*-
"""Dựng 6 mẫu HTML tĩnh cho trang kho riêng của môi giới (03/12/2026).

Chỉ là mẫu, không phải code sản phẩm. Màu, chữ, khoảng cách lấy từ chính các tệp CSS
mà trang /s/ đang nạp (webapp/share.py:1598-1600): v3/tokens.css, v3/share3.css,
v2/renter.css. Tệp kho.css chỉ dùng var(), không mã hex.

Chạy: python UI/mock-broker-kho-2026-12-03/build.py
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
IMG = "../mock-renter-2026-11-08/_base/img/"

# CSS riêng của trang /s/ nằm trong chuỗi PAGE_CSS của webapp/share.py (không phải tệp .css): đọc đúng nguồn đó.
_src = (REPO / "webapp/share.py").read_text(encoding="utf-8")
PAGE_CSS = _src.split('PAGE_CSS = """', 1)[1].split('"""', 1)[0]
SPRITE = (REPO / "UI/mock-renter-2026-11-08/_base/icons.svg").read_text(encoding="utf-8")
# Vài icon nét đơn sắc chưa có trong bộ icons.svg của mẫu khách 08/11.
EXTRA = """<svg xmlns="http://www.w3.org/2000/svg" style="display:none">
<symbol id="i-pin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4h6l-1 5 3 3H7l3-3zM12 12v8"/></symbol>
<symbol id="i-down" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></symbol>
<symbol id="i-grip" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01"/></symbol>
<symbol id="i-image" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/></symbol>
<symbol id="i-star" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.9z"/></symbol>
<symbol id="i-send" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4-4"/></symbol>
</svg>"""


def ic(name, cls="ic"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


HOMES = [
    # img, tiêu đề, dòng 2, dòng 3, giá (triệu), trạng thái
    ("l1-1", "Căn hộ 2PN view biển Mỹ Khê", "Sơn Trà · 2PN · 75 m² · Căn hộ", "Hồ bơi · Gym · Cho nuôi thú", "15", "open"),
    ("l2-1", "Studio gần cầu Rồng, đủ nội thất", "Hải Châu · Studio · 35 m²", "Ban công · Máy giặt riêng", "7,5", "open"),
    ("l3-1", "Nhà 3 tầng kiệt ô tô An Thượng", "Ngũ Hành Sơn · 3PN · 120 m² · Nhà", "Sân để xe · Cách biển 300 m", "22", "open"),
    ("l4-1", "Căn hộ 1PN tầng cao, view sông Hàn", "Sơn Trà · 1PN · 52 m² · Căn hộ", "Hồ bơi · Bảo vệ 24/7", "11", "open"),
    ("l5-1", "Căn hộ 2PN nội thất mới, gần cầu Rồng", "Sơn Trà · 2PN · 70 m² · Căn hộ", "Trống từ 15/12", "13,5", "soon"),
    ("l6-1", "Biệt thự 4PN hồ bơi riêng", "Hải Châu · 4PN · 300 m² · Biệt thự", "Sân vườn · Chỗ đậu 2 ô tô", "45", "open"),
    ("l7-1", "Studio An Thượng, cho nuôi mèo", "Ngũ Hành Sơn · Studio · 30 m²", "Cách biển 200 m", "6,5", "open"),
    ("l8-1", "Căn hộ 2PN view sông, tầng 18", "Hải Châu · 2PN · 80 m² · Căn hộ", "Hồ bơi · Gym", "16", "open"),
    ("l9-1", "Nhà nguyên căn 2PN gần chợ Bắc Mỹ An", "Ngũ Hành Sơn · 2PN · 90 m² · Nhà", "Hẻm rộng · Có sân", "9", "open"),
]
RENTED = [
    ("l7-2", "Căn hộ 2PN view biển, tầng 21", "Sơn Trà · 2PN · 78 m²", "Cho thuê 11/2026 · sau 6 ngày đăng", "14"),
    ("l8-2", "Studio ban công gần biển Mỹ Khê", "Sơn Trà · Studio · 38 m²", "Cho thuê 10/2026 · sau 3 ngày đăng", "8"),
    ("l9-2", "Nhà 2 tầng An Thượng", "Ngũ Hành Sơn · 3PN · 110 m²", "Cho thuê 10/2026 · sau 9 ngày đăng", "18"),
]
STATUS = {"open": ("chip--open", "Còn trống"), "soon": ("chip--soon", "Sắp trống"), "rented": ("chip--rented", "Đã cho thuê")}


def lrow(h, pin=False):
    img, t, l2, l3, price, st = h
    cls, lab = STATUS[st]
    side_chip = (f'<span class="chip kb-pinchip">{ic("pin")}Ghim</span>' if pin
                 else f'<span class="chip {cls}">{lab}</span>')
    return (f'<a class="lrow" href="#"><span class="lrow__img"><img src="{IMG}{img}.jpg" alt=""></span>'
            f'<span class="lrow__body"><span class="lrow__l1">{t}</span><span class="lrow__l2">{l2}</span>'
            f'<span class="lrow__l3">{l3}</span></span>'
            f'<span class="lrow__side"><span class="price price--m">{price} tr<span class="price__per">/ tháng</span></span>'
            f'{side_chip}</span></a>')


def rented_row(h):
    img, t, l2, l3, price = h
    return (f'<div class="lrow kb-rented"><span class="lrow__img"><img src="{IMG}{img}.jpg" alt=""></span>'
            f'<span class="lrow__body"><span class="lrow__l1">{t}</span><span class="lrow__l2">{l2}</span>'
            f'<span class="lrow__l3">{l3}</span></span>'
            f'<span class="lrow__side"><span class="price price--m">{price} tr</span>'
            f'<span class="chip chip--rented">Đã cho thuê</span></span></div>')


LANGS = ('<nav class="langsw" aria-label="Ngôn ngữ">' + ic("globe") +
         '<a class="lang" aria-current="true">VI</a><a class="lang">EN</a><a class="lang">한</a>'
         '<a class="lang">中</a><a class="lang">RU</a></nav>')

CHIP_TG = f'<a class="chip chip--teal" href="#">{ic("send")}Telegram</a>'
CHIP_ZL = f'<a class="chip chip--blue" href="#">{ic("message")}Zalo</a>'
CHIP_WA = f'<a class="chip chip--green" href="#">{ic("message")}WhatsApp</a>'


def broker_card(sub, order=("tg", "zl", "wa"), avatar=None):
    chips = {"tg": CHIP_TG, "zl": CHIP_ZL, "wa": CHIP_WA}
    ava = (f'<span class="avatar kb-ava-img"><img src="{IMG}{avatar}.jpg" alt=""></span>' if avatar
           else '<span class="avatar">M</span>')
    return (f'<section class="card-b broker-b">{ava}<div class="broker-b__t"><b>Minh Anh</b>'
            f'<div class="meta">{sub}</div><div class="broker-b__phone">0905 123 456</div></div>'
            f'<a class="broker-b__call" href="#">{ic("phone")}</a>'
            f'<div class="broker-b__links">{"".join(chips[o] for o in order)}</div></section>')


def back_link():
    return f'<a class="kb-back" href="#">{ic("back")}Về 3 căn Minh Anh gửi bạn</a>'


def filters(active_khu="Mọi khu"):
    return ('<div class="kb-filter">'
            f'<button class="kb-dd kb-dd--on">{ic("map")}<span>{active_khu}</span>{ic("down")}</button>'
            f'<button class="kb-dd">{ic("tag")}<span>Giá</span>{ic("down")}</button>'
            f'<button class="kb-dd">{ic("home")}<span>Loại</span>{ic("down")}</button></div>'
            '<div class="kb-quick chips"><span class="chip chip--sel">Tất cả</span><span class="chip">Dưới 10 tr</span>'
            '<span class="chip">10–15 tr</span><span class="chip">Trên 15 tr</span></div>')


def none_fit():
    return (f'<button class="cmpbtn kb-nofit" type="button">{ic("search")} Chưa ưng căn nào?</button>')


def section(title, small, rows, extra_cls=""):
    return (f'<div class="sec"><h2 class="sec__h">{title}<small>{small}</small></h2></div>'
            f'<div class="card-b card-b--list list {extra_cls}">{"".join(rows)}</div>')


def page(name, title, body, palette="cl", mini=False):
    css = "app.css" if mini else "kho.css"
    attrs = 'data-mini' if mini else 'data-public'
    return f"""<!DOCTYPE html>
<html lang="vi" {attrs} data-renter data-palette="{palette}" data-scheme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{title} · Mẫu 03/12</title>
<script>if(location.hash==='#dark')document.documentElement.setAttribute('data-scheme','dark')</script>
<link rel="stylesheet" href="../../webapp/static/v3/tokens.css">
<link rel="stylesheet" href="../../webapp/static/v3/share3.css">
<link rel="stylesheet" href="../../webapp/static/v2/renter.css">
<link rel="stylesheet" href="../mock-renter-2026-11-08/_base/fonts.css">
<style>{PAGE_CSS}</style>
<link rel="stylesheet" href="{css}">
</head>
<body>{SPRITE}{EXTRA}<main class="rt-app">{body}</main></body></html>
"""


def hd(h1, sub):
    return (f'<header class="hd-b">{back_link()}<div class="hd-b__row">{LANGS}</div>'
            f'<h1>{h1}</h1><p class="hd-b__sub">{sub}</p></header>')


# ---------- 01 mặc định ----------
s01 = (hd("Kho căn của Minh Anh", "18 căn đang cho thuê · cập nhật hôm nay")
       + broker_card("Môi giới tại Đà Nẵng")
       + filters()
       + section("Căn đang cho thuê", "18 căn", [lrow(h) for h in HOMES[:7]])
       + '<button class="cmpbtn" type="button">Xem thêm 11 căn</button>'
       + none_fit())

# ---------- 02 phương án A ----------
s02 = (hd("Kho căn của Minh Anh", "18 căn đang cho thuê · cập nhật hôm nay")
       + broker_card("Môi giới tại Đà Nẵng", avatar="l4-2")
       + '<p class="kb-bio">“Chuyên căn hộ ven biển Sơn Trà, trả lời trong 15 phút.”</p>'
       + section("Minh Anh ghim", "3 căn", [lrow(h, pin=True) for h in (HOMES[0], HOMES[3], HOMES[2])])
       + filters()
       + section("Tất cả căn", "15 căn", [lrow(h) for h in (HOMES[1], HOMES[4], HOMES[5], HOMES[6])])
       + none_fit())


# ---------- 03 phương án B ----------
def cover_head(extra=""):
    return (f'<header class="kb-cover" style="background-image:url({IMG}l1-2.jpg)">'
            f'<a class="kb-back kb-back--on" href="#">{ic("back")}Về 3 căn gửi bạn</a></header>'
            f'<div class="kb-prof"><span class="kb-ava"><img src="{IMG}l4-2.jpg" alt=""></span>'
            f'<div class="kb-prof__t"><h1>Minh Anh</h1><p class="meta">Môi giới tại Đà Nẵng · 18 căn đang cho thuê</p></div>'
            f'<div class="kb-prof__lang">{LANGS}</div></div>'
            '<p class="kb-bio">“Chuyên căn hộ ven biển Sơn Trà, trả lời trong 15 phút.”</p>' + extra
            + '<div class="kb-contact">'
            f'<a class="btn kb-main" href="#">{ic("message")}Nhắn Zalo</a>'
            f'<a class="btn btn--sub" href="#">{ic("phone")}Gọi</a>'
            f'<a class="btn btn--sub" href="#">{ic("send")}Telegram</a></div>')


s03 = (cover_head()
       + section("Minh Anh ghim", "3 căn", [lrow(h, pin=True) for h in (HOMES[0], HOMES[3], HOMES[2])])
       + filters()
       + section("Tất cả căn", "15 căn", [lrow(h) for h in (HOMES[1], HOMES[4], HOMES[6], HOMES[7])])
       + none_fit())

# ---------- 04 phương án C ----------
c_extra = ('<div class="kb-areas chips"><span class="chip chip--blue">' + ic("map") + 'Sơn Trà</span>'
           '<span class="chip chip--blue">' + ic("map") + 'Mỹ Khê</span>'
           '<span class="chip chip--blue">' + ic("map") + 'An Thượng</span></div>'
           '<div class="kb-stats">'
           '<div class="kb-stat"><b>6 năm</b><span>làm môi giới</span></div>'
           '<div class="kb-stat"><b>42</b><span>căn đã cho thuê qua TrueNest</span></div>'
           '<div class="kb-stat"><b>4,8' + ic("star", "ic kb-star") + '</b><span>23 khách đánh giá</span></div></div>')
s04 = (cover_head(c_extra)
       + section("Minh Anh ghim", "3 căn", [lrow(h, pin=True) for h in (HOMES[0], HOMES[3], HOMES[2])])
       + section("Căn đã cho thuê gần đây", "42 căn", [rented_row(h) for h in RENTED], "kb-proof")
       + filters()
       + section("Tất cả căn", "15 căn", [lrow(h) for h in (HOMES[1], HOMES[4], HOMES[6])])
       + none_fit())

# ---------- 05 gói free sau "Chưa ưng căn nào?" ----------
s05 = (f'<header class="hd-b"><a class="kb-back" href="#">{ic("back")}Về 3 căn Minh Anh gửi bạn</a>'
       f'<div class="hd-b__row">{LANGS}</div><h1>Căn tương tự của Minh Anh</h1>'
       '<p class="hd-b__sub">Gần giá, khu và số phòng của 3 căn đã gửi bạn</p></header>'
       + '<div class="card-b card-b--list list">' + "".join(lrow(h) for h in (HOMES[4], HOMES[7], HOMES[3])) + '</div>'
       + '<section class="card-b kb-need"><div class="kb-need__h">' + ic("search") +
       '<b>Chưa ưng căn nào?</b></div>'
       '<p>Nhập nhu cầu trong Telegram, TrueNest gửi nhu cầu (không kèm tên và số của bạn) tới các môi giới có căn hợp.</p>'
       f'<a class="btn btn--block" href="#">{ic("send")}Nhập nhu cầu trong Telegram</a>'
       '<p class="meta kb-need__n">Không dùng Telegram? Nhắn môi giới ở dưới để tìm thêm căn.</p></section>'
       + broker_card("Môi giới tại Đà Nẵng"))

# ---------- 06 mini app v3: Cài đặt › Trang kho của tôi ----------
PAL = [("cl", "Kem ấm"), ("clm", "Kem mực"), ("clo", "Olive"), ("clb", "Xanh khói")]
sw = "".join(f'<button class="m-sw{" on" if k == "clo" else ""}"><i class="sw-{k} m-sw__dot"></i><span>{n}</span></button>'
             for k, n in PAL)
order = "".join(f'<div class="m-row m-row--drag">{ic("grip", "ic m-grip")}{ic(i)}<span class="m-row__t">{t}</span>'
                f'<span class="m-row__r">{r}</span></div>'
                for i, t, r in (("message", "Nhắn Zalo", "Nút chính"), ("phone", "Gọi", ""),
                                ("send", "Telegram", ""), ("message", "WhatsApp", "Đang tắt")))
s06 = f"""
<h1 class="m-h1">Trang kho của tôi</h1>
<p class="m-sub">Khách mở từ trang căn bạn gửi. Chỉnh xong bấm Lưu.</p>
<a class="m-prev" href="#"><span class="m-prev__cover" style="background-image:url({IMG}l1-2.jpg)"></span>
<span class="m-prev__body"><span class="m-prev__ava"><img src="{IMG}l4-2.jpg" alt=""></span>
<span class="m-prev__t"><b>Minh Anh</b><small>18 căn · bộ màu Olive</small></span>
<span class="m-prev__go">Xem như khách {ic("chevron")}</span></span></a>
<div class="m-grp"><div class="m-grp__h">Hồ sơ</div>
<div class="m-row">{ic("image")}<span class="m-row__t">Ảnh bìa</span><span class="m-thumb" style="background-image:url({IMG}l1-2.jpg)"></span>{ic("chevron", "ic m-chev")}</div>
<div class="m-row">{ic("user")}<span class="m-row__t">Ảnh đại diện</span><span class="m-thumb m-thumb--round" style="background-image:url({IMG}l4-2.jpg)"></span>{ic("chevron", "ic m-chev")}</div>
<div class="m-fld"><span class="m-fld__l">Một dòng giới thiệu</span>
<span class="m-inp">Chuyên căn hộ ven biển Sơn Trà, trả lời trong 15 phút.<em>56/80</em></span></div></div>
<div class="m-grp"><div class="m-grp__h">Bộ màu trang</div><div class="m-sws">{sw}</div></div>
<div class="m-grp"><div class="m-grp__h">Căn hiện đầu trang</div>
<div class="m-row">{ic("pin")}<span class="m-row__t">Căn ghim</span><span class="m-row__r">3/3</span>{ic("chevron", "ic m-chev")}</div>
<div class="m-row">{ic("eye")}<span class="m-row__t">Căn ẩn khỏi trang</span><span class="m-row__r">2 căn</span>{ic("chevron", "ic m-chev")}</div></div>
<div class="m-grp"><div class="m-grp__h">Thứ tự nút liên hệ · kéo để đổi</div>{order}</div>
<div class="m-bar"><a class="m-btn m-btn--sub" href="#">Xem trang</a><a class="m-btn" href="#">Lưu trang kho</a></div>
"""

SCREENS = [
    ("01-kho-mac-dinh", "Kho MG mặc định", s01, "cl", False),
    ("02-tuy-bien-A", "Tuỳ biến A", s02, "cl", False),
    ("03-tuy-bien-B", "Tuỳ biến B", s03, "clo", False),
    ("04-tuy-bien-C", "Tuỳ biến C", s04, "clb", False),
    ("05-free-chua-ung", "MG free: chưa ưng", s05, "cl", False),
    ("06-caidat-trang-kho", "Cài đặt trang kho", s06, "cl", True),
]

if __name__ == "__main__":
    for name, title, body, pal, mini in SCREENS:
        (HERE / f"{name}.html").write_text(page(name, title, body, pal, mini), encoding="utf-8")
        print("wrote", name)
