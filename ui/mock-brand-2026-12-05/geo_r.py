"""BRAND vong 12: ba phuong an logo R (mai + to cung mot he hinh hoc), dung chung cho ve SVG va do khe.

Chay: python ui/mock-brand-2026-12-05/geo_r.py  -> in khe (px o 16 va 32 px), ti le mai, tuong phan.
Mot net = ('line', [diem...]) hoac ('quad', p0, p1, p2). Khung 64 don vi; o 16 px 1 px = 4 don vi.
Khe = khoang cach nho nhat giua hai duong tam net tru be day net (moi net cung be day w).
"""
import math


def _quad_pts(p0, p1, p2, n=160):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def _line_pts(pts, n=80):
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1)]
    return out


def samples(st):
    return _line_pts(st[1]) if st[0] == "line" else _quad_pts(*st[1:])


def svg_d(st):
    if st[0] == "line":
        return "M" + " L".join("%.2f %.2f" % p for p in st[1])
    p0, p1, p2 = st[1:]
    return "M%.2f %.2f Q%.2f %.2f %.2f %.2f" % (p0 + p1 + p2)


def _shift(st, dx, dy):
    mv = lambda p: (p[0] + dx, p[1] + dy)
    return ("line", [mv(p) for p in st[1]]) if st[0] == "line" else ("quad",) + tuple(mv(p) for p in st[1:])


def center(strokes, w):
    pts = [p for st in strokes for p in samples(st)]
    x0, x1 = min(p[0] for p in pts) - w / 2, max(p[0] for p in pts) + w / 2
    y0, y1 = min(p[1] for p in pts) - w / 2, max(p[1] for p in pts) + w / 2
    return [_shift(st, 32 - (x0 + x1) / 2, 32 - (y0 + y1) / 2) for st in strokes], (x1 - x0, y1 - y0)


def gap(a, b, w):
    pa, pb = samples(a), samples(b)
    return min(math.hypot(x1 - x2, y1 - y2) for x1, y1 in pa[::2] for x2, y2 in pb[::2]) - w


# ---------------------------------------------------------------- ba he hinh hoc
def ra(n=3, w=5.5, p=10.5, R=26, c=7, lift=0):
    """Ra · khoi tron: mai va dau cac net to cham cung mot vong tron ban kinh R (tam 32,32); mai -> net to dau = p nhu giua cac net to."""
    Rc = R - w / 2
    half = lambda y: math.sqrt(max(Rc * Rc - (y - 32) ** 2, 0))
    yb = 32 + Rc - c / 2 - n * p - lift  # day net cuoi cham vong tron (lift: nang len de net cuoi khong ngan qua)
    roof = ("line", [(32 - half(yb), yb), (32, 32 - Rc), (32 + half(yb), yb)])
    arcs = []
    for i in range(n):
        y = yb + p * (i + 1)
        h = half(y)
        arcs.append(("quad", (32 - h, y), (32, y + c), (32 + h, y)))
    return roof, arcs


def rb(n=3, w=5.5, p=10, H=22, s=0.72, q=5.5):
    """Rb · cung goc: net to cong, tiep tuyen o dau net doc dung bang mai (doi xung); mai rong bang net to dau, cach net to dau = p."""
    ya = 0.0
    yb = ya + s * H
    roof = ("line", [(32 - H, yb), (32, ya), (32 + H, yb)])
    arcs = []
    for i in range(n):
        y, h = yb + p * (i + 1), H - q * i
        arcs.append(("quad", (32 - h, y), (32, y + s * h), (32 + h, y)))
    return roof, arcs


def rc(n=3, w=5.5, p=10.5, H0=25, k=0.5, s=0.8, c=6):
    """Rc · Mf can lai: dau mai va dau cac net to nam tren hai duong xien chung (mai chia ra nhu mai hien); cung do dai net."""
    yb = s * H0
    roof = ("line", [(32 - H0, yb), (32, 0.0), (32 + H0, yb)])
    arcs = []
    for i in range(n):
        y = yb + p * (i + 1)
        h = H0 - k * p * (i + 1)
        arcs.append(("quad", (32 - h, y), (32, y + c), (32 + h, y)))
    return roof, arcs


# ban lon: 3 net to mo 100/70/45 %; ban co nho: 1 = mai + 2 net day hon mo 100/70; 2 = mai + 2 net khong mo; 3 = 3 net nhu ban lon mo 100/82/64 %
# tham so chon tu python geo_r.py tune (vong 12): khoi <= 54 don vi, mai 35-50 %, net to vong >= 2,5 don vi
VARIANTS = {
    "Ra": (ra, dict(n=3, w=5.5, p=10, R=27, c=5, lift=3), (1, .7, .45)),
    "Ra1": (ra, dict(n=2, w=7, p=14, R=27, c=5, lift=3), (1, .7)),
    "Ra2": (ra, dict(n=2, w=7, p=14, R=27, c=5, lift=3), (1, 1)),
    "Ra3": (ra, dict(n=3, w=5.5, p=10, R=27, c=5, lift=3), (1, .82, .64)),
    "Rb": (rb, dict(n=3, w=5.5, p=9.5, H=22, s=.6, q=2), (1, .7, .45)),
    "Rb1": (rb, dict(n=2, w=7, p=14, H=22, s=.5, q=2), (1, .7)),
    "Rb2": (rb, dict(n=2, w=7, p=14, H=22, s=.5, q=2), (1, 1)),
    "Rb3": (rb, dict(n=3, w=5.5, p=9.5, H=22, s=.6, q=2), (1, .82, .64)),
    "Rc": (rc, dict(n=3, w=5.5, p=10.5, H0=20, k=.2, s=.7, c=5), (1, .7, .45)),
    "Rc1": (rc, dict(n=2, w=7, p=15, H0=20, k=.2, s=.7, c=5), (1, .7)),
    "Rc2": (rc, dict(n=2, w=7, p=15, H0=20, k=.2, s=.7, c=5), (1, 1)),
    "Rc3": (rc, dict(n=3, w=5.5, p=10.5, H0=20, k=.2, s=.7, c=5), (1, .82, .64)),
}
# vong 13 (Khanh: «Cho 3 net o duoi mong lai di»): giu nguyen hinh va mai 5,5; ba net to 4,5 hoac 4 (Mf goc: 4)
for _k in ("Ra", "Rb", "Rc"):
    for _wn in (4.5, 4):
        VARIANTS["%s%d" % (_k, _wn * 10)] = VARIANTS[_k][:3] + (_wn,)

# vong 14 (Khanh chot 06/12: Rc mai 5,5 to 4,5; >= 33 px mo 100/70/45, <= 32 px cung hinh mo 100/82/64)
VARIANTS["Rc45s"] = (rc, VARIANTS["Rc"][1], (1, .82, .64), 4.5)
# Khanh: «Cho khoang cach tu vien ngoai toi net logo bang voi Mf». Mf (do anh 640): le trai/phai 12,5 %, tren 14,8 %, duoi 14,1 %;
# Rc45 cao hon rong nen khong khop ca 4 le bang mot ti le: F = le nho nhat bang Mf (12,5 %), T = le tren/duoi bang Mf (14,45 %)
SCALE = {}
for _n, _s in (("RcF", 48 / 53.1), ("RcT", 64 * (1 - .1484 - .1406) / 53.1)):
    VARIANTS[_n], VARIANTS[_n + "s"] = VARIANTS["Rc45"], VARIANTS["Rc45s"]
    SCALE[_n] = SCALE[_n + "s"] = round(_s, 4)


def build(kind):
    """Tra ve net, do day mai w, do day net to wn (mac dinh = w), do mo, kich thuoc khoi."""
    fn, kw, ops, *rest = VARIANTS[kind]
    roof, arcs = fn(**kw)
    w = kw["w"]
    wn = rest[0] if rest else w
    sts, size = center([roof] + arcs, w)
    return sts, w, wn, ops, size


def svg(kind):
    sts, w, wn, ops, _ = build(kind)
    out = '<path d="%s" fill="none" stroke="{fg}" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/>' % (svg_d(sts[0]), w)
    for st, op in zip(sts[1:], ops):
        out += '<path d="%s" fill="none" stroke="{fg}" stroke-width="%g" stroke-linecap="round"%s/>' % (
            svg_d(st), wn, "" if op == 1 else ' opacity="%g"' % op)
    if kind in SCALE:  # thu ca khoi quanh tam o 64 de doi le, giu nguyen hinh va ti le net
        out = '<g transform="translate(32 32) scale(%g) translate(-32 -32)">%s</g>' % (SCALE[kind], out)
    return out


def report(kind):
    sts, w, wn, ops, (bw, bh) = build(kind)
    widths = [w] + [wn] * (len(sts) - 1)
    gaps = [(gap(a, b, 0) - wa / 2 - wb / 2) * SCALE.get(kind, 1) for a, b, wa, wb in zip(sts, sts[1:], widths, widths[1:])]
    roof_pts = samples(sts[0])
    top = min(p[1] for p in roof_pts) - w / 2
    roof_h = max(p[1] for p in roof_pts) + w / 2 - top
    return dict(kind=kind, w=w, wn=wn, ops=ops, gaps_px16=[round(g / 4, 2) for g in gaps], roof_share=round(roof_h / bh * 100),
                box=(round(bw, 1), round(bh, 1)), min_px16=round(min(gaps) / 4, 2))


if __name__ == "__main__" and __import__("sys").argv[1:] != ["tune"]:
    for k in VARIANTS:
        r = report(k)
        print("%-5s mai %.1f, to %.1f (to %.2f px@16) | khe mai-to, to-to: %s px@16 (nho nhat %.2f) | mai %d %% | khoi %sx%s don vi | mo %s"
              % (k, r["w"], r["wn"], r["wn"] / 4, r["gaps_px16"], r["min_px16"], r["roof_share"], r["box"][0], r["box"][1], r["ops"]))


# ---------------------------------------------------------------- do tim tham so (chay: python geo_r.py tune)
def _fr(a, b, st):
    out, v = [], a
    while v <= b + 1e-9:
        out.append(round(v, 2)); v += st
    return out


GRID = {
    ra: dict(p=_fr(8, 12, .5), R=[26, 27, 28], c=[5, 6, 7, 8, 9]),
    rb: dict(p=_fr(8, 12, .5), H=[18, 20, 22], s=[.5, .6, .7, .8], q=[2, 3, 4, 5]),
    rc: dict(p=_fr(8, 12, .5), H0=[20, 22, 24], k=[.2, .3, .4], s=[.7, .8, .9], c=[5, 6, 7, 8]),
}


def dip(st):
    return st[2][1] - (st[1][1] + st[3][1]) / 2 if st[0] == "quad" else 0


def tune(fn, n, w, need, box=54, share=(35, 50)):
    """Giu bo tham so co: moi khe >= need don vi, khoi <= box, mai chiem share %, net to tren vong >= 3 don vi (do sau = dip/2 cua diem dieu khien).
    Diem: khe nho nhat, tru do lech giua cac khe (khe deu = hai hoa)."""
    import itertools
    keys = list(GRID[fn])
    best = None
    for vals in itertools.product(*(GRID[fn][k] for k in keys)):
        kw = dict(zip(keys, vals), n=n, w=w)
        roof, arcs = fn(**kw)
        if dip(arcs[0]) / 2 < 2.5:
            continue
        sts, (bw, bh) = center([roof] + arcs, w)
        if bw > box or bh > box:
            continue
        rp = samples(sts[0]); top = min(q[1] for q in rp) - w / 2
        sh = (max(q[1] for q in rp) + w / 2 - top) / bh * 100
        if not share[0] <= sh <= share[1]:
            continue
        gs = [gap(a, b, w) for a, b in zip(sts, sts[1:])]
        if min(gs) < need:
            continue
        sc = min(gs) - .8 * (max(gs) - min(gs))
        if best is None or sc > best[0]:
            best = (round(sc, 2), {k: v for k, v in kw.items()}, [round(g / 4, 2) for g in gs], round(sh), (round(bw, 1), round(bh, 1)))
    return best


if __name__ == "__main__" and __import__("sys").argv[1:] == ["tune"]:
    for fn in (ra, rb, rc):
        for n, w, need in ((3, 5.5, 3), (3, 6, 3), (2, 7, 4), (2, 7.5, 4)):
            print(fn.__name__, n, w, need, tune(fn, n, w, need), flush=True)
