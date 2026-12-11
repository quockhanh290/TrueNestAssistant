import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base,pre=sys.argv[1],sys.argv[2]; out=Path(__file__).parent
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h in((390,844),(1280,900)):
        for lang in('vi','en'):
            pg=b.new_page(viewport={'width':w,'height':h}); pg.goto(base+'/index.html#nguoi-thue'); pg.wait_for_timeout(500)
            if lang=='en': pg.locator('.pg-tg:visible').first.click(); pg.wait_for_timeout(300)
            pg.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,100))}scrollTo(0,0)}"); pg.wait_for_timeout(500)
            pg.add_style_tag(content='.pg-hd{position:static!important}')
            el=pg.locator('#kh-path'); print(w,lang,el.is_visible())
            el.screenshot(path=str(out/f'{pre}-khpath-{w}-{lang}.png'))
            pg.close()
    b.close()


