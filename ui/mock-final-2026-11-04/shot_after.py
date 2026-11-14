"""Chụp ảnh sau (390x844 @2x), sáng + tối, khung đầu + toàn trang; ghép compare/. Cần máy chủ tĩnh cổng 8792."""
import json, hashlib, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "http://127.0.0.1:8792/UI/mock-final-2026-11-04/"
MEN = ["home", "matches", "matches-selected", "detail", "detail-free", "list"]
os.makedirs(os.path.join(HERE, "shots"), exist_ok=True)

FAM = """() => { const pr = [...document.querySelectorAll('.num,.card__price,.drow__price')].map(e => getComputedStyle(e).fontFamily);
 const mono = []; document.querySelectorAll('body *').forEach(e => { if (![...e.childNodes].some(x => x.nodeType == 3 && x.textContent.trim())) return;
  if (getComputedStyle(e).fontFamily.indexOf('JetBrains Mono') >= 0) mono.push(e.textContent.trim()); });
 return {price: pr, mono: mono}; }"""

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
            pg.evaluate("Promise.all([document.fonts.load('600 16px \"Be Vietnam Pro\"', 'Việt'), document.fonts.load('600 20px \"Be Vietnam Pro\"', '21tr'), document.fonts.load('500 12px \"JetBrains Mono\"', '1/8')])")
            f1 = pg.evaluate("document.fonts.check('600 16px \"Be Vietnam Pro\"')")
            f2 = pg.evaluate("document.fonts.check('600 20px \"Be Vietnam Pro\"')")
            f3 = pg.evaluate("document.fonts.check('500 12px \"JetBrains Mono\"')")
            got = pg.evaluate("document.documentElement.getAttribute('data-scheme')")
            for kind, full in (("first", False), ("full", True)):
                fn = os.path.join(HERE, "shots", "%s-%s-%s.png" % (man, sch, kind))
                pg.screenshot(path=fn, full_page=full)
                hashes["%s-%s-%s" % (man, sch, kind)] = hashlib.sha256(open(fn, "rb").read()).hexdigest()
            meas["%s-%s" % (man, sch)] = {"fonts": [f1, f2, f3], "scheme": got,
                "fam": pg.evaluate(FAM), "bodyH": pg.evaluate("document.documentElement.scrollHeight"), "small_lt12": pg.evaluate(SMALL)}
            ctx.close()
    br.close()
json.dump({"meas": meas, "hashes": hashes}, open(os.path.join(HERE, "shots", "measure.json"), "w", encoding="utf-8"), indent=1)

print("ok", len(hashes))
