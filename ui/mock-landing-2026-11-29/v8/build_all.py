"""Landing v8 GOP (chu du an 03/12: mot tep HTML de dang mot artifact): trang moi gioi (build_v8) + trang nguoi thue (build_kh)
trong cung mot tep, chuyen qua lai bang #moi-gioi / #nguoi-thue thay cho link sang tep kia. Ngon ngu va nen toi nam tren
<html> chung nen giu nguyen khi chuyen trang. Anh trung giua hai trang (TN_IMG) chi nhung mot lan.
Anh ban do tinh Google (URL ky co key=/signature=) tai luc dung va nhung data:image/png;base64, khong de lo khoa trong tep.
Chay (o thu muc v8): python build_all.py   (import build_kh = dung lai ca hai trang rieng, ket qua hai trang do khong doi)
Ra: TrueNest-landing-v8.html"""
import base64
import html
import json
import re
import urllib.request

import build_kh as K

B = K.B


def body_of(page):
    """Phan than trang (giua <body> va <script> dau tien) cua tep da dung."""
    m = re.search(r'<body>(.*?)<script>', page, re.S)
    assert m, 'khong tim thay than trang'
    return m.group(1)


def sub1(text, old, new, n=1):
    assert text.count(old) == n, (old, text.count(old))
    return text.replace(old, new)


mg = body_of(B.out_html)            # ban da qua buoc sua gia Coral Bay cua build_v8
kh = body_of(K.out_html)
kh = kh.replace('href="%s#mg-plans"' % K.MG_PAGE, 'href="#mg-plans"')
mg = sub1(mg, 'href="%s"' % B.KH_PAGE, 'href="#nguoi-thue"', mg.count('href="%s"' % B.KH_PAGE))
mg = sub1(mg, '<a class="brand" href="#top">', '<a class="brand" href="#moi-gioi">')
kh = sub1(kh, 'href="%s"' % K.MG_PAGE, 'href="#moi-gioi"', kh.count('href="%s"' % K.MG_PAGE))
kh = sub1(kh, '<a class="brand" href="#top">', '<a class="brand" href="#nguoi-thue">')
for old, new in (('id="top"', 'id="kh-top"'), ('id="path"', 'id="kh-path"'), ('href="#path"', 'href="#kh-path"'),
                 ('id="kh"', 'id="kh-ember"'), ('id="langBtn"', 'id="langBtn2"')):
    kh = sub1(kh, old, new, kh.count(old) if old == 'href="#path"' else 1)
kh = kh.replace('href="#top"', 'href="#kh-top"')
assert B.KH_PAGE not in mg and K.MG_PAGE not in kh
ids = re.findall(r'\bid="([^"]+)"', mg + kh)
assert len(ids) == len(set(ids)), sorted(i for i in ids if ids.count(i) > 1)

# anh man (TN_IMG): hop hai bo, ten trung thi phai cung anh
img = dict(B._img)
for k, v in K.IMG.items():
    assert img.get(k, v) == v, k
    img[k] = v

ROUTER_CSS = ('html:not([data-show=nguoi-thue]) [data-page=nguoi-thue],'
              'html[data-show=nguoi-thue] [data-page=moi-gioi]{display:none}')
ROUTER_JS = ("(function(){var d=document.documentElement;"
             "function show(){var h=location.hash.slice(1),p=(h==='nguoi-thue'||h.indexOf('kh-')===0)?'nguoi-thue'"
             ":((h==='moi-gioi'||!h||h.indexOf('mg-')===0)?'moi-gioi':null);if(!p)return;"
             "if(d.getAttribute('data-show')!==p){d.setAttribute('data-show',p);if(h==='nguoi-thue'||h==='moi-gioi')scrollTo(0,0);var t=h.indexOf('-')>0&&h!=='nguoi-thue'&&h!=='moi-gioi'&&document.getElementById(h);if(t)t.scrollIntoView();}}"
             "addEventListener('hashchange',show);show();"
             "document.getElementById('langBtn2').onclick=function(){d.setAttribute('data-lang',d.getAttribute('data-lang')==='en'?'vi':'en');};"
             "})();")
assert not re.search(r'#[0-9a-fA-F]{3,8}\b', ROUTER_CSS)

out_html = ('<!doctype html><html lang="vi" data-palette="cl"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            '<title>TrueNest · Daisy cho môi giới · Ember cho người thuê</title>' + B.BW.FAVICON_HEAD + '<script>' + B.HEAD_JS + '</script>'
            '<style>' + B.TOKENS + '\n' + B.FONTS + '\n' + B.DEMO_CSS + '\n' + B.css + '\n' + K.CSS_KH + '\n' + ROUTER_CSS
            + '</style></head><body>'
            + '<div data-page="moi-gioi">' + mg + '</div><div data-page="nguoi-thue">' + kh + '</div>'
            + '<script>window.TN_IMG=' + json.dumps(img) + B._rest + '</script>'
            + '<script>' + B.TN_JOURNEY_JS + '</script>'
            + '<script>window.TN_DEMOS=' + json.dumps(B.D, ensure_ascii=False) + ';</script>'   # B.D da gom kich ban kh (build_kh)
            + '<script>' + K.DEMO_JS + '</script>'
            + '<script>' + B.js + '</script><script>' + ROUTER_JS + '</script></body></html>')

# ban do tinh: tai anh that (sang + toi) mot lan, nhung base64; trong tep khong con URL ky nao
for key in ('url', 'url_dark'):
    esc_url = B.GMAP[key]
    with urllib.request.urlopen(html.unescape(esc_url), timeout=30) as r:
        data, ctype = r.read(), r.headers.get_content_type()
    assert ctype.startswith('image/') and len(data) > 1000, (key, ctype, len(data))
    uri = 'data:%s;base64,%s' % (ctype, base64.b64encode(data).decode())
    n = out_html.count(esc_url) + out_html.count(html.unescape(esc_url))
    assert n >= 1, key
    out_html = out_html.replace(esc_url, uri).replace(html.unescape(esc_url), uri)
    print('ban do', key, ctype, len(data), 'byte, thay', n, 'cho')
for bad in ('googleapis', 'signature=', 'key='):
    assert bad not in out_html, bad

out = B.V8 / 'TrueNest-landing-v8.html'
out.write_text(out_html, encoding='utf-8')
size = out.stat().st_size
assert size < 16e6, size
print(out, round(size / 1e6, 2), 'MB')
