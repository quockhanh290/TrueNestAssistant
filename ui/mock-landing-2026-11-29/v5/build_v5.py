"""Landing v5 (may bay giay) = ban mot tep cua v4 + mot khoi 'Mot vong tron' o dau phan Moi gioi. Ban v4 giu nguyen.
Vao: ../v4/TrueNest-gioi-thieu.html (chay ../v4/build.py truoc), src/scr/*.css|*.js (man dung tay v5), journey.css|js,
src/journey.json (gen_v5.py). Ra: TrueNest-gioi-thieu-v5.html. Chay: python gen_v5.py && python build_v5.py"""
import json, pathlib, re, sys
V5 = pathlib.Path(__file__).resolve().parent


def px_to_u(css):   # cung quy uoc gen_screens.py (khong import: file do ghi tep khi nap)
    return re.sub(r'(-?\d+(?:\.\d+)?)px', lambda m: 'calc(var(--u)*%s)' % m.group(1) if float(m.group(1)) != 0 else '0', css)

src = (V5.parent / 'v4' / 'TrueNest-gioi-thieu.html').read_text(encoding='utf-8')
S = V5 / 'src' / 'scr'
css = '\n'.join(px_to_u(p.read_text(encoding='utf-8')) for p in sorted(S.glob('*.css'))) + '\n' + (V5 / 'journey.css').read_text(encoding='utf-8')
js_scr = '\n'.join(p.read_text(encoding='utf-8') for p in sorted(S.glob('*.js')))
J = (V5 / 'src' / 'journey.json').read_text(encoding='utf-8')
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', css + js_scr), 'ma hex ngoai tokens.css'

h = src
# 1) man dung tay v5 vao trong khoi SCR cua demo.js (dung chung I(), P, PHX, isrc...) + mo lop Demo cho journey.js
assert h.count('  /* SCR-END */') == 1 and h.count('window.TNDemo = {};') == 1
h = h.replace('  /* SCR-END */', js_scr + '\n  /* SCR-END */')
h = h.replace('window.TNDemo = {};', 'window.TNDemo = { Demo: Demo };')
# 2) css
h = h.replace('</head>', '<style>' + css + '</style></head>', 1)
# 3) khoi moi truoc m1
SEC = ('<section class="blk" id="jr"><div class="wrap"><div class="txt"><span class="who">Daisy · Môi giới → Khách</span>'
       '<h2>Một vòng trọn: gửi 3 căn, khách đặt lịch, chốt deal.</h2>'
       '<p>Chọn 3 căn hợp nhất, gửi qua Telegram. Khách so sánh, đặt lịch xem trên trang chia sẻ. Daisy báo bạn, nhắc trước giờ xem, '
       'hỏi kết quả sau buổi xem, và khi khách ký hợp đồng thì ghi hoa hồng ngay trong chat.</p></div>'
       '<div class="jr" data-journey></div></div></section>')
k = h.index('<section class="blk" id="m1">')
h = h[:k] + SEC + h[k:]
# 4) du lieu + journey.js (sau demo.js: Demo da san sang khi DOMContentLoaded)
jsj = (V5 / 'journey.js').read_text(encoding='utf-8')
h = h.replace('</body>', '<script>window.TN_JOURNEY=' + J + ';document.addEventListener("DOMContentLoaded",function(){setTimeout(function(){' + jsj + '},0)});</script></body>', 1)
out = V5 / 'TrueNest-gioi-thieu-v5.html'
out.write_text(h, encoding='utf-8')
print(out, round(out.stat().st_size / 1e6, 2), 'MB')
