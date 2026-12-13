"""Gộp h-chot/index.html thành MỘT tệp tự chứa (CSS, phông, ảnh, icons.js nhúng base64) để mở thẳng trên điện thoại.
Chạy sau build_dg.py: python3 mot_tep.py -> h-mot-tep/index.html (không commit, ~2,7 MB)."""
import re, base64, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
MIME = {'.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png'}
def b64(p): return 'data:%s;base64,%s' % (MIME[os.path.splitext(p)[1]], base64.b64encode(open(p, 'rb').read()).decode())
def css(p):
    s = open(p, encoding='utf-8').read(); d = os.path.dirname(p)
    return re.sub(r"url\(([^)'\"]+)\)", lambda m: 'url(%s)' % b64(os.path.join(d, m.group(1))), s)
h = open('h-chot/index.html', encoding='utf-8').read()
h = re.sub(r'<link[^>]*rel="stylesheet"[^>]*href="\.\./shared/([^"]+)"[^>]*>', lambda m: '<style>' + css('shared/' + m.group(1)) + '</style>', h)
h = re.sub(r'<link[^>]*href="\.\./shared/([^"]+)"[^>]*rel="stylesheet"[^>]*>', lambda m: '<style>' + css('shared/' + m.group(1)) + '</style>', h)
h = re.sub(r'<script src="\.\./shared/([^"]+)"></script>', lambda m: '<script>' + open('shared/' + m.group(1), encoding='utf-8').read() + '</script>', h)
h = re.sub(r'"\.\./shared/([^"]+\.(?:webp|svg|png))"', lambda m: '"' + b64('shared/' + m.group(1)) + '"', h)
assert '../shared' not in h
os.makedirs('h-mot-tep', exist_ok=True)
open('h-mot-tep/index.html', 'w', encoding='utf-8').write(h)
print('h-mot-tep/index.html', len(h) // 1024, 'KB')
