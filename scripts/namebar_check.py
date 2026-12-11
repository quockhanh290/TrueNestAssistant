"""NAMEBAR 11/12, cong kiem 6: dai ten con doc duoc sau khi Facebook/Zalo nen anh?

Ve 2 anh that (doc + ngang) x 2 kieu (kem, trong) x 2 goi (Free, Premium co duong dan), roi gia lap nen:
co ve rong 1280 va 960, JPEG q=70. Xuat anh de nhin + in chieu cao chu hoa (px) cua chu ten va chu «powered by»
sau khi co. Khong dang gi ra ngoai.

Chay tu goc repo:  python -X utf8 scripts/namebar_check.py [thu_muc_ra]
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

from PIL import Image  # noqa: E402

from webapp import og_image as O  # noqa: E402
from webapp import photo_namebar as N  # noqa: E402

PHOTOS = ["ui/mock-dupcompare-2026-11-12/img/3137fef3_0.jpg", "ui/mock-dupcompare-2026-11-12/img/fa57ae3f_0.jpg"]
WIDTHS = (1280, 960)
QUALITY = 70


def cap_height(family, size):
    f = O._font(O.FAMILIES[family][0], size)
    box = f.getbbox("H")
    return box[3] - box[1]


def portrait(im):
    """A 3:4 crop of a landscape photo, so both orientations are checked."""
    w, h = im.size
    nw = round(h * 3 / 4)
    return im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    srcs = []
    for p in PHOTOS:
        with open(os.path.join(ROOT, p), "rb") as fh:
            im = N.open_photo(fh.read())
        srcs.append(("ngang", im))
    srcs.append(("doc", portrait(srcs[0][1])))
    name = "Nguyễn Thị Ánh Tuyết"
    base = {"name": name, "phone": "0905 123 456", "initials": "AT", "avatar": None}
    variants = {"free": dict(link=None, brand=True), "premium": dict(link="app.truenest.vn/m/anhtuyet", brand=True),
                "premium-tat": dict(link="app.truenest.vn/m/anhtuyet", brand=False)}
    for fam, txt in (("body600", name), ("body500", "powered by app.truenest.vn/m/anhtuyet"), ("num700", "0905 123 456")):
        miss = O.missing_glyphs(txt, fam)
        print(f"glyph {fam:8s} {'OK' if not miss else 'THIEU ' + repr(miss)}")
    name_cap = cap_height("body600", 20)
    small_cap = cap_height("body500", 18)
    print(f"chu hoa o 1600: ten {name_cap}px, powered by {small_cap}px")
    for w in WIDTHS:
        k = w / 1600
        print(f"  co ve {w}: ten {name_cap * k:.1f}px, powered by {small_cap * k:.1f}px")
    n = 0
    for i, (orient, im) in enumerate(srcs, 1):
        for style in ("kem", "trong"):
            for vname, v in variants.items():
                info = dict(base, style=style, **v)
                out = N.render(im, info)
                stem = f"{i}-{orient}-{style}-{vname}"
                out.save(os.path.join(out_dir, stem + "-goc.jpg"), quality=90)
                for w in WIDTHS:
                    small = out.resize((w, round(out.height * w / out.width)), Image.LANCZOS)
                    buf = io.BytesIO()
                    small.save(buf, "JPEG", quality=QUALITY)
                    with open(os.path.join(out_dir, f"{stem}-{w}q{QUALITY}.jpg"), "wb") as fh:
                        fh.write(buf.getvalue())
                    # the band alone, 2x, for a quick look
                    band_h = round(60 * w / 1600) + 4
                    Image.open(buf).crop((0, small.height - band_h, w, small.height)).resize(
                        (w * 2, band_h * 2), Image.NEAREST).save(os.path.join(out_dir, f"{stem}-{w}-dai.png"))
                n += 1
    print(f"{n} anh x {1 + 2 * len(WIDTHS)} tep -> {out_dir}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, ".coord", "namebar-check-2026-12-11"))
