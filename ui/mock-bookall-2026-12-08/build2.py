import os
from playwright.sync_api import sync_playwright
tg='''<!doctype html><meta charset=utf-8><style>
body{margin:0;width:390px;height:844px;background:#8fb3c4 linear-gradient(160deg,#9cc0a8,#7fa6c0);font:15px/1.38 -apple-system,"Segoe UI",Roboto,sans-serif;color:#000}
.top{background:#517da2;color:#fff;padding:14px 16px;font-weight:600;display:flex;gap:10px;align-items:center}
.av{width:34px;height:34px;border-radius:50%;background:#c15f3c;display:flex;align-items:center;justify-content:center;font-weight:700}
.top small{display:block;font-weight:400;opacity:.8;font-size:12px}
.chat{padding:14px 10px}
.m{background:#fff;border-radius:14px 14px 14px 4px;padding:8px 11px;max-width:300px;box-shadow:0 1px 1px rgba(0,0,0,.12);white-space:pre-line}
.t{font-size:11px;color:#8a9aa6;text-align:right;margin-top:2px}
.kb{max-width:318px;margin-top:4px}.row{display:flex;gap:4px;margin-bottom:4px}
.row span{flex:1;text-align:center;background:rgba(40,70,90,.55);color:#fff;border-radius:8px;padding:8px 2px;font-size:14px}
.d{text-align:center;margin:6px 0 10px}.d span{background:rgba(0,0,0,.25);color:#fff;border-radius:12px;padding:2px 10px;font-size:12px}
.draft{position:absolute;bottom:8px;left:10px;right:10px;font-size:11px;color:#fff;background:rgba(0,0,0,.45);padding:5px 8px;border-radius:8px}
</style><div class=top><div class=av>D</div><div>Daisy<small>bot</small></div></div><div class=chat>
<div class=d><span>Today</span></div>
<div class=m><b>📅 Khách vừa đặt lịch xem 2 căn!</b>

👤 Emma Wilson
📱 +84 905 *** *** · Khách chọn Zalo, số hiện sau khi anh xác nhận
🏠 2 căn:
   1. Sea Breeze Tower · 16,5 triệu
   2. Apartment Son Tra · 15 triệu
📅 Muốn xem: Ngày mai 09/12 · Buổi sáng, từ 09:00<div class=t>09:12</div></div>
<div class=kb><div class=row><span>09:00</span><span>10:00</span><span>11:00</span></div><div class=row><span>👀 Xem chi tiết</span></div></div>
<div style="height:16px"></div>
<div class=m><b>➕ Khách xem thêm 1 căn, cùng buổi</b>

👤 Emma Wilson
🏠 Thêm: Ocean View Studio · 9 triệu
📅 Buổi đã hẹn: Ngày mai 09/12 · Buổi sáng
📌 Buổi này nay có 3 căn, vẫn một giờ hẹn.<div class=t>09:31</div></div>
<div class=kb><div class=row><span>👀 Xem chi tiết</span></div></div>
</div><div class=draft>MAU NHAP - cau chu cho Khanh duyet</div>'''
open('04-bot.html','w',encoding='utf-8').write(tg)
br='''<!doctype html><html data-palette="cl" data-scheme="light"><head><meta charset=utf-8><base href="https://staging.truenest.vn/">
<link rel=stylesheet href="/static/v3/tokens.css"><link rel=stylesheet href="/static/v3/v3.css"><link rel=stylesheet href="/static/v3/shell3.css">
<style>body{margin:0;width:390px;background:var(--bg)}.p{padding:12px 14px}.hd{font-weight:700;font-size:20px;margin:10px 0 2px}.sub{color:var(--hint,#777);font-size:13px;margin-bottom:10px}
.dh{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:#777;margin:14px 2px 6px}.card{background:var(--card,#fff);border-radius:16px;padding:12px 14px;margin-bottom:8px;border:1px solid rgba(0,0,0,.06)}
.r1{display:flex;justify-content:space-between;align-items:center}.r1 b{font-size:16px}.pill{background:#f3d9a8;color:#6b4a00;border-radius:10px;padding:2px 9px;font-size:12px;font-weight:600}
.ln{display:flex;gap:10px;align-items:center;padding:7px 0;border-top:1px solid rgba(0,0,0,.06)}.ln:first-of-type{margin-top:8px}.ln i{width:38px;height:38px;border-radius:9px;background:#d8c9b8;flex:none}
.ln .t{font-weight:600;font-size:14px}.ln .t small{display:block;font-weight:400;color:#777}.ln em{margin-left:auto;font-style:normal;font-size:12px;color:#777}
.meta{font-size:13px;color:#555;margin-top:6px}.new{color:#c15f3c;font-weight:700}
.draft{position:fixed;bottom:8px;left:10px;right:10px;font-size:11px;color:#fff;background:rgba(0,0,0,.55);padding:5px 8px;border-radius:8px}</style></head><body><div class=p>
<div class=hd>Lịch xem</div><div class=sub>Chờ xác nhận 1 · Sắp tới 1</div>
<div class=dh>Ngày mai · 09/12</div>
<div class=card><div class=r1><b>Emma Wilson</b><span class=pill>Chờ xác nhận</span></div><div class=meta>Buổi sáng, từ 09:00 · Khách chọn Zalo · <span class=new>3 căn</span></div>
<div class=ln><i></i><div class=t>Sea Breeze Tower<small>16,5 triệu · An Hải</small></div></div>
<div class=ln><i></i><div class=t>Apartment Son Tra<small>15 triệu · An Hải</small></div></div>
<div class=ln><i></i><div class=t>Ocean View Studio<small>9 triệu · Sơn Trà</small></div><em class=new>thêm 09:31</em></div></div>
<div class=dh>Thứ năm · 11/12</div>
<div class=card><div class=r1><b>Minh Anh</b><span class=pill style="background:#cfe8d3;color:#1f5a2a">Đã hẹn 15:00</span></div><div class=meta>1 căn</div>
<div class=ln><i></i><div class=t>Villa Ngu Hành Sơn<small>22 triệu</small></div></div></div>
</div><div class=draft>MAU NHAP - man Lich xem MG sau khi gop (xep theo dong khach + danh sach can, theo pages-viewings.js)</div></body></html>'''
open('05-broker.html','w',encoding='utf-8').write(br)
with sync_playwright() as p:
    b=p.chromium.launch()
    for f,o in (('04-bot.html','04-bot-message.png'),('05-broker.html','05-broker-viewings.png')):
        pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
        pg.goto(os.path.abspath(f).__class__ and 'file:///'+os.path.abspath(f).replace(chr(92),'/'),wait_until='networkidle'); pg.wait_for_timeout(400)
        pg.screenshot(path=o); pg.close()
    b.close()
