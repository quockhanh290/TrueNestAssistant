"""Sinh hub-a/hub-b/map-a/map-b (+ hub-*-max, map-cur). Không mã màu trong đầu ra: màu qua tokens.css."""
import os
H = os.path.dirname(os.path.abspath(__file__)); NL = chr(10)
# đường nét Lucide (viewBox 24) lấy từ ui2.js
P = {
 "refresh": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
 "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
 "cal": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
 "chart": '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20V7"/><path d="M2 20h21"/>',
 "building": '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4M10 10h4M10 14h4M10 18h4"/>',
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
 "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
 "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>',
 "pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
 "ext": '<path d="M7 17 17 7"/><path d="M7 7h10v10"/>',
}
SPRITE = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>'
          + "".join('<symbol id="i-%s" viewBox="0 0 24 24">%s</symbol>' % kv for kv in P.items())
          + '<symbol id="i-chev" viewBox="0 0 16 16"><path d="m6 3 5 5-5 5"/></symbol></defs></svg>')


def ic(n):
    return '<svg class="ic" aria-hidden="true"><use href="#i-%s"/></svg>' % n


CH = '<svg class="ic ic16 chev" aria-hidden="true"><use href="#i-chev"/></svg>'


def page(title, cls, body):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="tokens.css">\n<link rel="stylesheet" href="hub.css">\n</head>\n'
            '<body class="%s">\n%s\n%s\n</body>\n</html>\n' % (title, cls, SPRITE, body))


def today_row(icon, t, s=""):
    return '<a class="r"><span class="lead">%s</span><span class="t"><b>%s</b>%s</span>%s</a>' % (
        ic(icon), t, ('<small>%s</small>' % s) if s else "", CH)


def client_row(n, d, sm, m, late=False):
    return ('<a class="r"><span class="lead"><span class="av av-purple">%s</span></span><span class="t"><b>%s</b>'
            '<small class="sm"><span>%s</span><span class="bd">%d căn hợp</span></small></span><span class="v %s">%s</span>%s</a>'
            % (n[0], n, sm, m, "late" if late else "txt", d, CH))


def nav(icon, t, v=""):
    return '<a class="r"><span class="lead">%s</span><span class="t"><b>%s</b></span>%s%s</a>' % (
        ic(icon), t, ('<span class="v">%s</span>' % v) if v else "", CH)


def hub(v, mx=False):
    # Không trùng khách: việc theo dõi khách đã có ở nhóm Khách cần căn nên không lặp ở Hôm nay.
    trows = [today_row("refresh", "Tin cần làm mới", "13 căn quá 14 ngày"), today_row("alert", "13 căn thiếu thông tin")]
    clients = [("Kevin Do", "3 ngày", "2PN · Ngũ Hành Sơn · 15tr", 4, False)]
    if mx:
        trows.append(today_row("cal", "Xem nhà 15:00", "Linh Tran · 2PN An Dương Vương"))
        clients += [("Linh Tran", "9 ngày", "1PN · Sơn Trà · 12tr", 2, True),
                    ("Minh Hoang", "2 ngày", "3PN · Hải Châu · 25tr", 1, False)]
    # "Xem tất cả" chỉ hiện khi còn mục bị ẩn; ở mẫu mọi mục đã hiện hết nên không có.
    if v == "a":
        ts = '<div class="sec"><b>Hôm nay</b><span>CN, 08/11</span></div>'
        cs = '<div class="sec"><b>Khách cần căn</b><span>%d khách</span></div>' % len(clients)
    else:
        ts = '<div class="sec"><b>Hôm nay · CN, 08/11</b></div>'
        cs = '<div class="sec"><b>Khách cần căn · %d</b></div>' % len(clients)
    body = ('<header class="hdr"></header><main class="hub">' + ts + '<div class="grp">' + "".join(trows) + '</div>' + cs
            + '<div class="grp">' + "".join(client_row(*c) for c in clients) + '</div>'
            + '<div class="sec"><b>Quản lý</b></div><div class="grp nav">' + nav("chart", "Dashboard")
            + nav("building", "Quản lý căn", "19") + nav("users", "Quản lý khách", "1") + nav("user", "Hồ sơ", "Miễn phí")
            + nav("settings", "Cài đặt") + '</div></main>')
    return page("Trang chính - mẫu %s" % v.upper(), "v" + v, body)


def mapframe(inner, cls):
    ctx = ('<header class="hdr">Chi tiết căn</header><main class="det %s"><div class="dgrp">'
           '<a class="r"><span class="lead">%s</span><span class="t"><b>Khách hợp với căn này</b></span>%s</a>'
           '<a class="r"><span class="lead">%s</span><span class="t"><b>Bài đăng</b></span>%s</a></div>%s'
           '<div class="dsec">Tiện ích</div><div class="dgrp"><a class="r"><span class="lead">%s</span>'
           '<span class="t"><b>Wifi, hồ bơi, gym</b></span></a></div></main>')
    return ctx % (cls, ic("users"), CH, ic("refresh"), CH, inner, ic("building"))


RING = ('<svg class="ov" viewBox="0 0 640 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true">'
        '<circle cx="320" cy="200" r="90" fill="color-mix(in srgb, var(--acc-blue) 14%, transparent)" '
        'stroke="var(--acc-blue)" stroke-width="2"/></svg>')
IMGS = "img/map-new.png"


def map_a():
    inner = ('<section class="mapcard m-a"><div class="mapimg"><img src="' + IMGS + '" alt="Bản đồ khu vực" width="1280" height="800">'
             + RING + '<span class="attr">© OpenStreetMap</span></div>'
             '<div class="cap"><b>Vị trí gần đúng</b><small>An Dương Vương, Ngũ Hành Sơn</small></div>'
             '<a class="r"><span class="lead" style="width:24px">' + ic("pin") + '</span><span class="t"><b class="lk">Mở Google Maps</b></span>'
             + ic("ext") + '</a></section>')
    return page("Thẻ bản đồ - mẫu A", "va", mapframe(inner, ""))


def map_b():
    inner = ('<section class="mapcard m-b"><a class="mapimg" style="display:block;aspect-ratio:2/1"><img src="' + IMGS
             + '" alt="Bản đồ khu vực" width="1280" height="800"><span class="disc"></span><span class="dot"></span>'
             '<span class="chipm">' + ic("pin") + 'Vị trí gần đúng · An Dương Vương</span><span class="attr">© OpenStreetMap</span></a>'
             '<a class="r"><span class="lead" style="width:24px">' + ic("pin") + '</span><span class="t"><b class="lk">Mở Google Maps</b></span>'
             + CH + '</a></section>')
    return page("Thẻ bản đồ - mẫu B", "vb", mapframe(inner, ""))


def map_cur():
    inner = ('<section class="tn-card" data-map-level="building"><img src="img/map-cur.png" alt="Vị trí gần đúng">'
             '<b>Vị trí gần đúng</b><small>© OpenStreetMap contributors</small><a>Mở Google Maps</a></section>')
    return page("Thẻ bản đồ - hiện trạng", "cur", mapframe(inner, "cur"))


files = {"hub-a": hub("a"), "hub-b": hub("b"), "hub-a-max": hub("a", True), "hub-b-max": hub("b", True),
         "map-a": map_a(), "map-b": map_b(), "map-cur": map_cur()}
for k, v in files.items():
    open(os.path.join(H, k + ".html"), "w", encoding="utf-8", newline=NL).write(v)
print("built")
