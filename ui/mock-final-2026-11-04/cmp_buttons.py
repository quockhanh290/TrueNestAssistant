"""shots/cmp-buttons.png: thẻ list, thẻ matches, thẻ liên hệ chi tiết (mẫu mới, sáng) cạnh crop nút app thật, quy về khổ 390 (ước lượng)."""
import os
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(H, "shots"); B = os.path.join(H, "..", "benchmark-shots-2026-11-04")
def mock(name, y0, y1):
    im = Image.open(os.path.join(S, name + "-light-first.png")).convert("RGB"); w, h = im.size
    return im.crop((0, y0 * 2, w, y1 * 2)).resize((390, y1 - y0), Image.LANCZOS)
def ref(p, box, screen_w):
    im = Image.open(os.path.join(B, p)).convert("RGB").crop(box); k = 390 / screen_w
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
items = [("MẪU MỚI list (thẻ 1)", mock("list", 236, 398)), ("MẪU MỚI matches (thẻ 1)", mock("matches", 180, 345)), ("MẪU MỚI chi tiết liên hệ", mock("detail", 346, 496)),
         ("99co 02: Gọi ~75x38", ref("99co/02.jpg", (117, 700, 487, 835), 370)), ("meeycrm 09: ~86x26", ref("meeycrm/09.jpg", (118, 600, 483, 765), 365)),
         ("zumper 03: đáy ~187x50", ref("zumper/03.jpg", (68, 840, 531, 985), 463)), ("compass 05: ~156x32", ref("compass/05.jpg", (93, 780, 507, 960), 414)),
         ("realtorpro 03: ~95x36", ref("realtorpro/03.jpg", (97, 700, 500, 830), 405))]
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 15)
cols = 4; cw = 410; rowsH = [max(i[1].height for i in items[r * cols:(r + 1) * cols]) + 30 for r in range(2)]
cv = Image.new("RGB", (cols * cw, sum(rowsH)), (235, 235, 235)); d = ImageDraw.Draw(cv); y = 0
for r in range(2):
    for c, (t, im) in enumerate(items[r * cols:(r + 1) * cols]):
        d.text((c * cw + 10, y + 5), t, fill=(0, 0, 0), font=f); cv.paste(im, (c * cw + 10, y + 26))
    y += rowsH[r]
cv.save(os.path.join(S, "cmp-buttons.png")); print("ok", cv.size)
