"""LANDFIX 11/12: chup toan trang landing da dung (landing/build.py --out DIR, serve http.server) 4 to hop: 390/1280 x vi/en.
  python shoot_landing.py <base_url> <tien_to: truoc|sau> [premium]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base, pre = sys.argv[1], sys.argv[2]
out = Path(__file__).parent
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((390, 844), (1280, 900)):
        for lang in ("vi", "en"):
            for tab in (0, 1):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                pg = ctx.new_page()
                pg.goto(base + "/index.html")
                pg.wait_for_timeout(600)
                if lang == "en":
                    pg.click("#langBtn")
                    pg.wait_for_timeout(300)
                pg.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}scrollTo(0,0)}")
                pg.wait_for_timeout(500)
                pg.evaluate("(t)=>document.querySelectorAll('.ptab')[t].click()", tab)
                pg.wait_for_timeout(300)
                pg.screenshot(path=str(out / f"{pre}-{w}-{lang}-p{tab}.png"), full_page=True)
                ctx.close()
    b.close()

