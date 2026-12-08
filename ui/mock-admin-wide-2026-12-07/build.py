"""Dựng 6 trang HTML mẫu Quản trị màn lớn (tĩnh, dữ liệu giả). Chạy: python build.py  rồi  python shoot.py.
Màu chỉ qua webapp/static/v3/tokens.css; phông lấy từ webapp/static/v2/fonts (đường dẫn tương đối)."""
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = "../mock-renter-2026-11-08/_base/img/"

# ---- phông: chép khối @font-face của v3.css, đổi sang đường dẫn tương đối ----
v3 = (ROOT / "webapp/static/v3/v3.css").read_text(encoding="utf8").splitlines()
faces = [l for l in v3 if l.startswith("@font-face")]
(HERE / "fonts.css").write_text(
    "\n".join(l.replace("/static/v2/fonts/", "../../webapp/static/v2/fonts/") for l in faces), encoding="utf8")

P = {  # icon nét đơn sắc 24x24
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/><path d="M16 4.6a3.5 3.5 0 010 6.8M18 14.4c2.2.7 3.5 2.6 3.5 5.6"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
    "cog": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.4 8-8 9-4.6-1-8-4-8-9V6z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "check": '<path d="M4 12.5l5 5L20 6.5"/>',
    "alert": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18v.5"/>',
    "zap": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "wallet": '<path d="M3 7h16a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2z"/><path d="M3 7l12-4v4"/><circle cx="17" cy="14" r="1.2"/>',
    "card": '<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19"/>',
    "swap": '<path d="M4 8h14l-3-3M20 16H6l3 3"/>',
    "moon": '<path d="M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z"/>',
    "building": '<rect x="5" y="3" width="14" height="18" rx="1.5"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2"/>',
    "link": '<path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1"/>',
    "cpu": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "book": '<path d="M5 3h12a2 2 0 012 2v16H7a2 2 0 01-2-2z"/><path d="M5 19a2 2 0 012-2h12"/>',
    "chev": '<path d="M9 5l7 7-7 7"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "send": '<path d="M21 3L3 11l7 3 3 7z"/><path d="M10 14l11-11"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    "dollar": '<circle cx="12" cy="12" r="9"/><path d="M14.5 9a2.5 2 0 00-5 0c0 3 5 1.5 5 4.5a2.5 2 0 01-5 0M12 6.5v11"/>',
    "flag": '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z"/>',
    "msg": '<path d="M4 5h16v11H9l-5 4z"/>',
    "star": '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "bell": '<path d="M6 17V11a6 6 0 1112 0v6l2 2H4z"/><path d="M10 21h4"/>',
    "filter": '<path d="M4 5h16l-6.2 7.3V19l-3.6-1.8v-4.9z"/>',
    "eyeoff": '<path d="M3 3l18 18M10.6 5.2A9.6 9.6 0 0112 5c6 0 9.5 7 9.5 7a15 15 0 01-3 3.7M6.5 7C3.9 8.9 2.5 12 2.5 12S6 19 12 19c1.6 0 3-.4 4.2-1"/>',
    "chevl": '<path d="M15 5l-7 7 7 7"/>',
    "key": '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>',
}


def ic(n, s=20):
    return (f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{P[n]}</svg>')


def rail(active="admin", badge="3"):
    items = [("grid", "Dashboard", "dash"), ("home", "Quản lý căn", "can"), ("users", "Quản lý khách", "khach"),
             ("user", "Hồ sơ", "hs"), ("cog", "Cài đặt", "cd")]
    h = ('<aside class="dk-rail"><div class="dk-brand"><span class="dk-mark">T</span><span class="dk-brand__t">'
         '<b>TrueNest</b><small>Khanh · quản trị</small></span></div><nav>')
    for i, l, k in items:
        h += f'<div class="rl">{ic(i, 22)}<span class="rl__t">{l}</span></div>'
    h += '<div class="rl-sep"></div>'
    h += (f'<div class="rl rl--on">{ic("shield", 22)}<span class="rl__t">Quản trị</span>'
          f'<span class="rl__v">{badge}</span></div></nav></aside>')
    return h


ADMIN_MENU = [  # (icon, nhãn đủ lấy từ pages-admin3.js, nhãn ngắn cho cột 72px, khoá, ngăn cách phía trên)
    ("grid", "Tổng quan", "Tổng quan", "ov", 0),
    ("clock", "Nhật ký vận hành", "Nhật ký", "ops", 1),
    ("users", "Danh sách môi giới", "DS môi giới", "mg", 0),
    ("check", "Nhóm thử nghiệm", "Thử nghiệm", "pilot", 0),
    ("alert", "Yêu cầu hỗ trợ môi giới", "Hỗ trợ", "sup", 0),
    ("clock", "Dòng thời gian", "Thời gian", "tl", 0),
    ("zap", "Công tắc khẩn cấp", "Khẩn cấp", "sw", 1),
    ("wallet", "Tiền & gói", "Tiền & gói", "money", 0),
    ("card", "Thanh toán & khuyến mãi", "Thanh toán", "pay", 0),
    ("users", "Môi giới", "Cài MG", "broker", 0),
    ("user", "Khách thuê", "Khách thuê", "renter", 0),
    ("swap", "Ghép khách với môi giới", "Ghép khách", "match", 0),
    ("moon", "Giờ yên lặng", "Yên lặng", "quiet", 0),
    ("building", "Chấm cặp danh mục", "Kho", "kho", 0),
    ("link", "Cầu Zalo và WhatsApp", "Cầu", "bridge", 0),
    ("shield", "Chống spam & giới hạn", "Giới hạn", "spam", 0),
    ("cpu", "AI: ngân sách", "AI ngân sách", "aib", 0),
    ("cpu", "AI: lượt dùng", "AI lượt", "aiu", 0),
    ("book", "Nhật ký thay đổi", "Thay đổi", "log", 0),
]


def admin_rail(active):
    h = ('<aside class="dk-rail dk-rail--adm"><div class="dk-brand"><span class="dk-mark">T</span><span class="dk-brand__t">'
         '<b>Quản trị</b><small>Chỉ Khanh thấy</small></span></div>'
         f'<div class="rl rl--back">{ic("chevl", 20)}<span class="rl__t">Về app</span><span class="sn">Về app</span></div><div class="rl-sep"></div><nav>')
    for i, full, short, k, sep in ADMIN_MENU:
        if sep:
            h += '<div class="rl-sep rl-sep--s"></div>'
        h += (f'<div class="rl rl--s{" rl--on" if k == active else ""}">{ic(i, 20)}<span class="rl__t">{full.replace("&", "&amp;")}</span>'
              f'<span class="sn">{short.replace("&", "&amp;")}</span></div>')
    return h + '</nav></aside>'


def page(title, cls, body, scheme="dark", railh=None):
    return f'''<!doctype html>
<html lang="vi" data-scheme="{scheme}" data-palette="cl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="../../webapp/static/v3/tokens.css"><link rel="stylesheet" href="fonts.css"><link rel="stylesheet" href="wide-admin.css">
</head><body><div class="dk {cls}">{railh or rail()}{body}</div></body></html>'''


AVC = ["", "av--orange", "av--purple", "av--teal", "av--green", "av--red"]


def av(name, i=0, big=False):
    ini = "".join(w[0] for w in name.split()[-2:]).upper()
    return f'<span class="av {AVC[i % 6]}{" av--lg" if big else ""}">{ini}</span>'


def tile(label, icon, n, sub, mod="", mini=False):
    return (f'<div class="tile{" tile--" + mod if mod else ""}{" tile--mini" if mini else ""}">'
            f'<span class="tile__h">{ic(icon, 15)}{label}</span><span class="tile__n">{n}</span><span class="tile__s">{sub}</span></div>')


def trow(icon, label, sub="", val="", quiet=False):
    v = f'<span class="tr__v{" tr__v--q" if quiet else ""}">{val}</span>' if val else ""
    return (f'<div class="tr"><span class="tr__i">{ic(icon, 18)}</span><span class="tr__t"><b>{label}</b>'
            f'{"<span>" + sub + "</span>" if sub else ""}</span>{v}<span class="chev">{ic("chev", 16)}</span></div>')


def bars(vals, color, last=7):
    mx = max(vals + [1])
    return '<div class="bars">' + "".join(
        f'<i class="{"w" if i >= len(vals) - last else ""}" style="--c:var({color});height:{max(5, round(v / mx * 100))}%"></i>'
        for i, v in enumerate(vals)) + '</div>'


# ======================================================================= 1. TỔNG QUAN
def overview(scheme, menu2=False):
    def sec(t, rows):
        return f'<section><div class="sec">{t}</div><div class="card">{rows}</div></section>'
    c1 = sec("Việc cần làm", trow("clock", "Nhật ký vận hành", "3 sự kiện đang mở · mới nhất 09:42", "3"))
    c1 += sec("Môi giới", trow("users", "Danh sách môi giới") +
              trow("check", "Nhóm thử nghiệm", "Ai đã làm việc nào trong các việc cần thử") +
              trow("alert", "Yêu cầu hỗ trợ môi giới", "", "2 mới"))
    c1 += sec("Khi có sự cố", trow("zap", "Công tắc khẩn cấp", "Bật tắt nhanh khi có sự cố"))
    c2 = sec("Tiền", trow("wallet", "Tiền &amp; gói", "Giá Premium, dùng thử, phí khách TrueNest", "2 đã đổi") +
             trow("card", "Thanh toán &amp; khuyến mãi", "Tài khoản nhận phí, thưởng giới thiệu"))
    c2 += sec("Môi giới và khách", trow("users", "Môi giới", "Gửi nhóm, tin đăng mỗi giờ") +
              trow("user", "Khách thuê", "Tin nhắn, hạn và số lần yêu cầu") +
              trow("swap", "Ghép khách với môi giới", "Mời môi giới, ưu tiên, đánh giá") +
              trow("moon", "Giờ yên lặng", "Giờ bot không nhắn"))
    c2 += sec("Kho", trow("building", "Danh mục cho thuê công khai", "Chấm cặp, tình hình, tin cũ, số liệu", "3 nhóm chờ chấm"))
    c3 = sec("Cầu Zalo/WA", trow("link", "Cầu Zalo và WhatsApp", "Ghép tài khoản Zalo phụ"))
    c3 += sec("Giới hạn", trow("shield", "Chống spam &amp; giới hạn", "Trần ảnh, nhắc việc, tin lạc đề"))
    c3 += sec("AI", trow("cpu", "AI: ngân sách", "Tiền AI tối đa mỗi ngày") + trow("cpu", "AI: lượt dùng", "Số lượt AI tối đa mỗi ngày"))
    c3 += sec("Hệ thống", trow("book", "Nhật ký thay đổi", "Lần đổi cuối 10:15 hôm nay", "14", quiet=True))
    s = f'<div class="ov__col">{c1}</div><div class="ov__col">{c2}</div><div class="ov__col ov__col--3">{c3}</div>'
    main = (f'<main class="dk-main"><div class="ov"><div class="ov__top"><div><h1>Quản trị</h1><p>Chỉ Khanh thấy trang này</p></div></div>'
            f'<div class="ov__cols">{s}</div>'
            f'<p class="hint">{ic("bell", 16)}<span>Bot và mini app dùng giá trị mới trong vài giây, không cần khởi động lại. '
            f'Token, khoá API và ID chat vẫn ở tệp .env.</span></p></div></main>')
    return page("Quản trị: tổng quan", "dk--one", main, scheme, admin_rail("ov") if menu2 else None)


# ======================================================================= 2. DANH SÁCH MG + CHI TIẾT
def brokers():
    rows = [("Nguyễn Hải Yến", "Premium", "open", "24 căn · hoạt động 12 phút trước", "9", "", 0),
            ("Lê Quốc Bảo", "Dùng thử", "soon", "17 căn · hoạt động 2 giờ trước", "3", "Nợ phí", 1),
            ("Trần Minh Châu", "Premium", "open", "41 căn · hoạt động 25 phút trước", "14", "", 2),
            ("Phạm Thu Hà", "Miễn phí", "", "8 căn · hoạt động 1 ngày trước", "1", "Mới 7 ngày", 3),
            ("Võ Đình Khoa", "Miễn phí", "", "12 căn · hoạt động 3 ngày trước", "0", "Bị báo tin sai", 4),
            ("Đặng Ngọc Lan", "Premium", "open", "30 căn · hoạt động 40 phút trước", "6", "Sắp hết hạn · 5 ngày", 5),
            ("Hoàng Gia Bảo", "Miễn phí", "", "5 căn · hoạt động 6 ngày trước", "0", "", 0),
            ("Bùi Thanh Tâm", "Dùng thử", "soon", "11 căn · hoạt động hôm qua", "2", "", 2),
            ("Ngô Phương Anh", "Miễn phí", "", "3 căn · hoạt động 9 ngày trước", "0", "Ngoài nhóm", 3)]
    lst = ('<section class="dk-list"><div class="ph"><div><h1>Danh sách môi giới</h1><small>Quản trị · 126 môi giới đã đăng ký</small></div></div>'
           '<div style="padding:12px 16px 0"><div class="tiles tiles--s">'
           + tile("Tổng", "users", "126", "", mini=True) + tile("7 ngày", "clock", "58", "hoạt động", mini=True)
           + tile("Premium", "star", "19", "7 dùng thử", mini=True) + tile("Chú ý", "alert", "6", "cần xem", "hot", mini=True) +
           '</div></div>'
           f'<div class="search">{ic("search", 18)}<span>Tìm theo tên hoặc số điện thoại</span></div>'
           '<div class="chips"><span class="chip chip--on">Tất cả</span><span class="chip">Đang hoạt động</span><span class="chip">Cần chú ý</span><span class="chip">Premium</span></div>')
    for n, tier, tc, line, w7, flag, i in rows:
        sel = " cr--sel" if n == "Lê Quốc Bảo" else ""
        fl = f'<span class="flag{" flag--soon" if "Mới" in flag or "Sắp" in flag or "Ngoài" in flag else ""}">{flag}</span>' if flag else ""
        lst += (f'<div class="cr{sel}">{av(n, i)}<span class="cr__b"><b><span class="t">{n}</span>'
                f'<span class="pill pill--{tc} wo">{tier}</span></b><span><span class="tn">{tier} · </span>{line}</span></span>'
                f'<span class="cr__r"><span class="num">{w7}</span><small class="lbl">căn mới 7 ngày</small>{fl}</span></div>')
    lst += '<p class="note" style="padding:0 16px 20px">Cột phải: căn mới 7 ngày. Nhãn «Ngoài nhóm» cho biết môi giới đã rời nhóm thử nghiệm. Cuộn tới cuối để tải thêm.</p></section>'
    rnd = random.Random(7)
    ch = [[max(0, int(rnd.gauss(m, 1.4))) for _ in range(30)] for m in (1, 2, 0.8)]
    charts = ('<div class="tiles charts3" style="grid-template-columns:repeat(3,1fr);margin-top:0">' + "".join(
        f'<div class="card chart"><div class="chart__h"><span>{t}</span><b>{sum(v)}</b></div>{bars(v, c)}'
        f'<div class="axis"><span>8/11</span><span>22/11</span><span>7/12</span></div></div>'
        for t, v, c in (("Căn mới", ch[0], "--acc-blue"), ("Gửi khách", ch[1], "--acc-orange"), ("Lịch xem đặt", ch[2], "--acc-green"))) + '</div>')
    det = (f'<section class="dk-detail"><div class="ph"><div><h1>Lê Quốc Bảo</h1><small>Danh sách môi giới › chi tiết</small></div></div><div class="pg">'
           f'<div style="display:flex;gap:14px;align-items:center">{av("Lê Quốc Bảo", 1, True)}<span><b style="font:600 18px/24px var(--f-body)">Lê Quốc Bảo</b>'
           '<span style="display:block;color:var(--b-ink-2)">@quocbao.nhadat</span><span style="display:block;color:var(--b-ink-2)">Tham gia 12/11/2026 · 25 ngày</span></span></div>'
           '<div style="display:flex;gap:8px;margin:12px 0"><span class="pill pill--lg pill--soon">Dùng thử</span><span class="pill pill--lg pill--open">Trong nhóm thử nghiệm</span></div>'
           f'<div class="alert">{ic("alert", 20)}<div><b>Cần chú ý:</b> Nợ phí 9,5 tr quá hạn 7 ngày · 1 tin bị báo sai chưa xử lý</div></div>'
           '<div class="two"><div>'
           '<div class="sec">Liên hệ</div><div class="card">'
           f'<div class="kv">{ic("phone", 18)}<span>Điện thoại</span><b>0905 112 233</b></div>'
           f'<div class="kv">{ic("msg", 18)}<span>Kênh dùng</span><b>Telegram · Zalo</b></div>'
           f'<div class="kv">{ic("clock", 18)}<span>Hoạt động cuối</span><b>2 giờ trước</b></div></div>'
           '<div class="sec">Xem tiếp</div><div class="card">'
           + trow("clock", "Dòng thời gian", "Các cặp khách và môi giới này")
           + trow("star", "Đánh giá", "23 lượt khách chấm", "4,6 ★", quiet=True) +
           '</div></div><div>'
           '<div class="sec">Số liệu</div><div class="tiles tiles--d" style="grid-template-columns:repeat(2,1fr)">'
           + tile("Căn đang đăng", "home", "17", "trên tổng 52 căn") + tile("Căn mới 7 ngày", "plus", "3", "11 căn trong 30 ngày")
           + tile("Gửi khách", "send", "38", "lần gửi trong 30 ngày") + tile("Khách", "user", "14", "đang theo dõi")
           + tile("Lịch xem", "calendar", '9 <small>đặt</small>', "6 đã xem · 30 ngày") + tile("Deal đã chốt", "check", "2", "từ khi tham gia", "ok")
           + tile("Nợ phí", "dollar", '9,5 <small>tr</small>', "chưa thanh toán", "hot") + tile("Bị báo tin sai", "flag", "1", "chưa xử lý", "hot") +
           '</div></div></div>'
           '<div class="sec">30 ngày gần nhất (8/11 – 7/12)</div>' + charts +
           '<p class="note">Cột đậm: 7 ngày gần nhất. Chỉ xem, không có nút sửa.</p></div></section>')
    return page("Quản trị: môi giới", "", lst + det)


# ======================================================================= 3. KHO CHẤM CẶP
def kho(menu2=False):
    groups = [("Monarchy B · 2PN · Hải Châu", "12 – 12,5tr · Tin A, Tin B", "l1-1.jpg", "2 cặp", True),
              ("Vinhomes Đà Nẵng · 1PN · Sơn Trà", "9 – 9tr · 3 tin", "l5-1.jpg", "3 cặp", False),
              ("An Thượng · Studio", "6,5 – 7tr · 2 tin", "l6-1.jpg", "1 cặp", False),
              ("Sơn Thủy · 3PN · Ngũ Hành Sơn", "18 – 19tr · 2 tin", "l8-1.jpg", "1 cặp", False),
              ("Hải Châu · Nhà nguyên căn", "22tr · 2 tin", "l9-1.jpg", "1 cặp", False)]
    lst = '<section class="dk-list"><div class="ph"><div><h1>Chấm cặp kho</h1><small>Quản trị · 5 nhóm chờ chấm</small></div></div>'
    lst += f'<p class="hint" style="margin:12px 16px 10px">{ic("bell", 16)}<span>Đã đủ 5 nhóm chờ chấm: bot ops đã nhắn bạn.</span></p>'
    for t, s, im, n, sel in groups:
        lst += (f'<div class="qrow{" qrow--sel" if sel else ""}"><span class="th"><img src="{IMG}{im}" alt=""></span><span class="qrow__b"><b>{t}</b><span>{s}</span></span>'
                f'<span class="pill">{n}</span></div>')
    lst += '</section>'

    def strip(imgs, first_tag):
        out = '<div class="strip">'
        for i, im in enumerate(imgs[:3]):
            tg = '<span class="tag">Ảnh chung</span>' if i == 0 and first_tag else ""
            more = f'<span class="tag tag--more">+{len(imgs) - 3}</span>' if i == 2 and len(imgs) > 3 else ""
            out += f'<div class="ph2"><img src="{IMG}{im}" alt="">{tg}{more}<span class="tag tag--n">{i + 1}/{len(imgs)}</span></div>'
        return out + '</div>'
    duo = ('<div class="duo"><div class="side">' + strip(["l1-1.jpg", "l1-2.jpg", "l2-1.jpg", "l2-2.jpg", "l3-1.jpg"], True) +
           '<div class="side__b"><div class="side__ab">Tin A · 6 ảnh</div><div class="side__pr">12tr<small>/tháng</small></div>'
           '<div class="side__l">2PN · 65 m² · Hải Châu</div><div class="side__l">Bạch Đằng · Anh Hùng</div></div></div>'
           '<div class="side">' + strip(["l1-1.jpg", "l4-1.jpg", "l4-2.jpg", "l7-1.jpg"], True) +
           '<div class="side__b"><div class="side__ab">Tin B · 4 ảnh</div><div class="side__pr">12,5tr<small>/tháng</small></div>'
           '<div class="side__l">2PN · 72 m² · Hải Châu</div><div class="side__l">Bạch Đằng · Chị Mai</div></div></div></div>')

    def fr(label, a, b, kind="s", a_off=False, b_off=False, pick=None, note=""):
        cls = {"s": "", "d": " fr--d", "g": " fr--g"}[kind]
        ca = ' fv--off' if a_off else ""
        cb = ' fv--off' if b_off else ""
        if kind == "g":
            if a == "—":
                ca = " fv--off fv--e"; a = '—<small>sẽ bổ sung từ tin B</small>'
            else:
                cb = " fv--off fv--e"; b = '—<small>sẽ bổ sung từ tin A</small>'
        pk = ""
        if pick == "live":
            pk = '<span class="pk"><small>luôn theo tin hiện</small></span>'
        elif pick:
            sa, sb = ("on", "") if pick == "A" else ("", "on")
            pk = f'<span class="pk">Lấy từ<span class="sw"><span class="{sa}">Tin A</span><span class="{sb}">Tin B</span></span></span>'
        else:
            pk = '<span class="pk"></span>'
        return f'<div class="fr{cls}"><span class="fl">{label}</span><span class="fv{ca}">{a}</span><span class="fv{cb}">{b}</span>{pk}</div>'
    tbl = ('<div class="tbl"><div class="tbl__top"><h3>So sánh từng trường</h3><span class="mini">Chỉ hiện dòng lệch</span></div>'
           '<p class="lgd"><span><i></i>Lệch (9)</span><span><i class="g"></i>Một bên trống (5)</span></p>'
           '<div class="tbh"><span></span><div><b>Tin A</b><small>Anh Hùng · đăng 02/11</small><small class="late">19 ngày chưa xác nhận</small></div>'
           '<div><b>Tin B</b><small>Chị Mai · đăng 17/11</small><small class="late">4 ngày chưa xác nhận</small></div><span></span></div>'
           '<div class="tg"><span>Giá &amp; phí</span><small>2 lệch · 1 thiếu</small></div>'
           + fr("Giá thuê", "12tr", "12,5tr", "d", pick="live") + fr("Cọc", "1 tháng", "1 tháng")
           + fr("Thuê tối thiểu", "6 tháng", "12 tháng", "d", b_off=True, pick="A")
           + fr("Phí quản lý", "Miễn phí", "—", "g", pick="A") + fr("Điện", "3,5k/kWh", "3,5k/kWh") + fr("Nước", "100k/người", "100k/người")
           + '<div class="tg"><span>Căn</span><small>3 lệch · 2 thiếu</small></div>'
           + fr("Loại nhà", "Căn hộ", "Căn hộ") + fr("Phòng ngủ", "2", "2") + fr("Diện tích", "65 m²", "72 m²", "d", a_off=True, pick="B")
           + fr("Số căn", "—", "12A05", "g", pick="B") + fr("Toà nhà", "Monarchy B", "Monarchy", "d", b_off=True, pick="A")
           + fr("Ban công", "Đông Nam", "—", "g", pick="A") + '</div>')
    nav = (f'<div class="kho-strip qstrip"><b>Nhóm 1/5</b><span style="color:var(--b-ink-2)">Monarchy B · 2PN · Hải Châu · 2 cặp</span>'
           f'<span style="margin-left:auto;display:flex;gap:6px"><span class="mini">{ic("chevl", 16)}</span><span class="mini">{ic("chev", 16)}</span></span></div>')
    det = ('<section class="dk-detail" style="display:flex;flex-direction:column">'
           '<div class="ph"><div><h1>Cặp 1/2 · nhóm 1</h1><small>Monarchy B · 2PN · Hải Châu</small></div><span class="mini">Xem ảnh cả nhóm (10 ảnh)</span></div>'
           + nav + '<div class="pg" style="flex:1">' + duo +
           '<div class="why"><div class="cmp"><span>Máy nghi vì</span><span class="num diff">65 m²</span><span class="num diff">72 m²</span></div>'
           '<p>Chung 1 ảnh; lệch diện tích (giá, quận, số phòng ngủ giống nhau).</p></div>'
           '<div class="khoq"><span><b>Tin hiện trên kho: Tin A</b><small>còn trống, giá thấp nhất (12tr)</small></span><span class="mini">Hiện tin B</span></div>'
           '<div style="height:12px"></div>' + tbl + '</div>'
           '<div class="dock"><span class="btn btn--sec btn--narrow">Bỏ qua</span><span class="btn btn--sec">Khác căn</span><span class="btn">Cùng căn</span></div></section>')
    return page("Quản trị: chấm cặp kho", "dk--wide-list dk--kho", lst + det, "dark", admin_rail("kho") if menu2 else None)


# ======================================================================= 4. OPS
def ops():
    ev = [("urgent", "Cầu Zalo mất phiên đăng nhập", "Cầu · Khanh Do", "09:42", "Cần xử lý", True),
          ("urgent", "Khách báo đã cọc, 3 ngày chưa ghi deal", "Hệ thống · Lê Quốc Bảo", "09:15", "Cần xử lý", False),
          ("soon", "Token WhatsApp sắp hết hạn", "Cầu · WhatsApp", "08:30", "Cảnh báo", False),
          ("soon", "Lê Quốc Bảo nợ phí 9,5 tr quá 7 ngày", "Hệ thống · Lê Quốc Bảo", "07:50", "Cảnh báo", False),
          ("soon", "12 tin kho sẽ ẩn trong 3 ngày nếu chưa xác nhận", "Hệ thống · Kho", "07:00", "Cảnh báo", False),
          ("", "2 tin trong hàng đợi gửi lỗi, đã thử lại được", "Hàng đợi gửi", "Hôm qua 22:14", "Báo cáo", False),
          ("", "Cặp kho 5/5 chờ chấm: bot ops đã nhắn", "Kho", "Hôm qua 18:02", "Báo cáo", False),
          ("", "Sao lưu DB hằng ngày xong (41 MB)", "Hệ thống", "Hôm qua 04:00", "Chỉ hệ thống", False)]
    lst = ('<section class="dk-list"><div class="ph"><div><h1>Nhật ký vận hành</h1><small>Quản trị · giờ Việt Nam</small></div>'
           f'<span class="mini" style="display:flex;gap:6px;align-items:center">{ic("filter", 15)}Lọc</span></div>'
           '<div class="tabs"><span class="tab tab--on">Đang mở<small>3</small></span><span class="tab">Tất cả</span><span class="tab">Theo môi giới</span><span class="tab">Tin gửi Khanh</span></div>'
           '<div class="chips" style="padding-top:10px"><span class="chip">Mức độ: Cần xử lý, Cảnh báo ×</span><span class="chip">7 ngày ×</span></div>'
           '<div class="sec" style="margin:4px 16px 4px">Hôm nay</div>')
    for k, t, s, tm, lv, sel in ev:
        if tm.startswith("Hôm qua") and "Hôm qua" not in lst.split("Hôm nay")[-1][-200:]:
            pass
        lst += (f'<div class="cr{" cr--sel" if sel else ""}"><span class="dot dot--{k}"></span><span class="cr__b"><b><span class="t" style="white-space:normal;font-weight:500">{t}</span></b>'
                f'<span>{s}</span></span><span class="cr__r"><small class="mono">{tm}</small><span class="pill{" pill--urgent" if k == "urgent" else " pill--soon" if k == "soon" else ""}">{lv}</span></span></div>')
    lst += '<p class="note" style="padding:0 16px 20px">Chỉ hiện 200 mục mới nhất; dùng Lọc để xem cũ hơn.</p></section>'
    left = ('<div class="sechd">Tin đã gửi cho Khanh</div><div class="card"><div class="msg">'
            '<b>Bot ops nhắn cho Khanh (chủ đề Cầu)</b><br>Cầu Zalo của nick «Khanh Do» mất phiên đăng nhập sau 3 lần thử. '
            'Tin Zalo của môi giới gửi qua cầu đang nằm chờ.<div class="mask">Đã che: token hiện ***, số điện thoại hiện 090***.</div></div>'
            '<div class="kv"><span>Khanh bấm</span><b>Chưa bấm nút nào</b></div></div>'
            '<div class="sec">Diễn biến</div><div class="card"><div class="steps">'
            '<div class="step"><span class="dot dot--urgent"></span><div><b>Bot ops báo Khanh</b><span>09:42</span></div></div>'
            '<div class="step"><span class="dot dot--soon"></span><div><b>Gửi lỗi lần 3, hệ thống dừng thử</b><span>09:41</span></div></div>'
            '<div class="step"><span class="dot"></span><div><b>Gửi lỗi lần 1 và 2</b><span>09:38 · 09:40</span></div></div></div></div>')
    right = ('<div class="sechd" style="margin-top:0">Chi tiết kỹ thuật</div><div class="card"><div class="kvm">'
             '<span>Mã sự kiện</span><span class="mono" style="color:var(--b-ink)">ev_8f31c2</span><span>Nguồn</span><b style="font-weight:500">Cầu Zalo</b>'
             '<span>Lỗi</span><span class="mono" style="color:var(--b-ink)">session_expired</span><span>Số lần thử</span><b style="font-weight:500">3</b>'
             '<span>Hàng đợi</span><b style="font-weight:500">4 tin chờ gửi</b><span>Gửi cho</span><b style="font-weight:500">Khanh (bot ops)</b></div></div>'
             '<div class="sec">Sự kiện liên quan</div><div class="card">'
             '<div class="tr"><span class="dot dot--soon"></span><span class="tr__t"><b>Tin Zalo gửi lỗi: Trần Minh Châu</b><span>Cùng môi giới, ±10 phút · 09:39</span></span></div>'
             '<div class="tr"><span class="dot"></span><span class="tr__t"><b>Ghép lại Zalo: bước 1 xong</b><span>Cầu · 09:30</span></span></div></div>'
             '<div class="sec">Mở thêm</div><div class="card">' + trow("clock", "Dòng thời gian", "Từng bước giữa môi giới và khách")
             + trow("users", "Xem môi giới", "Hồ sơ, gói, lần cuối dùng bot") + '</div>')
    det = (f'<section class="dk-detail"><div class="ph"><div><h1>Cầu Zalo mất phiên đăng nhập</h1><small>Chi tiết sự kiện</small></div></div><div class="pg">'
           '<div style="display:flex;gap:8px;margin-bottom:14px"><span class="pill pill--lg pill--urgent">Cần xử lý</span><span class="pill pill--lg">Cầu</span><span class="pill pill--lg pill--soon">Đang mở · 09:42 hôm nay</span></div>'
           f'<div class="two"><div>{left}</div><div>{right}</div></div>'
           '<p class="note">Chỉ đọc. Muốn xử lý, dùng nút trên tin của bot ops.</p></div></section>')
    return page("Quản trị: nhật ký vận hành", "", lst + det)


# ======================================================================= 5. PILOT
def pilot():
    mem = [("Trần Minh Châu", "Mở Daisy 28/11", "Đã làm đủ", 6, 0), ("Nguyễn Hải Yến", "Mở Daisy 26/11", "Còn: Thử đặt lịch xem", 5, 1),
           ("Lê Quốc Bảo", "Mở Daisy 02/12", "Còn: Gửi link, Đặt lịch, Liên MG", 3, 2), ("Phạm Thu Hà", "Mở Daisy 03/12", "Còn: 4 việc", 2, 3),
           ("Võ Đình Khoa", "Mở Daisy 05/12", "Còn: 5 việc", 1, 4), ("Đặng Ngọc Lan", "Mở Daisy 05/12", "Đã làm đủ", 6, 5),
           ("Bùi Thanh Tâm", "Chưa có dữ liệu bot", "", 0, 0)]
    lst = ('<section class="dk-list"><div class="ph"><div><h1>Nhóm thử nghiệm</h1><small>Quản trị · 6 việc đo được tự động</small></div></div>'
           '<div style="padding:12px 16px 4px"><div class="tiles" style="grid-template-columns:repeat(2,1fr)">'
           + tile("Trong nhóm", "users", "14", "theo Telegram", mini=True) + tile("Đã mở Daisy", "msg", "11", "thành viên đã nhắn bot", mini=True)
           + tile("Làm đủ", "check", "3", "trên 6 việc", "ok", mini=True) + tile("Kẹt ở cổng nhóm", "alert", "2", "chưa vào nhóm hoặc đã rời", "hot", mini=True) +
           '</div></div><div class="sec" style="margin:14px 16px 6px">11 thành viên · số việc đã làm trên 6</div>')
    for n, a, b, d, i in mem:
        sel = " cr--sel" if n == "Nguyễn Hải Yến" else ""
        lst += (f'<div class="cr{sel}">{av(n, i)}<span class="cr__b"><b><span class="t">{n}</span></b><span>{a}</span><span>{b}</span></span>'
                f'<span class="score{" score--ok" if d == 6 else ""}"><b>{d}/6</b><small>việc</small></span></div>')
    lst += '<p class="note" style="padding:0 16px 20px">Danh sách gồm thành viên nhóm đã nhắn Daisy ít nhất một lần. Ngày hiện là lần đầu mở Daisy.</p></section>'
    tasks = [("Chuyển tiếp bài đăng vào bot", "12 lần", "lần đầu 27/11", True), ("Xác nhận thẻ căn", "9 lần", "lần đầu 27/11", True),
             ("Nhập khách đang tìm", "4 lần", "lần đầu 28/11", True), ("Gửi link /s/ cho khách", "3 lần", "lần đầu 29/11", True),
             ("Đăng tìm liên môi giới", "1 lần", "lần đầu 01/12", True), ("Thử đặt lịch xem", "Chưa làm", "", False)]
    tk = '<div class="card">' + "".join(
        f'<div class="task"><span class="tk{" tk--done" if d else ""}">{ic("check", 14) if d else ""}</span><span><b>{t}</b><span class="s">{c}</span></span><span class="r">{f}</span></div>'
        for t, c, f, d in tasks) + '</div>'
    logs = ('<div class="sechd" style="margin-top:0">Lỗi gần đây</div><div class="card">'
            '<div class="logline"><time>05/12 21:14</time>Không đọc được ảnh thứ 3 trong album <em>· bot nhắn MG gửi lại</em></div>'
            '<div class="logline"><time>03/12 10:02</time>Thẻ căn thiếu giá <em>· MG bổ sung sau 4 phút</em></div></div>'
            '<div class="sec">Bot đã trả lời <small>20 dòng mới nhất</small></div><div class="card">'
            '<div class="logline"><time>06/12 16:40</time>Đã lưu căn 2PN Monarchy B, 12tr. Bấm «Đúng rồi» để đăng.</div>'
            '<div class="logline"><time>06/12 16:38</time>Mình thấy 5 ảnh và 1 tin chữ, ghép thành một căn nhé.</div>'
            '<div class="logline"><time>06/12 11:20</time>Khách mới đã lưu: ngân sách 10–12tr, Hải Châu.</div>'
            '<div class="logline"><time>05/12 09:05</time>Có 3 căn hợp khách này, bấm để gửi.</div></div>')
    det = ('<section class="dk-detail"><div class="ph"><div><h1>Nguyễn Hải Yến</h1><small>Nhóm thử nghiệm › từng việc · mở Daisy 26/11</small></div>'
           '<span class="pill pill--lg pill--soon">5/6 việc</span></div><div class="pg">'
           '<div class="two"><div><div class="sechd" style="margin-top:0">Từng việc</div>' + tk +
           '<p class="note">Việc không đo được tự động hiện «không có dấu vết trong dữ liệu bot».</p></div>'
           f'<div>{logs}</div></div></div></section>')
    return page("Quản trị: nhóm thử nghiệm", "", lst + det)


# ======================================================================= 6. DÒNG THỜI GIAN
def timeline():
    pairs = [("Chị Hạnh", "Trần Minh Châu", "Báo cọc, chưa ghi deal", "3 ngày", "urgent", 0),
             ("Anh Dũng", "Lê Quốc Bảo", "Căn đổi, chưa có deal", "5 ngày", "soon", 1),
             ("Chị Vy", "Nguyễn Hải Yến", "Đã nhắc môi giới", "hôm nay", "", 2),
             ("Anh Phát", "Đặng Ngọc Lan", "Đã có deal", "", "open", 3),
             ("Chị Thảo", "Phạm Thu Hà", "", "", "", 4),
             ("Anh Long", "Bùi Thanh Tâm", "", "", "", 5)]
    lst = ('<section class="dk-list"><div class="ph"><div><h1>Dòng thời gian</h1><small>Quản trị · khách ↔ môi giới</small></div></div>'
           f'<div class="search">{ic("search", 18)}<span>Tìm khách, môi giới hoặc mã yêu cầu</span></div>'
           '<div class="chips"><span class="chip chip--on">Cặp cần xem<small>2</small></span><span class="chip">Tất cả</span></div>'
           '<p class="note" style="margin:0 16px 8px">Tín hiệu từ bộ ops chống trốn phí. Sắp theo số ngày, lâu nhất trước.</p>')
    for k, m, sg, d, tone, i in pairs:
        sel = " cr--sel" if k == "Chị Hạnh" else ""
        fl = f'<span class="flag{" flag--soon" if tone == "soon" else ""}">{sg}</span>' if tone in ("urgent", "soon") else (f'<span class="pill pill--{tone}">{sg}</span>' if sg else "")
        lst += (f'<div class="cr{sel}">{av(k, i)}<span class="cr__b"><b><span class="t">{k}</span><i style="font-style:normal;color:var(--b-ink-3)">↔</i><span class="t">{m}</span></b>'
                f'<span>Yêu cầu RQ-{4120 + i * 7} · 2PN, 10–12tr</span>{"<span style=margin-top:3px>" + fl + "</span>" if fl else ""}</span><span class="cr__r"><small>{d}</small></span></div>')
    lst += '</section>'
    evs = [("Hôm nay · 07/12", [("open", "check", "Khách báo đã cọc căn Monarchy B 12A05", "Từ lúc báo cọc: 3 ngày chưa có deal", "10:12"),
                                ("", "phone", "Khách mở số của môi giới", "Căn Monarchy B 12A05", "09:48")]),
           ("Hôm qua · 06/12", [("urgent", "alert", "Bot ops nhắn môi giới ghi giao dịch", "Mỗi cặp chỉ nhắc một lần mỗi ngày", "17:30"),
                                ("", "calendar", "Buổi xem hoàn tất", "Căn Monarchy B 12A05 · 15:00", "16:05")]),
           ("04/12", [("", "calendar", "Khách đặt lịch xem", "Từ link /s/ · căn Monarchy B 12A05", "11:20"),
                      ("", "send", "Môi giới gửi 3 căn cho khách", "Tin A, B, C đã chọn", "09:02")])]
    tl = ""
    for day, items in evs:
        tl += f'<div class="daysep">{day}</div>'
        for k, i, t, s, tm in items:
            tl += (f'<div class="ev"><span class="ev__i{" ev__i--" + k if k else ""}">{ic(i, 16)}</span><span class="ev__b"><b>{t}</b><span>{s}</span></span><time>{tm}</time></div>')
    side = ('<div class="sechd" style="margin-top:0">Tóm tắt cặp</div><div class="tiles" style="grid-template-columns:repeat(2,1fr)">'
            + tile("Căn đã chọn", "home", "3", "trong yêu cầu", mini=True) + tile("Buổi xem", "calendar", "1", "đã xem 06/12", mini=True)
            + tile("Mở số", "phone", "2", "lần", mini=True) + tile("Giao dịch", "dollar", "—", "chưa có", "hot", mini=True) + '</div>'
            '<div class="sec">Lọc theo căn</div><div class="chips" style="padding:0;flex-wrap:wrap"><span class="chip chip--on">Tất cả<small>6</small></span>'
            '<span class="chip">Monarchy B 12A05</span><span class="chip">Vinhomes 1PN</span><span class="chip">An Thượng</span></div>'
            '<p class="note">Mới nhất trên · Giờ Việt Nam (GMT+7). Mỗi cặp nhắc tối đa một lần mỗi ngày.</p>')
    det = (f'<section class="dk-detail"><div class="ph"><div><h1 class="pair" style="margin:0"><span>Chị Hạnh</span><i>↔</i><span>Trần Minh Châu</span></h1>'
           '<small>Yêu cầu RQ-4120 · báo cọc, chưa ghi deal</small></div><span class="btn">Nhắc MG ghi giao dịch</span></div><div class="pg">'
           f'<div class="two two--tl"><div><div class="card">{tl}</div></div><div>{side}</div></div></div></section>')
    return page("Quản trị: dòng thời gian", "", lst + det)


def main():
    out = {"quan-tri-tong-quan.html": overview("dark"), "quan-tri-tong-quan-sang.html": overview("light"),
           "tong-quan-menu2.html": overview("dark", True), "kho-menu2.html": kho(True), "mg.html": brokers(), "kho.html": kho(), "ops.html": ops(), "pilot.html": pilot(), "timeline.html": timeline()}
    for n, h in out.items():
        (HERE / n).write_text(h, encoding="utf8")
    print("OK", len(out))


if __name__ == "__main__":
    main()
