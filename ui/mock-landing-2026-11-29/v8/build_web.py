"""Landing v8 ban WEB (Cloudflare Pages, chu du an 03/12): cung noi dung voi TrueNest-landing-v8.html (ban mot tep cho Artifact)
nhung anh va phong tach ra tep rieng de trang nhe.
- Moi anh nhung (data:image/jpeg|png) -> web/img/<bam>.webp; phong woff2 -> web/fonts/<bam>.woff2 (dung chung ba trang).
- Moi <img> (ca the HTML lan chuoi trong JS demo) gan loading="lazy" decoding="async": anh duoi khung dau chi tai khi cuon toi,
  va bien the dang an (sang/toi .li/.dk, trang kia trong #moi-gioi/#nguoi-thue) khong tai cho toi khi duoc hien.
  (Ban mot tep KHONG dung lazy vi trong iframe Artifact anh lazy cao 0 khong bao gio tai - xem build_v8.shot.)
- Ra thu muc san deploy: web/index.html (= trang gop), TrueNest-dieu-khoan.html, TrueNest-hoi-dap.html (link ve "/"), _redirects.
Chay (o thu muc v8): python build_web.py   (dung lai build_all truoc, nen TrueNest-landing-v8.html cung duoc dung lai)
"""
import base64
import hashlib
import io
import pathlib
import re
import shutil

from PIL import Image

import build_all as A
import brand_web as BW  # favicon, apple-touch, og (BRAND 06/12)

V8 = pathlib.Path(__file__).resolve().parent
OUT = V8 / 'web'
WEBP_Q = 82          # anh nguon la JPEG q80; WebP q82 method 6 giu nhin nhu cu (do PSNR trong bao cao)

DATA_RE = re.compile(r'data:(image/jpeg|image/png|font/woff2);base64,([A-Za-z0-9+/=]+)')
stats = {'img': 0, 'font': 0, 'src_bytes': 0, 'out_bytes': 0}
seen = {}


def extract(m):
    """data URI -> duong dan tep (tuong doi goc trang). Cung noi dung -> cung tep."""
    mime, b64 = m.group(1), m.group(2)
    key = hashlib.sha1(b64.encode()).hexdigest()[:12]
    if key in seen:
        return seen[key]
    raw = base64.b64decode(b64)
    if mime == 'font/woff2':
        rel = 'fonts/%s.woff2' % key
        data = raw
        stats['font'] += 1
    else:
        im = Image.open(io.BytesIO(raw))
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') and mime == 'image/png' else 'RGB')
        b = io.BytesIO()
        im.save(b, 'WEBP', quality=WEBP_Q, method=6)
        data = b.getvalue()
        rel = 'img/%s.webp' % key
        stats['img'] += 1
    stats['src_bytes'] += len(raw)
    stats['out_bytes'] += len(data)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    seen[key] = rel
    return rel


def lazy(text):
    """moi '<img' (HTML va chuoi JS) -> co loading="lazy" decoding="async", khong lap thuoc tinh."""
    def fix(m):
        tag = m.group(0)
        assert 'loading=' not in tag, tag[:120]
        return tag.replace(' decoding="async"', '', 1).replace('<img', '<img loading="lazy" decoding="async"', 1)
    return re.sub(r'<img\b[^>]{0,600}', fix, text)


def page(html_text):
    out = DATA_RE.sub(lambda m: extract(m), html_text)
    # svg nho viet tay (icon robot, mask CSS) duoc giu noi tuyen; anh/phong base64 phai da tach thanh tep
    assert not re.search(r'data:image/(?!svg\+xml,)', out) and 'data:font/' not in out
    return lazy(out)


OUT.mkdir(exist_ok=True)
for _p in OUT.iterdir():                 # don sach ben trong (khong xoa chinh thu muc: co the dang mo o noi khac)
    shutil.rmtree(_p) if _p.is_dir() else _p.unlink()

index = page(A.out_html)
assert index.count('</title>') == 1
index = index.replace('</title>', '</title>' + BW.WEB_HEAD, 1)
(OUT / 'index.html').write_text(index, encoding='utf-8')
for name in ('TrueNest-dieu-khoan.html', 'TrueNest-hoi-dap.html'):
    t = (V8 / name).read_text(encoding='utf-8')
    n = t.count('href="TrueNest-landing-v8.html')
    assert n >= 1, name
    t = t.replace('href="TrueNest-landing-v8.html', 'href="/')
    t = t.replace('</title>', '</title><link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="/apple-touch-icon.png">', 1)
    (OUT / name).write_text(page(t), encoding='utf-8')
BRAND_FILES = set(BW.copy_assets(OUT))
(OUT / '_redirects').write_text('/TrueNest-landing-v8.html / 301\n', encoding='utf-8')

# kiem: khong lo khoa, moi tep duoc tham chieu deu co, khong tep thua
allt = ''.join(p.read_text(encoding='utf-8') for p in OUT.glob('*.html'))
for bad in ('googleapis', 'signature=', 'key=', 'href="TrueNest-landing-v8', 'href="TrueNest-gioi-thieu', 'href="TrueNest-nguoi-thue'):
    assert bad not in allt, bad
refs = set(re.findall(r'(?:img|fonts)/[0-9a-f]{12}\.(?:webp|woff2)', allt))
files = {p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.parent != OUT}
assert all((OUT / f).is_file() for f in BRAND_FILES) and 'og-landing.jpg' in allt and 'favicon.ico' in allt
assert refs == files, (refs ^ files)
total = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
print('anh', stats['img'], 'phong', stats['font'], '| nguon', round(stats['src_bytes'] / 1e6, 2), 'MB -> tep',
      round(stats['out_bytes'] / 1e6, 2), 'MB | index.html', round((OUT / 'index.html').stat().st_size / 1e6, 3), 'MB',
      '| tong thu muc', round(total / 1e6, 2), 'MB')
