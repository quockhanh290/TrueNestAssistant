import sys,io
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
base=sys.argv[1]; out=Path(__file__).parent
M="""(el)=>{const c=el.querySelector('.hlt'),r=c.getBoundingClientRect(),b=el.getBoundingClientRect(),cs=getComputedStyle(c);return Math.round((r.top-b.top)*10)/10+'/h'+Math.round(r.height*10)/10+' left '+Math.round((r.left-b.left)*10)/10+' bg '+cs.backgroundColor+' fg '+cs.color+' bw '+cs.borderTopWidth+' '+cs.borderTopColor+' fs '+cs.fontSize+' fw '+cs.fontWeight}"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in(390,1280):
      for lang in('vi','en'):
        for sch in('light','dark'):
            ctx=b.new_context(viewport={'width':w,'height':900},color_scheme=sch); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(500)
            if lang=='en': pg.click('#langBtn')
            pg.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,80))}scrollTo(0,0)}")
            pg.evaluate("document.querySelectorAll('.ptab')[1].click()"); pg.add_style_tag(content='.pg-hd{position:static!important}')
            sels=[('plan','.plan:visible .hlbox'),('mtab','.more .mtab:has(.hlt):visible'),('step','.step .pg-txt:has(.hlt):visible')]
            ims=[]; m=[]
            for n,s in sels:
                loc=pg.locator(s).first; loc.scroll_into_view_if_needed(); pg.wait_for_timeout(150)
                bb=loc.bounding_box(); sy=pg.evaluate('scrollY'); clip={'x':max(0,bb['x']-8),'y':bb['y']+sy-22,'width':min(bb['width']+16,w),'height':min(bb['height'],150)+28}
                ims.append(Image.open(io.BytesIO(pg.screenshot(clip=clip,full_page=True))).convert('RGB'))
                m.append(n+' '+loc.evaluate(M))
            H=sum(i.height for i in ims)+20; W=max(i.width for i in ims)
            sh=Image.new('RGB',(W,H),'#888'); y=0
            for i in ims: sh.paste(i,(0,y)); y+=i.height+10
            sh.save(out/f'chip-so-sanh-{w}-{lang}-{sch}.png')
            if lang=='vi': print(w,sch,*m,sep='\n  ')
            ctx.close()
    b.close()

