"""Mau v3 market2: 3 bien the dep hon cua thanh vi tri gia (mockup tinh, khong dung ma san pham).

LUU Y: moi con so la MINH HOA. median / p25 / p75 CO trong geo/market.py (get_market_insight)
nhung CHUA nam trong API listing_market_summary; dua vao API la viec cua luot sau.
Du lieu minh hoa: gia can 13tr, median 12tr, p25 11tr, p75 14tr, thap nhat 10,5tr, cao nhat 15tr, count 24, vs_median_pct +8.
Thang thanh = 10,5tr..15tr (thap nhat..cao nhat vung) nen dau phai ghi 15tr (khong phai 14tr).
Chi dung var(--...) tu webapp/static/v3/tokens.css, khong ma hex. HTML dung duong dan /static/... goc;
chup qua may chu tinh: python -m http.server <cong> --directory webapp, roi python build.py <cong>.
"""
import sys
from pathlib import Path
D = Path(__file__).resolve().parent
PORT = int(sys.argv[1])
LO, HI = 10.5, 15.0
pos = lambda v: '%.2f%%' % ((v - LO) / (HI - LO) * 100)
P_MED, P_DOT, P_25 = pos(12), pos(13), pos(11)
band = 'left:%s;width:%.2f%%' % (P_25, (14 - 11) / (HI - LO) * 100)
css = ''.join('<link rel="stylesheet" href="/static/%s">\n' % p for p in ['v3/tokens.css', 'v2/renter.css', 'v2/app2.css', 'v2/offers.css', 'v2/xboard.css', 'v2/schedule.css', 'v2/debrief.css', 'v2/kho.css', 'v2/me.css', 'v2/admin.css', 'v3/v3.css'])
style = '''<style>
.a2-box{margin-top:12px;padding:12px 16px 12px;background:var(--c-surface);border-radius:16px}
.a2-top{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:14px}
.a2-v{display:flex;align-items:center;gap:6px;font:600 15px/20px var(--f-body);color:var(--st-soon-fg);white-space:nowrap}
.a2-v svg{width:16px;height:16px;flex:none}.a2-v .mk2-num{font-weight:700}
.a2-v small{font:400 12px/16px var(--f-body);color:var(--c-muted)}
.a2-p{font:700 15px/20px var(--f-num);color:var(--c-text);white-space:nowrap}
.a2-bar{height:6px}.a2-bar .mk2-track,.a2-bar .mk2-band{top:0;height:6px}
.a2-bar .mk2-med{top:-4px;height:14px}.a2-bar .mk2-dot{top:-6px;width:18px;height:18px;margin-left:-9px;border-width:3px}
.a2-ends{display:flex;justify-content:space-between;margin:10px 8px 0;font:600 12px/16px var(--f-num);color:var(--c-muted)}
body{margin:0;background:var(--c-bg)}
.mk2-hero{height:150px;border-radius:var(--r-card);background:linear-gradient(135deg,var(--b-photo-bg),var(--b-surface-2))}
.mk2-box{margin-top:12px;padding:14px 16px 16px;background:var(--c-surface);border-radius:16px}
.mk2-bar{position:relative;margin:0 8px}
.mk2-track{position:absolute;left:0;right:0;border-radius:var(--r-pill);background:var(--b-line)}
.mk2-band{position:absolute;border-radius:var(--r-pill);background:color-mix(in srgb,var(--c-primary) 34%,var(--b-line))}
.mk2-med{position:absolute;width:2px;margin-left:-1px;background:var(--c-text);border-radius:1px}
.mk2-dot{position:absolute;width:22px;height:22px;margin-left:-11px;border-radius:50%;background:var(--c-primary);border:4px solid var(--c-surface);box-sizing:border-box;box-shadow:0 0 0 1.5px var(--c-primary)}
.mk2-num{font-family:var(--f-num);font-variant-numeric:tabular-nums}
.mka-verdict{display:flex;align-items:center;gap:8px;margin-bottom:6px;font:600 16px/22px var(--f-body);color:var(--st-soon-fg)}
.mka-verdict svg{width:18px;height:18px;flex:none}
.mka-verdict .mk2-num{font-weight:700}
.mka-sub{font:400 13px/18px var(--f-body);color:var(--c-muted);margin-bottom:24px}
.mka-sub b{font-family:var(--f-num);color:var(--c-text)}
.mka-bar{height:12px}.mka-bar .mk2-track,.mka-bar .mk2-band{top:0;height:12px}
.mka-bar .mk2-med{top:-5px;height:22px}.mka-bar .mk2-dot{top:-5px}
.mka-lab{position:relative;height:36px;margin:12px 8px 0;font:400 12px/16px var(--f-body);color:var(--c-muted)}
.mka-lab>div{position:absolute;top:0;white-space:nowrap;display:flex;flex-direction:column;gap:2px}
.mka-lab b{font:600 14px/18px var(--f-num);color:var(--c-text)}
.mka-l0{left:0}.mka-l1{transform:translateX(-50%);align-items:center}.mka-l2{right:0;text-align:right;align-items:flex-end}
.mka-key{display:flex;align-items:center;gap:6px;margin-top:6px;font:400 12px/16px var(--f-body);color:var(--c-muted)}
.mka-key i{width:22px;height:8px;border-radius:var(--r-pill);background:color-mix(in srgb,var(--c-primary) 34%,var(--b-line))}
.mkb-t{font:500 13px/18px var(--f-body);color:var(--c-muted);margin-bottom:40px}
.mkb-bar{height:4px}.mkb-bar .mk2-track{top:0;height:4px}
.mkb-bar .mk2-med{top:-6px;height:16px}
.mkb-bar .mk2-dot{top:-9px}
.mkb-bub{position:absolute;bottom:20px;transform:translateX(-50%);padding:5px 12px;border-radius:12px;background:var(--c-primary);color:var(--c-on-primary);font:700 14px/18px var(--f-num);white-space:nowrap}
.mkb-bub:after{content:"";position:absolute;left:50%;bottom:-5px;width:10px;height:10px;margin-left:-5px;background:var(--c-primary);transform:rotate(45deg);border-radius:0 0 3px 0}
.mkb-lab{position:relative;height:20px;margin:22px 8px 0;font:400 12px/16px var(--f-body);color:var(--c-muted);white-space:nowrap}
.mkb-lab>span{position:absolute;top:0}.mkb-lab b{font:600 12px/16px var(--f-num);color:var(--c-text)}
.mkc-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:22px}
.mkc-title{font:600 16px/22px var(--f-body);color:var(--c-text)}
.mkc-badge{display:inline-flex;align-items:center;gap:4px;padding:4px 10px;border-radius:var(--r-pill);background:var(--st-soon-bg);border:1px solid var(--st-soon-bd);color:var(--st-soon-fg);font:700 14px/18px var(--f-num);white-space:nowrap}
.mkc-badge svg{width:13px;height:13px}
.mkc-bar{height:10px}.mkc-bar .mk2-track,.mkc-bar .mk2-band{top:0;height:10px}
.mkc-bar .mk2-med{top:-4px;height:18px}.mkc-bar .mk2-dot{top:-6px}
.mkc-ends{display:flex;justify-content:space-between;margin:10px 8px 0;font:600 12px/16px var(--f-num);color:var(--c-muted)}
.mkc-note{margin-top:14px;padding-top:12px;border-top:1px solid var(--b-line);font:500 14px/20px var(--f-body);color:var(--c-text)}
.mkc-note b{font:700 14px/20px var(--f-num)}
.mkc-foot{margin-top:4px;font:400 12px/16px var(--f-body);color:var(--c-muted)}
</style>'''
up = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'
BARA = '<div class="mk2-bar mka-bar"><div class="mk2-track"></div><div class="mk2-band" style="%s"></div><div class="mk2-med" style="left:%s"></div><div class="mk2-dot" style="left:%s"></div></div>' % (band, P_MED, P_DOT)
A = ('<div class="mk2-box"><div class="mka-verdict">' + up + '<span>Cao hơn trung vị <span class="mk2-num">8%</span></span></div>'
     '<div class="mka-sub">Giá <b>13tr</b> so với 24 căn tương tự</div>' + BARA +
     '<div class="mka-lab"><div class="mka-l0"><span>Thấp</span><b>10,5tr</b></div><div class="mka-l1" style="left:' + P_MED + '"><span>Trung vị</span><b>12tr</b></div><div class="mka-l2"><span>Cao</span><b>15tr</b></div></div>'
     '<div class="mka-key"><i></i>Phần lớn căn tương tự</div></div>')
B = ('<div class="mk2-box"><div class="mkb-t">So với 24 căn tương tự</div>'
     '<div class="mk2-bar mkb-bar"><div class="mk2-track"></div><div class="mk2-med" style="left:' + P_MED + '"></div><div class="mk2-dot" style="left:' + P_DOT + '"></div><div class="mkb-bub" style="left:' + P_DOT + '">13tr</div></div>'
     '<div class="mkb-lab"><span style="left:0">10,5tr</span><span style="left:' + P_MED + ';transform:translateX(-50%)">Trung vị <b>12tr</b></span><span style="right:0">15tr</span></div></div>')
C = ('<div class="mk2-box"><div class="mkc-head"><div class="mkc-title">Giá so với thị trường</div><div class="mkc-badge">' + up + '+8%</div></div>'
     '<div class="mk2-bar mkc-bar"><div class="mk2-track"></div><div class="mk2-band" style="' + band + '"></div><div class="mk2-med" style="left:' + P_MED + '"></div><div class="mk2-dot" style="left:' + P_DOT + '"></div></div>'
     '<div class="mkc-ends"><span>10,5tr</span><span>15tr</span></div>'
     '<div class="mkc-note">Phần lớn căn tương tự từ <b>11tr</b> đến <b>14tr</b></div>'
     '<div class="mkc-foot">24 căn tương tự · số liệu TrueNest</div></div>')
page = '''<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=390,initial-scale=1">
<title>Mau @K@</title>
''' + css + style + '''</head><body>
<div class="tn-page v3-detail" style="padding:12px 16px 24px"><div class="tn-detail"><div class="tn-detail__hero"><div class="mk2-hero"></div></div>
<div class="tn-dh" style="padding:12px 0 0"><div class="tn-dp"><span class="tn-num">13 triệu</span><small>/tháng</small></div>
<h1 class="tn-dn">45 Lê Quang Đạo, Mỹ An, Ngũ Hành Sơn</h1></div>
@BLOCK@
<div class="tn-facts"><div class="tn-fact"><b>2</b><span>Phòng ngủ</span></div><div class="tn-fact"><b>2</b><span>Phòng tắm</span></div><div class="tn-fact"><b>75 m²</b><span>Diện tích</span></div><div class="tn-fact"><b>Đủ</b><span>Nội thất</span></div>
<div class="tn-fact"><b>Biển</b><span>View</span></div><div class="tn-fact"><b>Có</b><span>Thú cưng</span></div><div class="tn-fact"><b>01/12</b><span>Trống từ</span></div><div class="tn-fact"><b>2 tháng</b><span>Cọc</span></div></div>
</div></div></body></html>'''
up = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'
A2 = ('<div class="a2-box"><div class="a2-top"><div class="a2-v">' + up + '<span>Cao hơn trung vị <span class="mk2-num">8%</span> <small>· 24 căn</small></span></div></div>'
      '<div class="mk2-bar a2-bar"><div class="mk2-track"></div><div class="mk2-band" style="' + band + '"></div><div class="mk2-med" style="left:' + P_MED + '"></div><div class="mk2-dot" style="left:' + P_DOT + '"></div></div>'
      '<div class="a2-ends"><span>10,5tr</span><span>15tr</span></div></div>')
V = {'A2-gon': A2}
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    import mimetypes
    ROOT = D.parents[1] / 'webapp' / 'static'
    def serve(route):
        f = ROOT / route.request.url.split('/static/', 1)[1].split('?')[0]
        route.fulfill(status=200, content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream', body=f.read_bytes()) if f.is_file() else route.fulfill(status=404, body='')
    pg.route('**/static/**', serve)
    for k, blk in V.items():
        html = page.replace('@K@', k).replace('@BLOCK@', blk)
        (D / (k + '.html')).write_text(html, encoding='utf-8')
        url = 'http://127.0.0.1:%d/mock.html' % PORT
        pg.route(url, lambda r, q=None, h=html: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=h))
        for sch, suf in (('light', 'sang'), ('dark', 'toi')):
            pg.goto(url); pg.evaluate("s=>document.documentElement.setAttribute('data-scheme',s)", sch)
            pg.evaluate('document.fonts.ready'); pg.wait_for_timeout(500)
            fam = pg.evaluate("[document.fonts.check('600 14px \"Be Vietnam Pro\"'), document.fonts.check('700 14px \"Space Grotesk\"'), getComputedStyle(document.querySelector('.tn-dn')).fontFamily.slice(0,40)]")
            pg.screenshot(path=str(D / ('%s-%s.png' % (k, suf))))
            print(k, suf, fam, pg.evaluate('document.documentElement.scrollWidth'))
        pg.unroute(url)
    b.close()
