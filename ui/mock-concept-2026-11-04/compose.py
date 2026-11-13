"""Ghép mỗi màn: polish 4/11 | hướng A | hướng B | hướng C (390px @2x, khung đầu và toàn trang, sáng/tối)."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
POL = os.path.join(HERE, "..", "mock-polish-2026-11-04", "after")
COLS = [("Polish 4/11", POL, {"home": "home-b"}),
        ("A · Việc hôm nay", os.path.join(HERE, "a-viec-hom-nay", "shots"), {}),
        ("B · Ảnh trước", os.path.join(HERE, "b-anh-truoc", "shots"), {}),
        ("C · Gửi khách nhanh", os.path.join(HERE, "c-gui-khach-nhanh", "shots"), {})]
OUT = os.path.join(HERE, "compare")
os.makedirs(OUT, exist_ok=True)


def font(sz):
    for f in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


for man in ("detail", "list", "home"):
    for sch in ("light", "dark"):
        for kind in ("first", "full"):
            ims = []
            for label, d, alias in COLS:
                fn = os.path.join(d, "%s-%s-%s.png" % (alias.get(man, man), sch, kind))
                ims.append((label, Image.open(fn).convert("RGB") if os.path.exists(fn) else None))
            w = max(i.width for _, i in ims if i)
            H = max(i.height for _, i in ims if i) + 100
            bg = (24, 24, 27) if sch == "dark" else (236, 236, 240)
            fg = (255, 255, 255) if sch == "dark" else (20, 20, 20)
            im = Image.new("RGB", (len(ims) * (w + 24) + 24, H), bg)
            dr = ImageDraw.Draw(im)
            for k, (label, i) in enumerate(ims):
                x = 24 + k * (w + 24)
                dr.text((x, 24), label, fill=fg, font=font(44))
                if i:
                    im.paste(i, (x, 90))
                else:
                    dr.text((x, 200), "(chưa có ảnh)", fill=fg, font=font(40))
            im.save(os.path.join(OUT, "%s-%s-%s.png" % (man, sch, kind)))
print("ok", sorted(os.listdir(OUT)))
