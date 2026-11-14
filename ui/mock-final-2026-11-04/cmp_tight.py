"""Ghép shots/cmp-tight-{light,dark}.png: App thật | Mẫu cũ | List mới | Matches mới."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "shots")
REAL = os.path.join(HERE, "..", "mock-polish-2026-11-04", "before")
for sch in ("light", "dark"):
    cols = [("App thật", os.path.join(REAL, "list-%s-first.png" % sch)), ("Mẫu cũ", os.path.join(S, "old-list-%s-first.png" % sch)),
            ("List mới", os.path.join(S, "list-%s-first.png" % sch)), ("Matches mới", os.path.join(S, "matches-%s-first.png" % sch))]
    ref = Image.open(cols[1][1]); w, h = ref.size; top = 70; gap = 24
    bg = (18, 24, 30) if sch == "dark" else (225, 230, 235); fg = (255, 255, 255) if sch == "dark" else (20, 28, 38)
    cv = Image.new("RGB", (4 * w + 5 * gap, h + top + gap), bg); d = ImageDraw.Draw(cv)
    ft = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
    for i, (t, p) in enumerate(cols):
        x = gap + i * (w + gap)
        if os.path.exists(p):
            d.text((x, 16), t, fill=fg, font=ft); im = Image.open(p).convert("RGB"); im.thumbnail((w, h)); cv.paste(im, (x, top))
        else:
            d.text((x, 16), t + " (không có)", fill=fg, font=ft)
    cv.save(os.path.join(S, "cmp-tight-%s.png" % sch))
