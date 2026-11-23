"""Do tuong phan WCAG 2.x tu tokens-palettes.css. Chay: python contrast.py [--all]
Chu thuong >= 4.5, chu lon va icon/do hoa >= 3. Thoat 1 neu co cap truot."""
import re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
css = re.sub(r'/\*.*?\*/', '', open(os.path.join(HERE, 'tokens-palettes.css'), encoding='utf-8').read(), flags=re.S)
PALS = {'bien': 'Bien My Khe', 'dat': 'Than chi cam dat', 'reu': 'Reu kem lanh', 'cham': 'Cham tim vang nghe', 'nung': 'Dat nung hong dao', 'cacao': 'Cacao vang mat', 'vang': 'Ruou vang xo thom', 'sx': 'Trang xanh duong', 'sl': 'Trang xanh la', 'sc': 'Trang cam gach', 'sd': 'Den vang', 'st': 'Tim dien', 'sh': 'Hong sen', 'sg': 'Ngoc bich', 'sn': 'Navy chanh', 'cl': 'Claude kem cam', 'clm': 'Claude kem muc', 'clo': 'Claude olive', 'clb': 'Claude xanh kho'}
blocks = {}  # (scope, theme) -> {var: value}
for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
    sels = [s.strip() for s in m.group(1).split(',')]
    decl = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', m.group(2)))
    for s in sels:
        dark = 'data-theme="dark"' in s
        pm = re.search(r'data-palette="(\w+)"', s)
        scope = pm.group(1) if pm else ('base' if s.startswith(':root') else None)
        if scope is None:
            continue
        blocks.setdefault((scope, 'dark' if dark else 'light'), {}).update(decl)
# khoi ':root' thu hai (do nhat dan xuat) khong chua mau hex nen khong anh huong


def parse(v):
    v = v.strip()
    if v.startswith('#'):
        h = v[1:]
        if len(h) == 3:
            h = ''.join(c * 2 for c in h)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    m = re.match(r'rgba?\(([^)]*)\)', v)
    if m:
        p = [float(x) for x in m.group(1).split(',')]
        return (p[0], p[1], p[2], p[3] if len(p) > 3 else 1.0)
    return None


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(c):
    return 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def mix(fg, bg, p):
    return tuple(fg[i] * p + bg[i] * (1 - p) for i in range(3))


def tokens(pal, theme):
    d = {}
    keys = [('base', 'light')] + ([('base', 'dark')] if theme == 'dark' else []) + [(pal, 'light')] + ([(pal, 'dark')] if theme == 'dark' else [])
    for key in keys:
        d.update(blocks.get(key, {}))
    return {k[2:]: parse(v) for k, v in d.items() if parse(v)}


STAT = ['open', 'soon', 'rented', 'urgent']
ACC = ['blue', 'orange', 'purple', 'red', 'green', 'teal']


def pairs(t):
    P = []  # (nhom, ten, fg, bg, nguong)
    g = lambda n: t[n]
    bg, sf, s2 = g('b-bg'), g('b-surface'), g('b-surface-2')
    for n, c in [('ink', 'b-ink'), ('ink-2', 'b-ink-2')]:
        for bn, b in [('nen', bg), ('the', sf), ('the-2', s2)]:
            P.append(('chu', f'{n} / {bn}', g(c), b, 4.5))
    P += [('chu', 'ink-3 / nen', g('b-ink-3'), bg, 4.5), ('chu', 'ink-3 / the', g('b-ink-3'), sf, 4.5)]
    P += [('chu', 'link / nen', g('b-link'), bg, 4.5), ('chu', 'link / the', g('b-link'), sf, 4.5)]
    P += [('nut', 'chu nut / nut chinh', g('b-on-primary'), g('b-primary'), 4.5),
          ('nut', 'chu / tin hieu (chip, badge, nut +)', g('b-on-signal'), g('b-signal'), 4.5),
          ('chip', 'chip chon: chu / nen', g('b-on-primary'), g('b-primary'), 4.5),
          ('chip', 'chip thuong: ink-2 / surface-2', g('b-ink-2'), s2, 4.5),
          ('chu', 'khoi Hom nay: chu / nen', g('b-hero-fg'), g('b-hero-bg'), 4.5),
          ('chu', 'khoi Hom nay: chu phu / nen', g('b-hero-mute'), g('b-hero-bg'), 4.5)]
    scr = g('b-scrim')
    P.append(('chu', 'chu tren anh (scrim tren nen trang, xau nhat)', g('b-on-scrim'), mix(scr, (255, 255, 255), scr[3]), 4.5))
    shd = g('b-shade')
    P.append(('chu', 'gia tren anh (shade tren nen trang, xau nhat)', g('b-on-scrim'), mix(shd, (255, 255, 255), shd[3]), 4.5))
    for s in STAT:
        c = g('b-' + s)
        P += [('trang thai', f'chu {s} / the', c, sf, 4.5), ('trang thai', f'chu {s} / nen', c, bg, 4.5),
              ('trang thai', f'chu {s} / nhan nhat', c, mix(c, sf, .14), 4.5),
              ('do hoa', f'cham/cot {s} / the', c, sf, 3.0)]
    for a in ACC:
        c = g('acc-' + a)
        soft = mix(c, sf, .16)
        P += [('nhan', f'chu {a} / o nhat (avatar, delta)', c, soft, 4.5), ('do hoa', f'icon/spark {a} / the', c, sf, 3.0),
              ('do hoa', f'icon {a} / o nhat', c, soft, 3.0)]
    P += [('do hoa', 'icon link / the', g('b-link'), sf, 3.0), ('do hoa', 'icon link / surface-2', g('b-link'), s2, 3.0),
          ('do hoa', 'icon ink / the', g('b-ink'), sf, 3.0)]
    # man khach thue: o 'tot nhat' cua bang so sanh, chip khong khop, nut Bo qua da bam
    P += [('khach', 'ink / o tot nhat (st-open-soft)', g('b-ink'), mix(g('b-open'), sf, .14), 4.5),
          ('khach', 'ink-2 / surface-2 (chip khong khop)', g('b-ink-2'), s2, 4.5),
          ('khach', 'rented / st-rented-soft (nut Bo qua da bam)', g('b-rented'), mix(g('b-rented'), sf, .14), 4.5)]
    return P


show_all = '--all' in sys.argv
fails = 0
summary = []
for pal in PALS:
    for theme in ('light', 'dark'):
        P = pairs(tokens(pal, theme))
        rs = [(ratio(f, b), grp, name, th) for grp, name, f, b, th in P]
        bad = [r for r in rs if r[0] < r[3]]
        fails += len(bad)
        mn = min(rs, key=lambda r: r[0] / r[3])
        summary.append((pal, theme, len(rs), len(bad), mn))
        if show_all or bad:
            print(f'--- {PALS[pal]} / {theme}')
            for r in (rs if show_all else bad):
                print(f"  {'OK   ' if r[0] >= r[3] else 'TRUOT'} {r[0]:5.2f} (>= {r[3]})  {r[1]}: {r[2]}")
print('\nTONG KET: bang x sang/toi | so cap | truot | cap sat nguong nhat (ti so / nguong)')
for pal, theme, n, b, mn in summary:
    print(f"  {PALS[pal]:18s} {theme:5s} | {n:3d} | {b:2d} | {mn[0]:.2f} / {mn[3]}  {mn[2]}")
print('TONG SO CAP TRUOT:', fails)
sys.exit(1 if fails else 0)
