"""Chụp ảnh sau (390x844 @2x), sáng + tối, khung đầu + toàn trang; ghép compare/. Cần máy chủ tĩnh cổng 8792."""
import json, hashlib, os
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "http://127.0.0.1:8792/UI/mock-polish-2026-11-04/"
MEN = ["detail", "list", "home", "home-quiet", "home-b"]
os.makedirs(os.path.join(HERE, "after"), exist_ok=True)
os.makedirs(os.path.join(HERE, "compare"), exist_ok=True)

SMALL = """() => { let n = 0;
 document.querySelectorAll('body *').forEach(e => {
  if (![...e.childNodes].some(x => x.nodeType == 3 && x.textContent.trim())) return;
  const r = e.getBoundingClientRect(); if (!r.width || !r.height) return;
  if (parseFloat(getComputedStyle(e).fontSize) < 12) n++; }); return n; }"""

meas, hashes = {}, {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for man in MEN:
        for sch in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.goto(BASE + man + ".html", wait_until="load")
            pg.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", sch)
            pg.evaluate("document.fonts.ready.then(() => 1)")
            pg.wait_for_timeout(400)
            pg.evaluate("Promise.all([document.fonts.load('600 16px \"Be Vietnam Pro\"', 'Việt'), document.fonts.load('700 20px \"Space Grotesk\"', '21tr'), document.fonts.load('500 12px \"JetBrains Mono\"', '1/8')])")
            f1 = pg.evaluate("document.fonts.check('600 16px \"Be Vietnam Pro\"')")
            f2 = pg.evaluate("document.fonts.check('700 20px \"Space Grotesk\"')")
            f3 = pg.evaluate("document.fonts.check('500 12px \"JetBrains Mono\"')")
            got = pg.evaluate("document.documentElement.getAttribute('data-scheme')")
            for kind, full in (("first", False), ("full", True)):
                fn = os.path.join(HERE, "after", "%s-%s-%s.png" % (man, sch, kind))
                pg.screenshot(path=fn, full_page=full)
                hashes["%s-%s-%s" % (man, sch, kind)] = hashlib.sha256(open(fn, "rb").read()).hexdigest()
            meas["%s-%s" % (man, sch)] = {"fonts": [f1, f2, f3], "scheme": got,
                "bodyH": pg.evaluate("document.documentElement.scrollHeight"), "small_lt12": pg.evaluate(SMALL)}
            ctx.close()
    br.close()
json.dump({"meas": meas, "hashes": hashes}, open(os.path.join(HERE, "after", "measure.json"), "w", encoding="utf-8"), indent=1)

def font(sz):
    for f in ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()

def combine(before, after, out):
    a, b = Image.open(before).convert("RGB"), Image.open(after).convert("RGB")
    W = a.width + b.width + 3 * 24; H = max(a.height, b.height) + 90
    bgc = a.getpixel((2, a.height - 2))
    im = Image.new("RGB", (W, H), bgc); d = ImageDraw.Draw(im)
    txt = (255, 255, 255) if sum(bgc) < 384 else (20, 20, 20)
    d.text((24 + a.width // 2 - 40, 24), "Trước", fill=txt, font=font(40))
    d.text((48 + a.width + b.width // 2 - 30, 24), "Sau", fill=txt, font=font(40))
    im.paste(a, (24, 80)); im.paste(b, (48 + a.width, 80)); im.save(out)

PAIR = {"detail": "detail", "list": "list", "home": "home", "home-b": "home"}
for man, bef in PAIR.items():
    for sch in ("light", "dark"):
        combine(os.path.join(HERE, "before", "%s-%s-first.png" % (bef, sch)),
                os.path.join(HERE, "after", "%s-%s-first.png" % (man, sch)),
                os.path.join(HERE, "compare", "%s-%s.png" % (man, sch)))
print("ok", len(hashes))
