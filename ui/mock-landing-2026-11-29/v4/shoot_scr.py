"""Chup man dung tay canh anh app that: python shoot_scr.py out.png demo_id:scr_id:anh_that ...  (sang + toi, 2 hang)"""
import sys, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image
V4 = pathlib.Path(__file__).resolve().parent
u = (V4 / "TrueNest-gioi-thieu.html").as_uri()
IMG = V4.parents[2] / "webapp/static/landing/img"
out, specs = sys.argv[1], [a.split(":") for a in sys.argv[2:]]
rows = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme, suf in (("light", ""), ("dark", "-toi")):
        pg = b.new_page(viewport={"width": 1100, "height": 900}, color_scheme=scheme, device_scale_factor=2)
        pg.goto(u); pg.wait_for_timeout(500)
        pg.evaluate("document.documentElement.dataset.scheme='%s'" % scheme)
        pg.evaluate("document.documentElement.dataset.lang='%s'" % ('en' if any(s[0].endswith('e') for s in specs) else 'vi'))
        ims = []
        for did, scr, real in specs:
            pg.evaluate("(document.getElementById('%s')||document.querySelector('[data-demo=%s]')).scrollIntoView()" % (did,did)); pg.wait_for_timeout(500)
            pg.click("[data-demo=%s] .dm-tabs button:nth-child(2)" % did); pg.wait_for_timeout(500)
            pg.evaluate("(s)=>{var a=document.querySelector('[data-demo=%s] .dm-app');a.innerHTML='<div class=\"scr\">'+LSCR[s]()+'</div>';var t=a.querySelector('.tall');if(t){t.style.transition='none';t.classList.add('go')}}" % did, scr)
            pg.wait_for_timeout(700)
            pg.locator("[data-demo=%s] .dm-phone" % did).screenshot(path="C:/tmp/pilot/_s.png")
            a = Image.open("C:/tmp/pilot/_s.png").convert("RGB"); r = Image.open(IMG / (real + suf + ".jpg")).convert("RGB")
            h = 800
            ims.append((a.resize((int(a.width * h / a.height), h)), r.resize((int(r.width * h / r.height), h))))
        rows[scheme] = ims
    b.close()
for sch, ims in rows.items():
    W = sum(a.width + r.width + 20 for a, r in ims) + 20
    c = Image.new("RGB", (W, 820), (128, 128, 128)); x = 10
    for a, r in ims:
        c.paste(a, (x, 10)); x += a.width + 5; c.paste(r, (x, 10)); x += r.width + 20
    c.save(out.replace(".png", "-%s.png" % sch))
print("ok")
