"""Ghép shots/cmp-prop-{light,dark}.png: 6 cột khung đầu theo cặp trước | sau."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "shots")
PAIRS = [("Trang chính · trước", "home"), ("Trang chính · sau", "home-prop"), ("Đang chọn · trước", "matches-selected"),
         ("Đang chọn · sau", "matches-selected-prop"), ("Chi tiết · trước", "detail"), ("Chi tiết · sau", "detail-prop")]
for sch in ("light", "dark"):
    ref = Image.open(os.path.join(S, "home-%s-first.png" % sch)); w, h = ref.size; top = 70; gap = 24
    bg = (18, 24, 30) if sch == "dark" else (225, 230, 235); fg = (255, 255, 255) if sch == "dark" else (20, 28, 38)
    cv = Image.new("RGB", (6 * w + 7 * gap, h + top + gap), bg); d = ImageDraw.Draw(cv)
    ft = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 34)
    for i, (t, m) in enumerate(PAIRS):
        x = gap + i * (w + gap) + (gap if i % 2 else 0) // 2
        d.text((x, 16), t, fill=fg, font=ft)
        cv.paste(Image.open(os.path.join(S, "%s-%s-first.png" % (m, sch))).convert("RGB"), (x, top))
    cv.save(os.path.join(S, "cmp-prop-%s.png" % sch))
