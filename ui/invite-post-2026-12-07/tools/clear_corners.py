"""Làm trong suốt phần nền ngoài khung điện thoại ở 4 góc ảnh màn (Playwright chụp ra RGB có nền kem).
Chạy: python tools/clear_corners.py screens/*.png
"""
import sys
from PIL import Image, ImageDraw
for f in sys.argv[1:]:
    im = Image.open(f).convert("RGBA"); w, h = im.size
    mark = im.copy()
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        ImageDraw.floodfill(mark, xy, (255, 0, 255, 0), thresh=40)
    px, mp = im.load(), mark.load(); n = 0
    for y in list(range(0, 120)) + list(range(h - 120, h)):
        for x in range(w):
            if mp[x, y] == (255, 0, 255, 0):
                px[x, y] = (0, 0, 0, 0); n += 1
    im.save(f); print(f, n)
