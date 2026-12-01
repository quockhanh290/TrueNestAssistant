"""Chup tung man dung tay (19), moi man 1 anh, sang + toi: python shoot_all_scr.py OUTDIR  -> NN-id-sang.png / NN-id-toi.png"""
import sys, json, pathlib
from playwright.sync_api import sync_playwright
V4 = pathlib.Path(__file__).resolve().parent
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
demos = json.loads((V4.parents[2] / "webapp/static/landing/demos.json").read_text(encoding="utf-8"))
seen = {}
for did, d in demos.items():
    for s in d["steps"]:
        if s["k"] == "app" and s.get("scr") and s["scr"] not in seen:
            seen[s["scr"]] = did
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme, suf in (("light", "sang"), ("dark", "toi")):
        pg = b.new_page(viewport={"width": 1100, "height": 900}, color_scheme=scheme, device_scale_factor=2)
        pg.goto((V4 / "TrueNest-gioi-thieu.html").as_uri()); pg.wait_for_timeout(500)
        pg.evaluate("document.documentElement.dataset.scheme='%s'" % scheme)
        for i, (scr, did) in enumerate(seen.items(), 1):
            pg.evaluate("document.documentElement.dataset.lang='%s'" % ('en' if scr.endswith('en') else 'vi'))
            pg.evaluate("document.querySelector('[data-demo=%s]').scrollIntoView()" % did); pg.wait_for_timeout(400)
            pg.click("[data-demo=%s] .dm-tabs button:nth-child(2)" % did); pg.wait_for_timeout(400)
            pg.evaluate("(s)=>{var a=document.querySelector('[data-demo=%s] .dm-app');a.innerHTML='<div class=\"scr\">'+LSCR[s]()+'</div>';var t=a.querySelector('.tall');if(t){t.style.transition='none';t.classList.add('go')}}" % did, scr)
            pg.wait_for_timeout(600)
            pg.locator("[data-demo=%s] .dm-phone" % did).screenshot(path=str(out / ("%02d-%s-%s.png" % (i, scr, suf))))
    b.close()
print(len(seen), "man")
