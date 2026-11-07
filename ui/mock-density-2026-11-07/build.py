"""Sinh 3 mẫu mật độ dòng căn (07/11/2026) + bản hiện trạng. Không mã màu trong đầu ra."""
import os
NL = chr(10)
from icons import P

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "../mock-polish-2026-11-04/img/"
SPRITE = '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + "".join(
    '<symbol id="i-%s" viewBox="0 0 24 24"><path d="%s"/></symbol>' % (k, v) for k, v in P.items()) + '</defs></svg>'


AM = {  # tên + nét vẽ lấy đúng từ ui2.js (amenityIcon / bảng P)
 "Wifi": ("wifi", '<path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><path d="M12 20h.01"/>'),
 "Hồ bơi": ("waves", '<path d="M2 6c.6.5 1.2 1 2.5 1C7 7 7 5 9.5 5c2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 12c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M2 18c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 2.6 0 2.4 2 5 2 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/>'),
 "Gym": ("dumbbell", '<path d="m6.5 6.5 11 11"/><path d="m21 21-1-1"/><path d="m3 3 1 1"/><path d="m18 22 4-4"/><path d="m2 6 4-4"/>'),
 "Thang máy": ("elevator", '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m9 9 3-3 3 3M9 15l3 3 3-3M8 12h8"/>'),
 "An ninh 24/7": ("shield", '<path d="M12 3 20 6v5c0 5-3.4 8.3-8 10-4.6-1.7-8-5-8-10V6Z"/><path d="m9 12 2 2 4-4"/>'),
 "Chỗ đậu xe": ("car", '<path d="m5 16-1 0v-5l2-5h12l2 5v5h-1"/><path d="M6 16h12"/><path d="M7 16v2M17 16v2"/><circle cx="7.5" cy="12" r="1"/><circle cx="16.5" cy="12" r="1"/>'),
 "Máy giặt riêng": ("laundry", '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="12" cy="14" r="4"/><path d="M7 7h.01M10 7h.01"/>'),
 "Điều hoà": ("snowflake", '<path d="M12 2v20M4.9 6l14.2 12M4.9 18 19.1 6M2 12h20"/>'),
}
AMS = {1: ["Wifi","Hồ bơi","Gym","Thang máy","An ninh 24/7"], 2: [],
 3: ["Wifi","Chỗ đậu xe","Máy giặt riêng","Điều hoà"],
 4: ["Wifi","Hồ bơi","Gym","Thang máy","An ninh 24/7","Chỗ đậu xe","Máy giặt riêng","Điều hoà"],
 5: ["Điều hoà","Máy giặt riêng","Thang máy"], 6: ["Wifi","Điều hoà"],
 7: ["Hồ bơi","Gym","An ninh 24/7","Chỗ đậu xe"], 8: ["Wifi","Điều hoà","Máy giặt riêng","Chỗ đậu xe","Thang máy","Hồ bơi"]}
SPRITE = SPRITE.replace("</defs>", "".join('<symbol id="a-%s" viewBox="0 0 24 24">%s</symbol>' % (k, v[1]) for k, v in AM.items() if False) + "</defs>")
SPRITE = SPRITE.replace("</defs>", "".join('<symbol id="a-%s" viewBox="0 0 24 24">%s</symbol>' % (v[0], v[1]) for v in AM.values()) + "</defs>")
FIT = """<script>
document.querySelectorAll('.am-row').forEach(function(r){var ch=[].slice.call(r.querySelectorAll('.am'));if(!ch.length)return;
 var more=document.createElement('span');more.className='am-more';r.appendChild(more);
 var gap=10,W=r.clientWidth;function fits(n){var w=0;for(var i=0;i<n;i++)w+=ch[i].offsetWidth+(i?gap:0);
  var rest=ch.length-n;if(rest>0){more.textContent='+'+rest;more.style.display='';w+=gap+more.offsetWidth;}else{more.style.display='none';}return w<=W;}
 var n=ch.length;while(n>0&&!fits(n))n--;ch.forEach(function(c,i){c.hidden=i>=n;});fits(n);});
</script>"""

def ic(n, cls=""):
    return '<svg class="ic%s" aria-hidden="true"><use href="#i-%s"/></svg>' % ((" " + cls) if cls else "", n)


def page(title, body, vcls):
    return ('<!doctype html>\n<html lang="vi" data-scheme="dark">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            '<title>%s</title>\n<link rel="stylesheet" href="../../webapp/static/v2/tokens.css">\n'
            '<link rel="stylesheet" href="mock.css">\n</head>\n<body class="%s">\n%s\n%s\n%s\n</body>\n</html>\n'
            % (title, vcls, SPRITE, body, FIT))


def spec(pn, wc, m2):
    out = []
    for icn, v, suf in (("bed", pn, "PN"), ("bath2", wc, "WC"), ("area", m2, " m²")):
        if v is None:
            out.append('<span class="sp na">%s?</span>' % ic(icn))
        else:
            out.append('<span class="sp">%s%s%s</span>' % (ic(icn), v, "" if icn == "area" else ""))
    return "".join(out)


# (tên, giá, (pn,wc,m2), địa chỉ, trạng thái, ảnh, thiếu)
D = [
    ("2PN · Trương Quang Được, Ngũ Hành Sơn", "12,5tr", ("2", None, None), "Ngũ Hành Sơn, Đà Nẵng", "b", "p1", 3),
    ("Căn chưa đủ thông tin", None, (None, None, None), "Chưa có địa chỉ", "b", None, 7),
    ("3PN · Homestay", "35tr", ("3", "2", "110 m²"), "Chưa có địa chỉ", "b", "p2", 2),
    ("2PN · An Dương Vương, Ngũ Hành Sơn", "17,5tr", ("2", "1", "70 m²"), "Ngũ Hành Sơn, Đà Nẵng", "b", "p3", 0),
    ("2PN · Doãn Khuê, Ngũ Hành Sơn", "14,5tr", ("2", "2", "78 m²"), "Ngũ Hành Sơn, Đà Nẵng", "b", "p4", 1),
    ("2PN · Liên Chiểu", "14tr", ("2", None, "64 m²"), "Liên Chiểu, Đà Nẵng", "c", "p5", 2),
    ("2PN · Cẩm Lệ", "24tr", ("2", None, "72 m²"), "Cẩm Lệ, Đà Nẵng", "c", "p6", 2),
    ("1PN · Sơn Trà", "21tr", ("1", None, "50 m²"), "Sơn Trà, Đà Nẵng", "c", "p1", 0),
]
STT = {"b": ('<span class="st st--soon">Bổ sung</span>'), "c": '<span class="st st--attn">Cần kiểm tra lại</span>'}


def lack(n, label=True):
    return '<span class="lack">%s%s</span>' % (ic("alert"), ("Thiếu %d" % n) if label else n)


def thumb(img):
    return ('<img class="th" src="%s%s.jpg" alt="">' % (IMG, img) if img else '<span class="th th--none">%s</span>' % ic("camera"))


def pr(p):
    return '<span class="pr">%s</span>' % p if p else '<span class="pr pr--none">Chưa có giá</span>'


def sp_(t):
    pn, wc, m2 = t
    # m² lưu dạng "110 m²"; thiếu = "?"
    out = []
    for icn, v in (("bed", pn and pn + "PN"), ("bath2", wc and wc + "WC"), ("area", m2)):
        out.append('<span class="sp">%s%s</span>' % (ic(icn), v) if v else '<span class="sp na">%s?</span>' % ic(icn))
    return "".join(out)


def amrow(i, hide):
    a = AMS[i]
    if not a:
        return "" if hide else '<span class="am-row am-row--none">Chưa có tiện ích</span>'
    return '<span class="am-row">%s</span>' % "".join('<span class="am">%s%s</span>' % ('<svg aria-hidden="true"><use href="#a-%s"/></svg>' % AM[x][0], x) for x in a)


def row(v, d, size=64, idx=0):
    t, p, s, addr, st, img, miss = d
    if v == "cur":
        l3 = lack(miss) if miss else ""
        b = ('<span class="ln ln1"><span>%s</span>%s</span><span class="ln ln2"><span>%s</span>%s</span>'
             '<span class="ln ln3"><span>%s</span>%s</span>' % (t, pr(p), sp_(s), STT[st], addr, l3))
    elif v == "a":
        b = ('<span class="ln ln1"><span>%s</span>%s</span><span class="ln ln2"><span>%s</span>%s</span>'
             '<span class="ln ln3"><span>%s</span></span>' % (t, pr(p), sp_(s), STT[st], addr))
    elif v == "b":
        b = ('<span class="ln ln1"><span>%s</span>%s</span><span class="ln ln2"><span>%s</span>%s</span>'
             '<span class="ln ln3"><span>%s</span>%s</span>' % (t, pr(p), sp_(s), STT[st], addr, lack(miss) if miss else ""))
    elif v in ("b2", "b3", "b4", "b4h"):
        b = ('<span class="ln ln1"><span>%s</span>%s</span><span class="ln ln2"><span>%s</span>%s</span>'
             '<span class="ln ln3"><span>%s</span>%s</span>' % (t, pr(p), sp_(s), lack(miss, v == "b2") if miss else "", addr, STT[st]) + (amrow(idx, v == "b4h") if v in ("b4", "b4h") else ""))
    else:  # c
        tail = '<span class="tail">%s%s</span>' % (STT[st], ('<span class="dot-n" title="Thiếu %d">%s</span>' % (miss, miss)) if miss else "")
        b = ('<span class="ln ln1"><span>%s</span>%s</span><span class="ln ln2"><span>%s</span>%s</span>'
             % (t, pr(p), sp_(s), tail))
    return '<a class="cr" style="--sep:%dpx">%s<span class="cr__b">%s</span></a>' % (90 if v != "c" else 78, thumb(img), b)


def top():
    return ('<header class="hdr">Quản lý căn</header>'
            '<div class="seg" role="tablist"><button aria-selected="true">Căn hộ</button><button>Trang chia sẻ</button><button>Bài đăng</button></div>'
            '<div class="bar-s"><div class="search">%s Tìm theo tên, đường, khu</div><button class="sqr" aria-label="Lọc">%s</button></div>'
            '<div class="chips"><button class="chip" aria-pressed="true">Tất cả <small>19</small></button><button class="chip">Còn trống <small>12</small></button>'
            '<button class="chip">Thiếu thông tin <small>9</small></button><button class="chip">Đã thuê <small>3</small></button></div>'
            '<div class="cnt"><span>19 căn</span><div><button class="tb">Chọn để gửi</button><button class="tb">%s Thêm căn</button></div></div>'
            % (ic("search"), ic("filter"), ic("plus")))


for name, v, size in (("cur","cur",64),("a","a",64),("b","b",64),("c","c",64),("b80","b2",80),("b88","b3",88),("b4","b4",92),("b4h","b4h",92)):
    html = page("Quản lý căn - mẫu %s" % name, top() + '<div class="grp">%s</div>' % "".join(row(v, d, size, i + 1) for i, d in enumerate(D)), "v-b" + (" v-" + name if size != 64 else "") + (" v-b4" if name.startswith("b4") else ""))
    open(os.path.join(HERE, "list-%s.html" % name), "w", encoding="utf-8", newline=NL).write(html)
print("built")
