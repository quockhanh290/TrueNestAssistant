"""Ghép shots/cmp-final-{light,dark}.png: 2 hàng x 6 cột (trên = trước 5/11 từ shots/before-0511, dưới = sau), khung đầu, thu 50%."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "shots"); B = os.path.join(S, "before-0511c")
MEN = [("Trang chính", "home"), ("Danh sách", "list"), ("Căn hợp (0)", "matches"), ("Căn hợp (2 chọn)", "matches-selected"),
       ("Chi tiết", "detail"), ("Chi tiết Free", "detail-free")]
for sch in ("light", "dark"):
    ref = Image.open(os.path.join(S, "home-%s-first.png" % sch)); w, h = ref.size; w //= 2; h //= 2; top = 44; gap = 12; lab = 40
    bg = (18, 24, 30) if sch == "dark" else (225, 230, 235); fg = (255, 255, 255) if sch == "dark" else (20, 28, 38)
    cv = Image.new("RGB", (6 * w + 7 * gap, 2 * (h + lab) + top + gap), bg); d = ImageDraw.Draw(cv)
    ft = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22)
    for i, (t, m) in enumerate(MEN):
        x = gap + i * (w + gap)
        for r, (tag, folder) in enumerate((("trước", B), ("sau", S))):
            y = top + r * (h + lab)
            d.text((x, y - 28 + (0 if r else -14)), "%s · %s" % (t, tag), fill=fg, font=ft)
            fn = os.path.join(folder, "%s-%s-first.png" % (m, sch))
            cv.paste(Image.open(fn).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
    cv.save(os.path.join(S, "cmp-final3-%s.png" % sch))
print("ok")
