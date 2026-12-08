"""RENTMAP mau 08/12: 5 anh 390x844. Chay: python ui/mock-rentmap-2026-12-08/build.py (tu goc worktree).
Dung CSS that webapp/static/v3 (tokens + renter3 + v3...) qua http.server cuc bo do chinh script khoi dong va tat.
Anh ban do: 1 lan goi Static Maps (ky bang geo/map_google.area_map), luu map.png; khong luu khoa."""
import math, os, sys, base64, subprocess, time, urllib.request, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)
for line in open(r'D:/TrueNest/TrueNestAssistant/.env', encoding='utf-8'):
    if '=' in line and not line.lstrip().startswith('#'):
        k, v = line.strip().split('=', 1)
        if k in ('GOOGLE_MAPS_KEY', 'GOOGLE_MAPS_SIGNING_SECRET'): os.environ[k] = v.strip().strip('"\'')
from geo import map_google
# tam khu theo trung vi toa do duong da gan nhan (m2.py): Hai Chau, Thanh Khe, Son Tra, Ngu Hanh Son, Lien Chieu, Cam Le
C = {'Hải Châu': (16.0418, 108.2196), 'Thanh Khê': (16.0626, 108.1875), 'Sơn Trà': (16.0784, 108.2412),
     'Ngũ Hành Sơn': (16.0193, 108.2455), 'Liên Chiểu': (16.0747, 108.1598), 'Cẩm Lệ': (16.0103, 108.2140)}
names = list(C)
pts = [C[n] for n in names]
# DE XUAT: mot anh co dinh 640x640 (scale 2), tam co dinh o giua 6 khu, zoom 13 (so nguyen); o khu = (left%,top%) tinh san.
import hmac, hashlib, urllib.parse
clat = (max(p[0] for p in pts) + min(p[0] for p in pts)) / 2
clon = (max(p[1] for p in pts) + min(p[1] for p in pts)) / 2
zoom = 13
_, _, _, px = map_google._fit_zoom(pts)
q = urllib.parse.urlencode([('center', '%.5f,%.5f' % (clat, clon)), ('zoom', str(zoom)), ('size', '640x640'), ('scale', '2'), ('region', 'VN'), ('language', 'vi'),
    ('key', os.environ['GOOGLE_MAPS_KEY'])] + [('style', st) for st in map_google._ICON_STYLES])
sec = base64.urlsafe_b64decode(os.environ['GOOGLE_MAPS_SIGNING_SECRET'] + '=' * (-len(os.environ['GOOGLE_MAPS_SIGNING_SECRET']) % 4))
sig = base64.urlsafe_b64encode(hmac.new(sec, ('/maps/api/staticmap?' + q).encode(), hashlib.sha1).digest()).decode()
built = {'url': map_google._BASE_URL + '?' + q + '&signature=' + sig}
print('zoom', zoom, 'center', round(clat, 4), round(clon, 4))
MAP = os.path.join(HERE, 'map.png')
if not os.path.exists(MAP):
    with urllib.request.urlopen(built['url'], timeout=30) as r: open(MAP, 'wb').write(r.read())
b64 = 'data:image/png;base64,' + base64.b64encode(open(MAP, 'rb').read()).decode()
def pos(lat, lon):
    cx, cy = px(clat, clon, zoom); x, y = px(lat, lon, zoom)
    return round(50 + (x - cx) / 640 * 100, 1), round(50 + (y - cy) / 640 * 100, 1)
spots = {n: pos(*C[n]) for n in names}
spots = {n: (min(max(x, 17.0), 83.0), min(max(y, 12.0), 88.0)) for n, (x, y) in spots.items()}  # sua loi mau cu: o khong cham mep anh
spots['Hòa Vang'] = (17.0, 60.0)  # Hoa Vang nam ngoai khung zoom 13 (tam ~ 16.0,108.07): o dat sat mep trai, nhan co mui ten
MPP = 156543.03 * math.cos(math.radians(clat)) / 2 ** zoom  # m / diem anh (khung 640)
json.dump({'zoom': zoom, 'center': [clat, clon], 'spots': spots}, open(os.path.join(HERE, 'spots.json'), 'w', encoding='utf-8'), ensure_ascii=False)
PIN = pos(16.0630, 108.2480)  # diem gia lap o My Khe

CSS = '''
body{margin:0;background:var(--b-bg)}
.tg{height:56px;background:var(--b-bar);display:flex;align-items:center;justify-content:space-between;padding:0 14px;font:500 16px/20px var(--f-body);color:var(--b-ink);border-bottom:1px solid var(--b-line)}
.tg b{font-weight:600}.tg span{color:var(--b-link)}
.rm-sum{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 12px}
.rm-map{position:relative;border-radius:14px;overflow:hidden;border:1px solid var(--b-line);aspect-ratio:1/1;background:var(--b-photo-bg);margin:2px 0 10px}
.rm-map img{display:block;width:100%;height:100%;object-fit:cover}
.rm-t{position:absolute;transform:translate(-50%,-50%);min-width:44px;max-width:78px;min-height:44px;padding:0 7px;border-radius:22px;border:1.5px solid var(--b-line);background:var(--b-surface);color:var(--b-ink);font:600 11.5px/13px var(--f-body);display:flex;align-items:center;justify-content:center;text-align:center;box-shadow:0 1px 3px rgba(20,20,19,.25);opacity:.94}
.rm-t[aria-pressed=true]{background:var(--b-primary);border-color:var(--b-primary);color:var(--b-on-primary);opacity:1}
.rm-t[aria-pressed=true]::before{content:"\\2713";margin-right:4px;font-weight:700}
.rm-t.new{outline:3px solid var(--b-primary);outline-offset:2px}
.rm-pin{position:absolute;transform:translate(-50%,-100%);width:22px;height:22px;border-radius:50% 50% 50% 0;rotate:-45deg;background:var(--b-urgent);border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.5)}
.rm-pin::after{content:"";position:absolute;inset:5px;border-radius:50%;background:#fff}
.rm-hint{font:400 13px/18px var(--f-body);color:var(--b-ink-3);margin:0 0 10px}
.rm-loc{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:44px;border:1px solid var(--b-line);border-radius:14px;background:var(--b-surface);color:var(--b-ink);font:500 15px/20px var(--f-body);margin:0 0 10px}
.rm-ok{display:flex;gap:10px;align-items:flex-start;border-radius:12px;padding:10px 12px;margin:0 0 10px;background:var(--b-surface-2);font:400 14px/20px var(--f-body);color:var(--b-ink)}
.rm-ok a{margin-left:auto;color:var(--b-link);font-weight:500;white-space:nowrap}
.rm-note{position:fixed;left:10px;right:10px;bottom:10px;font:400 11px/15px var(--f-body);color:#fff;background:rgba(0,0,0,.62);padding:6px 9px;border-radius:8px}
.rm-bar{position:fixed;left:0;right:0;bottom:46px;padding:10px 16px;background:var(--b-bar);border-top:1px solid var(--b-line)}
.rm-bar div{min-height:48px;border-radius:14px;background:var(--b-primary);color:var(--b-on-primary);display:flex;align-items:center;justify-content:center;font:600 16px/20px var(--f-body)}
'''
def tiles(sel, new=None):
    return ''.join('<button type="button" class="rm-t%s" aria-pressed="%s" style="left:%s%%;top:%s%%">%s%s</button>' % (
        ' new' if n == new else '', 'true' if n in sel else 'false', spots[n][0], spots[n][1], '\u2039 ' if n == 'Hòa Vang' else '', n) for n in names + ['Hòa Vang'])
def form(sel, new=None, pin=False, loc_btn=True, msg='', note=''):
    chips = ''.join('<button type="button" aria-pressed="%s">%s</button>' % ('true' if n in sel else 'false', n) for n in names + ['Hòa Vang'])
    mapb = '<div class="rm-map"><img src="%s" alt="Bản đồ Đà Nẵng, các khu để chọn">%s%s</div>' % (
        b64, tiles(sel, new), '<span class="rm-pin" style="left:%s%%;top:%s%%"></span>' % PIN if pin else '')
    btn = '<button type="button" class="rm-loc">&#9678; Dùng vị trí hiện tại</button>' if loc_btn else ''
    return ('<!doctype html><html lang="vi" data-scheme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=390">'
        '<base href="http://127.0.0.1:8765/">'
        + ''.join('<link rel="stylesheet" href="/static/%s">' % f for f in ('v3/tokens.css', 'v2/renter.css', 'v2/app2.css', 'v3/v3.css', 'v3/renter3.css'))
        + '<style>%s</style></head><body>'
        '<div class="tg"><span>Đóng</span><b>Sửa yêu cầu</b><span>&#8942;</span></div>'
        '<main class="r3 tn-form" data-r3><div class="rm-sum"><span class="r3-chip r3-chip--sm">8 – 15 triệu</span><span class="r3-chip r3-chip--sm">2 phòng ngủ</span></div>'
        '<div class="tn-fg"><div class="tn-fr" data-row="areas"><div class="tn-fr__lb"><span>Khu vực</span><span class="r3-multi">chọn nhiều</span></div>'
        '<p class="rm-hint">Chạm khu trên bản đồ để chọn hoặc bỏ chọn.</p>%s%s%s'
        '<div class="seg" role="group">%s</div></div></div></main>'
        '<div class="rm-bar"><div>Lưu thay đổi</div></div><div class="rm-note">%s</div></body></html>') % (CSS, mapb, btn, msg, chips, note)

MODE_CSS = '''
.rm-seg{display:flex;gap:4px;padding:3px;border-radius:12px;background:var(--b-surface-2);margin:0 0 10px}
.rm-seg button{flex:1;min-height:40px;border:0;border-radius:10px;background:none;color:var(--b-ink-2);font:500 14px/18px var(--f-body)}
.rm-seg button[aria-pressed=true]{background:var(--b-surface);color:var(--b-ink);font-weight:600;box-shadow:0 1px 2px rgba(20,20,19,.18)}
.rm-svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.rm-srch{display:flex;align-items:center;gap:8px;min-height:44px;padding:0 14px;border:1px solid var(--b-line);border-radius:14px;background:var(--b-bg);color:var(--b-ink-3);font:400 15px/20px var(--f-body);margin:0 0 10px}
.rm-rad{display:flex;gap:8px;align-items:center;margin:0 0 10px;font:500 14px/20px var(--f-body);color:var(--b-ink-2)}
.rm-rad button{min-height:44px;min-width:60px;border:1px solid var(--b-line);border-radius:999px;background:var(--b-surface);color:var(--b-ink);font:500 14px/18px var(--f-body)}
.rm-rad button[aria-pressed=true]{background:var(--b-primary);border-color:var(--b-primary);color:var(--b-on-primary)}
.rm-rad button[disabled]{opacity:.45}
'''
def form2(pin=None, km=None, loc=True, search_val='', msg='', note=''):
    svg = ''
    if pin and km:
        px_, py_ = pin
        svg = '<svg class="rm-svg" viewBox="0 0 640 640"><circle cx="%s" cy="%s" r="%s" fill="rgba(181,80,45,.16)" stroke="#b5502d" stroke-width="4"/></svg>' % (px_ * 6.4, py_ * 6.4, km * 1000 / MPP)
    pinel = '<span class="rm-pin" style="left:%s%%;top:%s%%"></span>' % pin if pin else ''
    mapb = '<div class="rm-map"><img src="%s" alt="Bản đồ Đà Nẵng">%s%s</div>' % (b64, svg, pinel)
    rad = ''.join('<button type="button" aria-pressed="%s"%s>%s km</button>' % ('true' if km == k else 'false', '' if pin else ' disabled', k) for k in (1, 2, 3))
    hint = 'Chạm lên bản đồ để ghim một điểm.' if not pin else 'Chạm chỗ khác để dời điểm ghim.'
    return ('<!doctype html><html lang="vi" data-scheme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=390"><base href="http://127.0.0.1:8765/">'
        + ''.join('<link rel="stylesheet" href="/static/%s">' % f for f in ('v3/tokens.css', 'v2/renter.css', 'v2/app2.css', 'v3/v3.css', 'v3/renter3.css'))
        + '<style>%s%s</style></head><body><div class="tg"><span>Đóng</span><b>Sửa yêu cầu</b><span>&#8942;</span></div>'
        '<main class="r3 tn-form" data-r3><div class="rm-sum"><span class="r3-chip r3-chip--sm">8 – 15 triệu</span><span class="r3-chip r3-chip--sm">2 phòng ngủ</span></div>'
        '<div class="tn-fg"><div class="tn-fr"><div class="tn-fr__lb"><span>Khu vực</span></div>'
        '<div class="rm-seg" role="group"><button type="button" aria-pressed="false">Theo khu</button><button type="button" aria-pressed="true">Gần một điểm</button></div>'
        '<div class="rm-srch">&#128269; %s</div>%s<p class="rm-hint">%s</p>%s'
        '<div class="rm-rad"><span>Bán kính</span>%s</div>%s</div></div></main>'
        '<div class="rm-bar"><div>Lưu thay đổi</div></div><div class="rm-note">%s</div></body></html>') % (
        CSS, MODE_CSS, search_val or 'Tìm đường, toà nhà, trường…', mapb, hint,
        '<button type="button" class="rm-loc">&#9678; Dùng vị trí hiện tại</button>' if loc else '', rad, msg, note)
PINC = pos(16.0585, 108.2150)

BOT = '''<!doctype html><html><head><meta charset=utf-8><style>
body{margin:0;width:390px;height:844px;background:#c9d8c0;font:15px/20px -apple-system,Segoe UI,Roboto,sans-serif;color:#111;overflow:hidden;position:relative}
.top{background:#fff;padding:10px 14px;border-bottom:1px solid #ddd;font-weight:600}.top small{display:block;font-weight:400;color:#777;font-size:12px}
.c{padding:10px 8px}.b{max-width:300px;border-radius:14px;padding:8px 11px;margin:6px 0;white-space:pre-wrap;box-shadow:0 1px 1px rgba(0,0,0,.12)}
.l{background:#fff;border-bottom-left-radius:4px}.r{background:#e1ffc7;margin-left:auto;border-bottom-right-radius:4px}.t{font-size:11px;color:#8a8a8a;text-align:right}
.kb{display:flex;gap:4px;max-width:318px;margin-top:3px;flex-wrap:wrap}.kb span{flex:1 1 30%%;background:rgba(60,80,60,.45);color:#fff;border-radius:8px;text-align:center;padding:7px 4px;font-size:14px}
.rk{position:absolute;left:0;right:0;bottom:80px;background:#e8ecef;padding:6px;border-top:1px solid #ccc}.rk span{display:block;background:#fff;border-radius:8px;text-align:center;padding:10px;font-size:15px;box-shadow:0 1px 1px rgba(0,0,0,.2)}
.loc{width:230px;height:140px;border-radius:10px;background:url(%(map)s) 62%% 36%%/330%% no-repeat;position:relative;margin-bottom:4px}
.loc i{position:absolute;left:50%%;top:50%%;width:16px;height:16px;margin:-16px 0 0 -8px;border-radius:50%% 50%% 50%% 0;rotate:-45deg;background:#e53935;border:2px solid #fff}
.note{position:absolute;left:10px;right:10px;bottom:8px;font-size:11px;color:#fff;background:rgba(0,0,0,.6);padding:5px 8px;border-radius:8px}
.d{color:#777;text-align:center;font-size:12px;margin:8px 0}
</style></head><body><div class=top>TrueNest - tìm nhà thuê<small>bot khách</small></div><div class=c>%(body)s</div>%(rk)s<div class=note>%(note)s</div></body></html>'''
def bot(body, rk, note): return BOT % {'map': b64, 'body': body, 'rk': rk, 'note': note}
Q = '<div class="b l">Bạn muốn thuê ở khu nào?\n\nBạn cũng có thể gửi vị trí: bấm 📎 → Vị trí, hoặc nút 📍 bên dưới. Mình đổi ra khu giúp bạn.<div class=t>09:12</div></div><div class=kb><span>Hải Châu</span><span>Sơn Trà</span><span>Ngũ Hành Sơn</span><span>Thanh Khê</span><span>Cẩm Lệ</span><span>Khu nào cũng được</span></div>'
RK = '<div class=rk><span>📍 Gửi vị trí của mình</span></div>'
S02 = ('<div class="b l">Bạn muốn thuê ở khu nào?<div class=t>09:12</div></div><div class="b r"><div class=loc><i></i></div><div class=t>09:13 ✓✓</div></div>'
       '<div class="b l">Khu: Sơn Trà (gần điểm bạn ghim).\nMình thêm Sơn Trà vào khu vực tìm nhà. Mình chỉ dùng điểm này một lần để chọn khu, không lưu vị trí chính xác.<div class=t>09:13</div></div><div class=kb><span>Đúng rồi</span><span>Đổi khu</span></div>')
S08 = ('<div class="b l">Bạn muốn thuê ở khu nào?<div class=t>09:12</div></div><div class="b r"><div class=loc><i></i></div><div class=t>09:13 ✓✓</div></div>'
       '<div class="b l">Bạn tìm theo khu Hải Châu, hay gần điểm này trong 1, 2 hoặc 3 km?<div class=t>09:13</div></div><div class=kb><span>Theo khu Hải Châu</span><span>Gần đây 1 km</span><span>Gần đây 2 km</span><span>Gần đây 3 km</span></div>')
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '--bind', '127.0.0.1', '--directory', os.path.join(ROOT, 'webapp')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1.5)
    shots = [
        ('01-bot-goi-y-gui-vi-tri', bot(Q, RK, 'MAU - bot khach: buoc hoi khu co them dong goi y + nut ban phim xin vi tri (dong chu va nut la MOI, cho Khanh duyet)')),
        ('02-bot-nhan-vi-tri', bot(S02, '', 'MAU - khach gui vi tri (Telegram) -> bot doi ra khu, hoi xac nhan; chi nho khu, khong luu diem chinh xac')),
        ('03-app-o-khu-vuc', form({'Sơn Trà', 'Hải Châu'}, note='MAU - o Khu vuc: 1 anh Static Maps dung chung, 6 o khu chạm duoc (dang chon Son Tra + Hai Chau). Chip ben duoi giu nguyen')),
        ('04-app-dung-vi-tri-hien-tai', form({'Sơn Trà', 'Hải Châu'}, new='Sơn Trà', pin=True, msg='<div class="rm-ok"><span>Vị trí của bạn ở <b>Sơn Trà</b>. Đã thêm vào khu vực.</span><a>Hoàn tác</a></div>', note='MAU - sau khi bam Dung vi tri hien tai (Telegram >= 8.0): ghim do + khu gan nhat duoc chon, co Hoan tac')),
        ('05-app-may-cu-khong-co-nut', form({'Sơn Trà', 'Hải Châu'}, loc_btn=False, note='MAU - may Telegram < 8.0: khong co nut vi tri, van chạm khu tren ban do + chip')),
        ('06-app-chon-che-do', form2(note='MAU - o Khu vuc co 2 che do: Theo khu / Gan mot diem. Chua ghim: hoi, nut vi tri, o tim dia diem; ban kinh tat cho toi khi co diem')),
        ('07-app-ghim-ban-kinh-2km', form2(pin=PINC, km=2, msg='<div class="rm-ok"><span>Tìm căn trong <b>2 km</b> quanh điểm đã ghim.</span><a>Xoá điểm</a></div>', note='MAU - cham len anh tinh de ghim (doi % -> lat/lon theo tam + zoom 13 co dinh), vong 2 km ve bang SVG; luu lam tron ~1 km, chi de khop')),
        ('08-bot-hoi-khu-hay-gan-diem', bot(S08, '', 'MAU - khach gui vi tri -> bot hoi: theo khu hay gan diem 1/2/3 km (thay mau 02)')),
    ]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, html in shots:
            f = os.path.join(HERE, '_' + name + '.html'); open(f, 'w', encoding='utf-8').write(html)
            pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
            pg.goto(('file:///' + f.replace('\\', '/')) if name[:2] in ('01', '02', '08') else 'http://127.0.0.1:8765/', wait_until='load')
            if not name[:2] in ('01', '02', '08'): pg.set_content(html, wait_until='networkidle')
            pg.wait_for_timeout(500); pg.screenshot(path=os.path.join(HERE, name + '.png')); pg.close()
        b.close()
finally:
    srv.terminate()
for n in ('01', '02', '03', '04', '05'): pass
print('ok')
