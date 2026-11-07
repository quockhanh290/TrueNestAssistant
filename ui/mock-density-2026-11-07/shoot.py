import os, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); SH = os.path.join(H, "shots")
JS = """() => { const rows=[...document.querySelectorAll('.cr')]; const vh=innerHeight;
 const full=rows.filter(r=>r.getBoundingClientRect().bottom<=vh).length;
 const hs=rows.map(r=>Math.round(r.getBoundingClientRect().height));
 const clip=[]; document.querySelectorAll('.sp,.pr,.st,.lack,.dot-n,.am').forEach(e=>{ if(e.scrollWidth>e.clientWidth+1) clip.push(e.textContent.trim()); });
 const am=[...document.querySelectorAll('.am-row')].map(r=>[...r.querySelectorAll('.am:not([hidden])')].length+(r.querySelector('.am-more')&&r.querySelector('.am-more').textContent||'')); const amclip=[...document.querySelectorAll('.am-row')].some(r=>r.scrollWidth>r.clientWidth+1); const th=Math.round(document.querySelector('.th').getBoundingClientRect().height); const txt=Math.round(document.querySelector('.cr__b').getBoundingClientRect().height); const ell=[...document.querySelectorAll('.ln > :first-child')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent.trim().slice(0,28)+' ('+e.closest('.ln').className+')');
 const sp=[...document.querySelectorAll('.ln2')].some(l=>l.scrollWidth>l.clientWidth+1);
 const small=[...document.querySelectorAll('.cr *')].filter(e=>[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<11).length;
 const f=getComputedStyle(document.querySelector('.pr')).fontFamily;
 return {am,amclip,th,txt,full,hs,clip,ell,ln2over:sp,small,priceFont:f,tot:rows.length}; }"""
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); 
    for v in ("cur", "a", "b", "c", "b80", "b88", "b4", "b4h"):
        for sc in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844})
            pg.goto("file:///" + H.replace("\\", "/") + "/list-%s.html" % v)
            pg.evaluate("s=>document.documentElement.dataset.scheme=s", sc)
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
            pg.screenshot(path=os.path.join(SH, "%s-%s.png" % (v, sc)))
            if sc == "light": res[v] = pg.evaluate(JS)
            pg.close()
    b.close()
json.dump(res, open(os.path.join(SH, "metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in res.items(): print(k, v)
ims = [Image.open(os.path.join(SH, "%s-light.png" % v)) for v in ("cur", "a", "b", "c")]
W = 390 * 4 + 30 * 5; canvas = Image.new("RGB", (W, 844 + 70), (255, 255, 255)); d = ImageDraw.Draw(canvas)
for i, (im, n) in enumerate(zip(ims, ["Hien tai", "A bo Thieu N", "B thoang hon", "C dong 2 hang"])):
    x = 30 + i * 420; canvas.paste(im, (x, 60)); d.text((x, 25), n, fill=(0, 0, 0))
canvas.save(os.path.join(SH, "compare-light.png"))
ims = [Image.open(os.path.join(SH, "%s-light.png" % v)) for v in ("b", "b80", "b88")]
canvas = Image.new("RGB", (390 * 3 + 30 * 4, 844 + 70), (255, 255, 255)); d = ImageDraw.Draw(canvas)
for i, (im, n) in enumerate(zip(ims, ["B 64px", "B80", "B88"])):
    x = 30 + i * 420; canvas.paste(im, (x, 60)); d.text((x, 25), n, fill=(0, 0, 0))
canvas.save(os.path.join(SH, "compare-b.png"))

ims = [Image.open(os.path.join(SH, "%s-light.png" % v)) for v in ("b80", "b4", "b4h")]
canvas = Image.new("RGB", (390 * 3 + 30 * 4, 844 + 70), (255, 255, 255)); d = ImageDraw.Draw(canvas)
for i, (im, n) in enumerate(zip(ims, ["B80", "B4 (chu nhat Chua co tien ich)", "B4h (an hang)"])):
    x = 30 + i * 420; canvas.paste(im, (x, 60)); d.text((x, 25), n, fill=(0, 0, 0))
canvas.save(os.path.join(SH, "compare-b4.png"))
