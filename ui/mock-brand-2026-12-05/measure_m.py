"""BRAND vong 10: do khe ho giua cac net to cua logo M (khung 64 don vi) va do tuong phan net nhat nhat.

Chay: python ui/mock-brand-2026-12-05/measure_m.py
Khe = khoang cach nho nhat giua hai duong tam net (lay mau 400 diem moi duong) tru nua be day moi net.
Doi ra px: o favicon N px, 1 don vi = N/64 px.
"""


def quad(p0, p1, p2, n=400):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def gap(a, wa, b, wb):
    pa, pb = quad(*a), quad(*b)
    d = min(((x1 - x2) ** 2 + (y1 - y2) ** 2) ** .5 for x1, y1 in pa[::4] for x2, y2 in pb[::4])
    return d - wa / 2 - wb / 2


# (diem dau, diem dieu khien, diem cuoi), be day net — chep tu build.py
SETS = {
    "M goc (34)": [(((10, 36), (32, 46), (54, 36)), 5), (((14, 44), (32, 53), (50, 44)), 5), (((20, 51), (32, 57), (44, 51)), 5)],
    "Ma (88)": [(((10, 35), (32, 46), (54, 35)), 6), (((15, 44), (32, 54), (49, 44)), 6), (((21, 52.5), (32, 58.5), (43, 52.5)), 6)],
    "Mf/Mg (96, 97)": [(((10, 30), (32, 36), (54, 30)), 4), (((15, 40), (32, 46), (49, 40)), 4), (((20, 50), (32, 56), (44, 50)), 4)],
    "Mh (98, net mong dan)": [(((10, 30), (32, 36), (54, 30)), 5), (((15, 40), (32, 46), (49, 40)), 4), (((20, 50), (32, 56), (44, 50)), 3)],
    # vong 11: mai to (build.py _m_roof), net to 3,4
    "Mi/Ms (101, 104)": [(((10, 36.5), (32, 41.5), (54, 36.5)), 3.4), (((15, 46.5), (32, 51.5), (49, 46.5)), 3.4), (((20, 56.5), (32, 61.5), (44, 56.5)), 3.4)],
    "Mj (102)": [(((10, 36.5), (32, 41.5), (54, 36.5)), 3.4), (((15, 46), (32, 51), (49, 46)), 3.4), (((20, 55.5), (32, 60.5), (44, 55.5)), 3.4)],
    "Mk (103)": [(((10, 38.5), (32, 43.5), (54, 38.5)), 3.4), (((15, 47.5), (32, 52.5), (49, 47.5)), 3.4), (((20, 56.5), (32, 61.5), (44, 56.5)), 3.4)],
}


def lum(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def blend(fg, bg, a):
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % round(a * x + (1 - a) * y) for x, y in zip(f, b))


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


if __name__ == "__main__":
    for name, arcs in SETS.items():
        g12 = gap(arcs[0][0], arcs[0][1], arcs[1][0], arcs[1][1])
        g23 = gap(arcs[1][0], arcs[1][1], arcs[2][0], arcs[2][1])
        print("%-24s khe1-2 %.2f don vi = %.2f px@16, %.2f px@32 | khe2-3 %.2f don vi = %.2f px@16, %.2f px@32"
              % (name, g12, g12 / 4, g12 / 2, g23, g23 / 4, g23 / 2))
    # net nhat nhat (opacity .45) tren nen: sang = trang tren cam #b5502d; toi = #1f0f08 tren #d97757
    for label, fg, bg in (("sang: net trang tren cam", "#ffffff", "#b5502d"), ("toi: net mau muc tren cam nhat", "#1f0f08", "#d97757")):
        for a in (1, .82, .7, .64, .45):
            print("%-32s opacity %.2f -> mau %s, tuong phan %.2f" % (label, a, blend(fg, bg, a), ratio(blend(fg, bg, a), bg)))

    # vong 11: khe mai - net to tren cung (mai la hai doan thang, viet thanh cung bac hai co diem giua)
    ROOFS = {"Mf (96)": (12, 24, 13, 5, "Mf/Mg (96, 97)"), "Mi/Ms (101, 104)": (7, 28, 20, 5, "Mi/Ms (101, 104)"),
             "Mj (102)": (5, 28, 22, 5, "Mj (102)"), "Mk (103)": (6, 31, 15, 6, "Mk (103)")}
    for name, (top, base, hw, rw, key) in ROOFS.items():
        arc, w = SETS[key][0]
        segs = [((32 - hw, base), (32 - hw / 2, (top + base) / 2), (32, top)), ((32, top), (32 + hw / 2, (top + base) / 2), (32 + hw, base))]
        g = min(gap(sg, rw, arc, w) for sg in segs)
        nb = (SETS[key][2][0][0][1] + SETS[key][2][0][1][1]) / 2 + SETS[key][2][1] / 2
        t = top - rw / 2
        print("%-24s khe mai-to %.2f px@16 | mai chiem %.0f %% chieu cao khoi" % (name, g / 4, (base + rw / 2 - t) / (nb - t) * 100))
