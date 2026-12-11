"""Dựng + chụp mẫu bản tin thị trường (10/12/2026). Số thị trường CHỈ lấy từ data.json (chạy data.py trước).
Số phần «Của bạn» là SỐ MINH HOẠ (chưa nối dữ liệu môi giới), ghi rõ trên ảnh.

Chạy từ gốc repo:  PYTHONIOENCODING=utf-8 python ui/market-bulletin-2026-12-10/build.py
"""
from __future__ import annotations

import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
S, Q = D["supply"], D["demand"]
sd, sw = S["day"], S["week"]
qd, qw = Q["day"], Q["week"]


# ---------------------------------------------------------------- định dạng số kiểu Việt
def vn(x, dec=0):
    s = f"{x:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def tr(x):  # triệu
    return vn(x, 1).rstrip("0").rstrip(",") if x is not None else "–"


def pctv(x, dec=0):
    return vn(x, dec) + "%"


def z2(p1, n1, p2, n2):
    """Kiểm chênh hai tỉ lệ; |z| >= 2 mới coi là đổi thật (ngưỡng nhiễu của bản tuần)."""
    a, b = p1 / 100, p2 / 100
    p = (a * n1 + b * n2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) or 1
    return (a - b) / se


# ---------------------------------------------------------------- số suy ra (assert để không lệch data.json)
day_chg = round(100 * (sd["n"] - sd["prev7_avg"]) / sd["prev7_avg"])
assert sd["n"] == 2075 and sd["prev7_avg"] == 2220 and day_chg == -7, (sd["n"], sd["prev7_avg"], day_chg)
p2_day, p2_30 = sd["apt_prices"]["2"]["median"], S["apt_prices_30d_before_D"]["2"]["median"]
assert (p2_day, p2_30) == (20.0, 18.0)
wk_chg = round(100 * (sw["n"] - sw["prev_n"]) / sw["prev_n"])
q_chg = qw["n"] - qw["prev_n"]
foreign_pct = round(100 * qw["foreign"] / qw["n"])
assert (qw["n"], qw["prev_n"], foreign_pct) == (411, 397, 59)
topics = qw["topics"]
for t in topics:
    t["z"] = z2(t["pct"], qw["n"], t["prev_pct"], qw["prev_n"])
moved = [t for t in topics if abs(t["z"]) >= 2]
assert {t["id"] for t in moved} == {"kitchen", "deposit"}, [(t["id"], round(t["z"], 2)) for t in topics]
T = {t["id"]: t for t in topics}
for _k, _v in {"ask_photos": "Xin ảnh kèm giá", "kitchen": "Bếp riêng", "light": "Ánh sáng, cửa sổ"}.items():
    T[_k]["vi"] = _v
bud, ap = qw["budget"], sw["apt_prices"]
assert (bud["2"]["median"], ap["2"]["median"]) == (16.0, 20.0)
any_area = qw["areas"]["any_area"]


# ---------------------------------------------------------------- khung HTML
ICON = {
    "list": '<svg viewBox="0 0 24 24"><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/></svg>',
    "user": '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>',
    "tag": '<svg viewBox="0 0 24 24"><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg>',
    "home": '<svg viewBox="0 0 24 24"><path d="M3 11 12 4l9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
    "help": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6V14M12 17h.01"/></svg>',
    "wifi": '<svg viewBox="0 0 24 24"><path d="M5 12.5a10 10 0 0 1 14 0M8.5 16a5 5 0 0 1 7 0M2 9a15 15 0 0 1 20 0M12 19.5h.01"/></svg>',
    "bolt": '<svg viewBox="0 0 24 24"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg>',
    "snow": '<svg viewBox="0 0 24 24"><path d="M12 2v20M4 7l16 10M20 7 4 17M9 4l3 2 3-2M9 20l3-2 3 2"/></svg>',
    "desk": '<svg viewBox="0 0 24 24"><path d="M3 8h18M5 8v11M19 8v11M5 13h6"/></svg>',
    "cal": '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
    "cam": '<svg viewBox="0 0 24 24"><path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/></svg>',
    "wifi_off": '<svg viewBox="0 0 24 24"><path d="M2 2l20 20M8.5 16a5 5 0 0 1 7 0M5 12.5a10 10 0 0 1 5-2.7M12 19.5h.01M16.7 10.3A10 10 0 0 1 19 12.5"/></svg>',
    "lock": '<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
    "clock": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
}


def page(body, scheme="light"):
    return f"""<!doctype html><html lang="vi" data-palette="cl" data-scheme="{'dark' if scheme == 'dark' else 'light'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=390"><link rel="stylesheet" href="../../webapp/static/v3/tokens.css"><link rel="stylesheet" href="mock.css"></head>
<body><div class="tg"><span>‹ Quay lại</span><span>⋯</span></div><div class="wrap">{body}</div></body></html>"""


def head(tab):
    tabs = "".join(f'<b class="{"on" if i == tab else ""}">{t}</b>' for i, t in enumerate(["Nên làm", "Thị trường", "Số liệu"]))
    return ('<h1>Thị trường cho thuê</h1><div class="sub">Đà Nẵng · số từ các nhóm Facebook TrueNest theo dõi</div>'
            f'<div class="seg">{tabs}</div>')


def tile(icon, acc, label, value, sub):
    return (f'<div class="tile"><div class="l"><span class="ic a-{acc}">{ICON[icon]}</span>{label}</div>'
            f'<div class="v num">{value}</div><div class="s">{sub}</div></div>')


def bar(label, pct, scale, right=None, cls="", chip=""):
    w = max(2, min(100, 100 * pct / scale))
    return (f'<div class="bar"><span class="t">{label}</span><span class="tr"><i class="{cls}" style="width:{w:.0f}%"></i></span>'
            f'<span class="p num">{right or pctv(pct, 1 if pct < 10 else 0)}</span>{chip}</div>')


def pair(label, a, b, scale):
    wa, wb = max(2, 100 * a / scale), max(2, 100 * b / scale)
    return (f'<div class="bar bar2"><span class="t">{label}</span><span><span class="tr" style="display:block"><i style="width:{wa:.0f}%"></i></span>'
            f'<span class="tr" style="display:block"><i class="o" style="width:{wb:.0f}%"></i></span></span>'
            f'<span class="p num" style="font-size:12px;line-height:14px">{pctv(a)}<br>{pctv(b)}</span></div>')


# ---------------------------------------------------------------- 02/03 Bản ngày
def daily():
    p = sd["apt_prices"]; p30 = S["apt_prices_30d_before_D"]
    rows = ""
    for k, nm in (("studio", "Studio"), ("1", "1 phòng ngủ"), ("2", "2 phòng ngủ"), ("3+", "3 phòng trở lên")):
        a, b, n = p[k]["median"], p30[k]["median"], p[k]["n"]
        chg = ""
        if n >= 30 and abs(a - b) / b >= 0.05:  # đổi < 5% coi như đứng giá
            chg = f' <span class="pill {"up" if a > b else "dn"}">{"▲" if a > b else "▼"} {tr(abs(a - b))} tr</span>'
        thin = " · ít tin" if n < 30 else ""
        rows += f'<tr><td>{nm}{chg}</td><td class="num">{tr(a)} tr</td><td class="num">{tr(b)} tr</td><td class="n">{vn(n)} tin{thin}</td></tr>'
    dist = "".join(bar(k, v, 40, cls="") for k, _, v in sd["districts"][:6])
    f = sd["fields"]
    gaps = (bar("Có giá", f["price"], 100) + bar("Ngày trống", f["availability"], 100) +
            bar("Bếp", f["kitchen"], 100) + bar("Thời hạn thuê", f["contract_term"], 100, cls="o") +
            bar("Wifi", f["wifi"], 100, cls="o") + bar("Giá đã gồm gì", f["price_includes"], 100, cls="o"))
    body = (head(2) +
            f'<div class="lead">Hôm qua tin cho thuê mới ít hơn trung bình 7 ngày {abs(day_chg)}%; căn hộ 2 phòng ngủ chào giá {tr(p2_day)} triệu, cao hơn trung vị 30 ngày qua ({tr(p2_30)} triệu).'
            '<small>Thứ Bảy 28/11 · cập nhật 07:00 sáng nay</small></div>'
            '<div class="tiles">' +
            tile("list", "blue", "Tin cho thuê mới", vn(sd["n"]), f"Trung bình 7 ngày: {vn(sd['prev7_avg'])}") +
            tile("user", "purple", "Khách tìm nhà", vn(qd["n"]), f"Trung bình 7 ngày: {vn(round(qd['prev7_avg']))}") +
            '</div>'
            '<div class="sec">Giá chào thuê căn hộ (trung vị)</div><div class="card"><table class="t"><tr><th></th><th>Hôm qua</th><th>30 ngày</th><th></th></tr>' + rows + '</table></div>'
            '<div class="sec">Tin mới theo quận</div><div class="card" style="padding:6px 14px">' + dist + '</div>'
            '<div class="sec">Tin hôm qua có ghi</div><div class="card" style="padding:6px 14px">'
            f'<p class="k">Khách hỏi thời hạn thuê nhiều nhất (57%), nhưng chỉ {pctv(f["contract_term"], 1)} tin ghi.</p>' + gaps + '</div>'
            '<p class="foot">Đếm tin đăng trong 19 nhóm Facebook cho thuê Đà Nẵng, đã bỏ tin trùng. Giá là giá chào trên tin, không phải giá chốt. Căn hộ gồm cả studio.</p>')
    return body


# ---------------------------------------------------------------- 05/06 Bản tuần
def weekly_top():
    chip = lambda t: (f'<span class="chip"><span class="pill {"up" if t["delta_pp"] > 0 else "dn"}">'
                      f'{"▲" if t["delta_pp"] > 0 else "▼"} {vn(abs(t["delta_pp"]), 1)} điểm so với tuần trước</span></span>') if abs(t["z"]) >= 2 else ""
    top8 = sorted(topics, key=lambda t: -t["n"])[:6]
    extra = [t for t in moved if t not in top8]
    bars = "".join(bar(t["vi"], t["pct"], 70, chip=chip(t)) for t in top8 + extra)
    k, dp = T["kitchen"], T["deposit"]
    body = (head(1) +
            f'<div class="lead">Tuần 22–28/11 có {vn(qw["n"])} khách đăng tìm nhà, {foreign_pct}% viết tiếng nước ngoài. Khách nhắc tới cọc nhiều hơn tuần trước, nhắc tới bếp ít hơn.'
            '<small>Bản tuần · gửi sáng Thứ Hai 30/11</small></div>'
            '<div class="tiles">' +
            tile("user", "purple", "Khách tìm nhà", vn(qw["n"]), f"Tuần trước: {vn(qw['prev_n'])}") +
            tile("list", "blue", "Tin cho thuê mới", vn(sw["n"]), f"Tuần trước: {vn(sw['prev_n'])} ({'+' if wk_chg > 0 else '−'}{abs(wk_chg)}%)") +
            '</div>'
            '<div class="sec">Khách nhắc gì nhiều nhất</div><div class="card" style="padding:6px 14px">'
            f'<p class="k">Mỗi khách nêu trung bình {vn(qw["req_mean"], 1)} yêu cầu ngoài giá, số phòng và khu.</p>' + bars +
            '</div><p class="foot">% trên số bài khách đăng tìm nhà trong tuần. Chỉ ghi «so với tuần trước» khi chênh đủ lớn để không phải do ngẫu nhiên.</p>')
    return body


def weekly_more():
    rows = ""
    for kk, nm in (("studio/0", "Studio"), ("1", "1 phòng ngủ"), ("2", "2 phòng ngủ"), ("3+", "3 phòng trở lên")):
        b = bud[kk]; a = ap["studio" if kk == "studio/0" else kk]
        thin = " · ít" if b["n"] < 30 else ""
        rows += f'<tr><td>{nm}</td><td class="num">{tr(b["median"])} tr</td><td class="num">{tr(a["median"])} tr</td><td class="n">{b["n"]} khách{thin}</td></tr>'
    f = sw["fields"]
    gap = (pair("Thời hạn thuê", T["lease_term"]["pct"], f["contract_term"], 70) +
           pair("Giá điện nước", T["utilities"]["pct"], f["price_includes"], 70) +
           pair("Wifi", T["wifi"]["pct"], f["wifi"], 70) +
           pair("Cho nuôi thú cưng", T["pets"]["pct"], f["pets_allowed"], 70))
    sup = {k: v for k, _, v in sw["districts"]}
    areas = "".join(pair(k, round(100 * n / any_area), sup.get(k, 0), 70) for k, n, _ in qw["areas"]["districts"][:3])
    body = (head(1) +
            '<div class="sec" style="margin-top:4px">Khách chịu trả so với giá chào</div><div class="card"><p class="k">'
            f'Khách tìm căn 2 phòng ngủ chịu trả trung vị {tr(bud["2"]["median"])} triệu; căn hộ 2 phòng ngủ đang chào {tr(ap["2"]["median"])} triệu.</p>'
            '<table class="t"><tr><th></th><th>Khách</th><th>Giá chào</th><th></th></tr>' + rows + '</table></div>'
            '<div class="sec">Khách hỏi, tin đăng có ghi không</div><div class="card" style="padding:6px 14px">'
            '<div class="legend"><span><i></i>Khách nhắc</span><span><i class="o"></i>Tin đăng có ghi</span></div>' + gap + '</div>'
            '<div class="sec">Khu khách tìm và khu có tin</div><div class="card" style="padding:6px 14px">'
            f'<p class="k">{pctv(round(100 * any_area / qw["n"]))} khách có nêu khu; nhiều khách nêu hơn một khu.</p>'
            '<div class="legend"><span><i></i>Khách nêu khu này</span><span><i class="o"></i>Phần tin đăng</span></div>' + areas + '</div>'
            '<p class="foot">Giá chào: căn hộ và studio trên tin cho thuê trong tuần. Khách: ngân sách ghi trong bài, mọi loại nhà.</p>')
    return body


# ---------------------------------------------------------------- 07/08 Của bạn (SỐ MINH HOẠ)
def mine_top():
    rows = [("Căn 2PN Võ Nguyên Giáp", "2 phòng ngủ · Sơn Trà", "22 tr", ("up", "Cao hơn giá chào 10%")),
            ("Studio Nguyễn Văn Thoại", "Studio · Ngũ Hành Sơn", "8,5 tr", ("ok", "Ngang giá chào")),
            ("Sông Hàn Residence 1PN", "1 phòng ngủ · Hải Châu", "10 tr", ("dn", "Thấp hơn giá chào 17%"))]
    lr = "".join(f'<div class="lr"><span class="ph">{ICON["cam"]}</span><span class="b"><div class="l1">{a}</div><div class="l2">{b}</div>'
                 f'<div class="l3"><span class="pill {c[0]}">{c[1]}</span></div></span><span class="side"><span class="pr num">{p}</span><small>giá của bạn</small></span></div>'
                 for a, b, p, c in rows)
    body = (head(2) + '<div class="draft">Số minh hoạ để duyệt bố cục, chưa nối dữ liệu thật.</div>'
            '<div class="lead">Tuần này 23 khách tìm đúng loại căn bạn đang có. 1 căn chào cao hơn thị trường, 5 căn chưa ghi wifi.'
            '<small>Chỉ bạn thấy phần này</small></div>'
            '<div class="tiles">' + tile("user", "purple", "Khách hợp căn", "23", "Theo khu, số phòng, ngân sách") +
            tile("home", "green", "Căn đang đăng", "12", "3 căn có khách hỏi tuần này") + '</div>'
            '<div class="sec">Căn của bạn so với giá chào</div><div class="rows">' + lr + '</div>')
    return body


def mine_more():
    miss = [("wifi", "Wifi", 5, T["wifi"]["pct"]), ("bolt", "Giá đã gồm điện nước", 9, T["utilities"]["pct"]),
            ("desk", "Chỗ làm việc", 11, T["workspace"]["pct"]), ("snow", "Điều hoà", 4, T["aircon"]["pct"])]
    lr = "".join(f'<div class="lr"><span class="ico">{ICON[i]}</span><span class="b"><div class="l1">{nm}</div>'
                 f'<div class="l2">{pctv(round(p))} khách nhắc tới</div></span><span class="side"><span class="pr num">{n}</span><small>căn chưa ghi</small></span><span class="chev">›</span></div>'
                 for i, nm, n, p in miss)
    want = [("1 phòng ngủ · Sơn Trà · ≤ 12 tr", 9, 2), ("Studio · Ngũ Hành Sơn · ≤ 8 tr", 8, 1), ("2 phòng ngủ · Sơn Trà · 15–20 tr", 6, 1)]
    lw = "".join(f'<div class="lr"><span class="ico">{ICON["user"]}</span><span class="b"><div class="l1">{a}</div>'
                 f'<div class="l2">Bạn có {m} căn loại này</div></span><span class="side"><span class="pr num">{n}</span><small>khách</small></span></div>'
                 for a, n, m in want)
    body = (head(2) + '<div class="draft">Số minh hoạ để duyệt bố cục, chưa nối dữ liệu thật.</div>'
            '<div class="sec" style="margin-top:4px">Khách hay hỏi, căn chưa ghi</div><div class="rows">' + lr + '</div>'
            '<div class="sec">Khách tuần này tìm loại căn bạn có</div><div class="rows">' + lw + '</div>'
            '<p class="foot">Chỉ đếm số khách đăng tìm nhà trong nhóm Facebook, không có tên hay số điện thoại. Chạm một dòng câu hỏi để mở danh sách căn cần bổ sung.</p>')
    return body


# ---------------------------------------------------------------- 09 Free bị khoá
def free():
    body = (head(0) +
            f'<div class="lead">Hôm qua tin cho thuê mới ít hơn trung bình 7 ngày {abs(day_chg)}%; căn hộ 2 phòng ngủ chào giá {tr(p2_day)} triệu, cao hơn trung vị 30 ngày qua ({tr(p2_30)} triệu).'
            '<small>Thứ Bảy 28/11 · cập nhật 07:00 sáng nay</small></div>'
            '<div class="lock"><div class="blur"><div class="tiles">' + tile("list", "blue", "Tin cho thuê mới", vn(sd["n"]), f"Trung bình 7 ngày: {vn(sd['prev7_avg'])}") +
            tile("user", "purple", "Khách tìm nhà", vn(qd["n"]), f"Trung bình 7 ngày: {vn(round(qd['prev7_avg']))}") + '</div>'
            '<div class="sec">Giá chào thuê căn hộ</div><div class="card" style="height:190px"></div><div class="sec">Tin mới theo quận</div><div class="card" style="height:150px"></div></div>'
            '<div class="ov"><span class="big" style="width:56px;height:56px;border-radius:28px;background:var(--b-surface-2);display:flex;align-items:center;justify-content:center;color:var(--b-ink-2)">'
            + ICON["lock"].replace("<svg", '<svg style="width:26px;height:26px;stroke:currentColor;fill:none;stroke-width:1.8"') +
            '</span><b>Bản tin thị trường đầy đủ có trong gói Premium</b><span>Gói Miễn phí xem được câu tóm tắt mỗi ngày. Premium xem đủ giá, khu, khách hỏi gì và phần riêng cho căn của bạn.</span>'
            '<a class="btn" style="width:auto;padding:11px 22px">Xem gói Premium</a></div></div>')
    return body


# ---------------------------------------------------------------- 10–13 bốn trạng thái
def loading():
    return (head(0) + '<div class="sk" style="height:86px;margin-bottom:12px"></div><div class="tiles"><div class="sk" style="height:86px"></div><div class="sk" style="height:86px"></div></div>'
            '<div class="sk" style="height:18px;width:50%;margin:18px 4px 8px"></div><div class="sk" style="height:190px"></div>'
            '<div class="sk" style="height:18px;width:40%;margin:18px 4px 8px"></div><div class="sk" style="height:150px"></div>')


def state(icon, title, text, btn=None):
    return (head(0) + f'<div class="state"><span class="big">{ICON[icon]}</span><b>{title}</b><span>{text}</span>' +
            (f'<a class="btn">{btn}</a>' if btn else "") + '</div>')


# ---------------------------------------------------------------- tin bot (khung Telegram, không phải mini app)
BOT_CSS = (HERE / "bot.css").read_text(encoding="utf-8")


def bot(day, time, html, kb, scheme):
    rows = "".join("<div>" + "".join(f"<span>{b}</span>" for b in r) + "</div>" for r in kb)
    return f"""<!doctype html><html lang="vi" class="{'dark' if scheme == 'dark' else ''}"><head><meta charset="utf-8"><meta name="viewport" content="width=390"><style>{BOT_CSS}</style></head><body>
<div class="status"></div><div class="bar"><div class="av">T</div><div><div class="nm">TrueNest Assistant</div><div class="st">bot</div></div></div>
<div class="chat"><div class="day"><span>{day}</span></div><div class="msg">{html}<div class="time">{time}</div></div><div class="kb">{rows}</div></div></body></html>"""


BOT_DAY = ("<p><b>Chào buổi sáng!</b></p>"
           "<p><b>📌 Hôm nay</b>\n• 14:00 · Xem căn Sông Hàn Residence với chị Lan</p>"
           "<p><b>👀 Khách xem căn hôm qua</b>\n• 7 lượt mở link · 2 lượt bấm liên hệ · 0 lịch hẹn</p>"
           f"<p><b>📊 Thị trường hôm qua (28/11)</b>\n• {vn(sd['n'])} tin cho thuê mới, ít hơn trung bình 7 ngày {abs(day_chg)}%\n"
           f"• {vn(qd['n'])} khách đăng tìm nhà\n• Căn hộ 2 phòng ngủ chào giá {tr(p2_day)} triệu (30 ngày qua: {tr(p2_30)} triệu)</p>")
BOT_WEEK = (f"<p><b>📈 Bản tin thị trường tuần 22–28/11</b></p>"
            f"<p>• {vn(qw['n'])} khách đăng tìm nhà (tuần trước {vn(qw['prev_n'])}), {foreign_pct}% viết tiếng nước ngoài\n"
            f"• Khách nhắc nhiều nhất: thời hạn thuê {pctv(round(T['lease_term']['pct']))}, ngày vào ở {pctv(round(T['move_in']['pct']))}, xin ảnh kèm giá {pctv(round(T['ask_photos']['pct']))}\n"
            f"• Chỉ {pctv(round(sw['fields']['contract_term']))} tin cho thuê ghi thời hạn thuê\n"
            f"• Khách tìm 2 phòng ngủ chịu trả {tr(bud['2']['median'])} triệu; căn hộ 2 phòng ngủ chào {tr(ap['2']['median'])} triệu</p>"
            "<p><b>👤 Của bạn</b>\n• 23 khách tìm đúng loại căn bạn có\n• 5 căn chưa ghi wifi, 9 căn chưa ghi giá đã gồm điện nước</p>")

def weekly():
    return weekly_top() + weekly_more().split('<div class="seg">', 1)[1].split("</div>", 1)[1]


def mine():
    return mine_top() + mine_more().split('<div class="draft">', 1)[1].split("</div>", 1)[1]



# ---------------------------------------------------------------- BẢN 2 (10/12 tối): báo cáo theo việc nên làm
AC = D["actions"]
SH = AC["budget_share_30d"]
PR = {p["g"]: p for p in AC["profiles"]}
p2, ps, p1 = PR["2"], PR["studio"], PR["1"]
FT = AC["foreign_week_topics"]
assert (p2["share_budget_ge_price_30d"], p2["supply_week"], p2["supply_share_le_price"]) == (28.8, 284, 62.3)
assert (SH["2"]["ge"]["22"], SH["2"]["ge"]["20"], SH["studio"]["ge"]["8.5"], SH["studio"]["ge"]["8"]) == (27.2, 39.4, 41.4, 49.1)
assert AC["base"]["pulse_added_distinct"] == 287  # Khanh 10/12: gộp tin tìm thuê của pulse cũ (11–18/10)
assert ps['supply_median_week'] == 8.0
assert (p1["supply_median_week"], p1["supply_share_le_price"], p1["demand_week"]) == (11.2, 37.7, 4)
r = lambda x: pctv(round(x))
st_share = round(100 * dict((k, n) for k, n, _ in qw["areas"]["districts"])["Sơn Trà"] / any_area)
st_sup = round(dict((k, v) for k, _, v in sw["districts"])["Sơn Trà"])
assert (st_share, st_sup) == (63, 29)

ACTS = [  # (tiêu đề, vì sao, nút, độ chắc)
    ("Xem lại giá căn 2PN Võ Nguyên Giáp (22 tr)",
     f"Chỉ {r(p2['share_budget_ge_price_30d'])} khách tìm 2 phòng ngủ ở Sơn Trà có ngân sách từ 22 tr. {r(p2['supply_share_le_price'])} trong {vn(p2['supply_week'])} tin cùng loại tuần này chào bằng hoặc thấp hơn. Tính mọi khu: ở 22 tr có {r(SH['2']['ge']['22'])} khách 2 phòng ngủ đủ ngân sách, hạ 20 tr là {r(SH['2']['ge']['20'])}.",
     "Sửa giá", f"{p2['demand_30d_with_budget']} khách có ngân sách, từ 11/10"),
    ("Studio Nguyễn Văn Thoại: 8 tr thay vì 8,5 tr mở thêm khách",
     f"8 tr là mốc khách studio hay đặt: {r(SH['studio']['ge']['8'])} khách studio có ngân sách từ 8 tr, chỉ {r(SH['studio']['ge']['8.5'])} từ 8,5 tr. Giá chào trung vị của {vn(ps['supply_week'])} tin studio Ngũ Hành Sơn tuần này là {tr(ps['supply_median_week'])} tr.",
     "Sửa giá", f"{SH['studio']['n']} khách có ngân sách, từ 11/10"),
    ("Ghi wifi và độ yên tĩnh cho 5 căn",
     f"Tuần này {vn(AC['foreign_week_n'])} khách viết tiếng nước ngoài: {r(FT['wifi'])} hỏi wifi, {r(FT['quiet'])} hỏi yên tĩnh. Chỉ {pctv(sw['fields']['wifi'], 1)} tin trên thị trường ghi wifi, nên căn ghi rõ sẽ trả lời trước câu khách hay hỏi.",
     "Bổ sung", f"{vn(AC['foreign_week_n'])} bài khách, tuần 22–28/11"),
    ("Gửi Sông Hàn Residence 1PN (10 tr) cho khách của bạn",
     f"Căn rẻ hơn {r(100 - p1['supply_share_le_price'])} tin 1 phòng ngủ Hải Châu tuần này (trung vị {tr(p1['supply_median_week'])} tr). Khách tự tìm 1 phòng ngủ ở Hải Châu ít ({p1['demand_week']} bài tuần này), nên gửi cho khách bạn đang có thay vì chờ.",
     "Chọn khách", f"chỉ {p1['demand_week']} bài khách tuần này: ít số"),
    ("Ghi số tháng cọc ngay trong bài đăng",
     f"Khách nhắc tới cọc tăng từ {pctv(T['deposit']['prev_pct'], 1)} lên {pctv(T['deposit']['pct'], 1)} tuần này, mức tăng vượt ngưỡng ngẫu nhiên.",
     "Bài đăng sẵn", f"{vn(qw['n'])} bài khách, so với tuần trước"),
]


def act_cards(items, start=1):
    return "".join(f'<div class="act"><span class="n">{i}</span><div class="bd"><h3>{t}</h3><p class="why">{w}</p>'
                   f'<div class="ft"><span class="sure">{s}</span><span class="go">{g} ›</span></div></div></div>'
                   for i, (t, w, g, s) in enumerate(items, start))


def todo_top():
    return (head(0) + '<div class="draft">Căn là minh hoạ; số thị trường là thật (Radar tới 28/11).</div>'
            '<div class="lead">5 việc nên làm tuần này cho 12 căn của bạn.'
            '<small>Cập nhật 07:00 sáng nay · chỉ bạn thấy</small></div>' + act_cards(ACTS) +
            '<p class="foot">Gợi ý suy ra từ số khách hỏi và giá chào trên thị trường; chưa đo được căn làm theo có cho thuê nhanh hơn hay không.</p>')


def market():
    """Tab Thị trường: chỉ phát hiện chung cho mọi môi giới (câu kết luận + số). Việc làm nằm ở tab Nên làm;
    phát hiện nào đã sinh thẻ việc thì chỉ có một dòng trỏ sang thẻ đó (Khanh 10/12)."""
    t = T["lease_term"]
    ins = lambda h, w, link=None: (f'<div class="ins"><h3>{h}</h3><p class="why2">{w}</p>' +
                                   (f'<span class="lk">→ Việc số {link} cho căn của bạn</span>' if link else "") + '</div>')
    return (head(1) +
            '<div class="lead">Tuần 22–28/11: 5 điều đáng biết về thị trường cho thuê Đà Nẵng.<small>Bản tuần · gửi sáng Thứ Hai 30/11</small></div>' +
            ins("Khách hỏi thời hạn thuê nhiều nhất, tin đăng hầu như không ghi",
                f'{r(t["pct"])} khách nhắc thời hạn thuê, chỉ {pctv(sw["fields"]["contract_term"], 1)} tin ghi. Khách viết tiếng nước ngoài: {r(FT["lease_term"])}.') +
            ins("Căn 2 phòng ngủ: khách trả thấp hơn giá chào khoảng 4 tr",
                f'Khách tìm 2 phòng ngủ chịu trả trung vị {tr(bud["2"]["median"])} tr; căn hộ 2 phòng ngủ chào {tr(ap["2"]["median"])} tr. Chỉ {r(SH["2"]["ge"]["20"])} khách 2 phòng ngủ có ngân sách từ 20 tr.', 1) +
            ins("Sơn Trà: nhiều khách, ít tin",
                f'{r(st_share)} khách có nêu khu nhắc tới Sơn Trà, nhưng Sơn Trà chỉ chiếm {r(st_sup)} tin đăng.') +
            ins("Khách nước ngoài hỏi những thứ tin đăng ít ghi",
                f'{foreign_pct}% bài khách viết tiếng nước ngoài. Trong đó {r(FT["wifi"])} hỏi wifi, {r(FT["quiet"])} hỏi yên tĩnh, {r(FT["workspace"])} hỏi chỗ làm việc; chỉ {pctv(sw["fields"]["wifi"], 1)} tin ghi wifi.', 3) +
            ins("Khách hỏi về cọc nhiều hơn",
                f'Khách nhắc tới cọc tăng từ {pctv(T["deposit"]["prev_pct"], 1)} lên {pctv(T["deposit"]["pct"], 1)} so với tuần trước, mức tăng vượt ngưỡng ngẫu nhiên.', 5) +
            '<p class="foot">Nguồn: bài khách tìm nhà và tin cho thuê trong 19 nhóm Facebook Đà Nẵng mà TrueNest theo dõi. Tỉ lệ khách tính trên bài khách đăng trong tuần.</p>')


def free2():
    return (head(0) + '<div class="lead">5 việc nên làm tuần này cho căn của bạn.<small>Cập nhật 07:00 sáng nay</small></div>'
            + act_cards(ACTS[:1]) +
            '<div class="lock"><div class="blur">' + act_cards(ACTS[1:3], 2) + '</div>'
            '<div class="ov"><b>4 việc còn lại có trong gói Premium</b><span>Premium xem đủ việc nên làm cho từng căn, bản tin thị trường tuần và số liệu.</span>'
            '<a class="btn" style="width:auto;padding:11px 22px">Xem gói Premium</a></div></div>')


BOT_DAY2 = ("<p><b>Chào buổi sáng!</b></p>"
            "<p><b>📌 Hôm nay</b>\n• 14:00 · Xem căn Sông Hàn Residence với chị Lan</p>"
            "<p><b>👀 Khách xem căn hôm qua</b>\n• 7 lượt mở link · 2 lượt bấm liên hệ · 0 lịch hẹn</p>"
            f"<p><b>📊 Thị trường hôm qua: 2 việc cho căn của bạn</b>\n"
            f"• {p2['demand_day']} khách mới tìm 2 phòng ngủ Sơn Trà. Căn 2PN Võ Nguyên Giáp 22 tr cao hơn ngân sách của {r(100 - p2['share_budget_ge_price_30d'])} khách loại này: xem lại giá\n"
            f"• {ps['demand_day']} khách mới tìm studio Ngũ Hành Sơn: đăng lại bài Studio Nguyễn Văn Thoại hôm nay</p>")
BOT_WEEK2 = ("<p><b>📈 Tuần 22–28/11: 5 việc nên làm</b></p>"
             f"<p>1. Căn 2PN Võ Nguyên Giáp 22 tr: chỉ {r(p2['share_budget_ge_price_30d'])} khách 2 phòng ngủ Sơn Trà đủ ngân sách. Xem lại giá\n"
             f"2. Studio Nguyễn Văn Thoại: 8 tr thay vì 8,5 tr, khách đủ ngân sách tăng từ {r(SH['studio']['ge']['8.5'])} lên {r(SH['studio']['ge']['8'])}\n"
             f"3. Ghi wifi cho 5 căn: {r(FT['wifi'])} khách nước ngoài hỏi wifi\n"
             "4. Gửi Sông Hàn Residence 1PN cho khách của bạn\n"
             "5. Ghi số tháng cọc trong bài đăng</p>"
             f"<p><b>Thị trường:</b> {r(T['lease_term']['pct'])} khách hỏi thời hạn thuê, chỉ {pctv(round(sw['fields']['contract_term']))} tin ghi.</p>")




# ---------------------------------------------------------------- tab Số liệu: phương án A «Tra giá», phương án B «Số liệu tuần»
SG = D["supply_grid"]["cells"]
DG = AC["demand_grid"]
assert {k: SG["Sơn Trà|2"][k] for k in ("n", "p25", "median", "p75")} == {"n": 1358, "p25": 15.0, "median": 20.0, "p75": 25.0}
assert (DG["Sơn Trà|2"]["n"], DG["Sơn Trà|2"]["n_budget"], DG["Sơn Trà|2"]["median"]) == (73, 52, 16.0)
DISTS = ["Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Thanh Khê", "Cẩm Lệ", "Liên Chiểu"]


BIN4 = [("< 8", [0, 1], 4, 8), ("8–12", [2, 3], 8, 12), ("12–16", [4, 5], 12, 16), ("16–20", [6, 7], 16, 20), ("20–24", [8, 9], 20, 24),
        ("24–28", [10, 11], 24, 28), ("28–32", [12, 13], 28, 32), ("32–36", [14, 15], 32, 36), ("36–40", [16, 17], 36, 40), ("≥ 40", [18], 40, 44)]


def mirror(sh, dh, smed, dmed, tip_bin=4):
    """Biểu đồ đối xứng: % tin theo mức giá chào (trên trục) và % khách theo ngân sách (dưới trục), cùng một trục giá.
    Hai chuỗi chuẩn hoá về % của chính nó để so hình dạng (số tin và số khách chênh nhau nhiều)."""
    S = [sum(sh[i] for i in ix) for _, ix, _, _ in BIN4]
    Dm = [sum(dh[i] for i in ix) for _, ix, _, _ in BIN4]
    W, L, R, mid = 340, 6, 6, 116
    H = 2 * mid + 10
    bw = (W - L - R) / len(BIN4)
    top = max(S + Dm)
    h = lambda v: (mid - 22) * v / top
    xv = lambda v: L + bw * (min(max(v, 4), 44) - 4) / 4
    g = []
    tb = BIN4[tip_bin]
    for i, (lab, _, lo, hi) in enumerate(BIN4):
        x = L + bw * i + 1
        w = bw - 2
        hs, hd = h(S[i]), h(Dm[i])
        if hs > 0:
            g.append(f'<path class="bs" d="M{x:.1f},{mid - 1} v{-(hs - 4):.1f} q0,-4 4,-4 h{w - 8:.1f} q4,0 4,4 v{hs - 4:.1f} z"/>' if hs > 4 else
                     f'<rect class="bs" x="{x:.1f}" y="{mid - 1 - hs:.1f}" width="{w:.1f}" height="{hs:.1f}"/>')
        if hd > 0:
            g.append(f'<path class="bd" d="M{x:.1f},{mid + 13} v{hd - 4:.1f} q0,4 4,4 h{w - 8:.1f} q4,0 4,-4 v{-(hd - 4):.1f} z"/>' if hd > 4 else
                     f'<rect class="bd" x="{x:.1f}" y="{mid + 13:.1f}" width="{w:.1f}" height="{hd:.1f}"/>')
        if 0 < i:
            g.append(f'<text x="{L + bw * i:.1f}" y="{mid + 10}" text-anchor="middle">{lo}</text>')
    g.append(f'<line class="ax" x1="{L}" x2="{W - R}" y1="{mid - 1}" y2="{mid - 1}"/><line class="ax" x1="{L}" x2="{W - R}" y1="{mid + 13}" y2="{mid + 13}"/>')
    xs_, xd_ = xv(smed), xv(dmed)
    g.append(f'<line class="md" x1="{xs_:.1f}" x2="{xs_:.1f}" y1="16" y2="{mid - 1}"/><text class="v" x="{xs_ + 4:.1f}" y="12">Giá chào {tr(smed)} tr</text>')
    g.append(f'<line class="md" x1="{xd_:.1f}" x2="{xd_:.1f}" y1="{mid + 13}" y2="{H - 2}"/><text class="v" x="{xd_ - 4:.1f}" y="{H - 1}" text-anchor="end">Khách {tr(dmed)} tr</text>')
    tip = (f'<div class="tip" style="left:{(L + bw * tip_bin + bw / 2) / W * 100 - 30:.0f}%;top:-34px"><b>{tb[0]} tr</b> · {r(S[tip_bin])} tin · {r(Dm[tip_bin])} khách</div>')
    return (f'<div style="position:relative;margin-top:34px">{tip}<svg class="mirror" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Phân bố giá chào và ngân sách khách theo mức giá">{"".join(g)}</svg></div>')


def lookup_top(dist="Sơn Trà", g="2"):
    sc, dc = SG[f"{dist}|{g}"], DG[f"{dist}|{g}"]
    chips_d = "".join(f'<b class="{"on" if d == dist else ""}">{d}</b>' for d in DISTS)
    chips_g = "".join(f'<b class="{"on" if k == g else ""}">{n}</b>' for k, n in (("studio", "Studio"), ("1", "1 PN"), ("2", "2 PN"), ("3+", "3 PN+")))
    levels = [14, 16, 18, 20, 22, 25]
    lv = "".join(f'<div class="lv"><span class="num">{L} tr</span><span class="tr"><i style="width:{dc["ge"][str(L)]:.0f}%"></i></span>'
                 f'<span class="p num">{r(dc["ge"][str(L)])}</span></div>' for L in levels)
    return (head(2) +
            '<div class="lbl">Quận</div><div class="chips">' + chips_d + '</div>'
            '<div class="lbl">Số phòng ngủ</div><div class="chips">' + chips_g + '</div>'
            '<div class="sec">Giá chào và khách chịu trả</div><div class="card" style="padding:12px 14px">'
            '<div class="pair2">'
            f'<div><span class="k2"><i></i>Giá chào trung vị</span><span class="num">{tr(sc["median"])} tr</span><small>{vn(sc["n"])} tin · 30 ngày</small></div>'
            f'<div><span class="k2"><i class="o"></i>Khách chịu trả trung vị</span><span class="num">{tr(dc["median"])} tr</span><small>{dc["n_budget"]} khách ghi ngân sách</small></div>'
            '</div>' + mirror(sc["hist"], dc["hist"], sc["median"], dc["median"]) +
            '<p class="foot" style="margin:6px 0 0">Trục giữa: mức giá (triệu, mỗi cột 4 tr). Trên trục: % tin theo giá chào. Dưới trục: % khách theo ngân sách. Chạm một cột để xem số.</p></div>'
            '<div class="sec">Đặt giá này thì bao nhiêu % khách đủ ngân sách</div><div class="card" style="padding:8px 14px">' + lv + '</div>')


def lookup_more(g="2"):
    rows = ""
    for d in DISTS:
        sc, dc = SG.get(f"{d}|{g}"), DG.get(f"{d}|{g}", {"n_budget": 0})
        kh = f'{tr(dc["median"])} tr' if dc["n_budget"] >= 30 else '<span class="n">ít khách</span>'
        rows += (f'<tr><td>{d}</td><td class="num">{tr(sc["median"])} tr</td><td class="n">{tr(sc["p25"])}–{tr(sc["p75"])}</td>'
                 f'<td class="num">{kh}</td></tr>')
    return (head(2) + '<div class="sec" style="margin-top:4px">2 phòng ngủ: so các quận</div><div class="card"><table class="t">'
            '<tr><th></th><th>Giá chào</th><th>Phần lớn</th><th>Khách trả</th></tr>' + rows + '</table></div>'
            '<p class="foot">Giá chào: căn hộ và studio trên tin cho thuê 30 ngày tới 28/11, đã bỏ tin trùng. Khách trả: ngân sách ghi trong bài khách tìm nhà từ 11/10 (thiếu 18–30/10), chỉ hiện khi có từ 30 khách ghi ngân sách. «Phần lớn» = nửa giữa số tin.</p>')


def lookup():
    return lookup_top() + lookup_more().split('<div class="seg">', 1)[1].split("</div>", 1)[1]


def stats_all():
    """Tab Số liệu (Khanh 10/12 chọn cả hai): Tra giá ở trên, số tuần ở dưới."""
    wk = weekly_nums().split('<div class="seg">', 1)[1].split("</div>", 1)[1]
    wk = wk.replace('<div class="sub" style="margin:-4px 4px 10px">Tuần 22–28/11 so với 15–21/11</div>',
                    '<h2 style="font-size:18px;line-height:24px;margin:26px 4px 2px">Số liệu tuần</h2><div class="sub" style="margin:0 4px 10px">Tuần 22–28/11 so với 15–21/11</div>')
    return lookup() + wk


def weekly_nums():
    """Phương án B: số theo tuần, không câu kết luận (câu kết luận ở tab Thị trường)."""
    rows = ""
    for k, nm in (("studio", "Studio"), ("1", "1 phòng ngủ"), ("2", "2 phòng ngủ"), ("3+", "3 phòng trở lên")):
        a, b, n = ap[k]["median"], sw["apt_prices_prev"][k]["median"], ap[k]["n"]
        rows += f'<tr><td>{nm}</td><td class="num">{tr(a)} tr</td><td class="num">{tr(b)} tr</td><td class="n">{vn(n)} tin</td></tr>'
    top = sorted(topics, key=lambda t: -t["n"])[:8]
    bars = "".join(bar(t["vi"], t["pct"], 70) for t in top)
    body = (head(2) + '<div class="sub" style="margin:-4px 4px 10px">Tuần 22–28/11 so với 15–21/11</div><div class="tiles">' +
            tile("user", "purple", "Khách tìm nhà", vn(qw["n"]), f"Tuần trước: {vn(qw['prev_n'])}") +
            tile("list", "blue", "Tin cho thuê mới", vn(sw["n"]), f"Tuần trước: {vn(sw['prev_n'])}") + '</div>'
            '<div class="sec">Giá chào căn hộ (trung vị)</div><div class="card"><table class="t"><tr><th></th><th>Tuần này</th><th>Tuần trước</th><th></th></tr>' + rows + '</table></div>'
            '<div class="sec">Khách nhắc gì</div><div class="card" style="padding:6px 14px">' + bars + '</div>')
    return body + weekly_more().split('<div class="seg">', 1)[1].split("</div>", 1)[1]




# ---------------------------------------------------------------- 3 kiểu biểu đồ giá để chọn (Khanh 10/12 tối chê bản hai phía)
def chart_ruler(sc, dc):
    """A «Thước giá»: một trục giá, dải nhạt = nửa giữa số tin, hai chấm có nhãn = trung vị giá chào / khách."""
    W, L, R = 340, 14, 14
    lo, hi = 6, 34
    x = lambda v: L + (W - L - R) * (min(max(v, lo), hi) - lo) / (hi - lo)
    y = 64
    t = "".join(f'<line class="st" x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{y + 10}" y2="{y + 14}"/><text x="{x(v):.1f}" y="{y + 28}" text-anchor="middle">{v}</text>' for v in range(10, 34, 5))
    return (f'<svg class="ch" viewBox="0 0 {W} 118">'
            f'<rect class="band" x="{x(sc["p25"]):.1f}" y="{y - 10}" width="{x(sc["p75"]) - x(sc["p25"]):.1f}" height="20" rx="10"/>'
            f'<line class="ax" x1="{L}" x2="{W - R}" y1="{y}" y2="{y}"/>{t}'
            f'<circle class="dd" cx="{x(dc["median"]):.1f}" cy="{y}" r="8"/><text class="lb" x="{x(dc["median"]):.1f}" y="{y - 22}" text-anchor="middle">Khách {tr(dc["median"])} tr</text>'
            f'<circle class="ds" cx="{x(sc["median"]):.1f}" cy="{y}" r="8"/><text class="lb" x="{x(sc["median"]):.1f}" y="{y - 40}" text-anchor="middle">Giá chào {tr(sc["median"])} tr</text>'
            f'<line class="st" x1="{x(sc["median"]):.1f}" x2="{x(sc["median"]):.1f}" y1="{y - 36}" y2="{y - 9}"/>'
            f'<text x="{(x(sc["p25"]) + x(sc["p75"])) / 2:.1f}" y="{y + 44}" text-anchor="middle">Phần lớn tin chào {tr(sc["p25"])}–{tr(sc["p75"])} tr</text></svg>')


def smooth(h, k):
    n = len(h)
    out = []
    for i in range(n):
        acc = wsum = 0
        for j, w in enumerate(k):
            ii = i + j - len(k) // 2
            if 0 <= ii < n:
                acc += h[ii] * w; wsum += w
        out.append(acc / wsum)
    return out


def curve_path(pts, base):
    d = f"M{pts[0][0]:.1f},{base} L{pts[0][0]:.1f},{pts[0][1]:.1f} "
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]; p1, p2 = pts[i], pts[i + 1]; p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6); c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} "
    return d + f"L{pts[-1][0]:.1f},{base} Z"


def chart_curves(sc, dc):
    """B «Hai đường cong»: phân bố giá chào và ngân sách khách vẽ chồng trên cùng trục, làm mượt, nền nhạt."""
    W, L, R, top, base = 340, 10, 10, 30, 128
    hs = smooth(sc["hist"][1:18], [1, 2, 1]); hd = smooth(dc["hist"][1:18], [1, 2, 3, 2, 1])
    centers = [7 + 2 * i for i in range(17)]  # 6–8 → 7 ... 38–40 → 39
    lo, hi = 6, 34
    x = lambda v: L + (W - L - R) * (min(max(v, lo), hi) - lo) / (hi - lo)
    m = max(hs + hd)
    pts = lambda h: [(x(c), base - (base - top) * v / m) for c, v in zip(centers, h) if c <= hi]
    ys = lambda h, v: base - (base - top) * h[min(range(len(centers)), key=lambda i: abs(centers[i] - v))] / m
    t = "".join(f'<text x="{x(v):.1f}" y="{base + 16}" text-anchor="middle">{v}{" tr" if v == 30 else ""}</text>' for v in range(10, 34, 5))
    return (f'<svg class="ch" viewBox="0 0 {W} 150"><path class="cd" d="{curve_path(pts(hd), base)}"/><path class="cs" d="{curve_path(pts(hs), base)}"/>'
            f'<line class="ax" x1="{L}" x2="{W - R}" y1="{base}" y2="{base}"/>{t}'
            f'<circle class="dd" cx="{x(dc["median"]):.1f}" cy="{ys(hd, dc["median"]):.1f}" r="5"/><text class="lb" x="{x(dc["median"]) - 8:.1f}" y="{ys(hd, dc["median"]) - 8:.1f}" text-anchor="end">Khách {tr(dc["median"])} tr</text>'
            f'<circle class="ds" cx="{x(sc["median"]):.1f}" cy="{ys(hs, sc["median"]):.1f}" r="5"/><text class="lb" x="{x(sc["median"]) + 8:.1f}" y="{ys(hs, sc["median"]) - 8:.1f}">Giá chào {tr(sc["median"])} tr</text></svg>')


def price_card(kind, dist="Sơn Trà", g="2"):
    sc, dc = SG[f"{dist}|{g}"], DG[f"{dist}|{g}"]
    gap = sc["median"] - dc["median"]
    headline = ('<div class="pair2">'
                f'<div><span class="k2"><i></i>Giá chào trung vị</span><span class="num">{tr(sc["median"])} tr</span><small>{vn(sc["n"])} tin · 30 ngày</small></div>'
                f'<div><span class="k2"><i class="o"></i>Khách chịu trả trung vị</span><span class="num">{tr(dc["median"])} tr</span><small>{dc["n_budget"]} khách ghi ngân sách</small></div></div>')
    if kind == "A":
        body = headline + chart_ruler(sc, dc)
    elif kind == "B":
        body = headline + chart_curves(sc, dc) + '<div class="legend" style="margin-top:2px"><span><i></i>Tin cho thuê theo giá chào</span><span><i class="o"></i>Khách theo ngân sách</span></div>'
    else:
        body = headline + f'<div class="gap"><span class="num">{tr(gap)} tr</span><span>Giá chào cao hơn mức khách chịu trả. Phần lớn tin chào {tr(sc["p25"])}–{tr(sc["p75"])} tr.</span></div>'
    return '<div class="sec">Giá chào và khách chịu trả</div><div class="card" style="padding:12px 14px">' + body + '</div>'


def lookup_kind(kind):
    top = lookup_top()
    i = top.index('<div class="sec">Giá chào và khách chịu trả</div>'); j = top.index('<div class="sec">Đặt giá này')
    return top[:i] + price_card(kind) + top[j:]


SCREENS = [  # (tên, hàm nội dung, hàm tin bot, sáng/tối, vị trí chụp: top = khung đầu, bottom = cuộn hết)
    ("01-ban-ngay-tin-bot-sang", None, lambda s: bot("29 tháng 11", "08:05", BOT_DAY2, [["Xem việc nên làm", "Dashboard"]], s), "light", "top"),
    ("02-nen-lam-khung-dau-sang", todo_top, None, "light", "top"),
    ("03-nen-lam-cuon-sang", todo_top, None, "light", "bottom"),
    ("04-nen-lam-khung-dau-toi", todo_top, None, "dark", "top"),
    ("05-ban-tuan-tin-bot-sang", None, lambda s: bot("30 tháng 11", "08:05", BOT_WEEK2, [["Xem việc nên làm"], ["Bản tin thị trường tuần"]], s), "light", "top"),
    ("06-thi-truong-tuan-khung-dau-sang", market, None, "light", "top"),
    ("07-thi-truong-tuan-cuon-sang", market, None, "light", "bottom"),
    ("08-so-lieu-1-tra-gia-sang", stats_all, None, "light", "top"),
    ("09-so-lieu-2-cac-quan-sang", stats_all, None, "light", 700),
    ("16-so-lieu-3-tuan-sang", stats_all, None, "light", 1380),
    ("17-so-lieu-4-tuan-cuoi-sang", stats_all, None, "light", "bottom"),
    ("18-so-lieu-1-tra-gia-toi", stats_all, None, "dark", "top"),
    ("19-bieu-do-gia-A-thuoc-sang", lambda: lookup_kind("A"), None, "light", "top"),
    ("20-bieu-do-gia-B-duong-cong-sang", lambda: lookup_kind("B"), None, "light", "top"),
    ("21-bieu-do-gia-C-chi-so-sang", lambda: lookup_kind("C"), None, "light", "top"),
    ("22-bieu-do-gia-A-thuoc-toi", lambda: lookup_kind("A"), None, "dark", "top"),
    ("23-bieu-do-gia-B-duong-cong-toi", lambda: lookup_kind("B"), None, "dark", "top"),
    ("10-goi-mien-phi-khoa-sang", free2, None, "light", "top"),
    ("11-trang-thai-dang-tai-sang", loading, None, "light", "top"),
    ("12-trang-thai-chua-co-so-sang", lambda: state("clock", "Số hôm qua chưa về", "Việc nên làm cập nhật lúc 07:00. Bạn xem bản tuần trong lúc chờ.", "Xem bản tuần"), None, "light", "top"),
    ("13-trang-thai-loi-mang-sang", lambda: state("wifi_off", "Không tải được bản tin", "Kiểm tra kết nối mạng rồi thử lại.", "Thử lại"), None, "light", "top"),
    ("14-trang-thai-het-phien-sang", lambda: state("lock", "Phiên đã hết hạn", "Đóng mini app rồi mở lại từ bot để tiếp tục."), None, "light", "top"),
    ("15-thi-truong-tuan-khung-dau-toi", market, None, "dark", "top"),
]


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    from playwright.sync_api import sync_playwright
    src = HERE / "html"
    src.mkdir(exist_ok=True)
    for name, fn, botfn, sch, pos in SCREENS:
        html = botfn(sch) if botfn else page(fn(), sch)
        if not botfn:  # đường dẫn tương đối từ html/
            html = html.replace('href="../../webapp', 'href="../../../webapp').replace('href="mock.css"', 'href="../mock.css"')
        (src / f"{name}.html").write_text(html, encoding="utf-8")
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True)
        for name, fn, botfn, sch, pos in SCREENS:
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, color_scheme=sch)
            pg = ctx.new_page()
            pg.goto((src / f"{name}.html").as_uri())
            pg.wait_for_timeout(400)
            h = pg.evaluate("document.documentElement.scrollHeight")
            if isinstance(pos, int):
                pg.evaluate("y => window.scrollTo(0, y)", pos)
                pg.wait_for_timeout(200)
            if pos == "bottom":
                pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
                pg.wait_for_timeout(200)
            pg.screenshot(path=str(HERE / f"{name}.png"))
            print(name, "cao trang", h, pos)
            ctx.close()
        br.close()


if __name__ == "__main__":
    main()
