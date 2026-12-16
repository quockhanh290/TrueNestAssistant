"""Gộp h-chot/index.html thành MỘT tệp tự chứa (CSS, phông, ảnh, icons.js nhúng base64) để mở thẳng trên điện thoại.
Chạy sau build_dg.py: python3 mot_tep.py -> h-mot-tep/index.html (không commit, ~2,7 MB)."""
import re, base64, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
MIME = {'.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.mp4': 'video/mp4'}
def b64(p): return 'data:%s;base64,%s' % (MIME[os.path.splitext(p)[1]], base64.b64encode(open(p, 'rb').read()).decode())
def css(p):
    s = open(p, encoding='utf-8').read(); d = os.path.dirname(p)
    return re.sub(r"url\(([^)'\"]+)\)", lambda m: 'url(%s)' % b64(os.path.join(d, m.group(1))), s)
SRC, DST = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ('h-chot', 'h-mot-tep')  # vd: python3 mot_tep.py goc-nhin goc-nhin-mot-tep
h = open(SRC + '/index.html', encoding='utf-8').read()
h = re.sub(r'<link rel="preload"[^>]*>\n?', '', h)  # phông đã nhúng sẵn trong CSS
h = re.sub(r'<link[^>]*rel="stylesheet"[^>]*href="\.\./shared/([^"]+)"[^>]*>', lambda m: '<style>' + css('shared/' + m.group(1)) + '</style>', h)
h = re.sub(r'<link[^>]*href="\.\./shared/([^"]+)"[^>]*rel="stylesheet"[^>]*>', lambda m: '<style>' + css('shared/' + m.group(1)) + '</style>', h)
h = re.sub(r'<script src="\.\./shared/([^"]+)"></script>', lambda m: '<script>' + open('shared/' + m.group(1), encoding='utf-8').read() + '</script>', h)
# ảnh/poster dùng nhiều lần (ảnh đại diện bot, poster video, ảnh màn app lặp ở nhiều chuỗi): nhúng MỘT lần vào window.TNI,
# thẻ giữ khoá data-k / data-pk và nhận src ngay trước khi các script của trang chạy (tệp nhẹ hơn, không lặp base64)
cnt = {}
for m in re.finditer(r'(?:src|poster|data-en-src)="\.\./shared/([^"]+\.(?:webp|svg|png))"', h): cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
rep = {k for k, n in cnt.items() if n > 1}
keys = {k: 'i%d' % j for j, k in enumerate(sorted(rep))}
PIX = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'
h = re.sub(r'(?<![-\w])src="\.\./shared/([^"]+)"', lambda m: ('src="%s" data-k="%s"' % (PIX, keys[m.group(1)])) if m.group(1) in keys else m.group(0), h)
h = re.sub(r'data-en-src="\.\./shared/([^"]+)"', lambda m: ('data-en-k="%s"' % keys[m.group(1)]) if m.group(1) in keys else m.group(0), h)
h = re.sub(r'poster="\.\./shared/([^"]+)"', lambda m: ('data-pk="%s"' % keys[m.group(1)]) if m.group(1) in keys else m.group(0), h)
if keys:
    h = h.replace('</head>', '<script>window.TNI={%s}</script></head>' % ",".join('"%s":"%s"' % (v, b64('shared/' + k)) for k, v in keys.items()), 1)
    b = h.index('<body'); sc = h.index('<script', b)
    # gắn src 2 lần: trước script đầu tiên của trang (thẻ phía trên) và trước </body> (thẻ nằm sau script đó, vd Khối 4; lỗi 14/12)
    fix = ("<script>[].forEach.call(document.querySelectorAll('[data-k]'),function(e){if(e.src!==TNI[e.dataset.k])e.src=TNI[e.dataset.k]});"
           "[].forEach.call(document.querySelectorAll('[data-pk]'),function(e){e.poster=TNI[e.dataset.pk]})</script>")
    h = h[:sc] + fix + h[sc:]
    e = h.rindex('</body>'); h = h[:e] + fix + h[e:]
h = re.sub(r'"\.\./shared/([^"]+\.(?:webp|svg|png))"', lambda m: '"' + b64('shared/' + m.group(1)) + '"', h)
# video: nhúng MỘT lần vào window.TNV (cùng một video lặp ở nhiều màn chat), data-src giữ khoá
vids = sorted(set(re.findall(r'data-src="(\.\./shared/[^"]+\.mp4)"', h)))
if vids:
    h = h.replace('</head>', '<script>window.TNV={%s}</script></head>' % ",".join('"%s":"%s"' % (v, b64(v[3:])) for v in vids), 1)
    h = re.sub(r'data-src="\.\./shared/', 'data-src="#', h)
    h = h.replace('<script>window.TNV={', '<script>window.TNV={', 1)
    for v in vids: h = h.replace('"%s":' % v, '"#%s":' % v[10:])
assert '../shared' not in h, re.findall(r'.{40}\.\./shared.{40}', h)[:3]
os.makedirs(DST, exist_ok=True)
open(DST + '/index.html', 'w', encoding='utf-8').write(h)
print(DST + '/index.html', len(h) // 1024, 'KB')
