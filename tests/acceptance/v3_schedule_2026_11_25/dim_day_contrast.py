"""Contrast of the day-sheet days in v3 (not a test; run: python tests/acceptance/v3_schedule_2026_11_25/dim_day_contrast.py).

Reads webapp/static/v3/tokens.css + schedule3.css and uses the WCAG formula of ui/mock-v3-hybrid-2026-11-16/contrast.py.
Dim day = --b-ink at the opacity of `.dpk--v3 .dpk__grid button:disabled` over the sheet (--b-surface).
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
TOK = re.sub(r"/\*.*?\*/", "", (ROOT / "webapp/static/v3/tokens.css").read_text(encoding="utf-8"), flags=re.S)
CSS = (ROOT / "webapp/static/v3/schedule3.css").read_text(encoding="utf-8")


def block(selector):
    out = {}
    for m in re.finditer(r"([^{}]+)\{([^}]*)\}", TOK):
        if selector in (s.strip() for s in m.group(1).split(",")):
            out.update(dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+)", m.group(2))))
    return out


def tokens(pal, dark):
    t = dict(block(":root"))
    if dark:
        t.update(block(':root[data-scheme="dark"]'))
    if pal:
        t.update(block(f':root[data-palette="{pal}"]'))
        if dark:
            t.update(block(f':root[data-palette="{pal}"][data-scheme="dark"]'))
    return t


def rgb(v, t, depth=0):
    v = v.strip()
    m = re.fullmatch(r"var\((--[\w-]+)\)", v)
    if m and depth < 8:
        return rgb(t[m.group(1)], t, depth + 1)
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(([^)]*)\)", v)
    if m:
        return tuple(int(float(x)) for x in re.split(r"[ ,/]+", m.group(1).strip())[:3])
    raise ValueError(v)


def lum(c):
    def ch(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(fg, bg, p):
    return tuple(round(f * p + b * (1 - p)) for f, b in zip(fg, bg))


def main():
    rules = " ".join(r.group(1) for r in re.finditer(r"\.dpk--v3 \.dpk__grid button:disabled\{([^}]*)\}", CSS))
    m = re.findall(r"opacity:([\d.]+)", rules)
    op = float(m[-1]) if m else (1.0 if rules else 0.32)   # 0.32 = shared/day-picker.css default
    c = re.findall(r"(?<![-\w])color:var\((--[\w-]+)\)", rules)
    fg = c[-1] if c else "--b-ink"
    worst = 99
    print(f"ngay mo: mau {fg}, opacity {op}")
    for pal in ("", "cl", "clm", "clo", "clb"):
        for dark in (False, True):
            t = tokens(pal, dark)
            sf, ink = rgb(t["--b-surface"], t), rgb(t[fg], t)
            r = ratio(mix(ink, sf, op), sf)
            worst = min(worst, r)
            print(f"  {pal or 'goc':4s} {'toi ' if dark else 'sang'} ngay mo / nen sheet = {r:.2f}")
    print(f"thap nhat = {worst:.2f} (nguong 4.5)")
    return 0 if worst >= 4.5 else 1


if __name__ == "__main__":
    sys.exit(main())
