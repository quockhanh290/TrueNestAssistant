import sys,io,time,json
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
base=sys.argv[1]; pre=sys.argv[2]; out=Path(__file__).parent/'demo'; out.mkdir(exist_ok=True)
JS="""()=>{const v=[...document.querySelectorAll('.mvis .dm')].find(x=>x.offsetParent);if(!v)return null;const app=v.querySelector('.dm-app'),ar=app.getBoundingClientRect();const t=v.querySelector('.mtap');const mk=v.querySelector('.mkscroll');const im=app.querySelector('img');
return {tab:v.dataset.tab,scr:im?im.getAttribute('src').split('/').pop().slice(0,12)+'|'+im.naturalWidth+'x'+im.naturalHeight+'|'+Math.round(im.getBoundingClientRect().width)+'x'+Math.round(im.getBoundingClientRect().height):null,
tap:t?[Math.round((t.getBoundingClientRect().left-ar.left)),Math.round(t.getBoundingClientRect().top-ar.top),Math.round(t.getBoundingClientRect().width),Math.round(t.getBoundingClientRect().height)]:null,
scroll:mk?Math.round(mk.scrollTop)+'/'+Math.round(mk.scrollHeight-mk.clientHeight):null,app:[Math.round(ar.width),Math.round(ar.height)]}}"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for w in (390,1280):
        ctx=b.new_context(viewport={'width':w,'height':900}); pg=ctx.new_page(); pg.goto(base+'/index.html'); pg.wait_for_timeout(500)
        pg.add_style_tag(content='.pg-hd{position:static!important}')
        pg.locator('.mvis').scroll_into_view_if_needed(); t0=time.time(); log=[]; frames=[]
        n=0
        while time.time()-t0<46:
            st=pg.evaluate(JS); el=round(time.time()-t0,1)
            png=pg.locator('.mvis').first.screenshot(); frames.append(Image.open(io.BytesIO(png)).convert('RGB'))
            log.append((el,st)); n+=1
            pg.wait_for_timeout(300)
        json.dump(log,open(out/f'{pre}-{w}.json','w'),ensure_ascii=False)
        # contact sheets of frames, 10 per sheet, scaled
        for k in range(0,len(frames),12):
            grp=frames[k:k+12]; fw,fh=grp[0].size; sc=0.5; tw,th=int(fw*sc),int(fh*sc)
            sh=Image.new('RGB',(tw*len(grp),th),'white')
            for i,f in enumerate(grp): sh.paste(f.resize((tw,th)),(i*tw,0))
            sh.save(out/f'{pre}-{w}-sheet{k//12}.png')
        ctx.close()
    b.close()
