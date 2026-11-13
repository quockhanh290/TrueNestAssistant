import os, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); SH = os.path.join(H, "shots")
JS = """() => { const out=[];
 for (const s of document.querySelectorAll('.hub svg.ic')) { const r=s.getBoundingClientRect(); const ctm=s.getScreenCTM(); const vb=s.viewBox.baseVal;
  const u=s.querySelector('use'); const sym=document.querySelector(u.getAttribute('href')); const g=sym.querySelector('path,circle,rect');
  const sw=parseFloat(getComputedStyle(s).strokeWidth); out.push({w:r.width,h:r.height,x:r.x,y:r.y,eff:+(sw*ctm.a).toFixed(3),scale:+ctm.a.toFixed(3)}); }
 const rows=[...document.querySelectorAll('.hub .r')].map(e=>e.getBoundingClientRect().height);
 const lead=[...document.querySelectorAll('.hub .lead > *')].map(e=>{const r=e.getBoundingClientRect(); return +(r.x+r.width/2).toFixed(2)});
 const blocks=[...document.querySelectorAll('.hub .sec,.hub .grp')].map(e=>{const r=e.getBoundingClientRect();return [e.className,+r.top.toFixed(1),+r.bottom.toFixed(1)]});
 const gaps=[]; for(let i=1;i<blocks.length;i++) gaps.push(+(blocks[i][1]-blocks[i-1][2]).toFixed(1));
 const clip=[...document.querySelectorAll('.hub .t b, .hub .t small, .hub .sec b')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent);
 const last=document.querySelector('.hub .grp.nav').getBoundingClientRect().bottom;
 return {icons:out, rows:[...new Set(rows)], leadCentres:[...new Set(lead)], gaps, clip, navBottom:+last.toFixed(1), docH:document.documentElement.scrollHeight}; }"""
res = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for n in ("hub-a", "hub-b", "hub-a-max", "hub-b-max", "map-a", "map-b", "map-cur"):
        for sc in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=3)
            pg.goto("file:///" + H.replace("\\", "/") + "/%s.html" % n)
            pg.evaluate("s=>document.documentElement.dataset.scheme=s", sc)
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(SH, "%s-%s.png" % (n, sc)))
            if sc == "dark" and n.startswith("hub"): res[n] = pg.evaluate(JS)
            pg.close()
    b.close()
json.dump(res, open(os.path.join(SH, "metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in res.items():
    ic = v["icons"]
    print(k, "icons", len(ic), "sizes", {(i["w"], i["h"]) for i in ic}, "eff", {i["eff"] for i in ic}, "scale", {i["scale"] for i in ic},
          "x/y int(DPR3)", all(float(i["x"] * 3).is_integer() and float(i["y"] * 3).is_integer() for i in ic))
    print("  rows", v["rows"], "leadCentres", v["leadCentres"], "gaps", v["gaps"], "clip", v["clip"], "navBottom", v["navBottom"])


def cmp(names, labels, out, scheme):
    ims = []
    for n in names:
        im = Image.open(os.path.join(SH, n)).convert("RGB")
        if im.width > 1200: im = im.crop((0, 0, 1170, 2532))
        ims.append(im.resize((390, int(im.height / 3))))
    h = max(i.height for i in ims)
    cv = Image.new("RGB", (390 * len(ims) + 30 * (len(ims) + 1), h + 70), (128, 128, 128) if scheme == "dark" else (255, 255, 255)); d = ImageDraw.Draw(cv)
    fill = (255, 255, 255) if scheme == "dark" else (0, 0, 0)
    for i, (im, l) in enumerate(zip(ims, labels)):
        x = 30 + i * 420; cv.paste(im, (x, 60)); d.text((x, 25), l, fill=fill)
    cv.save(os.path.join(SH, out))


for sc in ("light", "dark"):
    cmp(["cur-hub-%s.png" % sc, "hub-a-%s.png" % sc, "hub-b-%s.png" % sc], ["Hien tai (app that)", "A", "B"], "compare-hub-%s.png" % sc, sc)
    cmp(["map-cur-%s.png" % sc, "map-a-%s.png" % sc, "map-b-%s.png" % sc], ["Hien tai", "A", "B"], "compare-map-%s.png" % sc, sc)
cmp(["hub-a-max-dark.png", "hub-b-max-dark.png"], ["A toi da (3 viec, 3 khach)", "B toi da"], "compare-hub-max.png", "dark")
