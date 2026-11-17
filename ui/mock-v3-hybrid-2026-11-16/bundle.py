"""Gop index.html thanh MOT tep bundle.html tu chua (CSS, JS, phong, anh deu la data URI).
Chay: python bundle.py. Khong CDN, khong fetch, khong duong dan ../ trong ket qua."""
import base64, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MIME = {'.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml'}
REL = '../mock-renter-2026-11-08/_base/'


def b64(path):
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (MIME[os.path.splitext(path)[1]], base64.b64encode(f.read()).decode())


def rd(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def inline_css(href):
    path = os.path.normpath(os.path.join(HERE, href))
    base = os.path.dirname(path)
    css = re.sub(r'/\*.*?\*/', '', rd(path), flags=re.S)
    return re.sub(r'url\(([^)]+)\)', lambda m: 'url(%s)' % b64(os.path.join(base, m.group(1).strip('\'"'))) if not m.group(1).startswith(('data:', '#')) else m.group(0), css)


src = rd(os.path.join(HERE, 'index.html'))
styles = ''.join(inline_css(h) + '\n' for h in re.findall(r'<link rel="stylesheet" href="([^"]+)">', src))
body = re.search(r'<body>(.*)</body>', src, re.S).group(1)
body = body.replace('<script', '\x00<script')  # tach de xu ly tung the


def script(m):
    code = rd(os.path.join(HERE, m.group(1))).replace(REL, '')
    out = '<script>\n' + code.replace('</script', '<\\/script') + '\n</script>'
    if m.group(1).endswith('data.js'):  # bang anh data URI, key = duong dan goc trong data.js
        imgs = {}
        base = os.path.join(HERE, REL)
        for p in sorted(set(re.findall(r'img/[\w.-]+\.jpg', code))):
            imgs[p] = b64(os.path.join(base, p))
        out += '\n<script>window.IMG={' + ','.join('"%s":"%s"' % (k, v) for k, v in imgs.items()) + '};</script>'
    return out


body = re.sub(r'\x00<script src="([^"]+)"></script>', script, body)
out = ('<title>Mẫu giao diện v3 kết hợp</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n<style>\n' + styles + '</style>\n' + body.strip() + '\n')
# kiem tra
bad = [pat for pat in ('../', 'http://', 'https://', 'fetch(', '@import', '<link', '<html', '<head', '<body') if pat in out.replace('xmlns="http://www.w3.org/2000/svg"', '').replace('http://www.w3.org/2000/svg', '')]
if bad:
    print('CANH BAO con chua:', bad)
    for pat in bad:
        i = out.find(pat)
        print('  ', pat, '->', out[max(0, i - 60):i + 80].replace('\n', ' '))
    sys.exit(1)
with open(os.path.join(HERE, 'bundle.html'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(out)
print('bundle.html: %.2f MB' % (len(out.encode('utf-8')) / 1e6))
