import random
from PIL import Image, ImageDraw, ImageFilter
random.seed(7)
S = 1000
im = Image.new('RGB', (S, S), (236, 230, 218)); d = ImageDraw.Draw(im)
for gx in range(0, S, 60):
    for gy in range(0, S, 60):
        c = random.choice([(228, 222, 208), (232, 226, 213), (222, 216, 203), (238, 233, 222)])
        d.rectangle([gx + 4, gy + 4, gx + 56, gy + 56], fill=c)
for (x, y, w, h) in [(180, 300, 150, 110), (520, 640, 170, 120), (300, 760, 110, 90)]:
    d.rounded_rectangle([x, y, x + w, y + h], 12, fill=(200, 222, 184))
for k in range(0, S, 120):
    d.line([(k, 0), (k, S)], fill=(255, 255, 255), width=9); d.line([(0, k), (S, k)], fill=(255, 255, 255), width=9)
for k in range(60, S, 120):
    d.line([(k, 0), (k, S)], fill=(250, 247, 240), width=4); d.line([(0, k), (S, k)], fill=(250, 247, 240), width=4)
d.line([(0, 820), (S, 380)], fill=(252, 214, 150), width=12)
d.line([(380, 0), (400, 180), (360, 360), (420, 540), (380, 720), (430, 1000)], fill=(170, 205, 225), width=46, joint='curve')
sea = Image.new('RGBA', (S, S), (0, 0, 0, 0)); sd = ImageDraw.Draw(sea)
sd.polygon([(800, 0), (S, 0), (S, S), (860, S), (820, 700), (780, 420)], fill=(160, 203, 224, 255))
im.paste(sea, (0, 0), sea)
im.filter(ImageFilter.GaussianBlur(0.6)).save('C:/tmp/gm/tile.png')
