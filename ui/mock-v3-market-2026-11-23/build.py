import glob, os
from pathlib import Path
D = Path(__file__).resolve().parent
ROOT = D.parents[1]
base = 'file:///' + str(ROOT).replace('\\', '/') + '/webapp/static/'
css = ''.join('<link rel="stylesheet" href="%s%s">\n' % (base, p) for p in ['v3/tokens.css', 'v2/renter.css', 'v2/app2.css', 'v2/offers.css', 'v2/xboard.css', 'v2/schedule.css', 'v2/debrief.css', 'v2/kho.css', 'v2/me.css', 'v2/admin.css', 'v3/v3.css'])
head = '<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=390,initial-scale=1">\n<title>Mau %s</title>\n'
style = '''<style>
body{margin:0;background:var(--c-bg)}
.mk-hero{height:150px;border-radius:var(--r-card);background:linear-gradient(135deg,var(--b-photo-bg),var(--b-surface-2))}
.mk-chip{display:inline-flex;align-items:center;white-space:nowrap;margin-top:6px;padding:4px 10px;border-radius:var(--r-pill);background:var(--c-surface);color:var(--st-attn-fg);font:500 13px/18px var(--f-body)}
.mk-chip b{font-weight:600}.mk-chip i{font-style:normal;color:var(--c-muted);margin:0 6px}
.mk-box{margin-top:12px;padding:12px 14px;background:var(--c-surface);border-radius:16px}
.mk-t{font:500 13px/18px var(--f-body);color:var(--c-muted);margin-bottom:26px}
.mk-bar{position:relative;height:8px;border-radius:var(--r-pill);background:var(--b-line);margin:0 6px}
.mk-med{position:absolute;top:-5px;width:2px;height:18px;background:var(--c-text);left:42.86%}
.mk-dot{position:absolute;top:-6px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:var(--c-primary);border:3px solid var(--c-surface);left:71.43%;box-sizing:border-box}
.mk-dotl{position:absolute;top:-26px;margin-left:-30px;width:60px;text-align:center;font:600 12px/16px var(--f-num);color:var(--st-attn-fg);left:71.43%}
.mk-lab{display:flex;justify-content:space-between;margin-top:12px;font:400 12px/16px var(--f-body);color:var(--c-muted);white-space:nowrap}
.mk-lab b{font:600 12px/16px var(--f-num);color:var(--c-text)}
.mk-tiles{display:grid;grid-template-columns:repeat(3,1fr) 1.15fr;gap:8px;margin-top:12px}
.mk-tile{display:flex;flex-direction:column;align-items:center;justify-content:center;padding:10px 4px;background:var(--c-surface);border-radius:14px;min-width:0}
.mk-tile b{font:700 15px/20px var(--f-num);white-space:nowrap}.mk-tile span{font:400 12px/16px var(--f-body);color:var(--c-muted);white-space:nowrap}
.mk-tile--hl{background:var(--c-primary);color:var(--c-on-primary)}.mk-tile--hl span{color:var(--c-on-primary)}
.mk-sub{margin:8px 2px 0;font:400 12px/16px var(--f-body);color:var(--c-muted)}
.mk-pill{display:inline-flex;align-items:center;gap:4px;margin-left:auto;align-self:center;padding:5px 10px;border:0;border-radius:var(--r-pill);background:var(--c-surface);color:var(--st-attn-fg);font:600 13px/16px var(--f-body);white-space:nowrap}
.mk-pill svg{width:14px;height:14px}
</style></head><body>
'''
body = '''<div class="tn-page v3-detail" style="padding:12px 16px 24px"><div class="tn-detail"><div class="tn-detail__hero"><div class="mk-hero"></div></div>
<div class="tn-dh" style="padding:12px 0 0"><div class="tn-dp"><span class="tn-num">13 triệu</span><small>/tháng</small>%(pill)s</div>
<h1 class="tn-dn">45 Lê Quang Đạo, Mỹ An, Ngũ Hành Sơn</h1>%(sub)s</div>
%(block)s
<div class="tn-facts"><div class="tn-fact"><b>2</b><span>Phòng ngủ</span></div><div class="tn-fact"><b>2</b><span>Phòng tắm</span></div><div class="tn-fact"><b>75 m²</b><span>Diện tích</span></div><div class="tn-fact"><b>Đủ</b><span>Nội thất</span></div>
<div class="tn-fact"><b>Biển</b><span>View</span></div><div class="tn-fact"><b>Có</b><span>Thú cưng</span></div><div class="tn-fact"><b>01/12</b><span>Trống từ</span></div><div class="tn-fact"><b>2 tháng</b><span>Cọc</span></div></div>
</div></div></body></html>'''
arrow = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'
v = {
 '01-chu-gon': dict(pill='', sub='<div class="mk-chip"><b>Cao hơn trung vị 8%</b><i>·</i>24 căn tương tự</div>', block=''),
 '02-thanh-vi-tri': dict(pill='', sub='', block='<div class="mk-box"><div class="mk-t">Giá so với 24 căn tương tự</div><div class="mk-bar"><div class="mk-med"></div><div class="mk-dot"></div><div class="mk-dotl">13tr</div></div><div class="mk-lab"><span>Thấp <b>10,5tr</b></span><span>Trung vị <b>12tr</b></span><span>Cao <b>14tr</b></span></div></div>'),
 '03-ba-o-so-lieu': dict(pill='', sub='', block='<div class="mk-tiles"><div class="mk-tile"><b>10,5tr</b><span>Thấp</span></div><div class="mk-tile"><b>12tr</b><span>Trung vị</span></div><div class="mk-tile"><b>14tr</b><span>Cao</span></div><div class="mk-tile mk-tile--hl"><b>+8%</b><span>Căn này</span></div></div><div class="mk-sub">24 căn tương tự · TrueNest</div>'),
 '04-huy-hieu': dict(pill='<button type="button" class="mk-pill">' + arrow + '+8% so với trung vị</button>', sub='<div class="mk-sub" style="margin:4px 0 0;text-align:right">24 căn tương tự · TrueNest</div>', block=''),
}
for k, x in v.items():
    (D / (k + '.html')).write_text(head % k + css + style + body % x, encoding='utf-8')
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 620}, device_scale_factor=2)
    for k in v:
        pg.goto('file:///' + str(D / (k + '.html')).replace('\\', '/')); pg.wait_for_timeout(600)
        pg.screenshot(path=str(D / (k + '.png'))); print(k, pg.evaluate('document.documentElement.scrollWidth'))
    b.close()
