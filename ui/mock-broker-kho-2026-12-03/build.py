# -*- coding: utf-8 -*-
"""Dựng mẫu HTML tĩnh cho trang kho riêng của môi giới /m/<tên> (03/12/2026, vòng 2 theo quyết định của Khanh).

Chỉ là mẫu, không phải code sản phẩm. Màu, chữ, khoảng cách lấy từ chính các tệp CSS
mà trang /s/ đang nạp (webapp/share.py:1598-1600) + chuỗi PAGE_CSS (webapp/share.py:1531).
kho.css / app.css chỉ dùng var(), không mã hex.

Chạy: python ui/mock-broker-kho-2026-12-03/build.py
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
IMG = "../mock-renter-2026-11-08/_base/img/"

_src = (REPO / "webapp/share.py").read_text(encoding="utf-8")
PAGE_CSS = _src.split('PAGE_CSS = """', 1)[1].split('"""', 1)[0]
SPRITE = (REPO / "ui/mock-renter-2026-11-08/_base/icons.svg").read_text(encoding="utf-8")
EXTRA = """<svg xmlns="http://www.w3.org/2000/svg" style="display:none">
<symbol id="i-down" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></symbol>
<symbol id="i-grip" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01"/></symbol>
<symbol id="i-image" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/></symbol>
<symbol id="i-send" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/></symbol>
<symbol id="i-search" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4-4"/></symbol>
<symbol id="i-shield" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/></symbol>
<symbol id="i-key" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3"/></symbol>
<symbol id="i-list" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01"/></symbol>
<symbol id="i-link" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1"/></symbol>
<symbol id="i-sort" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4v16M4 7l3-3 3 3M17 20V4M14 17l3 3 3-3"/></symbol>
<symbol id="i-folder" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></symbol>
</svg>"""


def ic(name, cls="ic"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


H = {  # img, tiêu đề, dòng 2, dòng 3, giá, trạng thái
    "bien2": ("l1-1", "Căn hộ 2PN view biển Mỹ Khê", "Sơn Trà · 2PN · 75 m² · Căn hộ", "Hồ bơi · Gym · Cho nuôi thú", "15", "open"),
    "studio": ("l2-1", "Studio gần cầu Rồng, đủ nội thất", "Hải Châu · Studio · 35 m²", "Ban công · Máy giặt riêng", "7,5", "open"),
    "nha3": ("l3-1", "Nhà 3 tầng kiệt ô tô An Thượng", "Ngũ Hành Sơn · 3PN · 120 m² · Nhà", "Sân để xe · Cách biển 300 m", "22", "open"),
    "song1": ("l4-1", "Căn hộ 1PN tầng cao, view sông Hàn", "Sơn Trà · 1PN · 52 m² · Căn hộ", "Hồ bơi · Bảo vệ 24/7", "11", "open"),
    "moi2": ("l5-1", "Căn hộ 2PN nội thất mới, gần cầu Rồng", "Sơn Trà · 2PN · 70 m² · Căn hộ", "Trống từ 15/12", "13,5", "soon"),
    "villa": ("l6-1", "Biệt thự 4PN hồ bơi riêng", "Hải Châu · 4PN · 300 m² · Biệt thự", "Sân vườn · Chỗ đậu 2 ô tô", "45", "open"),
    "meo": ("l7-1", "Studio An Thượng, cho nuôi mèo", "Ngũ Hành Sơn · Studio · 30 m²", "Cách biển 200 m", "6,5", "open"),
    "t18": ("l8-1", "Căn hộ 2PN view sông, tầng 18", "Hải Châu · 2PN · 80 m² · Căn hộ", "Hồ bơi · Gym", "16", "open"),
    "cho": ("l9-1", "Nhà nguyên căn 2PN gần chợ Bắc Mỹ An", "Ngũ Hành Sơn · 2PN · 90 m² · Nhà", "Hẻm rộng · Có sân", "9", "open"),
}
STATUS = {"open": ("chip--open", "Còn trống"), "soon": ("chip--soon", "Sắp trống")}


def lrow(key):
    img, t, l2, l3, price, st = H[key]
    cls, lab = STATUS[st]
    return (f'<a class="lrow" href="#"><span class="lrow__img"><img src="{IMG}{img}.jpg" alt=""></span>'
            f'<span class="lrow__body"><span class="lrow__l1">{t}</span><span class="lrow__l2">{l2}</span>'
            f'<span class="lrow__l3">{l3}</span></span>'
            f'<span class="lrow__side"><span class="price price--m">{price} tr<span class="price__per">/ tháng</span></span>'
            f'<span class="chip {cls}">{lab}</span></span></a>')


LANGS = ('<nav class="langsw" aria-label="Ngôn ngữ">' + ic("globe") +
         '<a class="lang" aria-current="true">VI</a><a class="lang">EN</a><a class="lang">한</a>'
         '<a class="lang">中</a><a class="lang">RU</a></nav>')
CHIP = {"tg": f'<a class="chip chip--teal" href="#">{ic("send")}Telegram</a>',
        "zl": f'<a class="chip chip--blue" href="#">{ic("message")}Zalo</a>',
        "wa": f'<a class="chip chip--green" href="#">{ic("message")}WhatsApp</a>'}
BADGES = ('<div class="kb-badges">'
          f'<span class="kb-badge">{ic("shield")}Số điện thoại đã xác minh</span>'
          f'<span class="kb-badge">{ic("key")}12 căn đã cho thuê qua TrueNest</span></div>')


def broker_card():
    return ('<section class="card-b broker-b"><span class="avatar">M</span><div class="broker-b__t"><b>Minh Anh</b>'
            '<div class="meta">Môi giới tại Đà Nẵng</div><div class="broker-b__phone">0905 123 456</div></div>'
            f'<a class="broker-b__call" href="#">{ic("phone")}</a>'
            f'<div class="broker-b__links">{CHIP["tg"]}{CHIP["zl"]}{CHIP["wa"]}</div></section>')


def tabs(on="list"):
    a = ' aria-current="true"' if on == "list" else ""
    b = ' aria-current="true"' if on == "map" else ""
    return (f'<div class="kb-tabs"><a class="kb-tab" href="#"{a}>{ic("list")}Danh sách</a>'
            f'<a class="kb-tab" href="#"{b}>{ic("map")}Bản đồ</a></div>')


def filters(sort=True):
    s = (f'<div class="kb-sortline"><span class="meta">18 căn</span>'
         f'<button class="kb-sort">{ic("sort")}Mới đăng trước{ic("down")}</button></div>' if sort else "")
    return ('<div class="kb-filter">'
            f'<button class="kb-dd">{ic("map")}<span>Mọi khu</span>{ic("down")}</button>'
            f'<button class="kb-dd">{ic("tag")}<span>Giá</span>{ic("down")}</button>'
            f'<button class="kb-dd">{ic("home")}<span>Loại</span>{ic("down")}</button></div>' + s)


def group(title, n, keys):
    return (f'<div class="sec"><h2 class="sec__h">{title}<small>{n}</small></h2></div>'
            f'<div class="card-b card-b--list list kb-list">{"".join(lrow(k) for k in keys)}</div>')


def none_fit():
    return f'<button class="cmpbtn kb-nofit" type="button">{ic("search")} Chưa ưng căn nào?</button>'


def page(title, body, palette="cl", liststyle="chat", mini=False):
    css = "app.css" if mini else "kho.css"
    extra = " data-mini" if mini else ""
    return f"""<!DOCTYPE html>
<html lang="vi" data-renter{extra} data-palette="{palette}" data-list="{liststyle}" data-scheme="light">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{title} · Mẫu 03/12 vòng 2</title>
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


# ---------- 01 mặc định (không tuỳ biến) ----------
s01 = ('<header class="hd-b"><div class="hd-b__row">' + LANGS + '</div>'
       '<h1>Kho căn của Minh Anh</h1><p class="hd-b__sub">18 căn đang cho thuê · cập nhật hôm nay</p></header>'
       + broker_card() + BADGES + tabs() + filters()
       + '<div class="card-b card-b--list list kb-list">'
       + "".join(lrow(k) for k in ("moi2", "bien2", "studio", "nha3", "song1", "villa", "meo")) + '</div>'
       + '<button class="cmpbtn" type="button">Xem thêm 11 căn</button>' + none_fit())


# ---------- 03 phương án B đủ mục ----------
def b_head():
    return (f'<header class="kb-cover" style="background-image:url({IMG}l1-2.jpg)"></header>'
            '<div class="kb-prof"><span class="kb-ava">M</span>'
            '<div class="kb-prof__t"><h1>Minh Anh</h1><p class="meta">Môi giới tại Đà Nẵng · 18 căn đang cho thuê</p></div></div>'
            '<p class="kb-bio">Chuyên căn hộ ven biển Sơn Trà, trả lời trong 15 phút.</p>' + BADGES
            + '<div class="kb-contact">'
            f'<a class="btn kb-main" href="#">{ic("message")}Nhắn Zalo</a>'
            f'<a class="btn btn--sub" href="#">{ic("phone")}Gọi</a>'
            f'<a class="btn btn--sub" href="#">{ic("send")}Telegram</a></div>')


s03 = (b_head() + tabs() + filters()
       + group("Căn nổi bật", "3 căn", ("bien2", "song1", "nha3"))
       + group("Gần biển", "4 căn", ("meo", "moi2", "t18", "villa"))
       + group("Dưới 10 tr", "3 căn", ("studio", "cho", "meo"))
       + none_fit())

# ---------- 07 tab bản đồ ----------
AREAS = [("Sơn Trà", 8, 63, 30), ("Hải Châu", 5, 30, 46), ("Ngũ Hành Sơn", 4, 66, 72), ("Thanh Khê", 1, 18, 26)]
bubbles = "".join(f'<span class="kb-area" style="left:{x}%;top:{y}%"><i></i><b>{n}</b><span>{a}</span></span>'
                  for a, n, x, y in AREAS)
area_rows = "".join(f'<a class="grow" href="#"><span class="grow__ic">{ic("map")}</span><span class="grow__b">'
                    f'<span class="grow__t">{a}</span><span class="grow__s">{n} căn · vị trí theo khu, không ghi số nhà</span></span>'
                    f'<span class="grow__r">{ic("chevron")}</span></a>' for a, n, _, _ in AREAS)
s07 = ('<header class="kb-mini"><span class="avatar">M</span><span><b>Minh Anh</b>'
       '<span class="meta">18 căn ở 4 khu</span></span>'
       f'<a class="broker-b__call" href="#">{ic("phone")}</a></header>' + tabs("map")
       + '<div class="kb-map"><picture><source srcset="' + IMG + 'map-dark.png" media="(prefers-color-scheme: dark)">'
       + f'<img src="{IMG}map-light.png" alt="Bản đồ khu vực"></picture>{bubbles}</div>'
       + '<p class="meta kb-mapnote">Mỗi vòng là một khu, không phải vị trí căn. Chạm vào khu để xem căn.</p>'
       + f'<div class="card-b card-b--list">{area_rows}</div>' + none_fit())

# ---------- 08 thẻ xem trước khi dán link ----------
card = (f'<span class="kb-og__img" style="background-image:url({IMG}l1-2.jpg)"></span>'
        '<span class="kb-og__b"><b>Minh Anh · 18 căn cho thuê ở Đà Nẵng</b>'
        '<span>Căn hộ ven biển Sơn Trà từ 6,5 tr/tháng. Xem ảnh, giá và đặt lịch xem.</span>'
        '<em>truenest.vn</em></span>')
s08 = ('<header class="hd-b"><h1>Khi dán link /m/minh-anh</h1>'
       '<p class="hd-b__sub">Mô phỏng thẻ link trong ứng dụng chat và trên mạng xã hội. Ảnh và dòng mô tả do môi giới chọn.</p></header>'
       '<div class="sec"><h2 class="sec__h">Trong tin nhắn (kiểu Zalo)</h2></div>'
       '<div class="kb-chat"><div class="kb-bub kb-bub--in">Anh ơi em cần căn 2PN gần biển, tầm 12–15 tr</div>'
       '<div class="kb-bub kb-bub--out"><span class="kb-bub__t">Dạ chị xem kho của em ở đây nhé</span>'
       '<span class="kb-bub__u">truenest.vn/m/minh-anh</span>'
       f'<span class="kb-og">{card}</span></div></div>'
       '<div class="sec"><h2 class="sec__h">Bài đăng (kiểu Facebook)</h2></div>'
       '<div class="card-b kb-post"><div class="kb-post__h"><span class="avatar">M</span><span><b>Minh Anh</b>'
       '<span class="meta">Vừa xong</span></span></div><p>Cập nhật 18 căn đang trống tháng 12, ai cần nhắn mình nha.</p>'
       f'<span class="kb-og kb-og--wide">{card}</span></div>')


# ---------- 06 mini app v3: Cài đặt › Trang kho của tôi ----------
def row(icn, t, r="", chev=True, extra=""):
    return (f'<div class="m-row">{ic(icn)}<span class="m-row__t">{t}</span>{extra}'
            f'<span class="m-row__r">{r}</span>{ic("chevron", "ic m-chev") if chev else ""}</div>')


PAL = [("cl", "Kem ấm"), ("clm", "Kem mực"), ("clo", "Olive"), ("clb", "Xanh khói")]
sw = "".join(f'<button class="m-sw{" on" if k == "clo" else ""}"><i class="sw-{k} m-sw__dot"></i><span>{n}</span></button>'
             for k, n in PAL)
seg = "".join(f'<button class="{"on" if k == "chat" else ""}">{n}</button>'
              for k, n in (("chat", "Dòng"), ("dense", "Dày"), ("luoi", "Lưới"), ("anh", "Ảnh lớn")))
order = "".join(f'<div class="m-row">{ic("grip", "ic m-grip")}<span class="m-row__t">{t}</span><span class="m-row__r">{r}</span></div>'
                for t, r in (("Nhắn Zalo", "Nút chính"), ("Gọi", ""), ("Telegram", ""), ("WhatsApp", "Đang tắt")))
s06 = f"""
<h1 class="m-h1">Trang kho của tôi</h1>
<p class="m-sub">Đổi gì cũng lưu ngay. Khách thấy bản mới khi mở lại trang.</p>
<div class="m-prev"><span class="m-prev__cover" style="background-image:url({IMG}l1-2.jpg)"></span>
<span class="m-prev__body"><span class="m-prev__ava">M</span>
<span class="m-prev__t"><b>truenest.vn/m/minh-anh</b><small>18 căn đang hiện · 2 căn ẩn</small></span></span>
<span class="m-prev__act"><a class="m-btn m-btn--sub" href="#">{ic("eye")}Xem như khách</a><a class="m-btn" href="#">{ic("share")}Chia sẻ link</a></span></div>
<div class="m-grp"><div class="m-grp__h">Hồ sơ</div>
{row("user", "Ảnh đại diện", "Chữ M")}
<div class="m-fld"><span class="m-fld__l">Giới thiệu</span><span class="m-inp">Chuyên căn hộ ven biển Sơn Trà, trả lời trong 15 phút.<em>56/300</em></span></div>
{row("image", "Ảnh bìa", "", True, f'<span class="m-thumb" style="background-image:url({IMG}l1-2.jpg)"></span>')}
{row("link", "Tên trang", "minh-anh")}</div>
<div class="m-grp"><div class="m-grp__h">Giao diện</div><div class="m-sws">{sw}</div>
<div class="m-fld"><span class="m-fld__l">Kiểu danh sách căn</span><div class="m-seg">{seg}</div></div></div>
<div class="m-grp"><div class="m-grp__h">Căn trên trang</div>
{row("sparkle", "Căn nổi bật", "3/3")}
{row("folder", "Nhóm căn", "3 mục")}
{row("sort", "Sắp xếp mặc định", "Mới đăng trước")}
{row("eye", "Căn ẩn khỏi trang", "2 căn")}</div>
<div class="m-grp"><div class="m-grp__h">Nút liên hệ · kéo để đổi thứ tự</div>{order}</div>
<div class="m-grp"><div class="m-grp__h">Khi dán link lên Zalo, Facebook</div>
{row("image", "Ảnh xem trước", "Ảnh bìa")}
{row("doc", "Dòng mô tả", "Căn hộ ven biển Sơn Trà…")}</div>
<div class="m-grp"><div class="m-grp__h">Huy hiệu tin cậy · TrueNest tự tính</div>
{row("shield", "Số điện thoại", "Đã xác minh", False)}
{row("key", "Căn đã cho thuê qua TrueNest", "12", False)}</div>
<p class="m-sub m-foot">Huy hiệu lấy từ dữ liệu TrueNest, không sửa tay được.</p>
"""

# Nhóm căn ở 03b–03d: cùng trang 03, đổi kiểu danh sách.
SCREENS = [
    ("01-kho-mac-dinh", "Kho MG mặc định", s01, "cl", "chat", False),
    ("03-tuy-bien-B", "Tuỳ biến B · Dòng", s03, "clo", "chat", False),
    ("03b-kieu-day", "Tuỳ biến B · Dày", s03, "clo", "dense", False),
    ("03c-kieu-luoi", "Tuỳ biến B · Lưới", s03, "clo", "luoi", False),
    ("03d-kieu-anh-lon", "Tuỳ biến B · Ảnh lớn", s03, "clo", "anh", False),
    ("05-free-chua-ung", None, None, None, None, None),  # giữ tệp vòng 1, không dựng lại
    ("06-caidat-trang-kho", "Cài đặt trang kho", s06, "cl", "chat", True),
    ("07-ban-do", "Tab bản đồ", s07, "clo", "chat", False),
    ("08-the-link", "Thẻ link khi dán", s08, "cl", "chat", False),
]

if __name__ == "__main__":
    for name, title, body, pal, ls, mini in SCREENS:
        if body is None:
            continue
        (HERE / f"{name}.html").write_text(page(title, body, pal, ls, mini), encoding="utf-8")
        print("wrote", name)
