"""Màn chat có tin dồn ở đáy, phần giữa trống: cắt bớt dải trống dài nhất giữa màn (giữ 40px) để ảnh vuông thấy được tin.
Chạy: python tools/compact_chat.py screens/grp-chat.png ...   → ghi ra <tên>-gon.png
"""
import sys
from PIL import Image
for f in sys.argv[1:]:
    im = Image.open(f).convert("RGBA"); w, h = im.size
    px = im.load(); x0, x1 = int(w * .12), int(w * .88)

    def flat(y):
        ref = px[x0, y]
        return all(max(abs(a - b) for a, b in zip(px[x, y][:3], ref[:3])) <= 3 for x in range(x0, x1, 4))
    best, run, start = (0, 0), 0, 0
    for y in range(int(h * .08), int(h * .92)):
        if flat(y):
            if run == 0: start = y
            run += 1
            if run > best[1]: best = (start, run)
        else:
            run = 0
    s, n = best
    keep = 40
    if n > keep * 2:
        cut0, cut1 = s + keep // 2, s + n - keep // 2
        out = Image.new("RGBA", (w, h - (cut1 - cut0)), (0, 0, 0, 0))
        out.paste(im.crop((0, 0, w, cut0)), (0, 0)); out.paste(im.crop((0, cut1, w, h)), (0, cut0))
    else:
        out = im
    out.save(f.replace(".png", "-gon.png")); print(f, "cắt", max(0, n - keep), "px")
