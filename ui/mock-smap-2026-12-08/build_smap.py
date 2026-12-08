# SMAP mock 08/12/2026: chế độ «Bản đồ» (mẫu). Dựng từ HTML thật /s/ đã lưu trong ui/mock-bookall-2026-12-08/v2/m_{vi,en}.html.
# Ảnh nền bản đồ là ẢNH GIỮ CHỖ (không có GOOGLE_MAPS_KEY trong máy này); vị trí ghim/bán kính tính bằng
# geo.map_google._fit_zoom + geo.map_geo.LEVEL_RADIUS_M thật (toạ độ làm tròn 3 số lẻ từ catalog).
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
from playwright.sync_api import sync_playwright
from geo import map_google, map_geo
import re

LANG = sys.argv[1] if len(sys.argv) > 1 else 'vi'
SRC = os.path.join(ROOT, 'ui', 'mock-bookall-2026-12-08', 'v2', 'm_%s.html' % LANG)
h = open(SRC, encoding='utf-8').read()
M = os.path.join(HERE, '_m_%s.html' % LANG); open(M, 'w', encoding='utf-8').write(h)

T = {'vi': dict(list='Danh sách', grid='Lưới', map='Bản đồ', cnt='3 căn', chip='Vị trí gần đúng',
        note='Ghim là vị trí gần đúng, không phải địa chỉ chính xác. Chạm một căn để xem chi tiết.',
        saved='Trong danh sách xem', rented='Đã cho thuê', miss='1 căn chưa có vị trí trên bản đồ',
        lg1='Trong danh sách xem', lg2='Đã cho thuê', ph='ẢNH GIỮ CHỖ · không phải Google Maps'),
     'en': dict(list='List', grid='Grid', map='Map', cnt='3 homes', chip='Approximate location',
        note='Pins show an approximate position, not the exact address. Tap a home for details.',
        saved='In viewing list', rented='Rented', miss='1 home has no location on the map',
        lg1='In viewing list', lg2='Rented', ph='PLACEHOLDER IMAGE · not Google Maps')}[LANG]

# toạ độ minh hoạ, đúng tầng làm mờ của code thật: #1 phường (1000 m), #2 toà nhà (200 m), #3 toà nhà (200 m)
CAT = map_geo.load_catalog()
cases = [{"ward": "An Hải", "district": "Sơn Trà"}, {"building_name": "Aria Grand"}, {"building_name": "Areca Riverside Hotel"}]
targets = [map_geo.resolve_map_target(c, catalog=CAT) for c in cases]
assert all(targets), targets
FW = 366.0   # bề rộng khung ảnh CSS px ở khổ 390
def place(tgts):
    pts = [(t['lat'], t['lon']) for t in tgts]
    clat, clon, zoom, px = map_google._fit_zoom(pts)
    cx, cy = px(clat, clon, zoom)
    xy = []
    for t in tgts:
        x, y = px(t['lat'], t['lon'], zoom)
        xy.append([(50 + (x - cx) / 640 * 100) / 100 * FW, (50 + (y - cy) / 480 * 100) / 100 * (FW * 0.75)])
    # TÁCH GHIM: nhóm các ghim cách nhau < 30 px (nối chuỗi), đặt lại trên vòng tròn bán kính 15 px quanh trọng tâm nhóm
    n = len(xy); grp = list(range(n))
    def f(i):
        while grp[i] != i: i = grp[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            if math.hypot(xy[i][0] - xy[j][0], xy[i][1] - xy[j][1]) < 30: grp[f(j)] = f(i)
    out = [list(p) for p in xy]
    for g in set(f(i) for i in range(n)):
        mem = [i for i in range(n) if f(i) == g]
        if len(mem) > 1:
            mx = sum(xy[i][0] for i in mem) / len(mem); my = sum(xy[i][1] for i in mem) / len(mem)
            for k, i in enumerate(mem):
                a = -math.pi / 2 + 2 * math.pi * k / len(mem)
                out[i] = [mx + 15 * math.cos(a), my + 15 * math.sin(a)]
    return [dict(l=round(x / FW * 100, 1), t=round(y / (FW * 0.75) * 100, 1), level=t['level']) for (x, y), t in zip(out, tgts)]

CAT = map_geo.load_catalog()
cases = [{"ward": "An Hải", "district": "Sơn Trà"}, {"building_name": "Aria Grand"}, {"building_name": "Areca Riverside Hotel"}]
targets = [map_geo.resolve_map_target(c, catalog=CAT) for c in cases]
assert all(targets), targets
PINS = place(targets)
# ca trùng: căn 3 cùng phường An Hải với căn 1 => cùng một điểm danh mục
PINS_DUP = place([targets[0], targets[1], targets[0]])
print(PINS, PINS_DUP)

SVG = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 640 480' preserveAspectRatio='none'>"
 "<rect width='640' height='480' fill='#e9e5da'/>"
 "<path d='M470 0 C520 120 500 260 560 340 C590 390 600 440 640 480 L640 0Z' fill='#bcd6e6'/>"
 "<path d='M0 300 C120 270 200 330 330 300 C400 285 440 300 480 330' stroke='#bcd6e6' stroke-width='22' fill='none'/>"
 "<rect x='60' y='60' width='120' height='70' rx='10' fill='#cfe0c3'/><rect x='260' y='370' width='140' height='70' rx='10' fill='#cfe0c3'/>"
 "<g stroke='#fbfaf6' stroke-width='9' fill='none'><path d='M0 120 L480 150'/><path d='M0 220 L500 210'/><path d='M0 400 L520 380'/>"
 "<path d='M120 0 L150 480'/><path d='M300 0 L320 480'/><path d='M430 0 L450 480'/></g>"
 "<g stroke='#d8d2c2' stroke-width='3' fill='none'><path d='M0 60 L460 80'/><path d='M0 170 L490 180'/><path d='M0 330 L500 340'/><path d='M210 0 L230 480'/><path d='M370 0 L385 480'/></g>"
 "<text x='320' y='250' font-family='sans-serif' font-size='22' font-weight='700' fill='#7a7568' fill-opacity='.45' text-anchor='middle' transform='rotate(-12 320 250)'>%s</text></svg>") % T['ph']
import urllib.parse
BG = "url('data:image/svg+xml;utf8,%s')" % urllib.parse.quote(SVG)

CSS = '''
.sm-bar{display:flex;align-items:center;justify-content:space-between;margin:12px 12px 0}
.sm-bar .cnt{font:var(--t-meta);color:var(--c-muted)}
.sm-bar .seg{display:flex;gap:6px}
.sm-bar .chip{display:inline-flex;align-items:center;gap:5px;min-height:32px;padding:0 12px}
.sm-bar .chip svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.sm-wrap{margin:10px 12px 0}
.sm-frame{position:relative;width:100%;aspect-ratio:4/3;border-radius:14px;overflow:hidden;border:1px solid var(--c-border);background-size:100% 100%;background-color:#e9e5da}
.sm-chip{position:absolute;left:8px;top:8px;background:var(--c-surface);color:var(--c-text);font:600 12px/16px var(--f-body);padding:3px 8px;border-radius:999px;border:1px solid var(--c-border)}
.sm-pin{position:absolute;transform:translate(-50%,-50%);width:28px;height:28px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 14px/1 var(--f-num);border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.35)}
.sm-pin.saved::after{content:"";position:absolute;right:-7px;top:-9px;width:16px;height:16px;border-radius:50%;background:#fff;border:1.5px solid var(--c-primary);
 background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='M6 3h12a1 1 0 0 1 1 1v17l-7-4.5L5 21V4a1 1 0 0 1 1-1z' fill='%23d97757'/></svg>");background-size:10px;background-repeat:no-repeat;background-position:center}
.sm-pin.off{background:#8a8a8a;color:#fff;opacity:.9}
.sm-note{font:var(--t-meta);color:var(--c-muted);margin:8px 12px 0!important}
.sm-cards{margin:8px 12px 0;display:flex;flex-direction:column;gap:6px}
.sm-card{display:flex;align-items:center;gap:10px;padding:8px;border:1px solid var(--c-border);border-radius:12px;background:var(--c-surface);color:inherit;text-decoration:none}
.sm-card .no{flex:0 0 26px;height:26px;border-radius:50%;background:var(--c-primary);color:var(--c-on-primary);display:grid;place-items:center;font:700 13px/1 var(--f-num)}
.sm-card.off .no{background:#8a8a8a}
.sm-card img{width:44px;height:44px;border-radius:9px;object-fit:cover;flex:0 0 44px}
.sm-card .t{flex:1;min-width:0;font:var(--t-card)}
.sm-card .t b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sm-card .t small{display:block;font:var(--t-meta);color:var(--c-muted)}
.sm-card.off{opacity:.62}
.sm-card.off .t b{text-decoration:line-through;font-weight:600}
.sm-card .chip{font-size:12px;white-space:nowrap}
.sm-miss{font:var(--t-meta);color:var(--c-muted);margin:8px 12px 0!important}
.sm-card .t .chip{display:inline-block;margin-top:3px}
.sm-hide{display:none!important}
'''
JS = r'''
(a)=>{const {T,PINS,BG,mode,saved,rentedIdx}=a;
 const $$=(s,r)=>[...(r||document).querySelectorAll(s)];const $1=(s,r)=>(r||document).querySelector(s);
 const rows=$$('#v-list .s2-lrow');
 rows.forEach((r,i)=>{ if(i===1) { if(rentedIdx.includes(1)) r.dataset.rented='1'; else delete r.dataset.rented; } });
 const info=rows.map((r,i)=>({img:$1('img',r).src,name:$1('.s2-lrow__n',r).textContent,price:$1('.price',r).textContent.replace('VND','').replace('/ month','').replace('/ tháng','').trim(),
   area:($$('.v3-sp',r).pop()||{}).textContent||'',rented:rentedIdx.includes(i),saved:saved.includes(i)}));
 const ic='<svg viewBox="0 0 24 24"><path d="%s"/></svg>';
 const seg=(k,l,p)=>'<button type="button" class="chip'+(mode===k?' chip--sel':'')+'">'+(p?'<svg viewBox="0 0 24 24"><path d="'+p+'"/></svg>':'')+l+'</button>';
 const bar=document.createElement('div');bar.className='sm-bar';
 bar.innerHTML='<span class="cnt">'+T.cnt+'</span><span class="seg">'+seg('list',T.list,'M4 6h16M4 12h16M4 18h16')+seg('grid',T.grid,'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z')+seg('map',T.map,'M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z')+'</span>';
 const rw=$1('#v-list .s2-rows');rw.before(bar);
 if(mode==='map'){
  rw.classList.add('sm-hide');const cmp=$1('#v-list .cmpbtn');if(cmp)cmp.classList.add('sm-hide');
  const wrap=document.createElement('div');wrap.className='sm-wrap';
  let h='<div class="sm-frame" style="background-image:'+BG+'"><b class="sm-chip">'+T.chip+'</b>';
  PINS.forEach((p,i)=>{if(a.miss&&i===2)return;const st=info[i].rented?'off':(info[i].saved?'saved':'');
    h+='<span class="sm-pin '+st+'" style="left:'+p.l+'%;top:'+p.t+'%">'+(i+1)+'</span>';});
  h+='</div>';wrap.innerHTML=h;bar.after(wrap);
  const note=document.createElement('p');note.className='sm-note';note.textContent=T.note;wrap.after(note);
  const cards=document.createElement('div');cards.className='sm-cards';
  cards.innerHTML=info.map((x,i)=>'<a class="sm-card'+(x.rented?' off':'')+'" href="#can-'+(i+1)+'"><span class="no">'+(i+1)+'</span><img src="'+x.img+'" alt=""><span class="t"><b>'+x.name+'</b><small>'+x.price+' · '+x.area+'</small>'+
    (x.rented?'<span class="chip chip--rented">'+T.rented+'</span>':(x.saved?'<span class="chip chip--open">✓ '+T.saved+'</span>':''))+'</span></a>').join('');
  note.after(cards);
  if(a.miss){const m=document.createElement('p');m.className='sm-miss';m.textContent=T.miss;cards.after(m);}
 }
}
'''
def run():
  with sync_playwright() as p:
    b = p.chromium.launch()
    def shot(name, **kw):
        pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg.goto('file:///' + M.replace('\\', '/'), wait_until='networkidle')
        pg.add_style_tag(content=CSS); pg.wait_for_timeout(300)
        pg.evaluate(JS, dict(T=T, PINS=kw.get('pins', PINS), BG=BG, mode=kw.get('mode', 'list'), saved=kw.get('saved', []), rentedIdx=kw.get('rented', []), miss=kw.get('miss', False)))
        pg.wait_for_timeout(300)
        out = HERE if LANG == 'vi' else os.path.join(HERE, 'en'); os.makedirs(out, exist_ok=True)
        pg.screenshot(path=os.path.join(out, name + '.png')); pg.close()
    if LANG == 'vi':
        shot('01-list-toggle', mode='list', rented=[1])
        shot('02-map-3', mode='map')
        shot('03-map-saved-rented', mode='map', saved=[0], rented=[1], miss=True)
        shot('05-map-2-same-point', mode='map', pins=PINS_DUP)
    else:
        shot('04-map-3-en', mode='map')
    b.close()
run()
