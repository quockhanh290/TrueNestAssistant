"""Chụp 390px sáng/tối (khung đầu 390x844 + toàn trang) và kiểm: mã màu, tab dưới/nút nổi, tràn ngang, vùng bấm."""
import os, re, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(HERE, "shots")
MEN = ["me", "me-empty", "me-loading", "offers", "offers-filter", "privacy"]
fails = []
for fn in os.listdir(HERE):
    if fn.endswith((".html", ".css")):
        s = re.sub(r"<symbol[^>]*>.*?</symbol>", "", open(os.path.join(HERE, fn), encoding="utf-8").read())
        for m in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", s):
            fails.append("G1 %s %s" % (fn, m))
JS = """() => { const o={}; const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0};
 o.hscroll=document.documentElement.scrollWidth-innerWidth;
 o.tapSmall=[...document.querySelectorAll('a,button')].filter(vis).filter(e=>!e.closest('.sec')).map(e=>[e,e.getBoundingClientRect()]).filter(([e,r])=>r.height<43.5).map(([e,r])=>e.textContent.trim().slice(0,24)+' '+Math.round(r.width)+'x'+Math.round(r.height));
 o.fixed=[...document.querySelectorAll('body *')].filter(e=>getComputedStyle(e).position==='fixed').map(e=>e.className);
 o.height=document.documentElement.scrollHeight; return o; }"""
rep = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for sch in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        pg = ctx.new_page()
        for m in MEN:
            pg.goto("file:///" + HERE.replace("\\", "/") + "/%s.html?scheme=%s" % (m, sch))
            pg.wait_for_timeout(300)
            pg.evaluate("document.fonts.ready")
            rep["%s-%s" % (m, sch)] = pg.evaluate(JS)
            pg.screenshot(path=os.path.join(SH, "%s-%s-first.png" % (m, sch)))
            pg.screenshot(path=os.path.join(SH, "%s-%s-full.png" % (m, sch)), full_page=True)
        ctx.close()
    b.close()
json.dump(rep, open(os.path.join(SH, "gates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G1 fails:", fails)
for k, v in rep.items():
    if "-light" in k:
        print(k, "h=%s hscroll=%s fixed=%s tapSmall=%s" % (v["height"], v["hscroll"], v["fixed"], v["tapSmall"]))
