"""Do tuong phan WCAG cua cac cap mau dung trong landing (bo cl, sang va toi). Chay: python contrast_landing.py. Nguong 4,5 (chu thuong). Thoat 1 neu co cap truot."""
import re, sys, pathlib
css = re.sub(r'/\*.*?\*/', '', (pathlib.Path(__file__).resolve().parents[2] / 'webapp/static/v3/tokens.css').read_text(encoding='utf-8'), flags=re.S)
def block(sel):
    m = re.search(re.escape(sel) + r'\s*\{([^{}]*)\}', css); return dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', m.group(1)))
def merged(dark):
    v = {}
    for sel in [':root{\n  --b-open', ]: pass
    # khoi dung chung (trang thai + nhan) roi bo cl
    v.update(dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', re.search(r':root\{\s*--b-open[^}]*\}', css).group(0))))
    if dark:
        v.update(dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', re.search(r':root\[data-scheme="dark"\]\{\s*--b-open[^}]*\}', css).group(0))))
        v.update(block(':root[data-scheme="dark"],\n:root[data-palette="cl"][data-scheme="dark"]'))
    else:
        v.update(block(':root,\n:root[data-palette="cl"]'))
    return v
def rgb(s):
    s = s.strip()
    if s.startswith('#'):
        h = s[1:]; h = ''.join(c*2 for c in h) if len(h) == 3 else h; return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    m = re.match(r'rgba?\(([^)]*)\)', s); return tuple(float(x) for x in m.group(1).split(',')[:3])
def lin(c): c /= 255; return c/12.92 if c <= .03928 else ((c+.055)/1.055)**2.4
def L(c): r, g, b = (lin(x) for x in c); return .2126*r + .7152*g + .0722*b
def cr(a, b): la, lb = L(a), L(b); hi, lo = max(la, lb), min(la, lb); return (hi+.05)/(lo+.05)
def mix(a, b, p): return tuple(a[i]*p + b[i]*(1-p) for i in range(3))
PAIRS = [('ink','bg'),('ink-2','bg'),('ink-3','bg'),('ink','surface'),('ink-2','surface'),('ink-3','surface'),('ink-2','surface-2'),('ink-3','surface-2'),('ink','surface-2'),
 ('on-primary','primary'),('link','bg'),('link','surface'),('link','surface-2'),('hero-fg','hero-bg'),('hero-mute','hero-bg'),('ink','bar'),('bg','ink')]
fail = 0
for dark in (False, True):
    v = merged(dark); name = 'toi' if dark else 'sang'
    for a, b in PAIRS:
        r = cr(rgb(v['--b-'+a]), rgb(v['--b-'+b])); ok = r >= 4.5; fail += (not ok)
        print(f'{name:5} {a:10} tren {b:10} {r:5.2f} {"" if ok else "TRUOT"}')
    sf = rgb(v['--b-surface'])
    for tag, tcol, key in (('pill-open','--b-open','--b-open'),('pill-soon','--b-soon','--b-soon'),('pill-blue','--acc-blue','--acc-blue')):
        bgc = mix(rgb(v[key]), sf, .14 if 'pill-o' in tag or 'soon' in tag else .16)
        r = cr(rgb(v[tcol]), bgc); ok = r >= 4.5; fail += (not ok)
        print(f'{name:5} {tag:10} chu tren nen mo {r:5.2f} {"" if ok else "TRUOT"}')
print('SO CAP TRUOT:', fail); sys.exit(1 if fail else 0)
