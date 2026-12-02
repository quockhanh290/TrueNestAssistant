"""Gop v4/export thanh MOT tep html (phong, anh, css, js, demo nhung san) de mo thang tren dien thoai. Chay: python export_single.py"""
import base64, pathlib, re
E = pathlib.Path(__file__).resolve().parent / 'export'
def b64(p, mime): return f'data:{mime};base64,' + base64.b64encode((E / p).read_bytes()).decode()
def css(name):
    s = (E / name).read_text(encoding='utf-8')
    return re.sub(r'url\(([^)]+)\)', lambda m: f"url({b64(m.group(1).strip(chr(39)+chr(34)), 'font/woff2')})" if m.group(1).strip('\'"').endswith('.woff2') else m.group(0), s)
import io, json as _j
from PIL import Image
_used = set(re.findall(r'"(?:img|bar)":"([a-z0-9-]+)"', (E / 'demos.js').read_text(encoding='utf-8')))
def small(p):  # nhe: 480px rong, q72 (man mini app ~308px css)
    im = Image.open(E / 'img' / p).convert('RGB'); im.thumbnail((480, 4000)); b = io.BytesIO(); im.save(b, 'JPEG', quality=72, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
imgs = {}
for p in (E / 'img').glob('*.jpg'):
    n = p.stem[:-4] if p.stem.endswith('-toi') else p.stem
    if n in _used: imgs[p.name] = small(p.name)
imgs['photo.jpg'] = small('photo.jpg')
imgs['scr-ph1.jpg'] = small('scr-ph1.jpg')
imgs['scr-ph2.jpg'] = small('scr-ph2.jpg')
html = (E / 'index.html').read_text(encoding='utf-8')
html = html.replace('<link rel="stylesheet" href="tokens.css">', '<style>' + css('tokens.css') + '</style>').replace('<link rel="stylesheet" href="landing.css">', '<style>' + css('landing.css') + '</style>')
demo = (E / 'demo.js').read_text(encoding='utf-8').replace("var IMG = 'img/';", 'var IMG = null;')
demo = 'document.addEventListener("DOMContentLoaded",function(){' + demo + '});'  # tep nhung khong co defer
demo = demo.replace("IMG + s.img + '.jpg\"", "window.TN_IMG[s.img + '.jpg'] + '\"").replace("IMG + s.img + '-toi.jpg\"", "window.TN_IMG[s.img + '-toi.jpg'] + '\"")
demos = (E / 'demos.js').read_text(encoding='utf-8')
imgs['fwd-coral.jpg'] = small('fwd-coral.jpg')
for _n in ('photo.jpg', 'fwd-coral.jpg'):   # anh trong tin chuyen tiep (b1, m1)
    demos = demos.replace('img/' + _n, imgs[_n])
import json
tn = 'window.TN_IMG=' + json.dumps(imgs) + ';'
for tag, body in (('<script src="landing.js">', (E / 'landing.js').read_text(encoding='utf-8')), ('<script src="demos.js">', tn + demos), ('<script src="demo.js" defer>', demo)):
    assert tag in html, tag
    html = re.sub(re.escape(tag) + r'\s*</script>', lambda m, b=body: '<script>' + b.replace('</script>', '<\/script>') + '</script>', html, count=1)
html = re.sub(r'<noscript>.*?</noscript>', '', html, flags=re.S)  # ban nhe: bo phan du phong khong-JS (ban that van co)
assert 'src="img/' not in html
html = re.sub(r'(<meta property="og:image" content=")[^"]*', r'\1', html)
assert 'href="tokens.css"' not in html
out = pathlib.Path(__file__).resolve().parent / 'TrueNest-gioi-thieu.html'
out.write_text(html, encoding='utf-8'); print(out, round(out.stat().st_size / 1e6, 2), 'MB')
