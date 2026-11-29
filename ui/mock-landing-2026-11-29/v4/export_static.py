"""Xuat ban tinh chay duoc tu file:// (khong may chu): v4/export/index.html + css/js/json/phong/anh, duong dan tuong doi.
demos.json duoc nhung thanh demos.js (file:// khong fetch duoc); code trang that khong doi."""
import json, os, pathlib, re, shutil, sys
R = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(R), str(R / 'webapp'), str(R / 'tests')]
os.environ['RENTER_BOT_USERNAME'] = 'truenest_sale_stagingbot'
os.environ['BOT_USERNAME'] = 'truenest_assistant_stagingbot'
import _layout  # noqa
from webapp import landing_public
E = pathlib.Path(__file__).resolve().parent / 'export'
if E.exists(): shutil.rmtree(E)
(E / 'fonts').mkdir(parents=True); (E / 'img').mkdir()
S = R / 'webapp/static'
html, _ = landing_public.page('vi', '')
html = re.sub(r'(href|src)="/static/(?:v3|landing)/([^"?]+)(\?[^"]*)?"', lambda m: f'{m.group(1)}="{m.group(2)}"', html)
html = html.replace('/static/landing/img/', 'img/').replace('href="/kho"', 'href="#cta"').replace('/static/landing/og.jpg', 'og.jpg')
html = html.replace('<script src="demo.js" defer>', '<script src="demos.js"></script><script src="demo.js" defer>')
assert '/static/' not in html, re.findall(r'/static/[^"]+', html)[:3]
(E / 'index.html').write_text(html, encoding='utf-8')
shutil.copy(S / 'landing/og.jpg', E / 'og.jpg'); shutil.copy(S / 'v3/tokens.css', E / 'tokens.css'); shutil.copy(S / 'landing/landing.js', E / 'landing.js')
css = (S / 'landing/landing.css').read_text(encoding='utf-8').replace('/static/v2/fonts/', 'fonts/')
(E / 'landing.css').write_text(css, encoding='utf-8')
for f in set(re.findall(r'fonts/([\w.-]+\.woff2)', css)): shutil.copy(S / 'v2/fonts' / f, E / 'fonts' / f)
for f in (S / 'landing/img').glob('*.jpg'): shutil.copy(f, E / 'img' / f.name)
js = (S / 'landing/demo.js').read_text(encoding='utf-8')
js = js.replace("var IMG = '/static/landing/img/';", "var IMG = 'img/';")
js, n = re.subn(r"fetch\('/static/landing/demos\.json'\)\.then\(function \(r\) \{ return r\.json\(\); \}\)\.then\(boot\);", "boot(window.TN_DEMOS);", js)
assert n == 1
(E / 'demo.js').write_text(js, encoding='utf-8')
d = (S / 'landing/demos.json').read_text(encoding='utf-8').replace('/static/landing/img/', 'img/')
(E / 'demos.js').write_text('window.TN_DEMOS=' + d + ';', encoding='utf-8')
print('MB', round(sum(f.stat().st_size for f in E.rglob('*') if f.is_file()) / 1e6, 2))
