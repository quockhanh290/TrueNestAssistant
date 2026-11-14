"""Đo phần nhìn thấy của mọi nút (px CSS, khổ 390) trong 6 màn. In bảng nhóm theo lớp."""
import sys, json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:8792/UI/mock-final-2026-11-04/"
JS = """() => [...document.querySelectorAll('button, a.send, a.row, .call')].map(b => { const r = b.getBoundingClientRect(); if (!r.width) return null;
 const cs = getComputedStyle(b); const bg = cs.backgroundColor; const vis = !(bg === 'rgba(0, 0, 0, 0)');
 const q = getComputedStyle(b, '::before'); const tapH = (q.position === 'absolute' && q.content !== 'none' && q.content !== 'normal') ? parseFloat(q.height) : r.height;
 return {cls: b.className.toString().slice(0,24), txt: (b.textContent||'').trim().slice(0,14), w: Math.round(r.width*10)/10, h: Math.round(r.height*10)/10, tapH: Math.round(tapH*10)/10, fs: cs.fontSize, filled: vis}; }).filter(Boolean)"""
out = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for m in ("home","list","matches","matches-selected","detail","detail-free"):
        pg = br.new_page(viewport={"width":390,"height":844}); pg.goto(BASE+m+".html", wait_until="load"); pg.evaluate("document.fonts.ready.then(()=>1)")
        out[m] = pg.evaluate(JS); pg.close()
    br.close()
seen = {}
for m, v in out.items():
    for b in v:
        k = (b["cls"], b["txt"] if b["cls"] in ("send","call","fbtn","btn btn--p") else "")
        seen.setdefault(b["cls"]+"|"+b["txt"], []).append((m, b))
for k, lst in seen.items():
    ms = sorted({m for m,_ in lst}); b = lst[0][1]
    print("%-34s h=%-5s w=%-6s tapH=%-5s fs=%s fill=%s  [%s x%d]" % (k, b["h"], b["w"], b["tapH"], b["fs"], b["filled"], ",".join(ms), len(lst)))
json.dump(out, open("shots/btn-measure.json","w"), indent=1)
