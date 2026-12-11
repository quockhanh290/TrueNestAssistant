import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base=sys.argv[1]; out=Path(__file__).parent
LAZY="async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,100))}scrollTo(0,0)}"
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h in((390,844),(1280,900)):
        for lang in('vi','en'):
            pg=b.new_page(viewport={'width':w,'height':h}); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
            pg.goto(base+'/index.html'); pg.wait_for_timeout(400)
            if lang=='en': pg.click('#langBtn')
            pg.evaluate(LAZY); pg.wait_for_timeout(300)
            pg.evaluate("document.querySelectorAll('.ptab')[1].click()"); pg.add_style_tag(content='.pg-hd{position:static!important}')
            pg.locator('#mg-plans').screenshot(path=str(out/f'sau2-premium-{w}-{lang}.png')); print(w,lang,'errs',errs)
            pg.close()
    # scroll frames of /m/ card, 390 vi light, vi dark, en light
    for lang,scheme in(('vi','light'),('vi','dark'),('en','light')):
        ctx=b.new_context(viewport={'width':390,'height':844},color_scheme=scheme); pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto(base+'/index.html'); pg.wait_for_timeout(400)
        if lang=='en': pg.click('#langBtn')
        pg.locator('.mvis').scroll_into_view_if_needed(); pg.wait_for_timeout(1500)
        info=[]
        for i,t in enumerate((2500,4500,6500)):
            pg.wait_for_timeout(2000 if i else t-1500)
            info.append(pg.evaluate("()=>{const e=[...document.querySelectorAll('.mkscroll')].find(x=>x.offsetParent);return e?Math.round(e.scrollTop)+'/'+Math.round(e.scrollHeight-e.clientHeight):'none'}"))
            pg.locator('.mvis').first.screenshot(path=str(out/f'sau2-scroll-{lang}-{scheme}-{i+1}.png'))
        print(lang,scheme,info,errs); ctx.close()
    # user scroll: wheel stops auto and moves
    ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(400)
    pg.locator('.mvis').scroll_into_view_if_needed(); pg.wait_for_timeout(2500)
    box=pg.evaluate("()=>{const e=[...document.querySelectorAll('.mkscroll')].find(x=>x.offsetParent);const r=e.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
    pg.mouse.move(*box); pg.mouse.wheel(0,600); pg.wait_for_timeout(300)
    a=pg.evaluate("()=>[...document.querySelectorAll('.mkscroll')].find(x=>x.offsetParent).scrollTop"); pg.wait_for_timeout(2500)
    c=pg.evaluate("()=>[...document.querySelectorAll('.mkscroll')].find(x=>x.offsetParent).scrollTop"); print('wheel',a,c,'stable' if abs(a-c)<2 else 'STILL AUTO')
    ctx.close()
    # reduced motion
    ctx=b.new_context(viewport={'width':390,'height':844},reduced_motion='reduce'); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(2500)
    print('RM mkscroll count',pg.evaluate("document.querySelectorAll('.mkscroll').length"))
    ctx.close(); b.close()
