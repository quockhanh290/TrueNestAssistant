import sys,io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
base=sys.argv[1]; out=Path(__file__).parent
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in(390,1280):
      for lang in('vi','en'):
        for sch in('light','dark'):
            ctx=b.new_context(viewport={'width':w,'height':900},color_scheme=sch); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(500)
            if lang=='en': pg.click('#langBtn')
            pg.add_style_tag(content='.pg-hd{position:static!important}')
            ims={}
            for tab,name in((1,'premtab'),(0,'freetab')):
                pg.evaluate("t=>document.querySelectorAll('.ptab')[t].click()",tab); pg.wait_for_timeout(200)
                loc=pg.locator('#mg-plans'); loc.scroll_into_view_if_needed(); pg.wait_for_timeout(150)
                png=loc.screenshot(path=str(out/f'sau-{name}-{w}-{lang}-{sch}.png')); ims[name]=Image.open(io.BytesIO(png)).convert('RGB')
            if w==390 and lang=='vi' and sch=='light':
                a,c=ims['freetab'],ims['premtab']; sh=Image.new('RGB',(a.width+c.width+20,max(a.height,c.height)),'#888'); sh.paste(a,(0,0)); sh.paste(c,(a.width+20,0)); sh.save(out/'sau-hai-tab-390-vi-light.png')
            ctx.close()
    b.close()
