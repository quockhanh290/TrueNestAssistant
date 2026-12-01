"""Man mini app DUNG TAY cho landing (thay anh chup). Idempotent: chen/ghi de hai khoi giua marker trong
webapp/static/landing/landing.css (CSS) va demo.js (JS). CSS viet bang px theo khung 390px cua app v3 roi doi sang
calc(var(--u)*N) de co theo be rong khung dien thoai (--u = 100cqw/390). Mau CHI qua token --b-*; khong hex.
Doi chieu: tung lop CSS lay tu webapp/static/v3/v3.css, outcome3.css, v2/app2.css (ten lop ghi trong comment)."""
import re, pathlib
R = pathlib.Path(__file__).resolve().parents[3]
L = R / 'webapp/static/landing'

CSS_SRC = r"""
.scr{--u:calc(100cqw / 390);--f-body:'Be Vietnam Pro',system-ui,sans-serif;--f-num:'Space Grotesk','Be Vietnam Pro',sans-serif;position:absolute;inset:0;overflow:hidden;background:var(--b-bg);color:var(--b-ink);font:400 14px/20px var(--f-body);animation:dmf .45s ease-out}
.scr *{box-sizing:border-box;margin:0}
.scr svg{flex:none;display:block}
.scr .hd{height:44px;display:flex;align-items:center;justify-content:center;font:600 16px/22px var(--f-body);background:var(--b-bar)}
.scr .pg{padding:0 16px}
.scr h1{font:700 26px/32px var(--f-num);margin:6px 4px 4px}
.scr .sub{margin:0 4px 12px;font:400 14px/20px var(--f-body);color:var(--b-ink-2)}
/* v3.css .v3-seg */
.scr .seg{display:flex;gap:4px;padding:4px;margin:6px 0 4px;background:var(--b-surface-2);border-radius:14px}
.scr .seg i{flex:1;min-height:36px;display:flex;align-items:center;justify-content:center;border-radius:10px;font:500 14px/20px var(--f-body);font-style:normal;color:var(--b-ink-2)}
.scr .seg i.on{background:var(--b-primary);color:var(--b-on-primary);font-weight:600;box-shadow:var(--b-shadow)}
/* .tn-btn--soft .tn-btn--sm */
.scr .bsoft{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border-radius:999px;background:var(--b-surface-2);color:var(--b-link);font:600 13px/18px var(--f-body)}
.scr .head{display:flex;align-items:center;justify-content:space-between}
/* .tn-sec */
.scr .sec{display:flex;align-items:center;justify-content:space-between;margin:16px 4px 8px;font:600 16px/22px var(--f-body)}
.scr .sec span{font:500 13px/18px var(--f-body);color:var(--b-ink-2)}
/* v3.css .v3-vw */
.scr .vw{display:block;padding:12px 14px;margin:0 0 8px;border-radius:16px;background:var(--b-surface)}
.scr .vw .tp{display:flex;align-items:center;gap:10px}
.scr .vw .tm{display:block;flex:none;width:60px;font:600 17px/22px var(--f-num);color:var(--b-ink)}
.scr .vw .tm small{display:block;font:400 12px/16px var(--f-num);color:var(--b-ink-3)}
.scr .vw .vb{display:block;min-width:0;flex:1}
.scr .vw .nm{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:600 15px/20px var(--f-body)}
.scr .vw .vs{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font:400 13px/18px var(--f-body);color:var(--b-ink-3)}
/* v2/app2.css .tn-pill: nen = mau trang thai pha 15% voi nen the */
.scr .pill{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:999px;font:600 12px/16px var(--f-body);white-space:nowrap;flex:none;background:color-mix(in srgb,var(--st) 15%,var(--b-surface));color:var(--st)}
.scr .pill.soon{--st:var(--b-soon)}.scr .pill.open{--st:var(--b-open)}.scr .pill.urgent{--st:var(--b-urgent)}
/* outcome3.css .v3-oc */
.scr .oc .card{background:var(--b-surface);border-radius:20px;margin-top:10px}
.scr .oc .who2{display:flex;align-items:center;gap:12px;padding:12px 14px}
.scr .av{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;background:var(--st-open-soft);color:var(--b-open);font:600 16px/1 var(--f-body);flex:none}
.scr .oc .wb{flex:1;min-width:0}
.scr .oc .wb b{display:block;font:600 16px/22px var(--f-body)}
.scr .oc .wb span{display:block;font:400 13px/18px var(--f-body);color:var(--b-ink-2)}
.scr .oc .home{padding:12px}
.scr .oc .ht{display:flex;align-items:center;gap:12px}
.scr .oc .pz{position:relative;flex:none;width:56px;height:56px;border-radius:12px;overflow:hidden;background:var(--b-photo-bg)}
.scr .oc .pz img,.scr .pz img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.scr .oc .hb{flex:1;min-width:0}
.scr .oc .hb b{display:block;font:600 15px/20px var(--f-body);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.scr .oc .hb span{display:block;font:400 13px/18px var(--f-body);color:var(--b-ink-2)}
.scr .oc .n{flex:none;align-self:flex-start;font:500 12px/16px var(--f-num);color:var(--b-ink-3)}
.scr .oc .opts{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}
.scr .oc .opt{display:flex;align-items:center;justify-content:center;gap:6px;min-height:44px;border:1px solid var(--b-line);border-radius:14px;background:var(--b-surface-2);font:500 14px/20px var(--f-body)}
.scr .oc .opt.on{background:var(--b-primary);border-color:var(--b-primary);color:var(--b-on-primary);font-weight:600}
/* nut day (actionbar) */
.scr .abar{position:absolute;left:0;right:0;bottom:0;display:flex;gap:8px;padding:10px 16px 18px;background:var(--b-bg)}
.scr .abar i{height:48px;display:flex;align-items:center;justify-content:center;border-radius:14px;font:600 15px/20px var(--f-body);font-style:normal;flex:1;background:var(--b-primary);color:var(--b-on-primary)}
.scr .abar i.sec2{flex:0 0 156px;background:var(--b-surface-2);color:var(--b-ink);border:1px solid var(--b-line)}
.scr .abar i.sec2.bad{color:var(--b-urgent)}
.scr .abar i.soft{background:var(--st-soon-soft);color:var(--b-link)}
/* chi tiet can (v2/app2.css .tn-detail*) */
.scr .hero{position:relative;margin:4px 16px 0;height:206px;border-radius:20px;overflow:hidden;background:var(--b-photo-bg)}
.scr .hero img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.scr .hero .st,.scr .hero .cnt{position:absolute;bottom:10px;display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 12px;border-radius:999px;background:var(--b-surface);font:500 13px/18px var(--f-body)}
.scr .hero .st{left:10px}.scr .hero .st:before{content:"";width:8px;height:8px;border-radius:50%;background:var(--b-open)}
.scr .hero .cnt{right:10px}
.scr .price{margin:12px 16px 0;font:700 30px/34px var(--f-num)}.scr .price small{font:500 15px/20px var(--f-body);color:var(--b-ink-2);margin-left:4px}
.scr .ttl{margin:6px 16px 0;font:600 17px/22px var(--f-body)}
.scr .own{display:flex;align-items:center;gap:12px;margin:12px 16px 0;padding:12px 16px;border-radius:20px;background:var(--b-surface-2)}
.scr .own .av{background:var(--b-primary);color:var(--b-on-primary);width:40px;height:40px}
.scr .own .wb{flex:1}.scr .own .wb b{display:block;font:600 15px/20px var(--f-body)}.scr .own .wb span{font:500 13px/18px var(--f-num);color:var(--b-ink-2);letter-spacing:.02em}
.scr .call{width:36px;height:36px;border-radius:50%;background:var(--b-primary);color:var(--b-on-primary);display:grid;place-items:center}
.scr .num{display:flex;align-items:center;justify-content:space-between;margin:10px 16px 0;padding:12px 16px;border-radius:20px;background:var(--b-surface)}
.scr .num b{display:block;font:500 20px/26px var(--f-num)}.scr .num span{display:block;font:400 13px/18px var(--f-body);color:var(--b-ink-2)}.scr .num .call{display:grid}
.scr .facts{display:grid;grid-template-columns:repeat(4,1fr);margin:10px 16px 0;padding:10px 0;border-radius:20px;background:var(--b-surface)}
.scr .facts div{display:flex;flex-direction:column;align-items:center;gap:2px;padding:6px 2px;text-align:center;border-left:1px solid var(--b-line)}
.scr .facts div:nth-child(4n+1){border-left:0}
.scr .facts svg{color:var(--b-link);margin-bottom:2px}
.scr .facts b{font:600 13px/18px var(--f-body)}.scr .facts span{font:400 12px/16px var(--f-body);color:var(--b-ink-2)}
"""

ICON = r"""
  function ic(p, s) { return '<svg width="' + (s || 16) + '" height="' + (s || 16) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>'; }
  var P = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m11 12 9-9M16 7l3 3"/>',
    hourglass: '<path d="M6 2h12M6 22h12M7 2c0 6 5 7 5 10s-5 4-5 10M17 2c0 6-5 7-5 10s5 4 5 10"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.5 7.2L3 21l1.8-5.5A8 8 0 1 1 21 12z"/>',
    x: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
    phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    bed: '<path d="M2 18v-7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v7M2 18h20M2 14h20M6 9V6h5v3"/>',
    bath: '<path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2"/>',
    area: '<path d="m15 3 6 0 0 6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
    sofa: '<path d="M4 11V8a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v3M2 13a2 2 0 0 1 4 0v2h12v-2a2 2 0 0 1 4 0v4H2zM6 17v2M18 17v2"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    paw: '<circle cx="6" cy="10" r="1.6"/><circle cx="10" cy="6" r="1.6"/><circle cx="14" cy="6" r="1.6"/><circle cx="18" cy="10" r="1.6"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5c0 2-2 2-4 1-2 1-4 1-4-1z"/>',
    cal: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><circle cx="7" cy="7" r="1.2"/>'
  };
  function I(n, s) { return ic(P[n], s); }
  function pill(t, c) { return '<span class="pill ' + c + '">' + t + '</span>'; }
"""

JS_SRC = r"""
  /* ===== Man mini app dung tay (gen_screens.py). Doi chieu v3: tung ham ghi ten lop/hàm goc. ===== */
""" + ICON + r"""
  var PH = function (n) { return '<img src="' + isrc(n || 'photo') + '" alt="" decoding="async">'; };
  function vwRow(tm, dt, who, sub, st) {
    return '<div class="vw"><div class="tp"><span class="tm">' + tm + '<small>' + dt + '</small></span><div class="vb"><b class="nm">' + who + '</b><span class="vs">' + sub + '</span></div>' + st + '</div></div>';
  }
  var LSCR = {
    /* /v3/viewings: pages-viewings.js (v3-seg + tn-sec + v3-vw--row) */
    'vw-list': function () {
      return '<div class="hd">Lịch xem</div><div class="pg"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
        '<div class="seg"><i class="on">Sắp tới 6</i><i>Chờ chốt 2</i><i>Đã xem 18</i></div>' +
        '<div class="sec">Thứ Tư, 02/12<span>3 buổi</span></div>' +
        vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Đã hẹn', 'soon')) +
        vwRow('10:00', '02/12', 'Ivan Petrov', '3PN · Mỹ Khê Horizon', pill('Đã hẹn', 'soon')) +
        vwRow('15:30', '02/12', 'Sophie Martin', '1PN · An Thượng Loft +1', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Năm, 03/12<span>1 buổi</span></div>' +
        vwRow('09:00', '03/12', 'Lukas Schneider', 'Villa 3PN · Hà Bổng, Ngũ Hành Sơn', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Sáu, 04/12<span>1 buổi</span></div>' +
        vwRow('17:00', '04/12', 'Nguyễn Văn Phúc', '2PN · Riverside Pearl', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Hai, 07/12<span>1 buổi</span></div>' +
        vwRow('11:00', '07/12', 'Kim Ji-woo', '1PN · Sunrise Nest', pill('Đã hẹn', 'soon')) +
        '</div>';
    },
    /* /v3/viewings/:id/outcome: pages-viewing-outcome.js + outcome3.css */
    'vw-outcome': function () {
      function home(n, t, s, img) {
        return '<div class="card home"><div class="ht"><span class="pz">' + PH() + '</span><div class="hb"><b>' + t + '</b><span>' + s + '</span></div><span class="n">Căn ' + n + '/2</span></div>' +
          '<div class="opts"><span class="opt">' + I('key') + 'Chốt</span><span class="opt">' + I('hourglass') + 'Sắp chốt</span><span class="opt">' + I('chat') + 'Cân nhắc</span><span class="opt">' + I('x') + 'Loại</span></div></div>';
      }
      return '<div class="hd">Kết quả buổi xem</div><div class="pg oc"><h1>Kết quả buổi xem</h1><p class="sub">Khách thế nào ạ?</p>' +
        '<div class="card who2"><span class="av">N</span><div class="wb"><b>Anna Novak</b><span>02/12 09:00</span></div>' + pill('Khách từ TrueNest', 'open') + '</div>' +
        home(1, '2PN · Coral Bay Suites', 'Sơn Trà · 11,5tr') + home(2, '2PN · Green Leaf Apartment', 'Thanh Khê · 10,5tr', 'scr-ph1') + '</div>' +
        '<div class="abar"><i class="sec2 bad">Khách không đến</i><i>Lưu kết quả</i></div>';
    },
    /* /v3/listings/:id: chi tiet can (tn-detail*) */
    'ct-b': function () {
      var f = [['bed', '2', 'Phòng ngủ'], ['bath', '1', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
               ['eye', 'Thành phố', 'Tầm nhìn'], ['paw', 'Không', 'Thú cưng'], ['cal', 'Từ 17/12', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
      return '<div class="hd">TrueNest</div><div class="hero">' + PH() + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
        '<div class="price">10,5tr<small>/tháng</small></div><div class="ttl">Green Leaf Apartment</div>' +
        '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000313</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
        '<div class="num"><div><span>Số trong tin</span><b>0900000101</b><span>Số của anh</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
    }
  };
  window.LSCR = LSCR;
"""


def px_to_u(css):
    return re.sub(r'(-?\d+(?:\.\d+)?)px', lambda m: 'calc(var(--u)*%s)' % m.group(1) if m.group(1) != '0' else '0', css)


def patch(path, begin, end, body):
    t = path.read_text(encoding='utf-8')
    blk = begin + '\n' + body.strip('\n') + '\n' + end
    if begin in t:
        a = t.index(begin); b = t.index(end) + len(end)
        t = t[:a] + blk + t[b:]
    return t, blk


# CSS: them vao cuoi landing.css
p = L / 'landing.css'
t = p.read_text(encoding='utf-8')
cb, ce = '/* SCR-BEGIN gen_screens.py */', '/* SCR-END */'
blk = cb + '\n' + px_to_u(CSS_SRC).strip() + '\n' + ce
if cb in t:
    t = t[:t.index(cb)] + blk + t[t.index(ce) + len(ce):]
else:
    t = t.rstrip('\n') + '\n' + blk + '\n'
p.write_text(t, encoding='utf-8')

# JS: chen truoc 'Demo.prototype.add' trong demo.js, va them nhanh s.scr
p = L / 'demo.js'
t = p.read_text(encoding='utf-8')
jb, je = '  /* SCR-BEGIN gen_screens.py */', '  /* SCR-END */'
blk = jb + '\n' + JS_SRC.strip('\n') + '\n' + je + '\n'
if jb in t:
    t = t[:t.index(jb)] + blk + t[t.index(je) + len(je) + 1:]
else:
    k = t.index('  Demo.prototype.reset')
    t = t[:k] + blk + t[k:]
hook = "    } else if (s.k === 'app' && s.scr) {\n      this.app.innerHTML = '<div class=\"scr\">' + LSCR[s.scr]() + '</div>';\n"
t = t.replace("this.app.innerHTML = LSCR[s.scr]();", "this.app.innerHTML = '<div class=\"scr\">' + LSCR[s.scr]() + '</div>';")
if "s.k === 'app' && s.scr" not in t:
    t = t.replace("    } else if (s.k === 'app' && s.bar) {", hook + "    } else if (s.k === 'app' && s.bar) {", 1)
p.write_text(t, encoding='utf-8')
print('ok')

# demos.json: buoc app co img nam trong BUILT -> doi sang man dung tay (scr). Chay SAU cac gen_demos_*.py.
import json
BUILT = {'vw-list': 'vw-list', 'vw-outcome': 'vw-outcome', 'ct-b': 'ct-b'}
dp = L / 'demos.json'
D = json.loads(dp.read_text(encoding='utf-8'))
n = 0
for d in D.values():
    for s in d['steps']:
        if s.get('k') == 'app' and s.get('img') in BUILT:
            s['scr'] = BUILT[s['img']]; n += 1
dp.write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('demos doi sang man dung tay:', n)
