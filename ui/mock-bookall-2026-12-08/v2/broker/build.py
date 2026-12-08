# -*- coding: utf-8 -*-
"""BOOKALL phia moi gioi: sinh 8 trang HTML mau (B01-B08). Tin bot = GIA LAP bong bong Telegram; man mini app = CSS that cua v3."""
import os, pathlib, subprocess
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
S = (ROOT / "webapp" / "static").as_uri()
CSS = ["v3/tokens.css", "v2/renter.css", "v2/app2.css", "v2/offers.css", "v2/xboard.css", "v2/schedule.css", "v2/debrief.css",
       "v2/kho.css", "v2/me.css", "v2/admin.css", "v3/schedule3.css", "v3/outcome3.css", "v3/adminbrokers3.css", "v3/v3.css", "v3/shell3.css"]
LINKS = "".join('<link rel="stylesheet" href="%s/%s">' % (S, c) for c in CSS)
DRAFT = '<div class="draft">%s</div>'

# ---------------------------------------------------------------- bot (gia lap Telegram)
BOT_CSS = """
body{margin:0;width:390px;height:844px;overflow:hidden;background:#8fb3c4 linear-gradient(160deg,#9cc0a8,#7fa6c0);font:15px/1.38 -apple-system,"Segoe UI",Roboto,sans-serif;color:#000;position:relative}
.top{background:#517da2;color:#fff;padding:14px 16px;font-weight:600;display:flex;gap:10px;align-items:center}
.av{width:34px;height:34px;border-radius:50%;background:#c15f3c;display:flex;align-items:center;justify-content:center;font-weight:700}
.top small{display:block;font-weight:400;opacity:.8;font-size:12px}
.chat{padding:10px 10px}
.m{background:#fff;border-radius:14px 14px 14px 4px;padding:8px 11px;max-width:316px;box-shadow:0 1px 1px rgba(0,0,0,.12);white-space:pre-line;font-size:14.5px}
.m.old{opacity:.75}
.t{font-size:11px;color:#8a9aa6;text-align:right;margin-top:2px}
.kb{max-width:334px;margin-top:4px}.row{display:flex;gap:4px;margin-bottom:4px}
.row span{flex:1;text-align:center;background:rgba(40,70,90,.55);color:#fff;border-radius:8px;padding:8px 2px;font-size:14px}
.d{text-align:center;margin:4px 0 8px}.d span{background:rgba(0,0,0,.25);color:#fff;border-radius:12px;padding:2px 10px;font-size:12px}
.draft{position:absolute;bottom:8px;left:10px;right:10px;font-size:11px;color:#fff;background:rgba(0,0,0,.55);padding:5px 8px;border-radius:8px}
.note{margin:6px 0 0;font-size:11.5px;color:#fff;background:rgba(0,0,0,.4);padding:4px 8px;border-radius:8px;max-width:316px}
"""
def bot(title, msgs, note=""):
    body = '<div class=top><div class=av>D</div><div>Daisy<small>bot (giả lập Telegram)</small></div></div><div class=chat><div class=d><span>Thứ 3, 8 tháng 12</span></div>'
    for text, time, rows in msgs:
        body += '<div class=m>%s<div class=t>%s</div></div>' % (text, time)
        if rows:
            body += '<div class=kb>' + "".join('<div class=row>%s</div>' % "".join('<span>%s</span>' % b for b in r) for r in rows) + '</div>'
        body += '<div style="height:10px"></div>'
    if note: body += '<div class=note>%s</div>' % note
    body += '</div>' + DRAFT % "MẪU NHÁP, tin bot vẽ giả lập; câu chữ chờ Khanh duyệt"
    return '<!doctype html><meta charset=utf-8><style>%s</style>%s' % (BOT_CSS, body)

HOMES3 = "1. Sea Breeze Tower · 16,5 triệu\n   2. Apartment Sơn Trà · 15 triệu\n   3. Ocean View Studio · 9 triệu"
B01 = bot("B01", [("<b>📅 Khách vừa đặt lịch xem 3 căn!</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📱 +84 905 *** *** · Khách chọn Zalo, số hiện sau khi anh xác nhận\n📅 Muốn xem: Thứ 4, 9/12 · Buổi sáng, từ 09:00\n🏠 3 căn khách muốn xem:\n   " + HOMES3 + "\n\n👉 Chọn một giờ bên dưới để chốt cả buổi.", "09:12",
    [["✅ 09:00", "✅ 10:00", "✅ 11:00"], ["🕙 Giờ khác", "🚫 Từ chối"], ["👀 Xem chi tiết"]])],
    "1 chạm vào giờ = chốt cả 3 căn. Nút giờ giữ đúng bộ nút hiện tại (band_hour_rows).")
B02 = bot("B02", [("<b>📅 Buổi xem Thứ 4, 9/12 lúc 10:00</b> (đã hẹn)\n\n👤 Emma Wilson · Trang giới thiệu căn\n➕ Khách vừa thêm 1 căn:\n   4. Villa Mỹ Khê · 28 triệu\n🏠 Buổi này nay có 4 căn. Giờ hẹn giữ nguyên, anh không cần xác nhận lại.", "09:41",
    [["👀 Xem chi tiết", "💬 Nhắn Zalo"]])],
    "Buổi đã xác nhận: không có nút xác nhận, chỉ tin báo + xem chi tiết.")
B03 = bot("B03", [("<b>⏰ Khách đặt lịch xem 2 giờ trước, anh chưa trả lời</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📅 Muốn xem: Thứ 4, 9/12 · Buổi sáng, từ 09:00\n🏠 3 căn:\n   " + HOMES3 + "\n\nKhách đã thấy nút liên hệ trực tiếp với anh trên trang giới thiệu và có thể nhắn anh bất cứ lúc nào.", "11:12",
    [["✅ 09:00", "✅ 10:00", "✅ 11:00"], ["🕙 Giờ khác", "🚫 Từ chối"], ["👀 Xem chi tiết"]])],
    "Đếm 2 giờ THỨC (trừ 22:00–07:00 giờ yên lặng của MG). Thay nhắc 6 giờ.")
B07 = bot("B07", [("<b>➖ Khách bỏ 1 căn khỏi buổi xem</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n🗑 Đã bỏ: Ocean View Studio · 9 triệu\n📅 Buổi Thứ 4, 9/12 lúc 10:00 còn 2 căn:\n   1. Sea Breeze Tower · 16,5 triệu\n   2. Apartment Sơn Trà · 15 triệu\n\nBuổi xem vẫn giữ nguyên, anh không cần làm gì thêm.", "10:05",
    [["👀 Xem chi tiết"]])],
    "Chỉ khi khách bỏ HẾT căn thì buổi mới huỷ (tin huỷ hiện có).")

# ---------------------------------------------------------------- mini app
APP_CSS = """
html,body{margin:0}body{width:390px;height:844px;overflow:hidden;background:var(--b-bg);position:relative;font-family:var(--f-body)}
.pg{padding:14px 14px 0}.pg h1{font:700 24px/30px var(--f-body);margin:6px 0 4px;color:var(--b-ink)}
.ph{display:grid;place-items:center;width:100%;height:100%;font-size:11px;color:var(--b-ink-3)}
.draft{position:absolute;bottom:8px;left:10px;right:10px;font-size:11px;color:#fff;background:rgba(0,0,0,.55);padding:5px 8px;border-radius:8px;z-index:50}
.scr{position:absolute;inset:0;background:var(--b-scrim);z-index:20}
.shx{position:absolute;left:0;right:0;bottom:0;background:var(--b-bg);border-radius:20px 20px 0 0;padding:18px 16px 56px;z-index:30;box-shadow:var(--b-shadow)}
.shx h2{margin:0 0 6px;font:700 19px/26px var(--f-body);color:var(--b-ink)}
.hint{font:400 13px/18px var(--f-body);color:var(--b-ink-3);margin:0 0 12px}
.hrs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:10px 0}
.hrs b{display:grid;place-items:center;min-height:48px;border-radius:14px;background:var(--b-primary);color:var(--b-on-primary);font:600 16px var(--f-num)}
.hrs b.o{background:var(--b-surface-2);color:var(--b-ink)}
.mini{font:400 12px/16px var(--f-body);color:var(--b-ink-3);margin:8px 2px 0}
.lbl{display:inline-block;font:600 12px/16px var(--f-body);color:#7a4a00;background:#f6e3bb;border-radius:999px;padding:2px 8px;margin-left:6px}
"""
def ph(label): return '<span class="v3-lr__ph" aria-hidden="true"><span class="ph">%s</span></span>' % label
def lr(photo, title, price, where, extra=""):
    return ('<div class="v3-lr">%s<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">%s</span></span>'
            '<span class="v3-lr__l2"><span class="v3-lr__pr v3-num">%s</span></span><span class="v3-lr__l3"><span class="v3-where">%s</span></span></span>%s</div>') % (ph(photo), title, price, where, extra)
HL = [("ảnh", "Sea Breeze Tower", "16,5 triệu", "Võ Nguyên Giáp, Sơn Trà"), ("ảnh", "Apartment Sơn Trà", "15 triệu", "Hồ Nghinh, Sơn Trà"), ("ảnh", "Ocean View Studio", "9 triệu", "Nguyễn Văn Thoại, Ngũ Hành Sơn")]
def homes(n=3, hl=None): return '<div class="v3-lst v3-vwlst">' + "".join(lr(*h) for h in HL[:n]) + '</div>'
def appwrap(inner, note="MẪU NHÁP, màn mini app dựng bằng CSS v3 thật (bộ cl sáng)"):
    return '<!doctype html><html lang="vi" data-palette="cl" data-scheme="light"><head><meta charset=utf-8>%s<style>%s</style></head><body>%s%s</body></html>' % (LINKS, APP_CSS, inner, DRAFT % note)
SEG = '<div class="v3-seg" role="tablist"><button type="button" aria-selected="%s">Sắp tới 2</button><button type="button" aria-selected="%s">Chờ chốt 2</button><button type="button" aria-selected="false">Đã xem 4</button></div>'
def vwrow(time, sub, who, src, pill, subs, thumbmore=""):
    return ('<article class="tn-card v3-vw v3-vw--row"><div class="v3-vw__top"><span class="v3-vwhome__pic" style="background:var(--b-photo-bg)"><span class="ph" style="font-size:10px">ảnh</span><i>%s</i></span>'
            '<span class="v3-vw__tm v3-num">%s<small>%s</small></span><div class="v3-vw__b"><b class="v3-vw__who">%s %s</b>%s</div>%s</div></article>') % (thumbmore, time, sub, who, src, subs, pill)
SRC = '<span class="tn-pill tn-s-soon">Trang giới thiệu</span>'
B04 = appwrap('<div class="pg"><h1>Lịch xem</h1>' + SEG % ("false", "true") +
  '<div class="tn-sec"><span>Chờ anh xác nhận</span><span class="tn-sec__n">2 lịch</span></div><div class="tn-list">' +
  vwrow("09:00", "T4, 9/12", "Emma Wilson", "", '<span class="tn-pill tn-s-urgent">Chờ xác nhận</span>',
        '<span class="v3-vw__sub">3 căn · Sea Breeze Tower +2</span><span class="v3-vw__sub">Buổi sáng · Khách chọn Zalo · đặt 2 giờ trước</span>', "+2") +
  vwrow("14:00", "T4, 9/12", "Mark Lee", "", '<span class="tn-pill tn-s-urgent">Chờ xác nhận</span>',
        '<span class="v3-vw__sub">2 căn · Căn hộ Mỹ An +1</span><span class="v3-vw__sub">Buổi chiều · đặt 3 giờ trước · đã nhắc anh</span>', "+1") +
  '</div><p class="mini">Một dòng = một khách + cả buổi (số căn, căn đầu +N). Nguồn khách riêng/TrueNest hiện ở chi tiết. Chạm cả dòng mở chi tiết, Xác nhận ở đó hoặc ngay từ tin bot.</p>' +
  '</div>', "MẪU NHÁP B04, nhãn chờ giữ đúng v3 hiện tại (pill «Chờ xác nhận»)")
B05 = appwrap('<div class="pg"><h1>Lịch xem</h1>' + SEG % ("false", "true") + '<div class="tn-list" style="opacity:.55">' +
  vwrow("09:00", "T4, 9/12", "Emma Wilson", "", '<span class="tn-pill tn-s-urgent">Chờ xác nhận</span>', '<span class="v3-vw__sub">3 căn · Sea Breeze Tower +2</span>', "+2") + '</div></div>'
  '<div class="scr"></div><div class="shx"><h2>Chọn giờ xem</h2><p class="hint">Emma Wilson · khách chọn buổi sáng ngày T4, 9/12 (giờ Việt Nam)</p>'
  '<div style="background:var(--b-surface);border-radius:14px;padding:8px 12px;font:400 13px/20px var(--f-body);color:var(--b-ink-2)"><b style="color:var(--b-ink)">Một giờ cho cả 3 căn</b><br>1. Sea Breeze Tower · 2. Apartment Sơn Trà · 3. Ocean View Studio</div>'
  '<div class="hrs"><b>09:00</b><b>10:00</b><b>11:00</b></div><div class="hrs" style="grid-template-columns:1fr"><b class="o">Giờ khác</b></div></div>', "MẪU NHÁP B05, sheet «Chọn giờ xem» hiện có + dòng tóm tắt 3 căn")
dtl = ('<article class="tn-card v3-vwd"><div class="v3-vwd__top"><div class="v3-vw__b"><b class="v3-vwd__who">Emma Wilson</b><span class="v3-vw__sub">Trang giới thiệu căn</span></div>%s</div>'
       '<div class="v3-vwd__facts"><div><span>Giờ hẹn</span><b>10:00 · T4, 9/12</b></div><div><span>Số căn</span><b>3</b></div>'
       '<div style="grid-column:1/-1"><span>Căn sẽ xem</span></div></div>%s'
       '<div class="v3-vwd__facts" style="border:0;margin-top:6px;padding-top:0"><div style="grid-column:1/-1"><span>Liên hệ</span><b>Khách chọn Zalo</b><button type="button" class="tn-btn tn-btn--soft v3-vwd__contact">Nhắn Zalo</button></div></div>'
       '<div class="v3-vw__act"><button type="button" class="tn-btn tn-btn--soft v3-vw__btn">Đổi giờ</button><button type="button" class="tn-btn tn-btn--danger v3-vw__btn">Huỷ buổi</button></div></article>')
B06 = appwrap('<div class="pg"><h1>Buổi xem</h1>' + dtl % ('<span class="tn-pill tn-s-soon">Đã hẹn</span>', homes(3)) +
  '<p class="mini">Khách thêm căn vào buổi này thì dòng mới hiện ở đây, giờ giữ nguyên. Sau buổi: Ghi kết quả theo từng căn (màn kết quả hiện có).</p></div>', "MẪU NHÁP B06, khung chi tiết buổi v3 hiện tại với 3 căn")

# B08 admin
def arow(name, tier, late_p, late_t, booked):
    return ('<tr><td><b>%s</b><br><small>%s</small></td><td class=n>%s</td><td class=n>%s</td><td class=n>%s</td></tr>') % (name, tier, booked, late_p, late_t)
B08 = appwrap('<style>.at{width:100%;border-collapse:collapse;font:400 12.5px/17px var(--f-body);color:var(--b-ink)}.at th{font:600 11px/14px var(--f-body);color:var(--b-ink-3);text-align:right;padding:6px 6px;border-bottom:1px solid var(--b-line);vertical-align:bottom}.at th:first-child{text-align:left}.at td{padding:9px 6px;border-top:1px solid var(--b-line);vertical-align:top}.at td.n{text-align:right;font-variant-numeric:tabular-nums}.at small{color:var(--b-ink-3)}.hot{color:#a2431f;font-weight:700}.sub{font:400 11px/14px var(--f-body);color:var(--b-ink-3);display:block}</style>'
  '<div class="pg"><h1>Môi giới</h1><div class="tn-card" style="padding:4px 8px;overflow:hidden"><table class="at"><thead><tr><th>Môi giới</th><th>Lịch đặt / xem</th><th>Xác nhận trễ<span class="sub">Khách riêng</span></th><th>Xác nhận trễ<span class="sub">Khách TrueNest</span></th></tr></thead><tbody>'
  '<tr><td><b>Nguyễn Văn An</b><br><small>Premium · 2 giờ trước</small></td><td class=n>14 / 9</td><td class="n hot">3 / 8</td><td class=n>1 / 6</td></tr>'
  '<tr><td><b>Trần Thị Bình</b><br><small>Free · hôm qua</small></td><td class=n>6 / 4</td><td class=n>0 / 3</td><td class=n>0 / 1</td></tr>'
  '<tr><td><b>Lê Minh Châu</b><br><small>Premium · 5 giờ trước</small></td><td class=n>22 / 17</td><td class=n>2 / 12</td><td class="n hot">4 / 9</td></tr>'
  '<tr><td><b>Phạm Quốc Dũng</b><br><small>Trial · 3 ngày trước</small></td><td class=n>2 / 0</td><td class=n>—</td><td class=n>—</td></tr>'
  '</tbody></table></div><p class="mini">x / y: x buổi xác nhận trễ (hơn 2 giờ thức sau khi khách đặt) trên y buổi đã xác nhận trong 30 ngày. Hai nguồn tách riêng: «Khách riêng» = đặt qua trang /s/ giới thiệu căn; «Khách TrueNest» = khách của bot khách. Đỏ khi tỉ lệ trễ ≥ 30% trong 30 ngày (Khanh đã duyệt).</p>'
  '<p class="mini">Bảng cột của màn rộng (máy tính). Ở màn hẹp, hai số này nằm trong chi tiết môi giới, dòng «Xác nhận trễ».</p></div>', "MẪU NHÁP B08, thêm 2 cột vào bảng môi giới (HEAD) và chi tiết môi giới")


# ---- v2 (Khanh duyet: moi can co trang thai rieng)
OKP='<span class="tn-pill tn-s-open">Xem được</span>'; WAITP='<span class="tn-pill tn-s-urgent">Chờ xác nhận</span>'; NOP='<span class="tn-pill tn-s-rented">Không xem được</span>'
KB_MULTI = [["🕙 Chốt giờ và căn (mở app)"], ["🚫 Từ chối cả buổi", "👀 Xem chi tiết"]]
B01 = bot("B01", [("<b>📅 Khách vừa đặt lịch xem 3 căn!</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📱 +84 905 *** *** · Khách chọn Zalo, số hiện sau khi anh xác nhận\n📅 Muốn xem: Thứ 4, 9/12 · Buổi sáng, từ 09:00\n🏠 3 căn khách muốn xem (chờ anh hỏi chủ nhà):\n   " + HOMES3 + "\n\n👉 Bấm «Chốt giờ và căn» để chọn giờ và căn chủ nhà đồng ý.", "09:12", KB_MULTI)],
  "Từ 2 căn trở lên: nút mở sheet trong app (chạm 1), bấm Xác nhận buổi (chạm 2) = 2 chạm. 1 căn: giữ nút giờ như hiện tại.")
B03 = bot("B03", [("<b>⏰ Khách đặt lịch xem 2 giờ trước, anh chưa trả lời</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📅 Muốn xem: Thứ 4, 9/12 · Buổi sáng, từ 09:00\n🏠 3 căn:\n   " + HOMES3 + "\n\nKhách đã thấy nút liên hệ trực tiếp với anh trên trang giới thiệu và có thể nhắn anh bất cứ lúc nào.", "11:12", KB_MULTI)],
  "Đếm 2 giờ THỨC (trừ 22:00–07:00 giờ yên lặng của MG). Thay nhắc 6 giờ.")
B02a = bot("B02a", [("<b>➕ Khách thêm 1 căn vào buổi đã hẹn</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📱 Số khách đang ẩn, mọi trao đổi qua bot và trang giới thiệu\n📅 Buổi Thứ 4, 9/12 lúc 10:00: giờ hẹn các căn cũ giữ nguyên\n🆕 Căn mới (<b>Chờ xác nhận</b>):\n   4. Villa Mỹ Khê · 28 triệu\n\nAnh hỏi chủ nhà căn này rồi chọn bên dưới. Xác nhận căn đầu tiên thì số khách sẽ mở cho anh.", "09:41",
  [["✅ Xem được cùng buổi", "🚫 Không xem được"], ["🕙 Đổi giờ cả buổi"], ["👀 Xem chi tiết"]])],
  "B02a: chưa có liên lạc với khách (số đang ẩn). Nút áp cho căn mới; «Đổi giờ cả buổi» đổi giờ mọi căn.")
B02b = bot("B02b", [("<b>➕ Khách thêm 1 căn vào buổi đã hẹn</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n📱 +84 905 123 456 · Khách chọn Zalo\n📅 Buổi Thứ 4, 9/12 lúc 10:00: giờ hẹn các căn cũ giữ nguyên\n🆕 Căn mới (<b>Chờ xác nhận</b>):\n   4. Villa Mỹ Khê · 28 triệu\n\nAnh hỏi chủ nhà căn này rồi chọn bên dưới, hoặc nhắn khách trước.", "09:41",
  [["✅ Xem được cùng buổi", "🚫 Không xem được"], ["💬 Nhắn Zalo", "📞 Gọi khách"], ["🕙 Đổi giờ cả buổi", "👀 Xem chi tiết"]])],
  "B02b: đã có liên lạc (đã mở số / khách quen): vẫn xác nhận từng căn, thêm nút nhắn/gọi.")
B07 = bot("B07", [("<b>➖ Khách bỏ 1 căn khỏi buổi xem</b>\n\n👤 Emma Wilson · Trang giới thiệu căn\n🗑 Đã bỏ: Ocean View Studio · 9 triệu\n📅 Buổi Thứ 4, 9/12 lúc 10:00 còn 2 căn:\n   1. Sea Breeze Tower · 16,5 triệu\n   2. Apartment Sơn Trà · 15 triệu\n\nBuổi xem vẫn giữ nguyên, anh không cần làm gì thêm.", "10:05", [["👀 Xem chi tiết"]])],
  "Chỉ khi khách bỏ HẾT căn thì buổi mới huỷ (tin huỷ hiện có).")
def chk(on=True): return '<span style="flex:none;width:22px;height:22px;border-radius:6px;display:grid;place-items:center;font:700 14px/1 var(--f-body);%s">%s</span>' % (("background:var(--b-primary);color:#fff", "✓") if on else ("border:2px solid var(--b-line)", ""))
def hrow(t, p, on): return '<div style="display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid var(--b-line)">%s<span style="flex:1;font:600 14px/18px var(--f-body);color:var(--b-ink)">%s<small style="display:block;font-weight:400;color:var(--b-ink-3)">%s</small></span><span style="font:400 12px var(--f-body);color:var(--b-ink-3)">Chủ nhà đồng ý</span></div>' % (chk(on), t, p)
B05 = appwrap('<div class="pg"><h1>Lịch xem</h1>' + SEG % ("false", "true") + '<div class="tn-list" style="opacity:.5">' +
  vwrow("09:00", "T4, 9/12", "Emma Wilson", "", WAITP, '<span class="v3-vw__sub">3 căn · Sea Breeze Tower +2</span>', "+2") + '</div></div><div class="scr"></div><div class="shx" style="padding-bottom:70px"><h2>Chốt giờ và căn</h2>'
  '<p class="hint">Emma Wilson · khách chọn buổi sáng T4, 9/12 (giờ Việt Nam)</p><div class="hrs" style="margin:0 0 6px"><b>09:00</b><b class="o">10:00</b><b class="o">11:00</b></div>'
  '<div style="background:var(--b-surface);border-radius:14px;padding:2px 12px 4px">' + hrow("Sea Breeze Tower", "16,5 triệu", True) + hrow("Apartment Sơn Trà", "15 triệu", True) + hrow("Ocean View Studio", "9 triệu", True) + '</div>'
  '<p class="mini">Mặc định tích cả ba. Bỏ tích căn nào thì căn đó thành «Không xem được» (khách thấy trên trang). Một giờ cho các căn đã tích.</p>'
  '<button type="button" class="tn-btn" style="width:100%;min-height:50px;margin-top:10px;border-radius:14px;background:var(--b-primary);color:#fff;font:600 16px var(--f-body);border:0">Xác nhận buổi · 3 căn</button></div>', "MẪU NHÁP B05, sheet «Chọn giờ xem» hiện có + ô tích chủ nhà đồng ý từng căn")
def hx(h, pill, btns=""): 
    return '<div class="v3-lr">%s<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">%s</span></span><span class="v3-lr__l2"><span class="v3-lr__pr v3-num" style="font-size:14px">%s</span>%s</span>%s</span></div>' % (ph("ảnh"), h[1], h[2], pill, btns)
mb = '<span class="v3-lr__l3" style="gap:6px;margin-top:4px"><span class="tn-pill" style="background:var(--b-primary);color:#fff">Xem được</span><span class="tn-pill" style="background:var(--b-surface-2);color:var(--b-ink)">Không xem được</span></span>'
B06 = appwrap('<div class="pg"><h1>Buổi xem</h1><article class="tn-card v3-vwd" style="margin-top:6px"><div class="v3-vwd__top"><div class="v3-vw__b"><b class="v3-vwd__who">Emma Wilson</b><span class="v3-vw__sub">Trang giới thiệu căn · 10:00, T4 9/12</span></div><span class="tn-pill tn-s-soon">Đã hẹn</span></div>'
  '<div class="v3-vwd__facts"><div style="grid-column:1/-1"><span>4 căn · 2 xem được · 1 chờ · 1 không xem được</span></div></div><div class="v3-lst v3-vwlst" style="margin-top:6px">' +
  hx(HL[0], OKP) + hx(HL[1], OKP) + hx(("", "Villa Mỹ Khê", "28 triệu"), WAITP, mb) + hx(HL[2], NOP) +
  '</div><div class="v3-vw__act"><button type="button" class="tn-btn tn-btn--soft v3-vw__btn">Nhắn Zalo</button><button type="button" class="tn-btn tn-btn--soft v3-vw__btn">Đổi giờ cả buổi</button></div></article></div>', "MẪU NHÁP B06, pill trạng thái từng căn; căn chờ có 2 nút xác nhận ngay trong dòng")
PAGES = {"B01-bot-dat-3-can": B01, "B02a-bot-them-can-chua-co-lien-lac": B02a, "B02b-bot-them-can-da-co-lien-lac": B02b, "B03-bot-nhac-2-gio-thuc": B03, "B04-lich-xem-cho-xac-nhan-3-can": B04,
         "B05-sheet-chot-gio-3-can": B05, "B06-chi-tiet-buoi-da-hen-3-can": B06, "B07-bot-khach-bo-1-can": B07, "B08-quan-tri-xac-nhan-tre": B08}
if __name__ == "__main__":
    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    for name, html in PAGES.items():
        p = HERE / (name + ".html"); p.write_text(html, encoding="utf-8")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--virtual-time-budget=3000",
                        "--window-size=390,844", "--screenshot=" + str(HERE / (name + ".png")), p.as_uri()], capture_output=True, timeout=90)
        print(name, (HERE / (name + ".png")).exists())
