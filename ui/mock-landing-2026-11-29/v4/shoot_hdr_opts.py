"""3 phuong an header trang khach /s/ de Khanh chon. python shoot_hdr_opts.py out.png  (sang + toi)."""
import sys, re, json, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image
V4 = pathlib.Path(__file__).resolve().parent
u = (V4 / "TrueNest-gioi-thieu.html").as_uri()


def px(css):
    return re.sub(r'(-?\d+(?:\.\d+)?)px', lambda m: 'calc(var(--u)*%s)' % m.group(1) if float(m.group(1)) != 0 else '0', css)


CSS = px("""
.hA{display:flex;align-items:center;justify-content:space-between;padding:12px 16px;background:var(--b-bg)}
.hA b{font:700 20px/26px var(--f-num);letter-spacing:-.3px}
.hA .lg{display:flex;align-items:center;gap:6px;height:34px;padding:0 12px;border-radius:999px;background:var(--b-surface);border:1px solid var(--b-line);font:600 13px/18px var(--f-body)}
.hB{padding:14px 16px 12px;background:var(--b-bg)}
.hB .r{display:flex;align-items:center;gap:10px}
.hB .lm{width:34px;height:34px;border-radius:10px;background:var(--b-primary);color:var(--b-on-primary);display:grid;place-items:center;font:700 18px/20px var(--f-num)}
.hB b{display:block;font:700 18px/22px var(--f-num)}
.hB span{display:block;font:400 12.5px/16px var(--f-body);color:var(--b-ink-2)}
.hB .sg{display:flex;margin-top:12px;padding:3px;border-radius:12px;background:var(--b-surface-2)}
.hB .sg i{flex:1;height:32px;display:grid;place-items:center;border-radius:9px;font:600 13px/18px var(--f-body);font-style:normal;color:var(--b-ink-2)}
.hB .sg i.on{background:var(--b-surface);color:var(--b-ink);box-shadow:var(--b-shadow)}
.hC{padding:18px 16px 14px;background:var(--st-soon-soft);border-radius:0 0 24px 24px}
.hC .r{display:flex;justify-content:space-between;align-items:flex-start}
.hC b{display:block;font:700 26px/30px var(--f-num);letter-spacing:-.4px;color:var(--b-ink)}
.hC span{display:block;margin-top:2px;font:400 14px/20px var(--f-body);color:var(--b-ink-2)}
.hC .gl{display:flex;gap:4px;padding:3px;border-radius:999px;background:var(--b-bg)}
.hC .gl i{min-width:34px;height:30px;display:grid;place-items:center;border-radius:999px;font:600 12px/16px var(--f-body);font-style:normal;color:var(--b-ink-2)}
.hC .gl i.on{background:var(--b-primary);color:var(--b-on-primary)}
.optlab{position:absolute;left:0;right:0;top:0;text-align:center;font:600 12px/16px var(--f-body);color:var(--b-ink-3);padding-top:2px}
""")
G = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/></svg>'
CH = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>'
OPTS = {
    "A": '<div class="hA"><b>TrueNest</b><span class="lg">' + G + 'EN' + CH + '</span></div>',
    "B": '<div class="hB"><div class="r"><span class="lm" style="color:var(--b-on-primary);font:700 18px/20px var(--f-num)">T</span><div><b>TrueNest</b><span>Trusted Da Nang rentals</span></div></div>'
         '<div class="sg"><i class="on">EN</i><i>VI</i><i>RU</i><i>ZH</i><i>KO</i></div></div>',
    "C": '<div class="hC"><div class="r"><div><b>TrueNest</b><span>Trusted Da Nang rentals</span></div>'
         '<div class="gl"><i class="on">EN</i><i>VI</i><i>ZH</i><i>KO</i></div></div></div>',
}
out = sys.argv[1]
ims = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ("light", "dark"):
        pg = b.new_page(viewport={"width": 1100, "height": 900}, color_scheme=scheme, device_scale_factor=2)
        pg.goto(u); pg.wait_for_timeout(500)
        pg.evaluate("document.documentElement.dataset.scheme='%s';document.documentElement.dataset.lang='en'" % scheme)
        pg.evaluate("(c)=>{var s=document.createElement('style');s.textContent=c;document.head.appendChild(s)}", CSS)
        row = []
        for k, h in OPTS.items():
            pg.evaluate("document.querySelector('[data-demo=m2]').scrollIntoView()"); pg.wait_for_timeout(400)
            pg.click("[data-demo=m2] .dm-tabs button:nth-child(2)"); pg.wait_for_timeout(400)
            pg.evaluate("(h)=>{var a=document.querySelector('[data-demo=m2] .dm-app');var s=LSCR['share-b']();s=s.replace(/<div class=\"pubhd\">.*?<\\/div><\\/div>/,h);a.innerHTML='<div class=\"scr\">'+s+'</div>'}", h)
            pg.wait_for_timeout(500)
            pg.locator("[data-demo=m2] .dm-phone").screenshot(path="C:/tmp/pilot/_o.png")
            a = Image.open("C:/tmp/pilot/_o.png").convert("RGB")
            row.append(a.resize((int(a.width * 800 / a.height), 800)))
        ims[scheme] = row
    b.close()
for sch, row in ims.items():
    W = sum(i.width + 14 for i in row) + 14
    c = Image.new("RGB", (W, 820), (128, 128, 128)); x = 14
    for i in row:
        c.paste(i, (x, 10)); x += i.width + 14
    c.save(out.replace(".png", "-%s.png" % sch))
print("ok")
