import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base,pre=sys.argv[1],sys.argv[2]; sels=sys.argv[3].split(',')
out=Path(__file__).parent
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h in((390,844),(1280,900)):
        for lang in('vi','en'):
            ctx=b.new_context(viewport={'width':w,'height':h}); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(500)
            if lang=='en': pg.click('#langBtn'); pg.wait_for_timeout(300)
            for s in sels:
                if s=='#kh-path': pg.evaluate("()=>{const t=[...document.querySelectorAll('button,a')].find(e=>/Ember|người thuê|renter/i.test(e.textContent)&&e.closest('header'));}")
                try:
                    pg.locator(s).first.scroll_into_view_if_needed(); pg.wait_for_timeout(200)
                    pg.locator(s).first.screenshot(path=str(out/f'{pre}-{s[1:]}-{w}-{lang}.png'))
                except Exception as e: print(s,w,lang,'ERR',str(e)[:80])
            ctx.close()
    b.close()
