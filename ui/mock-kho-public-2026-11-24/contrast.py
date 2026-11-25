"""Do tuong phan WCAG 2.x cho CAC CAP MAU mau kho cong khai dung (doc tokens.css cua mau). Chay: python contrast.py
Chu >= 4.5, do hoa >= 3. Nen trong (rgba) duoc tron tren nen xau nhat (anh trang tinh). Thoat 1 neu co cap truot."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
css = re.sub(r'/\*.*?\*/', '', open(os.path.join(HERE, 'tokens.css'), encoding='utf-8').read(), flags=re.S)
blocks = re.findall(r'([^{}]+)\{([^{}]*)\}', css)
light = dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', blocks[0][1]))
dark = dict(light, **dict(re.findall(r'(--[\w-]+)\s*:\s*([^;]+);', blocks[1][1])))
WHITE = (255, 255, 255, 1.0)


def parse(v):
    v = v.strip()
    if v.startswith('#'):
        h = v[1:]
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    p = [float(x) for x in re.match(r'rgba?\(([^)]*)\)', v).group(1).split(',')]
    return (p[0], p[1], p[2], p[3] if len(p) > 3 else 1.0)


def over(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def lum(c):
    f = lambda x: (x / 255) / 12.92 if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# (cho dung, chu/do hoa, nen, nguong)
PAIRS = [
    ("chu chinh tren nen trang", "--b-ink", "--b-bg", 4.5),
    ("chu chinh tren the", "--b-ink", "--b-surface", 4.5),
    ("chu chip tien ich", "--b-ink", "--b-surface-2", 4.5),
    ("chu phu (dia chi, nhan o) tren nen", "--b-ink-2", "--b-bg", 4.5),
    ("chu phu tren the", "--b-ink-2", "--b-surface", 4.5),
    ("chu mo (dem, nguon) tren nen", "--b-ink-3", "--b-bg", 4.5),
    ("chu mo tren the", "--b-ink-3", "--b-surface", 4.5),
    ("lien ket (Xem them) tren nen", "--b-link", "--b-bg", 4.5),
    ("nut chinh Hoi xem can", "--b-on-primary", "--b-primary", 4.5),
    ("huy hieu Gia tot nhat tren anh", "--b-on-signal", "--b-signal", 4.5),
    ("chu Trong tu / Gia tot nhat tren the", "--b-open", "--b-surface", 4.5),
    ("chu Gia tot nhat tren nen", "--b-open", "--b-bg", 4.5),
    ("chip dang chon (nen muc, chu nen)", "--b-bg", "--b-ink", 4.5),
    ("gia tren anh (nen mo tron anh trang)", "--b-on-scrim", "SHADE_ON_WHITE", 4.5),
    ("chu +3 anh tren lop phu anh (tron anh trang)", "--b-on-scrim", "SCRIM_ON_WHITE", 4.5),
    ("nhan loai nha tren nen xam", "--b-ink", "--b-surface-2", 4.5),
    ("nut Luu/So sanh/Chia se", "--b-ink-2", "--b-bg", 4.5),
    ("cham vi tri gia tren thanh (do hoa)", "--b-primary", "--b-surface-2", 3.0),
    ("vach gia giua tren thanh (do hoa)", "--b-ink-2", "--b-surface-2", 3.0),
    ("vien o chon quan (do hoa)", "--b-ink-3", "--b-surface", 3.0),
]
fail = 0
lines = []
for scheme, tok in (("sang", light), ("toi", dark)):
    for name, fg, bg, need in PAIRS:
        f = parse(tok[fg])
        b = (over(parse(tok['--b-shade']), WHITE) if bg == "SHADE_ON_WHITE" else
             over(parse(tok['--b-scrim']), WHITE) if bg == "SCRIM_ON_WHITE" else parse(tok[bg]))
        r = ratio(f, b)
        bad = r < need
        fail += bad
        lines.append(f"{scheme:4} {r:5.2f} {'TRUOT' if bad else 'dat  '} (>= {need}) {name}: {fg} / {bg}")
    lines.append("")
print("\n".join(lines))
lo = {s: min(float(l.split()[1]) for l in lines if l.startswith(s)) for s in ("sang", "toi ")}
print(f"{len(PAIRS)} cap moi che do; thap nhat: sang {lo['sang']:.2f}, toi {lo['toi ']:.2f}; truot: {fail}")
sys.exit(1 if fail else 0)
